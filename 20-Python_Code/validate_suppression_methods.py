"""Compare full-roster mortality bounds with reported-state-rate imputation."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from mortality_analysis import (
    D1, D4, OUT, REPO, SEED, SUPPRESSED_MAX, annual_ranges, intent_cells,
    load_counts, models, state_rate_predictions, weights_for_change,
)
from plots import POLICIES

N_REPETITIONS = 100
STATE_BENCHMARK = REPO / "00-Source_Data" / "wonder_d1_d4_state_year.csv"


def holdout(cells, truth, cutoff, repetition):
    # Withhold every count below the simulated release threshold before computing rates.
    hidden = truth.lt(cutoff)
    exercise = cells.assign(deaths=truth.mask(hidden))
    estimates, _ = state_rate_predictions(exercise, cutoff=cutoff)
    held = exercise.loc[hidden, ["state", "intent", "year", "population"]].copy()
    held["truth"] = truth[hidden]
    held["error"] = estimates[hidden] - truth[hidden]
    held["covered"] = held["truth"].between(0, cutoff - 1)
    held["repetition"] = repetition
    return held


def holdout_metrics(held, cutoff, experiment):
    held = held.copy()
    held["county_population"] = pd.cut(held["population"], [0, 25_000, 100_000, np.inf],
                                       labels=["under 25k", "25k to under 100k", "100k or more"],
                                       right=False)
    groups = [("all", "all", held)]
    for dimension in ("state", "year", "intent", "county_population"):
        groups.extend((dimension, str(level), group)
                      for level, group in held.groupby(dimension, observed=True))
    rows = []
    for dimension, level, group in groups:
        error = group["error"]
        scored = group.loc[error.notna()]
        totals = scored.groupby(["repetition", "state", "year", "intent"])["error"].sum()
        rows.append(dict(
            section="holdout", experiment=experiment, stratum=dimension, level=level,
            cutoff=cutoff, repetitions=held["repetition"].nunique(), masked_cells=len(group),
            predicted_cells=error.count(), prediction_coverage=error.notna().mean(),
            mae=error.abs().mean(), rmse=np.sqrt(error.pow(2).mean()), bias=error.mean(),
            aggregate_mae=totals.abs().mean(), aggregate_bias=totals.mean(),
            bounds_coverage=group["covered"].mean(), bounds_width=cutoff - 1,
        ))
    return rows


def validate_holdouts(cells):
    observed = cells.loc[cells["deaths"].notna()].copy()
    rows = []
    for cutoff in (20, 30):
        held = holdout(observed, observed["deaths"], cutoff, repetition=0)
        rows.extend(holdout_metrics(held, cutoff, f"released_counts_below_{cutoff}"))
    rng = np.random.default_rng(SEED)
    for fraction in (0.25, 0.50):
        samples = []
        for replicate in range(N_REPETITIONS):
            truth = pd.Series(rng.binomial(observed["deaths"].astype(int), fraction),
                              index=observed.index)
            samples.append(holdout(observed, truth, SUPPRESSED_MAX + 1, replicate))
        rows.extend(holdout_metrics(pd.concat(samples), SUPPRESSED_MAX + 1,
                                    f"thinned_{fraction:.2f}"))
    return rows


def actual_diagnostics(cells):
    d = cells.copy()
    prediction, expected = state_rate_predictions(d)
    omitted = d["deaths"].isna()
    d["omitted"] = omitted
    d["donor_pop"] = d["population"].where(~omitted, 0)
    d["supported"] = omitted & prediction.notna()
    d["capped"] = omitted & np.floor(expected).gt(SUPPRESSED_MAX)
    d["rounding_loss"] = (expected - np.floor(expected)).where(d["supported"])
    d["capping_loss"] = (np.floor(expected) - prediction).where(d["supported"])
    summary = d.groupby(["state", "year", "intent"], as_index=False).agg(
        county_years=("fips", "size"), population=("population", "sum"),
        donor_population=("donor_pop", "sum"), omitted_cells=("omitted", "sum"),
        predicted_cells=("supported", "sum"), capped_cells=("capped", "sum"),
        mean_rounding_loss=("rounding_loss", "mean"), mean_capping_loss=("capping_loss", "mean"),
    )
    summary["donor_population_share"] = summary["donor_population"] / summary["population"]
    return summary.assign(section="observed_support")


def state_comparison(panel, benchmark):
    harmonized = annual_ranges(panel, [D1, D4], "state")
    cells = intent_cells(panel, [D1, D4])
    pred, expected = state_rate_predictions(cells)
    pool, _ = state_rate_predictions(cells, pooled_fallback=True)
    complete = cells["deaths"].fillna(pool)
    if complete.isna().any():
        raise ValueError("The state-level fallback requires released donors for all states and intents.")
    fills = cells.assign(available=cells["deaths"].fillna(pred), pooled=complete,
                         projected=expected)
    sums = fills.groupby(["state", "year"], as_index=False).agg(
        b_partial_low=("available", "sum"),
        b_partial_unknown=("available", lambda x: x.isna().sum()),
        b_pooled=("pooled", "sum"),
        reported_rate_projection=("projected", lambda x: x.sum(min_count=len(x))),
    )
    sums["b_partial_high"] = sums["b_partial_low"] + SUPPRESSED_MAX * sums["b_partial_unknown"]
    annual = harmonized.merge(sums, on=["state", "year"], validate="one_to_one")
    annual["a_count_low"] = annual["reported_deaths"]
    annual["a_count_high"] = annual["a_count_low"] + SUPPRESSED_MAX * annual["omitted_cells"]
    annual = annual.merge(benchmark, on=["state", "year"], how="left", validate="one_to_one")
    truth = annual["benchmark_deaths"]
    if truth.isna().any():
        raise ValueError("The separate WONDER release must cover every state-year.")
    annual["a_covers_benchmark"] = truth.between(annual["a_count_low"], annual["a_count_high"])
    annual["b_partial_covers_benchmark"] = truth.between(annual["b_partial_low"], annual["b_partial_high"])
    annual["b_pooled_error"] = annual["b_pooled"] - truth
    annual["b_pooled_rate_error"] = annual["b_pooled_error"] / annual["population"] * 100_000
    annual["reported_rate_projection_error"] = annual["reported_rate_projection"] - truth
    return annual.assign(section="state_year")


def benchmark_metrics(annual):
    groups = [("all", annual), *annual.groupby("state")]
    rows = []
    for label, group in groups:
        error = group["b_pooled_error"]
        rows.append(dict(section="benchmark_summary", level=label, state_years=len(group),
                         bounds_coverage=group["a_covers_benchmark"].mean(),
                         partial_coverage=group["b_partial_covers_benchmark"].mean(),
                         bounds_width=(group["a_count_high"] - group["a_count_low"]).mean(),
                         mae=error.abs().mean(), rmse=np.sqrt(error.pow(2).mean()), bias=error.mean(),
                         rate_mae=group["b_pooled_rate_error"].abs().mean(),
                         rate_bias=group["b_pooled_rate_error"].mean()))
    return rows


def benchmark_contrasts(annual):
    rows = []
    for policy in POLICIES.values():
        case = policy["state"]
        d = models.build_design(annual, case)
        rate = d["benchmark_deaths"] / d["population"] * 100_000
        window = d["year"].between(*policy["window"])
        descriptive = weights_for_change(d.loc[window]) @ rate[window]
        # Specification 2 covariates vary only by group-year. State aggregates
        # give the same point contrast as population-weighted county data.
        x = np.column_stack([np.ones(len(d)), d[models.SPEC2_TERMS]])
        sqrt_w = np.sqrt(d["population"].to_numpy())
        beta = np.linalg.lstsq(x * sqrt_w[:, None], rate * sqrt_w, rcond=None)[0]
        three_year = beta[5] + 3 * beta[7]
        for term, estimate in [("post_minus_pre", descriptive), ("three_year_gap", three_year)]:
            rows.append(dict(section="benchmark_contrast", case=case, term=term, estimate=estimate))
    return rows


def plot_comparison(annual, destination):
    import matplotlib.pyplot as plt
    from plots import CONTROL_COLOR, TREAT_COLOR, finish, policy_line

    fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.15), sharey=True)
    cols = ["a_count_low", "a_count_high", "b_pooled", "benchmark_deaths", "population"]
    for ax, (name, policy) in zip(axes, POLICIES.items()):
        data = annual.loc[annual["state"].isin([policy["state"], *policy["controls"]])
                          & annual["year"].between(*policy["window"])].copy()
        data["treated"] = data["state"].eq(policy["state"])
        total = data.groupby(["year", "treated"])[cols].sum()
        rate = total[cols[:-1]].div(total["population"], axis=0).mul(100_000).unstack("treated")
        low = rate["a_count_low"][True] - rate["a_count_high"][False]
        high = rate["a_count_high"][True] - rate["a_count_low"][False]
        point = rate["b_pooled"][True] - rate["b_pooled"][False]
        reference = rate["benchmark_deaths"][True] - rate["benchmark_deaths"][False]
        ax.fill_between(rate.index, low, high, color=CONTROL_COLOR, alpha=.24, label="Full-county bounds")
        ax.plot(rate.index, point, "o--", color=TREAT_COLOR, markersize=3, label="State-rate fill with fallback")
        ax.plot(rate.index, reference, "s-", color="#2E5878", markersize=3, label="Published state totals")
        ax.axhline(0, color="#777777", linewidth=.8)
        ax.set_xticks(rate.index)
        ax.set_title(name, loc="left", fontweight="semibold")
        policy_line(ax, policy["year"], label=False)
    axes[0].set_ylabel("Deaths per 100,000 residents")
    axes[1].legend(loc="lower right")
    finish(fig, destination, "Annual mortality gap between treated and comparison states",
           note="D1 + D4. The bands reflect withheld counts. Vertical lines mark policy years.",
           source="Source: CDC WONDER county extract and separate state totals, Census population estimates.")


def main(source, benchmark, out, figure):
    panel = load_counts(source)
    cells = intent_cells(panel, [D1, D4])
    annual = state_comparison(panel, pd.read_csv(benchmark))
    results = [*validate_holdouts(cells), *benchmark_metrics(annual), *benchmark_contrasts(annual)]
    result = pd.concat([pd.DataFrame(results), actual_diagnostics(cells), annual],
                       ignore_index=True)
    out.mkdir(parents=True, exist_ok=True)
    result.to_csv(out / "suppression_method_comparison.csv", index=False, float_format="%.10g")
    figure.parent.mkdir(parents=True, exist_ok=True)
    plot_comparison(annual, figure)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Verify against original WONDER TXT extracts. Defaults to the archived panel.")
    parser.add_argument("--benchmark", type=Path, default=STATE_BENCHMARK)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    parser.add_argument("--figure", type=Path,
                        default=REPO / "30-Exported_Files/figures/mortality/suppression_methods.png")
    args = parser.parse_args()
    main(args.source_dir, args.benchmark, args.output_dir, args.figure)
