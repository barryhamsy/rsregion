"""Data access helpers. Everything the app needs to read/write payroll data."""
from .db import db_cursor, get_db, DTYPE_ORDER, DTYPE_LABELS


# ----------------------------- company --------------------------------------
def get_company(conn, company_id=None):
    if company_id is None:
        row = conn.execute("SELECT * FROM company ORDER BY id LIMIT 1").fetchone()
    else:
        row = conn.execute("SELECT * FROM company WHERE id=?", (company_id,)).fetchone()
    return row


def upsert_company(conn, data, company_id=None):
    cols = ("name", "address", "tel", "fax", "director_name", "director_title")
    vals = [data.get(c, "") for c in cols]
    if company_id:
        conn.execute(
            "UPDATE company SET name=?,address=?,tel=?,fax=?,director_name=?,director_title=? WHERE id=?",
            vals + [company_id],
        )
        return company_id
    cur = conn.execute(
        "INSERT INTO company (name,address,tel,fax,director_name,director_title) VALUES (?,?,?,?,?,?)",
        vals,
    )
    return cur.lastrowid


# ----------------------------- workers --------------------------------------
def list_workers(conn, active_only=False):
    q = "SELECT * FROM worker"
    if active_only:
        q += " WHERE active=1"
    q += " ORDER BY sort_order, name"
    return conn.execute(q).fetchall()


def get_worker(conn, worker_id):
    return conn.execute("SELECT * FROM worker WHERE id=?", (worker_id,)).fetchone()


def upsert_worker(conn, data, worker_id=None):
    cols = ("company_id", "name", "ic_passport", "role", "contract_group",
            "sort_order", "advance_balance", "active")
    vals = [
        data.get("company_id") or None,
        data.get("name", "").strip(),
        data.get("ic_passport", "").strip(),
        data.get("role", "").strip(),
        data.get("contract_group", "").strip(),
        int(data.get("sort_order") or 0),
        float(data.get("advance_balance") or 0),
        int(data.get("active", 1)),
    ]
    if worker_id:
        conn.execute(
            "UPDATE worker SET company_id=?,name=?,ic_passport=?,role=?,"
            "contract_group=?,sort_order=?,advance_balance=?,active=? WHERE id=?",
            vals + [worker_id],
        )
        return worker_id
    cur = conn.execute(
        "INSERT INTO worker (company_id,name,ic_passport,role,contract_group,"
        "sort_order,advance_balance,active) VALUES (?,?,?,?,?,?,?,?)",
        vals,
    )
    return cur.lastrowid


def delete_worker(conn, worker_id):
    conn.execute("DELETE FROM worker WHERE id=?", (worker_id,))


# ----------------------------- periods --------------------------------------
def list_periods(conn):
    rows = conn.execute(
        "SELECT period, period_sort, COUNT(*) AS n FROM payslip "
        "GROUP BY period_sort ORDER BY period_sort DESC"
    ).fetchall()
    return rows


# ----------------------------- payslips -------------------------------------
def get_payslip(conn, payslip_id):
    return conn.execute("SELECT * FROM payslip WHERE id=?", (payslip_id,)).fetchone()


def get_payslip_for(conn, worker_id, period_sort):
    return conn.execute(
        "SELECT * FROM payslip WHERE worker_id=? AND period_sort=?",
        (worker_id, period_sort),
    ).fetchone()


def list_payslips(conn, period_sort):
    """All payslips in a period joined with worker info, in voucher order."""
    return conn.execute(
        """
        SELECT p.*, w.name AS worker_name, w.ic_passport, w.role,
               w.contract_group, w.sort_order
        FROM payslip p JOIN worker w ON w.id = p.worker_id
        WHERE p.period_sort = ?
        ORDER BY w.sort_order, w.name
        """,
        (period_sort,),
    ).fetchall()


def get_earnings(conn, payslip_id):
    return conn.execute(
        "SELECT * FROM earning WHERE payslip_id=? ORDER BY line_no, id", (payslip_id,)
    ).fetchall()


def get_deductions(conn, payslip_id):
    rows = conn.execute(
        "SELECT * FROM deduction WHERE payslip_id=? ORDER BY line_no, id", (payslip_id,)
    ).fetchall()
    return sorted(rows, key=lambda r: (DTYPE_ORDER.get(r["dtype"], 9), r["line_no"]))


def payslip_totals(conn, payslip_id):
    salary = conn.execute(
        "SELECT COALESCE(salary,0) FROM payslip WHERE id=?", (payslip_id,)
    ).fetchone()[0]
    earn = conn.execute(
        "SELECT COALESCE(SUM(amount),0) FROM earning WHERE payslip_id=?", (payslip_id,)
    ).fetchone()[0]
    ded = conn.execute(
        "SELECT COALESCE(SUM(amount),0) FROM deduction WHERE payslip_id=?", (payslip_id,)
    ).fetchone()[0]
    gross = salary + earn
    return round(gross, 2), round(ded, 2), round(gross - ded, 2)


def _advance_sum(deductions):
    return round(sum(_num(d.get("amount")) for d in deductions
                     if (d.get("dtype") or "OTHER").upper() == "ADVANCE"), 2)


def save_payslip(conn, header, earnings, deductions, payslip_id=None):
    """Create or replace a payslip with its line items (transactional).

    header: dict(worker_id, period, period_sort, pay_date, earnings_header, note)
    earnings: list of dict(description, qty, rate, amount)
    deductions: list of dict(dtype, label, amount)

    Advance-repayment deductions automatically reduce the worker's
    advance_balance. On edit, the previously-applied amount is reversed first
    so the balance stays correct.
    """
    # capture what this payslip previously deducted (so edits don't double-count)
    old_adv, old_worker_id = 0.0, None
    if payslip_id:
        prev = conn.execute("SELECT worker_id FROM payslip WHERE id=?",
                            (payslip_id,)).fetchone()
        old_worker_id = prev["worker_id"] if prev else None
        old_adv = conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM deduction "
            "WHERE payslip_id=? AND dtype='ADVANCE'", (payslip_id,)).fetchone()[0]
    new_adv = _advance_sum(deductions)
    new_worker_id = header["worker_id"]

    salary = _num(header.get("salary"))
    if payslip_id:
        conn.execute(
            "UPDATE payslip SET worker_id=?,period=?,period_sort=?,pay_date=?,"
            "salary=?,earnings_header=?,note=? WHERE id=?",
            (header["worker_id"], header["period"], header["period_sort"],
             header.get("pay_date", ""), salary,
             header.get("earnings_header", "GAJI POKOK:"),
             header.get("note", ""), payslip_id),
        )
        conn.execute("DELETE FROM earning WHERE payslip_id=?", (payslip_id,))
        conn.execute("DELETE FROM deduction WHERE payslip_id=?", (payslip_id,))
    else:
        cur = conn.execute(
            "INSERT INTO payslip (worker_id,period,period_sort,pay_date,salary,"
            "earnings_header,note) VALUES (?,?,?,?,?,?,?)",
            (header["worker_id"], header["period"], header["period_sort"],
             header.get("pay_date", ""), salary,
             header.get("earnings_header", "GAJI POKOK:"),
             header.get("note", "")),
        )
        payslip_id = cur.lastrowid

    for i, e in enumerate(earnings, 1):
        amt = _num(e.get("amount"))
        if not e.get("description") and amt == 0:
            continue
        conn.execute(
            "INSERT INTO earning (payslip_id,line_no,description,qty,rate,amount) "
            "VALUES (?,?,?,?,?,?)",
            (payslip_id, i, (e.get("description") or "").strip(),
             _num_or_none(e.get("qty")), _num_or_none(e.get("rate")), amt),
        )
    for i, d in enumerate(deductions, 1):
        amt = _num(d.get("amount"))
        if amt == 0 and not (d.get("label") or "").strip():
            continue
        dtype = (d.get("dtype") or "OTHER").upper()
        conn.execute(
            "INSERT INTO deduction (payslip_id,line_no,dtype,label,rate,amount) "
            "VALUES (?,?,?,?,?,?)",
            (payslip_id, i, dtype,
             (d.get("label") or DTYPE_LABELS.get(dtype, dtype)).strip(),
             _num_or_none(d.get("rate")), amt),
        )

    # reverse the previously-applied advance, then apply the new one
    if old_worker_id is not None and old_adv:
        conn.execute("UPDATE worker SET advance_balance = ROUND(advance_balance + ?, 2) "
                     "WHERE id=?", (old_adv, old_worker_id))
    if new_adv:
        conn.execute("UPDATE worker SET advance_balance = ROUND(advance_balance - ?, 2) "
                     "WHERE id=?", (new_adv, new_worker_id))
    return payslip_id


def delete_payslip(conn, payslip_id):
    prev = conn.execute("SELECT worker_id FROM payslip WHERE id=?",
                        (payslip_id,)).fetchone()
    adv = conn.execute(
        "SELECT COALESCE(SUM(amount),0) FROM deduction "
        "WHERE payslip_id=? AND dtype='ADVANCE'", (payslip_id,)).fetchone()[0]
    conn.execute("DELETE FROM payslip WHERE id=?", (payslip_id,))
    if prev and adv:
        conn.execute("UPDATE worker SET advance_balance = ROUND(advance_balance + ?, 2) "
                     "WHERE id=?", (adv, prev["worker_id"]))


def _num(v):
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return 0.0


def _num_or_none(v):
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None
