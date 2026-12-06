"""Export the author-review manuscript and supplement as structured Word documents.

Requires python-docx, pandas and lxml. Native notes use self-contained OOXML
construction. PDF rendering is a separate
production check; no published/accepted metadata are fabricated.
"""

from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "paper/tables"
E = ROOT / "validation/2026-12-05-source-checks"
LABELS = {
    "DL": "DL/Wald",
    "REML_only": "REML/Wald",
    "REML_HKSJ": "REML/HKSJ",
    "REML_HKSJ_PI": "REML/modified HKSJ",
    "REML_guidance": "Conditional HKSJ/Wald",
}


def document(label):
    d = Document()
    s = d.sections[0]
    s.page_width = Inches(8.5)
    s.page_height = Inches(11)
    s.top_margin = s.bottom_margin = s.left_margin = s.right_margin = Inches(1)
    s.header_distance = s.footer_distance = Inches(0.45)
    for sty in d.styles:
        if sty.type in (1, 2):
            sty.font.name = "Times New Roman"
            sty.font.color.rgb = RGBColor(0, 0, 0)
            rpr = sty.element.get_or_add_rPr()
            fonts = rpr.find(qn("w:rFonts"))
            if fonts is not None:
                for key in list(fonts.attrib):
                    if "Theme" in key:
                        del fonts.attrib[key]
                for lang in ["ascii", "hAnsi", "cs", "eastAsia"]:
                    fonts.set(qn("w:" + lang), "Times New Roman")
    n = d.styles["Normal"]
    n.font.size = Pt(12)
    n.paragraph_format.line_spacing = 1.1
    n.paragraph_format.space_after = Pt(6)
    for name, size in [("Title", 18), ("Heading 1", 15), ("Heading 2", 12), ("Heading 3", 12)]:
        sty = d.styles[name]
        sty.font.size = Pt(size)
        sty.font.bold = name != "Title"
        sty.font.color.rgb = RGBColor(0, 0, 0)
        sty.paragraph_format.space_before = Pt(12 if name != "Title" else 0)
        sty.paragraph_format.space_after = Pt(6)
        sty.paragraph_format.keep_with_next = True
    for border in d.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")
    d.styles["Caption"].font.name = "Times New Roman"
    d.styles["Caption"].font.size = Pt(10)
    d.styles["Caption"].font.color.rgb = RGBColor(0, 0, 0)
    h = s.header.paragraphs[0]
    h.text = label + ", author-review draft"
    h.style = "Normal"
    for r in h.runs:
        r.font.size = Pt(9)
    p = s.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.add_run("Unpublished, 6 December 2026").font.size = Pt(9)
    tab = OxmlElement("w:ptab")
    for k, v in [("alignment", "right"), ("relativeTo", "margin"), ("leader", "none")]:
        tab.set(qn("w:" + k), v)
    p.add_run()._r.append(tab)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    p._p.append(field)
    d.core_properties.title = label
    d.core_properties.author = "Mahmood Ahmad"
    d.core_properties.subject = "Unpublished methodological research, author-review manuscript"
    return d


def hyperlink(p, label, url):
    rel = p.part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), rel)
    r = OxmlElement("w:r")
    pr = OxmlElement("w:rPr")
    fonts = OxmlElement("w:rFonts")
    fonts.set(qn("w:ascii"), "Times New Roman")
    fonts.set(qn("w:hAnsi"), "Times New Roman")
    pr.append(fonts)
    r.append(pr)
    t = OxmlElement("w:t")
    t.text = label
    r.append(t)
    h.append(r)
    p._p.append(h)


def mathematical_text(p, text):
    """Use editable native character formatting for common inline notation."""
    for token in re.split(r"(10\^[−-]?\d+|[wvy]_i)", text):
        if re.fullmatch(r"10\^[−-]?\d+", token):
            p.add_run("10")
            p.add_run(token[3:]).font.superscript = True
        elif re.fullmatch(r"[wvy]_i", token):
            p.add_run(token[0])
            p.add_run("i").font.subscript = True
        elif token:
            p.add_run(token)


def inline(p, text, notes=None, pending=None):
    pattern = r"(\[\^[^\]]+\]|\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\(https?://[^)]+\))"
    for part in re.split(pattern, text):
        if not part:
            continue
        if part.startswith("[^") and part.endswith("]"):
            key = part[2:-1]
            assert notes is not None and key in notes, key
            marker = f"[[FN{len(pending) + 1:03d}]]"
            p.add_run(marker)
            pending.append((marker, notes[key]))
        elif part.startswith("**") and part.endswith("**"):
            p.add_run(part[2:-2]).bold = True
        elif part.startswith("`") and part.endswith("`"):
            p.add_run(part[1:-1]).font.size = Pt(10)
        elif part.startswith("[") and "](" in part:
            label, url = part[1:-1].split("](", 1)
            hyperlink(p, label, url)
        else:
            mathematical_text(p, part)


def table(d, headers, rows, widths=None):
    t = d.add_table(rows=1, cols=len(headers))
    t.autofit = False
    if widths is None:
        widths = [6.5 / len(headers)] * len(headers)
    for col, width in zip(t.columns, widths):
        col.width = Inches(width)
    for c, width, label in zip(t.rows[0].cells, widths, headers):
        c.width = Inches(width)
        c.text = str(label)
    for values in rows:
        cells = t.add_row().cells
        for cell, width, value in zip(cells, widths, values):
            cell.width = Inches(width)
            cell.text = str(value)
    numeric_columns = {
        j
        for j in range(len(headers))
        if rows and sum(bool(re.match(r"^[+−-]?\d", str(row[j]))) for row in rows) > len(rows) / 2
    }
    for index, row in enumerate(t.rows):
        trpr = row._tr.get_or_add_trPr()
        trpr.append(OxmlElement("w:cantSplit"))
        if index == 0:
            trpr.append(OxmlElement("w:tblHeader"))
        for j, cell in enumerate(row.cells):
            pr = cell._tc.get_or_add_tcPr()
            borders = OxmlElement("w:tcBorders")
            for side in ["top", "left", "bottom", "right"]:
                b = OxmlElement("w:" + side)
                b.set(qn("w:val"), "single")
                b.set(qn("w:sz"), "4")
                b.set(qn("w:color"), "D9D9D9")
                borders.append(b)
            pr.append(borders)
            m = OxmlElement("w:tcMar")
            for side in ["top", "left", "bottom", "right"]:
                x = OxmlElement("w:" + side)
                x.set(qn("w:w"), "85")
                x.set(qn("w:type"), "dxa")
                m.append(x)
            pr.append(m)
            if index == 0:
                shade = OxmlElement("w:shd")
                shade.set(qn("w:fill"), "EEEEEE")
                pr.append(shade)
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.keep_with_next = index == 0
                p.alignment = (
                    WD_ALIGN_PARAGRAPH.RIGHT if j in numeric_columns else WD_ALIGN_PARAGRAPH.LEFT
                )
                for r in p.runs:
                    r.font.name = "Times New Roman"
                    r.font.size = Pt(10)
                    r.bold = index == 0
    return t


def caption(d, text, new_page=False):
    p = d.add_paragraph(text, style="Caption")
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.page_break_before = new_page
    p.paragraph_format.space_before = Pt(10)
    for r in p.runs:
        r.bold = True
    return p


def body(d, text, notes=None, pending=None):
    paragraphs = text.strip().split("\n\n")
    for block in paragraphs:
        if block.startswith("[^"):
            continue
        if block.startswith("### "):
            d.add_paragraph(block[4:].strip(), style="Heading 2")
        elif block.startswith("## "):
            d.add_paragraph(block[3:].strip(), style="Heading 1")
        elif block.startswith("# "):
            d.add_paragraph(block[2:].strip(), style="Title")
        elif block.startswith("```"):
            for line in block.splitlines()[1:-1]:
                p = d.add_paragraph(line)
                p.paragraph_format.line_spacing = 1.0
                for r in p.runs:
                    r.font.size = Pt(9)
        elif block.startswith("| "):
            ls = block.splitlines()
            headers = [x.strip() for x in ls[0].strip("|").split("|")]
            rows = [
                [x.strip() for x in l.strip("|").split("|")] for l in ls[2:] if l.startswith("|")
            ]
            table(d, headers, rows, [1.5, 5] if len(headers) == 2 else None)
        elif re.match(r"^\d+\. ", block):
            for line in block.splitlines():
                p = d.add_paragraph(style="List Number")
                inline(p, re.sub(r"^\d+\. ", "", line), notes, pending)
        else:
            p = d.add_paragraph()
            inline(p, block.replace("\n", " "), notes, pending)


def native_notes(path, pending):
    """Add true OOXML footnotes and their links without external build tooling."""
    with zipfile.ZipFile(path) as source:
        parts = {name: source.read(name) for name in source.namelist()}
    W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    P = "http://schemas.openxmlformats.org/package/2006/relationships"
    CT = "http://schemas.openxmlformats.org/package/2006/content-types"
    ns = {"w": W}
    document_xml = etree.fromstring(parts["word/document.xml"])
    notes = etree.Element(qn("w:footnotes"), nsmap={"w": W, "r": R})
    note_rels = etree.Element("{" + P + "}Relationships", nsmap={None: P})
    for number, kind in [(-1, "separator"), (0, "continuationSeparator")]:
        note = etree.SubElement(
            notes, qn("w:footnote"), {qn("w:id"): str(number), qn("w:type"): kind}
        )
        paragraph = etree.SubElement(note, qn("w:p"))
        run = etree.SubElement(paragraph, qn("w:r"))
        etree.SubElement(run, qn("w:" + kind))

    def text_run(parent, value):
        run = etree.SubElement(parent, qn("w:r"))
        node = etree.SubElement(run, qn("w:t"))
        node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        node.text = value

    for number, (marker, text) in enumerate(pending, 1):
        found = document_xml.xpath(".//w:r[w:t=$marker]", namespaces=ns, marker=marker)
        if len(found) != 1:
            raise ValueError("Footnote marker missing or ambiguous: " + marker)
        original = found[0]
        replacement = etree.Element(qn("w:r"))
        pr = etree.SubElement(replacement, qn("w:rPr"))
        etree.SubElement(pr, qn("w:vertAlign"), {qn("w:val"): "superscript"})
        etree.SubElement(replacement, qn("w:footnoteReference"), {qn("w:id"): str(number)})
        original.getparent().replace(original, replacement)
        note = etree.SubElement(notes, qn("w:footnote"), {qn("w:id"): str(number)})
        paragraph = etree.SubElement(note, qn("w:p"))
        pr = etree.SubElement(paragraph, qn("w:pPr"))
        etree.SubElement(pr, qn("w:pStyle"), {qn("w:val"): "FootnoteText"})
        run = etree.SubElement(paragraph, qn("w:r"))
        pr = etree.SubElement(run, qn("w:rPr"))
        etree.SubElement(pr, qn("w:vertAlign"), {qn("w:val"): "superscript"})
        etree.SubElement(run, qn("w:footnoteRef"))
        text_run(paragraph, " ")
        urls = re.findall(r"https?://[^\s]+", text)
        url = urls[0].rstrip(".,;") if urls else None
        quoted = re.search("“([^”]+)”", text)
        label = quoted.group(1) if quoted and url else url
        if url and label in text:
            before, after = text.split(label, 1)
            text_run(paragraph, before)
            rid = "rId" + str(number)
            etree.SubElement(
                note_rels,
                "{" + P + "}Relationship",
                Id=rid,
                Type=R + "/hyperlink",
                Target=url,
                TargetMode="External",
            )
            h = etree.SubElement(paragraph, qn("w:hyperlink"), {qn("r:id"): rid})
            text_run(h, label)
            text_run(paragraph, after)
        else:
            text_run(paragraph, text)
    styles = etree.fromstring(parts["word/styles.xml"])
    style = etree.SubElement(
        styles, qn("w:style"), {qn("w:type"): "paragraph", qn("w:styleId"): "FootnoteText"}
    )
    etree.SubElement(style, qn("w:name"), {qn("w:val"): "Footnote Text"})
    etree.SubElement(style, qn("w:basedOn"), {qn("w:val"): "Normal"})
    pr = etree.SubElement(style, qn("w:pPr"))
    etree.SubElement(
        pr,
        qn("w:spacing"),
        {qn("w:before"): "0", qn("w:after"): "0", qn("w:line"): "240", qn("w:lineRule"): "auto"},
    )
    pr = etree.SubElement(style, qn("w:rPr"))
    etree.SubElement(
        pr, qn("w:rFonts"), {qn("w:ascii"): "Times New Roman", qn("w:hAnsi"): "Times New Roman"}
    )
    etree.SubElement(pr, qn("w:sz"), {qn("w:val"): "20"})
    rels = etree.fromstring(parts["word/_rels/document.xml.rels"])
    used = {r.get("Id") for r in rels}
    index = 1
    while "rId" + str(index) in used:
        index += 1
    etree.SubElement(
        rels,
        "{" + P + "}Relationship",
        Id="rId" + str(index),
        Type=R + "/footnotes",
        Target="footnotes.xml",
    )
    ct = etree.fromstring(parts["[Content_Types].xml"])
    etree.SubElement(
        ct,
        "{" + CT + "}Override",
        PartName="/word/footnotes.xml",
        ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml",
    )
    updates = {
        "word/document.xml": document_xml,
        "word/footnotes.xml": notes,
        "word/styles.xml": styles,
        "word/_rels/document.xml.rels": rels,
        "[Content_Types].xml": ct,
        "word/_rels/footnotes.xml.rels": note_rels,
    }
    for name, node in updates.items():
        parts[name] = etree.tostring(node, xml_declaration=True, encoding="UTF-8", standalone=True)
    temporary = path.with_suffix(".notes.tmp.docx")
    with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as destination:
        for name, data in parts.items():
            destination.writestr(name, data)
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    text = (ROOT / "paper/manuscript.md").read_text()
    notes = dict(re.findall(r"^\[\^([^\]]+)\]: (.+)$", text, re.MULTILINE))
    maintext = text.split("## Tables and figures")[0]
    pending = []
    d = document("Binary meta-analysis methods")
    body(d, maintext, notes, pending)
    d.add_paragraph("Tables", style="Heading 1").paragraph_format.page_break_before = True
    tables = json.loads((TABLES / "publication_tables.json").read_text())
    for i, t in enumerate(tables):
        caption(d, t["title"], new_page=i == 2)
        widths = (
            [2.65, 0.75, 0.75, 2.35]
            if i < 2
            else [2.8, 0.65, 1.5, 1.55]
            if i == 2
            else [2.65, 0.65, 1.6, 1.6]
        )
        table(d, t["headers"], t["rows"], widths)
        p = d.add_paragraph(t["note"])
        p.paragraph_format.space_after = Pt(10)
        for r in p.runs:
            r.font.size = Pt(10)
    figures = [
        (
            "figure_1_cohort_flow",
            "Figure 1. Construction of the source-compatible binary benchmark. Excluded keys fall outside the defined benchmark; they are not classified as erroneous reviews.",
        ),
        (
            "figure_2_directed_changes",
            "Figure 2. Directed CI/null classification changes against DL/Wald. All bars use denominator 4,000. Colours distinguish loss and gain of null exclusion.",
        ),
        (
            "figure_3_interval_widths",
            "Figure 3. Within-analysis interval-width ratios. Boxes show quartiles and medians; whiskers show 5th and 95th percentiles. The reference line is one. The specified paired procedures use identical study inputs and widths on the log-effect scale.",
        ),
    ]
    for i, (name, cap) in enumerate(figures):
        caption(d, cap, new_page=True)
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(
            str(ROOT / "outputs/publication_figures" / f"{name}.png"),
            width=Inches(6.2 if i else 6.25),
        )
        # Describe the drawing for assistive technology.
        for drawing in p._p.xpath(".//wp:docPr"):
            drawing.set("descr", cap)
    path = args.output_dir / "Article_1_First_Draft_2026-12-06.docx"
    d.save(path)
    native_notes(path, pending)

    sup = document("Binary meta-analysis supplementary methods")
    body(sup, (ROOT / "paper/supplementary_methods.md").read_text())
    sup.add_paragraph(
        "Supplementary tables", style="Heading 1"
    ).paragraph_format.page_break_before = True
    s = pd.read_csv(E / "sensitivity_summary.csv")
    primary = s[s.cohort == "primary_no_design_footnote"]
    linked = s[s.cohort == "primary_label_linked_cluster_sensitivity"].set_index("comparator")
    rows = []
    for r in primary.itertuples():
        l = linked.loc[r.comparator]
        rows.append(
            [
                LABELS[r.comparator],
                f"{100 * r.review_cluster_ci_lo:.2f}–{100 * r.review_cluster_ci_hi:.2f}",
                f"{100 * l.review_cluster_ci_lo:.2f}–{100 * l.review_cluster_ci_hi:.2f}",
                f"{100 * r.review_weighted_rate:.2f}",
            ]
        )
    caption(sup, "Table S1. Exploratory clustering sensitivity (%)")
    table(
        sup,
        ["Procedure", "CD-cluster interval", "Label-component interval", "Mean within review"],
        rows,
        [2.35, 1.45, 1.45, 1.25],
    )
    sup.add_paragraph(
        "Percentile ranges use 10,000 resamples. They are exploratory sensitivity summaries for this convenience corpus, not population-prevalence intervals. The point proportions do not change when the resampling unit changes."
    )
    f = pd.read_csv(TABLES / "effect_family_and_k_sensitivity.csv")
    rows = []
    for (family, k), g in f.groupby(["effect_family", "k_group"], sort=False):
        values = g.set_index("comparator")
        n = int(g.n_comparable.iloc[0])
        rows.append(
            [family + ", " + k, str(n)]
            + [
                f"{int(values.loc[m, 'n_changes'])} ({100 * values.loc[m, 'n_changes'] / n:.2f})"
                for m in list(LABELS)[1:]
            ]
        )
    caption(sup, "Table S2. Effect-family and study-count sensitivity, changes n (%)")
    table(
        sup,
        ["Family, k", "Paired N", "REML/Wald", "HKSJ", "Modified HKSJ", "Conditional"],
        rows,
        [1.15, 0.65, 1.1, 1.1, 1.25, 1.25],
    )
    sup.add_paragraph(
        "Every contrast uses DL/Wald as baseline. These are overlapping descriptive strata, not formal tests of subgroup differences."
    )
    nd = pd.read_csv(TABLES / "nondegenerate_interval_sensitivity.csv")
    caption(sup, "Table S3. Excluding the three analyses with q = 0")
    table(
        sup,
        ["Procedure", "Loss, n", "Gain, n", "Any change, n/N (%)"],
        [
            [
                LABELS[r.comparator],
                int(r.n_loss),
                int(r.n_gain),
                f"{int(r.n_changes)}/{int(r.n_comparable):,} ({100 * r.n_changes / r.n_comparable:.2f})",
            ]
            for r in nd.itertuples()
        ],
        [2.65, 0.75, 0.75, 2.35],
    )
    sup.add_paragraph(
        "Degenerate HKSJ formula outputs", style="Heading 1"
    ).paragraph_format.page_break_before = True
    caption(sup, "Table S4. Three q = 0 analyses, all with k = 2")
    deg = pd.read_csv(TABLES / "degenerate_hksj_intervals.csv")
    rows = []
    for mid, g in deg.groupby("ma_id", sort=False):
        r = g.set_index("method")
        w = r.loc["DL"]
        h = r.loc["REML_HKSJ"]
        m = r.loc["REML_HKSJ_PI"]
        cd, group, number = mid.split("__")
        label = cd.replace("_data", "").replace("_pub", ".pub") + "\n" + group + "/" + number
        rows.append(
            [
                label,
                f"{w.estimate:.3f}",
                f"{w.ci_lo:.3f} to {w.ci_hi:.3f}",
                f"{h.ci_lo:.3f} to {h.ci_hi:.3f}",
                f"{m.ci_lo:.3f} to {m.ci_hi:.3f}",
            ]
        )
    table(
        sup,
        ["Review, analysis", "Log effect", "DL/REML Wald CI", "Raw HKSJ CI", "Modified HKSJ CI"],
        rows,
        [1.5, 0.65, 1.4, 1.4, 1.55],
    )
    sup.add_paragraph(
        "All intervals are 95% intervals on the log-ratio scale. DL/Wald, REML/Wald and the conditional rule coincide in these three cases. Raw HKSJ has zero width because q = 0. The two nonzero point intervals exclude the null under the literal formula; this does not establish precise knowledge of an intervention effect."
    )
    for mid, g in deg.groupby("ma_id", sort=False):
        first = g.iloc[0]
        sup.add_paragraph(f"{mid}: {first.analysis_name}; original review DOI {first.review_doi}.")
    caption(sup, "Table S5. Primary analyses with unavailable REML fits", new_page=True)
    failures = pd.read_csv(E / "native_method_failures.csv").drop_duplicates("ma_id")
    inventory = pd.read_csv(TABLES / "primary_analysis_inventory.csv")
    fail = failures[["ma_id", "reason_code"]].merge(
        inventory[["ma_id", "k", "compatible_effect_family"]], on="ma_id"
    )
    table(
        sup,
        ["Analysis identifier", "k", "Family", "Recorded status"],
        [
            [r.ma_id, int(r.k), r.compatible_effect_family, "REML unavailable"]
            for r in fail.itertuples()
        ],
        [3.1, 0.4, 0.7, 2.3],
    )
    sup.add_paragraph(
        "The runner records a generic r_subprocess_error for unavailable fits. This table does not assert an independently established cause for each failure. R availability defines the primary denominator; independent Python solutions are not substituted."
    )
    sup.save(args.output_dir / "Article_1_Supplement_2026-12-06.docx")

    q = document("Article 1 author and editorial handoff")
    body(q, (ROOT / "paper/AUTHOR_REVIEW_AND_EDITORIAL_HANDOFF.md").read_text())
    q.save(args.output_dir / "Article_1_Author_Review_2026-12-06.docx")
    print(f"Created three editable documents. Main manuscript has {len(pending)} native footnotes.")


if __name__ == "__main__":
    main()
