"""SQLite storage layer for the RS REGION payroll system.

A single-file database (payroll.db) keeps the whole thing portable: copy
the file and you've copied all your data. No server, no external deps.
"""
import os
import shutil
import sqlite3
import sys
import tempfile
from contextlib import contextmanager


def _is_dir_writable(folder):
    try:
        os.makedirs(folder, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, prefix=".payroll_test_", delete=True):
            pass
        return True
    except OSError:
        return False


def _resolve_default_db():
    env_db = os.environ.get("PAYROLL_DB")
    if env_db:
        return env_db

    if getattr(sys, "frozen", False):
        app_dir = os.path.dirname(os.path.abspath(sys.executable))
        bundle_dir = getattr(sys, "_MEIPASS", app_dir)
    else:
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        bundle_dir = app_dir

    app_db = os.path.join(app_dir, "payroll.db")
    bundled_db = os.path.join(bundle_dir, "payroll.db")

    if _is_dir_writable(app_dir):
        if not os.path.exists(app_db) and os.path.exists(bundled_db) and os.path.abspath(app_db) != os.path.abspath(bundled_db):
            try:
                shutil.copy2(bundled_db, app_db)
            except OSError:
                pass
        return app_db

    # Fallback when installed into a protected directory such as C:\Program Files
    base_appdata = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    user_dir = os.path.join(base_appdata, "RS REGION Payroll")
    os.makedirs(user_dir, exist_ok=True)
    user_db = os.path.join(user_dir, "payroll.db")
    if not os.path.exists(user_db):
        for candidate in (app_db, bundled_db):
            if os.path.exists(candidate):
                try:
                    shutil.copy2(candidate, user_db)
                    break
                except OSError:
                    pass
    return user_db


# The DB lives next to the project root / executable by default (or %LOCALAPPDATA% if read-only).
DEFAULT_DB = _resolve_default_db()
EINVOICE_DB = os.environ.get(
    "PAYROLL_EINVOICE_DB",
    os.path.join(os.path.dirname(DEFAULT_DB), "payroll_einvoice.db"),
)

DB_MODES = {
    "main": {
        "path": DEFAULT_DB,
        "label": "Payroll",
        "filename": os.path.basename(DEFAULT_DB),
    },
    "einvoice": {
        "path": EINVOICE_DB,
        "label": "E-Invoicing",
        "filename": os.path.basename(EINVOICE_DB),
    },
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS company (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    address       TEXT,
    tel           TEXT,
    fax           TEXT,
    director_name TEXT,
    director_title TEXT
);

CREATE TABLE IF NOT EXISTS worker (
    id              INTEGER PRIMARY KEY,
    company_id      INTEGER REFERENCES company(id),
    name            TEXT NOT NULL,
    ic_passport     TEXT,
    role            TEXT,
    contract_group  TEXT DEFAULT '',
    sort_order      INTEGER DEFAULT 0,
    advance_balance REAL DEFAULT 0,   -- outstanding advance still owed
    active          INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS payslip (
    id              INTEGER PRIMARY KEY,
    worker_id       INTEGER NOT NULL REFERENCES worker(id) ON DELETE CASCADE,
    period          TEXT NOT NULL,      -- e.g. 'OCTOBER 2026'
    period_sort     TEXT NOT NULL,      -- e.g. '2026-10' for ordering
    pay_date        TEXT,               -- e.g. '04.11.2026'
    salary          REAL DEFAULT 0,     -- basic Gaji / Salary (base for EPF %)
    earnings_header TEXT DEFAULT 'GAJI POKOK:',
    note            TEXT DEFAULT '',
    created_at      TEXT DEFAULT (datetime('now')),
    UNIQUE(worker_id, period_sort)
);

CREATE TABLE IF NOT EXISTS earning (
    id          INTEGER PRIMARY KEY,
    payslip_id  INTEGER NOT NULL REFERENCES payslip(id) ON DELETE CASCADE,
    line_no     INTEGER DEFAULT 0,
    description TEXT NOT NULL,
    qty         REAL,                   -- nullable: used when 'qty x rate'
    rate        REAL,                   -- nullable
    amount      REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS deduction (
    id          INTEGER PRIMARY KEY,
    payslip_id  INTEGER NOT NULL REFERENCES payslip(id) ON DELETE CASCADE,
    line_no     INTEGER DEFAULT 0,
    dtype       TEXT NOT NULL,          -- EPF | SOCSO | PCB | ADVANCE | OTHER
    label       TEXT,                   -- display text / note
    rate        REAL,                   -- % of salary (EPF: 8/11/12), nullable
    amount      REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_payslip_period ON payslip(period_sort);
CREATE INDEX IF NOT EXISTS idx_earning_payslip ON earning(payslip_id);
CREATE INDEX IF NOT EXISTS idx_deduction_payslip ON deduction(payslip_id);
"""

# Default display labels for the statutory deduction types.
DTYPE_LABELS = {
    "EPF": "EPF",
    "SOCSO": "SOCSO & EIS",
    "PCB": "PCB",
    "ADVANCE": "Advance Repayment",
    "OTHER": "Other",
}
DTYPE_ORDER = {"EPF": 0, "SOCSO": 1, "PCB": 2, "ADVANCE": 3, "OTHER": 4}


def get_db(path=DEFAULT_DB):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_cursor(path=DEFAULT_DB):
    conn = get_db(path)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _add_column_if_missing(conn, table, column, decl):
    cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})")]
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")


def migrate(conn):
    """Add columns introduced after the first release (safe on old DBs)."""
    _add_column_if_missing(conn, "payslip", "salary", "REAL DEFAULT 0")
    _add_column_if_missing(conn, "deduction", "rate", "REAL")


def init_db(path=DEFAULT_DB):
    conn = get_db(path)
    try:
        conn.executescript(SCHEMA)
        migrate(conn)
        conn.commit()
    finally:
        conn.close()


def copy_master_data(source_path=DEFAULT_DB, target_path=EINVOICE_DB):
    """Copy company info and missing workers (without salary/advance data) into target DB."""
    if not db_exists(source_path):
        return 0
    added = 0
    with db_cursor(source_path) as src, db_cursor(target_path) as dst:
        dst_company = dst.execute("SELECT id FROM company ORDER BY id LIMIT 1").fetchone()
        src_company = src.execute("SELECT * FROM company ORDER BY id LIMIT 1").fetchone()
        if dst_company is None and src_company is not None:
            cur = dst.execute(
                "INSERT INTO company (name,address,tel,fax,director_name,director_title) "
                "VALUES (?,?,?,?,?,?)",
                (src_company["name"], src_company["address"], src_company["tel"],
                 src_company["fax"], src_company["director_name"], src_company["director_title"]),
            )
            dst_company_id = cur.lastrowid
        else:
            dst_company_id = dst_company["id"] if dst_company else None

        existing_names = {
            r["name"].strip().lower()
            for r in dst.execute("SELECT name FROM worker").fetchall()
            if r["name"]
        }
        for w in src.execute("SELECT * FROM worker ORDER BY sort_order, id").fetchall():
            if w["name"].strip().lower() in existing_names:
                continue
            dst.execute(
                "INSERT INTO worker (company_id,name,ic_passport,role,contract_group,"
                "sort_order,advance_balance,active) VALUES (?,?,?,?,?,?,0,?)",
                (dst_company_id, w["name"], w["ic_passport"], w["role"],
                 w["contract_group"], w["sort_order"], w["active"]),
            )
            existing_names.add(w["name"].strip().lower())
            added += 1
    return added


def init_einvoice_db(source_path=DEFAULT_DB, target_path=EINVOICE_DB):
    """Ensure the separate e-invoicing DB exists; seed company & worker list only (no salary data)."""
    fresh = not db_exists(target_path)
    init_db(target_path)
    if fresh and db_exists(source_path):
        copy_master_data(source_path, target_path)


def db_exists(path=DEFAULT_DB):
    return os.path.exists(path) and os.path.getsize(path) > 0
