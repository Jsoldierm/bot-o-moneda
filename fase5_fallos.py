"""
FASE 5 - LOS 5 PEORES FALLOS DE LA IA (solo periodo de test, 2023-2025)

Regla para elegirlos (objetiva, sin escoger a mano):
  1. Días en que se equivocaron LOS DOS modelos (logística y random forest).
  2. Ordenados por el tamaño del movimiento real (cuanto más se movió, peor el fallo).
  3. Como mucho un fallo por fecha, para no repetir el mismo día con dos empresas.
Las explicaciones de las noticias se buscaron después en prensa (fuentes abajo).
"""

import pandas as pd

from comun import EMPRESAS, INICIO_TEST, RESULTADOS, cargar_precios

# Lo que pasó cada día (buscado en prensa). Clave: (ticker, día del movimiento).
NOTICIAS = {
    # Cada dato de estos textos está comprobado en la fuente enlazada (revisión del 15-11-2026).
    ("SAN.MC", "2025-02-05"): {
        "titular": "Beneficio récord y 10.000 M€ para recomprar acciones",
        "explicacion": "Santander anunció beneficios récord por tercer año seguido: 12.500 M€ en 2024, "
                       "un 14 % más. Además, dijo que espera devolver 10.000 M€ a sus accionistas con "
                       "recompras de acciones a cargo de los beneficios de 2025 y 2026.",
        "titular_en": "Record profit and €10bn for share buybacks",
        "explicacion_en": "Santander announced record profits for a third year in a row: €12.5bn in 2024, "
                          "up 14%. It also said it expects to return €10bn to shareholders through share "
                          "buybacks from its 2025 and 2026 earnings.",
        "fuente": "https://fortune.com/europe/2025/02/05/santander-profits-rise-ana-botin-spain",
    },
    ("REP.MC", "2025-02-20"): {
        "titular": "Gana menos, pero paga más al accionista",
        "explicacion": "Repsol presentó sus resultados de 2024: ganó 1.756 M€, un 45 % menos. Aun así, "
                       "subió la retribución al accionista un 30 %, hasta 0,90 € por acción, y anunció "
                       "que amortizará 60 millones de acciones propias. Esa mañana la acción subía un 5,5 %.",
        "titular_en": "Lower profit, but more money for shareholders",
        "explicacion_en": "Repsol reported its 2024 results: €1,756m in profit, 45% less. Even so, it "
                          "raised shareholder pay by 30% to €0.90 per share and announced it will cancel "
                          "60 million of its own shares. That morning the stock was up 5.5%.",
        "fuente": "https://en.ara.cat/economy/repsol-cuts-profits-by-45-but-increases-shareholder-remuneration_1_5291014.html",
    },
    ("ITX.MC", "2024-03-13"): {
        "titular": "El mejor beneficio de su historia y +28 % de dividendo",
        "explicacion": "Inditex cerró 2023 con un beneficio de 5.381 M€, un 30 % más y el mayor de su "
                       "historia. El consejo propuso subir el dividendo un 28 %, hasta 1,54 € por acción.",
        "titular_en": "Its best profit ever and a 28% higher dividend",
        "explicacion_en": "Inditex closed 2023 with a profit of €5,381m, up 30% and the highest in its "
                          "history. The board proposed raising the dividend by 28%, to €1.54 per share.",
        "fuente": "https://www.eldiario.es/economia/inditex-alcanza-5-381-millones-euros-beneficio-amancio-ortega-lleva-2-845-dividendos_1_10999184.html",
    },
    ("ITX.MC", "2025-03-12"): {
        "titular": "Las ventas del nuevo año se frenan",
        "explicacion": "Inditex tuvo un buen 2024 (ventas +10,5 % a tipo de cambio constante, hasta "
                       "39.000 M€), pero dijo que del 1 de febrero al 10 de marzo sus ventas solo "
                       "crecieron un 4 %, frente al 11 % del mismo periodo un año antes.",
        "titular_en": "Sales slow down at the start of the year",
        "explicacion_en": "Inditex had a good 2024 (sales up 10.5% at constant currency, to €39bn), but "
                          "said its sales grew only 4% from 1 February to 10 March, versus 11% in the "
                          "same period a year earlier.",
        "fuente": "https://fortune.com/europe/2025/03/12/zara-inditex-shares-slow-start-2025-market-uncertainty/",
    },
    ("REP.MC", "2023-03-15"): {
        "titular": "Pánico bancario por Credit Suisse",
        "explicacion": "El Banco Nacional Saudí, principal accionista de Credit Suisse, anunció que no le "
                       "daría más ayuda, y el miedo a su quiebra hundió la bolsa. El IBEX cayó un 4,37 %, "
                       "su mayor caída desde noviembre de 2021, y Repsol estuvo entre los valores que "
                       "más bajaron.",
        "titular_en": "Banking panic over Credit Suisse",
        "explicacion_en": "Saudi National Bank, Credit Suisse's main shareholder, announced it would give "
                          "no more support, and fear of its collapse sank the market. The IBEX fell 4.37%, "
                          "its biggest drop since November 2021, and Repsol was among the biggest fallers.",
        "fuente": "https://rtvc.es/ibex-se-desploma-un-437-por-el-miedo-a-la-quiebra-de-credit-suisse/",
    },
}


def todos_los_errores() -> pd.DataFrame:
    """Todos los días de test en que se equivocaron los dos modelos, de todas las empresas."""
    pred = pd.read_csv(RESULTADOS / "predicciones.csv", index_col="Date", parse_dates=True)
    filas = []
    for ticker, nombre in EMPRESAS.items():
        p = pred[pred["ticker"] == ticker].copy()
        fechas = cargar_precios(ticker).index
        # La predicción se hace al cierre del día t; el movimiento ocurre el día siguiente de bolsa.
        p["dia_movimiento"] = [fechas[fechas.get_loc(d) + 1] for d in p.index]
        p["empresa"] = nombre
        mal = p[(p["pred_logistica"] != p["objetivo"]) & (p["pred_random_forest"] != p["objetivo"])]
        filas.append(mal)
    err = pd.concat(filas)
    err["tamano_fallo"] = err["rent_manana"].abs()
    return err.sort_values("tamano_fallo", ascending=False)


def peores_fallos(n: int = 5) -> pd.DataFrame:
    err = todos_los_errores()
    err = err.drop_duplicates(subset="dia_movimiento", keep="first").head(n)
    assert (err["dia_movimiento"] >= pd.Timestamp(INICIO_TEST)).all()  # solo test
    return err


if __name__ == "__main__":
    fallos = peores_fallos()
    salida = []
    for fecha_pred, f in fallos.iterrows():
        dia = f["dia_movimiento"].strftime("%Y-%m-%d")
        dijo = "SUBE" if f["pred_random_forest"] == 1 else "BAJA"
        paso = "subió" if f["rent_manana"] > 0 else "bajó"
        noticia = NOTICIAS.get((f["ticker"], dia), {})
        print("=" * 78)
        print(f"{f['empresa']} - {dia}: la IA dijo {dijo} y la acción {paso} un {f['rent_manana']:+.1f} %")
        print(f"  Seguridad de la IA: logística {100*f['prob_logistica']:.1f}% / "
              f"random forest {100*f['prob_random_forest']:.1f}% de que subiera")
        print(f"  Noticia: {noticia.get('titular', '(sin buscar)')}")
        print(f"  {noticia.get('explicacion', '')}")
        print(f"  Fuente: {noticia.get('fuente', '')}")
        salida.append({
            "empresa": f["empresa"], "ticker": f["ticker"], "dia": dia,
            # 4 decimales: así se redondea una sola vez al mostrarlo (−6,949 → −6,9 %, no −7,0 %)
            "ia_dijo": dijo, "movimiento_pct": round(f["rent_manana"], 4),
            "prob_sube_logistica": round(f["prob_logistica"], 3),
            "prob_sube_random_forest": round(f["prob_random_forest"], 3),
            **noticia,
        })
    pd.DataFrame(salida).to_csv(RESULTADOS / "fase5_fallos.csv", index=False)

    # ¿Cuánta seguridad tiene la IA en general?
    pred = pd.read_csv(RESULTADOS / "predicciones.csv")
    for m in ["logistica", "random_forest"]:
        prob = pred[f"prob_{m}"]
        cerca = ((prob > 0.45) & (prob < 0.55)).mean()
        print(f"\n{m}: la probabilidad va de {100*prob.min():.0f}% a {100*prob.max():.0f}%; "
              f"el {100*cerca:.0f}% de los días está entre 45% y 55% (casi una moneda)")
    print("\nGuardado en resultados/fase5_fallos.csv")
