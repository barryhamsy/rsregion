# -*- coding: utf-8 -*-
"""October 2026 seed data, transcribed from RS_REGION.xlsx.

Edit this file (or, better, use the web UI) to change starting data.
Amounts combine the ringgit + cents the original split across two columns.
"""

COMPANY = {
    "name": "RS REGION SDN. BHD.",
    "address": ("Lot 2313, 2ND FLOOR BULATAN COMMERCIAL CENTRE, PIASAU JAYA, "
                "JALAN DATUK MUIP, 98000 MIRI, SARAWAK"),
    "tel": "085 662 229",
    "fax": "085 661 229",
    "director_name": "Rachel Jaffrey",
    "director_title": "Director",
}

PERIOD = "OCTOBER 2026"
PERIOD_SORT = "2026-10"
PAY_DATE = "04.11.2026"

GROUP_A = "CONTRACT (GROUP A) — TOMBAK BUAH"
GROUP_B = "CONTRACT (GROUP B) — SPRAY & BAJA"
GROUP_C = "CONTRACT (GROUP C) — PENYELENGGARAN"

TOMBAK_DESC = ("(DIAMOND BILLION) 327.220 + (SOLID OIL PALM) 21.200 = 348 X 51 "
               "= 17,748 / 6 (1 Person RM2,958)")

# Each worker: identity + one October payslip (header, earnings, deductions).
# earning = (description, qty, rate, amount)   qty/rate may be None
# deduction = (dtype, label, amount)           dtype in EPF|SOCSO|PCB|ADVANCE
WORKERS = [
    # ---------------- GROUP A — TOMBAK BUAH ----------------
    {"name": "MIKAEL NGONGO BORA", "ic": "NIK 5318042005940001", "role": "",
     "group": GROUP_A, "sort": 10, "advance_balance": 3000,
     "header": "Tombak Buah",
     "earnings": [(TOMBAK_DESC, None, None, 2958)],
     "deductions": [("ADVANCE",
        "Mikael - Jumlah Baki RM3,000.00. Potong RM300 gaji bulan October, "
        "Baki tinggal RM2,700.00 untuk gaji bulan November 2026.", 300)]},

    {"name": "M. YUSUF SAPUTRA", "ic": "NIK 1811040910960003", "role": "",
     "group": GROUP_A, "sort": 11, "advance_balance": 1000,
     "header": "Tombak Buah",
     "earnings": [(TOMBAK_DESC, None, None, 2958)],
     "deductions": [("ADVANCE",
        "Yusuf - Jumlah Baki RM1,000.00. Potong RM300.00 gaji bulan October, "
        "Baki tinggal RM700.00 untuk gaji bulan November 2026.", 300)]},

    {"name": "DARSON ANDERIAS BAIS", "ic": "NIK 5301103004040003", "role": "",
     "group": GROUP_A, "sort": 12, "advance_balance": 400,
     "header": "Tombak Buah",
     "earnings": [(TOMBAK_DESC, None, None, 2958)],
     "deductions": [("ADVANCE",
        "Darson - Jumlah Baki RM400.00. Potong RM300.00 gaji bulan October, "
        "Baki tinggal RM100.00 untuk gaji bulan November 2026.", 300)]},

    {"name": "WILHELMUS OBE", "ic": "NIK 5303152909000001", "role": "",
     "group": GROUP_A, "sort": 13, "advance_balance": 1200,
     "header": "Tombak Buah",
     "earnings": [(TOMBAK_DESC, None, None, 2958)],
     "deductions": [("ADVANCE",
        "Wilhelmus - Jumlah Baki RM1,200.00. Potong RM300.00 gaji bulan October, "
        "Baki tinggal RM900.00 untuk gaji bulan November 2026.", 300)]},

    {"name": "DEFRIARIANTO TAPATAB", "ic": "NIK 5301102604940005", "role": "",
     "group": GROUP_A, "sort": 14, "advance_balance": 1400,
     "header": "Tombak Buah",
     "earnings": [(TOMBAK_DESC, None, None, 2958)],
     "deductions": [("ADVANCE",
        "Defri - Jumlah Baki RM1,400.00. Potong RM300.00 gaji bulan October, "
        "Baki tinggal RM1,100.00 untuk gaji bulan November 2026.", 300)]},

    {"name": "ADI OPA ROBINSON HUMAU", "ic": "NIK 5301100704050001", "role": "",
     "group": GROUP_A, "sort": 15, "advance_balance": 2500,
     "header": "Tombak Buah",
     "note": ("Adi Opa – Jumlah Advanced RM2,500.00 (15.10.2026) Total= RM2,500.00 "
              "gaji bulan October, Baki tinggal RM2,500.00 untuk gaji bulan "
              "November 2026. (Tiada potongan bulan ini)"),
     "earnings": [(TOMBAK_DESC, None, None, 2958)],
     "deductions": []},

    # ---------------- GROUP B — SPRAY & BAJA ----------------
    {"name": "METUSALAK IMENUEL BAIS", "ic": "NIK 5301155105730002", "role": "IMRAN",
     "group": GROUP_B, "sort": 20, "advance_balance": 0,
     "header": "SPRAY & BAJA",
     "earnings": [
        ("Gaji tetap", None, None, 800),
        ("Insentif", None, None, 348),
        ("Baja NUTRIGRO 150 Gram (Block A) = 7.89 + 38.84 = 46.73 Ha x 7.5", None, None, 350.45),
        ("Baja NUTRIGRO 150 Gram (Block B) = 32.15 + 5.48 + 1.61 + 7.50 + 17.22 = 63.96 Ha x 7.5", None, None, 479.70),
        ("Spray rumput = 17.22 Ha x 20", None, None, 344.40),
        ("Spray rumput = 38.84 Ha x 20", None, None, 776.80),
        ("Selasing = 7.89 + 38.84 = 46.73 Ha x 20", None, None, 934.60),
        ("Harian — Baja Durian = 2 Hari x 45 = 90.00 x 1 Orang", None, None, 90),
        ("Harian — Cuci pokok Durian = 3 Hari x 35 = 105.00 x 1 Orang", None, None, 105),
     ],
     "deductions": []},

    {"name": "WALDI", "ic": "NIK 6101040905920005", "role": "",
     "group": GROUP_B, "sort": 21, "advance_balance": 400,
     "header": "SPRAY & BAJA",
     "earnings": [
        ("Gaji tetap", None, None, 800),
        ("Baja NUTRIGRO 150 Gram (Block A) = 7.89 + 38.84 = 46.73 Ha x 7.5", None, None, 350.45),
        ("Baja NUTRIGRO 150 Gram (Block B) = 32.15 + 5.48 + 1.61 + 7.50 + 17.22 = 63.96 Ha x 7.5", None, None, 479.70),
        ("Spray rumput = 17.22 Ha x 20", None, None, 344.40),
        ("Spray rumput = 38.84 Ha x 20", None, None, 776.80),
        ("Selasing = 7.89 + 38.84 = 46.73 Ha x 20", None, None, 934.60),
        ("Harian — Baja Durian = 2 Hari x 45 = 90.00 x 1 Orang", None, None, 90),
        ("Harian — Cuci pokok Durian = 3 Hari x 35 = 105.00 x 1 Orang", None, None, 105),
     ],
     "deductions": [("ADVANCE",
        "Waldi – Jumlah baki tinggal RM400.00. Potong RM250.00 gaji bulan October, "
        "Baki tinggal RM150.00 untuk gaji bulan November 2026.", 250)]},

    # ---------------- GROUP C — PENYELENGGARAN ----------------
    {"name": "YUNUS TEFI", "ic": "NIK 5303141211870001", "role": "",
     "group": GROUP_C, "sort": 30, "advance_balance": 0,
     "earnings": [("GAJI (KONTRAK JALAN) – PENYELIA LADANG", None, None, 3000)],
     "deductions": []},

    {"name": "DAMIANUS MAOL", "ic": "", "role": "",
     "group": GROUP_C, "sort": 31, "advance_balance": 0,
     "note": "IC/Passport pending — original sheet duplicated Egidius Talan's details.",
     "earnings": [("GAJI (KONTRAK JALAN) – PENYELENGGARAN", None, None, 2800)],
     "deductions": []},

    {"name": "EGIDIUS TALAN", "ic": "NIK 5303012705960001", "role": "",
     "group": GROUP_C, "sort": 32, "advance_balance": 0,
     "earnings": [("GAJI (KONTRAK JALAN) - PEMANDU TRAKTOR", None, None, 2800)],
     "deductions": []},

    {"name": "EDUARDUS SUNI", "ic": "NIK 5303150508920001", "role": "",
     "group": GROUP_C, "sort": 33, "advance_balance": 0,
     "earnings": [("GAJI (KONTRAK JALAN) – PEKERJA TEMBOK JALAN", None, None, 2700)],
     "deductions": []},

    {"name": "YORIM SIUS LIU", "ic": "NIK 5301102406950004", "role": "",
     "group": GROUP_C, "sort": 34, "advance_balance": 0,
     "earnings": [("GAJI (KONTRAK JALAN) – PEKERJA TEMBOK JALAN", None, None, 2700)],
     "deductions": []},

    {"name": "RONI", "ic": "NIK 6102011205960004", "role": "",
     "group": GROUP_C, "sort": 35, "advance_balance": 0,
     "earnings": [("GAJI (KONTRAK JALAN) - PEKERJA PADAT JALAN", None, None, 2700)],
     "deductions": []},

    # ---------------- General / ungrouped ----------------
    {"name": "HERI SUSANTO", "ic": "NIK 3510231506880002", "role": "BENG BENG",
     "group": "", "sort": 40, "advance_balance": 2000,
     "note": ("Heri – Jumlah Advanced RM2,000.00 (12.10.2026). Tiada Potongan gaji "
              "bulan October. Baki tinggal RM2,000.00 untuk gaji bulan November 2026."),
     "earnings": [
        ("Angkat Buah", 348, 8, 2784),
        ("(Elaun) Porson RM500", None, None, 500),
     ],
     "deductions": []},

    {"name": "WEE POH MING", "ic": "NIK 5301100704050001", "role": "",
     "group": "", "sort": 41, "advance_balance": 0,
     "salary": 3000,                      # Gaji Tetap (base for EPF %)
     "earnings": [
        ("Elaun Makanan", None, None, 300),
        ("Milleage", None, None, 300),
     ],
     "deductions": [
        ("EPF", "EPF", 330, 11),          # 11% of 3000
        ("SOCSO", "SOCSO & EIS", 20.65),
        ("PCB", "PCB", 14.65),
     ]},

    {"name": "KENIBA ANAK PAITING", "ic": "950517-13-6613", "role": "MEKANIK",
     "group": "", "sort": 42, "advance_balance": 1300,
     "salary": 2500,                      # Gaji Mekanik (base for EPF %)
     "earnings": [
        ("Elaun", None, None, 300),
        ("Icentive", None, None, 348),
     ],
     "deductions": [
        ("EPF", "EPF", 200, 8),           # 8% of 2500
        ("SOCSO", "SOCSO & EIS", 17.15),
        ("ADVANCE",
         "Keniba - Jumlah Baki RM1,300.00. Potong RM200.00 gaji bulan October, "
         "Baki tinggal RM1,100.00 untuk gaji bulan November 2026.", 200),
     ]},

    {"name": "FREDIKUS BOKI (PRIDEY)", "ic": "NIK 5303011212920002", "role": "Bawa Excavator",
     "group": "", "sort": 43, "advance_balance": 3600,
     "header": "GAJI POKOK:",
     "earnings": [("Gaji Tetap", None, None, 3300)],
     "deductions": [("ADVANCE",
        "Pridey – Jumlah baki tinggal RM3,600.00. Potong RM200.00 gaji bulan October, "
        "Baki tinggal RM3,400.00 untuk gaji bulan November 2026.", 200)]},

    {"name": "HERMANTO", "ic": "NIK 6112011110870009", "role": "",
     "group": "", "sort": 44, "advance_balance": 0,
     "earnings": [("GAJI BAWA LORI DAN ANGKAT BUAH", None, None, 3300)],
     "deductions": []},

    {"name": "AHMAD SUNATA", "ic": "NIK 3602051209930001", "role": "PEMBANTU MEKANIK",
     "group": "", "sort": 45, "advance_balance": 0,
     "earnings": [("Gaji Mekanik", None, None, 1700)],
     "deductions": []},

    {"name": "WILFRIDUS NENO KEFI", "ic": "NIK 5303180511960001",
     "role": "Pemandu Lori & Tombak Buah",
     "group": "", "sort": 46, "advance_balance": 400,
     "earnings": [("Gaji", None, None, 2600)],
     "deductions": [("ADVANCE",
        "Wilfridus – Jumlah Baki RM400.00. Potong RM200.00 gaji bulan October, "
        "Baki tinggal RM200.00 untuk gaji bulan November 2026.", 200)]},

    {"name": "NIKODEMAS BOKI", "ic": "NIK 5303012509910002", "role": "",
     "group": "", "sort": 47, "advance_balance": 1600,
     "earnings": [("Gaji", None, None, 2600)],
     "deductions": [("ADVANCE",
        "Nikodemas – Jumlah Baki RM1,600.00. Potong RM200.00 gaji bulan October, "
        "Baki tinggal RM1,400.00 untuk gaji bulan November 2026.", 200)]},

    {"name": "MAXWELL MARTINUS", "ic": "960111-13-6399", "role": "",
     "group": "", "sort": 48, "advance_balance": 1475,
     "earnings": [("Gaji", None, None, 2600)],
     "deductions": [("ADVANCE",
        "Maxwell – Jumlah Advanced RM1,006.00 (02.10.2026) + RM169.00 + RM300 "
        "(19.10.2026) Total= RM1,475.00. Potong RM275.00 gaji bulan October, "
        "Baki tinggal RM1,200.00 untuk gaji bulan November 2026.", 275)]},
]
