"""Load cleaned Yammer CSVs from data/processed/ into PostgreSQL.

Reads credentials from .env (never hardcoded!).
Usage:
    python python/load_to_postgres.py
"""

from pathlib import Path
import os
import psycopg2
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

PG_HOST = os.getenv("PGHOST", "localhost")
PG_PORT = os.getenv("PGPORT", "5432")
PG_DB = os.getenv("PGDATABASE", "saas_analytics")
PG_USER = os.getenv("PGUSER", "postgres")
PG_PASSWORD = os.getenv("PGPASSWORD")

if not PG_PASSWORD or PG_PASSWORD == "YOUR_PASSWORD":
    raise ValueError(
        "PGPASSWORD is missing or still set to placeholder in .env. "
        "Please update saas-product-analytics/.env with your real PostgreSQL password."
    )


def ensure_database_exists() -> None:
    conn = psycopg2.connect(
        host=PG_HOST, port=PG_PORT, dbname="postgres", user=PG_USER, password=PG_PASSWORD
    )
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s;", (PG_DB,))
            if cur.fetchone() is None:
                cur.execute(f'CREATE DATABASE "{PG_DB}";')
                print(f"Created database: {PG_DB}")
            else:
                print(f"Database already exists: {PG_DB}")
    finally:
        conn.close()


def copy_csv(cur, table_name: str, columns: list[str], csv_path: Path) -> int:
    col_list = ", ".join(columns)
    sql = f"COPY {table_name} ({col_list}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE, NULL '');"
    with csv_path.open("r", encoding="utf-8") as f:
        cur.copy_expert(sql, f)
    cur.execute(f"SELECT COUNT(*) FROM {table_name};")
    return cur.fetchone()[0]


def main() -> None:
    ensure_database_exists()

    schema_sql = (PROJECT_ROOT / "sql" / "01_database_setup.sql").read_text(encoding="utf-8")
    processed_dir = PROJECT_ROOT / "data" / "processed"

    conn = psycopg2.connect(
        host=PG_HOST, port=PG_PORT, dbname=PG_DB, user=PG_USER, password=PG_PASSWORD
    )
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT version();")
                print("Connected:", cur.fetchone()[0])

                # Apply schema
                cur.execute(schema_sql)
                print("Applied sql/01_database_setup.sql")

                # Bulk-load CSVs using PostgreSQL COPY (fast & type-safe)
                n_users = copy_csv(
                    cur,
                    "users",
                    ["user_id", "created_at", "company_id", "language", "activated_at", "state", "activation_minutes"],
                    processed_dir / "users_clean.csv",
                )
                n_events = copy_csv(
                    cur,
                    "events",
                    ["user_id", "occurred_at", "event_type", "event_name", "location", "device", "user_type", "device_category", "feature_group"],
                    processed_dir / "events_clean.csv",
                )
                n_emails = copy_csv(
                    cur,
                    "emails",
                    ["user_id", "occurred_at", "action", "user_type"],
                    processed_dir / "emails_clean.csv",
                )

                print(f"Loaded users:  {n_users:,} rows")
                print(f"Loaded events: {n_events:,} rows")
                print(f"Loaded emails: {n_emails:,} rows")

                assert n_users == 19066, f"Unexpected users count: {n_users}"
                assert n_events == 340825, f"Unexpected events count: {n_events}"
                assert n_emails == 90389, f"Unexpected emails count: {n_emails}"

        # Refresh planner statistics after bulk COPY
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("ANALYZE;")
        print("Ran ANALYZE. Database load complete and verified!")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
