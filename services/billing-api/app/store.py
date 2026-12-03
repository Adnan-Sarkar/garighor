from datetime import date

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .fees import Tariff, fee_for, parked_minutes

MIGRATION = """
CREATE TABLE IF NOT EXISTS tariff (
    id smallint PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    currency text NOT NULL,
    grace_minutes integer NOT NULL CHECK (grace_minutes >= 0),
    first_hour_fee integer NOT NULL CHECK (first_hour_fee >= 0),
    extra_hour_fee integer NOT NULL CHECK (extra_hour_fee >= 0),
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE IF NOT EXISTS invoices (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id bigint NOT NULL UNIQUE,
    plate text NOT NULL,
    email text,
    entered_at timestamptz NOT NULL,
    exited_at timestamptz NOT NULL,
    minutes integer NOT NULL CHECK (minutes >= 0),
    amount integer NOT NULL CHECK (amount >= 0),
    currency text NOT NULL,
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    published_at timestamptz,
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT invoices_exit_after_entry CHECK (exited_at >= entered_at)
);
CREATE INDEX IF NOT EXISTS invoices_created_at ON invoices (created_at);
CREATE INDEX IF NOT EXISTS invoices_updated_at ON invoices (updated_at);
CREATE INDEX IF NOT EXISTS invoices_unpublished ON invoices (id) WHERE email IS NOT NULL AND published_at IS NULL;
"""

SEED_TARIFF = """
INSERT INTO tariff (id, currency, grace_minutes, first_hour_fee, extra_hour_fee)
VALUES (1, %s, %s, %s, %s)
ON CONFLICT (id) DO NOTHING
"""

GET_TARIFF = "SELECT currency, grace_minutes, first_hour_fee, extra_hour_fee FROM tariff WHERE id = 1"

UPDATE_TARIFF = """
UPDATE tariff
   SET currency = %s, grace_minutes = %s, first_hour_fee = %s, extra_hour_fee = %s, updated_at = clock_timestamp()
 WHERE id = 1
RETURNING currency, grace_minutes, first_hour_fee, extra_hour_fee
"""

INSERT_INVOICE = """
INSERT INTO invoices (session_id, plate, email, entered_at, exited_at, minutes, amount, currency, created_by)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (session_id) DO NOTHING
RETURNING id, session_id, plate, email, entered_at, exited_at, minutes, amount, currency, created_at
"""

GET_BY_SESSION = """
SELECT id, session_id, plate, email, entered_at, exited_at, minutes, amount, currency, created_at
  FROM invoices
 WHERE session_id = %s
"""

LIST_FOR_DAY = """
SELECT id, session_id, plate, email, entered_at, exited_at, minutes, amount, currency, created_at
  FROM invoices
 WHERE (created_at AT TIME ZONE %(tz)s)::date = %(day)s
 ORDER BY id DESC
 LIMIT %(limit)s
"""

SUMMARY_FOR_DAY = """
SELECT count(*) AS invoices,
       coalesce(sum(amount), 0) AS revenue,
       coalesce(round(avg(minutes)), 0)::integer AS average_minutes
  FROM invoices
 WHERE (created_at AT TIME ZONE %(tz)s)::date = %(day)s
"""

REVENUE_BY_DAY = """
SELECT (created_at AT TIME ZONE %(tz)s)::date AS day,
       count(*) AS invoices,
       coalesce(sum(amount), 0) AS revenue
  FROM invoices
 WHERE created_at >= %(start)s::timestamp AT TIME ZONE %(tz)s
   AND created_at < (%(end)s::date + 1)::timestamp AT TIME ZONE %(tz)s
 GROUP BY day
 ORDER BY day
"""

PENDING_EVENTS = """
SELECT id, session_id, plate, email, entered_at, exited_at, minutes, amount, currency
  FROM invoices
 WHERE email IS NOT NULL AND published_at IS NULL
 ORDER BY id
 LIMIT %s
"""

COUNT_PENDING = "SELECT count(*) AS pending FROM invoices WHERE email IS NOT NULL AND published_at IS NULL"

MARK_PUBLISHED = """
UPDATE invoices
   SET published_at = clock_timestamp(), updated_at = clock_timestamp()
 WHERE id = ANY(%s)
"""


class Store:
    def __init__(self, database_url: str):
        self.pool = ConnectionPool(
            database_url,
            min_size=1,
            max_size=10,
            open=False,
            timeout=5,
            kwargs={"row_factory": dict_row, "connect_timeout": 5},
        )

    def open(self) -> None:
        self.pool.open(wait=True, timeout=30)

    def close(self) -> None:
        self.pool.close(timeout=5)

    def migrate(self, seed: Tariff, timezone: str) -> None:
        with self.pool.connection() as conn, conn.transaction():
            conn.execute("SELECT pg_advisory_xact_lock(hashtext('billing-api-migrate'))")
            conn.execute(MIGRATION)
            conn.execute(SEED_TARIFF, (seed.currency, seed.grace_minutes, seed.first_hour_fee, seed.extra_hour_fee))
            conn.execute("SELECT now() AT TIME ZONE %s", (timezone,))

    def ping(self) -> None:
        with self.pool.connection(timeout=2) as conn:
            conn.execute("SELECT 1")

    def tariff(self) -> Tariff:
        with self.pool.connection() as conn:
            return Tariff(**conn.execute(GET_TARIFF).fetchone())

    def set_tariff(self, tariff: Tariff) -> Tariff:
        with self.pool.connection() as conn:
            row = conn.execute(
                UPDATE_TARIFF,
                (tariff.currency, tariff.grace_minutes, tariff.first_hour_fee, tariff.extra_hour_fee),
            ).fetchone()
            return Tariff(**row)

    def create_invoice(self, visit: dict, username: str) -> tuple[dict, bool]:
        with self.pool.connection() as conn, conn.transaction():
            tariff = Tariff(**conn.execute(GET_TARIFF).fetchone())
            minutes = parked_minutes(visit["entered_at"], visit["exited_at"])
            amount = fee_for(minutes, tariff)
            row = conn.execute(
                INSERT_INVOICE,
                (
                    visit["session_id"],
                    visit["plate"],
                    visit["email"],
                    visit["entered_at"],
                    visit["exited_at"],
                    minutes,
                    amount,
                    tariff.currency,
                    username,
                ),
            ).fetchone()
            if row is not None:
                return row, True
            return conn.execute(GET_BY_SESSION, (visit["session_id"],)).fetchone(), False

    def today(self, timezone: str) -> date:
        with self.pool.connection() as conn:
            return conn.execute("SELECT (now() AT TIME ZONE %s)::date AS today", (timezone,)).fetchone()["today"]

    def list_for_day(self, day: date, timezone: str, limit: int) -> list[dict]:
        with self.pool.connection() as conn:
            return conn.execute(LIST_FOR_DAY, {"tz": timezone, "day": day, "limit": limit}).fetchall()

    def summary_for_day(self, day: date, timezone: str) -> dict:
        with self.pool.connection() as conn:
            return conn.execute(SUMMARY_FOR_DAY, {"tz": timezone, "day": day}).fetchone()

    def revenue_by_day(self, start: date, end: date, timezone: str) -> list[dict]:
        with self.pool.connection() as conn:
            return conn.execute(REVENUE_BY_DAY, {"tz": timezone, "start": start, "end": end}).fetchall()

    def pending_events(self, limit: int = 100) -> list[dict]:
        with self.pool.connection() as conn:
            return conn.execute(PENDING_EVENTS, (limit,)).fetchall()

    def count_pending(self) -> int:
        with self.pool.connection() as conn:
            return conn.execute(COUNT_PENDING).fetchone()["pending"]

    def mark_published(self, invoice_ids: list[int]) -> None:
        with self.pool.connection() as conn:
            conn.execute(MARK_PUBLISHED, (invoice_ids,))
