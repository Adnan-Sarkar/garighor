const express = require('express');
const { requireRole } = require('./tokens');
const { createMetrics } = require('./metrics');
const { MAX_CAPACITY } = require('./config');

function view({ capacity, free }) {
  return { capacity, free, occupied: capacity - free };
}

function createApp({ store, jwtSecret, logger, state = { shuttingDown: false } }) {
  const app = express();
  const metrics = createMetrics(() => store.getCounts());
  const ownerOnly = requireRole(jwtSecret, 'owner');
  const anyStaff = requireRole(jwtSecret, 'owner', 'caretaker');

  app.disable('x-powered-by');
  app.use(express.json({ limit: '10kb' }));

  app.use((req, res, next) => {
    const end = metrics.duration.startTimer();
    res.on('finish', () => {
      const route = req.route ? `${req.baseUrl}${req.route.path}` : 'unmatched';
      const labels = { method: req.method, route, status: res.statusCode };
      end(labels);
      metrics.requests.inc(labels);
      if (route !== '/metrics' && route !== '/health' && route !== '/ready') {
        logger.info({ method: req.method, route, status: res.statusCode }, 'request');
      }
    });
    next();
  });

  app.get('/health', (req, res) => {
    res.json({ status: 'ok', service: 'spaces-api' });
  });

  app.get('/ready', async (req, res) => {
    if (state.shuttingDown) {
      return res.status(503).json({ status: 'shutting down' });
    }
    try {
      await store.ping();
      return res.json({ status: 'ready' });
    } catch (err) {
      logger.warn({ err: err.message }, 'database not ready');
      return res.status(503).json({ status: 'database unavailable' });
    }
  });

  app.get('/metrics', async (req, res) => {
    res.set('Content-Type', metrics.registry.contentType);
    res.send(await metrics.registry.metrics());
  });

  app.get('/api/v1/spaces', anyStaff, async (req, res) => {
    res.json(view(await store.getCounts()));
  });

  app.post('/api/v1/spaces/take', anyStaff, async (req, res) => {
    const counts = await store.take();
    if (!counts) {
      return res.status(409).json({ error: 'no free space' });
    }
    return res.json(view(counts));
  });

  app.post('/api/v1/spaces/release', anyStaff, async (req, res) => {
    const counts = await store.release();
    if (!counts) {
      return res.status(409).json({ error: 'all spaces are already free' });
    }
    return res.json(view(counts));
  });

  app.put('/api/v1/spaces/capacity', ownerOnly, async (req, res) => {
    const capacity = req.body && req.body.capacity;
    if (!Number.isInteger(capacity) || capacity < 1 || capacity > MAX_CAPACITY) {
      return res.status(400).json({ error: `capacity must be a whole number from 1 to ${MAX_CAPACITY}` });
    }

    const counts = await store.setCapacity(capacity);
    if (!counts) {
      return res.status(409).json({ error: 'capacity is lower than the cars parked now' });
    }

    logger.info({ capacity, by: req.user.id }, 'capacity changed');
    return res.json(view(counts));
  });

  app.use((req, res) => {
    res.status(404).json({ error: 'not found' });
  });

  app.use((err, req, res, next) => {
    if (err.type === 'entity.parse.failed') {
      return res.status(400).json({ error: 'invalid JSON body' });
    }
    if (err.type === 'entity.too.large') {
      return res.status(413).json({ error: 'request body too large' });
    }
    logger.error({ err: err.message }, 'unhandled error');
    return res.status(500).json({ error: 'internal error' });
  });

  return app;
}

module.exports = { createApp };