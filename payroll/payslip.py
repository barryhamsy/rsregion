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
    st_company = ParagraphStyle("company", fontName=_HEADER_FONT_BOLD, fontSize=26,
                                leading=28, textColor=colors.HexColor("#0d3b2c"))
    st_month = ParagraphStyle("month", fontName=BODY_B, fontSize=12, leading=15,
                              alignment=1)
    st_ident = ParagraphStyle("ident", fontName=BODY, fontSize=10, leading=14,
                              spaceAfter=2)
    st_val = ParagraphStyle("val", fontName=BODY, fontSize=10, leading=13)
    st_desc = ParagraphStyle("desc", fontName=BODY, fontSize=9.5, leading=12)
    st_note = ParagraphStyle("note", fontName=BODY, fontSize=9, leading=12,
                             textColor=colors.HexColor("#333333"))
    st_r = ParagraphStyle("r", fontName=BODY, fontSize=10, leading=13, alignment=2)

    doc = SimpleDocTemplate(path, pagesize=A4,
                            leftMargin=12 * mm, rightMargin=12 * mm,
                            topMargin=12 * mm, bottomMargin=12 * mm,
                            title=f"Payslip - {worker['name']} - {ps['period']}")
    # Match SimpleDocTemplate's internal Frame (6pt left/right padding), then
    # reserve padding inside the outer cut-line bounding box.
    outer_w = doc.width - 12
    box_pad = 7 * mm
    usable = outer_w - 2 * box_pad
    inner = []

    def esc(s):
        return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    # ---- header: logo next to company name, centered month below ----
    comp_para = Paragraph(esc(company_name), st_company)
    if os.path.exists(LOGO_PATH):
        logo = Image(LOGO_PATH, width=20 * mm, height=20 * mm)
        head = Table([[logo, comp_para]], colWidths=[24 * mm, usable - 24 * mm])
    else:
        head = Table([[comp_para]], colWidths=[usable])
    head.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    inner.append(head)
    inner.append(Spacer(1, 2.5 * mm))
    inner.append(Paragraph(f"GAJI BULAN: {esc(ps['period'])}", st_month))
    inner.append(Spacer(1, 4 * mm))

    # ---- identity (value directly next to label, flush-left with table) ----
    display_name = worker["name"]
    if worker["role"]:
        display_name = f"{worker['name']} ({worker['role']})"
    inner.append(Paragraph(f"<b>Nama:</b>&nbsp;&nbsp;{esc(display_name)}", st_ident))
    inner.append(Paragraph(
        f"<b>No. IC / No. Passport:</b>&nbsp;&nbsp;{esc(worker['ic_passport'] or '')}",
        st_ident,
    ))
    inner.append(Spacer(1, 3 * mm))

    # ---- body table (earnings + deductions + net) ----
    amt_w = 92
    col_w = [usable - amt_w, amt_w]

    st_rb = ParagraphStyle("rb", fontName=BODY_B, fontSize=11, leading=14, alignment=2)

    rows = []
    cmds = [
        ("FONT", (0, 0), (-1, -1), BODY, 10),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("BOX", (0, 0), (-1, -1), 1.0, colors.black),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
    ]
    r = 0

    # header row
    rows.append(["DESKRIPSI GAJI", "NILAI"])
    cmds += [
        ("FONT", (0, r), (-1, r), BODY_B, 10),
        ("ALIGN", (0, r), (0, r), "CENTER"),
        ("LINEBELOW", (0, r), (-1, r), 0.5, colors.black),
        ("LINEAFTER", (0, r), (0, r), 0.5, colors.black),
    ]
    r += 1

    # category subheader
    if ps["earnings_header"]:
        rows.append([Paragraph(f"<b>{esc(ps['earnings_header'])}</b>", st_desc), ""])
        cmds += [
            ("SPAN", (0, r), (1, r)),
            ("LINEBELOW", (0, r), (-1, r), 0.5, colors.black),
        ]
        r += 1

    # earnings (salary line first, then the additional earning lines)
    salary = ps["salary"] or 0
    items = []
    if salary and float(salary) > 0:
        items.append(("Gaji / Salary", None, None, salary))
    for e in earnings:
        items.append((e["description"], e["qty"], e["rate"], e["amount"]))

    earn_start = r
    if items:
        for i, (desc, qty, rate, amt) in enumerate(items, 1):
            d = esc(desc)
            if qty is not None and rate is not None:
                d = f"{d} &nbsp;({_g(qty)} x {_g(rate)})"
            rows.append([Paragraph(f"{i}.&nbsp;&nbsp;{d}", st_desc), _money(amt)])
            r += 1
        earn_end = r - 1
        cmds += [
            ("VALIGN", (0, earn_start), (-1, earn_end), "TOP"),
            ("LINEAFTER", (0, earn_start), (0, earn_end), 0.5, colors.black),
            ("BOTTOMPADDING", (0, earn_end), (-1, earn_end), 14 * mm),
            ("LINEBELOW", (0, earn_end), (-1, earn_end), 0.5, colors.black),
        ]
    else:
        rows.append([Spacer(1, 14 * mm), ""])
        cmds += [
            ("LINEAFTER", (0, r), (0, r), 0.5, colors.black),
            ("LINEBELOW", (0, r), (-1, r), 0.5, colors.black),
        ]
        r += 1

    # gross
    rows.append(["Jumlah", _money(gross)])
    cmds += [
        ("FONT", (0, r), (1, r), BODY_B, 10),
        ("ALIGN", (0, r), (0, r), "RIGHT"),
        ("LINEAFTER", (0, r), (0, r), 0.5, colors.black),
        ("LINEBELOW", (0, r), (-1, r), 0.5, colors.black),
    ]
    r += 1

    # empty space between gaji pokok and potongan
    rows.append([Spacer(1, 6 * mm), ""])
    cmds += [
        ("SPAN", (0, r), (1, r)),
        ("LINEBELOW", (0, r), (-1, r), 0.5, colors.black),
    ]
    r += 1

    # POTONGAN header (matching DESKRIPSI GAJI | NILAI)
    rows.append(["POTONGAN", "NILAI"])
    cmds += [
        ("FONT", (0, r), (-1, r), BODY_B, 10),
        ("ALIGN", (0, r), (0, r), "CENTER"),
        ("LINEAFTER", (0, r), (0, r), 0.5, colors.black),
        ("LINEBELOW", (0, r), (-1, r), 0.5, colors.black),
    ]
    r += 1

    if deductions:
        for d in deductions:
            style = st_r if d["dtype"] in ("EPF", "SOCSO", "PCB") else st_note
            rows.append([Paragraph(esc(d["label"]), style), _money(d["amount"])])
            cmds += [
                ("LINEAFTER", (0, r), (0, r), 0.5, colors.black),
                ("LINEBELOW", (0, r), (-1, r), 0.5, colors.black),
            ]
            if style is st_note:
                cmds += [("VALIGN", (0, r), (-1, r), "TOP")]
            r += 1
    else:
        rows.append([Paragraph("<i>Tiada Potongan</i>", st_desc), ""])
        cmds += [
            ("LINEAFTER", (0, r), (0, r), 0.5, colors.black),
            ("LINEBELOW", (0, r), (-1, r), 0.5, colors.black),
        ]
        r += 1

    # deductions total
    rows.append(["Jumlah", _money(total_ded)])
    cmds += [
        ("FONT", (0, r), (1, r), BODY_B, 10),
        ("ALIGN", (0, r), (0, r), "RIGHT"),
        ("LINEAFTER", (0, r), (0, r), 0.5, colors.black),
        ("LINEBELOW", (0, r), (-1, r), 0.5, colors.black),
    ]
    r += 1

    # net
    rows.append([Paragraph("Jumlah Gaji Terima", st_rb), _money(net)])
    cmds += [
        ("FONT", (1, r), (1, r), BODY_B, 11),
        ("LINEAFTER", (0, r), (0, r), 0.5, colors.black),
        ("BACKGROUND", (0, r), (1, r), colors.HexColor("#FFF3CD")),
    ]
    r += 1

    body = Table(rows, colWidths=col_w)
    body.setStyle(TableStyle(cmds))
    inner.append(body)
    inner.append(Spacer(1, 4.5 * mm))

    inner.append(Paragraph(f"Tarikh Gaji: {esc(ps['pay_date'] or '')}", st_val))
    inner.append(Spacer(1, 7 * mm))

    # ---- signature block ----
    director = company["director_name"] if company else "Rachel Jaffrey"
    title = company["director_title"] if company else "Director"
    sig = Table([
        [Paragraph("Diterima Oleh,", st_val), Paragraph("Daripada,", st_val)],
        ["", Paragraph(f"<b>{esc(company_name)}</b>", st_val)],
        [Spacer(1, 7 * mm), Spacer(1, 7 * mm)],
        [Paragraph("_____________________", st_val),
         Paragraph("____________________________", st_val)],
        [Paragraph("Name:", st_val), Paragraph(f"<b>{esc(director)}</b>", st_val)],
        [Paragraph("Date:", st_val), Paragraph(esc(title), st_val)],
        ["", Paragraph("Date:", st_val)],
    ], colWidths=[usable / 2, usable / 2])
    sig.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    inner.append(sig)

    # ---- outer bounding box around the entire payslip (for cutting down from A4) ----
    outer = Table([[item] for item in inner], colWidths=[outer_w])
    outer.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1.0, colors.black),
        ("LEFTPADDING", (0, 0), (-1, -1), box_pad),
        ("RIGHTPADDING", (0, 0), (-1, -1), box_pad),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (0, 0), 6 * mm),
        ("BOTTOMPADDING", (0, -1), (0, -1), 6 * mm),
    ]))

    doc.build([outer])
    return path


def write_payslip_pdf(conn, payslip_id, path):
    return build_payslip_pdf(conn, payslip_id, path)
