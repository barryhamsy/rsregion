"""Render a single payslip to a PDF file matching the RS REGION layout.

Uses reportlab (pure Python, no external programs needed). The company-name
header is set in 28pt Palatino Linotype when that font is available on the
machine (it ships with Windows); otherwise it falls back to a serif face so
the document still renders everywhere.
"""
import os

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle, Paragraph,
                                Spacer, Image)

from . import models

PKG_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(PKG_DIR, "static", "rs_region_logo.png")

# --- fonts -----------------------------------------------------------------
# Prefer Palatino Linotype (per spec). Register it from the OS font folder if
# present; otherwise fall back to the built-in Times serif.
_HEADER_FONT = "Times-Roman"
_HEADER_FONT_BOLD = "Times-Bold"

_PALATINO_CANDIDATES = [
    (os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "pala.ttf"),
     os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "palab.ttf")),
    ("/Library/Fonts/Palatino Linotype.ttf", "/Library/Fonts/Palatino Linotype Bold.ttf"),
    ("/usr/share/fonts/truetype/palatino/pala.ttf",
     "/usr/share/fonts/truetype/palatino/palab.ttf"),
]


def _register_palatino():
    global _HEADER_FONT, _HEADER_FONT_BOLD
    for regular, bold in _PALATINO_CANDIDATES:
        try:
            if os.path.exists(regular):
                pdfmetrics.registerFont(TTFont("PalatinoLinotype", regular))
                _HEADER_FONT = "PalatinoLinotype"
                if os.path.exists(bold):
                    pdfmetrics.registerFont(TTFont("PalatinoLinotype-Bold", bold))
                    _HEADER_FONT_BOLD = "PalatinoLinotype-Bold"
                else:
                    _HEADER_FONT_BOLD = "PalatinoLinotype"
                return
        except Exception:
            continue


_register_palatino()

BODY = "Helvetica"
BODY_B = "Helvetica-Bold"


def _money(v):
    try:
        return f"{float(v):,.2f}"
    except (TypeError, ValueError):
        return ""


def _g(v):
    if v is None:
        return ""
    return str(int(v)) if float(v).is_integer() else f"{v:g}"


def build_payslip_pdf(conn, payslip_id, path):
    ps = models.get_payslip(conn, payslip_id)
    if ps is None:
        raise ValueError(f"Payslip {payslip_id} not found")
    worker = models.get_worker(conn, ps["worker_id"])
    company = models.get_company(conn, worker["company_id"]) or models.get_company(conn)
    earnings = models.get_earnings(conn, payslip_id)
    deductions = models.get_deductions(conn, payslip_id)
    gross, total_ded, net = models.payslip_totals(conn, payslip_id)

    company_name = company["name"] if company else "RS REGION SDN. BHD."

    # styles
    st_company = ParagraphStyle("company", fontName=_HEADER_FONT_BOLD, fontSize=28,
                                leading=30, textColor=colors.HexColor("#0d3b2c"))
    st_month = ParagraphStyle("month", fontName=BODY_B, fontSize=12, leading=16,
                              spaceBefore=2)
    st_lbl = ParagraphStyle("lbl", fontName=BODY_B, fontSize=10, leading=13)
    st_val = ParagraphStyle("val", fontName=BODY, fontSize=10, leading=13)
    st_desc = ParagraphStyle("desc", fontName=BODY, fontSize=9.5, leading=12)
    st_note = ParagraphStyle("note", fontName=BODY, fontSize=9, leading=12,
                             textColor=colors.HexColor("#333333"))
    st_r = ParagraphStyle("r", fontName=BODY, fontSize=10, leading=13, alignment=2)

    doc = SimpleDocTemplate(path, pagesize=A4,
                            leftMargin=16 * mm, rightMargin=16 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title=f"Payslip - {worker['name']} - {ps['period']}")
    usable = A4[0] - 32 * mm
    story = []

    # ---- header: logo next to company name ----
    header_bits = [Paragraph(company_name, st_company),
                   Paragraph(f"GAJI BULAN: {ps['period']}", st_month)]
    if os.path.exists(LOGO_PATH):
        logo = Image(LOGO_PATH, width=22 * mm, height=22 * mm)
        head = Table([[logo, header_bits]], colWidths=[26 * mm, usable - 26 * mm])
    else:
        head = Table([[header_bits]], colWidths=[usable])
    head.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(head)
    story.append(Spacer(1, 6 * mm))

    # ---- identity ----
    display_name = worker["name"]
    if worker["role"]:
        display_name = f"{worker['name']} ({worker['role']})"
    ident = Table([
        [Paragraph("Nama:", st_lbl), Paragraph(display_name, st_val)],
        [Paragraph("No. IC / No. Passport:", st_lbl),
         Paragraph(worker["ic_passport"] or "", st_val)],
    ], colWidths=[48 * mm, usable - 48 * mm])
    ident.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(ident)
    story.append(Spacer(1, 4 * mm))

    # ---- body table (earnings + deductions + net) ----
    amt_w = 92
    col_w = [usable - amt_w, amt_w]

    def esc(s):
        return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    st_rb = ParagraphStyle("rb", fontName=BODY_B, fontSize=11, leading=14, alignment=2)

    rows = []
    cmds = [
        ("FONT", (0, 0), (-1, -1), BODY, 10),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("BOX", (0, 0), (-1, -1), 1.0, colors.black),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
    ]
    r = 0

    # header row
    rows.append(["DESKRIPSI GAJI", "NILAI"])
    cmds += [("FONT", (0, r), (-1, r), BODY_B, 10)]
    r += 1

    # category subheader
    if ps["earnings_header"]:
        rows.append([Paragraph(f"<b>{esc(ps['earnings_header'])}</b>", st_desc), ""])
        cmds += [("SPAN", (0, r), (1, r))]
        r += 1

    # earnings (salary line first, then the additional earning lines)
    salary = ps["salary"] or 0
    items = []
    if salary and float(salary) > 0:
        items.append(("Gaji / Salary", None, None, salary))
    for e in earnings:
        items.append((e["description"], e["qty"], e["rate"], e["amount"]))
    for i, (desc, qty, rate, amt) in enumerate(items, 1):
        d = esc(desc)
        if qty is not None and rate is not None:
            d = f"{d} &nbsp;({_g(qty)} x {_g(rate)})"
        rows.append([Paragraph(f"{i}.&nbsp;&nbsp;{d}", st_desc), _money(amt)])
        r += 1

    # gross
    rows.append(["Jumlah", _money(gross)])
    cmds += [("FONT", (0, r), (1, r), BODY_B, 10)]
    r += 1

    # POTONGAN header
    rows.append([Paragraph("<b>POTONGAN</b>", st_desc), ""])
    cmds += [("SPAN", (0, r), (1, r))]
    r += 1

    if deductions:
        for d in deductions:
            style = st_r if d["dtype"] in ("EPF", "SOCSO", "PCB") else st_note
            rows.append([Paragraph(esc(d["label"]), style), _money(d["amount"])])
            if style is st_note:
                cmds += [("VALIGN", (0, r), (-1, r), "TOP")]
            r += 1
    else:
        rows.append([Paragraph("<i>Tiada Potongan</i>", st_desc), ""])
        r += 1

    # deductions total
    rows.append(["Jumlah", _money(total_ded)])
    cmds += [("FONT", (0, r), (1, r), BODY_B, 10)]
    r += 1

    # net
    rows.append([Paragraph("Jumlah Gaji Terima", st_rb), _money(net)])
    cmds += [("FONT", (1, r), (1, r), BODY_B, 11),
             ("BACKGROUND", (0, r), (1, r), colors.HexColor("#FFF3CD"))]
    r += 1

    body = Table(rows, colWidths=col_w)
    body.setStyle(TableStyle(cmds))
    story.append(body)
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph(f"Tarikh Gaji: {ps['pay_date'] or ''}", st_val))
    story.append(Spacer(1, 10 * mm))

    # ---- signature block ----
    director = company["director_name"] if company else "Rachel Jaffrey"
    title = company["director_title"] if company else "Director"
    sig = Table([
        [Paragraph("Diterima Oleh,", st_val), Paragraph("Daripada,", st_val)],
        ["", Paragraph(f"<b>{company_name}</b>", st_val)],
        [Spacer(1, 8 * mm), Spacer(1, 8 * mm)],
        [Paragraph("_____________________", st_val),
         Paragraph("____________________________", st_val)],
        [Paragraph("Name:", st_val), Paragraph(f"<b>{director}</b>", st_val)],
        [Paragraph("Date:", st_val), Paragraph(title, st_val)],
        ["", Paragraph("Date:", st_val)],
    ], colWidths=[usable / 2, usable / 2])
    sig.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    story.append(sig)

    doc.build(story)
    return path


def write_payslip_pdf(conn, payslip_id, path):
    return build_payslip_pdf(conn, payslip_id, path)
