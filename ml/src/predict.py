
import joblib
import pandas as pd
import numpy as np
from pathlib import Path

# Load the saved model dictionary
MODEL_PATH = Path("ml/models/preprocessed_model.joblib")

saved = joblib.load(MODEL_PATH)

# Extract the actual trained pipeline
model = saved["model"]

# Example of a new car
new_car = pd.DataFrame([{
    "Levy": 1399,
    "Manufacturer": "TOYOTA",
    "Model": "Prius",
    "Prod. year": 2015,
    "Category": "Hatchback",
    "Leather interior": "Yes",
    "Fuel type": "Hybrid",
    "Engine volume": 1.8,
    "Mileage": 120000,
    "Turbo": 0,
    "Cylinders": 4.0,
    "Gear box type": "Automatic",
    "Drive wheels": "Front",
    "Doors": "04-May",
    "Wheel": "Left wheel",
    "Color": "White",
    "Airbags": 8
}])

# Generate prediction
predicted_log = model.predict(new_car)[0]

# Convert prediction back to the original price scale
predicted_price = max(0, np.expm1(predicted_log))

print(f"Predicted car price: {predicted_price:.2f}")
