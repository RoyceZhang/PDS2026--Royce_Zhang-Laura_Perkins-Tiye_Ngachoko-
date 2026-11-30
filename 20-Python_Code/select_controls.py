"""Reproduce the pre-policy MME rankings and the Washington group comparison."""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "00-Source_Data"
PRE_PERIODS = {
    "FL": {"full": (2006, 2009), "last_three": (2007, 2009)},
    "WA": {"full": (2006, 2011), "last_three": (2009, 2011), "through_2010": (2006, 2010)},
}
MIN_POPULATION_COVERAGE = 0.95
OUTSIDE_CANDIDATE_POOL = {"AK", "DC", "FL", "TX", "WA"}
WA_GROUPS = {"CA, MT, HI": ["CA", "MT", "HI"], "CA, MT, MN": ["CA", "MT", "MN"]}


def state_year_inputs(panel):
    """Build each window from counties observed in all of that window's years."""
    if panel.duplicated(["fips", "year"]).any():
        raise ValueError("Expected unique county-year keys.")
    if not (np.isfinite(panel.population) & panel.population.gt(0)).all():
        raise ValueError("County populations must be finite and positive.")

    groups = ["state", "year"]
    windows = []
    for treated, periods in PRE_PERIODS.items():
        for window, (start, end) in periods.items():
            pre = panel.loc[panel.year.between(start, end)]
            all_population = pre.groupby(groups).population.sum()
            observed = pre.loc[np.isfinite(pre.total_mme)]
            complete = observed.groupby(["state", "fips"]).year.transform("size").eq(end - start + 1)
            balanced = observed.loc[complete].groupby(groups)[["total_mme", "population"]].sum()
            frame = pd.DataFrame({
                "mme_per_capita": balanced.total_mme / balanced.population,
                "population_coverage": balanced.population.reindex(all_population.index, fill_value=0) / all_population,
            }).reset_index()
            windows.append(frame.assign(treated=treated, window=window))
    return pd.concat(windows, ignore_index=True)[
        ["treated", "window", "state", "year", "mme_per_capita", "population_coverage"]
    ]


def centered_series(state_year, treated, window):
    start, end = PRE_PERIODS[treated][window]
    years = range(start, end + 1)
    rows = state_year.loc[state_year.treated.eq(treated) & state_year.window.eq(window)]
    rates = rows.pivot(index="state", columns="year", values="mme_per_capita").reindex(columns=years)
    coverage = rows.pivot(index="state", columns="year", values="population_coverage").reindex(columns=years)
    usable = rates.notna().all(axis=1) & coverage.ge(MIN_POPULATION_COVERAGE).all(axis=1)
    rates = rates.loc[usable]
    if treated not in rates.index:
        raise ValueError(f"{treated} lacks enough coverage in the {window} pre-policy window.")
    return rates.sub(rates.mean(axis=1), axis=0)


def rmse(residuals, axis=0):
    return np.sqrt(residuals.pow(2).mean(axis=axis))


def rankings(state_year, exclusions, treated):
    full = centered_series(state_year, treated, "full")
    short = centered_series(state_year, treated, "last_three")
    candidates = full.index.difference(OUTSIDE_CANDIDATE_POOL)
    full_scores = rmse(full.loc[candidates].sub(full.loc[treated], axis=1), axis=1).sort_values(kind="stable")
    short_scores = rmse(short.sub(short.loc[treated], axis=1), axis=1)
    scores = pd.DataFrame({"pre_rmse": full_scores, "last_three_pre_rmse": short_scores.reindex(full_scores.index)})
    scores.insert(0, "mme_rank", range(1, len(scores) + 1))
    reasons = exclusions.loc[exclusions.treated.eq(treated)].copy()
    reasons["reason"] = reasons.policy + " (" + reasons.effective_date + ")"
    scores["policy_exclusions"] = reasons.groupby("state").reason.agg(" | ".join)
    eligible = scores.index[scores.policy_exclusions.isna()]
    scores["screened_rank"] = pd.Series(range(1, len(eligible) + 1), index=eligible, dtype="Int64")
    return scores.reset_index()


def wa_group_comparison(state_year):
    results = []
    for window, (start, end) in PRE_PERIODS["WA"].items():
        centered = centered_series(state_year, "WA", window)
        for name, controls in WA_GROUPS.items():
            gap = centered.loc[controls].mean(axis=0) - centered.loc["WA"]
            results.append({"pre_years": f"{start}-{end}", "controls": name, "pre_rmse": rmse(gap)})
    return pd.DataFrame(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--treated", choices=PRE_PERIODS)
    options.add_argument("--wa-groups", action="store_true", help="Compare the HI and MN Washington groups.")
    parser.add_argument("--county-panel", type=Path, help="Optional nationwide county-year MME and population Parquet.")
    args = parser.parse_args()

    if args.county_panel:
        panel = pd.read_parquet(args.county_panel, columns=["state", "fips", "year", "total_mme", "population"])
        state_year = state_year_inputs(panel)
    else:
        state_year = pd.read_csv(SOURCE / "control_mme_state_year.csv")
    if args.wa_groups:
        result = wa_group_comparison(state_year)
    else:
        exclusions = pd.read_csv(SOURCE / "control_policy_exclusions.csv", dtype=str)
        result = rankings(state_year, exclusions, args.treated)
    result.to_csv(sys.stdout, index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
