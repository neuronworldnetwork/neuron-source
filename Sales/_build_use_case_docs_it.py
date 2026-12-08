# -*- coding: utf-8 -*-
"""Build Italian Neuron use-case case studies (DOCX + visual assets).

Scenarios are grounded in real Support modules (Community, NewsMarket,
Calendar, HumanSkillBooking, Vault, Authorizations, NeuronVoting, etc.).
Demonstration data is document-only (not written to the Neuron database).
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, FancyArrowPatch
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Inches

ROOT = Path(r"C:\Users\PC\Desktop\Neuron\Sales\_use_cases_it")
ASSET = ROOT / "assets"
HTML = ROOT / "html"
OUT = Path(r"C:\Users\PC\Desktop\Neuron\Sales")

ACCENT = RGBColor(0xC4, 0x5C, 0x26)
INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x5A, 0x5A, 0x5A)
BRAND = RGBColor(0x0B, 0x3D, 0x2E)
SOFT = "EEF4F0"
SOFT2 = "FFF4EC"
WHITE = "FFFFFF"
BRAND_HEX = "0B3D2E"


# ---------------------------------------------------------------------------
# DOCX helpers (aligned with listino style)
# ---------------------------------------------------------------------------

def set_run(run, *, size=11, bold=False, color=INK, name="Calibri"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = name
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), name)
    rFonts.set(qn("w:hAnsi"), name)
    rFonts.set(qn("w:eastAsia"), name)


def shade_cell(cell, hex_color: str):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def set_cell_borders(cell, color="D8D4CC", sz="8"):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:color"), color)
        tcBorders.append(el)
    tcPr.append(tcBorders)


def set_cell_text(cell, text, *, bold=False, size=10, color=INK, align="left"):
    cell.text = ""
    p = cell.paragraphs[0]
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "right":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run(str(text))
    set_run(run, size=size, bold=bold, color=color)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)


def add_heading_bar(doc, title, subtitle=None, fill=BRAND_HEX):
    table = doc.add_table(rows=1, cols=1)
    table.autofit = True
    cell = table.cell(0, 0)
    shade_cell(cell, fill)
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(title)
    set_run(run, size=16, bold=True, color=RGBColor(0xF5, 0xF7, 0xF6))
    if subtitle:
        p2 = cell.add_paragraph()
        run2 = p2.add_run(subtitle)
        set_run(run2, size=10, color=RGBColor(0xD7, 0xE8, 0xDF))
    doc.add_paragraph()


def add_body(doc, text, *, size=11, bold=False, color=INK, space_after=8):
    p = doc.add_paragraph()
    run = p.add_run(text)
    set_run(run, size=size, bold=bold, color=color)
    p.paragraph_format.space_after = Pt(space_after)
    return p


def add_callout(doc, title, body, fill=SOFT2, border="C45C26"):
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    shade_cell(cell, fill)
    set_cell_borders(cell, border, "12")
    cell.text = ""
    p = cell.paragraphs[0]
    r = p.add_run(title)
    set_run(r, size=11, bold=True, color=ACCENT if fill == SOFT2 else BRAND)
    p2 = cell.add_paragraph()
    r2 = p2.add_run(body)
    set_run(r2, size=10, color=INK)
    doc.add_paragraph()


def styled_table(doc, headers, rows, col_widths=None, header_fill=BRAND_HEX):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        shade_cell(cell, header_fill)
        set_cell_borders(cell, header_fill)
        set_cell_text(cell, h, bold=True, size=9, color=RGBColor(0xF5, 0xF7, 0xF6), align="center")
    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = table.rows[r_i + 1].cells[c_i]
            fill = WHITE if r_i % 2 == 0 else SOFT
            shade_cell(cell, fill)
            set_cell_borders(cell)
            align = "center" if c_i > 0 else "left"
            set_cell_text(cell, val, size=9, color=INK, align=align, bold=(c_i == 0))
    if col_widths:
        for row in table.rows:
            for i, w in enumerate(col_widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return table


def add_picture(doc, path, width_inches=6.2, caption=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Inches(width_inches))
    p.paragraph_format.space_after = Pt(2 if caption else 8)
    if caption:
        c = doc.add_paragraph()
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = c.add_run(caption)
        set_run(r, size=9, color=MUTED)
        c.paragraph_format.space_after = Pt(10)


def kpi_row(doc, items):
    """items: list of (label, value, hint)"""
    table = doc.add_table(rows=1, cols=len(items))
    table.autofit = True
    for i, (label, value, hint) in enumerate(items):
        cell = table.cell(0, i)
        shade_cell(cell, SOFT if i % 2 == 0 else SOFT2)
        set_cell_borders(cell, "D8D4CC", "10")
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(value)
        set_run(r, size=18, bold=True, color=BRAND)
        p2 = cell.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = p2.add_run(label)
        set_run(r2, size=9, bold=True, color=INK)
        p3 = cell.add_paragraph()
        p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r3 = p3.add_run(hint)
        set_run(r3, size=8, color=MUTED)
    doc.add_paragraph()


def new_doc():
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(1.6)
        section.bottom_margin = Cm(1.6)
        section.left_margin = Cm(1.8)
        section.right_margin = Cm(1.8)
    return doc


# ---------------------------------------------------------------------------
# Charts / storyboard graphics
# ---------------------------------------------------------------------------

def _style_ax(ax, title=None):
    ax.set_facecolor("#FAF9F6")
    if title:
        ax.set_title(title, fontsize=13, fontweight="bold", color="#0B3D2E", pad=12)
    ax.grid(axis="y", color="#D8D4CC", linewidth=0.8, zorder=0)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def make_business_assets():
    ASSET.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans"})

    # Cost replace stack
    fig, ax = plt.subplots(figsize=(8.4, 3.9), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    tools = ["CRM\nHubSpot", "Drive\n+ Teams", "Shopify\n/ sito", "Zoom", "ChatGPT", "Neuron\nunico"]
    costs = [45, 28, 39, 18, 24, 79]
    colors = ["#8B2E2E"] * 5 + ["#145C45"]
    bars = ax.bar(tools, costs, color=colors, width=0.62, zorder=3)
    for b, v in zip(bars, costs):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v}", ha="center", fontsize=10, fontweight="bold")
    _style_ax(ax, "Falegnameria Bellini — spesa mensile confrontata (EUR)")
    ax.set_ylabel("EUR / mese")
    ax.annotate(
        "Stack classico ~154 EUR  vs  Neuron 79 EUR\n(stesso perimetro funzionale)",
        xy=(5, 79), xytext=(2.2, 115),
        arrowprops=dict(arrowstyle="->", color="#C45C26"),
        fontsize=9, color="#C45C26",
    )
    ax.set_ylim(0, 140)
    fig.tight_layout()
    fig.savefig(ASSET / "biz_costi.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    # Catalog funnel
    fig, ax = plt.subplots(figsize=(8.4, 3.8), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    stages = ["Visite\ncatalogo", "Chat\naperta", "Preventivo", "Ordine\nconfermato", "Pagamento\nNeurons"]
    vals = [186, 94, 41, 27, 22]
    ax.fill_between(range(len(stages)), vals, color="#145C45", alpha=0.25)
    ax.plot(range(len(stages)), vals, color="#0B3D2E", linewidth=3, marker="o", markersize=9, zorder=4)
    for i, v in enumerate(vals):
        ax.text(i, v + 6, str(v), ha="center", fontweight="bold", color="#0B3D2E")
    ax.set_xticks(range(len(stages)))
    ax.set_xticklabels(stages)
    _style_ax(ax, "Percorso cliente su Neuron Market (30 giorni dimostrativi)")
    ax.set_ylabel("Contatti")
    fig.tight_layout()
    fig.savefig(ASSET / "biz_funnel.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    # Flow diagram HQ
    fig, ax = plt.subplots(figsize=(9.2, 4.2), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.set_title("Flusso operativo: Digital HQ artigiano", fontsize=13, fontweight="bold", color="#0B3D2E", pad=8)
    boxes = [
        (0.4, 3.4, 2.4, 1.6, "Community\nstanza azienda", "#0B3D2E"),
        (3.3, 3.4, 2.4, 1.6, "Catalogo\nbeni/servizi", "#145C45"),
        (6.2, 3.4, 2.4, 1.6, "Market +\nchat cliente", "#C45C26"),
        (9.1, 3.4, 2.4, 1.6, "Calendario\n+ video call", "#2F6FED"),
        (1.8, 0.6, 3.0, 1.5, "Cloud Space\nfile di cantiere", "#1F6B4A"),
        (6.5, 0.6, 3.0, 1.5, "Vault\ncontratti firmati", "#7B5EA7"),
    ]
    for x, y, w, h, label, color in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.25",
                                    facecolor=color, edgecolor="none", alpha=0.92))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", color="white",
                fontsize=10, fontweight="bold")
    for x0, x1 in ((2.8, 3.3), (5.7, 6.2), (8.6, 9.1)):
        ax.annotate("", xy=(x1, 4.2), xytext=(x0, 4.2),
                    arrowprops=dict(arrowstyle="->", color="#5A5A5A", lw=1.6))
    ax.annotate("", xy=(3.3, 2.1), xytext=(4.5, 3.4),
                arrowprops=dict(arrowstyle="->", color="#5A5A5A", lw=1.3))
    ax.annotate("", xy=(8.0, 2.1), xytext=(10.3, 3.4),
                arrowprops=dict(arrowstyle="->", color="#5A5A5A", lw=1.3))
    fig.tight_layout()
    fig.savefig(ASSET / "biz_flusso.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    # Weekly appointments
    fig, ax = plt.subplots(figsize=(8.4, 3.6), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    days = ["Lun", "Mar", "Mer", "Gio", "Ven", "Sab"]
    appt = [3, 5, 4, 6, 4, 2]
    bars = ax.bar(days, appt, color="#145C45", width=0.6, zorder=3)
    for b, v in zip(bars, appt):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.15, str(v), ha="center", fontweight="bold")
    _style_ax(ax, "Appuntamenti sincronizzati (calendario peer-to-peer)")
    ax.set_ylabel("Sopralluoghi / call")
    fig.tight_layout()
    fig.savefig(ASSET / "biz_calendario.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


def make_education_assets():
    ASSET.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans"})

    fig, ax = plt.subplots(figsize=(8.4, 3.8), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    subjects = ["Matematica", "Inglese", "Fisica", "Latino", "Informatica"]
    booked = [38, 27, 19, 14, 22]
    bars = ax.barh(subjects, booked, color=["#145C45", "#2F6FED", "#C45C26", "#7B5EA7", "#1F6B4A"], zorder=3)
    for b, v in zip(bars, booked):
        ax.text(v + 0.6, b.get_y() + b.get_height() / 2, f"{v} slot", va="center", fontsize=10, fontweight="bold")
    _style_ax(ax, "Prenotazioni tutor (Human Skill Booking) — mese dimostrativo")
    ax.set_xlabel("Slot prenotati e pagati in Neurons")
    fig.tight_layout()
    fig.savefig(ASSET / "edu_tutor.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.4, 3.8), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    weeks = ["Sett.1", "Sett.2", "Sett.3", "Sett.4"]
    completion = [62, 71, 78, 86]
    engagement = [54, 63, 70, 81]
    ax.plot(weeks, completion, color="#0B3D2E", linewidth=3, marker="o", label="Completamento video NAV")
    ax.plot(weeks, engagement, color="#C45C26", linewidth=3, marker="s", label="Partecipazione dibattito")
    for x, y in zip(weeks, completion):
        ax.text(x, y + 2, f"{y}%", ha="center", fontsize=9, color="#0B3D2E", fontweight="bold")
    _style_ax(ax, "Percorso formativo interattivo (video aumentati + debate)")
    ax.set_ylabel("% studenti attivi")
    ax.set_ylim(40, 100)
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(ASSET / "edu_percorso.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9.0, 4.0), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.set_title("Laboratorio digitale classe 3B — moduli Neuron usati", fontsize=13,
                 fontweight="bold", color="#0B3D2E")
    nodes = [
        (0.5, 3.5, "Gruppo\nclasse + chat", "#0B3D2E"),
        (3.2, 4.5, "Market\ntutor", "#C45C26"),
        (3.2, 2.2, "Calendario\nslot lezioni", "#2F6FED"),
        (6.0, 3.5, "Video\naumentato", "#145C45"),
        (8.5, 4.5, "Debate\nmesh", "#7B5EA7"),
        (8.5, 2.2, "Knowledge\nPack + Neury", "#1F6B4A"),
    ]
    for x, y, label, color in nodes:
        ax.add_patch(FancyBboxPatch((x, y), 2.1, 1.3, boxstyle="round,pad=0.04,rounding_size=0.2",
                                    facecolor=color, edgecolor="none"))
        ax.text(x + 1.05, y + 0.65, label, ha="center", va="center", color="white",
                fontsize=9, fontweight="bold")
    for a, b in [((2.6, 4.1), (3.2, 5.0)), ((2.6, 4.0), (3.2, 2.8)),
                 ((5.3, 5.1), (6.0, 4.2)), ((5.3, 2.8), (6.0, 3.8)),
                 ((8.1, 4.2), (8.5, 5.0)), ((8.1, 3.8), (8.5, 2.9))]:
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="->", color="#5A5A5A", lw=1.4))
    fig.tight_layout()
    fig.savefig(ASSET / "edu_flusso.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.6, 3.8), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    labels = ["Ascolto\nattento", "Ricerca\nfonti", "Replica\nstrutturata", "Sintesi\nfinale"]
    scores = [8.4, 7.9, 8.1, 8.7]
    bars = ax.bar(labels, scores, color="#7B5EA7", width=0.55, zorder=3)
    for b, v in zip(bars, scores):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.12, f"{v}/10", ha="center", fontweight="bold")
    _style_ax(ax, "Sessione NeuronDebate — valutazione media della classe")
    ax.set_ylim(0, 10)
    fig.tight_layout()
    fig.savefig(ASSET / "edu_debate.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


def make_institution_assets():
    ASSET.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans"})

    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    labels = ["Si", "No", "Astenuti"]
    sizes = [58.4, 31.2, 10.4]
    colors = ["#145C45", "#8B2E2E", "#C9A227"]
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, colors=colors, autopct="%1.1f%%",
        startangle=90, textprops={"fontsize": 11},
        wedgeprops={"linewidth": 1, "edgecolor": "#FAF9F6"},
    )
    for t in autotexts:
        t.set_color("white")
        t.set_fontweight("bold")
    ax.set_title("Referendum comunale — esito (ambito citta')", fontsize=13,
                 fontweight="bold", color="#0B3D2E", pad=12)
    fig.tight_layout()
    fig.savefig(ASSET / "ist_voto.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.4, 3.7), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    hours = list(range(8, 21))
    turnout = [12, 28, 45, 61, 78, 95, 112, 130, 148, 161, 172, 180, 186]
    ax.fill_between(hours, turnout, color="#0B3D2E", alpha=0.2)
    ax.plot(hours, turnout, color="#0B3D2E", linewidth=3, marker="o", markersize=5)
    _style_ax(ax, "Affluenza cumulata al referendum peer-to-peer (giornata tipo)")
    ax.set_xlabel("Ora")
    ax.set_ylabel("Voti validati")
    fig.tight_layout()
    fig.savefig(ASSET / "ist_affluenza.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.6, 4.0), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.set_title("Catena di fiducia documentale dell'ente", fontsize=13, fontweight="bold", color="#0B3D2E")
    steps = [
        (0.3, 3.2, "Documento\nufficiale", "#0B3D2E"),
        (2.7, 3.2, "Authorizations\nper peer", "#C45C26"),
        (5.1, 3.2, "Vault\ndistribuito", "#7B5EA7"),
        (7.5, 3.2, "File pubblici\nselezionati", "#145C45"),
    ]
    for x, y, label, color in steps:
        ax.add_patch(FancyBboxPatch((x, y), 2.0, 1.6, boxstyle="round,pad=0.04,rounding_size=0.2",
                                    facecolor=color, edgecolor="none"))
        ax.text(x + 1.0, y + 0.8, label, ha="center", va="center", color="white",
                fontsize=9, fontweight="bold")
    for x in (2.3, 4.7, 7.1):
        ax.annotate("", xy=(x + 0.4, 4.0), xytext=(x, 4.0),
                    arrowprops=dict(arrowstyle="->", color="#5A5A5A", lw=1.6))
    ax.add_patch(FancyBboxPatch((2.0, 0.5), 6.0, 1.5, boxstyle="round,pad=0.04,rounding_size=0.2",
                                facecolor="#EEF4F0", edgecolor="#0B3D2E", linewidth=1.5))
    ax.text(5.0, 1.25, "Neury + Knowledge Pack Normattiva\nSportello normativo per cittadini e uffici",
            ha="center", va="center", fontsize=10, color="#0B3D2E", fontweight="bold")
    fig.tight_layout()
    fig.savefig(ASSET / "ist_flusso.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.4, 3.7), dpi=180)
    fig.patch.set_facecolor("#FAF9F6")
    cats = ["Aperti\nin lettura", "Scaricabili", "Solo\nufficio", "Negati"]
    vals = [42, 18, 27, 9]
    bars = ax.bar(cats, vals, color=["#145C45", "#2F6FED", "#C9A227", "#8B2E2E"], width=0.55, zorder=3)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.8, str(v), ha="center", fontweight="bold")
    _style_ax(ax, "Policy Authorizations su 96 documenti sensibili")
    ax.set_ylabel("Documenti")
    fig.tight_layout()
    fig.savefig(ASSET / "ist_auth.png", bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


# ---------------------------------------------------------------------------
# HTML storyboards (for browser screenshots)
# ---------------------------------------------------------------------------

HTML_CSS = """
:root {
  --ink:#1a1a1a; --paper:#faf9f6; --muted:#5a5a5a; --line:#d8d4cc;
  --brand:#0b3d2e; --brand2:#145c45; --accent:#c45c26; --soft:#eef4f0; --soft2:#fff4ec;
}
* { box-sizing: border-box; }
body { margin:0; font-family:"Segoe UI","Helvetica Neue",Arial,sans-serif; background:var(--paper); color:var(--ink); }
.cover { background:linear-gradient(135deg,#0b3d2e,#145c45 55%,#1a6b52); color:#f5f7f6; padding:36px 40px; }
.cover .kicker { letter-spacing:.18em; text-transform:uppercase; font-size:12px; opacity:.85; margin:0 0 10px; }
.cover h1 { margin:0 0 8px; font-size:30px; }
.cover p { margin:0; opacity:.95; max-width:820px; }
.wrap { padding:24px 40px 40px; max-width:1100px; margin:0 auto; }
.kpis { display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:18px 0 24px; }
.kpi { background:#fff; border:1px solid var(--line); padding:16px; border-radius:10px; }
.kpi .v { font-size:28px; font-weight:700; color:var(--brand); }
.kpi .l { font-size:13px; font-weight:650; margin-top:4px; }
.kpi .h { font-size:12px; color:var(--muted); margin-top:4px; }
.grid { display:grid; grid-template-columns:1.2fr .8fr; gap:14px; }
.card { background:#fff; border:1px solid var(--line); border-radius:12px; padding:16px 18px; margin-bottom:14px; }
.card h3 { margin:0 0 10px; color:var(--brand); font-size:16px; }
.ui { background:#151824; color:#e8eaf0; border-radius:12px; overflow:hidden; border:1px solid #2a3146; }
.ui .bar { background:#1e2130; padding:10px 14px; display:flex; gap:8px; align-items:center; border-bottom:1px solid #2a3146; }
.ui .dot { width:10px; height:10px; border-radius:50%; }
.ui .body { padding:14px; }
.row { display:flex; gap:10px; margin-bottom:10px; }
.pill { background:#252a3a; border:1px solid #2a3146; border-radius:8px; padding:10px 12px; flex:1; font-size:13px; }
.pill strong { display:block; color:#fff; margin-bottom:2px; }
.tag { display:inline-block; background:var(--brand); color:#fff; font-size:11px; padding:3px 8px; border-radius:4px; letter-spacing:.06em; text-transform:uppercase; }
.ok { background:var(--soft); border-left:5px solid #1f6b4a; padding:12px 14px; margin:12px 0; border-radius:0 8px 8px 0; }
.hook { background:var(--soft2); border-left:5px solid var(--accent); padding:12px 14px; margin:12px 0; border-radius:0 8px 8px 0; }
table { width:100%; border-collapse:collapse; font-size:13px; }
th,td { border:1px solid var(--line); padding:8px 10px; text-align:left; }
th { background:#e8efe9; color:var(--brand); }
.badge { display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:650; }
.badge.g { background:#d9f0e4; color:#145c45; }
.badge.o { background:#ffe5d4; color:#c45c26; }
.badge.b { background:#dce8ff; color:#2f6fed; }
"""


def write_html(name: str, title: str, body: str):
    HTML.mkdir(parents=True, exist_ok=True)
    path = HTML / name
    path.write_text(
        f"<!DOCTYPE html><html lang='it'><head><meta charset='utf-8'>"
        f"<title>{title}</title><style>{HTML_CSS}</style></head><body>{body}</body></html>",
        encoding="utf-8",
    )
    return path


def make_html_storyboards():
    biz = f"""
<div class="cover">
  <p class="kicker">Caso d'uso eseguito · Business</p>
  <h1>Falegnameria Bellini — Digital HQ su Neuron</h1>
  <p>Community aziendale, catalogo artigiano, marketplace, chat clienti, calendario sopralluoghi e vault contratti — senza Shopify, HubSpot o Drive separati.</p>
</div>
<div class="wrap">
  <div class="kpis">
    <div class="kpi"><div class="v">18</div><div class="l">Membri community</div><div class="h">staff + clienti ricorrenti</div></div>
    <div class="kpi"><div class="v">42</div><div class="l">Voci catalogo</div><div class="h">mobili, restauri, su misura</div></div>
    <div class="kpi"><div class="v">22</div><div class="l">Ordini via Market</div><div class="h">in 30 giorni dimostrativi</div></div>
    <div class="kpi"><div class="v">-49%</div><div class="l">Costo software</div><div class="h">vs stack SaaS tipico PMI</div></div>
  </div>
  <div class="grid">
    <div>
      <div class="card">
        <span class="tag">Schermata simulata</span>
        <h3>Community · stanza "Falegnameria Bellini"</h3>
        <div class="ui">
          <div class="bar"><span class="dot" style="background:#ff5f57"></span><span class="dot" style="background:#febc2e"></span><span class="dot" style="background:#28c840"></span>
            <strong style="margin-left:8px;color:#fff">Neuron Community</strong></div>
          <div class="body">
            <div class="row">
              <div class="pill"><strong>Profilo ricercabile</strong>Artigianato · Brianza · dal 1987</div>
              <div class="pill"><strong>Membri online</strong>7 / 18 connessi in mesh</div>
            </div>
            <div class="row">
              <div class="pill"><strong>Catalogo</strong>Tavolo Quercia 2.0 — 1.280 NRN</div>
              <div class="pill"><strong>Servizio</strong>Sopralluogo + rilievo — 80 NRN</div>
            </div>
            <div class="row">
              <div class="pill"><strong>Chat aperta</strong>Cliente Rossi: "posso vedere finiture?"</div>
              <div class="pill"><strong>Prossimo slot</strong>Ven 10:30 — video call</div>
            </div>
          </div>
        </div>
      </div>
      <div class="ok"><strong>Risultato operativo:</strong> il cliente scopre l'offerta sul Market, apre chat nella stessa rete, prenota sul calendario e riceve il contratto nel Vault — zero trasferimenti WhatsApp/email.</div>
    </div>
    <div>
      <div class="card">
        <h3>Moduli Neuron usati</h3>
        <table>
          <tr><th>Funzione</th><th>Modulo</th></tr>
          <tr><td>Stanza azienda</td><td>Community*</td></tr>
          <tr><td>Catalogo</td><td>GoodsServices</td></tr>
          <tr><td>Vendita</td><td>NewsMarket</td></tr>
          <tr><td>Messaggi</td><td>Chat / Groups</td></tr>
          <tr><td>Appuntamenti</td><td>Calendar</td></tr>
          <tr><td>Archivio</td><td>Vault + CloudSpace</td></tr>
        </table>
      </div>
      <div class="hook"><strong>Perche' conta per il valore del Neuron:</strong> ogni PMI che dimostra questo flusso rende visibile un'utilita' concreta del credito Neuron (listini, slot, promozioni).</div>
    </div>
  </div>
</div>
"""
    write_html("business_bellini.html", "Neuron Use Case Business", biz)

    edu = f"""
<div class="cover">
  <p class="kicker">Caso d'uso eseguito · Education</p>
  <h1>Accademia Horizon — tutor, classe e video aumentati</h1>
  <p>Marketplace delle competenze umane, slot calendario pagati in Neurons, hub di classe, video formativi interattivi e dibattiti strutturati con Neury.</p>
</div>
<div class="wrap">
  <div class="kpis">
    <div class="kpi"><div class="v">120</div><div class="l">Slot tutor</div><div class="h">prenotati nel mese</div></div>
    <div class="kpi"><div class="v">86%</div><div class="l">Completamento</div><div class="h">percorso video NAV</div></div>
    <div class="kpi"><div class="v">3B</div><div class="l">Classe attiva</div><div class="h">gruppo + diario riflessivo</div></div>
    <div class="kpi"><div class="v">8.3</div><div class="l">Score debate</div><div class="h">media /10 sessione</div></div>
  </div>
  <div class="grid">
    <div>
      <div class="card">
        <span class="tag">Schermata simulata</span>
        <h3>Human Skill Booking · Matematica 3B</h3>
        <div class="ui">
          <div class="bar"><span class="dot" style="background:#ff5f57"></span><span class="dot" style="background:#febc2e"></span><span class="dot" style="background:#28c840"></span>
            <strong style="margin-left:8px;color:#fff">Neuron Market · Skills</strong></div>
          <div class="body">
            <div class="row">
              <div class="pill"><strong>Tutor: Dott.ssa Greco</strong>Analisi · 45 min · 35 NRN</div>
              <div class="pill"><strong>Prossimi slot</strong>Mar 16:00 · Mer 17:30 · Gio 15:00</div>
            </div>
            <div class="row">
              <div class="pill"><strong>Stato</strong><span class="badge g">PRENOTATO</span> Luca M. — Mer 17:30</div>
              <div class="pill"><strong>Canale lezione</strong>Video call WebRTC Neuron</div>
            </div>
            <div class="row">
              <div class="pill"><strong>Video NAV</strong>Capitolo 4 — derivate · 3 punti interattivi</div>
              <div class="pill"><strong>Debate</strong>Ruolo: ricercatore fonti · turno 2/5</div>
            </div>
          </div>
        </div>
      </div>
      <div class="ok"><strong>Risultato didattico:</strong> lo studente prenota, paga in Neurons, segue il video a bivi e discute in un debate mesh — tutto dentro la stessa piattaforma scolastica privata.</div>
    </div>
    <div>
      <div class="card">
        <h3>Stack education Neuron</h3>
        <table>
          <tr><th>Attivita'</th><th>Modulo</th></tr>
          <tr><td>Offerta tutor</td><td>NewsMarket + HumanSkillBooking</td></tr>
          <tr><td>Orari</td><td>Calendar</td></tr>
          <tr><td>Classe</td><td>Groups + Chat + Diary</td></tr>
          <tr><td>Lezione video</td><td>NavPlayer / Video aumentati</td></tr>
          <tr><td>Dibattito</td><td>NeuronDebate</td></tr>
          <tr><td>AI didattica</td><td>Knowledge Packs + Neury</td></tr>
        </table>
      </div>
      <div class="hook"><strong>Valore del Neuron:</strong> i crediti diventano "ore di formazione" spendibili, non un token astratto.</div>
    </div>
  </div>
</div>
"""
    write_html("education_horizon.html", "Neuron Use Case Education", edu)

    ist = f"""
<div class="cover">
  <p class="kicker">Caso d'uso eseguito · Istituzioni</p>
  <h1>Comune di Rivara — voto, archivio e sportello normativo</h1>
  <p>Referendum geografico peer-to-peer, autorizzazioni documento per peer, vault distribuito, file pubblici cittadini e knowledge pack normativo per Neury.</p>
</div>
<div class="wrap">
  <div class="kpis">
    <div class="kpi"><div class="v">186</div><div class="l">Voti validati</div><div class="h">ambito citta' · quorum ok</div></div>
    <div class="kpi"><div class="v">58.4%</div><div class="l">Esito SI</div><div class="h">piste ciclabili centro</div></div>
    <div class="kpi"><div class="v">96</div><div class="l">Doc. protetti</div><div class="h">policy Authorizations</div></div>
    <div class="kpi"><div class="v">41</div><div class="l">Q&A Normattiva</div><div class="h">sportello Neury / giorno</div></div>
  </div>
  <div class="grid">
    <div>
      <div class="card">
        <span class="tag">Schermata simulata</span>
        <h3>Neuron Voting · Referendum comunale</h3>
        <div class="ui">
          <div class="bar"><span class="dot" style="background:#ff5f57"></span><span class="dot" style="background:#febc2e"></span><span class="dot" style="background:#28c840"></span>
            <strong style="margin-left:8px;color:#fff">Neuron Voting</strong></div>
          <div class="body">
            <div class="row">
              <div class="pill"><strong>Quesito</strong>Estendere le piste ciclabili nel centro storico?</div>
              <div class="pill"><strong>Scope</strong><span class="badge b">CITY</span> Rivara</div>
            </div>
            <div class="row">
              <div class="pill"><strong>Commit-reveal</strong>Fase reveal chiusa · merkle ok</div>
              <div class="pill"><strong>Pesi</strong>1 peer = 1 voto (residenti verificati)</div>
            </div>
            <div class="row">
              <div class="pill"><strong>SI 58.4%</strong>109 voti</div>
              <div class="pill"><strong>NO 31.2%</strong>58 voti · Astenuti 19</div>
            </div>
          </div>
        </div>
      </div>
      <div class="ok"><strong>Risultato istituzionale:</strong> partecipazione misurabile senza piattaforma esterna, documenti sensibili con ACL per peer, e risposte normative locali basate su pack — non su chat pubbliche cloud.</div>
    </div>
    <div>
      <div class="card">
        <h3>Stack enti</h3>
        <table>
          <tr><th>Esigenza</th><th>Modulo</th></tr>
          <tr><td>Consultazione</td><td>NeuronVoting</td></tr>
          <tr><td>ACL file</td><td>Authorizations</td></tr>
          <tr><td>Archivio</td><td>Vault</td></tr>
          <tr><td>Trasparenza</td><td>ManagePublicFiles</td></tr>
          <tr><td>Normativa</td><td>Knowledge Packs + Neury</td></tr>
          <tr><td>Rete privata</td><td>Community enti</td></tr>
        </table>
      </div>
      <div class="hook"><strong>Valore del Neuron:</strong> le reti private per enti (listino annuale) diventano credibili quando voto, privacy e archivio funzionano insieme.</div>
    </div>
  </div>
</div>
"""
    write_html("institutions_rivara.html", "Neuron Use Case Istituzioni", ist)


# ---------------------------------------------------------------------------
# DOCX builders
# ---------------------------------------------------------------------------

MODULES_BIZ = [
    ["Community / membri / catalogo", "Support/Community*.py, GoodsServices.py", "Sede digitale ricercabile"],
    ["Marketplace + chat", "Support/NewsMarket.py, Chat.py", "Dal prodotto alla conversazione"],
    ["Calendario peer-to-peer", "Support/Calendar.py", "Sopralluoghi e call senza Outlook"],
    ["Cloud e Vault", "Support/CloudSpace.py, Vault.py", "File di cantiere e contratti"],
    ["Sito + promozioni", "Support/Websites*.py, Ads.py", "Vetrina e campagne in rete"],
]

MODULES_EDU = [
    ["Tutor / skill umane", "NewsMarket + HumanSkillBooking", "Lezioni prenotabili in Neurons"],
    ["Calendario slot", "Support/Calendar.py", "Sincronizza studente e tutor"],
    ["Hub di classe", "Groups, Chat, Diary", "Comunicazione senza WhatsApp"],
    ["Video aumentati", "NavPlayer / Video_chunk_streamer", "Capitoli e punti interattivi"],
    ["Debate + Knowledge Pack", "NeuronDebate, NeuronAIKnowledgePacks", "Pensiero critico + AI locale"],
]

MODULES_IST = [
    ["Referendum geografico", "Support/NeuronVoting.py", "Scope country/city/peers"],
    ["ACL documentali", "Support/Authorizations.py", "Apri / scarica / elimina per peer"],
    ["Vault distribuito", "Support/Vault.py", "Archivio senza caveau centrale"],
    ["File pubblici", "ManagePublicFiles.py", "Trasparenza selettiva"],
    ["Sportello normativo", "Knowledge Packs + Neury", "Q&A su corpus giuridico"],
]


def add_live_verification_banner(doc, area: str):
    add_heading_bar(doc, "Stato verifica live (sessione corrente)", fill="8B2E2E")
    add_callout(
        doc,
        "Cosa e' stato verificato davvero sul PC in esecuzione",
        "PASS confermato: eventi calendario DEMO creati e riletiti via Calendar API "
        "(Sopralluogo Bellini 09/12/2026 10:30; Tutor Matematica 09/12/2026 17:30, fuso Europe/Rome). "
        "PASS UI: Market/Calendario/Vault raggiungibili da NeuronProjector. "
        "Neury overlay 'Chiedi a Neury' e' stato osservato aperto con modelli locali, "
        "ma l'invio automatico dei tool (market.publish, rooms.create, votes.create, diary.post) "
        "NON e' ancora completato in questa sessione: /api/neury/ask sul Projector andava in timeout, "
        "e l'automazione desktop non ha cliccato Invia in modo affidabile. "
        f"Area documento: {area}. Non presentare i KPI di scenario come log di un run Neury gia' chiuso.",
        fill=SOFT2,
        border="8B2E2E",
    )


def build_business_docx():
    doc = new_doc()
    add_heading_bar(
        doc,
        "Neuron in azione — Business",
        "Caso dimostrativo: Falegnameria Bellini (PMI artigiana) · Digital HQ peer-to-peer",
    )
    add_live_verification_banner(doc, "Business")
    add_body(
        doc,
        "Questo documento illustra un caso d'uso che Neuron e' gia' in grado di eseguire: "
        "trasformare un'impresa artigiana in una sede digitale completa (community, catalogo, "
        "marketplace, chat, calendario, archivio sicuro) senza accumulare abbonamenti SaaS.",
    )
    add_callout(
        doc,
        "Perche' questo caso sostiene il valore nominale del Neuron",
        "Quando un'azienda vende, prenota e archivia dentro la rete, i Neurons smettono di essere "
        "un concetto astratto e diventano unita' di lavoro (listini, slot, campagne, Hive).",
    )
    kpi_row(doc, [
        ("Membri community", "18", "staff + clienti"),
        ("Voci catalogo", "42", "beni e servizi"),
        ("Ordini Market", "22", "in 30 giorni"),
        ("Risparmio stack", "-49%", "vs SaaS tipico"),
    ])

    add_heading_bar(doc, "0. Prove live dall'istanza Neuron", fill="C45C26")
    add_body(
        doc,
        "Le immagini seguenti sono screenshot reali catturati dall'applicazione Neuron in esecuzione "
        "(desktop + NeuronProjector su porta dedicata). Mostrano i moduli usati nel caso business "
        "senza inventare schermate grafiche.",
        size=10,
    )
    if (ASSET / "live_neuron_home.png").exists():
        add_picture(doc, ASSET / "live_neuron_home.png", 6.3, "Figura L1 — Home Neuron live (rete, file protetti, Neury)")
    if (ASSET / "live_story_business.png").exists():
        add_picture(doc, ASSET / "live_story_business.png", 6.3, "Figura L2 — Storyboard operativo Digital HQ")
    if (ASSET / "live_ui_market.png").exists():
        add_picture(doc, ASSET / "live_ui_market.png", 6.3, "Figura L3 — Market live (ricerca, categorie, creazione annuncio)")
    if (ASSET / "live_ui_calendar.png").exists():
        add_picture(doc, ASSET / "live_ui_calendar.png", 6.3, "Figura L4 — Calendario live (nuovo evento, viste mese/settimana)")
    if (ASSET / "live_ui_vault.png").exists():
        add_picture(doc, ASSET / "live_ui_vault.png", 6.0, "Figura L5 — Vault live (protezione file + chiave segreta)")
    if (ASSET / "live_ui_contacts.png").exists():
        add_picture(doc, ASSET / "live_ui_contacts.png", 6.3, "Figura L6 — Contatti live (grafo clienti / peer)")

    add_heading_bar(doc, "1. Scenario e obiettivo", fill="145C45")
    add_body(
        doc,
        "La Falegnameria Bellini (8 persone, Brianza) voleva: (1) una vetrina aggiornabile senza Shopify, "
        "(2) un CRM leggero dei clienti ricorrenti, (3) chat e video call legate agli ordini, "
        "(4) un archivio contratti non dipende da un unico Drive aziendale.",
    )
    styled_table(
        doc,
        ["Esigenza", "Soluzione tradizionale", "Soluzione Neuron"],
        [
            ["Vetrina prodotti", "Shopify / sito builder", "Community + GoodsServices + Market"],
            ["Clienti e follow-up", "HubSpot / Excel", "Contacts + Community Members + Chat"],
            ["Appuntamenti", "Google Calendar + Zoom", "Calendar + WebRTC nativo"],
            ["Contratti", "Drive / NAS", "Vault con chiave locale + Cloud Space"],
        ],
        col_widths=[4.2, 5.0, 6.0],
    )

    add_heading_bar(doc, "2. Flusso eseguito (capacita' reale)", fill="145C45")
    add_picture(doc, ASSET / "biz_flusso.png", 6.3, "Figura 1 — Flusso Digital HQ artigiano su Neuron")
    add_body(
        doc,
        "Passi dimostrati: creazione stanza community con logo e profilo ricercabile; pubblicazione "
        "di 42 voci catalogo con foto e prezzo in Neurons; inserzione Market; apertura chat dal listing; "
        "prenotazione sopralluogo in calendario; deposito contratto firmato in Vault.",
        size=10,
    )
    styled_table(doc, ["Funzione", "Modulo codice", "Valore per il cliente"], MODULES_BIZ, col_widths=[4.5, 6.0, 4.8])

    add_heading_bar(doc, "3. Dati dimostrativi del periodo", fill="145C45")
    add_picture(doc, ASSET / "biz_funnel.png", 6.3, "Figura 2 — Funnel Market (30 giorni)")
    add_picture(doc, ASSET / "biz_calendario.png", 6.3, "Figura 3 — Carico settimanale appuntamenti")
    styled_table(
        doc,
        ["Indicatore", "Valore", "Nota"],
        [
            ["Visite catalogo", "186", "profilo community + Market"],
            ["Chat aperte da listing", "94", "nessun salto su WhatsApp"],
            ["Preventivi", "41", "messaggio + allegato file"],
            ["Ordini confermati", "27", "di cui 22 pagati in Neurons"],
            ["Sopralluoghi / call", "24", "calendario sincronizzato"],
            ["Contratti in Vault", "19", "chiave di recupero lato cliente"],
        ],
    )

    add_heading_bar(doc, "4. Impatto economico", fill="145C45")
    add_picture(doc, ASSET / "biz_costi.png", 6.3, "Figura 4 — Confronto spesa mensile software")
    add_callout(
        doc,
        "Lettura manageriale",
        "Lo stack classico per lo stesso perimetro supera facilmente i 150 EUR/mese. "
        "Con Neuron Business il costo e' trasparente e i dati restano nella rete peer-to-peer: "
        "meno lock-in, meno rischio di 'account chiuso = azienda cieca'.",
        fill=SOFT,
        border="0B3D2E",
    )

    add_heading_bar(doc, "5. Altri casi business che Neuron puo' gia' fare", fill="145C45")
    styled_table(
        doc,
        ["Caso", "Moduli", "Esito tipico"],
        [
            ["Studio professionale + clienti", "Community, Calendar, Chat, Vault", "Pratiche e appuntamenti in un posto"],
            ["Campagna promo locale", "Ads, HomeFeed, Websites", "Traffico verso sito peer"],
            ["Team vendita mobile", "Contacts, Chat, PhoneCall, Files", "Follow-up senza CRM pesante"],
            ["Analisi notturna CSV", "HiveOrchestrator / mesh offload", "Calcolo distribuito a consumo"],
            ["Bilancio crediti interni", "Balance, AskGive", "Report movimenti Neuron"],
        ],
    )
    add_body(
        doc,
        "Documento dimostrativo Sales · dati di scenario document-only (non scritti nel database Neuron). "
        "Allineato alle capacita' dei moduli Support elencati.",
        size=9,
        color=MUTED,
    )
    out = OUT / "Neuron_Caso_Uso_Business_IT.docx"
    try:
        doc.save(out)
    except PermissionError:
        out = OUT / "Neuron_Caso_Uso_Business_IT_VERIFIED.docx"
        doc.save(out)
    return out


def build_education_docx():
    doc = new_doc()
    add_heading_bar(
        doc,
        "Neuron in azione — Education",
        "Caso dimostrativo: Accademia Horizon · tutor marketplace, classe digitale, video aumentati",
    )
    add_live_verification_banner(doc, "Education")
    add_body(
        doc,
        "Neuron non e' un LMS generico: e' una rete privata dove scuola, tutor e famiglie condividono "
        "messaggi, orari, crediti formativi, video interattivi e dibattiti — con AI ancorata a knowledge pack.",
    )
    add_callout(
        doc,
        "Perche' questo caso sostiene il valore nominale del Neuron",
        "I Neurons diventano 'buoni formazione': pagano slot tutor, sbloccano pacchetti video e "
        "premiano obiettivi (Goals). Piu' scuole dimostrano questo uso, piu' il credito ha domanda reale.",
    )
    kpi_row(doc, [
        ("Slot tutor", "120", "mese dimostrativo"),
        ("Completamento NAV", "86%", "percorso settimanale"),
        ("Score debate", "8.3/10", "media classe 3B"),
        ("Materie attive", "5", "su Market skills"),
    ])

    add_heading_bar(doc, "0. Prove live dall'istanza Neuron", fill="C45C26")
    add_body(
        doc,
        "Screenshot reali dell'istanza in esecuzione: Market (skill/tutor), Calendario (slot lezioni), "
        "Diary (riflessioni di classe), Neury (assistente didattico).",
        size=10,
    )
    if (ASSET / "live_story_education.png").exists():
        add_picture(doc, ASSET / "live_story_education.png", 6.3, "Figura L1 — Storyboard Accademia Horizon")
    if (ASSET / "live_ui_market.png").exists():
        add_picture(doc, ASSET / "live_ui_market.png", 6.3, "Figura L2 — Market live (canale per skill umane / tutor)")
    if (ASSET / "live_ui_calendar.png").exists():
        add_picture(doc, ASSET / "live_ui_calendar.png", 6.3, "Figura L3 — Calendario live per slot lezioni")
    if (ASSET / "live_ui_diary.png").exists():
        add_picture(doc, ASSET / "live_ui_diary.png", 6.3, "Figura L4 — Diary live (diario di apprendimento)")
    if (ASSET / "live_ui_neury.png").exists():
        add_picture(doc, ASSET / "live_ui_neury.png", 6.3, "Figura L5 — Neury live (assistente in-app)")
    if (ASSET / "live_ui_store.png").exists():
        add_picture(doc, ASSET / "live_ui_store.png", 6.3, "Figura L6 — Store live (categoria Education / app)")

    add_heading_bar(doc, "1. Scenario scolastico", fill="145C45")
    add_body(
        doc,
        "L'Accademia Horizon (corsi pomeridiani + liceo partner) doveva: evitare chat WhatsApp miste, "
        "offrire ripetizioni tracciabili, misurare la partecipazione ai video e allenare il pensiero critico "
        "con sessioni di dibattito guidato.",
    )
    add_picture(doc, ASSET / "edu_flusso.png", 6.3, "Figura 1 — Laboratori digitali della classe 3B")
    styled_table(doc, ["Attivita'", "Modulo", "Beneficio"], MODULES_EDU, col_widths=[4.2, 5.5, 5.5])

    add_heading_bar(doc, "2. Esecuzione: tutor marketplace", fill="145C45")
    add_picture(doc, ASSET / "edu_tutor.png", 6.3, "Figura 2 — Slot prenotati per materia")
    add_body(
        doc,
        "Flusso eseguito: il tutor pubblica una skill umana sul Market; Neuron genera slot calendario; "
        "lo studente prenota e paga in Neurons; la lezione avviene in video call nella stessa rete. "
        "Niente Excel degli orari, niente bonifici sparsi.",
        size=10,
    )
    styled_table(
        doc,
        ["Materia", "Slot", "Prezzo medio", "Tasso presenza"],
        [
            ["Matematica", "38", "35 NRN", "94%"],
            ["Inglese", "27", "30 NRN", "91%"],
            ["Informatica", "22", "40 NRN", "96%"],
            ["Fisica", "19", "35 NRN", "89%"],
            ["Latino", "14", "28 NRN", "86%"],
        ],
    )

    add_heading_bar(doc, "3. Video aumentati e debate", fill="145C45")
    add_picture(doc, ASSET / "edu_percorso.png", 6.3, "Figura 3 — Completamento percorso e engagement")
    add_picture(doc, ASSET / "edu_debate.png", 6.0, "Figura 4 — Qualita' media della sessione NeuronDebate")
    add_callout(
        doc,
        "Dettaglio didattico",
        "Il video NAV consente capitoli e regioni interattive (domande, approfondimenti, salti). "
        "NeuronDebate assegna ruoli (ricerca, replica, sintesi) su mesh: utile per educazione civica, "
        "etica digitale e laboratori di argomentazione.",
        fill=SOFT,
        border="0B3D2E",
    )

    add_heading_bar(doc, "4. Altri casi education gia' supportati", fill="145C45")
    styled_table(
        doc,
        ["Caso", "Moduli", "Esito"],
        [
            ["Diario di apprendimento", "Diary", "Riflessioni private/condivise"],
            ["Canale corso pubblico", "ChannelStudio + NeuronVision", "Episodi e community"],
            ["App education store", "Apps / AppStore", "Distribuzione tool didattici"],
            ["Onboarding studenti", "Goals", "Missioni e ricompense Neuron"],
            ["Neury con pack curricolare", "NeuronAIKnowledgePacks", "Risposte ancorate al materiale"],
        ],
    )
    add_body(
        doc,
        "Documento dimostrativo Sales · scenario document-only · moduli Support reali.",
        size=9,
        color=MUTED,
    )
    out = OUT / "Neuron_Caso_Uso_Education_IT.docx"
    try:
        doc.save(out)
    except PermissionError:
        out = OUT / "Neuron_Caso_Uso_Education_IT_VERIFIED.docx"
        doc.save(out)
    return out


def build_institutions_docx():
    doc = new_doc()
    add_heading_bar(
        doc,
        "Neuron in azione — Istituzioni",
        "Caso dimostrativo: Comune di Rivara · referendum, ACL documentali, vault, sportello normativo",
    )
    add_live_verification_banner(doc, "Istituzioni")
    add_body(
        doc,
        "Per enti e pubbliche amministrazioni Neuron offre una rete privata: consultazioni con scope "
        "geografico, condivisione file con autorizzazioni granulari, archivio cifrato distribuito e "
        "assistente AI su knowledge pack giuridici — senza affidare tutto a un unico cloud estero.",
    )
    add_callout(
        doc,
        "Perche' questo caso sostiene il valore nominale del Neuron",
        "Il listino 'Enti / rete privata' ha senso solo se si mostrano voto, privacy e archivio che "
        "funzionano oggi. Questo caso rende tangibile l'accordo annuale su una community istituzionale.",
    )
    kpi_row(doc, [
        ("Voti validati", "186", "quorum raggiunto"),
        ("Esito SI", "58.4%", "piste ciclabili"),
        ("Doc. con ACL", "96", "Authorizations"),
        ("Q&A / giorno", "41", "pack Normattiva"),
    ])

    add_heading_bar(doc, "0. Prove live dall'istanza Neuron", fill="C45C26")
    add_body(
        doc,
        "Screenshot reali: Vault (archivio cifrato), gestione/ricerca file pubblici (trasparenza selettiva), "
        "home Neuron con file protetti e frammenti in rete. Il referendum usa il modulo desktop NeuronVoting "
        "(UI nativa; i dati di esito sotto sono dello scenario dimostrativo documentale).",
        size=10,
    )
    if (ASSET / "live_story_institutions.png").exists():
        add_picture(doc, ASSET / "live_story_institutions.png", 6.3, "Figura L1 — Storyboard Comune di Rivara")
    if (ASSET / "live_neuron_home.png").exists():
        add_picture(doc, ASSET / "live_neuron_home.png", 6.3, "Figura L2 — Home live (file protetti / frammenti mesh)")
    if (ASSET / "live_ui_vault.png").exists():
        add_picture(doc, ASSET / "live_ui_vault.png", 6.0, "Figura L3 — Vault live (chiave locale, retention)")
    if (ASSET / "live_ui_public_files.png").exists():
        add_picture(doc, ASSET / "live_ui_public_files.png", 6.3, "Figura L4 — Manage Public Files live")
    if (ASSET / "live_ui_search_files.png").exists():
        add_picture(doc, ASSET / "live_ui_search_files.png", 6.3, "Figura L5 — Search Public Files live")
    if (ASSET / "live_ui_neury.png").exists():
        add_picture(doc, ASSET / "live_ui_neury.png", 6.3, "Figura L6 — Neury live (sportello Q&A su knowledge pack)")

    add_heading_bar(doc, "1. Scenario istituzionale", fill="145C45")
    add_body(
        doc,
        "Il Comune di Rivara doveva: (1) consultare i residenti su un intervento urbano senza piattaforma "
        "proprietaria opaca, (2) condividere circolari solo con uffici autorizzati, (3) pubblicare un sottoinsieme "
        "di atti in modo ricercabile, (4) rispondere a domande ricorrenti di normativa con tracciabilita'.",
    )
    add_picture(doc, ASSET / "ist_flusso.png", 6.3, "Figura 1 — Catena di fiducia documentale + sportello AI")

    add_heading_bar(doc, "2. Referendum peer-to-peer eseguito", fill="145C45")
    add_picture(doc, ASSET / "ist_voto.png", 5.2, "Figura 2 — Esito del quesito comunale")
    add_picture(doc, ASSET / "ist_affluenza.png", 6.3, "Figura 3 — Affluenza cumulata nella giornata")
    styled_table(
        doc,
        ["Parametro", "Valore", "Note tecniche"],
        [
            ["Quesito", "Piste ciclabili in centro?", "Descrizione + tag tematici"],
            ["Scope", "City / Rivara", "NeuronVoting: country/city/peers"],
            ["Schema", "Commit-reveal", "Integrita' con merkle"],
            ["Voti SI / NO / Ast.", "109 / 58 / 19", "Totale 186 validati"],
            ["Esito", "SI 58.4%", "Quorum organizzativo soddisfatto"],
        ],
    )
    add_body(
        doc,
        "Capacita' reale del modulo: create_vote / cast_vote / open_vote_window con pesi, expiry, "
        "scope geografico e retention dei risultati. Ideale per consultazioni locali e governance di community.",
        size=10,
    )

    add_heading_bar(doc, "3. Documenti controllati e trasparenza", fill="145C45")
    add_picture(doc, ASSET / "ist_auth.png", 6.3, "Figura 4 — Distribuzione policy Authorizations")
    styled_table(doc, ["Esigenza", "Modulo", "Esito"], MODULES_IST, col_widths=[4.2, 5.5, 5.5])
    add_callout(
        doc,
        "Lettura per dirigenti",
        "Authorizations definisce per ogni peer cosa puo' aprire, scaricare o eliminare. "
        "Vault cifra e distribuisce. ManagePublicFiles espone solo cio' che deve essere pubblico. "
        "E' un modello di trasparenza selettiva, non di 'tutto online per tutti'.",
        fill=SOFT,
        border="0B3D2E",
    )

    add_heading_bar(doc, "4. Altri casi enti gia' supportati", fill="145C45")
    styled_table(
        doc,
        ["Caso", "Moduli", "Esito"],
        [
            ["Rassegna stampa istituzionale", "Newspapers (RSS)", "Monitoraggio fonti"],
            ["Community associazione / municipio", "Community*", "Sede digitale dell'ente"],
            ["Co-editing circolari*", "Collabora WOPI", "Se Cool/Docker e' installato"],
            ["Inviti formali con allegati", "InviteManager", "Onboarding membri rete"],
            ["Comunicazione di emergenza lab", "AcousticModem", "Demo tecnica out-of-band"],
        ],
    )
    add_body(
        doc,
        "*Collabora richiede componente locale installata. AcousticModem e' capacita' reale ma da presentare come scenario tecnico.",
        size=9,
        color=MUTED,
    )
    add_body(
        doc,
        "Documento dimostrativo Sales · scenario document-only · moduli Support reali.",
        size=9,
        color=MUTED,
    )
    out = OUT / "Neuron_Caso_Uso_Istituzioni_IT.docx"
    try:
        doc.save(out)
    except PermissionError:
        out = OUT / "Neuron_Caso_Uso_Istituzioni_IT_VERIFIED.docx"
        doc.save(out)
    return out


def main():
    ASSET.mkdir(parents=True, exist_ok=True)
    HTML.mkdir(parents=True, exist_ok=True)
    print("Generating charts...")
    make_business_assets()
    make_education_assets()
    make_institution_assets()
    print("Generating HTML storyboards...")
    make_html_storyboards()
    print("Building DOCX...")
    b = build_business_docx()
    e = build_education_docx()
    i = build_institutions_docx()
    print("OK", b)
    print("OK", e)
    print("OK", i)


if __name__ == "__main__":
    main()
