const { Pool } = require('pg');
const pino = require('pino');
const { loadConfig } = require('./config');
const { createSpaceStore } = require('./store');
const { createApp } = require('./app');

const SHUTDOWN_TIMEOUT_MS = 10000;

async function main() {
  const config = loadConfig();
  const logger = pino({
    level: config.logLevel,
    base: { service: 'spaces-api' },
    timestamp: pino.stdTimeFunctions.isoTime,
    formatters: { level: (label) => ({ level: label }) },
  });
  const pool = new Pool({ ...config.db, max: 10, connectionTimeoutMillis: 5000 });
  pool.on('error', (err) => logger.error({ err: err.message }, 'idle database client error'));

  const store = createSpaceStore(pool);
  await store.migrate(config.initialCapacity);
  const counts = await store.getCounts();
  logger.info(counts, 'site loaded');

  const state = { shuttingDown: false };
  const app = createApp({ store, jwtSecret: config.jwtSecret, logger, state });
  const server = app.listen(config.port, () => {
    logger.info({ port: config.port }, 'spaces-api started');
  });

  const shutdown = (signal) => {
    if (state.shuttingDown) {
      return;
    }
    state.shuttingDown = true;
    logger.info({ signal }, 'shutting down');

    setTimeout(() => {
      logger.error('shutdown timed out');
      process.exit(1);
    }, SHUTDOWN_TIMEOUT_MS).unref();

    server.close(async () => {
      await store.close();
      logger.info('stopped');
      process.exit(0);
    });
  };

  process.on('SIGTERM', () => shutdown('SIGTERM'));
  process.on('SIGINT', () => shutdown('SIGINT'));
}

main().catch((err) => {
  console.error(JSON.stringify({ level: 'fatal', service: 'spaces-api', msg: err.message }));
  process.exit(1);
});