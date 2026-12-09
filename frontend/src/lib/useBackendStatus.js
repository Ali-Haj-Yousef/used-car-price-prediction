import { useCallback, useEffect, useRef, useState } from 'react';
import { getHealth, getModelInfo } from '../services/api.js';

/**
 * Checks GET /health and GET /model-info once on load (and on demand).
 * status: 'checking' | 'ready' | 'not-ready' | 'offline'
 */
export function useBackendStatus() {
  const [status, setStatus] = useState('checking');
  const [model, setModel] = useState(null);
  const ctrlRef = useRef(null);

  const check = useCallback(async () => {
    ctrlRef.current?.abort();
    const ctrl = new AbortController();
    ctrlRef.current = ctrl;
    setStatus('checking');
    try {
      await getHealth({ signal: ctrl.signal });
      setStatus('ready');
      try {
        const info = await getModelInfo({ signal: ctrl.signal });
        if (info.model_name || info.model_version) setModel(info);
      } catch {
        /* model info is optional for the UI */
      }
    } catch (err) {
      if (err.kind === 'aborted') return;
      setStatus(err.kind === 'not-ready' ? 'not-ready' : 'offline');
    }
  }, []);

  useEffect(() => {
    check();
    return () => ctrlRef.current?.abort();
  }, [check]);

  return { status, model, check, setModel, setStatus };
}
