from contextlib import contextmanager

from psycopg import errors
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

MIGRATION = """
CREATE TABLE IF NOT EXISTS visits (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    plate text NOT NULL,
    email text,
    entered_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    exited_at timestamptz,
    fee integer,
    invoice_id text,
    checked_in_by text NOT NULL,
    checked_out_by text,
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT visits_exit_after_entry CHECK (exited_at IS NULL OR exited_at >= entered_at)
);
CREATE UNIQUE INDEX IF NOT EXISTS visits_one_open_per_plate ON visits (plate) WHERE exited_at IS NULL;
CREATE INDEX IF NOT EXISTS visits_updated_at ON visits (updated_at);
CREATE INDEX IF NOT EXISTS visits_entered_at ON visits (entered_at);
"""

FIND_OPEN = """
SELECT id, plate, email, entered_at, exited_at, fee, invoice_id, checked_in_by, checked_out_by
  FROM visits
 WHERE plate = %s AND exited_at IS NULL
"""

INSERT_VISIT = """
INSERT INTO visits (plate, email, checked_in_by)
VALUES (%s, %s, %s)
RETURNING id, plate, email, entered_at, exited_at, fee, invoice_id, checked_in_by, checked_out_by
"""

LOCK_OPEN = """
SELECT id, plate, email, entered_at, exited_at, fee, invoice_id, checked_in_by, checked_out_by,
       clock_timestamp() AS now
  FROM visits
 WHERE plate = %s AND exited_at IS NULL
   FOR UPDATE
"""

FINISH_VISIT = """
UPDATE visits
   SET exited_at = %s, fee = %s, invoice_id = %s, checked_out_by = %s, updated_at = clock_timestamp()
 WHERE id = %s
RETURNING id, plate, email, entered_at, exited_at, fee, invoice_id, checked_in_by, checked_out_by
"""

GET_VISIT = """
SELECT id, plate, email, entered_at, exited_at, fee, invoice_id, checked_in_by, checked_out_by
  FROM visits
 WHERE id = %s
"""

LIST_VISITS = """
SELECT id, plate, email, entered_at, exited_at, fee, invoice_id, checked_in_by, checked_out_by
  FROM visits
 WHERE (%(status)s = 'all')
    OR (%(status)s = 'open' AND exited_at IS NULL)
    OR (%(status)s = 'closed' AND exited_at IS NOT NULL)
 ORDER BY id DESC
 LIMIT %(limit)s
"""


class DuplicatePlate(Exception):
    pass


class Checkout:
    def __init__(self, conn, visit, now):
        self.conn = conn
        self.visit = visit
        self.now = now

    def finish(self, fee: int, invoice_id: str, username: str) -> dict:
        return self.conn.execute(FINISH_VISIT, (self.now, fee, invoice_id, username, self.visit["id"])).fetchone()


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

    def migrate(self) -> None:
        with self.pool.connection() as conn, conn.transaction():
            conn.execute("SELECT pg_advisory_xact_lock(hashtext('sessions-api-migrate'))")
            conn.execute(MIGRATION)

    def ping(self) -> None:
        with self.pool.connection(timeout=2) as conn:
            conn.execute("SELECT 1")

    def find_open(self, plate: str) -> dict | None:
        with self.pool.connection() as conn:
            return conn.execute(FIND_OPEN, (plate,)).fetchone()

    def create_visit(self, plate: str, email: str | None, username: str) -> dict:
        try:
            with self.pool.connection() as conn:
                return conn.execute(INSERT_VISIT, (plate, email, username)).fetchone()
        except errors.UniqueViolation:
            raise DuplicatePlate(plate) from None

    @contextmanager
    def checkout(self, plate: str):
        with self.pool.connection() as conn, conn.transaction():
            row = conn.execute(LOCK_OPEN, (plate,)).fetchone()
            if row is None:
                yield None
                return
            now = row.pop("now")
            yield Checkout(conn, row, now)

    def get(self, visit_id: int) -> dict | None:
        with self.pool.connection() as conn:
            return conn.execute(GET_VISIT, (visit_id,)).fetchone()

    def list(self, status: str, limit: int) -> list[dict]:
        with self.pool.connection() as conn:
            return conn.execute(LIST_VISITS, {"status": status, "limit": limit}).fetchall()
