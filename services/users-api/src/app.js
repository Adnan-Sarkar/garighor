const express = require('express');
const { hashPassword, verifyPassword } = require('./passwords');
const { signToken, requireRole } = require('./tokens');
const { createMetrics } = require('./metrics');

const USERNAME_PATTERN = /^[a-z0-9._-]{3,32}$/;
const MIN_PASSWORD = 8;
const MAX_PASSWORD = 128;

function validCredentials(body) {
  const { username, password } = body || {};
  return (
    typeof username === 'string' &&
    typeof password === 'string' &&
    USERNAME_PATTERN.test(username) &&
    password.length >= MIN_PASSWORD &&
    password.length <= MAX_PASSWORD
  );
}

function createApp({ store, jwtSecret, logger, state = { shuttingDown: false } }) {
  const app = express();
  const metrics = createMetrics();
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
    res.json({ status: 'ok', service: 'users-api' });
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

  app.post('/api/v1/auth/login', async (req, res) => {
    const { username, password } = req.body || {};
    if (typeof username !== 'string' || typeof password !== 'string') {
      return res.status(400).json({ error: 'username and password are required' });
    }

    const user = await store.findByUsername(username);
    const passwordOk = user
      ? await verifyPassword(password, user.password_hash)
      : await hashPassword(password).then(() => false);
    if (!user || !passwordOk || !user.active) {
      logger.info({ username }, 'login failed');
      return res.status(401).json({ error: 'invalid username or password' });
    }

    return res.json({
      token: signToken(user, jwtSecret),
      user: { id: user.id, username: user.username, role: user.role },
    });
  });

  app.get('/api/v1/users/me', anyStaff, (req, res) => {
    res.json(req.user);
  });

  app.get('/api/v1/users', ownerOnly, async (req, res) => {
    res.json(await store.listCaretakers());
  });

  app.post('/api/v1/users', ownerOnly, async (req, res) => {
    if (!validCredentials(req.body)) {
      return res.status(400).json({
        error: 'username must be 3-32 of a-z 0-9 . _ - and password 8-128 characters',
      });
    }

    const passwordHash = await hashPassword(req.body.password);
    const user = await store.create({
      username: req.body.username,
      passwordHash,
      role: 'caretaker',
    });
    if (!user) {
      return res.status(409).json({ error: 'username already exists' });
    }

    logger.info({ userId: user.id, by: req.user.id }, 'caretaker created');
    return res.status(201).json(user);
  });

  app.post('/api/v1/users/:id/deactivate', ownerOnly, async (req, res) => {
    const id = Number(req.params.id);
    if (!Number.isInteger(id) || id <= 0) {
      return res.status(400).json({ error: 'invalid user id' });
    }

    const user = await store.deactivateCaretaker(id);
    if (!user) {
      return res.status(404).json({ error: 'caretaker not found' });
    }

    logger.info({ userId: user.id, by: req.user.id }, 'caretaker deactivated');
    return res.json(user);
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

async function ensureOwner(store, { ownerUsername, ownerPassword }) {
  const existing = await store.findByUsername(ownerUsername);
  if (existing) {
    return false;
  }
  const passwordHash = await hashPassword(ownerPassword);
  const created = await store.create({ username: ownerUsername, passwordHash, role: 'owner' });
  return Boolean(created);
}

module.exports = { createApp, ensureOwner };