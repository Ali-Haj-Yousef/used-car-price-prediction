const COPY = {
  checking: 'Checking pricing service',
  ready: 'Pricing service ready',
  'not-ready': 'Model is loading',
  offline: 'Pricing service offline',
};

export default function StatusPill({ status, model, check }) {
  const version = model?.model_version ? `Model v${model.model_version}` : null;
  return (
    <div className={`status status--${status}`} role="status" aria-live="polite">
      <span className="status__dot" aria-hidden="true" />
      <span className="status__text">
        {COPY[status]}
        {status === 'ready' && version && <span className="status__version">{version}</span>}
      </span>
      {(status === 'offline' || status === 'not-ready') && (
        <button type="button" className="status__retry" onClick={check}>
          Check again
        </button>
      )}
    </div>
  );
}
