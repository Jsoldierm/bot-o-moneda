# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Python + Streamlit (elegido por el autor en el brief). Gráficas con Plotly. Debe funcionar en local (lanzador de doble clic en Windows) y estar lista para publicarse en Streamlit Community Cloud.

## Users

- Jóvenes españoles que empiezan a invertir y han visto vídeos de "bots de IA que te hacen rico". La abren en el móvil desde un enlace.
- Jueces del Veritas AI Hackathon (track AI + Finance), que la ven en una demo en portátil o proyector.
Ambos públicos pesan lo mismo.

## Product Purpose

"¿Bot o moneda?" comprueba con datos reales si una IA predice mejor que reglas simples si mañana sube o baja una acción del IBEX 35 (Inditex, Santander, Iberdrola, Telefónica, Repsol), y cuánto habría ganado o perdido un joven con 1.000 €. Éxito: que el visitante entienda en segundos que el bot no gana a "comprar y no tocar" y por qué.

## Positioning

Es un experimento honesto, no un producto de inversión: separación temporal estricta (train 2015-2022, test 2023-2025), validación 2021-2022, test nuevo en 2026, comisiones reales y comparación con baselines. Enseña los fallos con las noticias que los explican.

## Operating Context

Proyecto educativo de un estudiante que debe defender cada parte ante jueces. La app solo muestra resultados ya calculados por los scripts fase1-fase6b (CSV en `resultados/`); nunca recalcula ni cambia números del modelo.

## Capabilities and Constraints

- Secciones: Inicio, Simulador, La IA por dentro, Los 5 fallos, Épocas y segunda oportunidad, Aprende.
- Aviso siempre visible arriba: "Proyecto educativo. No es un consejo financiero."
- Idioma: español de España e inglés (botón ES / EN; enlace con `?lang=en`), porque los jueces son internacionales.
- Tema oscuro, estilo app de bolsa (requisito del autor). Debe funcionar bien en móvil.

## Brand Commitments

- Nombre: "¿Bot o moneda?"; subtítulo: "¿Puede una IA predecir la bolsa española?".
- Voz: clara, directa, honesta, sin jerga; explica como a alguien que no sabe nada de bolsa.

## Evidence on Hand

Todos los números vienen de `resultados/*.csv` y `data/*.csv` (yfinance). Las noticias de los fallos tienen enlace a su fuente en `resultados/fase5_fallos.csv`. No hay testimonios ni usuarios reales: no inventar.

## Product Principles

1. Honestidad por encima del espectáculo: si la IA pierde, se dice tal cual.
2. Cada número se puede rastrear a un script y un CSV.
3. Comparar siempre con una referencia simple (baseline).
4. Explicar antes que impresionar.
