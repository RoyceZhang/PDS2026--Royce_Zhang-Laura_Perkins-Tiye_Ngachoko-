"""Rebuild mortality from the original WONDER text exports and compare reporting methods."""

import argparse
from importlib import import_module
from pathlib import Path

import numpy as np
import pandas as pd

from clean_mortality import CAUSES, clean_mortality
from plots import DATA, POLICIES, REPO

models = import_module("30-diff-in-diff-models")
OUT = REPO / "30-Exported_Files" / "20-Models"
D1, D4 = CAUSES["D1"], CAUSES["D4"]
SUPPRESSED_MAX = 9
INTERVAL_METHODS = {"bounds", "state_rate_partial"}
N_DRAWS = 200
SEED = 20261210
MODEL_TERMS = {
    "county_FE_levels": "post + post_x_policy + C(fips)",
    "levels_and_trends": " + ".join(models.SPEC2_TERMS),
}


def load_counts(source=None):
    columns = [D1, D4]
    keys = ["fips", "state", "year", "population"]
    panel = pd.read_parquet(DATA, columns=[*keys, *columns])
    if panel.duplicated(["fips", "year"]).any() or not panel["population"].gt(0).all():
        raise ValueError("Invalid county-year population roster")
    for col in columns:
        if (panel[col].dropna() <= SUPPRESSED_MAX).any():
            raise ValueError(f"Unexpected released small count for {col}")
    if source is None:
        return panel

    for year in range(2006, 2016):
        path = source / f"Underlying Cause of Death, {year}.txt"
        footer = path.read_text(encoding="utf-8").split('"Query Parameters:"')[-1].split('"Help:')[0]
        settings = {'"Group By: County; Year; Drug/Alcohol Induced Cause"',
                    '"Show Totals: Disabled"', '"Show Zero Values: Disabled"', '"Show Suppressed: False"'}
        if set(footer.strip().splitlines()) - {'"---"', ""} != settings:
            raise ValueError(f"Unexpected WONDER query parameters in {path.name}")
    raw, _, _ = clean_mortality(source, panel)
    checked = panel.merge(raw[["fips", "year", *columns]], on=["fips", "year"], validate="one_to_one",
                          suffixes=("_archived", ""))
    if len(checked) != len(panel):
        raise ValueError("Invalid county-year population roster")
    for col in columns:
        observed = checked[col].astype(float)
        pd.testing.assert_series_equal(observed, checked[col + "_archived"].astype(float), check_names=False)
    return checked[[*keys, *columns]]


def intent_cells(frame, columns):
    return frame[["fips", "state", "year", "population", *columns]].melt(
        id_vars=["fips", "state", "year", "population"], var_name="intent",
        value_name="deaths", ignore_index=False,
    ).astype({"deaths": "float64"})


def state_rate_predictions(cells, cutoff=10, pooled_fallback=False):
    """Laura's formula, separately for each intent. Empty groups have no prediction."""
    data = cells.assign(donor_population=cells["population"].where(cells["deaths"].notna()))
    keys = ["state", "intent"]
    totals = data.groupby([*keys, "year"])[["deaths", "donor_population"]].transform("sum", min_count=1)
    rate = totals["deaths"] / totals["donor_population"]
    if pooled_fallback:
        pooled = data.groupby(keys)[["deaths", "donor_population"]].transform("sum", min_count=1)
        rate = rate.fillna(pooled["deaths"] / pooled["donor_population"])
    expected = rate * cells["population"]
    return np.floor(expected).clip(0, cutoff - 1), expected


def endpoints(frame, columns):
    counts = frame[columns].astype(float)
    return pd.DataFrame({
        "known": counts.fillna(0).sum(axis=1),
        "omitted": counts.isna().sum(axis=1),
    }, index=frame.index)


def annual_ranges(frame, columns, group):
    values = frame.assign(**endpoints(frame, columns))
    annual = values.groupby([group, "year"], as_index=False).agg(
        population=("population", "sum"), counties=("fips", "nunique"),
        reported_deaths=("known", "sum"), omitted_cells=("omitted", "sum"),
        exact_county_years=("omitted", lambda n: n.eq(0).sum()),
    )
    annual["lower"] = annual["reported_deaths"] / annual["population"] * 100_000
    annual["upper"] = (annual["reported_deaths"] + SUPPRESSED_MAX * annual["omitted_cells"]
                       ) / annual["population"] * 100_000
    return annual


def weights_for_change(frame):
    annual_pop = frame.groupby(["policy_state", "year"])["population"].transform("sum")
    years = frame.groupby("post")["year"].transform("nunique")
    sign = np.where(frame["policy_state"].eq(frame["post"]), 1, -1)
    return sign * frame["population"].to_numpy() / annual_pop.to_numpy() / years.to_numpy()


def coverage(frame, exact):
    return dict(county_years=len(frame), counties=frame["fips"].nunique(),
                exact_county_years=int(exact.sum()), population_years=int(frame["population"].sum()))


def extrema(influence, lo, hi):
    lower = np.minimum(influence * lo, influence * hi).sum(axis=-1)
    upper = np.maximum(influence * lo, influence * hi).sum(axis=-1)
    return lower, upper


def linear_parameters(fit, model):
    terms = [name for name in fit.params.index if not name.startswith("C(fips)")]
    labels = terms.copy()
    contrasts = np.eye(len(fit.params))[[fit.params.index.get_loc(term) for term in terms]]
    if model == "levels_and_trends":
        # Difference from continued pre-policy gap three years after intervention.
        three_year = np.zeros(len(fit.params))
        three_year[fit.params.index.get_loc("post_x_policy")] = 1
        three_year[fit.params.index.get_loc("post_x_year_x_policy")] = 3
        labels.append("three_year_gap")
        contrasts = np.vstack([contrasts, three_year])
    return labels, contrasts


def regression(frame, model, mode, lo, hi, draws):
    fit, _ = models.fit("mortality_rate ~ " + MODEL_TERMS[model], frame, "mortality_rate", True)
    labels, contrasts = linear_parameters(fit, model)
    if fit.model.rank < len(fit.params):
        return [dict(term=t, status="rank deficient") for t in labels]
    if mode in {"available", "fixed", "state_rate_pooled"}:
        tests = fit.t_test(contrasts)
        return [dict(term=t, estimate=v, ci_lower=l, ci_upper=h, p_value=p)
                for t, v, (l, h), p in zip(labels, tests.effect, tests.conf_int(), tests.pvalue)]
    x, w = fit.model.exog, fit.model.weights
    coef_map = (np.asarray(fit.normalized_cov_params) @ x.T) * w
    influence = contrasts @ coef_map
    if mode in INTERVAL_METHODS:
        lower, upper = extrema(influence, lo, hi)
        return [dict(term=t, lower=l, upper=h) for t, l, h in zip(labels, lower, upper)]
    beta = coef_map @ draws
    residual = draws - x @ beta
    county, uniques = pd.factorize(frame["fips"])
    n, k = x.shape
    clusters = len(uniques)
    scale = (clusters / (clusters - 1)) * ((n - 1) / (n - k))
    results = []
    for label, effect, weights in zip(labels, contrasts @ beta, influence):
        scores = np.zeros((clusters, draws.shape[1]))
        np.add.at(scores, county, weights[:, None] * residual)
        within = scale * np.square(scores).sum(axis=0).mean()
        variance = within + (1 + 1 / draws.shape[1]) * effect.var(ddof=1)
        estimate = effect.mean()
        margin = 1.96 * np.sqrt(variance)
        results.append(dict(term=label, estimate=estimate, ci_lower=estimate-margin, ci_upper=estimate+margin))
    return results


def outcome_sample(frame, columns, mode):
    counts = endpoints(frame, columns)
    if mode == "fixed":
        include = counts["omitted"].eq(0).groupby(frame["fips"]).transform("all")
    elif mode == "available":
        include = counts["omitted"].eq(0)
    else:
        include = pd.Series(True, index=frame.index)
    d = frame.loc[include].copy()
    counts = counts.loc[include]
    pop_scale = 100_000 / d["population"].to_numpy()
    lo = counts["known"].to_numpy() * pop_scale
    hi = lo + SUPPRESSED_MAX * counts["omitted"].to_numpy() * pop_scale
    d["mortality_rate"] = lo
    draws = None
    if mode in {"state_rate_partial", "state_rate_pooled"}:
        cells = intent_cells(d, columns)
        predictions, _ = state_rate_predictions(cells, pooled_fallback=mode == "state_rate_pooled")
        fill = cells["deaths"].fillna(predictions)
        if mode == "state_rate_pooled" and fill.isna().any():
            raise ValueError("The pooled fallback requires a released count for each state and intent.")
        grouped = fill.groupby(level=0)
        lo = grouped.sum().reindex(d.index).to_numpy() * pop_scale
        hi = lo + fill.isna().groupby(level=0).sum().reindex(d.index).to_numpy() * SUPPRESSED_MAX * pop_scale
        d["mortality_rate"] = lo
    if mode == "uniform_imputed":
        rng = np.random.default_rng(SEED)
        draws = np.repeat(lo[:, None], N_DRAWS, axis=1)
        for col in columns:
            mask = d[col].isna().to_numpy()
            draws[mask] += rng.integers(0, SUPPRESSED_MAX + 1, size=(mask.sum(), N_DRAWS)
                                        ) * pop_scale[mask, None]
        d["mortality_rate"] = draws.mean(axis=1)
    return d, counts, lo, hi, draws


def fit_scenario(frame, columns, mode, policy):
    d, counts, lo, hi, draws = outcome_sample(frame, columns, mode)
    info = coverage(d, counts["omitted"].eq(0))
    rows = []
    for model in MODEL_TERMS:
        if d.groupby(["post", "policy_state"])["year"].nunique().reindex(
                pd.MultiIndex.from_product([[0, 1], [0, 1]]), fill_value=0).min() < 2:
            result = [dict(term="three_year_gap" if model == "levels_and_trends" else "post_x_policy",
                           status="insufficient treated/comparison coverage")]
        else:
            result = regression(d, model, mode, lo, hi, draws)
        rows.extend(dict(analysis=model, **info, **row) for row in result)
    window = frame[frame["year"].between(*policy["window"])]
    if mode == "state_rate_pooled":
        # Use the same full study-period donor pool in the plot window and the regression.
        main = d.loc[window.index]
    else:
        main, counts, lo, hi, _ = outcome_sample(window, columns, mode)
    result = dict(analysis="annual_gap_change", term="post_minus_pre",
                  **coverage(main, counts.loc[main.index, "omitted"].eq(0)))
    if len(main.groupby(["year", "policy_state"])) != 2 * (policy["window"][1] - policy["window"][0] + 1):
        result["status"] = "missing annual group"
    else:
        weight = weights_for_change(main)
        if mode in INTERVAL_METHODS:
            result["lower"], result["upper"] = extrema(weight, lo, hi)
        else:
            result["estimate"] = weight @ main["mortality_rate"].to_numpy()
    return [result, *rows]


def run(panel, out):
    out.mkdir(parents=True, exist_ok=True)
    results, annual, reported = [], [], []
    for name, policy in POLICIES.items():
        treated = policy["state"]
        design = models.build_design(panel, treated)
        plot_window = design[design["year"].between(*policy["window"])]
        for group in ("state", "policy_state"):
            annual.append(annual_ranges(plot_window, [D1, D4], group).assign(case=treated, grouping=group))
        for state, frame in plot_window.groupby("state"):
            exact_d1 = frame[D1].notna()
            exact_both = frame[[D1, D4]].notna().all(axis=1)
            full = exact_d1.groupby(frame["fips"]).transform("all")
            reported.append(dict(case=treated, state=state, counties=frame.fips.nunique(),
                                 county_years=len(frame), population_years=frame.population.sum(),
                                 fixed_d1_counties=frame.loc[full, "fips"].nunique(),
                                 fixed_d1_population_share=frame.loc[full, "population"].sum()/frame.population.sum(),
                                 d1_observed=exact_d1.sum(), d4_observed=frame[D4].count(),
                                 both_observed=exact_both.sum(),
                                 available_d1_population_share=frame.loc[exact_d1, "population"].sum()/frame.population.sum(),
                                 both_observed_population_share=frame.loc[exact_both, "population"].sum()/frame.population.sum(),
                                 reported_d1_count=frame[D1].sum(), reported_d4_count=frame[D4].sum()))
        for endpoint, columns in [("D1", [D1]), ("D1+D4", [D1, D4])]:
            for keep_md in ([True, False] if treated == "FL" else [True]):
                use = design if keep_md else design[design["state"].ne("MD")]
                for mode in ("bounds", "state_rate_partial", "state_rate_pooled",
                             "uniform_imputed", "available", "fixed"):
                    for result in fit_scenario(use, columns, mode, policy):
                        results.append(dict(case=treated, endpoint=endpoint, method=mode,
                                            comparison_states=",".join(s for s in policy["controls"]
                                                                       if keep_md or s != "MD"), **result))
    pd.DataFrame(results).to_csv(out / "mortality_sensitivity_results.csv", index=False, float_format="%.10g")
    pd.concat(annual, ignore_index=True).to_csv(out / "mortality_annual_bounds.csv", index=False, float_format="%.10g")
    pd.DataFrame(reported).to_csv(out / "mortality_reporting_coverage.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Verify against original WONDER TXT extracts. Defaults to the archived panel.")
    parser.add_argument("--output-dir", type=Path, default=OUT)
    args = parser.parse_args()
    run(load_counts(args.source_dir), args.output_dir)
