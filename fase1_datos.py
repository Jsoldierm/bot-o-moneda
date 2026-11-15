"""
FASE 1 - DATOS
Descarga los precios diarios de 5 empresas del IBEX 35 desde 2015
y los guarda en la carpeta data/ para usarlos en las siguientes fases.
"""

from pathlib import Path

import pandas as pd
import yfinance as yf

# Las 5 empresas. El ".MC" significa "Mercado Continuo" (la bolsa de Madrid).
EMPRESAS = {
    "ITX.MC": "Inditex",
    "SAN.MC": "Santander",
    "IBE.MC": "Iberdrola",
    "TEF.MC": "Telefónica",
    "REP.MC": "Repsol",
}

INICIO = "2015-01-01"
FIN = "2026-01-01"  # hasta finales de 2025 (el test es 2023-2025)

CARPETA = Path(__file__).parent / "data"
CARPETA.mkdir(exist_ok=True)


def descargar(ticker: str) -> pd.DataFrame:
    # auto_adjust=True: corrige los precios por dividendos y splits,
    # para que una bajada por "pago de dividendo" no parezca una pérdida real.
    df = yf.download(ticker, start=INICIO, end=FIN, auto_adjust=True, progress=False)
    # yfinance a veces devuelve columnas con dos niveles; nos quedamos con el nombre simple
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
    df.index.name = "Date"
    return df


if __name__ == "__main__":
    for ticker, nombre in EMPRESAS.items():
        df = descargar(ticker)
        df.to_csv(CARPETA / f"{ticker}.csv")

        print("=" * 60)
        print(f"{nombre} ({ticker})")
        print(f"  Días de bolsa: {len(df)}")
        print(f"  Desde {df.index.min().date()} hasta {df.index.max().date()}")
        print(f"  Precio de cierre: primero {df['Close'].iloc[0]:.2f} €, "
              f"último {df['Close'].iloc[-1]:.2f} €")
        print(f"  Huecos (valores vacíos): {int(df.isna().sum().sum())}")
        print("\n  Primeras 3 filas:")
        print(df.head(3).round(2).to_string())
        print("\n  Últimas 3 filas:")
        print(df.tail(3).round(2).to_string())

    print("\nDatos guardados en la carpeta data/")

    # Gráfica: cuánto valdrían 100 € invertidos en cada empresa el 2-1-2015.
    # Así se pueden comparar empresas con precios muy distintos (3 € vs 50 €).
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(11, 5.5))
    for ticker, nombre in EMPRESAS.items():
        close = pd.read_csv(CARPETA / f"{ticker}.csv", index_col="Date", parse_dates=True)["Close"]
        ax.plot(close.index, 100 * close / close.iloc[0], label=nombre, linewidth=1.3)
    ax.axvspan(pd.Timestamp("2023-01-01"), pd.Timestamp("2025-12-31"), color="grey", alpha=0.12)
    ax.text(pd.Timestamp("2023-02-01"), ax.get_ylim()[1] * 0.95, "Periodo de test\n(2023-2025)", fontsize=9)
    ax.axhline(100, color="black", linewidth=0.6, linestyle="--")
    ax.set_title("100 € invertidos el 2 de enero de 2015 (precios ajustados por dividendos)")
    ax.set_ylabel("Valor (€)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(CARPETA / "fase1_precios.png", dpi=120)
    print("Gráfica guardada en data/fase1_precios.png")
