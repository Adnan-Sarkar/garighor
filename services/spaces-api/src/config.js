const MAX_CAPACITY = 10000;

function required(name) {
  const value = process.env[name];
  if (!value) {
    throw new Error(`Missing required environment variable ${name}`);
  }
  return value;
}

function loadConfig() {
  const jwtSecret = required('JWT_SECRET');
  if (jwtSecret.length < 32) {
    throw new Error('JWT_SECRET must be at least 32 characters');
  }

  const initialCapacity = Number(process.env.SITE_CAPACITY || 50);
  if (!Number.isInteger(initialCapacity) || initialCapacity < 1 || initialCapacity > MAX_CAPACITY) {
    throw new Error(`SITE_CAPACITY must be a whole number from 1 to ${MAX_CAPACITY}`);
  }

  return {
    port: Number(process.env.PORT) || 3002,
    db: {
      host: process.env.DB_HOST || 'localhost',
      port: Number(process.env.DB_PORT) || 5432,
      database: process.env.DB_NAME || 'spaces_db',
      user: process.env.DB_USER || 'spaces_app',
      password: required('SPACES_DB_PASSWORD'),
    },
    jwtSecret,
    initialCapacity,
    logLevel: process.env.LOG_LEVEL || 'info',
  };
}

module.exports = { loadConfig, MAX_CAPACITY };