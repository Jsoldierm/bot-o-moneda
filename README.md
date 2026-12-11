# ¿Bot o moneda? · Bot or coin?

> **This project is a prototype and is not financial advice.**
> **Este proyecto es un prototipo y no es un consejo financiero.**

[English](#english) · [Español](#español)

## Screenshots

The app runs locally (see [How to run it](#how-to-run-it)). These screenshots show what it looks like, in English.

**Home: the answer in three "bot vs. coin" duels**
![Home: €5,000 following the AI ends at €5,012; buy and hold ends at €10,835](docs/screenshots/1-home.png)

**Simulator: €1,000 per strategy, with trades and the cost of fees** (Santander, 2023–2025)
![Simulator: buy and hold ends at €3,950 while the AI strategies stay near €1,000](docs/screenshots/2-simulator.png)

**The 5 misses: the AI's worst mistakes and the news behind them, each with its source**
![The 5 misses: cards with the date, what the AI said, what actually happened and the news](docs/screenshots/3-misses.png)

**Inside the AI: price candles, and one stripe per day (green = right, red = wrong)**
![Inside the AI: Santander candles and the right/wrong barcode; 47.3% right over 2023–2025](docs/screenshots/4-inside-the-ai.png)

---

## English

### Project name
**¿Bot o moneda? (Bot or coin?)** · *Can an AI predict the Spanish stock market?*

### Track
AI + Finance · Veritas AI Hackathon

### Team
Jsoldierm (solo)

### The problem
Many young people in Spain start investing after watching videos about "AI bots that make you rich". I wanted to test that promise honestly: **can an AI predict whether an IBEX 35 stock goes up or down tomorrow better than very simple rules?** And if it can't, show it with data so people don't trust those promises.

> My project helps a young Spanish person who is starting to invest by taking the price history of 5 IBEX 35 companies and telling them whether an AI predicts better than simple rules, and how much they would have won or lost with €1,000.

### What we built
- **A data pipeline** with daily prices since 2015 for Inditex (ITX.MC), Santander (SAN.MC), Iberdrola (IBE.MC), Telefónica (TEF.MC) and Repsol (REP.MC), adjusted for dividends.
- **Two AI models** (logistic regression and random forest) trained on 2015–2022 and tested on 2023–2025, **never mixing dates**.
- **Three simple baselines**: "always up", "tomorrow like today" and "buy and hold", compared by accuracy, precision and recall, **for each company**.
- **A €1,000 simulator** with a realistic **0.1% fee** on every buy and sell.
- **An analysis of the 5 worst misses**, each checked against a news source.
- **A bilingual Streamlit app** (Spanish / English) with a dark, stock-app look that works on mobile.

### What we added (my original contribution)
1. **Calm vs. volatile regimes.** I split the test days into three equal groups by volatility (the previous 20 days) to see if the "bot" works at least sometimes. It doesn't: it stays at 48–49.5% in every regime, and in volatile regimes it gets out right before rebounds.
2. **A fair second chance.** I kept 2021–2022 as a validation set, tried **50 combinations** of features and settings looking only at validation, retrained the winner once and tested it **only once** on 2023–2025. I also tested on **2026 data downloaded after the model was finished**.
3. **"Best of 50 versions vs. best of 50 coins".** I simulated 50 random coin-flip strategies: the best coin scores **52.2%** on validation, *more* than the best AI version (**51.8%**). If you try enough things, one looks good by luck. That is exactly what many "bots" do.

### How it works
1. **Data** (`fase1_datos.py`): downloads daily prices with yfinance (`auto_adjust=True`, so dividends don't look like losses).
2. **Features** (`comun.py`): only data known *today*: returns over 1, 3 and 5 days; distance to the 5- and 20-day moving averages; 20-day volatility. **Target:** 1 if tomorrow's close is higher than today's, otherwise 0.
3. **No cheating with dates:** training ends on 29 Dec 2022 (the last day of 2022 is dropped, because its "tomorrow" is in 2023), and the test starts on 2 Jan 2023. The code asserts that dates never overlap.
4. **Models** (`fase2_modelo.py`): logistic regression (scaled, with readable coefficients) and a small random forest (300 trees, depth 4, at least 50 days per leaf, `random_state=42`).
5. **Baselines** (`fase3_baselines.py`), **simulator** (`fase4_simulador.py`), **misses** (`fase5_fallos.py`), **regimes** (`fase6_volatilidad.py`) and **validation + 2026** (`fase6b_validacion.py`).
6. **App** (`app.py`): it only *reads* the CSV files in `resultados/` and `data/`; it never retrains or changes a number.

### Results

**Test 2023–2025** (average of the 5 companies; margin of error from luck: ±1.6 points for the 5 together):

| Strategy | Accuracy | Precision | Recall | €5,000 (€1,000 per company) → |
|---|---|---|---|---|
| AI · Logistic regression | 48.1% | 54.9% | 29.7% | €5,012 |
| AI · Random forest | 49.2% | 54.6% | 40.0% | €4,843 |
| AI improved with validation | 49.1% | — | — | €4,910 |
| Rule · Always up / **Buy and hold** | **54.2%** | 54.2% | 100% | **€10,835** |
| Rule · Tomorrow like today | 50.6% | 54.4% | 54.5% | €5,516 |

**New test 2026** (2 Jan – 13 Nov 2026, data the model had never seen; margin ±2.9 points):

| Strategy | Accuracy | €5,000 → |
|---|---|---|
| AI · Logistic regression | 50.9% | €5,054 |
| AI · Random forest | 51.9% | €5,600 |
| AI improved with validation | 50.3% | €5,532 |
| **Buy and hold** | **53.5%** | **€6,534** |
| Tomorrow like today | 49.1% | €4,522 |

![€1,000 in each company in 2023–2025 following each strategy](resultados/fase4_dinero.png)

**Honest conclusion: the AI does not beat "buy and hold"**, in accuracy or in money, in 2023–2025 or in 2026. Its accuracy is indistinguishable from a coin. Fees eat a lot: without them, the logistic regression would have ended with €6,271 instead of €5,012.

**One miss, explained.** On **5 Feb 2025** the AI said Santander would go **down**, and it went **up 8.3%**. That day Santander announced record profits for the third year in a row (€12.5bn in 2024, +14%) and said it expects to return €10bn to shareholders through share buybacks ([Fortune](https://fortune.com/europe/2025/02/05/santander-profits-rise-ana-botin-spain)). The AI only sees past prices, so it cannot see earnings news coming. **Four of the five worst misses are earnings days**; the fifth is the Credit Suisse banking panic.

### Tested with a real user
I showed the app to my brother, who knows nothing about the stock market. The most surprising part was that a simple AI does not beat "buy and hold". The first question was: *could an AI that read all the news predict the market?* That is exactly our next step: four of the five worst misses were news days. This was one informal test, not a formal user study.

### Game: your office against the AI's

- It is in the **Aprende** (Learn) tab, below the questions.
- You can split €1,000 among **about 1,000 companies: the IBEX 35, ~480 big European companies from 15 countries and the S&P 500**. With an empty search you can scroll through all of them. Prices not in euros (US, UK, Switzerland, Sweden, Denmark, Norway, Poland) are converted to euros with each day's exchange rate.
- You can also invest in **bitcoin, gold, silver, copper and the US dollar**, all in euros (only you; the AI only invests in companies, because it learned from stocks). There is no free daily price for diamonds, so they are not included.
- The AI can pick **any company** (a single model trained on the 5 project companies, with the same 6 features and only data from before the period) or **only your 5 companies** (exactly the Phase 4 results).
- Only companies with a price from the first day of the period are included.
- To update the prices: `python fase7_mercados.py`

### What we'd do next
- Test the models in a real crisis (2008, 2020), because 2023–2025 had no big crash.
- Add information the AI cannot see today: earnings calendars and news, and check whether it *really* helps out of sample.
- Use more companies and a longer validation with *walk-forward* (re-training year by year).
- Add risk measures (maximum drawdown, volatility of the portfolio), not only the final money.
- Write a short guide for young investors: "5 questions to ask before trusting a trading bot".

### How to run it
**Windows (easiest):** double-click **`Abrir app.bat`**. The first time it creates a Python environment and installs the libraries (a few minutes). The app opens at <http://localhost:8501>. To close it, close the black window.

**Manually (any system, Python 3.12):**
```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```
(On macOS/Linux use `.venv/bin/python`.) Add `?lang=en` to the URL to open the app in English.

**Reproduce the results** (the data used is already in `data/`):
```bash
.venv\Scripts\python fase2_modelo.py
.venv\Scripts\python fase3_baselines.py
.venv\Scripts\python fase4_simulador.py
.venv\Scripts\python fase5_fallos.py
.venv\Scripts\python fase6_volatilidad.py
.venv\Scripts\python fase6b_validacion.py
```
`fase1_datos.py` downloads the prices again; Yahoo Finance re-adjusts past prices for dividends, so a new download can change the numbers slightly.

### Sources
**Data**
- Yahoo Finance prices, downloaded with [yfinance](https://github.com/ranaroussi/yfinance) (tickers ITX.MC, SAN.MC, IBE.MC, TEF.MC, REP.MC and ^IBEX).

**Libraries**
- [scikit-learn](https://scikit-learn.org): logistic regression, random forest and metrics.
- [pandas](https://pandas.pydata.org): data tables.
- [Streamlit](https://streamlit.io): the app.
- [Plotly](https://plotly.com/python/): interactive charts in the app.
- [Matplotlib](https://matplotlib.org): charts in the analysis scripts.

**News for the 5 misses** (every fact in the app's cards was checked against these pages)
1. Santander, 5 Feb 2025: [Fortune](https://fortune.com/europe/2025/02/05/santander-profits-rise-ana-botin-spain)
2. Repsol, 20 Feb 2025: [Ara](https://en.ara.cat/economy/repsol-cuts-profits-by-45-but-increases-shareholder-remuneration_1_5291014.html)
3. Inditex, 13 Mar 2024: [elDiario.es](https://www.eldiario.es/economia/inditex-alcanza-5-381-millones-euros-beneficio-amancio-ortega-lleva-2-845-dividendos_1_10999184.html)
4. Inditex, 12 Mar 2025: [Fortune](https://fortune.com/europe/2025/03/12/zara-inditex-shares-slow-start-2025-market-uncertainty/)
5. Repsol, 15 Mar 2023: [RTVC / EFE](https://rtvc.es/ibex-se-desploma-un-437-por-el-miedo-a-la-quiebra-de-credit-suisse/)

**Tools**
- I used **[Claude Code](https://claude.com/claude-code)** to program this project, with the **Impeccable** skill for the design of the app and the **emil-design-eng** skill for polishing the controls (press, hover, keyboard focus). I reviewed and understand every part of the code and the results.

---

## Español

### Nombre del proyecto
**¿Bot o moneda?** · *¿Puede una IA predecir la bolsa española?*

### Track
AI + Finance · Veritas AI Hackathon

### Equipo
Jsoldierm (en solitario)

### El problema
Muchos jóvenes en España empiezan a invertir después de ver vídeos de "bots de IA que te hacen rico". Quería comprobar esa promesa de forma honesta: **¿puede una IA predecir si mañana una acción del IBEX 35 sube o baja mejor que unas reglas muy simples?** Y si no puede, demostrarlo con datos para que la gente no se fíe de esas promesas.

> Mi proyecto ayuda a un joven español que empieza a invertir tomando el historial de precios de 5 empresas del IBEX 35 y devolviéndole si una IA predice mejor que reglas simples, y cuánto habría ganado o perdido con 1.000 €.

### Qué hemos construido
- **Una cadena de datos** con los precios diarios desde 2015 de Inditex (ITX.MC), Santander (SAN.MC), Iberdrola (IBE.MC), Telefónica (TEF.MC) y Repsol (REP.MC), ajustados por dividendos.
- **Dos modelos de IA** (regresión logística y random forest) entrenados con 2015–2022 y probados con 2023–2025, **sin mezclar fechas nunca**.
- **Tres reglas simples** (baselines): "siempre sube", "mañana igual que hoy" y "comprar y no tocar", comparadas por accuracy, precisión y recall, **empresa por empresa**.
- **Un simulador de 1.000 €** con una **comisión realista del 0,1 %** por cada compra y venta.
- **Un análisis de los 5 peores fallos**, cada uno comprobado con una noticia.
- **Una app de Streamlit bilingüe** (español / inglés), con tema oscuro estilo app de bolsa, que funciona en el móvil.

### Qué hemos añadido (mi aportación original)
1. **Épocas tranquilas frente a épocas movidas.** Separé los días del test en tres grupos iguales según la volatilidad de los 20 días anteriores, para ver si el "bot" funciona al menos a veces. No funciona: se queda en el 48–49,5 % en todas las épocas, y en las movidas se sale justo antes de los rebotes.
2. **Una segunda oportunidad justa.** Guardé 2021–2022 como validación, probé **50 combinaciones** de variables y ajustes mirando solo la validación, reentrené la ganadora y la evalué **una sola vez** en 2023–2025. También la evalué con **datos de 2026 descargados después de terminar el modelo**.
3. **"La mejor de 50 versiones contra la mejor de 50 monedas".** Simulé 50 estrategias que tiran una moneda al azar: la mejor moneda acierta un **52,2 %** en validación, *más* que la mejor versión de la IA (**51,8 %**). Si pruebas muchas cosas, alguna parece buena por suerte, y eso es justo lo que hacen muchos "bots".

### Cómo funciona
1. **Datos** (`fase1_datos.py`): descarga los precios diarios con yfinance (`auto_adjust=True`, para que el pago de un dividendo no parezca una pérdida).
2. **Variables** (`comun.py`): solo datos que ya se conocen *hoy*: subida en 1, 3 y 5 días; distancia a las medias de 5 y 20 días; volatilidad de 20 días. **Objetivo:** 1 si el cierre de mañana es mayor que el de hoy y 0 si no.
3. **Sin trampas con las fechas:** el entrenamiento acaba el 29-12-2022 (quito el último día de 2022, porque su "mañana" cae en 2023) y el test empieza el 2-1-2023. El código comprueba que las fechas nunca se mezclan.
4. **Modelos** (`fase2_modelo.py`): regresión logística (con datos escalados y coeficientes que se pueden leer) y un random forest pequeño (300 árboles, profundidad 4, al menos 50 días por hoja, `random_state=42`).
5. **Reglas simples** (`fase3_baselines.py`), **simulador** (`fase4_simulador.py`), **fallos** (`fase5_fallos.py`), **épocas** (`fase6_volatilidad.py`) y **validación + 2026** (`fase6b_validacion.py`).
6. **App** (`app.py`): solo *lee* los CSV de `resultados/` y `data/`; nunca reentrena ni cambia un número.

### Resultados

**Test 2023–2025** (media de las 5 empresas; margen de error por suerte: ±1,6 puntos con las 5 juntas):

| Estrategia | Accuracy | Precisión | Recall | 5.000 € (1.000 € por empresa) → |
|---|---|---|---|---|
| IA · Regresión logística | 48,1 % | 54,9 % | 29,7 % | 5.012 € |
| IA · Random forest | 49,2 % | 54,6 % | 40,0 % | 4.843 € |
| IA mejorada con validación | 49,1 % | — | — | 4.910 € |
| Regla · Siempre sube / **Comprar y no tocar** | **54,2 %** | 54,2 % | 100 % | **10.835 €** |
| Regla · Mañana igual que hoy | 50,6 % | 54,4 % | 54,5 % | 5.516 € |

**Test nuevo 2026** (del 2 ene al 13 nov 2026, datos que el modelo no había visto nunca; margen ±2,9 puntos):

| Estrategia | Accuracy | 5.000 € → |
|---|---|---|
| IA · Regresión logística | 50,9 % | 5.054 € |
| IA · Random forest | 51,9 % | 5.600 € |
| IA mejorada con validación | 50,3 % | 5.532 € |
| **Comprar y no tocar** | **53,5 %** | **6.534 €** |
| Mañana igual que hoy | 49,1 % | 4.522 € |

**Conclusión honesta: la IA no gana a "comprar y no tocar"**, ni en acierto ni en dinero, ni en 2023–2025 ni en 2026. Su acierto no se distingue del de una moneda. Las comisiones se comen mucho: sin ellas, la regresión logística habría acabado con 6.271 € en vez de 5.012 €.

**Un fallo, explicado.** El **5 de febrero de 2025** la IA dijo que Santander **bajaría**, y **subió un 8,3 %**. Ese día Santander anunció beneficios récord por tercer año seguido (12.500 M€ en 2024, +14 %) y dijo que espera devolver 10.000 M€ a sus accionistas con recompras de acciones ([Fortune](https://fortune.com/europe/2025/02/05/santander-profits-rise-ana-botin-spain)). La IA solo ve precios pasados, así que no puede ver venir una noticia de resultados. **Cuatro de los cinco peores fallos son días de presentación de resultados**; el quinto, el pánico bancario de Credit Suisse.

### Probado con un usuario real
Le enseñé la app a mi hermano, que no sabe nada de bolsa. Lo que más le sorprendió fue que una IA sencilla no gane a "comprar y no tocar". Su primera pregunta fue: *¿podría predecir el mercado una IA que leyera todas las noticias?* Es justo nuestro siguiente paso: cuatro de los cinco peores fallos fueron días de noticias. Fue una prueba informal con una sola persona, no un estudio con usuarios.

### Juego: tu oficina contra la de la IA

- Está en la pestaña **Aprende**, debajo de las preguntas.
- Puedes repartir 1.000 € entre **unas 1.000 empresas: el IBEX 35, unas 480 grandes empresas europeas de 15 países y el S&P 500**. Sin escribir nada en el buscador, puedes bajar con scroll por todas. Las que no cotizan en euros (EE. UU., Reino Unido, Suiza, Suecia, Dinamarca, Noruega y Polonia) se pasan a euros con el cambio de cada día.
- También puedes invertir en **bitcoin, oro, plata, cobre y el dólar**, todo en euros (solo tú: la IA solo invierte en empresas, porque aprendió con acciones). No hay un precio diario gratuito del diamante, así que no está.
- La IA puede elegir **cualquier empresa** (un solo modelo entrenado con las 5 empresas del proyecto, con las mismas 6 variables y solo con datos anteriores al periodo) o **solo tus 5 empresas** (los resultados exactos de la Fase 4).
- Solo entran las empresas que tienen precio desde el primer día del periodo.
- Para actualizar los precios: `python fase7_mercados.py`

### Próximos pasos
- Probar los modelos en una crisis de verdad (2008, 2020), porque en 2023–2025 no hubo ningún crash grande.
- Añadir información que la IA no ve hoy, como el calendario de resultados y las noticias, y comprobar si *de verdad* ayuda con datos nuevos.
- Usar más empresas y una validación más larga, reentrenando año a año (*walk-forward*).
- Añadir medidas de riesgo (caída máxima, volatilidad de la cartera), no solo el dinero final.
- Escribir una guía corta para jóvenes inversores: "5 preguntas antes de fiarte de un bot de inversión".

### Cómo ejecutarlo
**Windows (lo más fácil):** doble clic en **`Abrir app.bat`**. La primera vez crea el entorno de Python e instala las librerías (unos minutos). La app se abre en <http://localhost:8501>. Para cerrarla, cierra la ventana negra.

**A mano (cualquier sistema, Python 3.12):**
```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```
(En macOS/Linux, usa `.venv/bin/python`.) Añade `?lang=en` a la dirección para abrir la app en inglés.

**Reproducir los resultados** (los datos usados ya están en `data/`):
```bash
.venv\Scripts\python fase2_modelo.py
.venv\Scripts\python fase3_baselines.py
.venv\Scripts\python fase4_simulador.py
.venv\Scripts\python fase5_fallos.py
.venv\Scripts\python fase6_volatilidad.py
.venv\Scripts\python fase6b_validacion.py
```
`fase1_datos.py` vuelve a descargar los precios. Yahoo Finance reajusta los precios pasados por los dividendos, así que una descarga nueva puede cambiar un poco los números.

### Fuentes
**Datos**
- Precios de Yahoo Finance, descargados con [yfinance](https://github.com/ranaroussi/yfinance) (ITX.MC, SAN.MC, IBE.MC, TEF.MC, REP.MC y ^IBEX).

**Librerías**
- [scikit-learn](https://scikit-learn.org): regresión logística, random forest y métricas.
- [pandas](https://pandas.pydata.org): tablas de datos.
- [Streamlit](https://streamlit.io): la app.
- [Plotly](https://plotly.com/python/): gráficas interactivas de la app.
- [Matplotlib](https://matplotlib.org): gráficas de los scripts de análisis.

**Noticias de los 5 fallos** (cada dato de las tarjetas de la app está comprobado en estas páginas)
1. Santander, 5 feb 2025: [Fortune](https://fortune.com/europe/2025/02/05/santander-profits-rise-ana-botin-spain)
2. Repsol, 20 feb 2025: [Ara](https://en.ara.cat/economy/repsol-cuts-profits-by-45-but-increases-shareholder-remuneration_1_5291014.html)
3. Inditex, 13 mar 2024: [elDiario.es](https://www.eldiario.es/economia/inditex-alcanza-5-381-millones-euros-beneficio-amancio-ortega-lleva-2-845-dividendos_1_10999184.html)
4. Inditex, 12 mar 2025: [Fortune](https://fortune.com/europe/2025/03/12/zara-inditex-shares-slow-start-2025-market-uncertainty/)
5. Repsol, 15 mar 2023: [RTVC / EFE](https://rtvc.es/ibex-se-desploma-un-437-por-el-miedo-a-la-quiebra-de-credit-suisse/)

**Herramientas**
- He usado **[Claude Code](https://claude.com/claude-code)** para programar este proyecto, con la skill **Impeccable** para el diseño de la app y la skill **emil-design-eng** para el pulido de los controles (pulsar, pasar el ratón y foco con el teclado). He revisado y entiendo cada parte del código y de los resultados.
