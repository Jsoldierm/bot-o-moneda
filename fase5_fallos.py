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
    ("SAN.MC", "2025-02-05"): {
        "titular": "Beneficio récord y recompra de acciones de 10.000 M€",
        "explicacion": "Santander presentó resultados de 2024 mejores de lo esperado (12.574 M€ de "
                       "beneficio) y anunció un plan de recompra de acciones de 10.000 M€ para "
                       "2025-2026, muy por encima de lo que esperaban los analistas.",
        "fuente": "https://fortune.com/europe/2025/02/05/santander-profits-rise-ana-botin-spain",
    },
    ("REP.MC", "2025-02-20"): {
        "titular": "Resultados de 2024 y más dinero para el accionista",
        "explicacion": "Repsol presentó sus resultados de 2024. El beneficio cayó un 45 %, pero subió "
                       "el dividendo (0,90 € por acción) y amortizó acciones propias. Al mercado le "
                       "importó más lo que iba a recibir el accionista.",
        "fuente": "https://en.ara.cat/economy/repsol-cuts-profits-by-45-but-increases-shareholder-remuneration_1_5291014.html",
    },
    ("ITX.MC", "2024-03-13"): {
        "titular": "Beneficio récord, dividendo +28 % y buen arranque de primavera",
        "explicacion": "Inditex presentó resultados del año fiscal 2023: beneficio récord de 5.381 M€ "
                       "(+30 %), subida del dividendo del 28 % y ventas de primavera creciendo un 11 %. "
                       "La acción marcó máximos históricos.",
        "fuente": "https://www.eldiario.es/economia/inditex-alcanza-5-381-millones-euros-beneficio-amancio-ortega-lleva-2-845-dividendos_1_10999184.html",
    },
    ("ITX.MC", "2025-03-12"): {
        "titular": "Las ventas de primavera se frenan",
        "explicacion": "Inditex dio buenos resultados de 2024, pero dijo que sus ventas del 1 de febrero "
                       "al 10 de marzo solo crecían un 4 % (un año antes, un 11 %). Fue su peor caída "
                       "en bolsa en unos cinco años.",
        "fuente": "https://fortune.com/europe/2025/03/12/zara-inditex-shares-slow-start-2025-market-uncertainty/",
    },
    ("REP.MC", "2023-03-15"): {
        "titular": "Pánico bancario por Credit Suisse",
        "explicacion": "Tras la quiebra de Silicon Valley Bank, el mayor accionista de Credit Suisse dijo "
                       "que no pondría más dinero y el banco suizo se hundió. El IBEX cayó un 4,37 %, "
                       "su peor día en 16 meses, y el petróleo (Brent) bajó a mínimos de más de un año, "
                       "arrastrando a Repsol.",
        "fuente": "https://www.estrategiasdeinversion.com/actualidad/noticias/bolsa-espana/el-ibex-35-sufre-su-mayor-descenso-en-16-meses-n-602657",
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
            "ia_dijo": dijo, "movimiento_pct": round(f["rent_manana"], 2),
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
