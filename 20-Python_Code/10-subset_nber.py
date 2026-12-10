import pandas as pd
from states import STUDY_FIPS, STATE_NAMES

study_abbrs = list(STUDY_FIPS.values())
study_names = [STATE_NAMES[a] for a in study_abbrs]
name_to_abbr = {name: abbr for abbr, name in STATE_NAMES.items()}

nber = pd.read_csv(
    "00-Source_Data/nber.csv",
    dtype={"fipsstatecode": str, "fipscountycode": str, "county_fips": str},
)

# print col names to find desired columns
# for col in nber:
#    print(col)

# lists of various desired values
desired_cols_nber = [
    "statename",
    "state_abbreviation",
    "fipsstatecode",
    "countycountyequivalent",
    "fipscountycode",
    "county_fips",
]

# keep rows that match on either the abbreviation or the full name
in_study = nber["state_abbreviation"].isin(study_abbrs) | nber["statename"].isin(
    study_names
)
nber_clean = nber.loc[in_study, desired_cols_nber].copy()

# count empty cells before filling
empty = nber_clean.isna() | nber_clean.astype(str).apply(lambda s: s.str.strip() == "")
print("empty cells before filling:\n", empty.sum())

# fill missing codes and names
fips5 = (
    pd.to_numeric(nber_clean["county_fips"], errors="coerce")
    .astype("Int64")
    .astype(str)
    .str.zfill(5)
)

# reduced dataset
nber_clean = nber.loc[in_study, desired_cols_nber].copy()

nber_clean["fipsstatecode"] = nber_clean["fipsstatecode"].fillna(fips5.str[:2])
nber_clean["fipscountycode"] = nber_clean["fipscountycode"].fillna(fips5.str[2:])
nber_clean["statename"] = nber_clean["statename"].fillna(
    nber_clean["state_abbreviation"].map(STATE_NAMES)
)

# fill missing codes and names
fips5 = (
    pd.to_numeric(nber_clean["county_fips"], errors="coerce")
    .astype("Int64")
    .astype(str)
    .str.zfill(5)
)

# export to parquet in clean data folder
nber_clean.to_parquet("10-Clean_Data/nber.parquet")

print("nber subset complete!")
