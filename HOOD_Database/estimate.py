"""Estimates a quarter's revenue before Robinhood reports it, and tests the method on past quarters.

What is known at the end of a quarter: trading volumes for all three months and
balances for the first two. Everything else is carried over from the quarter before.
Past quarters only use series that Robinhood was already publishing at the time.
Run load.py first, then: python estimate.py
"""
import calendar
import datetime as dt
import sqlite3
import statistics
from pathlib import Path

con = sqlite3.connect(Path(__file__).parent / "hood.db")

MONTHLY = {}
for month, metric, value in con.execute("SELECT month, metric, value FROM hood_monthly"):
    MONTHLY.setdefault(metric, {})[month] = value
REPORTED = {}
for quarter, line, usd in con.execute("SELECT quarter, line, usd_m FROM hood_quarters"):
    REPORTED.setdefault(quarter, {})[line] = usd
FED = con.execute("SELECT effective_date, (low + high) / 2 FROM fed_target ORDER BY 1").fetchall()
SENSITIVITY = dict(con.execute("SELECT quarter, usd_m_per_point FROM rate_sensitivity"))

# 4Q25 event contracts were not reported separately. Keep the 3Q25 level for the other lines
# and treat the rest of the combined number as event contracts.
combined = con.execute("SELECT usd_m FROM hood_filings WHERE period='FY25' AND line='event_and_other_transaction'").fetchone()[0]
nine = sum(REPORTED[q]["event_contracts"] + REPORTED[q]["other_transaction"] for q in ("1Q25", "2Q25", "3Q25"))
REPORTED["4Q25"]["other_transaction"] = REPORTED["3Q25"]["other_transaction"]
REPORTED["4Q25"]["event_contracts"] = combined - nine - REPORTED["3Q25"]["other_transaction"]


# First quarter in which each monthly series was public in time to be used
FIRST_PUBLIC = {"share_lending_total_m": "1Q24", "share_lending_net_m": "1Q26", "cash_and_deposits_bn": "1Q26"}


def was_public(metric, quarter):
    order = lambda q: (q[2:], q[0])
    return order(quarter) >= order(FIRST_PUBLIC[metric])


def back(quarter, n=1):
    i = int(quarter[0]) - 1 + 4 * int(quarter[2:]) - n
    return f"{i % 4 + 1}Q{i // 4:02d}"


def months(quarter):
    first = 3 * (int(quarter[0]) - 1) + 1
    return [f"20{quarter[2:]}-{first + i:02d}" for i in range(3)]


def average_fed(quarter):
    """Average midpoint of the Fed target over every day of the quarter."""
    start = dt.date.fromisoformat(months(quarter)[0] + "-01")
    y, m = map(int, months(quarter)[2].split("-"))
    days = (dt.date(y, m, calendar.monthrange(y, m)[1]) - start).days + 1
    rates = []
    for i in range(days):
        day = (start + dt.timedelta(i)).isoformat()
        rates.append([rate for date, rate in FED if date <= day][-1])
    return sum(rates) / days


def estimate(quarter, third_month=None):
    """third_month: volumes for the last month when it is not in the database yet."""
    last, year_ago = back(quarter), back(quarter, 4)
    now, then = months(quarter), months(last)
    before_now, before_then = then[2], months(back(last))[2]
    prior = REPORTED[last]
    out = {}

    # Trading: this quarter's volume at last quarter's revenue per unit
    for line, metric in (("options", "option_contracts_m"), ("equities", "equity_notional_bn"),
                         ("crypto", "crypto_notional_bn"), ("event_contracts", "event_contracts_bn")):
        data = MONTHLY[metric]
        # Event contracts were too small to price before 3Q25
        if (prior.get(line) or 0) < 20:
            continue
        third = third_month[metric] if third_month else data[now[2]]
        out[line] = (data[now[0]] + data[now[1]] + third) * prior[line] / sum(data[m] for m in then)
    out["other_transaction"] = prior["other_transaction"]
    if "event_contracts" not in out:
        out["other_transaction"] += prior.get("event_contracts") or 0

    # Interest: average of four month-ends, like the 10-Q. The last month repeats the one before.
    def growth(metric):
        d = MONTHLY[metric]
        new = (d[before_now] + d[now[0]] + 2 * d[now[1]]) / 4
        old = [d[m] for m in [before_then] + then if m in d]
        return new / (sum(old) / len(old))

    out["margin_interest"] = prior["margin_interest"] * growth("margin_book_bn")
    out["cash_interest"] = prior["corporate_cash_interest"] + prior["segregated_cash_interest"]
    if was_public("cash_and_deposits_bn", quarter):
        out["cash_interest"] *= growth("cash_and_deposits_bn")
    out["cash_sweep"] = prior["cash_sweep"] * growth("cash_sweep_bn")

    # Share lending: the net line if it was published, else the change in the total, else no change
    net, total = MONTHLY["share_lending_net_m"], MONTHLY["share_lending_total_m"]
    if was_public("share_lending_net_m", quarter):
        out["share_lending_net"] = net[now[0]] + 2 * net[now[1]]
    else:
        out["share_lending_net"] = prior["share_lending_net"]
        if was_public("share_lending_total_m", quarter):
            out["share_lending_net"] += total[now[0]] + 2 * total[now[1]] - sum(total[m] for m in then)

    out["credit_card_net"] = 2 * prior["credit_card_net"] - REPORTED[back(last)]["credit_card_net"]
    out["credit_facility_cost"] = prior["credit_facility_cost"]
    out["other_interest"] = prior["other_interest"]
    out["fed"] = (average_fed(quarter) - average_fed(last)) * SENSITIVITY[last] / 4

    # Other revenue: last quarter, with proxy revenue swapped for the same quarter a year ago (it peaks in spring)
    if "proxy_revenue" in REPORTED[year_ago]:
        out["other_revenue"] = prior["other_revenue"] - prior["proxy_revenue"] + REPORTED[year_ago]["proxy_revenue"]
    else:
        out["other_revenue"] = prior["other_revenue"] + REPORTED[year_ago]["other_revenue"] - REPORTED[back(year_ago)]["other_revenue"]
    return out


def track_record():
    rows = []
    for quarter, actual, analysts in con.execute(
            "SELECT quarter, revenue_actual_m, revenue_estimate_m FROM analyst_estimates WHERE quarter <> '1Q23' ORDER BY report_date"):
        rows.append((quarter, actual, sum(estimate(quarter).values()), analysts))
    con.execute("DELETE FROM track_record")
    con.executemany("INSERT INTO track_record VALUES (?, ?, ?, ?)", rows)
    con.commit()
    return rows


def december():
    return {m: v / covered * full for m, v, covered, full in
            con.execute("SELECT metric, value, days_covered, days_in_month FROM hood_december_partial")}


if __name__ == "__main__":
    rows = track_record()
    print("quarter  actual  estimate   miss  analysts   miss")
    for q, actual, mine, analysts in rows:
        print(f"{q:>7} {actual:>7,.0f} {mine:>9,.0f} {mine / actual - 1:>6.1%} {analysts:>9,.0f} {analysts / actual - 1:>6.1%}")
    for name, i in (("mine", 2), ("analysts", 3)):
        miss = [r[i] / r[1] - 1 for r in rows]
        print(f"{name}: average miss {statistics.mean(map(abs, miss)):.1%}, bias {statistics.mean(miss):+.1%}, worst {max(map(abs, miss)):.1%}")

    # Two more questions: does it pick the right side of the analysts, and does averaging the two help?
    right = [(m > a) == (r > a) for _, r, m, a in rows]
    both = statistics.mean(abs((m + a) / 2 / r - 1) for _, r, m, a in rows)
    print(f"right side of the analysts: {sum(right)} of {len(rows)}")
    print(f"average of the two: average miss {both:.1%}")

    now = estimate("4Q26", december())
    print("\n4Q26 estimate")
    for line, value in now.items():
        print(f"{line:>22} {value:>7.1f}")
    print(f"{'total':>22} {sum(now.values()):>7.1f}")
