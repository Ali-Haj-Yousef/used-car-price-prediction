import { useMemo } from 'react';
import { SegmentedField, SelectField, TextField, fieldId } from '../components/fields.jsx';
import SummaryPanel from '../components/SummaryPanel.jsx';
import {
  CATEGORIES,
  COLORS,
  DOORS,
  DRIVE_WHEELS,
  FUEL_TYPES,
  GEARBOXES,
  LEATHER,
  MANUFACTURERS,
  WHEELS,
} from '../data/options.js';
import MODELS from '../data/models.json';
import { FIELD_NAMES, MIN_YEAR, maxYear } from '../lib/carForm.js';
import '../styles/form.css';

const LABELS = {
  'Prod. year': 'Production year',
  'Gear box type': 'Gearbox',
  Wheel: 'Steering side',
  Color: 'Colour',
  Category: 'Body category',
};
export const labelFor = (name) => LABELS[name] ?? name;

function focusFieldEl(name) {
  const el = document.getElementById(fieldId(name));
  const target = el?.matches('fieldset') ? el.querySelector('input:checked') ?? el.querySelector('input') : el;
  target?.focus({ preventScroll: true });
  el?.scrollIntoView({ block: 'center', behavior: 'smooth' });
}

export default function EstimatePage({
  values,
  errors,
  onChange,
  onBlur,
  onSubmit,
  onFillExample,
  onClear,
  summary,
  serverNotice,
  submitting,
}) {
  const models = useMemo(() => {
    const key = String(values.Manufacturer || '').trim().toUpperCase();
    return MODELS[key] ?? [];
  }, [values.Manufacturer]);

  const visibleErrors = FIELD_NAMES.filter((f) => errors[f]);
  const isEmpty = FIELD_NAMES.every((f) => String(values[f] ?? '') === '');
  const common = { onChange, onBlur };
  const err = (name) => errors[name];

  return (
    <div className="estimate page">
      <div className="estimate__intro">
        <div>
          <h1 className="estimate__title" tabIndex={-1}>
            Describe the car
          </h1>
          <p className="estimate__lede">Fill in what you know. Everything is required except the levy.</p>
        </div>
        <div className="estimate__tools">
          <button type="button" className="btn" onClick={onFillExample}>
            Fill in an example car
          </button>
          {!isEmpty && (
            <button type="button" className="btn btn--ghost" onClick={onClear}>
              Clear the form
            </button>
          )}
        </div>
      </div>

      {(summary || serverNotice) && visibleErrors.length > 0 && (
        <div className="alert" role="alert" tabIndex={-1} id="form-alert">
          <h2 className="alert__title">
            {serverNotice ??
              `${visibleErrors.length} ${visibleErrors.length === 1 ? 'detail needs' : 'details need'} attention before the estimate`}
          </h2>
          {visibleErrors.length > 6 && !serverNotice ? (
            <p className="alert__text">
              Most details are still empty. Each one is marked below, or use “Fill in an example car” to see how it
              works.
            </p>
          ) : (
            <ul className="alert__list">
              {visibleErrors.map((f) => (
                <li key={f}>
                  <a
                    href={`#${fieldId(f)}`}
                    onClick={(e) => {
                      e.preventDefault();
                      focusFieldEl(f);
                    }}
                  >
                    {labelFor(f)}
                  </a>
                  : {errors[f]}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      <div className="estimate__layout">
        <form id="car-form" className="sheet card" noValidate onSubmit={onSubmit} aria-label="Car details">
          <fieldset className="group">
            <legend className="group__title">Identity</legend>
            <p className="group__desc">What the car is and when it was made.</p>
            <div className="group__grid">
              <TextField
                name="Manufacturer"
                label="Manufacturer"
                value={values.Manufacturer}
                error={err('Manufacturer')}
                hint="Pick from the list or type it."
                list="manufacturer-list"
                placeholder="TOYOTA"
                maxLength={60}
                {...common}
              />
              <TextField
                name="Model"
                label="Model"
                value={values.Model}
                error={err('Model')}
                hint={models.length ? `Suggestions for ${values.Manufacturer.toUpperCase()} appear as you type.` : 'Like Camry or Golf.'}
                list="model-list"
                placeholder="Camry"
                maxLength={60}
                {...common}
              />
              <TextField
                name="Prod. year"
                label={labelFor('Prod. year')}
                value={values['Prod. year']}
                error={err('Prod. year')}
                hint={`${MIN_YEAR}–${maxYear()}`}
                inputMode="numeric"
                placeholder="2018"
                maxLength={4}
                {...common}
              />
              <SelectField
                name="Category"
                label={labelFor('Category')}
                options={CATEGORIES}
                value={values.Category}
                error={err('Category')}
                {...common}
              />
              <SelectField name="Color" label={labelFor('Color')} options={COLORS} value={values.Color} error={err('Color')} {...common} />
            </div>
          </fieldset>

          <fieldset className="group">
            <legend className="group__title">Engine and drivetrain</legend>
            <p className="group__desc">Fuel, size and how power reaches the wheels.</p>
            <div className="group__grid">
              <SelectField
                name="Fuel type"
                label="Fuel type"
                options={FUEL_TYPES}
                value={values['Fuel type']}
                error={err('Fuel type')}
                {...common}
              />
              <TextField
                name="Engine volume"
                label="Engine volume"
                value={values['Engine volume']}
                error={err('Engine volume')}
                hint="In litres. Add “Turbo” if it has one, like 2.0 Turbo."
                inputMode="decimal"
                suffix="L"
                placeholder="2.5"
                maxLength={12}
                {...common}
              />
              <TextField
                name="Cylinders"
                label="Cylinders"
                value={values.Cylinders}
                error={err('Cylinders')}
                inputMode="numeric"
                placeholder="4"
                maxLength={2}
                {...common}
              />
              <SelectField
                name="Gear box type"
                label={labelFor('Gear box type')}
                options={GEARBOXES}
                value={values['Gear box type']}
                error={err('Gear box type')}
                {...common}
              />
              <SegmentedField
                name="Drive wheels"
                label="Drive wheels"
                options={DRIVE_WHEELS}
                value={values['Drive wheels']}
                error={err('Drive wheels')}
                {...common}
              />
            </div>
          </fieldset>

          <fieldset className="group">
            <legend className="group__title">Body and interior</legend>
            <div className="group__grid">
              <SelectField
                name="Doors"
                label="Doors"
                options={DOORS}
                value={values.Doors}
                error={err('Doors')}
                hint="The code in brackets is how the dataset records it."
                {...common}
              />
              <SegmentedField
                name="Wheel"
                label={labelFor('Wheel')}
                options={WHEELS}
                value={values.Wheel}
                error={err('Wheel')}
                {...common}
              />
              <SegmentedField
                name="Leather interior"
                label="Leather interior"
                options={LEATHER}
                value={values['Leather interior']}
                error={err('Leather interior')}
                {...common}
              />
              <TextField
                name="Airbags"
                label="Airbags"
                value={values.Airbags}
                error={err('Airbags')}
                hint="0–16"
                inputMode="numeric"
                placeholder="8"
                maxLength={2}
                {...common}
              />
            </div>
          </fieldset>

          <fieldset className="group">
            <legend className="group__title">Mileage and levy</legend>
            <div className="group__grid">
              <TextField
                name="Mileage"
                label="Mileage"
                value={values.Mileage}
                error={err('Mileage')}
                hint="Total distance on the odometer."
                inputMode="numeric"
                suffix="km"
                placeholder="120000"
                maxLength={12}
                {...common}
              />
              <TextField
                name="Levy"
                label="Levy"
                value={values.Levy}
                error={err('Levy')}
                hint="Customs levy amount. Leave empty if unknown or none."
                inputMode="numeric"
                placeholder="765"
                optional
                maxLength={7}
                {...common}
              />
            </div>
          </fieldset>

          <div className="sheet__submit">
            <button type="submit" className="btn btn--primary btn--large" disabled={submitting}>
              Estimate price
            </button>
          </div>

          <datalist id="manufacturer-list">
            {MANUFACTURERS.map((m) => (
              <option key={m} value={m} />
            ))}
          </datalist>
          <datalist id="model-list">
            {models.map((m) => (
              <option key={m} value={m} />
            ))}
          </datalist>
        </form>

        <SummaryPanel values={values} errorCount={visibleErrors.length} submitting={submitting} />
      </div>
    </div>
  );
}
