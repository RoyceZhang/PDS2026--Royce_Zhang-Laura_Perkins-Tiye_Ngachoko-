"""
Static figures for the opioid policy report.

Run from anywhere (all paths are relative to the repo root):
    python 20-Python_Code/plots.py 

Inputs (10-Clean_Data/):
    merged_county_year_unintentional.parquet   one row per county x year
    arcos_county_year_drug.parquet             one row per county x year x drug
Output: 30-Exported_Files/figures/  (mock figures go to figures/mock/)

Figures (report set)
    did_*              difference-in-differences (main result)                -> report body
    split_mme_per_capita_*_mme_per_capita
                       diff-in-diff split at the median 2009/2011 shipments     -> report body
    scatter_*          county change in shipments vs. change in deaths         -> report body
    prepost_*          treated state only                                     -> appendix
    controls_long_*    levels + index to pre-policy average, from 2006        -> appendix
    controls_detail_*  same, study window only                                -> appendix
    covariate_*        unemployment, treated vs. controls                     -> appendix
    drugs_by_state     exploratory: shipments by drug type
    (maps.py makes the before/after shipment maps)

Figures REMOVED from the code (team decision, Nov 2026) -- not used in the report:
    gap_*                         year-by-year gap: wide 95% bands, repeated the DiD plot
    controls_<state>_*            trend indexed to the first year: one odd year could distort it;
                                  replaced by controls_long_* / controls_detail_*
    split_mme_per_capita_*_deaths split by shipments for the deaths outcome: bands too wide
    split_snap_rate_*             split by SNAP rate: noisy, not required
    (maps.py) SNAP before/after maps and the death-coverage map -- see maps.py
If old PNGs with these names are still in 30-Exported_Files/figures/, they are leftovers.

Deaths = unintentional drug-overdose deaths (D1). Many county-years are suppressed,
so death figures use only counties observed in EVERY year of the window
(balanced panel); each figure's footnote reports how many counties / what share of people.

"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "10-Clean_Data" / "merged_county_year_unintentional.parquet"
DRUGS = REPO / "10-Clean_Data" / "arcos_county_year_drug.parquet"
OUT = REPO / "30-Exported_Files" / "figures"
FONT_DIR = Path(__file__).resolve().parent / "fonts" #added a custom font directory for the Source Sans 3 font - purely asthetic

# =============================================================================================
# TEAM DECISIONS -- edit here when the design changes
# =============================================================================================
# YOI = year of intervention (first "after" year). Windows: 3 years before, YOI + 3 after.
POLICIES = {
    "Florida": {"state": "FL", "year": 2010, "controls": ["RI", "MD", "PA"], "window": (2007, 2013)},
    "Washington": {"state": "WA", "year": 2012, "controls": ["CA", "MT", "MN"], "window": (2009, 2015)},
}
# Controls chosen by Royce's pre-trend matching (closest population-weighted MME, 2006 to YOI-1)
# after screening out states with overlapping opioid-supply policies; see the README.
# WA: MN replaces HI (team decision) -- more counties and reported deaths than HI.
# NOTE (draft): California updated its opioid prescribing guidelines in 2014, inside WA's
# 2009-2015 window. Kept as a control for now; flagged in the README limitations.

# How counties are combined into one line per group:
#   "state"      -> each state counts equally (counties population-weighted WITHIN their state),
#                   so no single large control state dominates the control line  [team choice]
#   "population" -> every county weighted by population (large states dominate)
WEIGHTING = "state"

SHIP = "mme_per_capita"                      # morphine mg equivalent per person per year
DEATH = "unintentional_overdose_death_rate"  # D1 deaths per 100,000
OUTCOMES = {SHIP: "MME mg per person", DEATH: "Deaths per 100,000"}       # short axis labels
MEASURES = {SHIP: "Opioid shipments, morphine mg equivalent (MME) per person",  # full names
            DEATH: "Unintentional drug-overdose deaths per 100,000 people",     # for subtitles
            "unemployment_rate": "Unemployment rate (%)",
            "snap_rate": "SNAP recipients as a share of population"}
DEATH_OUTCOMES = {DEATH}
LABELS = {**OUTCOMES, "unemployment_rate": "Unemployment rate (%)",
          "snap_rate": "SNAP recipients (share of pop.)"}

# Data sources, printed at the bottom of every figure
SOURCES = {SHIP: "DEA ARCOS via The Washington Post",
           DEATH: "CDC/NCHS Vital Statistics (course extract)",
           "population": "Census Population Estimates",
           "unemployment_rate": "BLS Local Area Unemployment Statistics",
           "snap_rate": "Census SAIPE"}


def source_line(*cols):
    """'Source: A; B; C.' for the given columns; per-person measures also cite population."""
    names = [SOURCES[c] for c in cols if c in SOURCES]
    if any(c in (SHIP, DEATH, "snap_rate") for c in cols):
        names.append(SOURCES["population"])
    return "Source: " + "; ".join(dict.fromkeys(names)) + "."   # dict.fromkeys = de-duplicate


# =============================================================================================
# STYLE -- one place for fonts, sizes and colors
# =============================================================================================
# Font: Source Sans 3 is bundled in 20-Python_Code/fonts/ (SIL Open Font License, see OFL.txt)
# and loaded at run time, so nobody needs to install it. If the files are missing, matplotlib
# falls back to the next font in the list that exists on the computer.
FONTS = ["Source Sans 3", "Segoe UI", "Helvetica", "Arial", "DejaVu Sans"]

# Every text size used in the figures (points). Change here, not inside plot functions.
SIZE = {"title": 14, "subtitle": 10.5, "panel": 11, "label": 10, "tick": 9,
        "annot": 9, "note": 8}

# Colors
TREAT_COLOR = "#C0392B"     # treated state (FL or WA): red
CONTROL_COLOR = "#5D6D7E"   # pooled control states: grey
STATE_TONES = {             # one muted blue/grey tone per control state, same in every figure
    "RI": "#2E4A62", "MD": "#4F7C82", "PA": "#8FA9BF",      # Florida's controls
    "CA": "#6B6F9E", "MT": "#3F6E8C", "MN": "#9AA5B8"}      # Washington's controls
TEXT, SUBTLE, FAINT = "#222222", "#666666", "#9A9A9A"   #dark text, grey text, light grey


def setup_style():
    """Register the bundled font and apply shared look ('soft' axes: no top/right/left
    lines, light-grey bottom axis and tick marks, grey tick numbers, faint horizontal grid)."""
    for f in FONT_DIR.glob("*.ttf"):
        font_manager.fontManager.addfont(str(f))
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": FONTS,
        "font.size": SIZE["label"], "axes.titlesize": SIZE["panel"],
        "axes.labelsize": SIZE["label"], "xtick.labelsize": SIZE["tick"],
        "ytick.labelsize": SIZE["tick"], "legend.fontsize": SIZE["annot"],
        "text.color": TEXT, "axes.labelcolor": TEXT,
        # soft axes
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "axes.edgecolor": "#BDBDBD", "axes.linewidth": 0.8,
        "xtick.color": "#BDBDBD", "xtick.labelcolor": SUBTLE,
        "ytick.color": "#BDBDBD", "ytick.labelcolor": SUBTLE, "ytick.major.size": 0,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#EBEBEB",
        "grid.linewidth": 0.8, "axes.axisbelow": True,
        "legend.frameon": False,
        "figure.dpi": 110, "savefig.dpi": 200,
    })


setup_style()   # applied on import, so maps.py gets the same look


def finish(fig, path, title, subtitle=None, note=None, source=None):
    """Add the shared header (bold title + grey subtitle, top-left) and footer
    (notes + source, small grey), lay out the figure, save it and close it."""
    height = fig.get_size_inches()[1]
    header = (0.42 + (0.28 if subtitle else 0)) / height          # header height as a fraction
    fig.tight_layout(rect=(0, 0, 1, 1 - header))
    fig.text(0.01, 1 - 0.12 / height, title, ha="left", va="top",
             fontsize=SIZE["title"], fontweight="semibold", color=TEXT)
    if subtitle:
        fig.text(0.01, 1 - 0.44 / height, subtitle, ha="left", va="top",
                 fontsize=SIZE["subtitle"], color=SUBTLE)
    footer = "\n".join(t for t in (note, source) if t)
    if footer:
        fig.text(0.01, -0.01, footer, ha="left", va="top", fontsize=SIZE["note"], color=SUBTLE,
                 linespacing=1.4)
    fig.savefig(path, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print(f"  saved {path.relative_to(REPO) if path.is_relative_to(REPO) else path}")


def treated_or_tone(st, treated):
    return TREAT_COLOR if st == treated else STATE_TONES.get(st, CONTROL_COLOR)


# =============================================================================================
# DATA
# =============================================================================================
def make_mock(seed=0, states=("FL", "RI", "MD", "PA", "WA", "CA", "MT", "MN")):
    """Fake data with the merged file's column names, for the 8 study states."""
    rng = np.random.default_rng(seed)
    n = {"FL": 67, "RI": 5, "MD": 24, "PA": 67, "WA": 39, "CA": 58, "MT": 56, "MN": 87}
    rows, drug_rows = [], []
    for st in states:
        for c in range(n[st]):
            fips = f"{st}{c:03d}"
            pop = int(rng.lognormal(10.5, 1.1))
            mme0, dr0 = rng.normal(550, 80), rng.normal(10, 3)
            snap0 = np.clip(rng.normal(0.15, 0.05), 0.03, 0.4)
            shares = rng.dirichlet([8, 2, 0.5, 0.5])
            for yr in range(2006, 2016):
                t = yr - 2006
                bump = 1 + 2 * (snap0 - 0.15)                     # poorer counties respond more
                mme, dr = mme0 + 25 * t, dr0 + 0.5 * t
                if st == "FL" and yr >= 2010:
                    mme -= (120 + 40 * (yr - 2010)) * bump
                if st == "WA" and yr >= 2012:
                    mme -= (80 + 30 * (yr - 2012)) * bump
                mme *= rng.normal(1, 0.06)
                deaths = rng.poisson(max(dr, 0.5) * pop / 1e5)
                rows.append({
                    "fips": fips, "state": st, "county": f"County {c}", "year": yr,
                    "population": pop, "total_mme": mme * pop, SHIP: mme,
                    DEATH: deaths / pop * 1e5 if deaths >= 10 else np.nan,            # CDC suppression
                    "unemployment_rate": 5 + 4 * (yr in (2009, 2010, 2011)) + rng.normal(0, 1),
                    "snap_rate": snap0 * (1 + 0.08 * min(t, 6)),
                    "white_share": shares[0], "black_share": shares[1],
                    "asian_share": shares[2], "hispanic_share": rng.uniform(0.02, 0.4),
                })
                mix = {"OXYCODONE": 0.45 - (0.15 if st == "FL" and yr >= 2010 else 0),
                       "HYDROCODONE": 0.30, "MORPHINE": 0.10, "METHADONE": 0.08,
                       "FENTANYL": 0.04, "CODEINE": 0.03}
                for drug, share in mix.items():
                    drug_rows.append({"fips": fips, "year": yr, "drug_name": drug,
                                      "total_mme": mme * pop * share})
    return pd.DataFrame(rows), pd.DataFrame(drug_rows)


def plain_numbers(frame):
    """Convert pandas (Int64/Float64, missing = <NA>) to ordinary float64 (missing = NaN). 
    numpy and matplotlib can't handle <NA> and raise "ufunc 'isfinite' not supported"; 
    some merged columns arrive in the nullable types."""
    frame = frame.copy()
    numeric = set(frame.select_dtypes(include="number").columns)
    # columns the figures use, even if stored as text/object in the file
    numeric |= {c for c in frame.columns if c in (SHIP, DEATH, "population", "total_mme",
                "snap_rate", "unemployment_rate") or c.endswith("_share")}
    for c in numeric:
        values = pd.to_numeric(frame[c], errors="coerce")
        frame[c] = values.astype("int64" if c == "year" else "float64")
    return frame


def load(mock: bool):
    """Return (county-year panel, county-year-drug table or None), with plain number types."""
    if mock:
        df, drugs = make_mock()
    else:
        df = pd.read_parquet(DATA)
        drugs = pd.read_parquet(DRUGS) if DRUGS.exists() else None
    return plain_numbers(df), (plain_numbers(drugs) if drugs is not None else None)


def policy_sample(df, name, outcome=None):
    """Treated state + its controls, limited to the study window.
    For death outcomes, keep only counties observed in every window year
    so the average isn't moved by counties with mixed suppression."""
    p = POLICIES[name]
    d = df[df["state"].isin([p["state"], *p["controls"]]) &
           df["year"].between(*p["window"])].copy()
    d["rel_year"] = d["year"] - p["year"]          # 0 = year of intervention
    d["treated"] = d["state"] == p["state"]
    d["post"] = d["rel_year"] >= 0
    if outcome in DEATH_OUTCOMES:
        n_years = p["window"][1] - p["window"][0] + 1
        complete = d.dropna(subset=[outcome]).groupby("fips")["year"].nunique()
        d = d[d["fips"].isin(complete[complete == n_years].index)]
    return d


def pending_controls(df, name):
    """Control states with no rows in the data yet"""
    return [s for s in POLICIES[name]["controls"] if s not in set(df["state"])]


def controls_text(df, name):
    """Legend text for the pooled control line, e.g. 'Controls (RI, MD, PA)'."""
    p = POLICIES[name]
    have = [s for s in p["controls"] if s in set(df["state"])]
    pending = pending_controls(df, name)
    return f"Controls ({', '.join(have)}" + (f"; {', '.join(pending)} pending)" if pending else ")")


def coverage_note(full, used, name):
    """Footnote for death figures: counties / population share kept in the balanced sample."""
    p = POLICIES[name]
    full = full[full["year"].between(*p["window"])]
    parts = []
    for st in [p["state"], *p["controls"]]:
        f, u = full[full["state"] == st], used[used["state"] == st]
        if f.empty:
            continue
        pop_share = (u.groupby("fips")["population"].mean().sum()
                     / f.groupby("fips")["population"].mean().sum())
        parts.append(f"{st} {u['fips'].nunique()}/{f['fips'].nunique()} ({pop_share:.0%} of pop.)")
    return "Counties with deaths reported in every year: " + ", ".join(parts) + "."


def state_series(df, states, outcome, years):
    """Population-weighted state value per year (rows = years, columns = states)."""
    d = df[df["state"].isin(states) & df["year"].between(*years)].dropna(subset=[outcome])
    return (d.assign(wy=d[outcome] * d["population"])
             .groupby(["state", "year"])[["wy", "population"]].sum()
             .assign(v=lambda g: g["wy"] / g["population"])["v"].unstack("state"))


# =============================================================================================
# STATS HELPERS
# =============================================================================================
def wls_fit(x, y, w, grid):
    """Population-weighted straight-line fit of y on x. Returns the fitted line on `grid`
    and its 95% confidence band."""
    # drop missing values
    m = ~(np.isnan(y) | np.isnan(w))
    x, y, w = x[m], y[m], w[m] / w[m].mean()

    # weighted least squares: beta = (X'WX)^-1 X'Wy, with X = [1, x]
    X = np.column_stack([np.ones_like(x), x])
    inv = np.linalg.inv(X.T @ (X * w[:, None]))
    beta = inv @ X.T @ (w * y)

    # standard error of the fitted line at each grid point
    s2 = np.sum(w * (y - X @ beta) ** 2) / max(len(y) - 2, 1)      # residual variance
    G = np.column_stack([np.ones_like(grid), grid])
    se = np.sqrt(np.einsum("ij,jk,ik->i", G, s2 * inv, G))

    pred = G @ beta
    return pred, pred - 1.96 * se, pred + 1.96 * se


def county_changes(d):
    """Per county: average after the policy minus average before, for shipments and deaths."""
    means = d.groupby(["fips", "post"])[[SHIP, DEATH]].mean().unstack("post")
    change = pd.DataFrame({"d_ship": means[(SHIP, True)] - means[(SHIP, False)],
                           "d_death": means[(DEATH, True)] - means[(DEATH, False)]})
    info = d.groupby("fips").agg(treated=("treated", "first"), pop=("population", "mean"))
    return change.join(info).dropna()


def drug_totals(df, drugs, states, top):
    """State-year shipments per person by drug; drugs outside the `top` biggest -> 'OTHER'."""
    # the drug file may already carry state/county; take them from the panel to avoid duplicates
    drugs = drugs.drop(columns=[c for c in ("state", "county", "population") if c in drugs])
    d = drugs.merge(df[["fips", "year", "state", "population"]], on=["fips", "year"])
    d = d[d["state"].isin(states)]

    # sum MME per state, year and drug, then divide by state population
    tot = d.groupby(["state", "year", "drug_name"])["total_mme"].sum().reset_index()
    pop = df[df["state"].isin(states)].groupby(["state", "year"])["population"].sum()
    tot["per_cap"] = tot["total_mme"] / tot.set_index(["state", "year"]).index.map(pop)

    # keep the biggest drugs by name, lump the rest together
    keep = tot.groupby("drug_name")["total_mme"].sum().nlargest(top).index
    tot["drug"] = tot["drug_name"].where(tot["drug_name"].isin(keep), "OTHER")
    tot = tot.groupby(["state", "year", "drug"])[["total_mme", "per_cap"]].sum().reset_index()
    return tot, [*keep, "OTHER"]


# =============================================================================================
# DRAWING PIECES (reused by several figures)
# =============================================================================================
WEIGHT_TEXT = ("Each control state weighted equally." if WEIGHTING == "state"
               else "Counties weighted by population.")


def group_weights(g):
    """Weight for each county-year row in a group (rows with missing outcome already dropped).
    "state": population share of the county within its state and year, so every state's
             weights add up to 1 in each year -> each state counts equally.
    "population": the county's population -> bigger places count more."""
    if WEIGHTING == "population":
        return g["population"]
    state_year_total = g.groupby(["state", "year"])["population"].transform("sum")
    return g["population"] / state_year_total


def draw_group(ax, d, outcome, treated, color, label):
    """One group (treated or controls): fitted line + 95% band before and after the policy,
    plus dots for the yearly averages. Counties are weighted according to WEIGHTING."""
    g = d[d["treated"] == treated].dropna(subset=[outcome])
    if g.empty:
        return
    g = g.assign(w=group_weights(g))

    # fitted line + band, separately for the before and after periods
    for post in (False, True):
        s = g[g["post"] == post]
        if s[outcome].notna().sum() < 3:           # too few points to fit a line
            continue
        xs = s["rel_year"].to_numpy(float)
        grid = np.linspace(0, xs.max(), 50) if post else np.linspace(xs.min(), -1, 50)
        pred, lo, hi = wls_fit(xs, s[outcome].to_numpy(float), s["w"].to_numpy(float), grid)
        ax.plot(grid, pred, color=color, lw=2.2, label=None if post else label)
        ax.fill_between(grid, lo, hi, color=color, alpha=0.16, lw=0)

    # dots: weighted average for each year
    means = g.groupby("rel_year").apply(
        lambda t: np.average(t[outcome], weights=t["w"]), include_groups=False)
    ax.scatter(means.index, means.values, color=color, s=20, zorder=3, edgecolor="white", lw=0.6)


def policy_axis(ax, policy_year, ylabel):
    """Dashed policy line, 'Policy (year)' tag, whole-year ticks, axis labels."""
    ax.axvline(-0.5, color=FAINT, ls="--", lw=1)
    ax.text(-0.4, 1.0, f"Policy ({policy_year})", transform=ax.get_xaxis_transform(),
            va="top", fontsize=SIZE["annot"], color=SUBTLE)
    lo, hi = np.array(ax.get_xlim()).round().astype(int)
    ax.set_xticks(range(lo, hi + 1))
    ax.set_xlim(lo - 0.3, hi + 0.3)
    ax.set_xlabel("Years relative to policy")
    ax.set_ylabel(ylabel)


def label_line_ends(ax, data, treated):
    """State name at the end of each line (instead of a legend); close lines don't overlap."""
    ends = data.iloc[-1].dropna().sort_values()
    gap = (ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.055      # minimum space between labels
    ypos = list(ends.values)
    for i in range(1, len(ypos)):                              # push labels up if too close
        ypos[i] = max(ypos[i], ypos[i - 1] + gap)
    for st, y in zip(ends.index, ypos):
        ax.text(data.index[-1] + 0.15, y, st, fontsize=SIZE["annot"], va="center",
                color=treated_or_tone(st, treated),
                fontweight="semibold" if st == treated else "normal")


def draw_state_lines(ax, data, states, treated):
    """One line per state (treated thick red, each control its own tone) + end labels."""
    for st in states:
        is_t = st == treated
        ax.plot(data.index, data[st], lw=2.8 if is_t else 1.8,
                color=treated_or_tone(st, treated), zorder=3 if is_t else 2)
    label_line_ends(ax, data[states], treated)
    ax.set_xticks(list(data.index))


def pending_suffix(df, name):
    """' (XX not in data yet)' for titles, or '' when all controls are present."""
    pending = pending_controls(df, name)
    return f" ({', '.join(pending)} not in data yet)" if pending else ""


def death_note(df, d, name, outcome):
    """Coverage footnote for death figures; None for other outcomes."""
    return coverage_note(df, d, name) if outcome in DEATH_OUTCOMES else None


# =============================================================================================
# FIGURES
# Each function: 1) select the data, 2) draw, 3) finish() adds title, notes, source and saves.
# =============================================================================================
def plot_did(df, name, outcome, out, treated_only=False):
    """Main result: treated state vs. pooled controls, before/after, with 95% bands.
    treated_only=True gives the pre-post version (appendix)."""
    p = POLICIES[name]

    # 1) data: treated + controls in the study window (balanced counties for deaths)
    d = policy_sample(df, name, outcome)

    # 2) draw: controls first (underneath), then the treated state
    fig, ax = plt.subplots(figsize=(7, 4.4))
    if not treated_only:
        draw_group(ax, d, outcome, False, CONTROL_COLOR, controls_text(df, name))
    draw_group(ax, d, outcome, True, TREAT_COLOR, p["state"])
    policy_axis(ax, p["year"], LABELS.get(outcome, outcome))
    ax.legend(loc="upper left")

    # 3) title + file name depend on the figure type
    is_covariate = outcome not in OUTCOMES                      # e.g. unemployment
    if treated_only:
        kind, prefix = "pre-post", "prepost"
    elif is_covariate:
        kind, prefix = "treated vs. controls", "covariate"
    else:
        kind, prefix = "difference-in-differences", "did"
    finish(fig, out / f"{prefix}_{p['state']}_{outcome}.png",
           title=f"{name}: {kind}",
           subtitle=f"{MEASURES[outcome]}, {p['window'][0]}–{p['window'][1]}. "
                    f"Lines: trend with 95% band; dots: yearly averages. {WEIGHT_TEXT}",
           note=death_note(df, d, name, outcome), source=source_line(outcome))


def plot_state_trends_detail(df, name, outcome, out, start=None):
    """Two panels for judging parallel pre-trends.
    Left:  actual level -- how much each state ships (or how many deaths).
    Right: each state indexed to its OWN pre-policy average (= 100), so one odd first year
           can't distort the whole line -- how fast each state changes.
    start: first year shown; default = window start. start=2006 shows the longer history."""
    p = POLICIES[name]
    start = start or p["window"][0]

    # 1) data: actual levels, and the same divided by each state's pre-policy average
    states = [p["state"], *p["controls"]]
    levels = state_series(df, states, outcome, (start, p["window"][1]))
    pre_years = [y for y in levels.index if y < p["year"]]
    index = levels / levels.loc[pre_years].mean() * 100
    shown = [c for c in states if c in levels.columns]

    # 2) draw the two panels the same way
    panels = [(levels, LABELS[outcome], "Actual level"),
              (index, "Index",
               f"Relative to own pre-policy average ({pre_years[0]}–{pre_years[-1]} = 100)")]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    for ax, (data, ylabel, panel_title) in zip(axes, panels):
        draw_state_lines(ax, data, shown, p["state"])
        ax.axvline(p["year"] - 0.5, color=FAINT, ls="--", lw=1)
        ax.set_ylabel(ylabel)
        ax.set_title(panel_title, loc="left")

    # 3) finish ('long' = starts before the study window)
    tag = "long" if start < p["window"][0] else "detail"
    finish(fig, out / f"controls_{tag}_{p['state']}_{outcome}.png",
           title=f"{name}: {p['state']} vs. its control states, {start}–{p['window'][1]}"
                 f"{pending_suffix(df, name)}",
           subtitle=MEASURES[outcome],
           note="Population-weighted across all counties with data in each year.",
           source=source_line(outcome))


def plot_split(df, name, outcome, out, split_col, split_label):
    """Diff-in-diff for counties above vs. below the median of a county's value in the last
    pre-policy year (e.g. SNAP rate = poorer counties; shipments = heavy-prescribing counties)."""
    p = POLICIES[name]

    # 1) data: each county's value in the year before the policy, split at the median
    d = policy_sample(df, name, outcome)
    base = df[df["year"] == p["year"] - 1].set_index("fips")[split_col]
    base = base[base.index.isin(d["fips"])]
    cut = base.median()
    d["high"] = d["fips"].map(base > cut)
    d = d.dropna(subset=["high"])
    cut_text = f"{cut:.1%}" if cut < 1 else f"{cut:,.0f}"       # shares as %, else numbers

    # 2) draw: same diff-in-diff picture in each half, shared y-axis
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), sharey=True)
    for ax, high in zip(axes, (False, True)):
        half = d[d["high"] == high]
        draw_group(ax, half, outcome, False, CONTROL_COLOR, controls_text(df, name))
        draw_group(ax, half, outcome, True, TREAT_COLOR, p["state"])
        policy_axis(ax, p["year"], LABELS.get(outcome, outcome))
        ax.set_title(f"{'Above' if high else 'Below'} median ({cut_text})", loc="left")
    axes[1].set_ylabel("")
    axes[0].legend(loc="upper left")

    # 3) finish
    finish(fig, out / f"split_{split_col}_{p['state']}_{outcome}.png",
           title=f"{name}: difference-in-differences by {split_label}",
           subtitle=f"{MEASURES[outcome]}. Counties split at the median {split_label} in {p['year'] - 1}. "
                    f"{WEIGHT_TEXT}",
           note=death_note(df, d, name, outcome), source=source_line(outcome, split_col))


def plot_scatter(df, name, out):
    """Each county: change in shipments vs. change in deaths (after average minus before).
    Left of 0 = shipments fell; above 0 = deaths rose."""
    p = POLICIES[name]

    # 1) data: counties with deaths reported every year, change after minus before
    d = policy_sample(df, name, DEATH)
    chg = county_changes(d)

    # 2) draw: zero lines, then one dot per county (size = population)
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.axhline(0, color=FAINT, lw=0.8)
    ax.axvline(0, color=FAINT, lw=0.8)
    groups = [(False, CONTROL_COLOR, controls_text(df, name)), (True, TREAT_COLOR, p["state"])]
    for treated, color, label in groups:
        g = chg[chg["treated"] == treated]
        ax.scatter(g["d_ship"], g["d_death"], s=np.sqrt(g["pop"]) / 6, color=color, alpha=0.6,
                   edgecolor="white", lw=0.5, label=label)
    ax.set_xlabel("Change in shipments (MME mg per person)")
    ax.set_ylabel("Change in deaths per 100,000")
    ax.legend(loc="upper left", markerscale=0.6)

    # 3) finish
    finish(fig, out / f"scatter_{p['state']}.png",
           title=f"{name}: change in shipments vs. change in deaths, by county",
           subtitle=f"Average {p['year']}–{p['window'][1]} minus average {p['window'][0]}–{p['year'] - 1}. "
                    "Dot size = population.",
           note=coverage_note(df, d, name), source=source_line(SHIP, DEATH))


def plot_drugs(df, drugs, out, top=6):
    """Exploratory: shipments by drug, per person (left) and as a share of all MME (right),
    one row per state. Dashed lines mark each treated state's year of intervention."""
    if drugs is None:
        print("  (no drug file found; skipping drug plot)")
        return

    # 1) data: every study state that is in the data, totals per state/year/drug
    all_states = {s for p in POLICIES.values() for s in [p["state"], *p["controls"]]}
    states = sorted(all_states & set(df["state"]))
    tot, drug_order = drug_totals(df, drugs, states, top)
    colors = dict(zip(drug_order, plt.get_cmap("tab10").colors))
    yoi = {p["state"]: p["year"] for p in POLICIES.values()}

    # 2) draw: one row per state -- lines per drug (left), stacked shares (right)
    fig, axes = plt.subplots(len(states), 2, figsize=(12, 2.4 * len(states)), sharex=True)
    axes = np.atleast_2d(axes)
    for i, st in enumerate(states):
        per_cap = (tot[tot["state"] == st].pivot(index="year", columns="drug", values="per_cap")
                   .fillna(0).astype("float64"))                # plain floats for matplotlib
        share = per_cap.div(per_cap.sum(axis=1), axis=0)
        for drug in per_cap.columns:
            axes[i, 0].plot(per_cap.index, per_cap[drug], color=colors[drug], lw=1.8, label=drug.title())
        axes[i, 1].stackplot(share.index, share.T.values, colors=[colors[c] for c in share.columns])
        axes[i, 1].set_ylim(0, 1)
        axes[i, 1].grid(False)
        axes[i, 0].set_ylabel(st, rotation=0, ha="right", va="center", fontweight="semibold")
        if st in yoi:                                           # policy line for FL / WA
            for ax in axes[i]:
                ax.axvline(yoi[st] - 0.5, color=TEXT, ls="--", lw=1)
    axes[0, 0].set_title("MME mg per person, by drug", loc="left")
    axes[0, 1].set_title("Share of total MME", loc="left")
    axes[0, 0].legend(ncol=2)

    # 3) finish
    finish(fig, out / "drugs_by_state.png",
           title="Opioid shipments by drug type (exploratory)",
           subtitle="Dashed line = year of intervention (FL 2010, WA 2012).",
           note="Fentanyl here = prescription fentanyl (e.g. patches), not illicit fentanyl.",
           source=source_line(SHIP))


# =============================================================================================
# RUN EVERYTHING
# =============================================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="use fake data")
    args = ap.parse_args()
    out = OUT / "mock" if args.mock else OUT
    out.mkdir(parents=True, exist_ok=True)
    df, drugs = load(args.mock)

    for name in POLICIES:
        missing = pending_controls(df, name)
        if missing:
            print(f"  NOTE {name}: control state(s) {missing} not in the data yet -- plotted without them")

        # figures made for both outcomes (shipments, deaths)
        for outcome in OUTCOMES:
            plot_did(df, name, outcome, out)                              # main result
            plot_did(df, name, outcome, out, treated_only=True)           # pre-post (appendix)
            plot_state_trends_detail(df, name, outcome, out)              # study window
            plot_state_trends_detail(df, name, outcome, out, start=2006)  # longer pre-period

        # figures made once per policy
        plot_split(df, name, SHIP, out, SHIP, "pre-policy shipments")    # where the drop happened
        plot_scatter(df, name, out)                                       # did deaths follow?
        plot_did(df, name, "unemployment_rate", out)                      # covariate check

    plot_drugs(df, drugs, out)                                            # exploratory


if __name__ == "__main__":
    main()
