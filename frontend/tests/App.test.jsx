import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../src/App.jsx';

const ok = (body) => Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));

function mockBackend(predict) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation((url) => {
    if (url.endsWith('/health')) return ok({ status: 'ok' });
    if (url.endsWith('/model-info')) return ok({ model_name: 'used-car-price-model', model_version: '1' });
    return predict();
  });
}

async function openForm(user) {
  render(<App />);
  await user.click(screen.getAllByRole('button', { name: 'Estimate a price' })[0]);
}

describe('App', () => {
  it('shows the project name and a start button', async () => {
    mockBackend(() => ok({}));
    render(<App />);
    expect(screen.getByRole('link', { name: /Used Car Price Prediction/ })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(/used car/i);
    expect(await screen.findByText('Pricing service ready')).toBeInTheDocument();
  });

  it('shows all 16 fields', async () => {
    mockBackend(() => ok({}));
    const user = userEvent.setup();
    await openForm(user);
    for (const label of ['Manufacturer', '^Model$', 'Production year', 'Engine volume', 'Cylinders', 'Airbags', 'Mileage', 'Levy']) {
      expect(screen.getByLabelText(new RegExp(label))).toBeInTheDocument();
    }
    for (const label of ['Body category', 'Colour', 'Fuel type', 'Gearbox', 'Doors']) {
      expect(screen.getByLabelText(label)).toBeInTheDocument();
    }
    for (const group of ['Drive wheels', 'Steering side', 'Leather interior']) {
      expect(screen.getByRole('group', { name: group })).toBeInTheDocument();
    }
  });

  it('blocks submission of an invalid form', async () => {
    const fetchSpy = mockBackend(() => ok({}));
    const user = userEvent.setup();
    await openForm(user);
    await user.click(screen.getAllByRole('button', { name: 'Estimate price' })[0]);
    expect(await screen.findByRole('alert')).toHaveTextContent(/15 details need attention/);
    expect(fetchSpy.mock.calls.some(([u]) => u.endsWith('/predict'))).toBe(false);
  });

  it('submits a valid car and shows the price and model version', async () => {
    mockBackend(() => ok({ predicted_price: 18500.0, currency: 'USD', model_name: 'used-car-price-model', model_version: '1' }));
    const user = userEvent.setup();
    await openForm(user);
    await user.click(screen.getByRole('button', { name: 'Fill in an example car' }));
    await user.click(screen.getAllByRole('button', { name: 'Estimate price' })[0]);
    expect(await screen.findByText('$18,500')).toBeInTheDocument();
    const meta = screen.getByText('Version').closest('dl');
    expect(within(meta).getByText('used-car-price-model')).toBeInTheDocument();
    expect(within(meta).getByText('1')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Price another car' })).toBeInTheDocument();
  });

  it('explains a failed prediction in plain language', async () => {
    mockBackend(() => Promise.resolve(new Response('{"detail":"boom"}', { status: 500 })));
    const user = userEvent.setup();
    await openForm(user);
    await user.click(screen.getByRole('button', { name: 'Fill in an example car' }));
    await user.click(screen.getAllByRole('button', { name: 'Estimate price' })[0]);
    expect(await screen.findByRole('heading', { name: 'The pricing service ran into a problem' })).toBeInTheDocument();
    expect(screen.queryByText(/boom/)).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument();
  });

  it('reports when the backend is unreachable', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => Promise.reject(new TypeError('Failed to fetch')));
    render(<App />);
    await waitFor(() => expect(screen.getByText('Pricing service offline')).toBeInTheDocument());
  });
});
