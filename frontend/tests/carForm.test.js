import { describe, expect, it } from 'vitest';
import { EXAMPLE_CAR } from '../src/data/options.js';
import {
  FIELD_NAMES,
  buildPredictPayload,
  emptyForm,
  normalizeField,
  validateField,
  validateForm,
} from '../src/lib/carForm.js';

describe('validation', () => {
  it('requires every field except Levy', () => {
    const errors = validateForm(emptyForm());
    expect(Object.keys(errors).sort()).toEqual(FIELD_NAMES.filter((f) => f !== 'Levy').sort());
  });

  it('accepts the example car', () => {
    expect(validateForm(EXAMPLE_CAR)).toEqual({});
  });

  it('allows Levy to be empty or "-"', () => {
    expect(validateField('Levy', '')).toBeNull();
    expect(validateField('Levy', '-')).toBeNull();
    expect(validateField('Levy', 'abc')).toMatch(/whole number/);
    expect(validateField('Levy', '-5')).toMatch(/negative/);
  });

  it('checks the production year is reasonable', () => {
    expect(validateField('Prod. year', '1850')).toMatch(/between/);
    expect(validateField('Prod. year', String(new Date().getFullYear() + 5))).toMatch(/between/);
    expect(validateField('Prod. year', '20x6')).toMatch(/four-digit/);
    expect(validateField('Prod. year', '2016')).toBeNull();
  });

  it('rejects negative and non-numeric values', () => {
    expect(validateField('Mileage', '-100')).toMatch(/negative/);
    expect(validateField('Mileage', 'lots')).toMatch(/number/);
    expect(validateField('Engine volume', '-2.0')).toMatch(/negative/);
    expect(validateField('Engine volume', 'big')).toMatch(/litres/);
    expect(validateField('Cylinders', '-4')).toMatch(/negative/);
    expect(validateField('Cylinders', '4.5')).toMatch(/whole number/);
    expect(validateField('Airbags', '-1')).toMatch(/negative/);
    expect(validateField('Airbags', '40')).toMatch(/between/);
  });

  it('accepts engine volume with Turbo and mileage with km', () => {
    expect(validateField('Engine volume', '2.0 Turbo')).toBeNull();
    expect(validateField('Engine volume', '1.8turbo')).toBeNull();
    expect(validateField('Mileage', '120000 km')).toBeNull();
    expect(validateField('Mileage', '120,000')).toBeNull();
  });
});

describe('normalisation', () => {
  it('tidies values without changing their meaning', () => {
    expect(normalizeField('Manufacturer', 'toyota', ['TOYOTA'])).toBe('TOYOTA');
    expect(normalizeField('Manufacturer', 'Lada', ['TOYOTA'])).toBe('Lada');
    expect(normalizeField('Engine volume', '2.0 turbo')).toBe('2.0 Turbo');
    expect(normalizeField('Mileage', '120,000 km')).toBe('120000');
  });
});

describe('request payload', () => {
  it('matches the agreed contract exactly', () => {
    expect(buildPredictPayload(EXAMPLE_CAR)).toEqual({
      Levy: '765',
      Manufacturer: 'TOYOTA',
      Model: 'Camry',
      'Prod. year': 2018,
      Category: 'Sedan',
      'Leather interior': 'Yes',
      'Fuel type': 'Petrol',
      'Engine volume': '2.5',
      Mileage: '120000 km',
      Cylinders: 4,
      'Gear box type': 'Automatic',
      'Drive wheels': 'Front',
      Doors: '04-May',
      Wheel: 'Left wheel',
      Color: 'Black',
      Airbags: 8,
    });
  });

  it('sends "-" for a missing levy, keeps Turbo in the engine volume, and never sends ID/Price/Turbo', () => {
    const body = buildPredictPayload({ ...EXAMPLE_CAR, Levy: '', 'Engine volume': '2.0 Turbo', Doors: '>5' });
    expect(body.Levy).toBe('-');
    expect(body['Engine volume']).toBe('2.0 Turbo');
    expect(body.Doors).toBe('>5');
    expect(Object.keys(body)).toEqual(FIELD_NAMES);
    expect(body).not.toHaveProperty('ID');
    expect(body).not.toHaveProperty('Price');
    expect(body).not.toHaveProperty('Turbo');
  });
});
