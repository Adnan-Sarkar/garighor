import { call, expect, ownerToken, urls } from './gate-client.mjs';

const cars = Number.parseInt(process.argv[2] ?? '20', 10);
if (!Number.isInteger(cars) || cars < 1 || cars > 500) {
  console.error('Usage: node scripts/simulate.mjs [cars from 1 to 500]');
  process.exit(2);
}

const run = Date.now().toString(36).toUpperCase().slice(-4);
const plates = Array.from({ length: cars }, (_, i) => `SIM-${run}-${i + 1}`);
const racePlate = `SIM-${run}-RACE`;
const racers = 10;

function percentile(values, p) {
  const sorted = [...values].sort((a, b) => a - b);
  return Math.round(sorted[Math.min(sorted.length - 1, Math.floor((p / 100) * sorted.length))]);
}

function report(label, results) {
  const times = results.map((r) => r.ms);
  console.log(`  ${label}: p50 ${percentile(times, 50)} ms, p95 ${percentile(times, 95)} ms, max ${percentile(times, 100)} ms`);
}

const count = (results, status) => results.filter((r) => r.status === status).length;

async function free(token) {
  const { status, data } = await call(urls.spaces, '/api/v1/spaces', { token });
  expect(status === 200, `could not read spaces (HTTP ${status})`);
  return data.free;
}

try {
  const token = await ownerToken();
  const before = await free(token);
  expect(before >= cars + 1, `only ${before} spaces are free; run with fewer cars`);
  console.log(`Gate simulator: ${cars} cars at once, plus ${racers} gates racing on one plate`);
  console.log(`Free spaces before: ${before}\n`);

  const checkIn = (plate) =>
    call(urls.sessions, '/api/v1/sessions/check-in', { method: 'POST', token, body: { plate } });
  const checkOut = (plate) =>
    call(urls.sessions, '/api/v1/sessions/check-out', { method: 'POST', token, body: { plate } });

  const arrivals = await Promise.all(plates.map(checkIn));
  console.log(`Rush check-in: ${count(arrivals, 201)} of ${cars} cars in`);
  expect(count(arrivals, 201) === cars, `unexpected answers: ${arrivals.map((r) => r.status).join(', ')}`);

  const race = await Promise.all(Array.from({ length: racers }, () => checkIn(racePlate)));
  console.log(`Same plate from ${racers} gates: ${count(race, 201)} accepted, ${count(race, 409)} refused as already inside`);
  expect(count(race, 201) === 1 && count(race, 409) === racers - 1, 'the same car was let in more than once');

  const during = await free(token);
  console.log(`Free spaces while parked: ${during} (expected ${before - cars - 1})`);
  expect(during === before - cars - 1, 'free spaces do not match the cars inside');

  const departures = await Promise.all([...plates, racePlate].map(checkOut));
  console.log(`Rush check-out: ${count(departures, 200)} of ${cars + 1} cars out`);
  expect(count(departures, 200) === cars + 1, `unexpected answers: ${departures.map((r) => r.status).join(', ')}`);

  const after = await free(token);
  console.log(`Free spaces after: ${after} (expected ${before})\n`);
  expect(after === before, 'free spaces did not return to the starting value');

  console.log('Response times');
  report('check-in ', arrivals);
  report('check-out', departures);
  console.log('\nSimulation passed');
} catch (error) {
  console.log(`\nSimulation FAILED: ${error.message}`);
  process.exitCode = 1;
}
