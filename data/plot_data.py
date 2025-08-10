import pandas as pd
import matplotlib.pyplot as plt
import os

FORECAST_PATH = "model/forecast_results.csv"
DATA_PATH = "data/dados_finais.csv"
PLOTS_DIR = "data/plots"

def plot_forecast():
    os.makedirs(PLOTS_DIR, exist_ok=True)
    forecast = pd.read_csv(FORECAST_PATH, parse_dates=["ds"])
    df = pd.read_csv(DATA_PATH, parse_dates=["ds"])

    plt.figure(figsize=(14, 6))
    plt.plot(df["ds"], df["y"], label="Dados reais", color="black", linewidth=1)
    plt.plot(forecast["ds"], forecast["yhat"], label="Previsão", color="blue", linewidth=1.5)

    # Intervalo 80%
    plt.fill_between(
        forecast["ds"],
        forecast["yhat_lower"],
        forecast["yhat_upper"],
        color="blue",
        alpha=0.2,
        label="Intervalo 80%"
    )

    # Intervalo 95%
    plt.fill_between(
        forecast["ds"],
        forecast["yhat_lower_95"],
        forecast["yhat_upper_95"],
        color="orange",
        alpha=0.15,
        label="Intervalo 95%"
    )

    # Configurações para plotar o gráfico
    plt.title("Previsão de Fluxo de Caixa", fontsize=16)
    plt.xlabel("Data", fontsize=12)
    plt.ylabel("Fluxo de Caixa", fontsize=12)
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.6)
    save_path = os.path.join(PLOTS_DIR, "forecast_plot.png")
    plt.savefig(save_path, dpi=300, bbox_inches="tight")
    plt.show()

    print(f"Gráfico salvo em: {save_path}")

if __name__ == "__main__":
    plot_forecast()