// Local stand-in for the FastAPI backend — for UI development only.
// It follows the agreed contract but its prices are NOT model output.
//
//   npm run mock-api                 # normal
//   MOCK_MODE=slow npm run mock-api  # 9 s delay (shows the "slow" notice)
//   MOCK_MODE=error                  # /predict -> 500
//   MOCK_MODE=invalid                # /predict -> 422 on "Prod. year"
//   MOCK_MODE=loading                # /health and /predict -> 503
//
// PowerShell: $env:MOCK_MODE="slow"; npm run mock-api

import http from 'node:http';

const PORT = Number(process.env.MOCK_PORT || 8000);
const MODE = process.env.MOCK_MODE || 'normal';
const MODEL = { model_name: 'used-car-price-model', model_version: '1' };

const REQUIRED = [
  'Levy', 'Manufacturer', 'Model', 'Prod. year', 'Category', 'Leather interior', 'Fuel type',
  'Engine volume', 'Mileage', 'Cylinders', 'Gear box type', 'Drive wheels', 'Doors', 'Wheel', 'Color', 'Airbags',
];

function send(res, status, body) {
  res.writeHead(status, {
    'Content-Type': 'application/json',
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'Content-Type, Accept',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
  });
  res.end(body === undefined ? '' : JSON.stringify(body));
}

function fakePrice(car) {
  const age = Math.max(0, 2021 - Number(car['Prod. year']));
  const km = Number(String(car.Mileage).replace(/\D/g, '')) || 0;
  const litres = parseFloat(car['Engine volume']) || 1.6;
  let price = 9000 + litres * 4200 - age * 900 - km * 0.025;
  if (/turbo/i.test(car['Engine volume'])) price *= 1.08;
  if (car['Leather interior'] === 'Yes') price *= 1.06;
  return Math.max(800, Math.round(price / 50) * 50);
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

http
  .createServer(async (req, res) => {
    if (req.method === 'OPTIONS') return send(res, 204);
    await sleep(MODE === 'slow' ? 9000 : 700);

    if (req.method === 'GET' && req.url === '/health') {
      return MODE === 'loading' ? send(res, 503, { detail: 'Model not loaded' }) : send(res, 200, { status: 'ok' });
    }
    if (req.method === 'GET' && req.url === '/model-info') return send(res, 200, MODEL);

    if (req.method === 'POST' && req.url === '/predict') {
      let raw = '';
      for await (const chunk of req) raw += chunk;
      let car;
      try {
        car = JSON.parse(raw);
      } catch {
        return send(res, 400, { detail: 'Body must be JSON' });
      }
      console.log('POST /predict', car);
      if (MODE === 'error') return send(res, 500, { detail: 'Internal Server Error' });
      if (MODE === 'loading') return send(res, 503, { detail: 'Model not loaded' });
      const missing = REQUIRED.filter((f) => !(f in car));
      if (MODE === 'invalid' || missing.length) {
        const fields = missing.length ? missing : ['Prod. year'];
        return send(res, 422, {
          detail: fields.map((f) => ({ loc: ['body', f], msg: 'Invalid value', type: 'value_error' })),
        });
      }
      return send(res, 200, { predicted_price: fakePrice(car), currency: 'USD', ...MODEL });
    }

    send(res, 404, { detail: 'Not Found' });
  })
  .listen(PORT, () => console.log(`Mock API (${MODE}) on http://localhost:${PORT}`));
