const client = require('@prometheus-io/client');

function createMetrics(readCounts) {
  const registry = new client.Registry();
  registry.setDefaultLabels({ service: 'spaces-api' });
  client.collectDefaultMetrics({ register: registry });

  const requests = new client.Counter({
    name: 'http_requests_total',
    help: 'HTTP requests handled',
    labelNames: ['method', 'route', 'status'],
    registers: [registry],
  });

  const duration = new client.Histogram({
    name: 'http_request_duration_seconds',
    help: 'HTTP request duration in seconds',
    labelNames: ['method', 'route', 'status'],
    buckets: [0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5],
    registers: [registry],
  });

  new client.Gauge({
    name: 'parking_spaces_free',
    help: 'Parking spaces free right now',
    registers: [registry],
    async collect() {
      const counts = await readCounts().catch(() => null);
      if (counts) {
        this.set(counts.free);
      }
    },
  });

  new client.Gauge({
    name: 'parking_spaces_capacity',
    help: 'Total parking spaces on the site',
    registers: [registry],
    async collect() {
      const counts = await readCounts().catch(() => null);
      if (counts) {
        this.set(counts.capacity);
      }
    },
  });

  return { registry, requests, duration };
}

module.exports = { createMetrics };