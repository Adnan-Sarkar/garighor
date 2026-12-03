import { fireEvent, render, screen } from '@testing-library/react';
import { expect, test } from 'vitest';
import { AreaChart, BarChart, Donut } from './charts';

const data = [
  { label: 'Mon', value: 120 },
  { label: 'Tue', value: 300 },
  { label: 'Wed', value: 0 },
];

test('bar chart shows a tooltip on hover', () => {
  const { container } = render(<BarChart data={data} label="Revenue" format={(v) => `${v} BDT`} />);
  expect(screen.getByRole('img', { name: 'Revenue' })).toBeInTheDocument();
  fireEvent.mouseEnter(container.querySelectorAll('svg g g')[1]);
  expect(screen.getByText('300 BDT')).toBeInTheDocument();
});

test('area chart draws a line and handles hover', () => {
  const { container } = render(<AreaChart data={data} label="Trend" format={(v) => `${v} BDT`} />);
  expect(container.querySelectorAll('path')).toHaveLength(2);
  fireEvent.mouseEnter(container.querySelectorAll('.chart-hit')[0]);
  expect(screen.getByText('120 BDT')).toBeInTheDocument();
});

test('donut shows the centre value and legend', () => {
  render(
    <Donut
      centerValue="4%"
      centerLabel="occupied"
      segments={[
        { label: 'Occupied', value: 2, color: '#2563eb' },
        { label: 'Free', value: 48, color: '#14b8a6' },
      ]}
    />,
  );
  expect(screen.getByRole('img', { name: 'occupied: 4%' })).toBeInTheDocument();
  expect(screen.getByText('48')).toBeInTheDocument();
});
