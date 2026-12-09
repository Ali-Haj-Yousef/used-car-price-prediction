import { useCallback, useEffect, useState } from 'react';

const ROUTES = { '': 'home', '#/estimate': 'estimate', '#/result': 'result' };
const PATHS = { home: '#/', estimate: '#/estimate', result: '#/result' };

function read() {
  const hash = window.location.hash === '#/' ? '' : window.location.hash;
  return ROUTES[hash] ?? 'home';
}

/** Minimal hash router: keeps the back button working without a dependency. */
export function useHashRoute() {
  const [route, setRoute] = useState(read);

  useEffect(() => {
    const onChange = () => setRoute(read());
    window.addEventListener('hashchange', onChange);
    return () => window.removeEventListener('hashchange', onChange);
  }, []);

  const navigate = useCallback((name, { replace = false } = {}) => {
    const target = PATHS[name];
    if (replace) window.history.replaceState(null, '', target);
    else if (window.location.hash !== target) window.history.pushState(null, '', target);
    setRoute(name);
  }, []);

  return [route, navigate];
}
