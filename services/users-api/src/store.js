const MIGRATION_LOCK_ID = 659102;

const SCHEMA = `
  CREATE TABLE IF NOT EXISTS users (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('owner', 'caretaker')),
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
  )
`;

const PUBLIC_COLUMNS = 'id, username, role, active, created_at';

function createUserStore(pool) {
  return {
    async migrate() {
      const client = await pool.connect();
      try {
        await client.query('BEGIN');
        await client.query('SELECT pg_advisory_xact_lock($1)', [MIGRATION_LOCK_ID]);
        await client.query(SCHEMA);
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

    async findByUsername(username) {
      const { rows } = await pool.query(
        `SELECT ${PUBLIC_COLUMNS}, password_hash FROM users WHERE username = $1`,
        [username],
      );
      return rows[0] || null;
    },

    async create({ username, passwordHash, role }) {
      const { rows } = await pool.query(
        `INSERT INTO users (username, password_hash, role) VALUES ($1, $2, $3)
         ON CONFLICT (username) DO NOTHING
         RETURNING ${PUBLIC_COLUMNS}`,
        [username, passwordHash, role],
      );
      return rows[0] || null;
    },

    async listCaretakers() {
      const { rows } = await pool.query(
        `SELECT ${PUBLIC_COLUMNS} FROM users WHERE role = 'caretaker' ORDER BY id`,
      );
      return rows;
    },

    async deactivateCaretaker(id) {
      const { rows } = await pool.query(
        `UPDATE users SET active = FALSE WHERE id = $1 AND role = 'caretaker'
         RETURNING ${PUBLIC_COLUMNS}`,
        [id],
      );
      return rows[0] || null;
    },

    async close() {
      await pool.end();
    },
  };
}

module.exports = { createUserStore };