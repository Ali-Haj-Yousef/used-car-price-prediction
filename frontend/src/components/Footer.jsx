import { API_BASE_URL } from '../services/api.js';

export default function Footer({ model }) {
  return (
    <footer className="site-footer">
      <div className="page site-footer__inner">
        <p>
          Estimates come from a machine learning model trained on past listings. They are a guide, not an offer to buy
          or sell.
        </p>
        <p className="site-footer__meta">
          {model?.model_name ? (
            <>
              Model <strong>{model.model_name}</strong>
              {model.model_version && <> v{model.model_version}</>}
              <span className="site-footer__sep" aria-hidden="true" />
            </>
          ) : null}
          API <span className="site-footer__url">{API_BASE_URL || window.location.origin}</span>
        </p>
      </div>
    </footer>
  );
}
