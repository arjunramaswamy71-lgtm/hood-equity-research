"""Shows the answers to the questions in queries.sql.

python ask.py      lists the questions
python ask.py 3    answers question 3
python ask.py all  answers all of them
"""
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).parent


def questions():
    text = (HERE / "queries.sql").read_text()
    for number, title, sql in re.findall(r"^-- (\d+)\. (.+?)\n(.*?)(?=^-- \d+\.|\Z)", text, re.S | re.M):
        yield int(number), title, sql.strip()


def show(cursor):
    head = [c[0] for c in cursor.description]
    rows = [["" if v is None else str(v) for v in row] for row in cursor]
    width = [max(len(r[i]) for r in [head] + rows) for i in range(len(head))]
    for row in [head, ["-" * w for w in width]] + rows:
        print("  ".join(v.ljust(w) for v, w in zip(row, width)).rstrip())


if __name__ == "__main__":
    pick = sys.argv[1] if len(sys.argv) > 1 else None
    con = sqlite3.connect(HERE / "hood.db")
    for number, title, sql in questions():
        if pick in (None, ""):
            print(f"{number:>2}. {title}")
        elif pick == "all" or pick == str(number):
            print(f"\n{number}. {title}\n")
            show(con.execute(sql))
