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

  const ownerPassword = required('OWNER_PASSWORD');
  if (ownerPassword.length < 8) {
    throw new Error('OWNER_PASSWORD must be at least 8 characters');
  }

  return {
    port: Number(process.env.PORT) || 3001,
    db: {
      host: process.env.DB_HOST || 'localhost',
      port: Number(process.env.DB_PORT) || 5432,
      database: process.env.DB_NAME || 'users_db',
      user: process.env.DB_USER || 'users_app',
      password: required('USERS_DB_PASSWORD'),
    },
    jwtSecret,
    ownerUsername: required('OWNER_USERNAME'),
    ownerPassword,
    logLevel: process.env.LOG_LEVEL || 'info',
  };
}

module.exports = { loadConfig };