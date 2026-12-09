import { REQUIRED_FIELDS, countFilled } from '../lib/carForm.js';
import { specRows } from '../lib/summary.js';

/** Live summary beside the form with completion progress and the submit button. */
export default function SummaryPanel({ values, errorCount, submitting }) {
  const filled = countFilled(values);
  const total = REQUIRED_FIELDS.length;
  const pct = Math.round((filled / total) * 100);
  const rows = specRows(values);

  let statusText;
  if (filled === total && errorCount === 0) statusText = 'All details filled in';
  else if (filled === total) statusText = `${errorCount} ${errorCount === 1 ? 'detail needs' : 'details need'} fixing`;
  else statusText = `${filled} of ${total} required details`;

  return (
    <aside className="summary card" aria-label="Summary of the car">
      <div className="summary__head">
        <h2 className="summary__title">Your car</h2>
        <span className="summary__pct">{pct}%</span>
      </div>
      <div className="progress" role="progressbar" aria-valuemin={0} aria-valuemax={total} aria-valuenow={filled} aria-label="Required details filled in">
        <span className="progress__bar" style={{ width: `${pct}%` }} />
      </div>
      <p className="summary__status" aria-live="polite">
        {statusText}
      </p>

      <dl className="summary__rows">
        {rows.map((row) => (
          <div key={row.key} className={`summary__row ${row.value ? '' : 'is-empty'}`}>
            <dt>{row.label}</dt>
            <dd>{row.value || '—'}</dd>
          </div>
        ))}
      </dl>

      <button type="submit" form="car-form" className="btn btn--primary btn--large summary__submit" disabled={submitting}>
        Estimate price
      </button>
    </aside>
  );
}
