import CountUp from '../components/CountUp.jsx';
import { ERROR_COPY } from '../services/api.js';
import { carTitle, formatKm, specRows } from '../lib/summary.js';
import '../styles/result.css';

export function formatPrice(amount, currency = 'USD') {
  try {
    return new Intl.NumberFormat('en-US', { style: 'currency', currency, maximumFractionDigits: 0 }).format(amount);
  } catch {
    return `${Math.round(amount).toLocaleString('en-US')} ${currency}`;
  }
}

export default function ResultPage({ result, onNewPrediction, onEdit, onRetry, onCancel }) {
  const { status, data, error, slow, values } = result;
  const title = carTitle(values);
  const km = formatKm(values.Mileage);
  const price = data ? Math.round(data.predicted_price) : null;
  const currency = data?.currency ?? 'USD';
  const copy = ERROR_COPY[error] ?? ERROR_COPY.failed;

  return (
    <div className={`result page result--${status}`}>
      <div className="result__main">
        {status === 'loading' && (
          <section className="hero-card card rise" aria-busy="true">
            <h1 className="result__title" tabIndex={-1}>
              Estimating the price
            </h1>
            <p className="result__car">{[title, km].filter(Boolean).join(' · ')}</p>
            <div className="skeleton skeleton--price" aria-hidden="true" />
            <div className="skeleton skeleton--line" aria-hidden="true" />
            <p className="result__wait" aria-live="polite">
              <span className="spinner" aria-hidden="true" />
              Sending the details to the pricing model.
            </p>
            {slow && (
              <div className="notice notice--warning">
                <p>
                  This is taking longer than usual. The server may be busy or starting up. We'll keep waiting for up to
                  30 seconds.
                </p>
                <button type="button" className="btn btn--ghost" onClick={onCancel}>
                  Stop and go back
                </button>
              </div>
            )}
          </section>
        )}

        {status === 'success' && (
          <section className="hero-card card rise">
            <div className="hero-card__band">
              <span className="pill pill--success">Estimate ready</span>
              <span className="hero-card__currency">{currency}</span>
            </div>
            <h1 className="result__title" tabIndex={-1}>
              Estimated car price
            </h1>
            <p className="result__car">{[title, km].filter(Boolean).join(' · ')}</p>
            <p className="result__price" aria-label={`Estimated price ${formatPrice(price, currency)}`}>
              <CountUp value={price} format={(n) => formatPrice(n, currency)} />
            </p>
            <p className="result__statement">
              Estimated car price: <strong>{formatPrice(price, currency)}</strong>
            </p>
            <dl className="result__model">
              {data.model_name && (
                <div>
                  <dt>Model</dt>
                  <dd>{data.model_name}</dd>
                </div>
              )}
              {data.model_version && (
                <div>
                  <dt>Version</dt>
                  <dd>{data.model_version}</dd>
                </div>
              )}
              <div>
                <dt>Currency</dt>
                <dd>{currency}</dd>
              </div>
            </dl>
            <div className="result__actions">
              <button type="button" className="btn btn--primary btn--large" onClick={onNewPrediction}>
                Price another car
              </button>
              <button type="button" className="btn btn--large" onClick={onEdit}>
                Change these details
              </button>
            </div>
          </section>
        )}

        {status === 'error' && (
          <section className="hero-card card hero-card--error rise">
            <h1 className="result__title" tabIndex={-1}>
              {copy.title}
            </h1>
            <p className="result__message">{copy.body}</p>
            <div className="result__actions">
              <button type="button" className="btn btn--primary btn--large" onClick={onRetry}>
                Try again
              </button>
              <button type="button" className="btn btn--large" onClick={onEdit}>
                Back to the details
              </button>
            </div>
          </section>
        )}
      </div>

      {status !== 'loading' && (
        <section className="recap card rise rise--2" aria-labelledby="recap-title">
          <h2 id="recap-title" className="recap__title">
            Details sent
          </h2>
          <dl className="recap__rows">
            {specRows(values).map((row) => (
              <div key={row.key}>
                <dt>{row.label}</dt>
                <dd>{row.value || 'Not given'}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}
    </div>
  );
}
