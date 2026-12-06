"""Build manuscript tables and publication figures from recorded numeric evidence."""

import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "validation/2026-12-05-source-checks"
T = ROOT / "paper/tables"
F = ROOT / "paper/figures"
O = ROOT / "outputs/publication_figures"
LABELS = {
    "REML_only": "REML/Wald",
    "REML_HKSJ": "REML/HKSJ",
    "REML_HKSJ_PI": "REML/modified HKSJ",
    "REML_guidance": "Conditional HKSJ/Wald",
    "DL": "DL/Wald",
}
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    }
)


def save(fig, name):
    F.mkdir(exist_ok=True, parents=True)
    O.mkdir(exist_ok=True, parents=True)
    fig.savefig(F / f"{name}.svg", bbox_inches="tight")
    svg_path = F / f"{name}.svg"
    svg_path.write_text(
        "\n".join(line.rstrip() for line in svg_path.read_text().splitlines()) + "\n"
    )
    fig.savefig(O / f"{name}.png", dpi=300, bbox_inches="tight")
    fig.savefig(O / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)


def markdown_table(table):
    return (
        "| "
        + " | ".join(table["headers"])
        + " |\n| "
        + " | ".join(["---"] * len(table["headers"]))
        + " |\n"
        + "\n".join("| " + " | ".join(map(str, row)) + " |" for row in table["rows"])
        + "\n\n"
        + table["note"]
        + "\n"
    )


def main():
    s = pd.read_csv(E / "sensitivity_summary.csv")
    p = s[s.cohort.eq("primary_no_design_footnote")]
    c = pd.read_csv(E / "component_comparisons.csv")
    w = pd.read_csv(T / "continuous_method_comparisons.csv")
    tables = []
    tables.append(
        {
            "title": "Table 1. Changes in CI/null classification against DL/Wald",
            "headers": [
                "Procedure",
                "Loss, n",
                "Gain, n",
                "Any change, n/N (%)",
            ],
            "rows": [
                [
                    LABELS[r.comparator],
                    int(r.n_sig_to_nonsig),
                    int(r.n_nonsig_to_sig),
                    f"{int(r.n_sig_flips)}/4,000 ({100 * r.sig_flip_rate:.2f})",
                ]
                for r in p.itertuples()
            ],
            "note": "All procedures use the same paired study inputs. Loss means that an interval excluding the null under DL/Wald includes it under the comparator. Fourteen REML comparisons are unavailable; the denominator here is 4,000. Percentages describe this selected corpus.",
        }
    )
    tables.append(
        {
            "title": "Table 2. Component-specific changes in CI/null classification",
            "headers": ["Paired contrast", "Loss, n", "Gain, n", "Any change, n/N (%)"],
            "rows": [
                [
                    f"{LABELS[r.baseline]} to {LABELS[r.comparator]}",
                    int(r.n_sig_to_nonsig),
                    int(r.n_nonsig_to_sig),
                    f"{int(r.n_changes)}/4,000 ({100 * r.n_changes / 4000:.2f})",
                ]
                for r in c.itertuples()
            ],
            "note": "Loss and gain are defined relative to the first named procedure. REML contrasts share the identical fitted mean and heterogeneity estimate. The modified-HKSJ floor changes 279 classifications relative to raw HKSJ; this is not the difference between their separate discordance counts against DL/Wald.",
        }
    )
    tables.append(
        {
            "title": "Table 3. Within-analysis interval-width ratios",
            "headers": [
                "Numerator / denominator",
                "Defined ratios, n",
                "Median (IQR)",
                "5th–95th percentile",
            ],
            "rows": [
                [
                    f"{LABELS[r.comparator]} / {LABELS[r.baseline]}",
                    int(r.n_width_ratios),
                    f"{r.width_ratio_median:.2f} ({r.width_ratio_p25:.2f}–{r.width_ratio_p75:.2f})",
                    f"{r.width_ratio_p05:.2f}–{r.width_ratio_p95:.2f}",
                ]
                for r in w.itertuples()
            ],
            "note": "Widths are measured on the log OR or log RR scale and compared within each analysis. Ratios are dimensionless. Three raw-HKSJ widths are zero; ratios with these as the denominator are undefined, leaving 3,997 modified/raw-HKSJ ratios. Continuous summaries come from the independent replay, which reproduced every frozen primary classification pattern. IQR, interquartile range.",
        }
    )
    cohorts = [
        ("export_concordant_all_versions", "All compatible versions and design flags"),
        ("highest_version_export_concordant", "Highest versions, including design flags"),
        ("primary_no_design_footnote", "Primary cohort"),
        ("primary_k_ge_3", "Primary with k ≥ 3"),
        ("primary_one_per_review", "One analysis per review"),
    ]
    rows = []
    for key, label in cohorts:
        a = s[(s.cohort == key) & (s.comparator == "REML_HKSJ_PI")].iloc[0]
        b = s[(s.cohort == key) & (s.comparator == "REML_guidance")].iloc[0]
        rows.append(
            [
                label,
                int(a.n_comparable),
                f"{int(a.n_sig_flips)} ({100 * a.sig_flip_rate:.2f})",
                f"{int(b.n_sig_flips)} ({100 * b.sig_flip_rate:.2f})",
            ]
        )
    tables.append(
        {
            "title": "Table 4. Cohort sensitivity analyses",
            "headers": ["Cohort", "Paired N", "Modified HKSJ, n (%)", "Conditional rule, n (%)"],
            "rows": rows,
            "note": "All classification changes use the newly calculated DL/Wald baseline. Cohorts overlap and are sensitivity analyses, not independent replications. One analysis per review is selected by an outcome-independent identifier hash.",
        }
    )
    (T / "publication_tables.json").write_text(
        json.dumps(tables, indent=2, ensure_ascii=False) + "\n"
    )
    for i, t in enumerate(tables, 1):
        pd.DataFrame(t["rows"], columns=t["headers"]).to_csv(T / f"table_{i}.csv", index=False)

    fig, ax = plt.subplots(figsize=(7.2, 8.0))
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    stages = [
        ("Frozen source snapshot", "595 files; 591 CD identifiers\n108,732 source rows"),
        ("Comparison/outcome keys", "21,288 analyses"),
        ("Complete OR/RR-compatible inputs", "4,086 analyses"),
        ("Highest available review versions", "4,072 analyses"),
        ("Primary cohort", "4,014 analyses; 419 CD identifiers"),
        ("Paired comparisons", "4,000 analyses"),
    ]
    ys = np.linspace(0.90, 0.12, len(stages))
    for i, ((title, detail), y) in enumerate(zip(stages, ys)):
        ax.add_patch(
            FancyBboxPatch(
                (0.03, y - 0.051),
                0.61,
                0.102,
                boxstyle="round,pad=0.008,rounding_size=.012",
                facecolor="#F0F4F7",
                edgecolor="#42566B",
                linewidth=1,
            )
        )
        ax.text(0.335, y + 0.020, title, ha="center", va="center", fontsize=10, fontweight="bold")
        ax.text(0.335, y - 0.020, detail, ha="center", va="center", fontsize=10)
        if i < len(stages) - 1:
            ax.annotate(
                "",
                xy=(0.335, ys[i + 1] + 0.060),
                xytext=(0.335, y - 0.060),
                arrowprops={"arrowstyle": "->", "color": "#42566B"},
            )
    exclusions = [
        (2, "17,202 keys outside\ncompatibility/label criteria"),
        (3, "14 older-version\nanalyses removed"),
        (4, "58 design-footnote\nanalyses excluded"),
        (5, "14 REML fits\nunavailable"),
    ]
    for i, label in exclusions:
        y = (ys[i - 1] + ys[i]) / 2
        ax.annotate(
            "",
            xy=(0.715, y),
            xytext=(0.335, y),
            arrowprops={"arrowstyle": "->", "color": "#777777"},
        )
        ax.text(0.725, y, label, ha="left", va="center", fontsize=9)
    save(fig, "figure_1_cohort_flow")

    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    loss = p.n_sig_to_nonsig.to_numpy() / 40
    gain = p.n_nonsig_to_sig.to_numpy() / 40
    y = np.arange(4)
    ax.barh(y, loss, color="#D55E00", height=0.58, label="Excludes to includes null")
    ax.barh(y, gain, left=loss, color="#0072B2", height=0.58, label="Includes to excludes null")
    for i, r in enumerate(p.itertuples()):
        ax.text(
            loss[i] + gain[i] + 0.30,
            y[i],
            f"{int(r.n_sig_flips):,} ({100 * r.sig_flip_rate:.2f}%)",
            va="center",
            fontsize=9,
        )
    ax.set_yticks(y, [LABELS[x] for x in p.comparator])
    ax.invert_yaxis()
    ax.set_xlim(0, 20.8)
    ax.set_xlabel("Changed CI/null classification (% of 4,000 paired analyses)")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.grid(True, color="#E5E5E5", zorder=0)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.20), ncol=2, frameon=False, fontsize=9)
    fig.subplots_adjust(left=0.32, bottom=0.25)
    save(fig, "figure_2_directed_changes")

    data = w.iloc[[0, 1, 2, 4]]
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    boxes = [
        {
            "label": f"{LABELS[r.comparator]}\nversus {LABELS[r.baseline]}",
            "med": r.width_ratio_median,
            "q1": r.width_ratio_p25,
            "q3": r.width_ratio_p75,
            "whislo": r.width_ratio_p05,
            "whishi": r.width_ratio_p95,
            "fliers": [],
        }
        for r in data.itertuples()
    ]
    ax.bxp(
        boxes,
        vert=False,
        patch_artist=True,
        boxprops={"facecolor": "#BED7EA", "edgecolor": "#34526F"},
        medianprops={"color": "black", "linewidth": 1.5},
        whiskerprops={"color": "#34526F"},
        capprops={"color": "#34526F"},
        showfliers=False,
        widths=0.55,
    )
    ax.set_xscale("log", base=2)
    ax.set_xlim(0.5, 8)
    ax.set_xticks([0.5, 1, 2, 4, 8], ["0.5", "1", "2", "4", "8"])
    ax.axvline(1, color="#777777", linestyle="--", linewidth=1)
    ax.invert_yaxis()
    ax.set_xlabel("Within-analysis interval-width ratio (logarithmic axis)")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    fig.subplots_adjust(left=0.34)
    save(fig, "figure_3_interval_widths")

    manuscript = ROOT / "paper/manuscript.md"
    text = manuscript.read_text()
    a = text.index("## Tables and figures")
    b = text.index("[^dl]:")
    block = "## Tables and figures\n\n"
    for table in tables:
        block += f"### {table['title']}\n\n" + markdown_table(table) + "\n"
    captions = [
        (
            "figure_1_cohort_flow",
            "Figure 1. Construction of the source-compatible binary benchmark. Excluded keys are outside the defined benchmark and are not classified as erroneous reviews.",
        ),
        (
            "figure_2_directed_changes",
            "Figure 2. Directed CI/null classification changes against DL/Wald. All bars use denominator 4,000. Colours distinguish loss and gain of null exclusion.",
        ),
        (
            "figure_3_interval_widths",
            "Figure 3. Within-analysis interval-width ratios. Boxes show quartiles and medians; whiskers show the 5th and 95th percentiles. The reference line is one. Each contrast uses the specified denominator procedure and the same study inputs; widths are on the log-effect scale.",
        ),
    ]
    for name, caption in captions:
        block += f"### {caption}\n\n![{caption}](figures/{name}.svg)\n\n"
    manuscript.write_text(text[:a] + block + text[b:])

    def html_table(t):
        return pd.DataFrame(t["rows"], columns=t["headers"]).to_html(
            index=False, escape=True, border=0
        )

    repo = "https://github.com/mahmood726-cyber/cochrane-modern-re/blob/fix/scientific-validation-2026-12-05/"
    html = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Binary meta-analysis methods: unpublished manuscript</title><meta name="description" content="Unpublished reproducible Cochrane-derived binary methods benchmark: 4,014 eligible analyses from 419 review identifiers."><style>body{font:17px/1.55 system-ui,sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#18222d}h1,h2{line-height:1.2}table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #ccd3da;padding:.5rem;text-align:left}th{background:#edf2f6}a{color:#175c8e}svg{width:100%;height:auto}.figure{max-width:740px;margin:1.5rem auto}.note{border-left:4px solid #527591;padding:.5rem 1rem;background:#f1f5f8}footer{border-top:1px solid #ccd3da;margin-top:2rem;padding-top:1rem;font-size:14px}</style></head><body><p>Unpublished author-review manuscript, 6 December 2026</p><h1>Separating heterogeneity estimation from interval choice in binary meta-analysis</h1><p>A reproducible Cochrane-derived benchmark with 4,014 eligible analyses from 419 review identifiers and 4,000 paired comparisons.</p><p class="note">This page describes newly calculated method comparisons in a selected corpus. The manuscript is a methodological replication and extension. It does not reconstruct original pooled settings or establish changed clinical conclusions. Earlier diagnostic results are superseded.</p>"""
    html += f'<p><a href="{repo}paper/manuscript.md">Read the complete manuscript</a>; <a href="{repo}paper/supplementary_methods.md">supplementary methods</a>; <a href="{repo}paper/AUTHOR_REVIEW_AND_EDITORIAL_HANDOFF.md">author and editorial handoff</a>.</p>'
    for t in tables:
        html += "<h2>" + t["title"] + "</h2>" + html_table(t) + "<p>" + t["note"] + "</p>"
    for name, caption in captions:
        svg = (F / f"{name}.svg").read_text()
        svg = svg[svg.index("<svg") :]
        html += "<h2>" + caption + '</h2><div class="figure">' + svg + "</div>"
    html += "<footer>Frozen input SHA-256: ecd7a18b5310f2d2657a745dc71db13f3c28d2d8500489ca5f61032bdf63397a. Full computational baseline and review-branch history are linked from the manuscript. Independent human peer review and final author declarations remain before acceptance.</footer></body></html>"
    (ROOT / "docs/index.html").write_text(
        "\n".join(line.rstrip() for line in html.splitlines()) + "\n"
    )
    print(
        "Four machine-readable tables, three vector figures and the current manuscript overview prepared."
    )


if __name__ == "__main__":
    main()
