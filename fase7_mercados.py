"""
FASE 7 · Precios del IBEX 35 y del S&P 500 para el juego de la pestaña Aprende.

Descarga con yfinance (igual que la Fase 1) los precios ajustados desde finales de 2022 y los guarda en
data/mercados/. El juego carga todas las empresas que encuentre ahí: así puedes invertir en cualquiera,
no solo en las 5 del proyecto. La IA sigue jugando solo con sus 5 empresas.

- IBEX 35: lista de abajo (la composición cambia con el tiempo; puedes editarla).
- S&P 500: la lista se descarga al ejecutar (tabla pública del repositorio datasets/s-and-p-500-companies).
- Cambio EUR/USD (EURUSD=X): para pasar a euros las acciones de EE. UU.

Uso (una sola vez, con internet; tarda unos minutos):  python fase7_mercados.py
"""

from pathlib import Path

import pandas as pd
import yfinance as yf

INICIO = "2022-09-01"   # unos meses antes: las variables necesitan 20 días previos
DESTINO = Path("data/mercados")
LISTA_SP500 = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"

IBEX35 = {
    "ACS.MC": "ACS", "ACX.MC": "Acerinox", "AENA.MC": "Aena", "AMS.MC": "Amadeus", "ANA.MC": "Acciona",
    "ANE.MC": "Acciona Energía", "BBVA.MC": "BBVA", "BKT.MC": "Bankinter", "CABK.MC": "CaixaBank",
    "CLNX.MC": "Cellnex", "COL.MC": "Colonial", "ELE.MC": "Endesa", "ENG.MC": "Enagás", "FDR.MC": "Fluidra",
    "FER.MC": "Ferrovial", "GRF.MC": "Grifols", "IAG.MC": "IAG", "IDR.MC": "Indra", "LOG.MC": "Logista",
    "MAP.MC": "Mapfre", "MRL.MC": "Merlin Properties", "MTS.MC": "ArcelorMittal", "NTGY.MC": "Naturgy",
    "PUIG.MC": "Puig", "RED.MC": "Redeia", "ROVI.MC": "Rovi", "SAB.MC": "Banco Sabadell", "SCYR.MC": "Sacyr",
    "SLR.MC": "Solaria", "UNI.MC": "Unicaja",
    # Inditex, Santander, Iberdrola, Telefónica y Repsol ya están en data/ (Fase 1)
}


def cierres(tickers: list[str]) -> pd.DataFrame:
    """Precios de cierre ajustados de muchos tickers, en bloques de 100 (más rápido que uno a uno)."""
    partes = []
    for k in range(0, len(tickers), 100):
        bloque = tickers[k:k + 100]
        df = yf.download(bloque, start=INICIO, auto_adjust=True, progress=False, threads=True)
        c = df["Close"] if isinstance(df.columns, pd.MultiIndex) else df[["Close"]].rename(columns={"Close": bloque[0]})
        partes.append(c)
        print(f"  {min(k + 100, len(tickers))}/{len(tickers)}")
    return pd.concat(partes, axis=1).dropna(axis=1, how="all")


def main():
    DESTINO.mkdir(parents=True, exist_ok=True)
    sp = pd.read_csv(LISTA_SP500)
    sp500 = {s.replace(".", "-"): n for s, n in zip(sp["Symbol"], sp["Security"])}   # BRK.B -> BRK-B en Yahoo

    print("IBEX 35…")
    ibex = cierres(list(IBEX35))
    print("S&P 500…")
    usa = cierres(list(sp500))
    print("Cambio EUR/USD…")
    fx = yf.download("EURUSD=X", start=INICIO, auto_adjust=True, progress=False)["Close"]
    fx = (fx.iloc[:, 0] if isinstance(fx, pd.DataFrame) else fx).rename("Close")

    ibex.to_csv(DESTINO / "cierres_ibex35.csv")
    usa.to_csv(DESTINO / "cierres_sp500.csv")
    fx.to_csv(DESTINO / "eurusd.csv")
    nombres = ([(t, n, "IBEX 35") for t, n in IBEX35.items() if t in ibex.columns]
               + [(t, n, "S&P 500") for t, n in sp500.items() if t in usa.columns])
    pd.DataFrame(nombres, columns=["ticker", "nombre", "mercado"]).to_csv(DESTINO / "nombres.csv", index=False)
    print(f"\nGuardado en {DESTINO}/: {ibex.shape[1]} del IBEX 35 y {usa.shape[1]} del S&P 500.")


if __name__ == "__main__":
    main()
