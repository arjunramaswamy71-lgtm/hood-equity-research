# Robinhood (HOOD) equity research

**Hold. 12-month target $64, against a price of $69.96 on December 31, 2026.**

Robinhood publishes its trading volumes and customer balances every month. That is enough to rebuild most of a quarter before the company reports it. I did that for the fourth quarter of 2026, checked how the same method would have done on 14 past quarters, and used it in a full valuation.

[Read the report (11 pages)](HOOD_Research_Report.pdf) · [One-page version](HOOD_One_Page_Pitch.pdf) · [Excel model](HOOD_Research.xlsx)

![Summary page of the dashboard](images/call.png)

## What I found

- **The fourth quarter looks light.** I get revenue of $1,425 million and EPS of $0.48. Analysts average $1,490 million and $0.56. Margin loans fell 15% in November and share lending has faded.
- **Growth is narrow.** Event contracts, mostly on sports, were $146 million of the $150 million of revenue growth in the third quarter. Robinhood has already stopped new sports contracts in Nevada, Michigan and Ohio.
- **The November drop was mostly the market.** Interactive Brokers lost 14% of its margin loans and Schwab 9%. All US brokers together lost 6%.
- **The stock costs about the same as Interactive Brokers on 2027 earnings**, and Interactive Brokers has better margins.

The best argument against me: without event contracts and crypto, third quarter revenue still grew about 16%.

## Does the method work?

I ran the same rules on 14 past quarters, using only what Robinhood had published at the time.

| | My method | Analyst average |
|---|---|---|
| Average revenue miss | 4.7% | 4.8% |
| Worst quarter | 10.3% | 11.2% |
| Closer to the result | 6 quarters | 7 quarters (1 tie) |

So it is about as good as the analyst average, not better. Three more tests say how much to trust it:

- **Direction.** When my estimate was at least 3.5% above the analysts, revenue beat their average all 6 times. It has been well below them only once before, in 4Q24, and it was wrong. This quarter is the second time.
- **Both together.** The average of my estimate and theirs missed by 4.1%, better than either one. For this quarter that is $1,457 million.
- **The stock.** It fell the day after all 5 revenue misses since 2023, by 11% on average. After 10 beats it rose 4 times and fell 6.

![Track record](images/track-record.png)

## What is in here

| File | What it is |
|---|---|
| `HOOD_Research_Report.pdf` | The full report |
| `HOOD_One_Page_Pitch.pdf` | The short version |
| `HOOD_Research.xlsx` | The model: five years of financials, fourth quarter estimate, forecast, comparable companies, DCF and checks |
| `HOOD_Dashboard.pbix` | Power BI dashboard, seven pages |
| `HOOD_Database/` | About 1,500 numbers, each tied to its source, with the SQL and Python behind the estimate |

The pieces connect. The database feeds the estimate, and the Excel model and the database feed the dashboard.

![Next-day move after each report](images/results-day.png)

![Fourth quarter estimate](images/fourth-quarter.png)

![Revenue growth by line](images/growth.png)

## Run it

Python 3.9 or later. Nothing to install.

```
cd HOOD_Database
python load.py
python estimate.py
python export.py
python ask.py
```

`ask.py` lists thirteen questions answered in SQL. `python ask.py 3` shows whether the margin loan drop was only at Robinhood.

To refresh the dashboard, open it in Power BI Desktop, go to Transform data, and set the `Folder` parameter to the folder where you saved these files. Keep the backslash at the end.

## Limits

- Revenue per trade is the weak point. I hold it at the third quarter level, and my biggest past misses came from pricing that moved quickly.
- The last four days of December are filled in at the pace of the first 27.
- Fourteen quarters is a small sample, and I added one rule while building the test. Without it the average miss is 6.4%.
- The multiple is a judgment. At 27 times earnings instead of 23.7, the target would be $71.

Fourth quarter results are due around February 9, 2027. I will compare them with the estimate here.

## Sources

Robinhood, Interactive Brokers, Schwab and Coinbase filings, Robinhood monthly data, FINRA, OCC, the Federal Reserve, Benzinga and Yahoo Finance. Every link is in `HOOD_Database/data/sources.csv`. Market data belongs to its providers.

Arjun Ramaswamy, Virginia Tech
