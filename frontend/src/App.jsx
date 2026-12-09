import { useCallback, useEffect, useRef, useState } from 'react';
import Header from './components/Header.jsx';
import Footer from './components/Footer.jsx';
import { fieldId } from './components/fields.jsx';
import HomePage from './pages/HomePage.jsx';
import EstimatePage from './pages/EstimatePage.jsx';
import ResultPage from './pages/ResultPage.jsx';
import { EXAMPLE_CAR, MANUFACTURERS } from './data/options.js';
import {
  FIELD_NAMES,
  buildPredictPayload,
  emptyForm,
  normalizeField,
  validateField,
  validateForm,
} from './lib/carForm.js';
import { ApiError, SLOW_RESPONSE_MS, predictPrice } from './services/api.js';
import { useHashRoute } from './lib/useHashRoute.js';
import { useBackendStatus } from './lib/useBackendStatus.js';

const IDLE_RESULT = { status: 'idle', data: null, error: null, slow: false, values: emptyForm(), payload: null };

function focusField(name) {
  const el = document.getElementById(fieldId(name));
  if (!el) return;
  const target = el.matches('fieldset') ? el.querySelector('input:checked') ?? el.querySelector('input') : el;
  target?.focus({ preventScroll: true });
  el.scrollIntoView({ block: 'center', behavior: 'smooth' });
}

export default function App() {
  const [route, navigate] = useHashRoute();
  const backend = useBackendStatus();

  const [values, setValues] = useState(emptyForm);
  const [errors, setErrors] = useState({});
  const [summary, setSummary] = useState(false);
  const [serverNotice, setServerNotice] = useState(null);
  const [result, setResult] = useState(IDLE_RESULT);

  const requestRef = useRef(null);
  const slowTimerRef = useRef(null);
  const mainRef = useRef(null);

  // Move focus to the page heading on every view change (screen readers + keyboard).
  useEffect(() => {
    window.scrollTo({ top: 0 });
    const heading = mainRef.current?.querySelector('h1');
    heading?.focus({ preventScroll: true });
  }, [route]);

  // A direct visit to #/result with nothing to show goes to the form.
  useEffect(() => {
    if (route === 'result' && result.status === 'idle') navigate('estimate', { replace: true });
  }, [route, result.status, navigate]);

  useEffect(
    () => () => {
      requestRef.current?.abort();
      clearTimeout(slowTimerRef.current);
    },
    [],
  );

  const handleChange = useCallback((name, value) => {
    setValues((prev) => ({ ...prev, [name]: value }));
    // Once a field shows an error, re-check it as the user types so it clears as soon as it is fixed.
    setErrors((prev) => {
      if (!prev[name]) return prev;
      const next = { ...prev };
      const msg = validateField(name, value);
      if (msg) next[name] = msg;
      else delete next[name];
      return next;
    });
  }, []);

  const handleBlur = useCallback((name) => {
    setValues((prev) => {
      const normalized = normalizeField(name, prev[name], MANUFACTURERS);
      const msg = String(prev[name] ?? '') === '' ? null : validateField(name, normalized);
      setErrors((errs) => {
        const next = { ...errs };
        if (msg) next[name] = msg;
        else delete next[name];
        return next;
      });
      return normalized === prev[name] ? prev : { ...prev, [name]: normalized };
    });
  }, []);

  const runPrediction = useCallback(
    async (payload, submittedValues) => {
      requestRef.current?.abort();
      clearTimeout(slowTimerRef.current);
      const ctrl = new AbortController();
      requestRef.current = ctrl;

      setResult({ status: 'loading', data: null, error: null, slow: false, values: submittedValues, payload });
      slowTimerRef.current = setTimeout(() => {
        setResult((r) => (r.status === 'loading' ? { ...r, slow: true } : r));
      }, SLOW_RESPONSE_MS);

      try {
        const data = await predictPrice(payload, { signal: ctrl.signal });
        if (ctrl.signal.aborted) return;
        setResult((r) => ({ ...r, status: 'success', data, slow: false }));
        backend.setStatus('ready');
        if (data.model_name || data.model_version) {
          backend.setModel({ model_name: data.model_name, model_version: data.model_version });
        }
      } catch (err) {
        if (ctrl.signal.aborted || err?.kind === 'aborted') return;
        const kind = err instanceof ApiError ? err.kind : 'failed';
        if (kind === 'unavailable') backend.setStatus('offline');

        const fieldErrors = err?.fieldErrors ?? {};
        if (kind === 'invalid' && Object.keys(fieldErrors).length > 0) {
          // Send the user straight back to the fields the server rejected.
          setErrors(fieldErrors);
          setSummary(true);
          setServerNotice('The pricing service did not accept some details');
          setResult(IDLE_RESULT);
          navigate('estimate', { replace: true });
          return;
        }
        setResult((r) => ({ ...r, status: 'error', error: kind, slow: false }));
      } finally {
        clearTimeout(slowTimerRef.current);
      }
    },
    [backend, navigate],
  );

  const handleSubmit = useCallback(
    (event) => {
      event?.preventDefault();
      const normalized = Object.fromEntries(
        FIELD_NAMES.map((f) => [f, normalizeField(f, values[f], MANUFACTURERS)]),
      );
      const found = validateForm(normalized);
      setValues(normalized);
      setErrors(found);
      setServerNotice(null);

      const invalid = FIELD_NAMES.filter((f) => found[f]);
      if (invalid.length > 0) {
        setSummary(true);
        requestAnimationFrame(() => {
          const alert = document.getElementById('form-alert');
          alert?.scrollIntoView({ block: 'start', behavior: 'smooth' });
          focusField(invalid[0]);
        });
        return;
      }

      setSummary(false);
      navigate('result');
      runPrediction(buildPredictPayload(normalized), normalized);
    },
    [values, navigate, runPrediction],
  );

  const handleRetry = useCallback(() => {
    if (result.payload) runPrediction(result.payload, result.values);
  }, [result.payload, result.values, runPrediction]);

  const handleCancel = useCallback(() => {
    requestRef.current?.abort();
    clearTimeout(slowTimerRef.current);
    setResult(IDLE_RESULT);
    navigate('estimate', { replace: true });
  }, [navigate]);

  const resetForm = useCallback(() => {
    setValues(emptyForm());
    setErrors({});
    setSummary(false);
    setServerNotice(null);
  }, []);

  const handleNewPrediction = useCallback(() => {
    resetForm();
    setResult(IDLE_RESULT);
    navigate('estimate');
  }, [navigate, resetForm]);

  const handleEdit = useCallback(() => navigate('estimate'), [navigate]);

  const handleFillExample = useCallback(() => {
    setValues({ ...EXAMPLE_CAR });
    setErrors({});
    setSummary(false);
    setServerNotice(null);
  }, []);

  return (
    <>
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <Header route={route} onNavigate={navigate} backend={backend} />
      <main id="main" ref={mainRef} tabIndex={-1}>
        {route === 'home' && <HomePage onStart={() => navigate('estimate')} />}
        {route === 'estimate' && (
          <EstimatePage
            values={values}
            errors={errors}
            onChange={handleChange}
            onBlur={handleBlur}
            onSubmit={handleSubmit}
            onFillExample={handleFillExample}
            onClear={resetForm}
            summary={summary}
            serverNotice={serverNotice}
            submitting={result.status === 'loading'}
          />
        )}
        {route === 'result' && result.status !== 'idle' && (
          <ResultPage
            result={result}
            onNewPrediction={handleNewPrediction}
            onEdit={handleEdit}
            onRetry={handleRetry}
            onCancel={handleCancel}
          />
        )}
      </main>
      <Footer model={backend.model} />
    </>
  );
}
