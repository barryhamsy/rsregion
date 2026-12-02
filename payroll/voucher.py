"""Render the monthly Payment Voucher summary to a PDF file (reportlab).

Header mirrors the supplied layout: an outer box containing a bordered company
block on the left (name / address / tel-fax) and "Payment Voucher" in a script
face on the right. Below: pay-to/date rows, the worker list grouped by contract
with ringgit/cents columns, a computed total, the amount in words, and a
signature row.
"""
import os
import re

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle, Paragraph,
                                Spacer, Image)

from . import models
from .words import amount_in_words

PKG_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(PKG_DIR, "static", "rs_region_logo.png")

GREY = colors.HexColor("#D9D9D9")

# --- script font for "Payment Voucher" -------------------------------------
_SCRIPT = "Times-Italic"
_WINF = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
_SCRIPT_CANDIDATES = [
    (os.path.join(_WINF, "MTCORSVA.TTF"), "MonotypeCorsiva"),   # Monotype Corsiva (Office)
    (os.path.join(_WINF, "segoesc.ttf"), "SegoeScript"),
    (os.path.join(_WINF, "LCALLIG.TTF"), "LucidaCalligraphy"),
    (os.path.join(_WINF, "ITCKRIST.TTF"), "KristenITC"),
    ("/Library/Fonts/Monotype Corsiva.ttf", "MonotypeCorsiva"),
]
for _path, _name in _SCRIPT_CANDIDATES:
    try:
        if os.path.exists(_path):
            pdfmetrics.registerFont(TTFont(_name, _path))
            _SCRIPT = _name
            break
    except Exception:
        continue


def _esc(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _ordinal_super(text):
    return re.sub(r"(\d)(ST|ND|RD|TH)\b",
                  lambda m: f"{m.group(1)}<super>{m.group(2)}</super>",
                  text, flags=re.IGNORECASE)


def _split_amount(value):
    value = round(float(value) + 1e-9, 2)
    ringgit = int(value)
    cents = int(round((value - ringgit) * 100))
    return f"RM{ringgit:,}", f"{cents:02d}"


def build_voucher_pdf(conn, period_sort, path):
    rows = models.list_payslips(conn, period_sort)
    if not rows:
        raise ValueError(f"No payslips for period {period_sort}")
    company = models.get_company(conn)
    period = rows[0]["period"]
    pay_date = rows[0]["pay_date"] or ""

    grouped, order, total = {}, [], 0.0
    for ps in rows:
        _, _, net = models.payslip_totals(conn, ps["id"])
        total += net
        grp = (ps["contract_group"] or "").strip()
        if grp not in grouped:
            grouped[grp] = []
            order.append(grp)
        grouped[grp].append((ps["worker_name"], net))

    # styles
    st_name = ParagraphStyle("cname", fontName="Helvetica-Bold", fontSize=13, leading=16)
    st_addr = ParagraphStyle("caddr", fontName="Helvetica", fontSize=7.5, leading=9.5)
    st_tel = ParagraphStyle("ctel", fontName="Helvetica", fontSize=8, leading=11,
                            spaceBefore=2)
    st_script = ParagraphStyle("script", fontName=_SCRIPT, fontSize=23, leading=26,
                               alignment=TA_CENTER)
    st_cell = ParagraphStyle("cell", fontName="Helvetica", fontSize=8.5, leading=11)
    st_cell_b = ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=8.5, leading=11)
    st_right = ParagraphStyle("rcell", fontName="Helvetica", fontSize=8.5, leading=11,
                              alignment=TA_RIGHT)
    st_center = ParagraphStyle("ccell", fontName="Helvetica", fontSize=8.5, leading=11,
                               alignment=TA_CENTER)
    st_words = ParagraphStyle("words", fontName="Helvetica-Bold", fontSize=8.5, leading=11)
    st_sig = ParagraphStyle("sig", fontName="Helvetica", fontSize=8.5, leading=14)

    doc = SimpleDocTemplate(path, pagesize=A4,
                            leftMargin=10 * mm, rightMargin=10 * mm,
                            topMargin=10 * mm, bottomMargin=10 * mm,
                            title=f"Payment Voucher - {period}")
    # Match SimpleDocTemplate's internal Frame (6pt left/right padding), then
    # reserve padding inside the outer cut-line bounding box.
    outer_w = doc.width - 12
    box_pad = 5 * mm
    usable = outer_w - 2 * box_pad
    inner_story = []

    # ---- header (outer box: company block | script title) ----
    name = _esc(company["name"] if company else "RS REGION SDN. BHD.")
    addr = _ordinal_super(_esc(company["address"])) if (company and company["address"]) else ""
    tel = _esc(company["tel"]) if (company and company["tel"]) else ""
    fax = _esc(company["fax"]) if (company and company["fax"]) else ""
    telfax = []
    if tel:
        telfax.append(f"<u>TEL :</u> {tel}")
    if fax:
        telfax.append(f"<u>FAX :</u> {fax}")

    comp_bits = [Paragraph(name, st_name)]
    if addr:
        comp_bits.append(Paragraph(addr, st_addr))
    if telfax:
        comp_bits.append(Paragraph("&nbsp;&nbsp;&nbsp;&nbsp;".join(telfax), st_tel))

    if os.path.exists(LOGO_PATH):
        logo = Image(LOGO_PATH, width=16 * mm, height=16 * mm)
        inner = Table([[logo, comp_bits]], colWidths=[20 * mm, None])
    else:
        inner = Table([[comp_bits]])
    inner.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.75, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))

    left_w = 114 * mm
    header = Table([[inner, Paragraph("Payment Voucher", st_script)]],
                   colWidths=[left_w, usable - left_w])
    header.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1.0, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (0, 0), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (1, 0), (1, 0), 5),
    ]))
    inner_story.append(header)
    inner_story.append(Spacer(1, 3 * mm))

    # ---- pay to / date ----
    meta = Table([
        [Paragraph("<b>Pay to</b>", st_cell), Paragraph(f": {period} SALARY", st_cell),
         Paragraph("<b>Date</b>", st_cell), Paragraph(f": {pay_date}", st_cell)],
        [Paragraph("<b>Debit</b>", st_cell), Paragraph(": -", st_cell),
         Paragraph("<b>Cash / Cheque</b>", st_cell), Paragraph(": Cash", st_cell)],
    ], colWidths=[26 * mm, 62 * mm, 36 * mm, usable - 124 * mm])
    meta.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    inner_story.append(meta)
    inner_story.append(Spacer(1, 3 * mm))

    # ---- worker list ----
    name_w = usable - 46 * mm - 22 * mm
    data, cmds, r = [], [], 0
    cmds += [("GRID", (0, 0), (-1, -1), 0.5, colors.black),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("TOPPADDING", (0, 0), (-1, -1), 2.5),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
             ("FONT", (0, 0), (-1, -1), "Helvetica", 8.5)]

    for grp in order:
        label = grp if grp else "LAIN-LAIN"
        data.append([Paragraph(f"<b>{_esc(label)}</b>", st_cell_b), "", ""])
        cmds += [("SPAN", (0, r), (2, r)), ("BACKGROUND", (0, r), (-1, r), GREY)]
        r += 1
        for wname, net in grouped[grp]:
            rm, cents = _split_amount(net)
            data.append([Paragraph(_esc(wname), st_cell),
                         Paragraph(rm, st_right), Paragraph(cents, st_center)])
            r += 1

    trm, tcents = _split_amount(total)
    data.append([Paragraph("<b>(TOTAL)</b>", st_cell_b),
                 Paragraph(f"<b>{trm}</b>", st_right), Paragraph(f"<b>{tcents}</b>", st_center)])
    cmds += [("BACKGROUND", (0, r), (-1, r), GREY)]
    r += 1

    words = amount_in_words(total)
    data.append([Paragraph(f"<b>(In Words) Ringgit Malaysia :</b> {words}.", st_words), "", ""])
    cmds += [("SPAN", (0, r), (2, r))]
    r += 1

    lst = Table(data, colWidths=[name_w, 46 * mm, 22 * mm])
    lst.setStyle(TableStyle(cmds))
    inner_story.append(lst)
    inner_story.append(Spacer(1, 4 * mm))

    # ---- signatures ----
    sig = Table([[
        Paragraph("Receiver Signature :<br/><br/>Date :", st_sig),
        Paragraph("Authorized by :<br/><br/>Date :", st_sig),
        Paragraph("Approved by :<br/><br/>Date :", st_sig),
    ]], colWidths=[usable / 3] * 3)
    sig.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    inner_story.append(sig)

    # ---- outer bounding box around the entire payment voucher ----
    outer = Table([[item] for item in inner_story], colWidths=[outer_w])
    outer.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1.0, colors.black),
        ("LEFTPADDING", (0, 0), (-1, -1), box_pad),
        ("RIGHTPADDING", (0, 0), (-1, -1), box_pad),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (0, 0), box_pad),
        ("BOTTOMPADDING", (0, -1), (0, -1), box_pad),
    ]))

    doc.build([outer])
    return path, total


def write_voucher_pdf(conn, period_sort, path):
    return build_voucher_pdf(conn, period_sort, path)
