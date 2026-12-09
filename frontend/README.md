# Used Car Price Prediction — Frontend

React + Vite web app where a user describes a used car (16 fields), sends it to the FastAPI backend, and gets an estimated selling price in USD along with the model name and version.

## Requirements

- Node.js 20.19+ or 22.12+ (needed by Vite 8)
- The backend running (or the bundled mock API, see below)

## Setup

```bash
cd frontend
npm install
cp .env.example .env        # Windows PowerShell: Copy-Item .env.example .env
```

`.env` sets the backend address:

```text
VITE_API_URL=http://localhost:8000
```

If the variable is missing, `npm run dev` falls back to `http://localhost:8000`, and a production build (`npm run build`, used by the Docker image) calls the same origin it is served from, because FastAPI serves the built UI. Vite reads `.env` at startup, so restart `npm run dev` after changing it.

## Run

```bash
npm run dev        # http://localhost:5173
npm run build      # production build into dist/
npm run preview    # serve the production build
npm test           # unit + integration tests (Vitest + Testing Library)
```

### Without the backend: mock API

`scripts/mock-api.mjs` is a small stand-in that follows the agreed contract. It is for UI work only, and its prices are not model output.

```bash
npm run mock-api                      # normal responses on :8000
MOCK_MODE=slow npm run mock-api       # 9 s delay, shows the "slow" notice
MOCK_MODE=error npm run mock-api      # /predict returns 500
MOCK_MODE=invalid npm run mock-api    # /predict returns 422 on "Prod. year"
MOCK_MODE=loading npm run mock-api    # /health and /predict return 503
```

PowerShell: `$env:MOCK_MODE="slow"; npm run mock-api`

## Backend contract used

| Method | Endpoint      | Use in the UI |
|--------|---------------|---------------|
| GET    | `/health`     | Status in the header (ready / loading / offline) |
| GET    | `/model-info` | Model name and version in the header and footer |
| POST   | `/predict`    | The estimate |

The request body uses the exact dataset field names (`"Prod. year"`, `"Gear box type"`, …). `Prod. year`, `Cylinders` and `Airbags` are sent as numbers; everything else as strings. Specifically:

- `Levy`: the value typed, or `"-"` when left empty (same as the dataset).
- `Engine volume`: sent as typed, e.g. `"2.0"` or `"2.0 Turbo"`. There is no separate Turbo field.
- `Mileage`: the user types a number; it is sent as `"120000 km"`.
- `Doors`: the dataset codes `04-May`, `02-Mar`, `>5` are sent unchanged. The UI shows readable labels next to the code.
- No `ID`, `Price` or `Turbo` field is sent.

Expected response: `{ predicted_price, currency, model_name, model_version }`.

**CORS:** in development the frontend calls the API from another origin (`localhost:5173`), so FastAPI's `CORSMiddleware` allows that origin (`CORS_ORIGINS`). In the Docker image the UI and API share one origin.

## Error handling

| Situation | What the user sees |
|-----------|--------------------|
| Backend unreachable (network error) | "Couldn't reach the pricing service"; header shows offline with a "Check again" link |
| Slow response (> 6 s) | Notice that it's taking longer, with a way to stop |
| No answer after 30 s / HTTP 504 | "The pricing service took too long" |
| HTTP 503 | "The model is still loading" |
| HTTP 422 / 400 | Back to the form with the rejected fields highlighted (from FastAPI's `detail[].loc`) |
| HTTP 5xx | "The pricing service ran into a problem" |
| Response without a price | "The answer came back incomplete" |

Raw server messages and stack traces are never shown.

## Client-side validation

- All fields are required except `Levy`.
- Production year: whole number between 1900 and next year.
- Engine volume: 0.1–10 litres, optional "Turbo" suffix.
- Mileage: whole number of km, 0–2,000,000 (commas and a trailing "km" are accepted).
- Cylinders: 1–16. Airbags: 0–16. Levy: whole number or empty.
- Negative values are rejected with their own message.
- Submitting with errors shows a summary at the top, highlights each field and focuses the first one.

Option lists (manufacturers, categories, fuel types, colours, models per manufacturer) come from `data/raw/car_price_prediction.csv`. Manufacturer and model also accept free text.

## Structure

```text
frontend/
├── public/favicon.svg
├── scripts/mock-api.mjs        # local stand-in backend
├── src/
│   ├── components/             # Header, StatusPill, Footer, fields, SummaryPanel, CountUp
│   ├── pages/                  # HomePage, EstimatePage, ResultPage
│   ├── services/api.js         # fetch client, timeouts, error mapping
│   ├── lib/                    # form schema/validation/payload, summary, hash router, status hook
│   ├── data/                   # option lists from the dataset, models per manufacturer
│   ├── styles/                 # global tokens + per-area CSS
│   ├── App.jsx
│   └── main.jsx
├── tests/                      # Vitest tests
├── .env.example
└── package.json
```

## Design notes

- Clean, product-style interface: soft grey background, white cards with subtle borders and shadows, one blue accent for primary actions and focus.
- Typeface: Manrope (variable), bundled locally through `@fontsource-variable/manrope`.
- Form controls: text inputs, styled native selects for the fixed option lists, and segmented toggles for two- or three-way choices. A sticky summary panel shows completion progress and the car as it is described; on tablet and mobile it becomes a bottom bar.
- Result: the price counts up on arrival; loading shows a skeleton and spinner; failures show a clear error card with a retry.
- Accessibility: labelled fields with `aria-describedby` for hints and errors, native radios behind the segmented controls, visible focus, a skip link, and focus moves to the page heading on each view. `prefers-reduced-motion` disables the entrance and count-up animations.

## Testing checklist (from the brief)

| Check | How it's covered |
|-------|------------------|
| App starts | `npm run dev` / `npm run build` |
| All 16 fields displayed | `tests/App.test.jsx` |
| Invalid input rejected | `tests/carForm.test.js`, `tests/App.test.jsx` |
| Valid request reaches backend | `tests/api.test.js` checks URL, method and exact body; run against the real backend or `npm run mock-api` |
| Prediction displayed | `tests/App.test.jsx` |
| API errors handled | `tests/api.test.js` (500/503/504/404/422/network/timeout/bad body), `tests/App.test.jsx` |
| Screen sizes | Checked manually at 390 px, 820 px and 1440 px wide |
