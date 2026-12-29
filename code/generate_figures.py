import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(BASE_DIR, "data")
FIG_DIR = os.path.join(BASE_DIR, "figures")


def setup_style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })


def make_fig1(summary, q_rows):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.3), dpi=300)
    years = [int(y) for y in sorted(summary["per_year"])]
    err_1k = [summary["per_year"][str(y)]["ratio_errors_per_1k"] for y in years]
    z_disc = [summary["per_year"][str(y)]["z_discontinuity_ratio"] for y in years]

    ax1.axvspan(2022.5, 2026.4, color="#FFF3E0", alpha=0.55, zorder=0)
    l1, = ax1.plot(years, err_1k, marker="o", linewidth=2.6, markersize=6.5, color="#1B4F72", label="Ratio errors per 1,000 extracted ratios")
    ax1.set_xlabel("Publication Year")
    ax1.set_ylabel("Ratio Errors per 1,000 Extracted Ratios", color="#1B4F72", fontweight="bold")
    ax1.tick_params(axis="y", labelcolor="#1B4F72")
    ax1.set_ylim(0, 19.5)
    ax1.set_xticks(years)
    ax1.set_xticklabels([str(y) for y in years], rotation=40, ha="right")
    ax1.set_title("A. Annual Ratio Errors vs z = 1.96 Discontinuity (2016–2026)", fontweight="bold", pad=10, fontsize=10.2)
    for y, v in zip(years, err_1k):
        if y in (2016, 2017, 2023, 2024, 2025, 2026):
            ax1.annotate(f"{v:.1f}", (y, v), textcoords="offset points", xytext=(0, 7 if y != 2026 else -14), ha="center", fontsize=8.2, color="#1B4F72", fontweight="bold")

    ax1b = ax1.twinx()
    ax1b.spines["top"].set_visible(False)
    ax1b.grid(False)
    l2, = ax1b.plot(years, z_disc, marker="s", linestyle="--", linewidth=2.3, markersize=5.5, color="#C0392B", label="z = 1.96 Significance-Threshold Discontinuity")
    ax1b.set_ylabel("Discontinuity Ratio [1.96, 2.06) / [1.86, 1.96)", color="#C0392B", fontweight="bold")
    ax1b.tick_params(axis="y", labelcolor="#C0392B")
    ax1b.set_ylim(1.25, 1.72)
    ax1.legend([l1, l2], [l1.get_label(), l2.get_label()], loc="lower left", frameon=True, fontsize=8.1)
    ax1.text(2024.45, 18.0, "Post-2022 Era\n(2023–2026)", ha="center", fontsize=8.3, color="#935116", fontweight="bold")

    q_labels = [r["quarter"] for r in q_rows]
    q_err = [r["ratio_errors_per_1k"] for r in q_rows]
    q_disc = [r["z_discontinuity_ratio"] for r in q_rows]
    x = np.arange(len(q_labels))

    b1 = ax2.bar(x, q_err, width=0.58, color="#2E86C1", alpha=0.85, label="Ratio errors per 1,000 ratios")
    ax2.set_xticks(x)
    ax2.set_xticklabels(q_labels, rotation=38, ha="right", fontsize=8.5)
    ax2.set_ylabel("Ratio Errors per 1,000 Extracted Ratios", color="#1B4F72", fontweight="bold")
    ax2.set_ylim(0, 17.8)
    ax2.set_title("B. Quarterly Collapse vs Stable Discontinuity (2024 Q4–2026 Q4)", fontweight="bold", pad=10, fontsize=10.2)
    for xi, v in zip(x, q_err):
        ax2.text(xi, v + 0.3, f"{v:.1f}", ha="center", va="bottom", fontsize=8.0, color="#1B4F72", fontweight="bold")

    ax2b = ax2.twinx()
    ax2b.spines["top"].set_visible(False)
    ax2b.grid(False)
    l3, = ax2b.plot(x, q_disc, marker="D", linewidth=2.3, markersize=5.5, color="#C0392B", label="Quarterly z = 1.96 Discontinuity")
    ax2b.set_ylabel("Discontinuity Ratio at p = 0.05", color="#C0392B", fontweight="bold")
    ax2b.tick_params(axis="y", labelcolor="#C0392B")
    ax2b.set_ylim(1.30, 1.80)
    ax2.legend([b1, l3], ["Ratio errors per 1,000 ratios", "Quarterly z = 1.96 Discontinuity"], loc="upper right", frameon=True, fontsize=8.0)

    r_cmh = summary["cmh_ratio_normalized_2025_vs_2026"]
    rq_cmh = summary["cmh_ratio_normalized_2025_vs_2026_q1q3"]
    d_cmh = summary["cmh_discontinuity_within_journal"]["y2025_vs_y2026"]
    ax2.text(
        2.35,
        15.2,
        f"Within-journal CMH (2025 vs 2026):\n"
        f"Ratio errors ({r_cmh['n_journals']} j): {r_cmh['y25_per_1k']:.1f}→{r_cmh['y26_per_1k']:.1f}/1k (p=3.0×10⁻¹²⁴)\n"
        f"Q1–Q3 excl. Q4 ({rq_cmh['n_journals']} j): {rq_cmh['y25_q1q3_per_1k']:.1f}→{rq_cmh['y26_q1q3_per_1k']:.1f}/1k (p=1.3×10⁻⁵⁷)\n"
        f"z=1.96 discontinuity ({d_cmh['n_journals']} j): {d_cmh['cliff_1']:.2f}×→{d_cmh['cliff_2']:.2f}× (p={d_cmh['p']:.2f}, NS)",
        ha="center",
        fontsize=7.2,
        bbox=dict(boxstyle="round,pad=0.32", fc="#EBF5FB", ec="#5DADE2"),
    )

    fig.suptitle("Figure 1. Exposure-Normalized Mathematical Errors Collapse While z = 1.96 Discontinuity Persists", fontsize=12.4, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(FIG_DIR, "Figure1.png"), dpi=300)
    plt.close(fig)


def make_fig2(summary):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=300)
    zb = summary["z_histogram_50bins"]
    edges = np.linspace(1.50, 2.50, 51)
    centers = 0.5 * (edges[:-1] + edges[1:])
    colors = ["#7FB3D5" if c < 1.96 else "#E74C3C" for c in centers]
    ax1.bar(centers, [v / 1000.0 for v in zb], width=0.018, color=colors, edgecolor="white", linewidth=0.3)
    ax1.axvline(1.96, color="#17202A", linestyle="--", linewidth=1.8)
    ax1.set_xlabel("Wald |z|-statistic derived from reported 95% CI")
    ax1.set_ylabel("Extracted Ratios (thousands per 0.02 bin)")
    ax1.set_title("A. 4.80-Million-Ratio Distribution Across p = 0.05 (z = 1.96)", fontweight="bold", pad=10)
    cal = summary["discontinuity_overall"]
    ax1.annotate(
        f"p = 0.05 (z = 1.96)\nRatio = {cal['cliff_ratio']:.3f}×\n{cal['below_186_196']:,} → {cal['above_196_206']:,}\n(z = {cal['z']:.1f})",
        xy=(1.96, max(zb) / 1000.0 * 0.88),
        xytext=(2.10, max(zb) / 1000.0 * 0.72),
        arrowprops=dict(arrowstyle="->", color="#17202A", lw=1.3),
        fontsize=8.8,
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", fc="#FDEDEC", ec="#C0392B"),
    )

    ds_items = [
        ("Mendelian Rand.\n(n=2,879)", summary["pipelines"]["MENDELIAN_RAND"]["caliper"]["cliff_ratio"], "#C0392B"),
        ("MIMIC\n(n=617)", summary["pipelines"]["MIMIC"]["caliper"]["cliff_ratio"], "#D35400"),
        ("TCGA\n(n=6,091)", summary["pipelines"]["TCGA"]["caliper"]["cliff_ratio"], "#E67E22"),
        ("Observational\n(All)", summary["discontinuity_obs"]["cliff_ratio"], "#2E86C1"),
        ("Meta-Analyses\n(n=53,804)", summary["discontinuity_meta"]["cliff_ratio"], "#2980B9"),
        ("NHANES\n(n=4,612)", summary["pipelines"]["NHANES"]["caliper"]["cliff_ratio"], "#5499C7"),
        ("UK Biobank\n(n=3,361)", summary["pipelines"]["UK_BIOBANK"]["caliper"]["cliff_ratio"], "#5DADE2"),
        ("RCTs\n(n=25,241)", summary["discontinuity_rct"]["cliff_ratio"], "#1F618D"),
        ("SEER\n(n=3,728)", summary["pipelines"]["SEER"]["caliper"]["cliff_ratio"], "#1ABC9C"),
    ]
    ds_items.sort(key=lambda t: t[1])
    labels = [t[0] for t in ds_items]
    vals = [t[1] for t in ds_items]
    cols = [t[2] for t in ds_items]
    y = np.arange(len(labels))
    ax2.barh(y, vals, color=cols, height=0.64)
    ax2.axvline(1.0, color="#2C3E50", linestyle=":", linewidth=1.3)
    ax2.set_yticks(y)
    ax2.set_yticklabels(labels, fontsize=8.8)
    ax2.set_xlabel("Significance-Threshold Discontinuity [1.96, 2.06) / [1.86, 1.96)")
    ax2.set_xlim(0.85, 2.38)
    ax2.set_title("B. Discontinuity by Study Design and Open-Data Pipeline", fontweight="bold", pad=10)
    for yi, v in zip(y, vals):
        ax2.text(v + 0.03, yi, f"{v:.2f}×", va="center", fontsize=8.8, fontweight="bold")

    fig.suptitle("Figure 2. Significance-Threshold Discontinuity Across 4,795,081 Clinical Effect Ratios", fontsize=12.4, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(FIG_DIR, "Figure2.png"), dpi=300)
    plt.close(fig)


def make_fig3(summary):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.8), dpi=300)
    clean_8 = summary["top_15_cleanest_journals_per_1k_ratios"][:8]
    high_8 = summary["top_25_error_journals_per_1k_ratios"][:8]
    combined = (
        [{"label": f"{j['journal']} ({j['total_ratios']:,} r)", "val": j["ratio_errors_per_1k"], "col": "#239B56"} for j in clean_8]
        + [{"label": f"{j['journal']} ({j['total_ratios']:,} r)", "val": j["ratio_errors_per_1k"], "col": "#C0392B"} for j in reversed(high_8)]
    )
    y = np.arange(len(combined))
    ax1.barh(y, [x["val"] for x in combined], color=[x["col"] for x in combined], height=0.68)
    ax1.axvline(summary["overall_ratio_errors_per_1k"], color="#2C3E50", linestyle="--", linewidth=1.2, label=f"Corpus avg ({summary['overall_ratio_errors_per_1k']:.2f}/1k)")
    ax1.set_yticks(y)
    ax1.set_yticklabels([x["label"] for x in combined], fontsize=8.2)
    ax1.set_xlabel("Ratio Errors per 1,000 Extracted Ratios")
    ax1.set_xlim(0, 72.0)
    ax1.set_title("A. 42.8-Fold Exposure-Normalized Stratification (341 Venues)", fontweight="bold", pad=10, fontsize=10.0)
    ax1.legend(loc="lower right", fontsize=8.3)
    for yi, x in zip(y, combined):
        ax1.text(x["val"] + 0.9, yi, f"{x['val']:.2f}", va="center", fontsize=8.0, fontweight="bold")

    cliff_top = list(reversed(summary["top_20_discontinuity_journals"][:12]))
    y2 = np.arange(len(cliff_top))
    ax2.barh(y2, [j["z_discontinuity_ratio"] for j in cliff_top], color="#D35400", height=0.65)
    ax2.axvline(1.482, color="#2C3E50", linestyle="--", linewidth=1.2, label="Corpus avg (1.48×)")
    ax2.set_yticks(y2)
    ax2.set_yticklabels([f"{j['journal']} (n={j['n_ok']})" for j in cliff_top], fontsize=8.2)
    ax2.set_xlabel("z = 1.96 Discontinuity Ratio [1.96, 2.06) / [1.86, 1.96)")
    ax2.set_xlim(1.0, 3.25)
    ax2.set_title("B. Steepest z = 1.96 Discontinuities (High-Volume Venues)", fontweight="bold", pad=10, fontsize=10.0)
    ax2.legend(loc="lower right", fontsize=8.3)
    for yi, j in zip(y2, cliff_top):
        ax2.text(j["z_discontinuity_ratio"] + 0.04, yi, f"{j['z_discontinuity_ratio']:.2f}×", va="center", fontsize=8.0, fontweight="bold")

    fig.suptitle("Figure 3. Journal Stratification After Ratio-Exposure Normalization (n ≥ 300, ≥ 1,000 Ratios)", fontsize=12.4, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(FIG_DIR, "Figure3.png"), dpi=300)
    plt.close(fig)


def make_fig4(summary):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.2), dpi=300)
    fc = summary["paper_counts_by_rule"]
    top_flags = [
        ("Severe Log-CI Asymmetry", fc.get("LOG_ASYMMETRY_SEVERE", 0)),
        ("Point Estimate Outside 95% CI", fc.get("OUT_OF_BOUNDS", 0)),
        ("Linear-Scale AM-GM Pooling", fc.get("LINEAR_POOLING_AMGM_VIOLATION", 0)),
        ("Inverted 95% CI (L > U)", fc.get("INVERTED_CI", 0)),
        ("Table 1 Subgroup Sum ≠ Total", fc.get("SUBGROUP_SUM_VS_TOTAL_CONFLICT", 0)),
        ("Null CI + Significant P (<0.04)", fc.get("CI_NULL_BUT_SIGNIFICANT_P", 0)),
        ("Gross Wald-P Contradiction", fc.get("GROSS_WALD_P_MISMATCH", 0)),
        ("Text vs Table Estimate Conflict", fc.get("TEXT_VS_TABLE_EST_CONFLICT", 0)),
        ("Reported P-value > 1.0", fc.get("P_GREATER_THAN_ONE", 0)),
        ("Statcheck Decision Error", fc.get("STATCHECK_DECISION_ERROR", 0)),
        ("P-value Pasted into HR/OR", fc.get("P_COPYPASTE_INTO_EST", 0)),
        ("AUC / Pct>100 / SexSum / Corr", fc.get("AUC_OUT_OF_CI", 0) + fc.get("AUC_INVERTED_CI", 0) + fc.get("PERCENTAGE_OVER_100", 0) + fc.get("BINARY_PCT_SUM_IMPOSSIBLE", 0) + fc.get("CORR_OUT_OF_RANGE", 0)),
    ]
    top_flags.reverse()
    y = np.arange(len(top_flags))
    ax1.barh(y, [v for _, v in top_flags], color="#2471A3", height=0.68)
    ax1.set_yticks(y)
    ax1.set_yticklabels([k for k, _ in top_flags], fontsize=8.4)
    ax1.set_xlabel("Unique Papers Affected (out of 523,218)")
    ax1.set_xlim(0, 22500)
    ax1.set_title("A. Distribution of Error Classes Across 523,218 Papers", fontweight="bold", pad=10)
    for yi, (_, v) in zip(y, top_flags):
        ax1.text(v + 250, yi, f"{v:,}", va="center", fontsize=8.0, fontweight="bold")

    ic_cmh = summary["iclac"]["within_journal_year_cmh"]
    groups = [
        ("Corpus Avg\n(Unadj., 523k)", summary["flagged_rate_pct"], "#566573"),
        ("ICLAC Papers\n(Unadj., n=593)", summary["iclac"]["flagged_pct_unadjusted"], "#C0392B"),
        ("Matched Non-ICLAC\n(Same Journal×Yr)", ic_cmh["matched_non_iclac_pct"], "#2E86C1"),
        ("Matched ICLAC\n(265 Strata, NS)", ic_cmh["matched_iclac_pct"], "#D35400"),
    ]
    x2 = np.arange(len(groups))
    ax2.bar(x2, [g[1] for g in groups], color=[g[2] for g in groups], width=0.55)
    ax2.set_xticks(x2)
    ax2.set_xticklabels([g[0] for g in groups], fontsize=8.5)
    ax2.set_ylabel("Papers with Mathematical Inconsistency (%)")
    ax2.set_ylim(0, 15.6)
    ax2.set_title("B. ICLAC Confounding Control (Journal × Year CMH)", fontweight="bold", pad=10)
    for xi, g in zip(x2, groups):
        ax2.text(xi, g[1] + 0.3, f"{g[1]:.2f}%", ha="center", va="bottom", fontsize=8.6, fontweight="bold")
    ax2.text(
        1.5,
        13.8,
        f"Unadjusted: 1.79× vs corpus avg\nMatched (journal × year CMH, {ic_cmh['n_strata']} strata):\n{ic_cmh['matched_iclac_pct']:.2f}% vs {ic_cmh['matched_non_iclac_pct']:.2f}% (1.08×, z={ic_cmh['z']:.2f}, p={ic_cmh['p']:.2f} NS)",
        ha="center",
        fontsize=7.9,
        bbox=dict(boxstyle="round,pad=0.35", fc="#FEF9E7", ec="#F1C40F"),
    )

    fig.suptitle("Figure 4. Error Taxonomy and ICLAC Journal-by-Year Confounding Control", fontsize=12.4, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(FIG_DIR, "Figure4.png"), dpi=300)
    plt.close(fig)


def main():
    setup_style()
    summary = json.load(open(os.path.join(DATA_DIR, "summary_523k.json"), encoding="utf-8"))
    q_rows = json.load(open(os.path.join(DATA_DIR, "quarterly_2024Q4_2026Q4.json"), encoding="utf-8"))
    os.makedirs(FIG_DIR, exist_ok=True)
    make_fig1(summary, q_rows)
    make_fig2(summary)
    make_fig3(summary)
    make_fig4(summary)
    print("GENERATED_FIGURES:", sorted(os.listdir(FIG_DIR)))


if __name__ == "__main__":
    main()
