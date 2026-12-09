import dagshub
from mlflow import MlflowClient

# Initialize DagsHub MLflow connection
dagshub.init(
    repo_owner="Ali-Haj-Yousef",
    repo_name="used-car-price-prediction",
    mlflow=True,
)

client = MlflowClient()

MODEL_NAME = "used-car-price-model"
CHAMPION_VERSION = "2"  # Change this to your selected version

client.set_registered_model_alias(
    name=MODEL_NAME,
    alias="champion",
    version=CHAMPION_VERSION,
)

print(f"Model version {CHAMPION_VERSION} is now the champion!")
