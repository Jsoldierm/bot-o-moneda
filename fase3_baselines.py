"""
FASE 3 - COMPARAR CON REGLAS SIMPLES (BASELINES)
Compara los dos modelos de IA con 3 reglas "tontas", empresa por empresa,
en el periodo de test (2023-2025).

Las 3 reglas:
  - "Siempre sube": predice 1 todos los días.
  - "Mañana igual que hoy": si hoy subió, dice que mañana sube; si bajó, que baja.
  - "Comprar y no tocar": compras el primer día y no haces nada más.
    Como predicción equivale a decir "sube" todos los días (siempre estás dentro),
    así que sus métricas coinciden con "siempre sube". Donde se diferencia es en
    el dinero (Fase 4): no paga comisiones cada día.

Métricas (todas sobre la clase "sube"):
  - Accuracy (acierto): de todos los días, en cuántos acertó.
  - Precisión: de los días en que dijo "sube", en cuántos subió de verdad.
  - Recall (cobertura): de los días que de verdad subió, cuántos detectó.
"""

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score

from comun import EMPRESAS, RESULTADOS, cargar_precios

ESTRATEGIAS = {
    "IA - Regresión logística": "pred_logistica",
    "IA - Random forest": "pred_random_forest",
    "Regla: siempre sube": "pred_siempre_sube",
    "Regla: mañana igual que hoy": "pred_igual_que_hoy",
    "Regla: comprar y no tocar": "pred_comprar_y_no_tocar",
}


def anadir_baselines(pred: pd.DataFrame, rent_hoy: pd.Series) -> pd.DataFrame:
    pred = pred.copy()
    pred["pred_siempre_sube"] = 1
    pred["pred_igual_que_hoy"] = (rent_hoy > 0).astype(int)
    pred["pred_comprar_y_no_tocar"] = 1
    return pred


if __name__ == "__main__":
    pred = pd.read_csv(RESULTADOS / "predicciones.csv", index_col="Date", parse_dates=True)

    filas, todas = [], []
    for ticker, nombre in EMPRESAS.items():
        p = pred[pred["ticker"] == ticker]
        # Rentabilidad de HOY (para la regla "mañana igual que hoy"). La calculamos con
        # todos los precios para que el 2-1-2023 también tenga su "ayer" (30-12-2022).
        rent_hoy = cargar_precios(ticker)["Close"].pct_change().reindex(p.index)
        p = anadir_baselines(p, rent_hoy)
        todas.append(p)

        y = p["objetivo"]
        for estrategia, col in ESTRATEGIAS.items():
            yp = p[col]
            dijo_sube = yp.sum()
            filas.append({
                "empresa": nombre,
                "estrategia": estrategia,
                "accuracy": accuracy_score(y, yp),
                # Si nunca dice "sube", la precisión no se puede calcular -> NaN
                "precision": precision_score(y, yp, zero_division=np.nan) if dijo_sube else np.nan,
                "recall": recall_score(y, yp),
                "dias": len(p),
            })

    res = pd.DataFrame(filas)
    res.to_csv(RESULTADOS / "fase3_metricas.csv", index=False)
    pd.concat(todas).to_csv(RESULTADOS / "predicciones.csv")  # ahora incluye las reglas

    # Margen de error: con ~765 días, un acierto del 50% puede salir entre ~46,5% y ~53,5%
    # solo por suerte (intervalo de confianza del 95%).
    margen = 100 * 1.96 * np.sqrt(0.25 / res["dias"].iloc[0])

    pd.set_option("display.width", 140)
    for nombre in EMPRESAS.values():
        t = res[res["empresa"] == nombre].set_index("estrategia")[["accuracy", "precision", "recall"]]
        print("=" * 70)
        print(nombre)
        print((100 * t).round(1).to_string(na_rep="  —  "))

    print("=" * 70)
    print("MEDIA DE LAS 5 EMPRESAS")
    media = res.groupby("estrategia", sort=False)[["accuracy", "precision", "recall"]].mean()
    print((100 * media).round(1).to_string(na_rep="  —  "))
    print(f"\nMargen de error por suerte en cada empresa: ±{margen:.1f} puntos de accuracy")
