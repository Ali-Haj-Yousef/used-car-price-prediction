import { DATASET_ROWS } from '../data/options.js';
import '../styles/home.css';

const STEPS = [
  {
    title: 'Describe the car',
    body: 'Sixteen details you can read off the registration or the car itself: make, year, engine, mileage and so on.',
  },
  {
    title: 'The model compares it',
    body: 'Your details go to a model that learned how these features move prices across thousands of real listings.',
  },
  {
    title: 'Read the estimate',
    body: 'You get a price in US dollars, plus the name and version of the model that produced it.',
  },
];

export default function HomePage({ onStart }) {
  return (
    <>
      <section className="hero page" aria-labelledby="hero-title">
        <div className="hero__copy">
          <h1 id="hero-title" className="hero__title rise" tabIndex={-1}>
            Know what a used car is really worth
          </h1>
          <p className="hero__lede rise rise--2">
            Enter a car's specifications and a machine learning model, trained on{' '}
            {DATASET_ROWS.toLocaleString('en-US')} real listings, estimates its selling price in seconds.
          </p>
          <div className="hero__actions rise rise--3">
            <button type="button" className="btn btn--primary btn--large" onClick={onStart}>
              Estimate a price
            </button>
            <p className="hero__note">About two minutes. No account needed.</p>
          </div>
        </div>

        <div className="hero__visual rise rise--2" aria-hidden="true">
          <div className="preview">
            <div className="preview__top">
              <span className="preview__label">Estimated car price</span>
              <span className="preview__badge">USD</span>
            </div>
            <div className="preview__price">$18,500</div>
            <div className="preview__car">2018 Toyota Camry · 120,000 km</div>
            <ul className="preview__specs">
              <li>
                <span>Body</span>
                <strong>Sedan, Black</strong>
              </li>
              <li>
                <span>Engine</span>
                <strong>2.5 L Petrol, 4 cyl.</strong>
              </li>
              <li>
                <span>Gearbox</span>
                <strong>Automatic, front drive</strong>
              </li>
              <li>
                <span>Interior</span>
                <strong>Leather, 8 airbags</strong>
              </li>
            </ul>
            <div className="preview__foot">
              <span className="preview__dot" />
              used-car-price-model · v1
            </div>
          </div>
          <div className="preview__glow" />
        </div>
      </section>

      <section className="steps page" aria-labelledby="steps-title">
        <div className="steps__head">
          <h2 id="steps-title">How it works</h2>
          <p>Three steps from a car's specifications to a price you can act on.</p>
        </div>
        <ol className="steps__list">
          {STEPS.map(({ title, body }, i) => (
            <li key={title} className="step card">
              <span className="step__num">{i + 1}</span>
              <h3>{title}</h3>
              <p>{body}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="cta page">
        <div className="cta__panel">
          <div>
            <h2>Ready to price a car?</h2>
            <p>Have the registration or listing details nearby and you can finish in a couple of minutes.</p>
          </div>
          <button type="button" className="btn btn--large cta__btn" onClick={onStart}>
            Start an estimate
          </button>
        </div>
      </section>
    </>
  );
}
