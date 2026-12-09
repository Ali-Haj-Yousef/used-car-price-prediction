import { useEffect, useState } from 'react';

/** Animates a number from 0 to `value` over `duration` ms (respects reduced motion). */
export default function CountUp({ value, duration = 1100, format = (n) => String(n) }) {
  const [shown, setShown] = useState(0);

  useEffect(() => {
    const calm = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (calm || !Number.isFinite(value)) {
      setShown(value);
      return undefined;
    }
    let frame = 0;
    const start = performance.now();
    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setShown(Math.round(value * eased));
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value, duration]);

  return <>{format(shown)}</>;
}
