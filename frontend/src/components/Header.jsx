import StatusPill from './StatusPill.jsx';
import '../styles/chrome.css';

export default function Header({ route, onNavigate, backend }) {
  return (
    <header className="site-header">
      <div className="page site-header__inner">
        <a
          className="brand"
          href="#/"
          onClick={(e) => {
            e.preventDefault();
            onNavigate('home');
          }}
        >
          <span className="brand__name">
            Used Car <span className="brand__accent">Price Prediction</span>
          </span>
        </a>

        <div className="site-header__end">
          <StatusPill {...backend} />
          {route === 'home' && (
            <a
              className="btn btn--primary site-header__cta"
              href="#/estimate"
              onClick={(e) => {
                e.preventDefault();
                onNavigate('estimate');
              }}
            >
              Estimate a price
            </a>
          )}
        </div>
      </div>
    </header>
  );
}
