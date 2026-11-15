"""
Cosas que usan todas las fases: la lista de empresas, cómo se cargan los
precios, cómo se crean las variables y cómo se separa entrenamiento y test.
Así, si algo cambia, se cambia en un solo sitio.
"""

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).parent
DATOS = RAIZ / "data"
RESULTADOS = RAIZ / "resultados"
RESULTADOS.mkdir(exist_ok=True)

EMPRESAS = {
    "ITX.MC": "Inditex",
    "SAN.MC": "Santander",
    "IBE.MC": "Iberdrola",
    "TEF.MC": "Telefónica",
    "REP.MC": "Repsol",
}

# Corte temporal: el modelo SOLO aprende de 2015-2022 y SOLO se evalúa en 2023-2025.
FIN_TRAIN = "2022-12-31"
INICIO_TEST = "2023-01-01"

# Las variables que ve el modelo. Todas se calculan con datos de HOY o anteriores.
VARIABLES = {
    "subida_1d": "Cuánto ha subido/bajado hoy (%)",
    "subida_3d": "Cuánto ha subido/bajado en los últimos 3 días (%)",
    "subida_5d": "Cuánto ha subido/bajado en los últimos 5 días (%)",
    "dist_media_5": "Lo lejos que está el precio de su media de 5 días (%)",
    "dist_media_20": "Lo lejos que está el precio de su media de 20 días (%)",
    "volatilidad_20": "Cuánto se ha movido la acción en los últimos 20 días (%)",
}


def cargar_precios(ticker: str) -> pd.DataFrame:
    return pd.read_csv(DATOS / f"{ticker}.csv", index_col="Date", parse_dates=True)


def crear_variables(precios: pd.DataFrame) -> pd.DataFrame:
    """Devuelve una tabla con una fila por día, las variables y el objetivo."""
    close = precios["Close"]
    rent = close.pct_change()  # rentabilidad diaria: (precio hoy / precio ayer) - 1

    df = pd.DataFrame(index=precios.index)
    df["close"] = close
    df["subida_1d"] = 100 * rent
    df["subida_3d"] = 100 * close.pct_change(3)
    df["subida_5d"] = 100 * close.pct_change(5)
    df["dist_media_5"] = 100 * (close / close.rolling(5).mean() - 1)
    df["dist_media_20"] = 100 * (close / close.rolling(20).mean() - 1)
    df["volatilidad_20"] = 100 * rent.rolling(20).std()

    # Lo que pasa MAÑANA (esto es lo que queremos adivinar, el modelo no lo ve como variable)
    df["rent_manana"] = 100 * rent.shift(-1)
    df["objetivo"] = (df["rent_manana"] > 0).astype(int)  # 1 = sube, 0 = baja o igual

    # Los primeros 20 días no tienen media de 20 días, y el último día no tiene "mañana"
    return df.dropna()


def separar(df: pd.DataFrame):
    """Separa por fechas, nunca al azar."""
    train = df.loc[:FIN_TRAIN]
    test = df.loc[INICIO_TEST:]
    # El último día de 2022 tiene como objetivo el primer día de 2023.
    # Lo quitamos para que NINGÚN dato de 2023 toque el entrenamiento.
    train = train.iloc[:-1]
    return train, test
