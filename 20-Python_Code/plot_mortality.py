"""Plot full-roster mortality ranges from the finalized analysis tables."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from mortality_analysis import OUT
from plots import CONTROL_COLOR, POLICIES, REPO, STATE_TONES, TREAT_COLOR, finish, policy_line

FIGURES = REPO / "30-Exported_Files" / "figures" / "mortality"
SOURCE = "Source: CDC/NCHS (WONDER, downloaded 2019); Census Population Estimates."


def draw_range(ax, frame, color, label, opacity):
    d = frame.sort_values("year")
    ax.fill_between(d["year"], d["lower"], d["upper"], color=color, alpha=opacity, label=label)
    for edge in ("lower", "upper"):
        ax.plot(d["year"], d[edge], color=color, lw=1.4)


def main(annual, out):
    out.mkdir(parents=True, exist_ok=True)
    for name, policy in POLICIES.items():
        state = policy["state"]
        case = annual[annual["case"].eq(state)]
        pooled = case[case["grouping"].eq("policy_state")]
        by_state = case[case["grouping"].eq("state")]
        for kind in ("did", "prepost", "controls_actual_window"):
            fig, ax = plt.subplots(figsize=(7.1, 4.4))
            if kind == "controls_actual_window":
                for s in policy["controls"]:
                    draw_range(ax, by_state[by_state.state.eq(s)], STATE_TONES[s], s, 0.12)
                draw_range(ax, by_state[by_state.state.eq(state)], TREAT_COLOR, state, 0.20)
            else:
                if kind == "did":
                    label = f"Comparison ({', '.join(policy['controls'])})"
                    draw_range(ax, pooled[pooled.policy_state.eq(0)], CONTROL_COLOR, label, 0.18)
                draw_range(ax, pooled[pooled.policy_state.eq(1)], TREAT_COLOR, state, 0.22)
            ax.set_xticks(range(policy["window"][0], policy["window"][1] + 1))
            ax.set_ylabel("Deaths per 100,000 residents")
            ax.legend(loc="upper left", ncol=2 if kind == "controls_actual_window" else 1)
            ax.margins(y=0.20)
            policy_line(ax, policy["year"])
            finish(fig, out / f"{kind}_{state}_mortality.png",
                   f"{name}: drug-overdose death rates",
                   "Unintentional or undetermined intent, all counties",
                   "Bands show rates compatible with 0–9 deaths per omitted count.",
                   SOURCE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annual", type=Path, default=OUT / "mortality_annual_bounds.csv")
    parser.add_argument("--output-dir", type=Path, default=FIGURES)
    args = parser.parse_args()
    main(pd.read_csv(args.annual), args.output_dir)
