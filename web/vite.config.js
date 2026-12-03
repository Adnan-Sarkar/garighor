import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

const services = {
  '/api/v1/auth': 'http://127.0.0.1:3001',
  '/api/v1/users': 'http://127.0.0.1:3001',
  '/api/v1/spaces': 'http://127.0.0.1:3002',
  '/api/v1/sessions': 'http://127.0.0.1:3003',
  '/api/v1/invoices': 'http://127.0.0.1:3004',
  '/api/v1/tariff': 'http://127.0.0.1:3004',
};

const contentSecurityPolicy = [
  "default-src 'self'",
  "script-src 'self'",
  "style-src 'self'",
  "img-src 'self' data:",
  "connect-src 'self'",
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
].join('; ');

function securityMeta() {
  return {
    name: 'security-meta',
    apply: 'build',
    transformIndexHtml() {
      return [
        {
          tag: 'meta',
          attrs: { 'http-equiv': 'Content-Security-Policy', content: contentSecurityPolicy },
          injectTo: 'head-prepend',
        },
        { tag: 'meta', attrs: { name: 'referrer', content: 'no-referrer' }, injectTo: 'head' },
      ];
    },
  };
}

export default defineConfig({
  plugins: [react(), securityMeta()],
  server: {
    port: 5173,
    proxy: services,
  },
  preview: {
    port: 4173,
    proxy: services,
  },
  build: {
    sourcemap: false,
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/setupTests.js',
  },
});
