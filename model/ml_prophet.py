import logging
from pathlib import Path
from math import sqrt
from typing import Tuple

import numpy as np
import pandas as pd
from joblib import dump
from prophet import Prophet
from prophet.diagnostics import cross_validation, performance_metrics
from sklearn.metrics import mean_absolute_error, mean_squared_error

# ---------------------------
# Configurações e constantes
# ---------------------------
MODEL_DIR = Path("model")
DATA_DIR = Path("data")

MODEL_PATH = MODEL_DIR / "prophet_model.joblib"
FORECAST_PATH = MODEL_DIR / "forecast_results.csv"
DATA_FILE = DATA_DIR / "dados_finais.csv"

# Configura logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

# ---------------------------
# Funções principais
# ---------------------------
def load_data(path: Path = DATA_FILE) -> pd.DataFrame:
    """Carrega o dataset processado."""
    logging.info(f"Carregando dados de {path}")
    return pd.read_csv(path, parse_dates=["ds"])


def train_model(df_train: pd.DataFrame, interval_width: float = 0.80) -> Prophet:
    """Treina um modelo Prophet."""
    model = Prophet(
        interval_width=interval_width,
        weekly_seasonality=True,
        yearly_seasonality=True,
        daily_seasonality=False
    )
    model.fit(df_train)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    dump(model, MODEL_PATH)
    logging.info(f"Modelo salvo em {MODEL_PATH}")
    return model


def forecast_model(model: Prophet, periods: int, freq: str) -> pd.DataFrame:
    """Gera previsões para 80% e 95% de confiança."""
    future = model.make_future_dataframe(periods=periods, freq=freq)

    forecast_80 = model.predict(future)

    # Modelo para 95%
    model_95 = Prophet(
        interval_width=0.95,
        weekly_seasonality=True,
        yearly_seasonality=True,
        daily_seasonality=False
    )
    model_95.fit(model.history)
    forecast_95 = model_95.predict(future)

    forecast = forecast_80.copy()
    forecast["yhat_lower_95"] = forecast_95["yhat_lower"]
    forecast["yhat_upper_95"] = forecast_95["yhat_upper"]

    forecast.to_csv(FORECAST_PATH, index=False)
    logging.info(f"Previsões salvas em {FORECAST_PATH}")
    return forecast


def evaluate_model(forecast: pd.DataFrame, df_test: pd.DataFrame) -> None:
    """Avalia o desempenho do modelo."""
    forecast_test = forecast[forecast["ds"].isin(df_test["ds"])]
    y_true, y_pred = df_test["y"].values, forecast_test["yhat"].values

    rmse = sqrt(mean_squared_error(y_true, y_pred))
    mae = mean_absolute_error(y_true, y_pred)
    coverage_80 = np.mean((y_true >= forecast_test["yhat_lower"]) &
                          (y_true <= forecast_test["yhat_upper"])) * 100
    coverage_95 = np.mean((y_true >= forecast_test["yhat_lower_95"]) &
                          (y_true <= forecast_test["yhat_upper_95"])) * 100

    logging.info(f"Avaliação no conjunto de teste:")
    logging.info(f"RMSE: {rmse:.2f} | MAE: {mae:.2f}")
    logging.info(f"Cobertura 80%: {coverage_80:.2f}% | Cobertura 95%: {coverage_95:.2f}%")


def run_cross_validation(model: Prophet) -> None:
    """Executa validação cruzada e imprime métricas médias."""
    df_cv = cross_validation(model, initial="365 days", period="180 days", horizon="90 days")
    df_p = performance_metrics(df_cv)
    metrics_mean = df_p[["rmse", "mae"]].mean().to_dict()
    logging.info(f"Validação cruzada (médias): {metrics_mean}")


# ---------------------------
# Execução principal
# ---------------------------
if __name__ == "__main__":
    df = load_data()

    data_corte = pd.Timestamp("2024-12-30")
    df_train = df[df["ds"] < data_corte]
    df_test = df[df["ds"] >= data_corte]

    model = train_model(df_train)
    forecast = forecast_model(model, periods=len(df_test), freq="D")
    evaluate_model(forecast, df_test)
    run_cross_validation(model)