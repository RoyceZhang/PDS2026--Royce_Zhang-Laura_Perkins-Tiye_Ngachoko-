"""Find SNAP and population rows that don't match on county_fips + year."""

import sys
from pathlib import Path

import pandas as pd

# project folders, found from this file's location so it runs from anywhere
TESTS_DIR = Path(__file__).resolve().parent  # 20-Python_Code/00-Tests
CODE_DIR = TESTS_DIR.parent  # 20-Python_Code
ROOT = CODE_DIR.parent  # project root
DATA_DIR = ROOT / "10-Clean_Data"

sys.path.insert(0, str(CODE_DIR))  # so "states.py" one folder up can be imported
from states import STUDY_FIPS  # noqa: E402

KEYS = ["county_fips", "year"]


def load():
    pep = pd.read_parquet(DATA_DIR / "pep_county_race_2006_2015.parquet")
    snap = pd.read_parquet(DATA_DIR / "saipe_snap_2006_2015.parquet")
    return pep, snap


def check_states(pep, snap):
    """Is every study state present in both files?"""
    study = set(STUDY_FIPS.values())
    for name, df in [("pep", pep), ("snap", snap)]:
        present = set(df["state_abbreviation"])
        print(
            f"{name}: missing {sorted(study - present) or 'none'}, "
            f"extra {sorted(present - study) or 'none'}"
        )


def check_counties(pep, snap):
    """County counts per state in each file."""
    counts = pd.DataFrame(
        {
            "pep": pep.groupby("state_abbreviation")["county_fips"].nunique(),
            "snap": snap.groupby("state_abbreviation")["county_fips"].nunique(),
        }
    )
    counts["difference"] = counts["snap"] - counts["pep"]
    print(counts)


def unmatched(left, right, left_name, right_name, label_col):
    """Rows in `left` with no county-year match in `right`."""
    check = left.merge(right[KEYS], on=KEYS, how="left", indicator=True)
    missing = check[check["_merge"] == "left_only"]
    print(f"\n{len(missing)} {left_name} rows with no match in {right_name}")
    if len(missing):
        print(
            missing.groupby(["state_abbreviation", "county_fips", label_col])[
                "year"
            ].agg(["min", "max", "count"])
        )


def check_years(df, name):
    """Counties that don't have all 10 years."""
    years = df.groupby("county_fips")["year"].nunique()
    short = years[years != 10]
    print(f"\n{name}: {len(short)} counties without all 10 years")
    if len(short):
        print(short)


def main():
    pep, snap = load()

    print("=== States ===")
    check_states(pep, snap)

    print("\n=== Counties per state ===")
    check_counties(pep, snap)

    print("\n=== Unmatched county-years ===")
    unmatched(snap, pep, "SNAP", "population", "name")
    unmatched(pep, snap, "population", "SNAP", "county")

    print("\n=== Years per county ===")
    check_years(pep, "pep")
    check_years(snap, "snap")


if __name__ == "__main__":
    main()
