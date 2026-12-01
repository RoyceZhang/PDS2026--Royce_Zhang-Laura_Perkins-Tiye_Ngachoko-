"""
County maps for the opioid policy report. One panel per state, each zoomed to its state.

    python 20-Python_Code/maps.py                 # static PNG maps
    python 20-Python_Code/maps.py --interactive   # also HTML maps with a year slider + hover

Static maps (30-Exported_Files/figures/):
    map_before_after_mme_per_capita_<state>.png   rows = before / after / % change;
                                                  columns = treated state + its controls
Interactive (30-Exported_Files/figures/interactive/):
    map_<column>.html                             drag the slider for years, hover for numbers

Maps REMOVED from the code (team decision, Nov 2026) -- not used in the report:
    map_before_after_snap_rate_*   SNAP rose everywhere in the recession, so the change
                                   doesn't reflect the policy
    map_deaths_coverage.png        its numbers already appear in every death figure's footnote

Needs geopandas (to read county boundaries) and plotly (interactive only):
    conda install -c conda-forge geopandas plotly
The Census county boundary file is downloaded once to 00-Source_Data/shapes/ (git-ignored).
"""

import argparse
import json
import urllib.request

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PolyCollection
from matplotlib.colors import Normalize

# Shared settings and look: importing plots also applies its STYLE (font, sizes, colors)
from plots import (DEATH, LABELS, OUT, POLICIES, REPO, SHIP, SIZE, SUBTLE, TEXT, TITLES,
                   load, source_line)

# FIPS code of every study state (treated + controls), used to pick their county shapes
STATE_FIPS = {"CA": "06", "FL": "12", "MD": "24", "MN": "27", "MT": "30", "PA": "42",
              "RI": "44", "WA": "53"}
SHAPES_URL = "https://www2.census.gov/geo/tiger/GENZ2018/shp/cb_2018_us_county_20m.zip"
SHAPES_DIR = REPO / "00-Source_Data" / "shapes"
NO_DATA = "#E5E7E9"          # grey fill for counties without a value


# =============================================================================================
# COUNTY SHAPES
# =============================================================================================
def read_counties():
    """County boundaries for the study states as a GeoDataFrame (downloads the Census file once)."""
    import geopandas as gpd                                   # only needed for real maps

    zip_path = SHAPES_DIR / "cb_2018_us_county_20m.zip"
    if not zip_path.exists():                                 # first run: download and keep
        SHAPES_DIR.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(SHAPES_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            zip_path.write_bytes(r.read())
        print(f"  downloaded {SHAPES_URL}")
    gdf = gpd.read_file(zip_path)
    return gdf[gdf["STATEFP"].isin(STATE_FIPS.values())].rename(columns={"GEOID": "fips"})


def to_outlines(gdf):
    """{fips: [outline as array of (lon, lat), ...]} -- after this, drawing needs only matplotlib.
    Counties with islands (MultiPolygon) get one outline per island."""
    shapes = {}
    for fips, geom in zip(gdf["fips"], gdf.geometry):
        parts = geom.geoms if geom.geom_type == "MultiPolygon" else [geom]
        shapes[fips] = [np.asarray(p.exterior.coords) for p in parts]
    return shapes


# =============================================================================================
# DRAWING PIECES
# =============================================================================================
def state_counties(df, shapes, st):
    """County ids to draw for a state: those in the data, or -- for a state not merged yet --
    every county shape with that state's FIPS prefix, so it shows as a grey placeholder."""
    ids = [f for f in df.loc[df["state"] == st, "fips"].unique() if f in shapes]
    return ids or [f for f in shapes if f[:2] == STATE_FIPS.get(st)]


def draw_state(ax, shapes, colors, st, fips_list, pending=False):
    """Fill each county with its color (grey if it has no value) and zoom the panel to the state.
    pending=True adds a 'not in data yet' label on top."""
    polys = [ring for f in fips_list for ring in shapes.get(f, [])]
    faces = [colors.get(f, NO_DATA) for f in fips_list for _ in shapes.get(f, [])]

    ax.set_axis_off()
    ax.set_title(st, fontsize=SIZE["panel"] + 1, fontweight="semibold", color=TEXT)
    if polys:
        ax.add_collection(PolyCollection(polys, facecolors=faces, edgecolors="white", linewidths=0.3))
        pts = np.vstack(polys)
        ax.set_xlim(pts[:, 0].min(), pts[:, 0].max())
        ax.set_ylim(pts[:, 1].min(), pts[:, 1].max())
        ax.set_aspect(1 / np.cos(np.deg2rad(pts[:, 1].mean())))    # undo the lon/lat stretch
    if pending or not polys:
        ax.text(0.5, 0.5, "not in data yet", transform=ax.transAxes, ha="center", va="center",
                fontsize=SIZE["annot"], color=SUBTLE)


def new_map_figure(nrows, ncols, panel_w, panel_h):
    """Grid of map panels with room reserved at the top for the title/subtitle header.
    (Maps can't use tight_layout because it fights the colorbars, so space is set by hand.)"""
    fig, axes = plt.subplots(nrows, ncols, figsize=(panel_w * ncols, panel_h * nrows + 0.9))
    fig.subplots_adjust(top=1 - 0.75 / fig.get_size_inches()[1], wspace=0.08, hspace=0.12)
    return fig, np.array(axes).reshape(nrows, ncols)


def colorbar(fig, axes, cmap, norm, label, shrink=0.7):
    """Shared colorbar for a group of panels, in the common style (no grid, grey ticks)."""
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=list(np.ravel(axes)),
                      shrink=shrink, pad=0.02)
    cb.set_label(label, fontsize=SIZE["label"], color=TEXT)
    cb.ax.grid(False)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=SIZE["tick"])
    return cb


def finish_map(fig, path, title, subtitle=None, source=None):
    """Same header/footer style as plots.finish: bold title, grey subtitle, source line; save."""
    height = fig.get_size_inches()[1]
    fig.text(0.01, 1 - 0.12 / height, title, ha="left", va="top",
             fontsize=SIZE["title"], fontweight="semibold", color=TEXT)
    if subtitle:
        fig.text(0.01, 1 - 0.44 / height, subtitle, ha="left", va="top",
                 fontsize=SIZE["subtitle"], color=SUBTLE)
    if source:
        fig.text(0.01, 0.0, source, ha="left", va="top", fontsize=SIZE["note"], color=SUBTLE)
    fig.savefig(path, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print(f"  saved {path.relative_to(REPO) if path.is_relative_to(REPO) else path}")


# =============================================================================================
# MAPS
# Each function: 1) select the data, 2) draw, 3) finish adds title, source and saves.
# =============================================================================================
def map_before_after(df, shapes, name, out, col=SHIP, cmap="OrRd"):
    """Rows: county average before the policy, after it, and the % change.
    Columns: treated state + its control states.
    Before and after share one color scale; % change is red (up) / blue (down), centred on 0."""
    p = POLICIES[name]
    states = [p["state"], *p["controls"]]
    pending = [st for st in p["controls"] if st not in set(df["state"])]

    # 1) data: each county's average before and after the policy (inside the study window)
    d = df[df["state"].isin(states) & df["year"].between(*p["window"])]
    before = d[d["year"] < p["year"]].groupby("fips")[col].mean()
    after = d[d["year"] >= p["year"]].groupby("fips")[col].mean()
    pct = ((after - before) / before.where(before > 0) * 100).replace([np.inf, -np.inf], np.nan)

    # color scales: 2nd-98th percentile so a few extreme counties don't wash out the rest;
    # % change is symmetric around 0 and capped at +-100%
    both = pd.concat([before, after]).dropna()
    level_norm = Normalize(both.quantile(0.02), both.quantile(0.98))
    lim = min(np.nanpercentile(np.abs(pct), 95), 100) if pct.notna().any() else 1
    pct_norm = Normalize(-lim, lim)
    level_cmap, pct_cmap = plt.get_cmap(cmap), plt.get_cmap("RdBu_r")
    rows = [("Before", before, level_cmap, level_norm),
            ("After", after, level_cmap, level_norm),
            ("% change", pct, pct_cmap, pct_norm)]

    # 2) draw: one row per measure, one column per state
    fig, axes = new_map_figure(3, len(states), panel_w=4.4, panel_h=4.2)
    for r, (row_label, values, cm, norm) in enumerate(rows):
        colors = {f: cm(norm(v)) for f, v in values.dropna().items()}
        for c, st in enumerate(states):
            ax = axes[r, c]
            draw_state(ax, shapes, colors, st, state_counties(d, shapes, st), pending=st in pending)
            if c == 0:                                            # row label on the left
                ax.text(-0.06, 0.5, row_label, transform=ax.transAxes, rotation=90, va="center",
                        ha="right", fontsize=SIZE["panel"] + 1, fontweight="semibold", color=TEXT)
    colorbar(fig, axes[:2, :], level_cmap, level_norm, LABELS.get(col, col), shrink=0.6)
    cb = colorbar(fig, axes[2, :], pct_cmap, pct_norm, "% change, after vs. before", shrink=0.8)
    cb.ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:+.0f}%"))

    # 3) finish
    pending_text = f" ({', '.join(pending)} not in data yet)" if pending else ""
    finish_map(fig, out / f"map_before_after_{col}_{p['state']}.png",
               title=f"{name}: {TITLES[col]}",
               subtitle=f"Before vs. after the {p['year']} policy: county averages "
                        f"{p['window'][0]}–{p['year'] - 1} vs. {p['year']}–{p['window'][1]}. "
                        f"Grey = no data.{pending_text}",
               source=source_line(col))


def interactive_map(df, gdf, col, out):
    """HTML map with a year slider and hover values (open the file in a browser).
    For exploring and sharing, not for the static report."""
    import plotly.express as px                               # only needed for --interactive

    # 1) data: county shapes as GeoJSON + every county-year that has a value
    geo = json.loads(gdf[["fips", "geometry"]].to_json())
    d = df.dropna(subset=[col]).sort_values("year")
    lo, hi = d[col].quantile([0.02, 0.98])                    # same color range for every year

    # 2) draw: one frame per year, hover shows both outcomes
    fig = px.choropleth(
        d, geojson=geo, locations="fips", featureidkey="properties.fips",
        color=col, animation_frame="year", range_color=(lo, hi),
        color_continuous_scale="YlOrRd", hover_name="county",
        hover_data={"state": True, "population": ":,.0f", "fips": False,
                    SHIP: ":.0f", DEATH: ":.1f"},
        labels={SHIP: "MME mg/person", DEATH: "Deaths/100k"},
        title=f"{LABELS.get(col, col)} by county (drag the slider)")
    fig.update_geos(fitbounds="locations", visible=False)
    fig.update_layout(margin=dict(l=0, r=0, t=50, b=0))

    # 3) save
    (out / "interactive").mkdir(exist_ok=True)
    path = out / "interactive" / f"map_{col}.html"
    fig.write_html(path, include_plotlyjs="cdn")
    print(f"  saved {path.relative_to(REPO)}")


# =============================================================================================
# RUN EVERYTHING
# =============================================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--interactive", action="store_true", help="also write HTML slider maps")
    args = ap.parse_args()
    out = OUT
    out.mkdir(parents=True, exist_ok=True)

    # county shapes + data
    gdf = read_counties()
    shapes = to_outlines(gdf)
    df, _ = load()

    for name in POLICIES:
        map_before_after(df, shapes, name, out)               # where shipments changed

    if args.interactive:
        for col in (SHIP, DEATH):
            interactive_map(df, gdf, col, out)


if __name__ == "__main__":
    main()
