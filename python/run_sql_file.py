"""Run a multi-statement PostgreSQL SQL file and print every query result.

Usage:
    python python/run_sql_file.py sql/02_data_exploration.sql
"""

from pathlib import Path
import os
import sys
import pandas as pd
import psycopg2
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def split_sql_statements(sql_text: str) -> list[str]:
    statements = []
    buf = []
    in_single = False
    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--") and not in_single:
            buf.append(line)
            continue
        buf.append(line)
        i = 0
        while i < len(line):
            ch = line[i]
            if ch == "'" and (i == 0 or line[i - 1] != "\\"):
                in_single = not in_single
            elif ch == ";" and not in_single:
                stmt = "\n".join(buf).strip()
                # drop trailing comment-only chunks
                code_lines = [l for l in stmt.splitlines() if l.strip() and not l.strip().startswith("--")]
                if code_lines:
                    statements.append(stmt)
                buf = []
            i += 1
    return statements


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python python/run_sql_file.py <path-to-sql-file>")

    sql_path = Path(sys.argv[1])
    if not sql_path.is_absolute():
        sql_path = PROJECT_ROOT / sql_path

    sql_text = sql_path.read_text(encoding="utf-8")
    statements = split_sql_statements(sql_text)

    conn = psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "saas_analytics"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD"),
    )
    try:
        with conn.cursor() as cur:
            for idx, stmt in enumerate(statements, start=1):
                header_lines = [l.strip() for l in stmt.splitlines() if l.strip().startswith("--")]
                title = header_lines[-1].lstrip("- ").strip() if header_lines else f"Query {idx}"
                print(f"\n=== [{idx}] {title} ===")
                cur.execute(stmt)
                if cur.description is not None:
                    cols = [desc[0] for desc in cur.description]
                    rows = cur.fetchall()
                    df = pd.DataFrame(rows, columns=cols)
                    print(df.to_string(index=False))
                else:
                    print(f"OK (rowcount={cur.rowcount})")
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
