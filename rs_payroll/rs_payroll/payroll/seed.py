"""Populate the database with the October 2026 starting data.

Idempotent-ish: run against a fresh DB. If the company already exists it is
reused; workers/payslips are inserted only when missing for the period.
"""
from .db import init_db, db_cursor, DEFAULT_DB, DTYPE_LABELS
from . import models, seed_data as S


def seed(path=DEFAULT_DB, verbose=True):
    init_db(path)
    with db_cursor(path) as conn:
        company = models.get_company(conn)
        if company is None:
            company_id = models.upsert_company(conn, S.COMPANY)
        else:
            company_id = company["id"]

        created = 0
        for w in S.WORKERS:
            existing = conn.execute(
                "SELECT id FROM worker WHERE name=? AND company_id=?",
                (w["name"], company_id),
            ).fetchone()
            if existing:
                worker_id = existing["id"]
            else:
                worker_id = models.upsert_worker(conn, {
                    "company_id": company_id,
                    "name": w["name"],
                    "ic_passport": w.get("ic", ""),
                    "role": w.get("role", ""),
                    "contract_group": w.get("group", ""),
                    "sort_order": w.get("sort", 0),
                    "advance_balance": w.get("advance_balance", 0),
                    "active": 1,
                })

            if models.get_payslip_for(conn, worker_id, S.PERIOD_SORT):
                continue

            earnings = [{"description": d, "qty": q, "rate": r, "amount": a}
                        for (d, q, r, a) in w["earnings"]]
            deductions = []
            for ded in w.get("deductions", []):
                t, lab, a = ded[0], ded[1], ded[2]
                rate = ded[3] if len(ded) > 3 else None
                deductions.append({"dtype": t, "label": lab or DTYPE_LABELS.get(t, t),
                                   "amount": a, "rate": rate})
            models.save_payslip(conn, {
                "worker_id": worker_id,
                "period": S.PERIOD,
                "period_sort": S.PERIOD_SORT,
                "pay_date": S.PAY_DATE,
                "salary": w.get("salary", 0),
                "earnings_header": w.get("header", "GAJI POKOK:"),
                "note": w.get("note", ""),
            }, earnings, deductions)
            created += 1

    if verbose:
        print(f"Seeded {created} payslips for {S.PERIOD} into {path}")
    return created


if __name__ == "__main__":
    seed()
