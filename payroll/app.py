"""Flask web UI for the RS REGION payroll system.

Run via run.py (which also opens a desktop window if pywebview is installed).
"""
import io
import os
import re
import sqlite3
from datetime import date

from flask import (Flask, render_template, request, redirect, url_for,
                   send_file, flash, abort, session, has_request_context)

from .db import (init_db, init_einvoice_db, copy_master_data,
                 db_cursor as _raw_db_cursor, db_exists,
                 DEFAULT_DB, EINVOICE_DB, DB_MODES, DTYPE_LABELS)
from . import models, payslip as payslip_gen, voucher as voucher_gen
from .seed import seed

PKG_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(
    __name__,
    template_folder=os.path.join(PKG_DIR, "templates"),
    static_folder=os.path.join(PKG_DIR, "static"),
)
app.secret_key = "rs-region-payroll-local"

MONTHS = ["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY",
          "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"]


def _active_db_mode():
    if has_request_context():
        mode = session.get("db_mode", "main")
        if mode in DB_MODES:
            return mode
    return "main"


def db_cursor(path=None):
    if path is None:
        mode = _active_db_mode()
        if mode == "einvoice":
            init_einvoice_db()
        path = DB_MODES[mode]["path"]
    return _raw_db_cursor(path)


def ensure_db():
    if not db_exists(DEFAULT_DB):
        init_db(DEFAULT_DB)
    init_einvoice_db(DEFAULT_DB, EINVOICE_DB)


@app.context_processor
def inject_db_context():
    mode = _active_db_mode()
    info = DB_MODES[mode]
    return {
        "db_mode": mode,
        "db_label": info["label"],
        "db_filename": info["filename"],
    }


@app.route("/switch-db/<mode>")
def switch_db(mode):
    if mode not in DB_MODES:
        abort(404)
    session["db_mode"] = mode
    if mode == "einvoice":
        init_einvoice_db()
    info = DB_MODES[mode]
    flash(f"Switched to {info['label']} ({info['filename']}).")
    return redirect(url_for("index"))


@app.route("/workers/sync-from-main", methods=["POST"])
def workers_sync_from_main():
    if _active_db_mode() != "einvoice":
        return redirect(url_for("workers_list"))
    init_einvoice_db()
    added = copy_master_data(DEFAULT_DB, EINVOICE_DB)
    if added:
        flash(f"Copied {added} new worker(s) from Payroll into E-Invoicing (salary data kept separate).")
    else:
        flash("All workers from Payroll are already present in E-Invoicing.")
    return redirect(url_for("workers_list"))


@app.template_filter("money")
def money(v):
    try:
        return f"{float(v):,.2f}"
    except (TypeError, ValueError):
        return v


def safe_name(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", (s or "").strip()) or "file"


# --------------------------------------------------------------------------
@app.route("/")
def index():
    with db_cursor() as conn:
        company = models.get_company(conn)
        periods = models.list_periods(conn)
        workers = models.list_workers(conn)
        # totals per period
        period_totals = {}
        for p in periods:
            t = 0.0
            for ps in models.list_payslips(conn, p["period_sort"]):
                t += models.payslip_totals(conn, ps["id"])[2]
            period_totals[p["period_sort"]] = round(t, 2)
    return render_template("index.html", company=company, periods=periods,
                           workers=workers, period_totals=period_totals)


# ----------------------------- company ------------------------------------
@app.route("/company", methods=["GET", "POST"])
def company_edit():
    with db_cursor() as conn:
        company = models.get_company(conn)
        if request.method == "POST":
            models.upsert_company(conn, request.form.to_dict(),
                                  company["id"] if company else None)
            flash("Company details saved.")
            return redirect(url_for("index"))
    return render_template("company.html", company=company)


# ----------------------------- workers ------------------------------------
@app.route("/workers")
def workers_list():
    with db_cursor() as conn:
        workers = models.list_workers(conn)
    return render_template("workers.html", workers=workers)


@app.route("/workers/new", methods=["GET", "POST"])
@app.route("/workers/<int:worker_id>/edit", methods=["GET", "POST"])
def worker_edit(worker_id=None):
    with db_cursor() as conn:
        company = models.get_company(conn)
        worker = models.get_worker(conn, worker_id) if worker_id else None
        if request.method == "POST":
            data = request.form.to_dict()
            data["company_id"] = company["id"] if company else None
            data["active"] = 1 if request.form.get("active") else 0
            models.upsert_worker(conn, data, worker_id)
            flash("Worker saved.")
            return redirect(url_for("workers_list"))
        groups = sorted({w["contract_group"] for w in models.list_workers(conn)
                         if w["contract_group"]})
    return render_template("worker_form.html", worker=worker, groups=groups)


@app.route("/workers/<int:worker_id>/delete", methods=["POST"])
def worker_delete(worker_id):
    with db_cursor() as conn:
        models.delete_worker(conn, worker_id)
    flash("Worker deleted.")
    return redirect(url_for("workers_list"))


# ----------------------------- periods ------------------------------------
@app.route("/period/<period_sort>")
def period_view(period_sort):
    with db_cursor() as conn:
        rows = models.list_payslips(conn, period_sort)
        if not rows:
            abort(404)
        period = rows[0]["period"]
        items, total = [], 0.0
        for ps in rows:
            g, d, n = models.payslip_totals(conn, ps["id"])
            total += n
            items.append({"ps": ps, "gross": g, "ded": d, "net": n})
        # workers without a payslip this period
        have = {ps["worker_id"] for ps in rows}
        missing = [w for w in models.list_workers(conn, active_only=True)
                   if w["id"] not in have]
    return render_template("period.html", period=period, period_sort=period_sort,
                           items=items, total=round(total, 2), missing=missing)


# ----------------------------- payslips -----------------------------------
def _period_label(period_sort):
    """'2026-10' -> 'OCTOBER 2026'."""
    try:
        y, m = period_sort.split("-")[:2]
        return f"{MONTHS[int(m) - 1]} {y}"
    except (ValueError, IndexError):
        return period_sort.upper()


def _iso_to_mydate(iso):
    """'2026-11-04' -> '04.11.2026'."""
    try:
        y, m, d = iso.split("-")
        return f"{int(d):02d}.{int(m):02d}.{y}"
    except ValueError:
        return iso


def _mydate_to_iso(mydate):
    """'04.11.2026' -> '2026-11-04' (for the date picker)."""
    try:
        d, m, y = mydate.split(".")
        return f"{y}-{int(m):02d}-{int(d):02d}"
    except ValueError:
        return ""


def _parse_payslip_form(form):
    period_sort = (form.get("period_month") or form.get("period_sort") or "").strip()
    pay_iso = (form.get("pay_date_iso") or "").strip()
    pay_date = _iso_to_mydate(pay_iso) if pay_iso else form.get("pay_date", "").strip()
    raw_wid = (form.get("worker_id") or "").strip()
    try:
        worker_id = int(raw_wid) if raw_wid else None
    except ValueError:
        worker_id = None
    header = {
        "worker_id": worker_id,
        "period": _period_label(period_sort),
        "period_sort": period_sort,
        "pay_date": pay_date,
        "salary": form.get("salary", "").strip(),
        "earnings_header": form.get("earnings_header", "GAJI POKOK:").strip(),
        "note": form.get("note", "").strip(),
    }
    earnings = []
    for desc, qty, rate, amt in zip(
            form.getlist("earn_desc"), form.getlist("earn_qty"),
            form.getlist("earn_rate"), form.getlist("earn_amount")):
        if not (amt or "").strip() and (qty or "").strip() and (rate or "").strip():
            try:
                amt = f"{float(qty) * float(rate):.2f}"
            except ValueError:
                pass
        if (desc or "").strip() or (amt or "").strip():
            earnings.append({"description": desc, "qty": qty, "rate": rate, "amount": amt})
    deductions = []
    rates = form.getlist("ded_rate")
    for i, (dtype, label, amt) in enumerate(zip(
            form.getlist("ded_type"), form.getlist("ded_label"),
            form.getlist("ded_amount"))):
        if (amt or "").strip() or (label or "").strip():
            rate = rates[i] if i < len(rates) else ""
            deductions.append({"dtype": dtype, "label": label,
                               "rate": rate, "amount": amt})
    return header, earnings, deductions


def _form_state_for_template(header, earnings, deductions, payslip_id=None):
    """Normalize parsed form dicts so payslip_form.html can re-render safely on error."""
    ps = dict(header)
    if payslip_id:
        ps["id"] = payslip_id
    ps["salary"] = models._num(header.get("salary"))
    norm_earn = [
        {
            "description": e.get("description", ""),
            "qty": models._num_or_none(e.get("qty")),
            "rate": models._num_or_none(e.get("rate")),
            "amount": models._num(e.get("amount")),
        }
        for e in earnings
    ]
    norm_ded = [
        {
            "dtype": (d.get("dtype") or "OTHER").upper(),
            "label": d.get("label", ""),
            "rate": models._num_or_none(d.get("rate")),
            "amount": models._num(d.get("amount")),
        }
        for d in deductions
    ]
    return ps, norm_earn, norm_ded


@app.route("/payslip/new", methods=["GET", "POST"])
@app.route("/payslip/<int:payslip_id>/edit", methods=["GET", "POST"])
def payslip_edit(payslip_id=None):
    with db_cursor() as conn:
        workers = models.list_workers(conn, active_only=True)
        balances = {w["id"]: round(w["advance_balance"] or 0, 2) for w in workers}

        if request.method == "POST":
            header, earnings, deductions = _parse_payslip_form(request.form)
            err = None
            selected_worker = (
                models.get_worker(conn, header["worker_id"])
                if header["worker_id"] is not None else None
            )
            if selected_worker is None:
                err = "Please select a worker before saving the payslip."
            elif not header["period_sort"]:
                err = "Please select a pay month."
            else:
                try:
                    models.save_payslip(conn, header, earnings, deductions, payslip_id)
                except sqlite3.IntegrityError:
                    err = (
                        f"A payslip for {selected_worker['name']} in {header['period']} "
                        "already exists. Edit the existing payslip instead."
                    )

            if err:
                flash(err, "error")
                ps, norm_earn, norm_ded = _form_state_for_template(
                    header, earnings, deductions, payslip_id
                )
                pay_date_iso = _mydate_to_iso(ps["pay_date"]) if ps.get("pay_date") else ""
                return render_template(
                    "payslip_form.html", ps=ps, worker=selected_worker,
                    workers=workers, earnings=norm_earn, deductions=norm_ded,
                    dtype_labels=DTYPE_LABELS, pay_date_iso=pay_date_iso,
                    balances=balances,
                ), 400

            flash("Payslip saved.")
            return redirect(url_for("period_view", period_sort=header["period_sort"]))

        ps = earnings = deductions = None
        worker = None
        if payslip_id:
            ps_row = models.get_payslip(conn, payslip_id)
            if ps_row is None:
                abort(404)
            ps = dict(ps_row)
            worker = models.get_worker(conn, ps["worker_id"])
            earnings = [dict(e) for e in models.get_earnings(conn, payslip_id)]
            deductions = [dict(d) for d in models.get_deductions(conn, payslip_id)]
        else:
            # defaults for a new payslip
            wid = request.args.get("worker_id", type=int)
            worker = models.get_worker(conn, wid) if wid else None
            ps = {
                "worker_id": wid,
                "period": request.args.get("period", _default_period()),
                "period_sort": request.args.get("period_sort", _default_period_sort()),
                "pay_date": request.args.get("pay_date", ""),
                "salary": 0,
                "earnings_header": "GAJI POKOK:",
                "note": "",
            }
    pay_date_iso = _mydate_to_iso(ps["pay_date"]) if ps.get("pay_date") else ""
    return render_template("payslip_form.html", ps=ps, worker=worker,
                           workers=workers, earnings=earnings or [],
                           deductions=deductions or [], dtype_labels=DTYPE_LABELS,
                           pay_date_iso=pay_date_iso, balances=balances)


@app.route("/payslip/<int:payslip_id>/delete", methods=["POST"])
def payslip_delete(payslip_id):
    with db_cursor() as conn:
        ps = models.get_payslip(conn, payslip_id)
        period_sort = ps["period_sort"] if ps else None
        models.delete_payslip(conn, payslip_id)
        remaining = models.list_payslips(conn, period_sort) if period_sort else []
    flash("Payslip deleted.")
    if period_sort and remaining:
        return redirect(url_for("period_view", period_sort=period_sort))
    return redirect(url_for("index"))


@app.route("/payslip/<int:payslip_id>.pdf")
def payslip_pdf(payslip_id):
    import tempfile
    with db_cursor() as conn:
        ps = models.get_payslip(conn, payslip_id)
        if ps is None:
            abort(404)
        worker = models.get_worker(conn, ps["worker_id"])
        tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        tmp.close()
        payslip_gen.build_payslip_pdf(conn, payslip_id, tmp.name)
    with open(tmp.name, "rb") as fh:
        data = fh.read()
    try:
        os.remove(tmp.name)
    except OSError:
        pass
    prefix = "EINVOICE_" if _active_db_mode() == "einvoice" else ""
    fname = f"{prefix}PAYSLIP_{safe_name(worker['name'])}_{safe_name(ps['period'])}.pdf"
    return send_file(io.BytesIO(data), as_attachment=True, download_name=fname,
                     mimetype="application/pdf")


# ----------------------------- voucher ------------------------------------
@app.route("/vouchers")
def vouchers_list():
    with db_cursor() as conn:
        periods = models.list_periods(conn)
        totals = {}
        for p in periods:
            t = sum(models.payslip_totals(conn, ps["id"])[2]
                    for ps in models.list_payslips(conn, p["period_sort"]))
            totals[p["period_sort"]] = round(t, 2)
    return render_template("vouchers.html", periods=periods, totals=totals)


@app.route("/voucher/<period_sort>.pdf")
def voucher_pdf(period_sort):
    import tempfile
    with db_cursor() as conn:
        rows = models.list_payslips(conn, period_sort)
        if not rows:
            abort(404)
        period = rows[0]["period"]
        tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
        tmp.close()
        voucher_gen.build_voucher_pdf(conn, period_sort, tmp.name)
    with open(tmp.name, "rb") as fh:
        data = fh.read()
    try:
        os.remove(tmp.name)
    except OSError:
        pass
    prefix = "EINVOICE_" if _active_db_mode() == "einvoice" else ""
    fname = f"{prefix}PAYMENT_VOUCHER_{safe_name(period)}.pdf"
    return send_file(io.BytesIO(data), as_attachment=True, download_name=fname,
                     mimetype="application/pdf")


# --------------------------------------------------------------------------
def _default_period():
    today = date.today()
    return f"{MONTHS[today.month - 1]} {today.year}"


def _default_period_sort():
    today = date.today()
    return f"{today.year}-{today.month:02d}"


def create_app(do_seed_if_empty=False):
    ensure_db()
    if do_seed_if_empty:
        with db_cursor() as conn:
            empty = models.get_company(conn) is None
        if empty:
            seed(verbose=False)
    return app
