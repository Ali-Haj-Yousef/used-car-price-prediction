// Form schema, validation and request building for the car form.
// Field keys are the exact API field names (spaces and capitals included).

export const FIELD_NAMES = [
  'Levy',
  'Manufacturer',
  'Model',
  'Prod. year',
  'Category',
  'Leather interior',
  'Fuel type',
  'Engine volume',
  'Mileage',
  'Cylinders',
  'Gear box type',
  'Drive wheels',
  'Doors',
  'Wheel',
  'Color',
  'Airbags',
];

export const OPTIONAL_FIELDS = new Set(['Levy']);
export const REQUIRED_FIELDS = FIELD_NAMES.filter((f) => !OPTIONAL_FIELDS.has(f));

export const MIN_YEAR = 1900;
export const maxYear = () => new Date().getFullYear() + 1;

export const LIMITS = {
  Cylinders: { min: 1, max: 16 },
  Airbags: { min: 0, max: 16 },
  Mileage: { max: 2_000_000 },
  'Engine volume': { min: 0.1, max: 10 },
  Levy: { max: 100_000 },
};

export function emptyForm() {
  return Object.fromEntries(FIELD_NAMES.map((f) => [f, '']));
}

const INT_RE = /^\d+$/;
const ENGINE_RE = /^(\d+(?:\.\d+)?)(?:\s*(turbo))?$/i;

/** Strip thousands separators / spaces and an optional "km" suffix. */
export function parseMileage(raw) {
  const cleaned = String(raw).trim().replace(/\s*km$/i, '').replace(/[\s,]/g, '');
  if (cleaned.startsWith('-')) return { negative: true };
  if (!INT_RE.test(cleaned)) return null;
  return { value: Number(cleaned) };
}

/** "2", "2.0", "2.0 Turbo", "2.0turbo" -> { volume: "2.0", turbo: bool } */
export function parseEngineVolume(raw) {
  const value = String(raw).trim();
  if (value.startsWith('-')) return { negative: true };
  const m = value.match(ENGINE_RE);
  if (!m) return null;
  return { volume: m[1], turbo: Boolean(m[2]) };
}

function integerIn(raw, { min, max }, label) {
  const v = String(raw).trim();
  if (v.startsWith('-')) return `${label} can't be negative.`;
  if (!INT_RE.test(v)) return `Enter ${label.toLowerCase()} as a whole number.`;
  const n = Number(v);
  if (n < min || n > max) return `${label} must be between ${min} and ${max}.`;
  return null;
}

/** Returns an error message for one field, or null when the value is valid. */
export function validateField(name, rawValue) {
  const value = rawValue == null ? '' : String(rawValue).trim();

  if (value === '') {
    if (OPTIONAL_FIELDS.has(name)) return null;
    return REQUIRED_MESSAGES[name] ?? 'This field is required.';
  }

  switch (name) {
    case 'Levy': {
      if (value === '-') return null;
      if (value.startsWith('-')) return "Levy can't be negative. Leave it empty if there is none.";
      if (!INT_RE.test(value)) return 'Enter the levy as a whole number, or leave it empty.';
      if (Number(value) > LIMITS.Levy.max) return 'That levy looks too high. Check the amount.';
      return null;
    }
    case 'Manufacturer':
    case 'Model':
      if (value.length > 60) return 'Keep this under 60 characters.';
      return null;
    case 'Prod. year': {
      if (!INT_RE.test(value)) return 'Enter a four-digit year, like 2016.';
      const n = Number(value);
      const max = maxYear();
      if (n < MIN_YEAR || n > max) return `Enter a year between ${MIN_YEAR} and ${max}.`;
      return null;
    }
    case 'Engine volume': {
      const parsed = parseEngineVolume(value);
      if (parsed?.negative) return "Engine volume can't be negative.";
      if (!parsed) return 'Use litres, like 2.0 — add "Turbo" if it has one, like 2.0 Turbo.';
      const n = Number(parsed.volume);
      const { min, max } = LIMITS['Engine volume'];
      if (n < min || n > max) return `Engine volume must be between ${min} and ${max} litres.`;
      return null;
    }
    case 'Mileage': {
      const parsed = parseMileage(value);
      if (parsed?.negative) return "Mileage can't be negative.";
      if (!parsed) return 'Enter the mileage in kilometres as a number, like 120000.';
      if (parsed.value > LIMITS.Mileage.max) return 'That mileage looks too high. Check the number.';
      return null;
    }
    case 'Cylinders':
      return integerIn(value, LIMITS.Cylinders, 'Cylinders');
    case 'Airbags':
      return integerIn(value, LIMITS.Airbags, 'Airbags');
    default:
      return null;
  }
}

const REQUIRED_MESSAGES = {
  Manufacturer: 'Enter the manufacturer.',
  Model: 'Enter the model.',
  'Prod. year': 'Enter the production year.',
  Category: 'Choose a body category.',
  'Leather interior': 'Choose whether the interior is leather.',
  'Fuel type': 'Choose a fuel type.',
  'Engine volume': 'Enter the engine volume.',
  Mileage: 'Enter the mileage.',
  Cylinders: 'Enter the number of cylinders.',
  'Gear box type': 'Choose a gearbox type.',
  'Drive wheels': 'Choose the drive wheels.',
  Doors: 'Choose the number of doors.',
  Wheel: 'Choose the steering side.',
  Color: 'Choose a colour.',
  Airbags: 'Enter the number of airbags.',
};

export function validateForm(values) {
  const errors = {};
  for (const name of FIELD_NAMES) {
    const err = validateField(name, values[name]);
    if (err) errors[name] = err;
  }
  return errors;
}

/** Light clean-up applied when a field loses focus. Never changes meaning. */
export function normalizeField(name, rawValue, knownManufacturers = []) {
  const value = String(rawValue ?? '').trim();
  if (name === 'Manufacturer') {
    const match = knownManufacturers.find((m) => m.toLowerCase() === value.toLowerCase());
    return match ?? value;
  }
  if (name === 'Engine volume') {
    const parsed = parseEngineVolume(value);
    if (parsed && !parsed.negative) return parsed.turbo ? `${parsed.volume} Turbo` : parsed.volume;
  }
  if (name === 'Mileage') {
    const parsed = parseMileage(value);
    if (parsed && !parsed.negative) return String(parsed.value);
  }
  return value;
}

/**
 * Builds the POST /predict body. Assumes the form is valid.
 * Types follow the agreed contract: Prod. year, Cylinders and Airbags are
 * numbers; everything else is a string.
 */
export function buildPredictPayload(values) {
  const v = (name) => String(values[name] ?? '').trim();
  const engine = parseEngineVolume(v('Engine volume'));
  const mileage = parseMileage(v('Mileage'));
  return {
    Levy: v('Levy') === '' ? '-' : v('Levy'),
    Manufacturer: v('Manufacturer'),
    Model: v('Model'),
    'Prod. year': Number(v('Prod. year')),
    Category: v('Category'),
    'Leather interior': v('Leather interior'),
    'Fuel type': v('Fuel type'),
    'Engine volume': engine.turbo ? `${engine.volume} Turbo` : engine.volume,
    Mileage: `${mileage.value} km`,
    Cylinders: Number(v('Cylinders')),
    'Gear box type': v('Gear box type'),
    'Drive wheels': v('Drive wheels'),
    Doors: v('Doors'),
    Wheel: v('Wheel'),
    Color: v('Color'),
    Airbags: Number(v('Airbags')),
  };
}

export function countFilled(values) {
  return REQUIRED_FIELDS.filter((f) => String(values[f] ?? '').trim() !== '').length;
}
