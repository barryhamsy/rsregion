# RS REGION Payroll

A small, self-contained payroll system for generating worker **payslips** and
the monthly **Payment Voucher** summary — both as **PDF**.

Everything runs locally. All data lives in a single **`payroll.db`** SQLite
file next to this folder — back it up by copying that one file.

---

## Features

- Manage workers (name, IC/passport, role, contract group, advance balance).
- Monthly payslips with a dedicated **Gaji / Salary** field plus any number of
  additional earning lines (supports `qty × rate`).
- Four deduction types: **EPF**, **SOCSO & EIS**, **PCB**, **Advance Repayment**.
- **EPF auto-calc**: pick 8% / 11% / 12% and the EPF amount is computed from the
  salary automatically.
- The worker's **outstanding advance** is shown at the top of the payslip screen
  and updates as you pick a worker.
- Net pay computed automatically — no formulas to maintain by hand.
- One-click **payslip export** (`.pdf`) in the RS REGION layout, with the company logo and a 28pt Palatino Linotype company-name header.
- One-click **Payment Voucher** (`.pdf`): workers grouped by contract,
  ringgit/cents columns, auto-total, and amount-in-words.

---

## Setup

Requires **Python 3.9+**.

```bash
cd rs_payroll
pip install -r requirements.txt
```

(Optional) for a native desktop window instead of a browser tab:

```bash
pip install pywebview
```

## Run

**Windows (easiest):** double-click **`run.bat`**. It checks that Python and each
required package are present, lists anything missing, offers to install it for
you, then starts the app. To load the sample data on first run, run it from a
command prompt as `run.bat --seed` (or just double-click and the app starts
empty).

**Any OS (command line):**

```bash
python run.py              # start the app (desktop window if pywebview is installed,
                           # otherwise it opens your browser at http://127.0.0.1:5000/)
python run.py --seed       # first time: load the October 2026 sample data, then start
python run.py --no-window  # force plain browser mode
python run.py --port 5005  # use a different port
```

The database ships **already seeded with October 2026**, so you can open the app
and start straight away. `--seed` is only needed if you start from an empty DB.

---

## How to use it

1. **Company** (top nav) — set your company name, address, tel/fax, director.
   These print on every payslip and on the voucher header.
2. **Workers** — add staff. *Contract group* controls how they're grouped on
   the voucher; *Sort order* controls their order (lower = higher up).
3. **Dashboard → New payslip** (or open a period and pick a worker) — fill in
   earnings and deductions. Net updates as you type. Save.
4. **Period page** — see everyone's gross/deductions/net for the month,
   download each **payslip (.pdf)**, or download the whole **voucher (.pdf)**.

### Starting a new month

When you create a payslip, pick the **Month** from the calendar control and the
**Pay date** from the date picker. The month you choose groups all payslips for
that month onto the same voucher; the period label (e.g. `NOVEMBER 2026`) is
derived automatically.

### Advance repayment (automatic)

A worker's outstanding advance is stored on the worker (*Advance balance*). When
you record an **Advance Repayment** deduction on a payslip and save, that amount
is **automatically subtracted** from the worker's balance. Editing the payslip
re-adjusts the balance by the difference, and deleting the payslip restores it —
so the balance always reflects what has actually been deducted. You can still put
the running-balance note (e.g. *"Baki tinggal RM1,200.00…"*) in the label field;
it prints in the POTONGAN area just like your originals.

The seeded October balances are the *pre-October* amounts; seeding applies each
worker's October repayment automatically, leaving the correct current balance.

---

## Project layout

```
rs_payroll/
├── run.py                 # launcher
├── requirements.txt
├── payroll.db             # your data (SQLite) — created/seeded on first run
└── payroll/
    ├── db.py              # schema + connection
    ├── models.py          # data access
    ├── payslip.py         # .pdf payslip generator (reportlab)
    ├── voucher.py         # .pdf voucher generator (reportlab)
    ├── words.py           # amount-in-words
    ├── seed_data.py       # October 2026 starting data (edit freely)
    ├── seed.py            # loads seed_data into the DB
    ├── app.py             # Flask routes
    ├── templates/         # HTML UI
    └── static/
        ├── style.css          # UI styles
        └── rs_region_logo.png # logo on payslip + voucher
```

## Logo & fonts

- The logo at `payroll/static/rs_region_logo.png` appears next to the company
  name on every payslip and on the voucher. Replace that file (same name) to
  change it.
- The payslip company-name header is **28pt Palatino Linotype**. The voucher's
  "Payment Voucher" title uses a script face (**Monotype Corsiva**, which ships
  with Microsoft Office). Both fonts render natively on a typical Windows PC; on
  a machine without them, each falls back to a serif face automatically.

## Backup & reset

- **Backup:** copy `payroll.db` somewhere safe.
- **Reset to empty:** delete `payroll.db`, then `python run.py`.
- **Reset to sample data:** delete `payroll.db`, then `python run.py --seed`.

---

## Notes from the October 2026 import

- Totals are computed from the payslips, so the voucher total is always
  internally consistent. (The October net total is **RM65,282.45**.)
- **DAMIANUS MAOL**: the source sheet had duplicated Egidius Talan's name and
  IC, so his IC was left blank — fill it in on his Worker page.
