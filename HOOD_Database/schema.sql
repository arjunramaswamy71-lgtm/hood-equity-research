-- Robinhood research database (SQLite)
-- Every row points to the document it came from.

CREATE TABLE sources (source_id INTEGER PRIMARY KEY, name TEXT NOT NULL, url TEXT NOT NULL);

CREATE TABLE hood_monthly (
  month TEXT, metric TEXT, value REAL, source_id INTEGER REFERENCES sources,
  PRIMARY KEY (month, metric));

CREATE TABLE hood_december_partial (
  metric TEXT PRIMARY KEY, value REAL, days_covered REAL, days_in_month REAL,
  source_id INTEGER REFERENCES sources);

-- As reported: single quarters, plus full years (FY22 to FY25)
CREATE TABLE hood_filings (
  period TEXT, line TEXT, usd_m REAL, source_id INTEGER REFERENCES sources,
  PRIMARY KEY (period, line));

CREATE TABLE peer_filings (
  ticker TEXT, period TEXT, line TEXT, usd_m REAL, source_id INTEGER REFERENCES sources,
  PRIMARY KEY (ticker, period, line));

CREATE TABLE market_monthly (
  month TEXT, metric TEXT, value REAL, source_id INTEGER REFERENCES sources,
  PRIMARY KEY (month, metric));

CREATE TABLE fed_target (effective_date TEXT PRIMARY KEY, low REAL, high REAL, source_id INTEGER REFERENCES sources);

CREATE TABLE rate_sensitivity (quarter TEXT PRIMARY KEY, usd_m_per_point REAL, source_id INTEGER REFERENCES sources);

CREATE TABLE analyst_estimates (
  report_date TEXT, quarter TEXT PRIMARY KEY, revenue_actual_m REAL, revenue_estimate_m REAL,
  eps_actual REAL, eps_estimate REAL, source_id INTEGER REFERENCES sources);

CREATE TABLE hood_price_weekly (week_ending TEXT PRIMARY KEY, close REAL, source_id INTEGER REFERENCES sources);

-- Robinhood reports after the market closes, so close_before is the same day and close_after is the next trading day
CREATE TABLE results_days (
  report_date TEXT, quarter TEXT PRIMARY KEY, close_before REAL, close_after REAL, source_id INTEGER REFERENCES sources);

-- Filled by estimate.py
CREATE TABLE track_record (quarter TEXT PRIMARY KEY, actual_m REAL, my_estimate_m REAL, analyst_estimate_m REAL);

-- Companies do not report the fourth quarter on its own in a 10-K.
-- It is the full year less the first three quarters.
CREATE VIEW hood_quarters AS
  SELECT period AS quarter, line, usd_m FROM hood_filings WHERE period LIKE '_Q%'
  UNION ALL
  SELECT '4Q' || substr(y.period, 3), y.line, y.usd_m - SUM(q.usd_m)
  FROM hood_filings y
  JOIN hood_filings q ON q.line = y.line AND q.period LIKE '_Q' || substr(y.period, 3)
  WHERE y.period LIKE 'FY%'
  GROUP BY y.period, y.line
  HAVING COUNT(*) = 3;

CREATE VIEW month_quarter AS
  SELECT DISTINCT month,
         ((CAST(substr(month, 6, 2) AS INTEGER) + 2) / 3) || 'Q' || substr(month, 3, 2) AS quarter
  FROM hood_monthly;

-- Robinhood's contracts as a share of all US options cleared by OCC.
-- OCC counts a trade once. Robinhood counts its customers' side of it.
CREATE VIEW option_share AS
  SELECT h.month, h.value AS robinhood_m, m.value AS market_m, 100.0 * h.value / m.value AS share_pct
  FROM hood_monthly h JOIN market_monthly m ON m.month = h.month
  WHERE h.metric = 'option_contracts_m' AND m.metric = 'us_option_contracts_m';

CREATE VIEW margin_share AS
  SELECT h.month, h.value AS robinhood_bn, m.value AS market_bn, 100.0 * h.value / m.value AS share_pct
  FROM hood_monthly h JOIN market_monthly m ON m.month = h.month
  WHERE h.metric = 'margin_book_bn' AND m.metric = 'us_margin_debt_bn';

-- Revenue against the analyst average, and what the stock did the next day
CREATE VIEW results_reaction AS
  SELECT a.report_date, a.quarter, 100.0 * (a.revenue_actual_m / a.revenue_estimate_m - 1) AS revenue_surprise_pct,
         100.0 * (d.close_after / d.close_before - 1) AS next_day_pct
  FROM analyst_estimates a JOIN results_days d USING (quarter);
