# Robinhood quarter estimate

Robinhood publishes trading volumes and customer balances every month. That is enough to estimate most of a quarter before the company reports it. This project collects the data, estimates revenue, and checks how close the same method would have been in the past.

## Result

| | My method | Analyst average |
|---|---|---|
| Average miss, 14 quarters | 4.7% | 4.8% |
| Average miss with sign | +0.7% | -2.5% |
| Worst quarter | 10.3% (4Q24) | 11.2% (1Q24) |
| Closer to the result | 6 quarters | 7 quarters (1 tie) |

About as good as the analyst average, from public data only.

Three more things the data shows:

- The average of the two estimates missed by 4.1%, better than either one.
- When my estimate was at least 3.5% above the analysts, revenue beat their average all 6 times. It has been well below them only once before (4Q24), and it was wrong. 4Q26 is the second time.
- The stock fell the day after all 5 revenue misses since 2023, by 11% on average. After 10 beats it rose 4 times.

4Q26 estimate: $1,425 million. Analysts average $1,490 million.

## Files

| File | What it does |
|---|---|
| `data/` | The numbers, one csv per table. Every row has a source id |
| `schema.sql` | Tables and views |
| `load.py` | Builds `hood.db` and runs six checks |
| `estimate.py` | Estimates a quarter and tests 14 past ones |
| `queries.sql` | Thirteen questions answered in SQL |
| `ask.py` | Runs those questions and prints the answers |
| `export.py` | Writes the tables in `output/` for the Power BI dashboard |

## Run it

Python 3.9 or later. Nothing to install.

```
python load.py
python estimate.py
python export.py
python ask.py 3
```

In VS Code, Terminal > Run Build Task does the first three in order. `python ask.py` lists the questions.

## How the estimate works

1. Trading: this quarter's volume times what Robinhood earned per contract or per dollar last quarter.
2. Interest: average of four month-end balances times last quarter's yield, plus the effect of any Fed change using the sensitivity table in the 10-Q.
3. Everything else is carried over from last quarter. Proxy revenue uses the same quarter a year ago because it peaks in spring.

## Limits

- Pricing is the weak point. When revenue per trade moves quickly, as crypto did in 4Q24 and 1Q26, the estimate misses.
- The tests know volumes for all three months. For 4Q26 the last four days of December are filled in at the same daily pace.
- Past quarters only use series Robinhood was publishing at the time. `FIRST_PUBLIC` in `estimate.py` lists when each one started.
- I added the proxy rule while building the test. Without it the average miss is 6.4%.
- Robinhood's options contracts against OCC volume is a trend, not an exact market share. OCC counts a trade once and Robinhood counts its customers' side.
- Fourteen quarters is a small sample.

## Sources

33 sources: Robinhood 10-Ks, 10-Qs and monthly workbooks, FINRA, OCC, the Federal Reserve, Interactive Brokers, Schwab, Coinbase, Benzinga and Yahoo Finance. Links are in `data/sources.csv`.
