"""
FASE 6B - VALIDACIÓN Y TEST CON 2026

La pregunta: ¿y si el modelo de la Fase 2 era malo porque lo hicimos "a ojo"?
Vamos a intentar mejorarlo de forma honesta:

  1. VALIDACIÓN: entrenamos con 2015-2020 y probamos variantes mirando SOLO 2021-2022.
     El test (2023-2025) ni se toca en este paso.
  2. Elegimos la variante con mejor acierto en validación (regla fija, decidida antes).
  3. La reentrenamos con 2015-2022 y la evaluamos UNA sola vez en 2023-2025.
  4. Test totalmente nuevo: 2026 (hasta el último día disponible), con datos descargados ahora.

Así sabemos si "ajustar el modelo" sirve de verdad o solo nos engaña.
"""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from comun import DATOS, EMPRESAS, RESULTADOS, VARIABLES, cargar_precios, crear_variables
from fase4_simulador import CAPITAL, simular

warnings.filterwarnings("ignore")

DATOS_2026 = DATOS / "2026"
DATOS_2026.mkdir(exist_ok=True)
IBEX = "^IBEX"

# ---------------------------------------------------------------- 1. DATOS


def descargar(ticker: str, inicio: str, fin: str | None, destino: Path) -> pd.DataFrame:
    """Descarga una vez y guarda el CSV; si ya existe, lo reutiliza (resultados repetibles)."""
    if not destino.exists():
        df = yf.download(ticker, start=inicio, end=fin, auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
        df.index.name = "Date"
        df.to_csv(destino)
    return pd.read_csv(destino, index_col="Date", parse_dates=True)


def cargar_todo():
    ibex_hist = descargar(IBEX, "2015-01-01", "2026-01-01", DATOS / "IBEX.csv")
    # 2026: empezamos en 2025 para tener los 50 días previos que necesitan las medias
    ibex_26 = descargar(IBEX, "2025-01-01", None, DATOS_2026 / "IBEX.csv")
    precios_26 = {t: descargar(t, "2025-01-01", None, DATOS_2026 / f"{t}.csv") for t in EMPRESAS}
    return ibex_hist, ibex_26, precios_26


# ---------------------------------------------------------------- 2. VARIABLES NUEVAS

VARIABLES_NUEVAS = {
    "subida_20d": "Subida del último mes (%)",
    "dist_media_50": "Lo lejos que está el precio de su media de 50 días (%)",
    "volumen_rel_20": "Volumen de hoy comparado con su media de 20 días",
    "ibex_subida_1d": "Cuánto subió hoy el IBEX 35 entero (%)",
    "ibex_subida_5d": "Cuánto subió el IBEX 35 en 5 días (%)",
    "ibex_volatilidad_20": "Nervios del IBEX 35 en los últimos 20 días (%)",
}
BASE = list(VARIABLES)
CONJUNTOS = {
    "Base (6 de la Fase 2)": BASE,
    "Base + tendencia larga": BASE + ["subida_20d", "dist_media_50"],
    "Base + volumen": BASE + ["volumen_rel_20"],
    "Base + mercado (IBEX)": BASE + ["ibex_subida_1d", "ibex_subida_5d", "ibex_volatilidad_20"],
    "Todas (12)": BASE + list(VARIABLES_NUEVAS),
}


def variables_ampliadas(precios: pd.DataFrame, ibex: pd.DataFrame) -> pd.DataFrame:
    df = crear_variables(precios)
    close, vol = precios["Close"], precios["Volume"].replace(0, np.nan)
    ex = pd.DataFrame(index=precios.index)
    ex["subida_20d"] = 100 * close.pct_change(20)
    ex["dist_media_50"] = 100 * (close / close.rolling(50).mean() - 1)
    ex["volumen_rel_20"] = vol / vol.rolling(20).mean()
    ib = ibex["Close"].reindex(precios.index).ffill()
    r_ib = ib.pct_change()
    ex["ibex_subida_1d"] = 100 * r_ib
    ex["ibex_subida_5d"] = 100 * ib.pct_change(5)
    ex["ibex_volatilidad_20"] = 100 * r_ib.rolling(20).std()
    return df.join(ex).replace([np.inf, -np.inf], np.nan).dropna()


# ---------------------------------------------------------------- 3. MODELOS A PROBAR

AJUSTES = {
    "Logística muy prudente (C=0,01)": lambda: make_pipeline(
        StandardScaler(), LogisticRegression(C=0.01, max_iter=1000)),
    "Logística normal (C=1)": lambda: make_pipeline(
        StandardScaler(), LogisticRegression(C=1.0, max_iter=1000)),
    "Random forest pequeño (prof. 3)": lambda: RandomForestClassifier(
        n_estimators=200, max_depth=3, min_samples_leaf=100, random_state=42, n_jobs=-1),
    "Random forest medio (prof. 4)": lambda: RandomForestClassifier(
        n_estimators=200, max_depth=4, min_samples_leaf=50, random_state=42, n_jobs=-1),
    "Random forest grande (prof. 6)": lambda: RandomForestClassifier(
        n_estimators=200, max_depth=6, min_samples_leaf=20, random_state=42, n_jobs=-1),
}
MODOS = ["Un modelo por empresa", "Un modelo con las 5 juntas"]


def entrenar_y_predecir(cols, fabrica, modo, trains: dict, tests: dict) -> dict:
    """Devuelve {ticker: predicciones 0/1} para cada periodo de test."""
    preds = {}
    if modo == "Un modelo con las 5 juntas":
        todo = pd.concat(trains.values())
        m = fabrica().fit(todo[cols], todo["objetivo"])
        for t, d in tests.items():
            preds[t] = pd.Series(m.predict(d[cols]), index=d.index)
    else:
        for t, d in tests.items():
            m = fabrica().fit(trains[t][cols], trains[t]["objetivo"])
            preds[t] = pd.Series(m.predict(d[cols]), index=d.index)
    return preds


def hasta(df, fin):
    """Datos hasta 'fin', quitando el último día (su objetivo cae fuera del tramo)."""
    return df.loc[:fin].iloc[:-1]


def acierto_medio(preds: dict, tests: dict) -> float:
    return np.mean([accuracy_score(tests[t]["objetivo"], preds[t]) for t in tests])


# ---------------------------------------------------------------- 4. EVALUACIÓN


def evaluar(nombre, preds: dict, tests: dict, fila: dict, sufijo: str, dinero: bool = True):
    accs = [accuracy_score(tests[t]["objetivo"], preds[t]) for t in tests]
    fila[f"acierto {sufijo}"] = 100 * np.mean(accs)
    if dinero:
        fila[f"€ {sufijo}"] = sum(simular(preds[t], tests[t]["rent_manana"])[0].iloc[-1] for t in tests)
    for t, a in zip(tests, accs):
        fila[f"{EMPRESAS[t]} {sufijo}"] = 100 * a
    return fila


if __name__ == "__main__":
    ibex_hist, ibex_26, precios_26 = cargar_todo()
    hist = {t: variables_ampliadas(cargar_precios(t), ibex_hist) for t in EMPRESAS}
    ultimo = max(precios_26[t].index.max() for t in EMPRESAS).date()

    # ---------- PASO 1: VALIDACIÓN (train 2015-2020, validación 2021-2022)
    train_v = {t: hasta(d, "2020-12-31") for t, d in hist.items()}
    val = {t: hasta(d, "2022-12-31").loc["2021-01-01":] for t, d in hist.items()}
    assert all(train_v[t].index.max() < val[t].index.min() for t in EMPRESAS)

    filas = []
    for conj, cols in CONJUNTOS.items():
        for ajuste, fabrica in AJUSTES.items():
            for modo in MODOS:
                p = entrenar_y_predecir(cols, fabrica, modo, train_v, val)
                filas.append({"variables": conj, "modelo": ajuste, "modo": modo,
                              "acierto_validacion": 100 * acierto_medio(p, val),
                              "pct_dice_sube": 100 * np.mean([p[t].mean() for t in val])})
    tabla_val = pd.DataFrame(filas).sort_values("acierto_validacion", ascending=False)
    tabla_val.to_csv(RESULTADOS / "fase6b_validacion.csv", index=False)

    siempre_val = 100 * np.mean([val[t]["objetivo"].mean() for t in val])
    n_val = sum(len(v) for v in val.values())
    margen_val = 100 * 1.96 * np.sqrt(0.25 / n_val)
    pd.set_option("display.width", 200)
    print("=" * 100)
    print(f"PASO 1 - VALIDACIÓN 2021-2022: {len(filas)} combinaciones probadas")
    print(f"Referencia 'siempre sube' en validación: {siempre_val:.1f}%  |  margen por suerte ±{margen_val:.1f}")
    print("\nLas 10 mejores:")
    print(tabla_val.head(10).round(1).to_string(index=False))
    print("\nLas 5 peores:")
    print(tabla_val.tail(5).round(1).to_string(index=False))
    print("\nMedia por conjunto de variables:")
    print(tabla_val.groupby("variables")["acierto_validacion"].mean().round(1).sort_values(ascending=False).to_string())
    print("\nMedia por modelo:")
    print(tabla_val.groupby("modelo")["acierto_validacion"].mean().round(1).sort_values(ascending=False).to_string())
    print("\nMedia por modo:")
    print(tabla_val.groupby("modo")["acierto_validacion"].mean().round(1).to_string())

    # ¿Cuánto acertaría la MEJOR de 50 monedas al azar? (si pruebas muchas cosas, alguna
    # parece buena por pura suerte). Simulación aproximada: 2.000 repeticiones.
    rng = np.random.default_rng(0)
    y_val = np.concatenate([val[t]["objetivo"].values for t in val])
    mejores = []
    for _ in range(2000):
        monedas = rng.random((len(filas), len(y_val))) < 0.5       # 50 estrategias al azar
        mejores.append((monedas == y_val).mean(axis=1).max())      # nos quedamos la mejor
    print(f"\nComprobación: la mejor de {len(filas)} MONEDAS al azar acierta de media "
          f"{100*np.mean(mejores):.1f}% en validación")

    mejor = tabla_val.iloc[0]
    print(f"\nELEGIDO: {mejor['variables']} | {mejor['modelo']} | {mejor['modo']} "
          f"({mejor['acierto_validacion']:.1f}% en validación)")

    # ---------- PASO 2 y 3: reentrenar con 2015-2022 y evaluar en 2023-2025 y 2026
    train_f = {t: hasta(d, "2022-12-31") for t, d in hist.items()}
    test_23 = {t: d.loc["2023-01-01":] for t, d in hist.items()}
    test_26 = {t: variables_ampliadas(precios_26[t], ibex_26).loc["2026-01-01":] for t in EMPRESAS}

    # Modelo original (Fase 2): mismas variables, ajustes y filas que entonces
    orig_train = {t: hasta(crear_variables(cargar_precios(t)), "2022-12-31") for t in EMPRESAS}
    orig_23 = {t: crear_variables(cargar_precios(t)).loc["2023-01-01":] for t in EMPRESAS}
    orig_26 = {t: crear_variables(precios_26[t]).loc["2026-01-01":] for t in EMPRESAS}
    originales = {
        "IA original - Regresión logística": lambda: make_pipeline(
            StandardScaler(), LogisticRegression(max_iter=1000)),
        "IA original - Random forest": lambda: RandomForestClassifier(
            n_estimators=300, max_depth=4, min_samples_leaf=50, random_state=42, n_jobs=-1),
    }

    final = []
    guardar_26 = {t: orig_26[t][["close", "rent_manana", "objetivo", "volatilidad_20"]].copy() for t in EMPRESAS}
    for (nombre, fab), clave in zip(originales.items(), ["logistica", "random_forest"]):
        fila = {"estrategia": nombre}
        evaluar(nombre, entrenar_y_predecir(BASE, fab, MODOS[0], orig_train, orig_23), orig_23, fila, "2023-25")
        p_26 = entrenar_y_predecir(BASE, fab, MODOS[0], orig_train, orig_26)
        evaluar(nombre, p_26, orig_26, fila, "2026")
        final.append(fila)
        # Para la app: guardamos predicción y probabilidad de 2026 (mismo modelo, mismos datos)
        for t in EMPRESAS:
            m = fab().fit(orig_train[t][BASE], orig_train[t]["objetivo"])
            assert (m.predict(orig_26[t][BASE]) == p_26[t].values).all()
            guardar_26[t][f"pred_{clave}"] = p_26[t]
            guardar_26[t][f"prob_{clave}"] = m.predict_proba(orig_26[t][BASE])[:, 1]

    cols_m, fab_m = CONJUNTOS[mejor["variables"]], AJUSTES[mejor["modelo"]]
    fila = {"estrategia": "IA mejorada con validación"}
    p23 = entrenar_y_predecir(cols_m, fab_m, mejor["modo"], train_f, test_23)
    p26 = entrenar_y_predecir(cols_m, fab_m, mejor["modo"], train_f, test_26)
    evaluar("mejorada", p23, test_23, fila, "2023-25")
    evaluar("mejorada", p26, test_26, fila, "2026")
    fila["pct_dice_sube 2023-25"] = 100 * np.mean([p23[t].mean() for t in p23])
    fila["pct_dice_sube 2026"] = 100 * np.mean([p26[t].mean() for t in p26])
    final.append(fila)

    # Reglas simples (con los mismos días que el modelo original)
    def igual_que_hoy(tests, fuente):
        return {t: (fuente[t]["Close"].pct_change().reindex(tests[t].index) > 0).astype(int) for t in tests}

    for nombre, f23, f26 in [
        ("Siempre sube (= comprar y no tocar)",
         {t: pd.Series(1, index=d.index) for t, d in orig_23.items()},
         {t: pd.Series(1, index=d.index) for t, d in orig_26.items()}),
        ("Mañana igual que hoy",
         igual_que_hoy(orig_23, {t: cargar_precios(t) for t in EMPRESAS}),
         igual_que_hoy(orig_26, precios_26)),
    ]:
        fila = {"estrategia": nombre}
        evaluar(nombre, f23, orig_23, fila, "2023-25")
        evaluar(nombre, f26, orig_26, fila, "2026")
        final.append(fila)
        clave = "comprar_y_no_tocar" if nombre.startswith("Siempre") else "igual_que_hoy"
        for t in EMPRESAS:
            guardar_26[t][f"pred_{clave}"] = f26[t]

    # ---------- Archivos para la app (solo guardan lo ya calculado; no cambian ningún número)
    for t in EMPRESAS:
        guardar_26[t]["pred_mejorada"] = p26[t].reindex(guardar_26[t].index)
        guardar_26[t].insert(0, "ticker", t)
    pd.concat(guardar_26.values()).to_csv(RESULTADOS / "fase6b_predicciones_2026.csv")
    mej_23 = pd.concat([pd.DataFrame({"ticker": t, "pred_mejorada": p23[t]}) for t in EMPRESAS])
    mej_23.to_csv(RESULTADOS / "fase6b_mejorada_2023_25.csv")
    pd.Series({
        "combinaciones": len(filas), "mejor_validacion": float(mejor["acierto_validacion"]),
        "mejor_moneda": 100 * float(np.mean(mejores)), "siempre_sube_validacion": float(siempre_val),
        "margen_validacion": float(margen_val), "elegido_variables": mejor["variables"],
        "elegido_modelo": mejor["modelo"], "elegido_modo": mejor["modo"],
        "ultimo_dia_2026": str(ultimo),
        "margen_2023_25": 100 * 1.96 * np.sqrt(0.25 / sum(len(d) for d in orig_23.values())),
        "margen_2026": 100 * 1.96 * np.sqrt(0.25 / sum(len(d) for d in orig_26.values())),
    }).to_json(RESULTADOS / "fase6b_resumen.json", force_ascii=False, indent=1)

    res = pd.DataFrame(final).set_index("estrategia")
    res.to_csv(RESULTADOS / "fase6b_final.csv")
    dias_26 = len(orig_26["SAN.MC"])
    margen_23 = 100 * 1.96 * np.sqrt(0.25 / sum(len(d) for d in orig_23.values()))
    margen_26 = 100 * 1.96 * np.sqrt(0.25 / sum(len(d) for d in orig_26.values()))

    print("\n" + "=" * 100)
    print(f"PASO 2-4 - RESULTADO FINAL (2026 = del 2-1-2026 al {ultimo}, {dias_26} días por empresa)")
    print(f"Margen por suerte (5 empresas juntas): ±{margen_23:.1f} en 2023-25, ±{margen_26:.1f} en 2026")
    print(f"'€' = lo que valen 5.000 € (1.000 por empresa) al final, con comisión del 0,1 %")
    print(res[["acierto 2023-25", "€ 2023-25", "acierto 2026", "€ 2026"]].round(1).to_string())
    print("\nAcierto 2026 por empresa:")
    print(res[[f"{n} 2026" for n in EMPRESAS.values()]].round(1).to_string())
    print(f"\nLa IA mejorada dice 'sube' el {final[2]['pct_dice_sube 2023-25']:.0f}% de los días "
          f"en 2023-25 y el {final[2]['pct_dice_sube 2026']:.0f}% en 2026")
