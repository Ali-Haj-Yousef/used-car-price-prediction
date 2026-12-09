import { DOORS, WHEELS } from '../data/options.js';
import { parseEngineVolume, parseMileage } from './carForm.js';

const has = (v) => String(v ?? '').trim() !== '';
const join = (...parts) => parts.filter(has).join(', ');

export function formatKm(raw) {
  const parsed = parseMileage(raw ?? '');
  if (!parsed || parsed.negative) return '';
  return `${parsed.value.toLocaleString('en-US')} km`;
}

export function carTitle(v) {
  return [v['Prod. year'], v.Manufacturer, v.Model].filter(has).join(' ');
}

/** Human-readable rows for the window sticker and the result recap. */
export function specRows(v) {
  const doors = DOORS.find((d) => d.value === v.Doors);
  const wheel = WHEELS.find((w) => w.value === v.Wheel);
  const leather = v['Leather interior'] === 'Yes' ? 'Leather' : v['Leather interior'] === 'No' ? 'No leather' : '';
  const airbags = has(v.Airbags) ? `${v.Airbags} airbag${v.Airbags === '1' ? '' : 's'}` : '';
  const cylinders = has(v.Cylinders) ? `${v.Cylinders} cyl.` : '';
  const ev = parseEngineVolume(v['Engine volume'] ?? '');
  const engine = ev && !ev.negative ? `${ev.volume} L${ev.turbo ? ' Turbo' : ''}` : '';
  const drive = has(v['Drive wheels']) ? `${v['Drive wheels']} drive` : '';
  const levy = has(v.Levy) && v.Levy !== '-' ? v.Levy : 'Not given';

  return [
    { key: 'car', label: 'Car', value: carTitle(v) },
    { key: 'body', label: 'Body', value: join(v.Category, v.Color) },
    { key: 'engine', label: 'Engine', value: join(engine, v['Fuel type'], cylinders) },
    { key: 'gearbox', label: 'Gearbox', value: join(v['Gear box type'], drive) },
    { key: 'mileage', label: 'Mileage', value: formatKm(v.Mileage) },
    { key: 'layout', label: 'Layout', value: join(doors ? `${doors.label} doors` : '', wheel?.label) },
    { key: 'interior', label: 'Interior', value: join(leather, airbags) },
    { key: 'levy', label: 'Levy', value: levy },
  ];
}
