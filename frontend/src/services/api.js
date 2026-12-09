// Thin client for the FastAPI backend.
// Endpoints: GET /health, GET /model-info, POST /predict

import { FIELD_NAMES } from '../lib/carForm.js';

const DEV_BASE_URL = 'http://localhost:8000';

// VITE_API_URL wins when set. Otherwise the dev server talks to a local
// backend, and a production build calls the same origin it was served from
// (the FastAPI container serves both the UI and the API).
const configuredBaseUrl = import.meta.env.VITE_API_URL;
export const API_BASE_URL = String(
  configuredBaseUrl ?? (import.meta.env.DEV ? DEV_BASE_URL : ''),
).replace(/\/+$/, '');

export const PREDICT_TIMEOUT_MS = 30_000;
export const SLOW_RESPONSE_MS = 6_000;
const STATUS_TIMEOUT_MS = 8_000;

/** Every failure the UI can show. `kind` drives the message. */
export class ApiError extends Error {
  constructor(kind, { status, fieldErrors, cause } = {}) {
    super(kind);
    this.name = 'ApiError';
    this.kind = kind;
    this.status = status;
    this.fieldErrors = fieldErrors ?? {};
    this.cause = cause;
  }
}

/** Plain-language copy for each failure kind. Never shows raw technical errors. */
export const ERROR_COPY = {
  unavailable: {
    title: "Couldn't reach the pricing service",
    body: 'The prediction server is offline or unreachable. Check that the backend is running, then try again.',
  },
  timeout: {
    title: 'The pricing service took too long',
    body: 'No answer came back within 30 seconds. The server may be busy or still loading the model. Try again in a moment.',
  },
  'not-ready': {
    title: 'The model is still loading',
    body: 'The server is up but the price model is not ready yet. Wait a few seconds and try again.',
  },
  invalid: {
    title: 'Some details were not accepted',
    body: 'The pricing service could not use one or more of the values. Check the highlighted fields and try again.',
  },
  server: {
    title: 'The pricing service ran into a problem',
    body: 'Something went wrong on the server while calculating the price. Try again; if it keeps happening, tell the backend team.',
  },
  failed: {
    title: "The estimate couldn't be made",
    body: 'The pricing service turned down the request. Check the car details and try again.',
  },
  'bad-response': {
    title: 'The answer came back incomplete',
    body: 'The pricing service replied, but without a price. Try again; if it keeps happening, tell the backend team.',
  },
};

function combineSignals(signals) {
  const live = signals.filter(Boolean);
  if (typeof AbortSignal.any === 'function') return AbortSignal.any(live);
  const ctrl = new AbortController();
  for (const s of live) {
    if (s.aborted) ctrl.abort(s.reason);
    else s.addEventListener('abort', () => ctrl.abort(s.reason), { once: true });
  }
  return ctrl.signal;
}

/** Reads FastAPI-style validation details into { fieldName: message }. */
export function extractFieldErrors(body) {
  const out = {};
  const detail = body?.detail;
  if (!Array.isArray(detail)) return out;
  for (const item of detail) {
    const loc = Array.isArray(item?.loc) ? item.loc : [];
    const field = [...loc].reverse().find((part) => FIELD_NAMES.includes(part));
    if (field && !out[field]) {
      out[field] = 'The pricing service did not accept this value. Check it and try again.';
    }
  }
  return out;
}

async function readJson(response) {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

async function request(path, { method = 'GET', body, timeoutMs, signal } = {}) {
  const timeoutCtrl = new AbortController();
  const timer = setTimeout(() => timeoutCtrl.abort(new DOMException('timeout', 'TimeoutError')), timeoutMs);

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: body ? { 'Content-Type': 'application/json', Accept: 'application/json' } : { Accept: 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
      signal: combineSignals([timeoutCtrl.signal, signal]),
    });
  } catch (err) {
    if (timeoutCtrl.signal.aborted) throw new ApiError('timeout', { cause: err });
    if (signal?.aborted) throw new ApiError('aborted', { cause: err });
    throw new ApiError('unavailable', { cause: err });
  } finally {
    clearTimeout(timer);
  }

  const data = await readJson(response);

  if (!response.ok) {
    const status = response.status;
    if (status === 422 || status === 400) {
      throw new ApiError('invalid', { status, fieldErrors: extractFieldErrors(data) });
    }
    if (status === 503) throw new ApiError('not-ready', { status });
    if (status === 504 || status === 408) throw new ApiError('timeout', { status });
    if (status >= 500) throw new ApiError('server', { status });
    throw new ApiError('failed', { status });
  }

  return data;
}

/** GET /health — resolves true when the backend answers 2xx. */
export async function getHealth({ signal } = {}) {
  await request('/health', { timeoutMs: STATUS_TIMEOUT_MS, signal });
  return true;
}

/** GET /model-info — returns { model_name, model_version } when present. */
export async function getModelInfo({ signal } = {}) {
  const data = await request('/model-info', { timeoutMs: STATUS_TIMEOUT_MS, signal });
  return {
    model_name: data?.model_name != null ? String(data.model_name) : null,
    model_version: data?.model_version != null ? String(data.model_version) : null,
  };
}

/** POST /predict — returns the contract response, validated. */
export async function predictPrice(payload, { signal } = {}) {
  const data = await request('/predict', {
    method: 'POST',
    body: payload,
    timeoutMs: PREDICT_TIMEOUT_MS,
    signal,
  });

  const price = Number(data?.predicted_price);
  if (data?.predicted_price == null || !Number.isFinite(price)) {
    throw new ApiError('bad-response');
  }

  return {
    predicted_price: price,
    currency: typeof data.currency === 'string' && data.currency ? data.currency : 'USD',
    model_name: data.model_name != null ? String(data.model_name) : null,
    model_version: data.model_version != null ? String(data.model_version) : null,
  };
}
