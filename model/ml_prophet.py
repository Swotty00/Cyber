import pandas as pd
from prophet import Prophet
from prophet.diagnostics import cross_validation, performance_metrics
from joblib import dump
from sklearn.metrics import mean_squared_error, mean_absolute_error
import numpy as np
from math import sqrt

MODEL_PATH = "model/prophet_model.joblib"
FORECAST_PATH = "model/forecast_results.csv"

# Carrega os dados processados em processor.py
def load_data():
    df = pd.read_csv("data/dados_finais.csv", parse_dates=["ds"])
    return df

# Treina o modelo Prophet para previsão de 80%
def train_model(df_train):
    model = Prophet(
        interval_width=0.80,
        weekly_seasonality=True,
        yearly_seasonality=True,
        daily_seasonality=False
    )
    model.fit(df_train)
    dump(model, MODEL_PATH)
    print(f"--- Modelo salvo em {MODEL_PATH} ---")
    return model

# Faz a previsão do modelo para o futuro
def forecast_model(model, periods, freq):
    future = model.make_future_dataframe(periods=periods, freq=freq)
    forecast_80 = model.predict(future)

    # Previsão de 95%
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
    print(f"--- Previsão salva em {FORECAST_PATH} ---")
    return forecast

# Determina a precisão da previsão
def evaluate_model(forecast, df_test):
    forecast_test = forecast[forecast["ds"].isin(df_test["ds"])]
    y_true = df_test["y"].values
    y_pred = forecast_test["yhat"].values

    rmse = sqrt(mean_squared_error(y_true, y_pred))
    mae = mean_absolute_error(y_true, y_pred)

    coverage_80 = np.mean((y_true >= forecast_test["yhat_lower"]) &
                          (y_true <= forecast_test["yhat_upper"])) * 100
    coverage_95 = np.mean((y_true >= forecast_test["yhat_lower_95"]) &
                          (y_true <= forecast_test["yhat_upper_95"])) * 100

    print("\n--- Avaliação no conjunto de teste ---")
    print(f"RMSE: {rmse:.2f} | MAE: {mae:.2f}")
    print(f"Cobertura 80%: {coverage_80:.2f}% | Cobertura 95%: {coverage_95:.2f}%")

# Faz a validação cruzada do modelo (Explicado no Relatório)
def run_cross_validation(model):
    df_cv = cross_validation(model, initial="365 days", period="180 days", horizon="90 days")
    df_p = performance_metrics(df_cv)
    print("\n--- Validação Cruzada (médias) ---")
    print(df_p[["rmse", "mae"]].mean().to_dict())

if __name__ == "__main__":
    print("--- Carregando dados... ---")
    df = load_data()

    data_corte = "2024-12-30"
    df_train = df[df["ds"] < data_corte]
    df_test = df[df["ds"] >= data_corte]

    model = train_model(df_train)
    forecast = forecast_model(model, periods=len(df_test), freq="D")
    evaluate_model(forecast, df_test)
    run_cross_validation(model)