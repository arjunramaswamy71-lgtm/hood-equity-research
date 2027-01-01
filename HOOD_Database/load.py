"""Builds hood.db from the csv files in data/ and checks it. Run: python load.py"""
import csv
import os
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent
DB = HERE / "hood.db"
TABLES = ["sources", "hood_monthly", "hood_december_partial", "hood_filings", "peer_filings", "market_monthly",
          "fed_target", "rate_sensitivity", "analyst_estimates", "hood_price_weekly", "results_days"]


def load():
    if DB.exists():
        os.remove(DB)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((HERE / "schema.sql").read_text())
    for table in TABLES:
        with open(HERE / "data" / f"{table}.csv", newline="") as f:
            rows = list(csv.reader(f))
        cols = rows[0]
        con.executemany(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", rows[1:])
    con.commit()
    return con


def check(con):
    """Each check returns rows only when something is wrong."""
    lines = "('options','crypto','equities','event_contracts','other_transaction','event_and_other_transaction'," \
            "'margin_interest','corporate_cash_interest','segregated_cash_interest','cash_sweep','share_lending_net'," \
            "'credit_card_net','credit_facility_cost','other_interest','other_revenue')"
    checks = {
        "revenue lines add up to total revenue": f"""
            SELECT period, SUM(CASE WHEN line IN {lines} THEN usd_m END) - SUM(CASE WHEN line = 'total_revenue' THEN usd_m END) AS gap
            FROM hood_filings GROUP BY period HAVING ABS(gap) > 0.01""",
        "analyst table has the same revenue as the filings": """
            SELECT a.quarter, a.revenue_actual_m, q.usd_m FROM analyst_estimates a
            JOIN hood_quarters q ON q.quarter = a.quarter AND q.line = 'total_revenue'
            WHERE ABS(a.revenue_actual_m - q.usd_m) > 0.5""",
        "options volume matches OCC's annual totals": """
            SELECT substr(month, 1, 4) AS y, SUM(value) FROM market_monthly WHERE metric = 'us_option_contracts_m' AND month < '2026'
            GROUP BY y HAVING ABS(SUM(value) - CASE y WHEN '2023' THEN 11051.951 WHEN '2024' THEN 12224.228 ELSE 15207.164 END) > 0.01""",
        "no month is missing": """
            SELECT metric, COUNT(*) FROM hood_monthly WHERE metric IN ('option_contracts_m', 'margin_book_bn')
            GROUP BY metric HAVING COUNT(*) <> 71""",
        "every report has the prices around it": """
            SELECT a.quarter FROM analyst_estimates a LEFT JOIN results_days d USING (quarter, report_date) WHERE d.close_after IS NULL""",
        "every number has a source": " UNION ALL ".join(
            f"SELECT '{t}', rowid FROM {t} WHERE source_id IS NULL" for t in TABLES[1:]),
    }
    ok = True
    for name, sql in checks.items():
        bad = con.execute(sql).fetchall()
        ok &= not bad
        print("ok  " if not bad else "FAIL", name, bad or "")
    return ok


if __name__ == "__main__":
    con = load()
    for t in TABLES:
        print(f"{con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>5} {t}")
    assert check(con), "fix the data before using it"
