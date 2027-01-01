-- Questions behind the report. Run one with: python ask.py 3

-- 1. What does Robinhood earn per unit traded?
WITH v AS (
  SELECT quarter,
         SUM(CASE WHEN metric = 'option_contracts_m' THEN value END) AS contracts_m,
         SUM(CASE WHEN metric = 'equity_notional_bn' THEN value END) AS equity_bn,
         SUM(CASE WHEN metric = 'crypto_notional_bn' THEN value END) AS crypto_bn
  FROM hood_monthly JOIN month_quarter USING (month) GROUP BY quarter)
SELECT v.quarter,
       ROUND(MAX(CASE WHEN line = 'options' THEN usd_m END) / contracts_m, 3) AS usd_per_option_contract,
       ROUND(MAX(CASE WHEN line = 'equities' THEN usd_m END) / equity_bn * 10, 2) AS equity_bps,
       ROUND(MAX(CASE WHEN line = 'crypto' THEN usd_m END) / crypto_bn * 10, 1) AS crypto_bps
FROM v JOIN hood_quarters q ON q.quarter = v.quarter
WHERE substr(v.quarter, 3) >= '23'
GROUP BY v.quarter ORDER BY substr(v.quarter, 3), v.quarter;

-- 2. Is Robinhood gaining share of the US options market?
SELECT quarter, ROUND(SUM(robinhood_m)) AS robinhood_m, ROUND(SUM(market_m)) AS market_m,
       ROUND(100 * SUM(robinhood_m) / SUM(market_m), 1) AS share_pct, COUNT(*) AS months
FROM option_share JOIN month_quarter USING (month)
GROUP BY quarter ORDER BY substr(quarter, 3), quarter;

-- 3. Was the November 2026 fall in margin loans only at Robinhood?
WITH m AS (
  SELECT month, 'Robinhood' AS who, value FROM hood_monthly WHERE metric = 'margin_book_bn'
  UNION ALL
  SELECT month, CASE metric WHEN 'ibkr_margin_loans_bn' THEN 'Interactive Brokers'
                            WHEN 'schwab_margin_balances_bn' THEN 'Charles Schwab'
                            ELSE 'All US brokers (FINRA)' END, value
  FROM market_monthly WHERE metric <> 'us_option_contracts_m')
SELECT who, a.value AS october_bn, b.value AS november_bn, ROUND(100 * (b.value / a.value - 1), 1) AS change_pct
FROM m a JOIN m b USING (who) WHERE a.month = '2026-10' AND b.month = '2026-11' ORDER BY change_pct;

-- 4. How big a part of US margin debt is Robinhood?
SELECT month, robinhood_bn, ROUND(market_bn) AS market_bn, ROUND(share_pct, 2) AS share_pct
FROM margin_share WHERE month IN ('2021-10', '2022-12', '2023-12', '2024-12', '2025-12', '2026-09', '2026-10', '2026-11');

-- 5. How much of the growth came from event contracts?
SELECT a.line, a.usd_m AS q3_2025, b.usd_m AS q3_2026, b.usd_m - a.usd_m AS change
FROM hood_quarters a JOIN hood_quarters b USING (line)
WHERE a.quarter = '3Q25' AND b.quarter = '3Q26' ORDER BY change DESC;

-- 6. Revenue estimate against analysts, 14 quarters
SELECT quarter, actual_m, ROUND(my_estimate_m) AS mine, ROUND(analyst_estimate_m) AS analysts,
       ROUND(100 * (my_estimate_m / actual_m - 1), 1) AS my_miss_pct,
       ROUND(100 * (analyst_estimate_m / actual_m - 1), 1) AS analyst_miss_pct,
       CASE WHEN ABS(ABS(my_estimate_m - actual_m) - ABS(analyst_estimate_m - actual_m)) < 0.5 THEN 'tie'
            WHEN ABS(my_estimate_m - actual_m) < ABS(analyst_estimate_m - actual_m) THEN 'mine' ELSE 'analysts' END AS closer
FROM track_record;

-- 7. When the estimate is more than 3% away from analysts, which side does the result land on?
SELECT CASE WHEN my_estimate_m > analyst_estimate_m THEN 'mine was higher' ELSE 'mine was lower' END AS gap,
       COUNT(*) AS quarters,
       SUM((actual_m > analyst_estimate_m) = (my_estimate_m > analyst_estimate_m)) AS landed_on_my_side
FROM track_record WHERE ABS(my_estimate_m / analyst_estimate_m - 1) > 0.03 GROUP BY gap;

-- 8. How often does revenue beat the estimate by enough to reach the analysts this time?
SELECT COUNT(*) AS quarters, SUM(actual_m / my_estimate_m - 1 > 1490.0 / 1425 - 1) AS beat_by_enough FROM track_record;

-- 9. Net deposits over the last 12 months
SELECT month, ROUND(SUM(value) OVER (ORDER BY month ROWS 11 PRECEDING), 1) AS twelve_month_bn
FROM hood_monthly WHERE metric = 'net_deposits_bn' ORDER BY month DESC LIMIT 6;

-- 10. Pre-tax margin next to Interactive Brokers and Schwab
SELECT period, MAX(CASE WHEN ticker = 'IBKR' THEN m END) AS ibkr_pct, MAX(CASE WHEN ticker = 'SCHW' THEN m END) AS schw_pct
FROM (SELECT ticker, period, ROUND(100.0 * MAX(CASE WHEN line = 'pretax_income' THEN usd_m END) / MAX(CASE WHEN line = 'revenue' THEN usd_m END), 1) AS m
      FROM peer_filings GROUP BY ticker, period)
WHERE period LIKE '_Q26' GROUP BY period;

-- 11. Where does a number come from?
SELECT h.month, h.value, s.name, s.url FROM hood_monthly h JOIN sources s USING (source_id)
WHERE h.metric = 'margin_book_bn' AND h.month = '2026-11';

-- 12. Is the average of the two estimates better than either one?
SELECT ROUND(AVG(ABS(my_estimate_m / actual_m - 1)) * 100, 1) AS my_miss_pct,
       ROUND(AVG(ABS(analyst_estimate_m / actual_m - 1)) * 100, 1) AS analyst_miss_pct,
       ROUND(AVG(ABS((my_estimate_m + analyst_estimate_m) / 2 / actual_m - 1)) * 100, 1) AS average_of_both_pct
FROM track_record;

-- 13. What does the stock do the day after results?
SELECT CASE WHEN revenue_surprise_pct > 0 THEN 'revenue beat' ELSE 'revenue missed' END AS result, COUNT(*) AS reports,
       SUM(next_day_pct > 0) AS stock_rose, SUM(next_day_pct < 0) AS stock_fell,
       ROUND(AVG(next_day_pct), 1) AS average_move_pct
FROM results_reaction GROUP BY result;
