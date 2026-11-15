"""
FASE 6 - MI APORTACIÓN ORIGINAL: ¿EL "BOT" FUNCIONA IGUAL EN ÉPOCAS TRANQUILAS QUE EN ÉPOCAS MOVIDAS?

Idea: separar los días de test según la volatilidad (cuánto se ha movido la acción en los
últimos 20 días) y ver si la IA acierta más en alguna de esas épocas.

Cómo se separan:
  - Para cada empresa, los días de test se ordenan por volatilidad y se parten en 3 grupos
    del mismo tamaño (terciles): TRANQUILA, NORMAL y MOVIDA.
  - Se usa la volatilidad de los 20 días ANTERIORES, que se conoce en el momento de predecir.
    Es decir: el inversor sabría en qué época está antes de seguir al bot.
  - Esto no toca el modelo (ya está entrenado). Solo agrupa los resultados del examen.
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score

from comun import EMPRESAS, RESULTADOS

EPOCAS = ["Tranquila", "Normal", "Movida"]
ESTRATEGIAS = {
    "IA - Regresión logística": "pred_logistica",
    "IA - Random forest": "pred_random_forest",
    "Regla: siempre sube": "pred_siempre_sube",
    "Regla: mañana igual que hoy": "pred_igual_que_hoy",
}


def anadir_epoca(pred: pd.DataFrame) -> pd.DataFrame:
    pred = pred.copy()
    pred["epoca"] = pred.groupby("ticker")["volatilidad_20"].transform(
        lambda v: pd.qcut(v, 3, labels=EPOCAS).astype(str)
    )
    return pred


def margen_error(n: int) -> float:
    """Cuánto puede variar un acierto del 50 % solo por suerte (95 %), en puntos."""
    return 100 * 1.96 * np.sqrt(0.25 / n)


def tabla(df: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for epoca in EPOCAS:
        d = df[df["epoca"] == epoca]
        fila = {"epoca": epoca, "dias": len(d),
                "volatilidad_media": d["volatilidad_20"].mean(),
                "movimiento_medio": d["rent_manana"].abs().mean(),
                "pct_dias_sube": 100 * d["objetivo"].mean(),
                "margen_error": margen_error(len(d))}
        for nombre, col in ESTRATEGIAS.items():
            fila[nombre] = 100 * accuracy_score(d["objetivo"], d[col])
        # "Ventaja" de la IA: cuánto sube de media la acción los días que dice SUBE
        # menos lo que sube los días que dice BAJA. Si la IA sirviera, sería claramente positiva.
        for nombre, col in [("logística", "pred_logistica"), ("random forest", "pred_random_forest")]:
            fila[f"ventaja {nombre} (%/día)"] = (d.loc[d[col] == 1, "rent_manana"].mean()
                                                 - d.loc[d[col] == 0, "rent_manana"].mean())
        filas.append(fila)
    return pd.DataFrame(filas).set_index("epoca")


if __name__ == "__main__":
    pred = anadir_epoca(pd.read_csv(RESULTADOS / "predicciones.csv", index_col="Date", parse_dates=True))
    pd.set_option("display.width", 200)

    resultados = []
    for ticker, nombre in EMPRESAS.items():
        t = tabla(pred[pred["ticker"] == ticker])
        t.insert(0, "empresa", nombre)
        resultados.append(t)
        print("=" * 100)
        print(f"{nombre}  (margen de error por suerte: ±{t['margen_error'].iloc[0]:.1f} puntos)")
        print(t.drop(columns=["empresa", "margen_error"]).round(1).to_string())

    total = tabla(pred)
    total.insert(0, "empresa", "Las 5 juntas")
    resultados.append(total)
    print("=" * 100)
    print(f"LAS 5 EMPRESAS JUNTAS  (margen de error por suerte: ±{total['margen_error'].iloc[0]:.1f} puntos)")
    print(total.drop(columns=["empresa", "margen_error"]).round(2).to_string())
    print("\n(Comprar y vender cuesta 0,2 % en comisiones: una ventaja menor que eso no da dinero.)")

    pd.concat(resultados).reset_index().to_csv(RESULTADOS / "fase6_volatilidad.csv", index=False)
    pred[["ticker", "epoca"]].to_csv(RESULTADOS / "fase6_epocas.csv")

    # Gráfica: acierto por época (las 5 empresas juntas)
    fig, ax = plt.subplots(figsize=(10, 5.5))
    x = np.arange(len(EPOCAS))
    ancho = 0.2
    colores = ["#1f77b4", "#ff7f0e", "#d62728", "#2ca02c"]
    for i, (nombre, color) in enumerate(zip(ESTRATEGIAS, colores)):
        barras = ax.bar(x + (i - 1.5) * ancho, total[nombre], ancho, label=nombre, color=color)
        ax.bar_label(barras, fmt="%.1f", fontsize=8, padding=2)
    m = total["margen_error"].iloc[0]
    ax.axhspan(50 - m, 50 + m, color="grey", alpha=0.15, label=f"Zona de 'pura suerte' (50 ± {m:.1f})")
    ax.axhline(50, color="black", linewidth=0.7, linestyle="--")
    ax.set_xticks(x, [f"{e}\n(mov. medio {total.loc[e, 'movimiento_medio']:.1f} %/día)" for e in EPOCAS])
    ax.set_ylim(40, 62)
    ax.set_ylabel("Acierto (%)")
    ax.set_title("¿Acierta más la IA en épocas tranquilas o movidas? (test 2023-2025, 5 empresas)")
    ax.legend(fontsize=8, loc="upper left", ncols=2)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(RESULTADOS / "fase6_volatilidad.png", dpi=120)
    print("\nGráfica guardada en resultados/fase6_volatilidad.png")
