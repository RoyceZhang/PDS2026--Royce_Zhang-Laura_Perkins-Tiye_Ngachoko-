"""State FIPS codes and the comparison groups for the study."""

# fmt: off
STATE_FIPS = {
    "01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA",
    "08": "CO", "09": "CT", "10": "DE", "11": "DC", "12": "FL",
    "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN",
    "19": "IA", "20": "KS", "21": "KY", "22": "LA", "23": "ME",
    "24": "MD", "25": "MA", "26": "MI", "27": "MN", "28": "MS",
    "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH",
    "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND",
    "39": "OH", "40": "OK", "41": "OR", "42": "PA", "44": "RI",
    "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT",
    "50": "VT", "51": "VA", "53": "WA", "54": "WV", "55": "WI",
    "56": "WY",
}

STATE_NAMES = {
    "AL": "Alabama",        "AK": "Alaska",         "AZ": "Arizona",
    "AR": "Arkansas",       "CA": "California",     "CO": "Colorado",
    "CT": "Connecticut",    "DE": "Delaware",       "DC": "District of Columbia",
    "FL": "Florida",        "GA": "Georgia",        "HI": "Hawaii",
    "ID": "Idaho",          "IL": "Illinois",       "IN": "Indiana",
    "IA": "Iowa",           "KS": "Kansas",         "KY": "Kentucky",
    "LA": "Louisiana",      "ME": "Maine",          "MD": "Maryland",
    "MA": "Massachusetts",  "MI": "Michigan",       "MN": "Minnesota",
    "MS": "Mississippi",    "MO": "Missouri",       "MT": "Montana",
    "NE": "Nebraska",       "NV": "Nevada",         "NH": "New Hampshire",
    "NJ": "New Jersey",     "NM": "New Mexico",     "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota",   "OH": "Ohio",
    "OK": "Oklahoma",       "OR": "Oregon",         "PA": "Pennsylvania",
    "RI": "Rhode Island",   "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee",      "TX": "Texas",          "UT": "Utah",
    "VT": "Vermont",        "VA": "Virginia",       "WA": "Washington",
    "WV": "West Virginia",  "WI": "Wisconsin",      "WY": "Wyoming",
}
# fmt: on

# treated state -> [treated state, comparison states...]
STUDY_GROUPS = {
    "FL": ["FL", "NC", "AZ", "VA"],
    "WA": ["WA", "AZ", "SC", "CA"],
}

# every state either analysis needs, as {fips: abbr} and {abbr: name}
STUDY_ABBRS = set().union(*STUDY_GROUPS.values())
STUDY_FIPS = {code: abbr for code, abbr in STATE_FIPS.items() if abbr in STUDY_ABBRS}
STUDY_NAMES = {abbr: name for abbr, name in STATE_NAMES.items() if abbr in STUDY_ABBRS}

# palette in a fixed order; the first study state gets the first color, and so on
PALETTE = [
    "#2a78d6",  # blue
    "#eb6834",  # orange
    "#1baf7a",  # aqua
    "#eda100",  # yellow
    "#e87ba4",  # magenta
    "#008300",  # green
    "#6250d6",  # violet
    "#e34948",  # red
]

# study states in order: treated states first, then comparisons as listed, no repeats
STUDY_ORDER = list(
    dict.fromkeys(
        [treated for treated in STUDY_GROUPS]
        + [st for group in STUDY_GROUPS.values() for st in group]
    )
)

STATE_COLORS = dict(zip(STUDY_ORDER, PALETTE))


def main():
    assert len(STATE_FIPS) == 51  # 50 states + DC
    assert set(STATE_NAMES) == set(
        STATE_FIPS.values()
    ), "STATE_NAMES and STATE_FIPS don't match"
    assert STUDY_ABBRS <= set(STATE_FIPS.values()), "typo in STUDY_GROUPS"
    print(list(STUDY_FIPS.values()))
    assert len(STUDY_ORDER) <= len(
        PALETTE
    ), f"{len(STUDY_ORDER)} states but only {len(PALETTE)} colors"
    print(STATE_COLORS)


if __name__ == "__main__":
    main()
