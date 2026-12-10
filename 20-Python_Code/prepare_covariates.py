"""Prepare Census PEP population and SAIPE SNAP inputs for the study states."""

import argparse
from pathlib import Path

import pandas as pd

from pipeline_utils import ROOT, STATES, check_keys, write_parquet

PEP_BASE = "https://www2.census.gov/programs-surveys/popest/datasets"
PEP_FILES = (
    ("2000-2010/intercensal/county/co-est00int-alldata-{fips}.csv", dict(zip(range(8, 12), range(2006, 2010))), 99),
    ("2010-2019/counties/asrh/cc-est2019-alldata-{fips}.csv", dict(zip(range(3, 9), range(2010, 2016))), 0),
)
RACE_CODES = {"white": "WA", "black": "BA", "native": "IA", "asian": "AA",
              "pacific": "NA", "two_plus": "TOM", "hispanic": "H"}
STUDY_YEARS = set(range(2006, 2016))


def load_pep(pep_dir):
    frames = []
    for state, fips in STATES.items():
        for template, years, all_ages in PEP_FILES:
            path = template.format(fips=fips)
            url = f"{PEP_BASE}/{path}"
            local = pep_dir / Path(path).name if pep_dir else None
            raw = pd.read_csv(local if local and local.is_file() else url, encoding="latin-1",
                              dtype={"STATE": "string", "COUNTY": "string"})
            selected = raw.loc[raw.AGEGRP.eq(all_ages) & raw.YEAR.isin(years)]
            frame = pd.DataFrame({
                "county_fips": selected.STATE.str.zfill(2) + selected.COUNTY.str.zfill(3),
                "state_abbreviation": state,
                "county": selected.CTYNAME,
                "year": selected.YEAR.map(years),
                "total_pop": selected.TOT_POP,
            })
            for race, code in RACE_CODES.items():
                frame[f"{race}_pop"] = selected[f"{code}_MALE"] + selected[f"{code}_FEMALE"]
            frames.append(frame)
    pep = pd.concat(frames, ignore_index=True).sort_values(["county_fips", "year"])
    check_keys(pep.rename(columns={"county_fips": "fips", "state_abbreviation": "state"}))
    if set(pep.state_abbreviation) != set(STATES) or not pep.groupby("county_fips").year.agg(set).eq(STUDY_YEARS).all():
        raise ValueError("PEP did not yield a balanced county panel for all configured states.")
    return pep


def load_snap(source, pep):
    raw = pd.read_csv(source, dtype="string", encoding="utf-8-sig")
    year_cols = [f"July {year}" for year in sorted(STUDY_YEARS)]
    raw = raw.rename(columns={"State FIPS code": "state_fips", "County FIPS code": "county_code", "Name": "name"})
    raw["county_fips"] = raw.state_fips.str.strip().str.zfill(2) + raw.county_code.str.strip().str.zfill(3)
    raw = raw.loc[raw.county_fips.isin(pep.county_fips), ["county_fips", "name", *year_cols]]
    snap = raw.melt(id_vars=["county_fips", "name"], var_name="year", value_name="snap_recipients")
    snap["year"] = snap.year.str.removeprefix("July ").astype(int)
    snap["snap_recipients"] = pd.to_numeric(snap.snap_recipients.str.replace(",", "").str.strip(), errors="coerce")
    out = pep[["county_fips", "state_abbreviation", "year"]].merge(snap, on=["county_fips", "year"],
                                                                    how="left", validate="one_to_one")
    return out[["county_fips", "state_abbreviation", "name", "year", "snap_recipients"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snap-input", required=True, help="Path or URL for the Census SAIPE county SNAP CSV")
    parser.add_argument("--pep-dir", type=Path, help="Optional folder containing the Census PEP source CSVs")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "10-Clean_Data")
    args = parser.parse_args()
    pep = load_pep(args.pep_dir)
    snap = load_snap(args.snap_input, pep)
    write_parquet(pep, args.output_dir / "pep_county_race_2006_2015.parquet",
                  {"source": "U.S. Census Bureau Population Estimates Program", "source_base_url": PEP_BASE})
    write_parquet(snap, args.output_dir / "saipe_snap_2006_2015.parquet",
                  {"source": "U.S. Census Bureau SAIPE county SNAP model inputs", "period": "July"})
    print(f"Prepared {len(pep):,} PEP and SNAP county-years. SNAP values missing: {snap.snap_recipients.isna().sum()}.")


if __name__ == "__main__":
    main()
