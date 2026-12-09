import { describe, expect, it, vi } from 'vitest';
import { API_BASE_URL, getHealth, predictPrice } from '../src/services/api.js';
import { EXAMPLE_CAR } from '../src/data/options.js';
import { buildPredictPayload } from '../src/lib/carForm.js';

const json = (status, body) =>
  Promise.resolve(new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }));

const payload = buildPredictPayload(EXAMPLE_CAR);

describe('predictPrice', () => {
  it('POSTs the payload to /predict and returns the response', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(() =>
      json(200, { predicted_price: 18500.0, currency: 'USD', model_name: 'used-car-price-model', model_version: '1' }),
    );
    const res = await predictPrice(payload);
    expect(res).toEqual({ predicted_price: 18500, currency: 'USD', model_name: 'used-car-price-model', model_version: '1' });
    const [url, init] = fetchSpy.mock.calls[0];
    expect(url).toBe(`${API_BASE_URL}/predict`);
    expect(init.method).toBe('POST');
    expect(JSON.parse(init.body)).toEqual(payload);
  });

  it.each([
    [500, 'server'],
    [503, 'not-ready'],
    [504, 'timeout'],
    [404, 'failed'],
  ])('maps HTTP %i to "%s"', async (status, kind) => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => json(status, { detail: 'x' }));
    await expect(predictPrice(payload)).rejects.toMatchObject({ kind });
  });

  it('maps 422 details onto form fields', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() =>
      json(422, { detail: [{ loc: ['body', 'Prod. year'], msg: 'bad', type: 'value_error' }] }),
    );
    const err = await predictPrice(payload).catch((e) => e);
    expect(err.kind).toBe('invalid');
    expect(Object.keys(err.fieldErrors)).toEqual(['Prod. year']);
  });

  it('reports an unreachable backend', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => Promise.reject(new TypeError('Failed to fetch')));
    await expect(predictPrice(payload)).rejects.toMatchObject({ kind: 'unavailable' });
  });

  it('rejects a response without a price', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => json(200, { currency: 'USD' }));
    await expect(predictPrice(payload)).rejects.toMatchObject({ kind: 'bad-response' });
  });

  it('times out slow responses', async () => {
    vi.useFakeTimers();
    vi.spyOn(globalThis, 'fetch').mockImplementation(
      (_url, { signal }) =>
        new Promise((_, reject) => signal.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')))),
    );
    const pending = predictPrice(payload).catch((e) => e);
    await vi.advanceTimersByTimeAsync(31_000);
    expect((await pending).kind).toBe('timeout');
    vi.useRealTimers();
  });
});

describe('getHealth', () => {
  it('resolves when /health answers', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(() => json(200, { status: 'ok' }));
    await expect(getHealth()).resolves.toBe(true);
  });
});
