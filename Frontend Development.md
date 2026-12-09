# Teammate Task — Frontend Development
## Used Car Price Prediction Project

### 1. Project overview

We are building a web application that predicts the selling price of a used car using a trained Machine Learning model.

The application will allow users to enter a car's specifications, submit them to our backend API, and receive an estimated selling price.

**Your responsibility:** Build the complete frontend and integrate it with the backend API.

**Technology:** React with Vite, JavaScript, and CSS. You may use a UI library if it helps, but keep the application simple and maintainable.

### 2. Main application requirements

Build a clean, responsive interface with the following sections:

#### A. Home page

- Display the project name: Used Car Price Prediction.
- Add a short description explaining what the application does.
- Provide a clear button to start a prediction.
- Use a professional and simple design.

#### B. Car information form

Create a form that collects the following 16 fields:

| Field | Expected input |
|---|---|
| Levy | Text or number; allow `-` or an empty value |
| Manufacturer | Text or dropdown |
| Model | Text |
| Prod. year | Year |
| Category | Text or dropdown |
| Leather interior | Yes/No |
| Fuel type | Text or dropdown |
| Engine volume | Text, e.g. `2.0` or `2.0 Turbo` |
| Mileage | Text or number, e.g. `120000 km` |
| Cylinders | Number |
| Gear box type | Text or dropdown |
| Drive wheels | Text or dropdown |
| Doors | Text or dropdown |
| Wheel | Text or dropdown |
| Color | Text or dropdown |
| Airbags | Number |

Important:
- All 16 fields must be included.
- Do not ask the user for `Turbo`. The backend extracts it from `Engine volume`.
- Do not ask the user for the car's price. That is what the model predicts.
- Do not send an `ID` field.
- Preserve the exact field names in the API request, including spaces and capitalization.

For `Doors`, the dataset contains values such as `04-May`, `02-Mar`, and `>5`. Do not silently replace these with different values.

#### C. Form validation

Implement basic frontend validation:

- Required fields must not be empty, except `Levy`, which can be missing.
- Numeric fields must contain valid numbers.
- Production year must be reasonable.
- Mileage, engine volume, cylinders, and airbags must not accept invalid negative values.
- Display clear validation messages.
- Prevent submission when the form contains invalid data.

#### D. Prediction result

After the user submits the form:

1. Send the information to the backend.
2. Display a loading indicator while waiting.
3. Display the predicted car price when the API responds.
4. Display the currency as USD.
5. Display the model version returned by the backend.
6. Provide a button to make another prediction.

Example result:

**Estimated car price: $18,500**

Model: `used-car-price-model`

Version: `1`

The price and version above are illustrative only. Display the actual values returned by the API.

#### E. Error handling

The application should handle:

- Backend unavailable.
- Invalid input.
- Failed prediction.
- Unexpected server errors.
- Slow API responses.

Show understandable messages instead of exposing raw technical errors to the user.

### 3. Backend integration

The backend will expose these endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Check whether the backend and model are ready |
| GET | `/model-info` | Get the loaded model name and version |
| POST | `/predict` | Submit car details and receive a prediction |

The frontend should use the following API request format.

**POST `/predict`**

```json
{
  "Levy": "765",
  "Manufacturer": "TOYOTA",
  "Model": "Camry",
  "Prod. year": 2018,
  "Category": "Sedan",
  "Leather interior": "Yes",
  "Fuel type": "Petrol",
  "Engine volume": "2.5",
  "Mileage": "120000 km",
  "Cylinders": 4,
  "Gear box type": "Automatic",
  "Drive wheels": "Front",
  "Doors": "04-May",
  "Wheel": "Left wheel",
  "Color": "Black",
  "Airbags": 8
}
```

Expected response:

```json
{
  "predicted_price": 18500.0,
  "currency": "USD",
  "model_name": "used-car-price-model",
  "model_version": "1"
}
```

The backend may run locally during development. Use an environment variable for the API base URL instead of hardcoding it throughout the application.

For example:

```text
VITE_API_URL=http://localhost:8000
```

The backend developer will confirm the final contract before integration. Do not invent additional API fields.

### 4. Design requirements

The interface should be:

- Professional and modern.
- Responsive on desktop, tablet, and mobile.
- Easy to navigate.
- Simple enough for a user without technical knowledge.
- Consistent in colors, spacing, typography, and buttons.

You can choose the design, but prioritize usability over unnecessary animations or complicated features.

### 5. Project structure

Keep your work inside the `frontend/` directory:

```text
frontend/
├── public/
├── src/
│   ├── components/
│   ├── pages/
│   ├── services/
│   ├── styles/
│   ├── App.jsx
│   └── main.jsx
├── .env.example
├── package.json
└── README.md
```

You may adjust the structure if necessary.

### 6. Testing

At minimum, verify:

- The application starts successfully.
- The form displays all required fields.
- Invalid inputs are rejected.
- A valid request reaches the backend.
- A successful prediction is displayed correctly.
- API errors are handled properly.
- The layout works on different screen sizes.

### 7. Git workflow

Create your own feature branch:

```bash
git checkout dev
git pull origin dev
git checkout -b feature/web-frontend
```

Work only on the frontend files.

Commit your changes regularly with meaningful messages, for example:

```bash
git add frontend/
git commit -m "Build frontend car prediction form"
git push -u origin feature/web-frontend
```

Then open a Pull Request:

`feature/web-frontend` → `dev`

Do not push directly to `main`, `staging`, or `dev`.

### 8. Final deliverables

Before considering the task complete, provide:

- A working React frontend.
- The complete car information form.
- Frontend validation.
- Successful integration with the FastAPI backend.
- Prediction result display.
- Loading and error states.
- Responsive styling.
- A `frontend/README.md` explaining installation and execution.
- A `.env.example` showing the required API URL variable.

### 9. Coordination

We will develop the frontend and backend in parallel.

The backend developer is responsible for:
- FastAPI implementation.
- MLflow model loading.
- Prediction logic.
- Backend validation and tests.
- API availability.

The frontend developer is responsible for:
- React interface.
- Form and client-side validation.
- API requests.
- Displaying prediction results.
- Frontend error handling.

Keep the API contract consistent between both sides. If you need a change to the request or response format, discuss it with the backend developer before implementing it.

**Main objective:** Deliver a professional frontend that communicates successfully with our Machine Learning backend and allows a user to obtain a used car price prediction.
