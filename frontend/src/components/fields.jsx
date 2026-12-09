// Accessible form controls. Every control is keyed by the exact API field name.

export const fieldId = (name) => `f-${name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/-$/, '')}`;

function Message({ id, error, hint }) {
  if (error) {
    return (
      <p className="field__error" id={`${id}-msg`}>
        {error}
      </p>
    );
  }
  if (hint) {
    return (
      <p className="field__hint" id={`${id}-msg`}>
        {hint}
      </p>
    );
  }
  return null;
}

function Label({ id, label, optional }) {
  return (
    <label className="field__label" htmlFor={id}>
      {label}
      {optional && <span className="field__optional">Optional</span>}
    </label>
  );
}

/** Text / number-like input. type="text" + inputMode so partial input can be validated kindly. */
export function TextField({
  name,
  label,
  value,
  error,
  hint,
  onChange,
  onBlur,
  inputMode,
  suffix,
  list,
  placeholder,
  optional = false,
  autoComplete = 'off',
  maxLength,
  className = '',
}) {
  const id = fieldId(name);
  const describedBy = error || hint ? `${id}-msg` : undefined;
  return (
    <div className={`field ${error ? 'has-error' : ''} ${className}`}>
      <Label id={id} label={label} optional={optional} />
      <div className="field__control">
        <input
          id={id}
          name={name}
          type="text"
          className="input"
          value={value}
          inputMode={inputMode}
          list={list}
          placeholder={placeholder}
          autoComplete={autoComplete}
          spellCheck="false"
          maxLength={maxLength}
          aria-invalid={error ? 'true' : 'false'}
          aria-describedby={describedBy}
          aria-required={optional ? undefined : 'true'}
          onChange={(e) => onChange(name, e.target.value)}
          onBlur={() => onBlur(name)}
        />
        {suffix && (
          <span className="field__suffix" aria-hidden="true">
            {suffix}
          </span>
        )}
      </div>
      <Message id={id} error={error} hint={hint} />
    </div>
  );
}

/** Native select, styled. Option `hint` is shown in brackets after the label. */
export function SelectField({ name, label, options, value, error, hint, onChange, onBlur, placeholder = 'Select…', className = '' }) {
  const id = fieldId(name);
  const describedBy = error || hint ? `${id}-msg` : undefined;
  return (
    <div className={`field ${error ? 'has-error' : ''} ${className}`}>
      <Label id={id} label={label} />
      <div className="field__control field__control--select">
        <select
          id={id}
          name={name}
          className="input select"
          value={value}
          aria-invalid={error ? 'true' : 'false'}
          aria-describedby={describedBy}
          aria-required="true"
          onChange={(e) => onChange(name, e.target.value)}
          onBlur={() => onBlur(name)}
        >
          <option value="" disabled>
            {placeholder}
          </option>
          {options.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.hint ? `${opt.label} (${opt.hint})` : opt.label}
            </option>
          ))}
        </select>
        <svg className="select__chevron" viewBox="0 0 20 20" aria-hidden="true">
          <path d="M5 8l5 5 5-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
      <Message id={id} error={error} hint={hint} />
    </div>
  );
}

/** Segmented control for 2–4 options. Native radios keep keyboard and screen reader semantics. */
export function SegmentedField({ name, label, options, value, error, hint, onChange, className = '' }) {
  const id = fieldId(name);
  const describedBy = error || hint ? `${id}-msg` : undefined;
  return (
    <fieldset
      className={`field ${error ? 'has-error' : ''} ${className}`}
      id={id}
      tabIndex={-1}
      aria-describedby={describedBy}
      aria-invalid={error ? 'true' : 'false'}
    >
      <legend className="field__label">{label}</legend>
      <div className="segmented" style={{ '--n': options.length }}>
        {options.map((opt) => {
          const checked = value === opt.value;
          return (
            <label key={opt.value} className={`segmented__item ${checked ? 'is-checked' : ''}`}>
              <input type="radio" name={name} value={opt.value} checked={checked} onChange={() => onChange(name, opt.value)} />
              {opt.swatch && <span className="swatch" style={{ '--swatch': opt.swatch }} aria-hidden="true" />}
              <span>{opt.label}</span>
            </label>
          );
        })}
      </div>
      <Message id={id} error={error} hint={hint} />
    </fieldset>
  );
}
