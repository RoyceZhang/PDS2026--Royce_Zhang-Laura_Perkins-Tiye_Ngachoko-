"""Check the submission datasets and regenerate the concise quality report."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from clean_arcos import reconcile
from pipeline_utils import CONTROL_STATES, ROOT, RACES, STATES, check_keys, read_metadata, read_table


def validate(directory, report_path):
    county = read_table(directory / "arcos_county_year.parquet")
    drug = read_table(directory / "arcos_county_year_drug.parquet")
    panel = read_table(directory / "merged_county_year.parquet")
    d1 = read_table(directory / "merged_county_year_unintentional.parquet")
    pep = read_table(directory / "pep_county_race_2006_2015.parquet")
    metadata = read_metadata(directory / "arcos_county_year.parquet")
    if metadata.get("scope") != "full_input" or metadata.get("buyer_scope") != "patient-facing":
        raise ValueError("A full-input patient-facing ARCOS dataset is required.")
    check_keys(county)
    check_keys(drug, ("fips", "year", "drug_name"))
    expected_years = set(range(2006, 2016))
    if set(county.state) != set(STATES) or not county.groupby("state").year.agg(set).eq(expected_years).all():
        raise ValueError("ARCOS is missing a configured state or study year.")
    reconcile(drug, county)
    keys = ["fips", "year"]
    roster = pep.rename(columns={"county_fips": "fips"})[keys].sort_values(keys).reset_index(drop=True)
    for frame in [panel, d1]:
        check_keys(frame)
        if set(frame.state) != set(STATES) or not frame.groupby("fips").year.agg(set).eq(expected_years).all():
            raise ValueError("Unexpected county-year coverage for the configured states.")
        pd.testing.assert_frame_equal(frame[keys].sort_values(keys).reset_index(drop=True), roster, check_dtype=False)
        if not frame.population.gt(0).all():
            raise ValueError("Invalid population denominator.")
        for result, expected in [(frame.mme_per_capita, frame.total_mme / frame.population),
                                 (frame.overdose_death_rate, frame.overdose_deaths / frame.population * 100000),
                                 (frame.snap_rate, frame.snap_recipients / frame.population)]:
            np.testing.assert_allclose(result, expected, equal_nan=True)
        for race in RACES:
            np.testing.assert_allclose(frame[race + "_share"], frame[race + "_pop"] / frame.population)
        race_total = frame[[r + "_pop" for r in RACES if r != "hispanic"]].sum(axis=1)
        np.testing.assert_allclose(race_total, frame.population)
        np.testing.assert_allclose(frame.labor_force, frame.employed + frame.unemployed)
    np.testing.assert_allclose(d1.overdose_deaths, d1.unintentional_overdose_deaths, equal_nan=True)
    np.testing.assert_allclose(panel.overdose_deaths, panel[[r + "_overdose_deaths" for r in
                               ["unintentional", "suicide", "homicide", "undetermined"]]].sum(axis=1, min_count=4), equal_nan=True)
    missing = panel.loc[panel.total_mme.isna(), ["state", "county", "year"]]
    incomplete = panel.loc[panel.total_mme_observed_records.lt(panel.shipment_records)]
    incomplete_details = "\n".join(
        f"- {row.county}, {row.state}, {row.year}: {row.total_mme_observed_records:,.0f} of {row.shipment_records:,.0f} records had MME."
        for row in incomplete.itertuples(index=False)
    ) or "None."
    coverage = "\n".join(f"| {state} | {g.fips.nunique()} | {len(g)} | {g.total_mme.isna().sum()} | {g.unintentional_overdose_deaths.notna().sum()} |"
                         for state, g in panel.groupby("state"))
    absence = "\n".join(f"- {county_name}, {state}: {', '.join(str(int(y)) for y in group.year)}"
                         for (state, county_name), group in missing.groupby(["state", "county"]))
    controls = "\n".join(f"- {state}: {', '.join(comparisons)}" for state, comparisons in CONTROL_STATES.items())
    # Reported unintentional (D1) vs. undetermined-intent (D4) overdose deaths by state.
    # Some states (notably Maryland) coded many overdose deaths as "undetermined intent",
    # so a D1-only death rate understates their overdoses. Sums are lower bounds (suppression).
    intent = panel.groupby("state")[["unintentional_overdose_deaths", "undetermined_overdose_deaths"]].sum(min_count=1)
    intent_rows = "\n".join(
        f"| {state} | {row.unintentional_overdose_deaths:,.0f} | {row.undetermined_overdose_deaths:,.0f} | "
        f"{row.undetermined_overdose_deaths / (row.unintentional_overdose_deaths + row.undetermined_overdose_deaths):.0%} |"
        if row.notna().all() else f"| {state} | {row.unintentional_overdose_deaths} | {row.undetermined_overdose_deaths} | n/a |"
        for state, row in intent.iterrows())
    covariate_gaps = panel.loc[panel.unemployment_rate.isna() | panel.snap_recipients.isna()]
    covariates = "\n".join(
        f"- {county_name}, {state}: {', '.join(str(int(y)) for y in group.year)}"
        for (state, county_name), group in covariate_gaps.groupby(["state", "county"])
    ) or "None."
    report = f"""# Data quality report

## Actual datasets

- Both merged panels: **{len(panel):,} rows × {len(panel.columns)} columns**.
- ARCOS county-year table: {len(county):,} rows; county-year-drug table:
  {len(drug):,} rows, {drug.drug_name.nunique()} drugs.
- ARCOS full stream: {metadata['source_records']:,} records.

Control states used to build the panel:

{controls}

| State | Counties | Panel rows | Missing shipment totals | D1 observed |
|---|---:|---:|---:|---:|
{coverage}

## Checks passed

Five-digit text FIPS, unique county-year/drug keys, lowercase columns, valid
state/FIPS agreement, positive denominators, unchanged panel row counts,
drug/county quantities and observation-count reconciliation, rate formulas,
race-alone sums, and LAUS labor-force identity passed. Hispanic ethnicity was
not added to race-alone totals. Missing unemployment rates:
{panel.unemployment_rate.isna().sum()}; missing SNAP counts:
{panel.snap_recipients.isna().sum()}.

County-years with unavailable LAUS or SNAP values:

{covariates}

## Missing and unmatched shipments

Transaction-weighted FIPS match: {metadata['matched_transaction_fraction']:.8%};
net-MME match: {metadata['matched_net_mme_fraction']:.8%}.
{metadata.get('unmatched_groups', 0)} unmatched groups represent
{metadata.get('unmatched_records', 0)} source transactions. Their aggregate
values are retained in the ARCOS Parquet metadata; no county was guessed.

County-years without an eligible shipment observation remain NaN:
{absence}

County-year shipment sums with partially observed MME:

{incomplete_details}

Missing dosage-unit measurements remain missing. Dosage units cover multiple
forms of medication. The panel retains all PEP county-years.

## Mortality limitation

Strict all-intents totals observed: {panel.overdose_deaths.notna().sum()}.
The source omits small and zero counts separately for D1–D4. An omitted category
cannot be assumed zero, so exact totals remain NaN when components are missing.
The reported-component sum is a lower bound, not an exact total.

The explicitly labeled D1 alternative has {d1.overdose_deaths.notna().sum():,}
observed unintentional **drug-overdose** counts. It is a separate endpoint and
has not been selected as the group's final outcome. These data are not
opioid-specific. Suppression-related selection remains a modeling concern.

### Unintentional vs. undetermined intent

The figures use unintentional (D1) deaths only. Maryland's D1 rate looks unusually low
(about 2 per 100,000 in our figures, versus 10+ in the other states). A likely reason is
that Maryland classified many drug-overdose deaths as undetermined intent (D4); the table
below shows how the reported deaths split. Reported deaths 2006–2015 (lower bounds,
small counts suppressed):

| State | D1 unintentional | D4 undetermined | D4 share |
|---|---:|---:|---:|
{intent_rows}

Treat Maryland's D1 death results with caution.

## Validation scope

The county roster comes from the Census PEP input. The two merged panels
reconcile to that roster and cover the same ten years for each county. ARCOS
shipment records and observed-measurement counts reconcile between the drug
and county tables.

No raw ZIP, checkpoints, run logs, or external JSON audits are required by the
submission. Provenance is embedded in Parquet. The data remain subject to the
missingness and endpoint decisions above; validation does not imply that all
outcomes are complete or that the final statistical analysis is finished.
"""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report)
    print(f"Validated {panel.shape}; drug rows={len(drug):,}; wrote {report_path.name}.")


def self_test():
    """Exercise edge cases without opening the real ARCOS archive."""
    import tempfile
    from types import SimpleNamespace
    from clean_arcos import process
    from clean_mortality import clean_mortality
    from merge_data import load_arcos
    from pipeline_utils import apply_county_aliases, write_parquet

    aliases = pd.DataFrame({"state": ["MD", "MN", "RI"], "county_key": ["SAINTMARYS", "SAINTLOUIS", "SAINTMARYS"]})
    assert apply_county_aliases(aliases).county_key.tolist() == ["STMARYS", "STLOUIS", "SAINTMARYS"]

    raw = pd.DataFrame({
        "BUYER_STATE": ["RI"] * 3 + ["FL"] * 5,
        "BUYER_COUNTY": ["Newport"] * 3 + ["Saint Johns", "Saint Johns", None, "Saint Johns", "Saint Johns"],
        "BUYER_BUS_ACT": ["RETAIL PHARMACY"] * 4 + ["DISTRIBUTOR", "PRACTITIONER", "PRACTITIONER", "PRACTITIONER"],
        "TRANSACTION_CODE": ["S"] * 6 + ["R", "S"],
        "DRUG_NAME": ["OXYCODONE", "OXYCODONE", "MORPHINE"] + ["HYDROCODONE"] * 5,
        "TRANSACTION_DATE": ["2006-01-02"] * 7 + ["bad"],
        "MME": [100, -20, np.nan, 200, 1000, 5, 50, 50],
        "DOSAGE_UNIT": [10, -2, np.nan, 20, 100, 1, 5, 5],
        "CALC_BASE_WT_IN_GM": [0.1, -0.02, np.nan, 0.2, 1, 0.005, 0.05, 0.05],
    })
    crosswalk = pd.DataFrame({"fips": ["44005", "12109"], "state": ["RI", "FL"],
                              "county": ["Newport County", "St. Johns County"], "county_key": ["NEWPORT", "STJOHNS"]})
    args = SimpleNamespace(states=["RI", "FL"], start_year=2006, end_year=2006, date_format="%Y-%m-%d", max_chunks=None)
    drug, county, metadata = process([raw], args, crosswalk)
    split_drug, split_county, _ = process([raw.iloc[:1], raw.iloc[1:4], raw.iloc[4:]], args, crosswalk)
    pd.testing.assert_frame_equal(drug, split_drug, check_dtype=False)
    pd.testing.assert_frame_equal(county, split_county, check_dtype=False)
    assert county.set_index("fips").loc["44005", "total_mme"] == 80
    assert county.set_index("fips").loc["12109", "total_mme"] == 200
    assert drug.loc[drug.drug_name.eq("MORPHINE"), "total_mme"].isna().all()
    assert metadata["unmatched_records"] == 1
    try:
        check_keys(pd.concat([county, county]))
    except ValueError:
        pass
    else:
        raise AssertionError("Duplicate keys were accepted.")
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        sample = directory / "sample.parquet"
        write_parquet(county, sample, {"scope": "sample", "buyer_scope": "patient-facing"})
        try:
            load_arcos(sample)
        except ValueError:
            pass
        else:
            raise AssertionError("Sample data were accepted as a full run.")
        source = pd.DataFrame({"County Code": ["44005", "12109"], "Year": ["2006", "2006"],
                               "Drug/Alcohol Induced Cause Code": ["D1", "D1"], "Deaths": ["12", "20"]})
        source.to_csv(directory / "mortality.txt", sep="\t", index=False)
        population = crosswalk[["fips"]].copy(); population["year"] = 2006
        deaths, _, _ = clean_mortality(directory, population, 2006, 2006)
        assert deaths.overdose_deaths.isna().all()
        assert deaths.overdose_deaths_reported_lower_bound.tolist() == [12, 20]
    print("Focused self-checks passed: chunks, recipients, aliases, missing/negative values, duplicate keys, mortality, and sample rejection.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "10-Clean_Data")
    parser.add_argument("--report", type=Path, default=ROOT / "30-Exported_Files/data_quality_report.md")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        validate(args.data_dir, args.report)
