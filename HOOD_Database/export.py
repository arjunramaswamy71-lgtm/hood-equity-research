"""Writes the tables that the Power BI dashboard reads into output/. Run load.py and estimate.py first."""
import csv
from pathlib import Path

from estimate import REPORTED, con

OUT = Path(__file__).parent / "output"

SERIES = {
    "option_contracts_m": "Options contracts (M)", "equity_notional_bn": "Equities traded ($B)",
    "crypto_notional_bn": "Crypto traded ($B)", "event_contracts_bn": "Event contracts (B)",
    "margin_book_bn": "Margin loans ($B)", "cash_sweep_bn": "Cash sweep ($B)",
    "cash_and_deposits_bn": "Cash and deposits ($B)", "net_deposits_bn": "Net deposits ($B)",
    "platform_assets_bn": "Platform assets ($B)", "funded_customers_m": "Funded customers (M)",
    "share_lending_total_m": "Share lending, total ($M)", "share_lending_net_m": "Share lending, net line ($M)",
    "trading_days": "Trading days", "us_option_contracts_m": "US options volume, OCC (M)",
    "us_margin_debt_bn": "US margin debt, FINRA ($B)", "ibkr_margin_loans_bn": "IBKR margin loans ($B)",
    "schwab_margin_balances_bn": "Schwab margin balances ($B)"}

GROUPS = {
    "Options": ["options"], "Equities": ["equities"], "Crypto": ["crypto"],
    "Event contracts and other trading": ["event_contracts", "other_transaction"],
    "Net interest": ["margin_interest", "cash_interest", "cash_sweep", "credit_card_net", "share_lending_net",
                     "credit_facility_cost", "other_interest"],
    "Gold and other": ["other_revenue"]}


def write(name, header, rows):
    rows = list(rows)
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([header] + rows)
    print(f"{len(rows):>5} output/{name}.csv")


def line(quarter, name):
    r = REPORTED[quarter]
    if name == "cash_interest":
        return r["corporate_cash_interest"] + r["segregated_cash_interest"]
    return r.get(name) or 0


def order(quarter):
    return int(quarter[2:]) * 10 + int(quarter[0])


def closer(actual, mine, analysts):
    gap = abs(mine - actual) - abs(analysts - actual)
    return "Tie" if abs(gap) < 0.5 else "Mine" if gap < 0 else "Analysts"


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    monthly = con.execute("SELECT month, metric, value, source_id FROM hood_monthly UNION ALL "
                          "SELECT month, metric, value, source_id FROM market_monthly ORDER BY 2, 1").fetchall()
    write("monthly", ["month", "series", "value", "source_id"], [(m + "-01", SERIES[k], v, s) for m, k, v, s in monthly])
    write("sources", ["source_id", "name", "url"], con.execute("SELECT source_id, name, url FROM sources"))
    write("price", ["week_ending", "close"], con.execute("SELECT week_ending, close FROM hood_price_weekly ORDER BY 1"))

    record = con.execute("SELECT quarter, actual_m, my_estimate_m, analyst_estimate_m FROM track_record").fetchall()
    assert record, "run estimate.py first"
    write("track_record", ["quarter", "sort", "reported_m", "mine_m", "analysts_m", "my_miss", "analyst_miss", "closer"],
          [(q, order(q), a, round(m, 2), e, round(m / a - 1, 6), round(e / a - 1, 6), closer(a, m, e)) for q, a, m, e in sorted(record, key=lambda r: order(r[0]))])

    write("results_days", ["quarter", "sort", "report_date", "revenue_surprise", "next_day_move", "result"],
          [(q, order(q), d, round(s / 100, 6), round(n / 100, 6), "Beat" if s > 0 else "Miss") for d, q, s, n in
           con.execute("SELECT report_date, quarter, revenue_surprise_pct, next_day_pct FROM results_reaction ORDER BY 1")])

    quarters = sorted((q for q in REPORTED if order(q) >= 231), key=order)
    rows = []
    for q in quarters:
        total = 0
        for i, (group, names) in enumerate(GROUPS.items(), 1):
            value = sum(line(q, name) for name in names)
            total += value
            rows.append((q, order(q), group, i, round(value, 2)))
        assert abs(total - REPORTED[q]["total_revenue"]) < 0.01, q
    write("revenue_by_line", ["quarter", "sort", "line", "line_sort", "usd_m"], rows)

    # Growth from 3Q25 to 3Q26. Same split as the report
    split = {"Event contracts": ["event_contracts"], "Options": ["options"],
             "Other net interest": ["margin_interest", "cash_interest", "cash_sweep", "credit_card_net",
                                    "credit_facility_cost", "other_interest"],
             "Gold and other": ["other_revenue"], "Equities and other": ["equities", "other_transaction"],
             "Share lending": ["share_lending_net"], "Crypto": ["crypto"]}
    growth = [(label, i, sum(line("3Q26", n) - line("3Q25", n) for n in names)) for i, (label, names) in enumerate(split.items(), 1)]
    assert sum(g for _, _, g in growth) == REPORTED["3Q26"]["total_revenue"] - REPORTED["3Q25"]["total_revenue"]
    write("growth_3q26", ["line", "sort", "change_m"], growth)

    firms = {"margin_book_bn": "Robinhood", "ibkr_margin_loans_bn": "Interactive Brokers",
             "schwab_margin_balances_bn": "Schwab", "us_margin_debt_bn": "All US brokers"}
    balance = {(k, m): v for m, k, v, _ in monthly}
    write("margin_november", ["firm", "sort", "october_bn", "november_bn"],
          [(firm, i, balance[k, "2026-10"], balance[k, "2026-11"]) for i, (k, firm) in enumerate(firms.items(), 1)])
