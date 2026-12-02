const MIGRATION_LOCK_ID = 659103;

const SCHEMA = `
  CREATE TABLE IF NOT EXISTS site (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    capacity INTEGER NOT NULL CHECK (capacity >= 0),
    free INTEGER NOT NULL CHECK (free >= 0 AND free <= capacity),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
  )
`;

function createSpaceStore(pool) {
  async function one(sql, params) {
    const { rows } = await pool.query(sql, params);
    return rows[0] || null;
  }

  return {
    async migrate(initialCapacity) {
      const client = await pool.connect();
      try {
        await client.query('BEGIN');
        await client.query('SELECT pg_advisory_xact_lock($1)', [MIGRATION_LOCK_ID]);
        await client.query(SCHEMA);
        await client.query(
          'INSERT INTO site (id, capacity, free) VALUES (1, $1, $1) ON CONFLICT (id) DO NOTHING',
          [initialCapacity],
        );
        await client.query('COMMIT');
      } catch (err) {
        await client.query('ROLLBACK');
        throw err;
      } finally {
        client.release();
      }
    },

    async ping() {
      await pool.query('SELECT 1');
    },

    async getCounts() {
      return one('SELECT capacity, free FROM site WHERE id = 1');
    },

    async take() {
      return one(
        `UPDATE site SET free = free - 1, updated_at = now()
         WHERE id = 1 AND free > 0
         RETURNING capacity, free`,
      );
    },

    async release() {
      return one(
        `UPDATE site SET free = free + 1, updated_at = now()
         WHERE id = 1 AND free < capacity
         RETURNING capacity, free`,
      );
    },

    async setCapacity(capacity) {
      return one(
        `UPDATE site SET free = $1 - (capacity - free), capacity = $1, updated_at = now()
         WHERE id = 1 AND capacity - free <= $1
         RETURNING capacity, free`,
        [capacity],
      );
    },

    async close() {
      await pool.end();
    },
  };
}

module.exports = { createSpaceStore };