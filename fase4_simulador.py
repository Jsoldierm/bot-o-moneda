"""
FASE 4 - SIMULADOR DE 1.000 €
Cuánto valdrían 1.000 € en el periodo de test (2023-2025) siguiendo cada estrategia.

Cómo funciona, día a día (al cierre de la bolsa):
  - La estrategia dice "mañana sube" -> si no tengo acciones, COMPRO; si ya tengo, me quedo.
  - La estrategia dice "mañana baja" -> si tengo acciones, VENDO; si no, me quedo en efectivo.
  - Al día siguiente, si estoy dentro, mi dinero sube o baja igual que la acción.
  - Cada compra o venta cuesta un 0,1 % de lo que muevo (comisión del bróker).
  - El último día se vende todo para ver el dinero real en el bolsillo (también con comisión).

"Comprar y no tocar": compra el primer día, vende el último. Solo paga 2 comisiones.
Nota: "siempre sube" en dinero es exactamente lo mismo que "comprar y no tocar"
(compra el primer día y nunca vende), así que no se repite.
"""

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from comun import EMPRESAS, RESULTADOS

CAPITAL = 1000.0
COMISION = 0.001  # 0,1 %

ESTRATEGIAS = {
    "IA - Regresión logística": "pred_logistica",
    "IA - Random forest": "pred_random_forest",
    "Regla: mañana igual que hoy": "pred_igual_que_hoy",
    "Comprar y no tocar": "pred_comprar_y_no_tocar",
}


def simular(senal: pd.Series, rent_manana: pd.Series, comision: float = COMISION):
    """
    senal: 1/0 por día (la predicción hecha al cierre de ese día).
    rent_manana: rentabilidad (en %) del día siguiente.
    Devuelve la evolución del dinero (una fila por día) y el número de operaciones.
    """
    dinero = CAPITAL
    dentro = False
    operaciones = 0
    valores = []
    for s, r in zip(senal, rent_manana):
        if s == 1 and not dentro:       # comprar
            dinero *= 1 - comision
            dentro, operaciones = True, operaciones + 1
        elif s == 0 and dentro:         # vender
            dinero *= 1 - comision
            dentro, operaciones = False, operaciones + 1
        if dentro:
            dinero *= 1 + r / 100       # el dinero se mueve con la acción
        valores.append(dinero)
    if dentro:                          # vender todo al final
        dinero *= 1 - comision
        operaciones += 1
        valores[-1] = dinero
    # El valor de cada fila es el dinero al cierre del día SIGUIENTE
    fechas = rent_manana.index
    return pd.Series(valores, index=fechas), operaciones


if __name__ == "__main__":
    pred = pd.read_csv(RESULTADOS / "predicciones.csv", index_col="Date", parse_dates=True)

    filas, curvas = [], []
    fig, ejes = plt.subplots(3, 2, figsize=(13, 11))
    ejes = ejes.flatten()

    for i, (ticker, nombre) in enumerate(EMPRESAS.items()):
        p = pred[pred["ticker"] == ticker]
        if "pred_comprar_y_no_tocar" not in p:
            raise SystemExit("Ejecuta antes fase3_baselines.py")
        ax = ejes[i]
        for estrategia, col in ESTRATEGIAS.items():
            curva, ops = simular(p[col], p["rent_manana"])
            sin_com, _ = simular(p[col], p["rent_manana"], comision=0)
            final = curva.iloc[-1]
            filas.append({
                "empresa": nombre, "estrategia": estrategia,
                "final_eur": final, "ganancia_pct": 100 * (final / CAPITAL - 1),
                "operaciones": ops, "final_sin_comision_eur": sin_com.iloc[-1],
                "dias_invertido_pct": 100 * p[col].mean(),
            })
            curvas.append(pd.DataFrame({"ticker": ticker, "estrategia": estrategia, "valor": curva}))
            ax.plot(curva.index, curva, label=estrategia,
                    linewidth=2.2 if estrategia == "Comprar y no tocar" else 1.2)
        ax.axhline(CAPITAL, color="black", linewidth=0.6, linestyle="--")
        ax.set_title(nombre)
        ax.grid(alpha=0.3)
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ejes[0].legend(fontsize=8)

    res = pd.DataFrame(filas)

    # Último panel: total con 1.000 € en cada empresa
    total = res.groupby("estrategia", sort=False)["final_eur"].sum()
    ax = ejes[-1]
    barras = ax.barh(total.index[::-1], total.values[::-1],
                     color=["#d62728", "#2ca02c", "#ff7f0e", "#1f77b4"])
    ax.axvline(5 * CAPITAL, color="black", linewidth=0.6, linestyle="--")
    ax.bar_label(barras, labels=[f"{v:,.0f} €".replace(",", ".") for v in total.values[::-1]], padding=3)
    ax.set_xlim(0, total.max() * 1.25)
    ax.set_title("Total: 5.000 € (1.000 € en cada empresa)")

    fig.suptitle("1.000 € en 2023-2025 siguiendo cada estrategia (comisión 0,1 %)")
    fig.tight_layout()
    fig.savefig(RESULTADOS / "fase4_dinero.png", dpi=110)

    res.to_csv(RESULTADOS / "fase4_simulacion.csv", index=False)
    pd.concat(curvas).to_csv(RESULTADOS / "fase4_curvas.csv")

    pd.set_option("display.width", 160)
    for nombre in EMPRESAS.values():
        t = res[res["empresa"] == nombre].set_index("estrategia")
        print("=" * 80)
        print(nombre)
        print(t[["final_eur", "ganancia_pct", "operaciones", "final_sin_comision_eur",
                 "dias_invertido_pct"]].round(1).to_string())

    print("=" * 80)
    print("TOTAL: 1.000 € en cada empresa (5.000 € invertidos)")
    print(res.groupby("estrategia", sort=False)[["final_eur", "final_sin_comision_eur"]]
          .sum().round(0).to_string())
    print("\nGráfica guardada en resultados/fase4_dinero.png")
