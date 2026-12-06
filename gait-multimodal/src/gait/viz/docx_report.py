"""Small helper for building a Word (.docx) report with python-docx.

Why a helper: the milestone-6 report is long and is generated from the saved result
files, so headings, tables, figures, equation images and callouts all go through one
place and look the same everywhere. The output opens in Word and imports into Google
Docs (File > Open > Upload in Drive) with tables, images, headings and footers intact.

Inline markup accepted by `Report.p` and the list/table helpers:
    **bold**   *italic*   `code`
Equations are typeset with matplotlib's mathtext and inserted as images, because
equation objects do not survive a round trip through Google Docs reliably.
"""
from __future__ import annotations

import re
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

INK = RGBColor(0x14, 0x20, 0x2B)
MUTED = RGBColor(0x66, 0x72, 0x7D)
ACCENT = RGBColor(0xC4, 0x50, 0x1A)
REF = RGBColor(0x2C, 0x5A, 0x86)
BODY_FONT = "Calibri"
CODE_FONT = "Consolas"

_TOKEN = re.compile(r"(\*\*.+?\*\*|`.+?`|\*[^*\s][^*]*?\*)")


def _shade(cell, hex_fill: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def _borders(table, color="D8DEE3", size=4, inside=True):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    names = ["top", "left", "bottom", "right"] + (["insideH", "insideV"] if inside else [])
    for name in names:
        e = OxmlElement(f"w:{name}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), str(size))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        b.append(e)
    tblPr.append(b)


def _no_borders(table):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for name in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{name}")
        e.set(qn("w:val"), "nil")
        b.append(e)
    tblPr.append(b)


def _cell_margins(table, top=50, bottom=50, left=80, right=80):
    tblPr = table._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{k}")
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    tblPr.append(m)


def _repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    e = OxmlElement("w:tblHeader")
    e.set(qn("w:val"), "true")
    trPr.append(e)


class Report:
    def __init__(self, footer_text: str = ""):
        self.doc = Document()
        self._cache = Path(tempfile.mkdtemp(prefix="gait_eq_"))
        self._eq_n = 0
        sec = self.doc.sections[0]
        sec.left_margin = sec.right_margin = Inches(0.95)
        sec.top_margin, sec.bottom_margin = Inches(0.9), Inches(0.85)
        self.width_in = 8.5 - 2 * 0.95
        st = self.doc.styles
        st["Normal"].font.name = BODY_FONT
        st["Normal"].font.size = Pt(10.5)
        st["Normal"].element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
        st["Normal"].paragraph_format.space_after = Pt(6)
        st["Normal"].paragraph_format.line_spacing = 1.18
        for name, size, color, before, after in (("Heading 1", 18, INK, 20, 8), ("Heading 2", 13.5, INK, 14, 5),
                                                 ("Heading 3", 11.5, REF, 10, 3)):
            h = st[name]
            h.font.name = BODY_FONT
            h.font.size = Pt(size)
            h.font.bold = True
            h.font.color.rgb = color
            h.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
            h.paragraph_format.space_before = Pt(before)
            h.paragraph_format.space_after = Pt(after)
            h.paragraph_format.keep_with_next = True
        if footer_text:
            self._footer(footer_text)

    # ------------------------------------------------------------------ page furniture
    def _footer(self, text):
        p = self.doc.sections[0].footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text + "   |   page ")
        r.font.size = Pt(8.5)
        r.font.color.rgb = MUTED
        run = p.add_run()
        run.font.size = Pt(8.5)
        run.font.color.rgb = MUTED
        for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
            if tag:
                f = OxmlElement("w:fldChar")
                f.set(qn("w:fldCharType"), tag)
                run._r.append(f)
            else:
                it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve")
                it.text = txt
                run._r.append(it)

    # ------------------------------------------------------------------ text
    def _rich(self, par, text, size=None, color=None, bold=None):
        for part in _TOKEN.split(text):
            if not part:
                continue
            if part.startswith("**") and part.endswith("**"):
                r = par.add_run(part[2:-2])
                r.bold = True
            elif part.startswith("`") and part.endswith("`"):
                r = par.add_run(part[1:-1])
                r.font.name = CODE_FONT
                r._element.rPr.rFonts.set(qn("w:eastAsia"), CODE_FONT)
                r.font.size = Pt((size or 10.5) - 1)
                r.font.color.rgb = RGBColor(0x8A, 0x3A, 0x10)
                continue
            elif part.startswith("*") and part.endswith("*") and len(part) > 2:
                r = par.add_run(part[1:-1])
                r.italic = True
            else:
                r = par.add_run(part)
                if bold:
                    r.bold = True
            if size:
                r.font.size = Pt(size)
            if color is not None:
                r.font.color.rgb = color
        return par

    def title(self, text, subtitle="", meta=""):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(26)
        r.font.color.rgb = INK
        if subtitle:
            q = self.doc.add_paragraph()
            q.paragraph_format.space_after = Pt(4)
            rr = q.add_run(subtitle)
            rr.font.size = Pt(13)
            rr.font.color.rgb = ACCENT
        if meta:
            m = self.doc.add_paragraph()
            rr = m.add_run(meta)
            rr.font.size = Pt(9.5)
            rr.font.color.rgb = MUTED

    def h1(self, text):
        return self.doc.add_heading(text, level=1)

    def h2(self, text):
        return self.doc.add_heading(text, level=2)

    def h3(self, text):
        return self.doc.add_heading(text, level=3)

    def p(self, text, size=None, color=None, align=None, after=None, italic=False):
        par = self.doc.add_paragraph()
        self._rich(par, text, size=size, color=color)
        if italic:
            for r in par.runs:
                r.italic = True
        if align == "center":
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if after is not None:
            par.paragraph_format.space_after = Pt(after)
        return par

    def bullets(self, items, size=None):
        for it in items:
            par = self.doc.add_paragraph(style="List Bullet")
            par.paragraph_format.space_after = Pt(2)
            self._rich(par, it, size=size)

    def numbered(self, items):
        for it in items:
            par = self.doc.add_paragraph(style="List Number")
            par.paragraph_format.space_after = Pt(2)
            self._rich(par, it)

    def code(self, text, size=8.5):
        t = self.doc.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        _borders(t, color="D8DEE3")
        _cell_margins(t, 70, 70, 110, 110)
        c = t.rows[0].cells[0]
        _shade(c, "F3F5F6")
        c.paragraphs[0].paragraph_format.space_after = Pt(0)
        lines = text.rstrip("\n").split("\n")
        for i, line in enumerate(lines):
            par = c.paragraphs[0] if i == 0 else c.add_paragraph()
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.05
            r = par.add_run(line if line else " ")
            r.font.name = CODE_FONT
            r._element.rPr.rFonts.set(qn("w:eastAsia"), CODE_FONT)
            r.font.size = Pt(size)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def callout(self, text, fill="F6E2D6", title=None):
        t = self.doc.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        _no_borders(t)
        _cell_margins(t, 90, 90, 150, 150)
        c = t.rows[0].cells[0]
        _shade(c, fill)
        par = c.paragraphs[0]
        par.paragraph_format.space_after = Pt(3)
        if title:
            r = par.add_run(title)
            r.bold = True
            r.font.size = Pt(10.5)
            r.font.color.rgb = ACCENT
            par = c.add_paragraph()
            par.paragraph_format.space_after = Pt(0)
        self._rich(par, text, size=10)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ------------------------------------------------------------------ tables
    def table(self, header, rows, widths=None, size=8.5, right=(), zebra=True, bold_first=False):
        t = self.doc.add_table(rows=1, cols=len(header))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        _borders(t)
        _cell_margins(t)
        for i, h in enumerate(header):
            c = t.rows[0].cells[i]
            _shade(c, "14202B")
            par = c.paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            r = par.add_run(h)
            r.bold = True
            r.font.size = Pt(size)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            if i in right:
                par.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        _repeat_header(t.rows[0])
        for k, row in enumerate(rows):
            cells = t.add_row().cells
            for i, val in enumerate(row):
                par = cells[i].paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                par.paragraph_format.line_spacing = 1.05
                lines = str(val).split("\n")
                for j, line in enumerate(lines):
                    pp = par if j == 0 else cells[i].add_paragraph()
                    pp.paragraph_format.space_after = Pt(0)
                    self._rich(pp, line, size=size, bold=(bold_first and i == 0))
                    if i in right:
                        pp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                if zebra and k % 2 == 1:
                    _shade(cells[i], "F3F5F6")
        if widths:
            for row in t.rows:
                for i, w in enumerate(widths):
                    row.cells[i].width = Inches(w)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    # ------------------------------------------------------------------ figures and equations
    def figure(self, path, width_in=6.4, caption=""):
        par = self.doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = True
        par.paragraph_format.space_after = Pt(2)
        par.add_run().add_picture(str(path), width=Inches(min(width_in, self.width_in)))
        if caption:
            c = self.doc.add_paragraph()
            c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            self._rich(c, caption, size=9, color=MUTED)
            c.paragraph_format.space_after = Pt(10)

    def _render_math(self, tex, fontsize=14):
        self._eq_n += 1
        path = self._cache / f"eq_{self._eq_n}.png"
        fig = plt.figure(figsize=(0.1, 0.1))
        fig.text(0, 0, f"${tex}$", fontsize=fontsize, color="#14202B")
        fig.savefig(path, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="white")
        plt.close(fig)
        return path

    def equation(self, tex, number, note=None, fontsize=14):
        """Equation image centred, with its plan number at the right, and a one-line note."""
        img = self._render_math(tex, fontsize)
        t = self.doc.add_table(rows=1, cols=2)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        _no_borders(t)
        _cell_margins(t, 40, 40, 60, 60)
        a, b = t.rows[0].cells
        a.width, b.width = Inches(self.width_in - 0.7), Inches(0.7)
        pa = a.paragraphs[0]
        pa.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pa.paragraph_format.space_after = Pt(0)
        from PIL import Image
        wpx, _ = Image.open(img).size
        pa.add_run().add_picture(str(img), width=Inches(min(self.width_in - 0.8, wpx / 240 * 1.0)))
        pb = b.paragraphs[0]
        pb.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        pb.paragraph_format.space_after = Pt(0)
        r = pb.add_run(f"({number})")
        r.font.size = Pt(10)
        r.font.color.rgb = MUTED
        if note:
            n = self.doc.add_paragraph()
            n.paragraph_format.space_after = Pt(8)
            n.paragraph_format.left_indent = Inches(0.25)
            self._rich(n, note, size=9.5, color=MUTED)
        else:
            self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(str(path))
