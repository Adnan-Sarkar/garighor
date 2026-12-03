import { call, expect, ownerToken, sleep, urls } from './gate-client.mjs';

const stamp = Date.now().toString(36).toUpperCase().slice(-6);
const plate = `E2E-${stamp}`;
const email = `e2e-${stamp.toLowerCase()}@example.com`;
const state = {};
let failed = false;

async function step(name, run) {
  if (failed) {
    console.log(`SKIP  ${name}`);
    return;
  }
  const started = performance.now();
  try {
    await run();
    console.log(`PASS  ${name} (${Math.round(performance.now() - started)} ms)`);
  } catch (error) {
    failed = true;
    console.log(`FAIL  ${name}: ${error.message}`);
  }
}

console.log(`GariGhor end-to-end check, plate ${plate}\n`);

await step('owner signs in', async () => {
  state.token = await ownerToken();
});

await step('requests without a token are refused', async () => {
  const { status } = await call(urls.sessions, '/api/v1/sessions?status=open');
  expect(status === 401, `expected 401, got ${status}`);
});

await step('read free spaces', async () => {
  const { status, data } = await call(urls.spaces, '/api/v1/spaces', { token: state.token });
  expect(status === 200, `expected 200, got ${status}`);
  expect(data.free > 0, 'the site is full, free a space and run again');
  state.free = data.free;
});

await step('check in a car with a driver email', async () => {
  const { status, data } = await call(urls.sessions, '/api/v1/sessions/check-in', {
    method: 'POST',
    token: state.token,
    body: { plate, email },
  });
  expect(status === 201, `expected 201, got ${status} ${JSON.stringify(data)}`);
  expect(data.plate === plate, `expected plate ${plate}, got ${data.plate}`);
  state.visit = data;
});

await step('the same car cannot check in twice', async () => {
  const { status } = await call(urls.sessions, '/api/v1/sessions/check-in', {
    method: 'POST',
    token: state.token,
    body: { plate },
  });
  expect(status === 409, `expected 409, got ${status}`);
});

await step('one space is taken', async () => {
  const { data } = await call(urls.spaces, '/api/v1/spaces', { token: state.token });
  expect(data.free === state.free - 1, `expected ${state.free - 1} free, got ${data.free}`);
});

await step('check out the car and get the fee', async () => {
  const { status, data } = await call(urls.sessions, '/api/v1/sessions/check-out', {
    method: 'POST',
    token: state.token,
    body: { plate },
  });
  expect(status === 200, `expected 200, got ${status} ${JSON.stringify(data)}`);
  expect(Number.isInteger(data.fee) && data.fee >= 0, `fee is missing: ${JSON.stringify(data)}`);
  expect(typeof data.currency === 'string', 'currency is missing');
  state.checkout = data;
});

await step('the space is free again', async () => {
  const { data } = await call(urls.spaces, '/api/v1/spaces', { token: state.token });
  expect(data.free === state.free, `expected ${state.free} free, got ${data.free}`);
});

await step('billing has the invoice for this visit', async () => {
  const { status, data } = await call(urls.billing, '/api/v1/invoices?limit=500', { token: state.token });
  expect(status === 200, `expected 200, got ${status}`);
  const invoice = data.items.find((item) => item.session_id === state.visit.id);
  expect(invoice, `no invoice for visit ${state.visit.id}`);
  expect(invoice.amount === state.checkout.fee, `invoice amount ${invoice.amount} does not match fee ${state.checkout.fee}`);
});

await step('the receipt email arrives in Mailpit', async () => {
  const query = encodeURIComponent(`to:"${email}"`);
  for (let attempt = 0; attempt < 30; attempt += 1) {
    const { status, data } = await call(urls.mailpit, `/api/v1/search?query=${query}`);
    if (status === 200 && data.messages?.length) {
      const { data: message } = await call(urls.mailpit, `/api/v1/message/${data.messages[0].ID}`);
      expect(message.Text.includes(plate), 'the receipt does not mention the plate');
      return;
    }
    await sleep(1000);
  }
  throw new Error('no receipt after 30 seconds; is notifier-worker running?');
});

console.log(failed ? '\nEnd-to-end check FAILED' : '\nEnd-to-end check passed');
process.exitCode = failed ? 1 : 0;
