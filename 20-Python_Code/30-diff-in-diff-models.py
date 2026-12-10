"""Difference-in-differences models for Florida (2010) and Washington (2012).

Specification 1 (level change only, county fixed effects):
    Y = a + county_FE + b1*post + b2*post_x_policy + e

Specification 2 (level and trend changes):
    Y = a + b1*policy_state + b2*year_c + b3*year_x_policy
          + b4*post + b5*post_x_policy
          + b6*post_x_year + b7*post_x_year_x_policy + e

Outcomes: opioid shipments per person and UNINTENTIONAL drug overdose deaths
(cause code D1) per 100,000 people.

See 90-Writeups/did_models.md for variable definitions and how to read results.

Run from anywhere:
    python 20-Python_Code/30-diff-in-diff-models.py
    python 20-Python_Code/30-diff-in-diff-models.py --unweighted
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from states import STUDY_GROUPS

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "10-Clean_Data"
OUT_DIR = ROOT / "30-Exported_Files" / "20-Models"

POLICY_YEAR = {
    "FL": 2010,
    "WA": 2012,
}  # year_c = 0 in this year; post = 1 from this year on
YEARS = (2006, 2015)  # years covered by every merged source

OUTCOMES = {
    "mme_per_capita": "Opioid shipments (MME per person)",
    "unintentional_overdose_death_rate": "Unintentional drug overdose deaths per 100,000 people",
}

DATA_FILE = "merged_county_year_unintentional.parquet"  # panel built with unintentional (D1) deaths

# specification-2 terms, in the order of b1..b7 in the handout
SPEC2_TERMS = [
    "policy_state",  # b1
    "year_c",  # b2
    "year_x_policy",  # b3
    "post",  # b4
    "post_x_policy",  # b5
    "post_x_year",  # b6
    "post_x_year_x_policy",  # b7
]


# ---------------------------------------------------------------- data


def load_panel():
    path = DATA_DIR / DATA_FILE
    with path.open("rb") as f:
        if f.read(40).startswith(b"version https://git-lfs"):
            raise SystemExit(
                f"{path.name} is a Git LFS placeholder, not data.\n"
                "Run `git lfs pull` in the project folder, then rerun this script."
            )
    panel = pd.read_parquet(path)
    missing = set(OUTCOMES) - set(panel.columns)
    if missing:
        raise SystemExit(
            f"{path.name} has no column(s) {sorted(missing)}; rebuild it with merge_data.py."
        )
    return panel


# This adds data to counties whose unintentional overdose rate is <10
# There are three options: 1) everything is 0. 2) everything is 9. 3) the estimated value is determined by the statewide death rate and the county population (maxed at 9)
def fill_suppressed(panel, fill="mid"):
    """Missing unintentional overdose counts are suppressed values between 0 and 9."""
    df = panel.copy()
    deaths = df["unintentional_overdose_deaths"]

    if fill == "low":
        filled = deaths.fillna(0)
    elif fill == "high":
        filled = deaths.fillna(9)
    else:
        # expected deaths at the state's reported rate that year, rounded down, capped at 9
        reported = df[deaths.notna()]
        state_rate = (
            reported.groupby(["state", "year"])["unintentional_overdose_deaths"].sum()
            / reported.groupby(["state", "year"])["population"].sum()
        )
        expected = (
            df.set_index(["state", "year"]).index.map(state_rate) * df["population"]
        )
        expected = (
            np.floor(pd.Series(expected, index=df.index)).clip(0, 9).astype("Int64")
        )
        filled = deaths.fillna(expected).astype("Int64")
    df["unintentional_overdose_deaths"] = filled
    df["unintentional_overdose_death_rate"] = (
        filled / df["population"] * 100_000
    ).astype("float64")
    return df


def build_design(panel, treated):
    """Rows for the treated state and its comparison states, with model variables."""
    states = STUDY_GROUPS[treated]
    df = panel[panel["state"].isin(states) & panel["year"].between(*YEARS)].copy()

    missing = set(states) - set(df["state"])
    if missing:
        raise ValueError(
            f"{treated} group is missing states in the data: {sorted(missing)}"
        )

    df["policy_state"] = (df["state"] == treated).astype(int)
    df["year_c"] = df["year"] - POLICY_YEAR[treated]
    df["post"] = (df["year_c"] >= 0).astype(int)
    df["year_x_policy"] = df["year_c"] * df["policy_state"]
    df["post_x_policy"] = df["post"] * df["policy_state"]
    df["post_x_year"] = df["post"] * df["year_c"]
    df["post_x_year_x_policy"] = df["post"] * df["year_c"] * df["policy_state"]
    return df


# ---------------------------------------------------------------- models


def fit(formula, df, outcome, weighted):
    """WLS (population weights) or OLS, standard errors clustered by county."""
    d = df.dropna(subset=[outcome, "population"])
    d = d[np.isfinite(d[outcome])]
    if weighted:
        model = smf.wls(formula, data=d, weights=d["population"])
    else:
        model = smf.ols(formula, data=d)
    groups = pd.factorize(d["fips"])[0]  # integer county codes for clustering
    res = model.fit(cov_type="cluster", cov_kwds={"groups": groups})
    return res, d


def contrast(res, weights, label):
    """Estimate a linear combination of coefficients, e.g. {'post_x_policy': 1, 'post_x_year_x_policy': 2}."""
    r = np.zeros(len(res.params))
    for name, w in weights.items():
        r[res.params.index.get_loc(name)] = w
    t = res.t_test(r)
    lo, hi = np.asarray(t.conf_int()).ravel()
    return {
        "quantity": label,
        "estimate": float(np.asarray(t.effect).ravel()[0]),
        "std_error": float(np.asarray(t.sd).ravel()[0]),
        "p_value": float(np.asarray(t.pvalue).ravel()[0]),
        "ci_low": lo,
        "ci_high": hi,
    }


def spec2_contrasts(res, treated):
    last_post = YEARS[1] - POLICY_YEAR[treated]
    rows = [
        contrast(res, {"post_x_policy": 1}, "Level change at policy year (b5)"),
        contrast(res, {"post_x_year_x_policy": 1}, "Slope change per year (b7)"),
        contrast(res, {"year_x_policy": 1}, "Pre-period slope difference, T - C (b3)"),
    ]
    # effect relative to the treated state's pre-policy trend, k years after the policy
    for k in range(0, last_post + 1):
        rows.append(
            contrast(
                res,
                {"post_x_policy": 1, "post_x_year_x_policy": k},
                f"Effect vs. pre-trend, {k} yr after (b5 + {k}*b7)",
            )
        )
    # handout comparison: (T-C, 2 years after) - (T-C, 1 year before) = 3*b3 + b5 + 2*b7
    rows.append(
        contrast(
            res,
            {"year_x_policy": 3, "post_x_policy": 1, "post_x_year_x_policy": 2},
            "DiD, 2 yr after vs. 1 yr before (3*b3 + b5 + 2*b7)",
        )
    )
    return rows


def coef_table(res, **labels):
    table = pd.DataFrame(
        {
            "estimate": res.params,
            "std_error": res.bse,
            "p_value": res.pvalues,
            "ci_low": res.conf_int()[0],
            "ci_high": res.conf_int()[1],
        }
    )
    table = table[
        ~table.index.str.startswith("C(fips)")
    ]  # county fixed effects not listed
    table.index.name = "term"
    return table.reset_index().assign(**labels)


# ---------------------------------------------------------------- main


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--deaths",
        choices=["mid", "low", "high", "none"],
        default="mid",
        help="how to fill suppressed death counts (0-9): mid = state rate x population, "
        "low = 0, high = 9, none = drop missing county-years (default: mid)",
    )
    parser.add_argument(
        "--unweighted",
        action="store_true",
        help="OLS instead of population-weighted WLS",
    )
    args = parser.parse_args()
    weighted = not args.unweighted

    panel = load_panel()
    if args.deaths != "none":
        panel = fill_suppressed(panel, fill=args.deaths)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    coefs, contrasts, sample = [], [], []
    for treated in POLICY_YEAR:
        df = build_design(panel, treated)
        for outcome, outcome_label in OUTCOMES.items():
            labels = dict(treated=treated, outcome=outcome)

            res1, d1 = fit(
                f"{outcome} ~ post + post_x_policy + C(fips)", df, outcome, weighted
            )
            res2, d2 = fit(
                f"{outcome} ~ " + " + ".join(SPEC2_TERMS), df, outcome, weighted
            )

            coefs.append(coef_table(res1, spec="1_levels", **labels))
            coefs.append(coef_table(res2, spec="2_levels_trends", **labels))
            contrasts.append(
                pd.DataFrame(
                    [contrast(res1, {"post_x_policy": 1}, "DiD level change (b2)")]
                ).assign(spec="1_levels", **labels)
            )
            contrasts.append(
                pd.DataFrame(spec2_contrasts(res2, treated)).assign(
                    spec="2_levels_trends", **labels
                )
            )

            for spec, d in [("1_levels", d1), ("2_levels_trends", d2)]:
                sample.append(
                    {
                        **labels,
                        "spec": spec,
                        "county_years": len(d),
                        "counties": d["fips"].nunique(),
                        "counties_possible": df["fips"].nunique(),
                        "states": ", ".join(STUDY_GROUPS[treated]),
                    }
                )

            print(f"\n=== {treated} | {outcome_label} | spec 2 ===")
            print(res2.summary().tables[1])

    tag = f"deaths-{args.deaths}_{'weighted' if weighted else 'unweighted'}"
    files = {
        f"did_coefficients_{tag}.csv": pd.concat(coefs, ignore_index=True),
        f"did_contrasts_{tag}.csv": pd.concat(contrasts, ignore_index=True),
        f"did_sample_{tag}.csv": pd.DataFrame(sample),
    }
    for name, table in files.items():
        table.to_csv(OUT_DIR / name, index=False)
        print("saved", (OUT_DIR / name).resolve())

    print("\nSample coverage (dropped county-years have a missing outcome):")
    print(files[f"did_sample_{tag}.csv"].to_string(index=False))


if __name__ == "__main__":
    main()
