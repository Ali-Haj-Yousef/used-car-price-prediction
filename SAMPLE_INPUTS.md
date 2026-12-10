# Sample inputs

Live app: <https://used-car-price-prediction-x2yo.onrender.com>

The app runs on Render's free plan and sleeps when idle: the **first request after a
pause can take about 50 seconds** while it starts and loads the model. Later requests
are fast.

## Try it in the web app

1. Open the URL above and click **Estimate a car's price**.
2. Fill in one of the cars below and submit.
3. The result page shows the estimated price in USD, the model name and the model
   **version** served (also shown at the top right: "Model vN").

## Try it with the API

`POST /predict` with a JSON body; field names must match exactly (spaces and
capitals included). Interactive docs: `/docs`. Loaded model: `/model-info`.

```bash
curl -X POST https://used-car-price-prediction-x2yo.onrender.com/predict \
  -H "Content-Type: application/json" \
  -d @car.json
```

Every successful response has this shape:

```json
{"predicted_price": 12345.6, "currency": "USD",
 "model_name": "used-car-price-model", "model_version": "2"}
```

### 1. Lexus RX 450, 2010 (real listing, price in the dataset: 13,328 USD)

```json
{
  "Levy": "1399", "Manufacturer": "LEXUS", "Model": "RX 450", "Prod. year": 2010,
  "Category": "Jeep", "Leather interior": "Yes", "Fuel type": "Hybrid",
  "Engine volume": "3.5", "Mileage": "186005 km", "Cylinders": 6,
  "Gear box type": "Automatic", "Drive wheels": "4x4", "Doors": "04-May",
  "Wheel": "Left wheel", "Color": "Silver", "Airbags": 12
}
```

### 2. Chevrolet Equinox, 2011 (real listing, price in the dataset: 16,621 USD)

```json
{
  "Levy": "1018", "Manufacturer": "CHEVROLET", "Model": "Equinox", "Prod. year": 2011,
  "Category": "Jeep", "Leather interior": "No", "Fuel type": "Petrol",
  "Engine volume": "3", "Mileage": "192000 km", "Cylinders": 6,
  "Gear box type": "Tiptronic", "Drive wheels": "4x4", "Doors": "04-May",
  "Wheel": "Left wheel", "Color": "Black", "Airbags": 8
}
```

### 3. Toyota Camry, 2018 (typical car, from the project brief)

```json
{
  "Levy": "765", "Manufacturer": "TOYOTA", "Model": "Camry", "Prod. year": 2018,
  "Category": "Sedan", "Leather interior": "Yes", "Fuel type": "Petrol",
  "Engine volume": "2.5", "Mileage": "120000 km", "Cylinders": 4,
  "Gear box type": "Automatic", "Drive wheels": "Front", "Doors": "04-May",
  "Wheel": "Left wheel", "Color": "Black", "Airbags": 8
}
```

### 4. Edge case: no levy, turbo engine

`Levy` is `"-"` (missing) and `Engine volume` contains "Turbo"; the backend turns
these into a missing value and a `Turbo = 1` feature.

```json
{
  "Levy": "-", "Manufacturer": "HYUNDAI", "Model": "Sonata", "Prod. year": 2015,
  "Category": "Sedan", "Leather interior": "Yes", "Fuel type": "Petrol",
  "Engine volume": "2.0 Turbo", "Mileage": "95000 km", "Cylinders": 4,
  "Gear box type": "Automatic", "Drive wheels": "Front", "Doors": "04-May",
  "Wheel": "Left wheel", "Color": "White", "Airbags": 10
}
```

### 5. Invalid input (rejected)

A request with missing fields returns **HTTP 422** with the list of problems, and the
web form blocks it before sending:

```json
{"Manufacturer": "TOYOTA", "Model": "Camry"}
```
