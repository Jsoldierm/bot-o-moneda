"""
FASE 2 - EL MODELO
Para cada empresa entrena dos modelos con 2015-2022 y los prueba en 2023-2025:
  1. Regresión logística (sencillo, se puede leer lo que ha aprendido)
  2. Random forest (más potente: muchos árboles de decisión que votan)
Guarda las predicciones de test en resultados/predicciones.csv para las fases siguientes.
"""

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from comun import EMPRESAS, RESULTADOS, VARIABLES, cargar_precios, crear_variables, separar

X_COLS = list(VARIABLES)


def crear_modelos():
    return {
        # StandardScaler pone todas las variables en la misma escala.
        # Se "aprende" solo con los datos de train (dentro del pipeline), así no hay trampa.
        "logistica": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        # Árboles poco profundos y con hojas grandes para que no se "memorice" el pasado.
        # random_state fijo: si lo vuelves a ejecutar, sale exactamente lo mismo.
        "random_forest": RandomForestClassifier(
            n_estimators=300, max_depth=4, min_samples_leaf=50, random_state=42, n_jobs=-1
        ),
    }


if __name__ == "__main__":
    todas = []
    resumen = []

    for ticker, nombre in EMPRESAS.items():
        df = crear_variables(cargar_precios(ticker))
        train, test = separar(df)
        assert train.index.max() < test.index.min()  # comprobación: nunca se mezclan fechas

        pred = test[["close", "rent_manana", "objetivo", "volatilidad_20"]].copy()
        pred.insert(0, "ticker", ticker)

        print("=" * 64)
        print(f"{nombre}: train {train.index.min().date()} → {train.index.max().date()} "
              f"({len(train)} días) | test {test.index.min().date()} → "
              f"{test.index.max().date()} ({len(test)} días)")

        for nombre_modelo, modelo in crear_modelos().items():
            modelo.fit(train[X_COLS], train["objetivo"])
            acc_train = accuracy_score(train["objetivo"], modelo.predict(train[X_COLS]))
            pred[f"pred_{nombre_modelo}"] = modelo.predict(test[X_COLS])
            pred[f"prob_{nombre_modelo}"] = modelo.predict_proba(test[X_COLS])[:, 1]
            acc_test = accuracy_score(test["objetivo"], pred[f"pred_{nombre_modelo}"])
            pct_sube = 100 * pred[f"pred_{nombre_modelo}"].mean()
            print(f"  {nombre_modelo:14s} acierto train {100*acc_train:5.1f}% | "
                  f"acierto TEST {100*acc_test:5.1f}% | dice 'sube' el {pct_sube:5.1f}% de días")
            resumen.append({"empresa": nombre, "modelo": nombre_modelo,
                            "acierto_train": acc_train, "acierto_test": acc_test,
                            "pct_dice_sube": pct_sube / 100})

            # Qué ha aprendido cada modelo
            if nombre_modelo == "logistica":
                coefs = pd.Series(modelo[-1].coef_[0], index=X_COLS)
                print("     Coeficientes (+ empuja a 'sube', - empuja a 'baja'):",
                      ", ".join(f"{k} {v:+.2f}" for k, v in coefs.items()))
            else:
                imp = pd.Series(modelo.feature_importances_, index=X_COLS).sort_values(ascending=False)
                print("     Importancia de variables:",
                      ", ".join(f"{k} {100*v:.0f}%" for k, v in imp.items()))

        print(f"  (Referencia: en el test subió el {100*test['objetivo'].mean():.1f}% de los días)")
        todas.append(pred)

    pd.concat(todas).to_csv(RESULTADOS / "predicciones.csv")
    pd.DataFrame(resumen).to_csv(RESULTADOS / "fase2_resumen.csv", index=False)
    print("\nPredicciones guardadas en resultados/predicciones.csv")
