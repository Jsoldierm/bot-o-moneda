"""
FASE 7 - LA PÁGINA: "¿Bot o moneda?"
App de Streamlit que ENSEÑA los resultados de las fases 1-6B.
No entrena ni cambia ningún modelo: solo lee los CSV de resultados/ y data/.

Para abrirla: doble clic en "Abrir app.bat" (Windows) o, en una terminal:
    .venv\\Scripts\\python -m streamlit run app.py
"""

import json
from html import escape
from urllib.parse import urlparse

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from comun import DATOS, EMPRESAS, RESULTADOS, cargar_precios
from fase4_simulador import CAPITAL, simular

st.set_page_config(page_title="¿Bot o moneda?", page_icon=":material/toll:", layout="wide")

# ------------------------------------------------------------------ COLORES
INK, SURF, SURF2, LINE = "#0A0E13", "#111821", "#18212C", "#243040"
TEXT, MUTED = "#E8EDF2", "#97A6B6"
GOLD = "#E3B341"          # la "moneda": comprar y no tocar
BOT1, BOT2, BOT3 = "#8AB4F8", "#4F86EC", "#C3D2EA"   # la familia del "bot"
GREY = "#8C96A3"
UP, DOWN = "#2FBF71", "#F0565B"

ESTRATEGIAS = [  # columna, nombre, color, estilo de línea, grosor
    ("pred_comprar_y_no_tocar", "Comprar y no tocar", GOLD, "solid", 3.2),
    ("pred_logistica", "IA · Regresión logística", BOT1, "solid", 1.8),
    ("pred_random_forest", "IA · Random forest", BOT2, "solid", 1.8),
    ("pred_mejorada", "IA mejorada (validación)", BOT3, "dash", 1.6),
    ("pred_igual_que_hoy", "Regla · Mañana igual que hoy", GREY, "dot", 1.6),
]
NOMBRE_A_TICKER = {v: k for k, v in EMPRESAS.items()}
PERIODOS = ["2023 – 2025", "2026"]
ICONO_ENLACE = ('<svg aria-hidden="true" width="13" height="13" viewBox="0 0 24 24" fill="none" '
                'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
                'style="margin-left:.3rem;vertical-align:-1px"><path d="M7 17 17 7"/><path d="M8 7h9v9"/></svg>')
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


# ------------------------------------------------------------------ FORMATO (español)
def eur(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".") + " €"   # espacio que no se parte


def pct(x: float, dec: int = 1, signo: bool = False) -> str:
    s = f"{x:+.{dec}f}" if signo else f"{x:.{dec}f}"
    return s.replace(".", ",") + " %"


def fecha(d) -> str:
    d = pd.Timestamp(d)
    return f"{d.day} {MESES[d.month - 1]} {d.year}"


def nbsp(s: str) -> str:
    """Escapa el texto y evita que «M€» o «%» queden solos en la línea siguiente."""
    return escape(s).replace(" M€", "&nbsp;M€").replace(" %", "&nbsp;%")


def html(s: str):
    st.markdown(s, unsafe_allow_html=True)


# ------------------------------------------------------------------ DATOS (solo lectura)
@st.cache_data
def cargar():
    p23 = pd.read_csv(RESULTADOS / "predicciones.csv", index_col="Date", parse_dates=True)
    mej = pd.read_csv(RESULTADOS / "fase6b_mejorada_2023_25.csv", index_col="Date", parse_dates=True)
    p23 = p23.reset_index().merge(mej.reset_index(), on=["Date", "ticker"], how="left").set_index("Date")
    p26 = pd.read_csv(RESULTADOS / "fase6b_predicciones_2026.csv", index_col="Date", parse_dates=True)
    precios = {
        PERIODOS[0]: {t: cargar_precios(t) for t in EMPRESAS},
        PERIODOS[1]: {t: pd.read_csv(DATOS / "2026" / f"{t}.csv", index_col="Date", parse_dates=True)
                      for t in EMPRESAS},
    }
    return {
        "pred": {PERIODOS[0]: p23, PERIODOS[1]: p26},
        "precios": precios,
        "fallos": pd.read_csv(RESULTADOS / "fase5_fallos.csv"),
        "epocas": pd.read_csv(RESULTADOS / "fase6_volatilidad.csv"),
        "final": pd.read_csv(RESULTADOS / "fase6b_final.csv", index_col="estrategia"),
        "validacion": pd.read_csv(RESULTADOS / "fase6b_validacion.csv"),
        "resumen": json.loads((RESULTADOS / "fase6b_resumen.json").read_text(encoding="utf-8")),
        "fase2": pd.read_csv(RESULTADOS / "fase2_resumen.csv"),
        "fase4": pd.read_csv(RESULTADOS / "fase4_simulacion.csv"),
    }


@st.cache_data
def simulacion(periodo: str, ticker: str):
    """Curvas de 1.000 € con el MISMO simulador de la Fase 4 (comisión 0,1 %)."""
    p = cargar()["pred"][periodo]
    p = p[p["ticker"] == ticker]
    curvas, filas = {}, []
    for col, nombre, *_ in ESTRATEGIAS:
        curva, ops = simular(p[col], p["rent_manana"])
        sin_com, _ = simular(p[col], p["rent_manana"], comision=0)
        curvas[col] = curva
        filas.append({"col": col, "nombre": nombre, "final": curva.iloc[-1], "operaciones": ops,
                      "comisiones": sin_com.iloc[-1] - curva.iloc[-1],
                      "dias_dentro": 100 * p[col].mean()})
    return curvas, pd.DataFrame(filas)


D = cargar()
R = D["resumen"]
F = D["final"]


# ------------------------------------------------------------------ ESTILO
html(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..800&display=swap');
:root {{ --ink:{INK}; --surf:{SURF}; --surf2:{SURF2}; --line:{LINE}; --text:{TEXT}; --muted:{MUTED};
        --gold:{GOLD}; --bot:{BOT1}; --bot2:{BOT2}; --up:{UP}; --down:{DOWN}; }}
html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp button, .stApp input,
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp td, .stApp th, .stApp summary {{
  font-family: 'Archivo', system-ui, sans-serif; }}
.stApp {{ font-variant-numeric: tabular-nums; }}
::selection {{ background: var(--gold); color: var(--ink); }}
* {{ scrollbar-color: var(--line) transparent; }}
header[data-testid="stHeader"] {{ display: none; }}
[data-testid="stHeaderActionElements"] {{ display: none; }}
[data-testid="stMainBlockContainer"] {{ max-width: 1120px; padding: 4.6rem 1.25rem 4rem; }}
a {{ color: var(--bot); text-underline-offset: 3px; }}
a:hover {{ color: var(--text); }}
a:focus-visible {{ outline: 2px solid var(--gold); outline-offset: 3px; border-radius: 2px; }}

/* Aviso siempre visible */
.aviso {{ position: fixed; inset: 0 0 auto 0; z-index: 999990; background: var(--gold); color: #17130A;
  font-weight: 700; font-size: .95rem; letter-spacing: .005em; text-align: center; padding: .6rem 1rem;
  box-shadow: 0 6px 18px rgba(0,0,0,.45); }}
.aviso b {{ font-weight: 800; }}

/* Pestañas */
[data-testid="stTab"] p {{ font-size: 1rem; font-weight: 600; white-space: nowrap; }}

/* Cabecera */
.titulo {{ font-stretch: 118%; font-weight: 800; font-size: clamp(2.6rem, 8vw, 5rem); line-height: .95;
  letter-spacing: -0.03em; margin: 1.6rem 0 .5rem; color: var(--text); }}
.titulo .q {{ color: var(--gold); }}
.subtitulo {{ font-size: clamp(1.1rem, 2.6vw, 1.45rem); color: var(--muted); margin: 0 0 2rem; font-weight: 500; }}
.veredicto {{ font-size: clamp(1.15rem, 2.4vw, 1.4rem); line-height: 1.5; max-width: 62ch; margin: 0 0 2.4rem; }}
.veredicto strong {{ color: var(--gold); font-weight: 800; }}
h2.sec {{ font-stretch: 112%; font-weight: 750; font-size: clamp(1.45rem, 3.4vw, 2rem); letter-spacing: -0.02em;
  margin: 2.6rem 0 .5rem; }}
p.lead {{ color: var(--muted); max-width: 68ch; font-size: 1.04rem; line-height: 1.55; margin: 0 0 1.2rem; }}

/* Duelos Bot vs Moneda */
.duelo {{ border-top: 1px solid var(--line); padding: 1.4rem 0 1.5rem; }}
.duelo h3 {{ font-size: 1.12rem; font-weight: 700; margin: 0 0 .2rem; }}
.duelo .nota {{ color: var(--muted); font-size: .93rem; margin: 0 0 1rem; }}
.fila {{ display: grid; grid-template-columns: 15rem 1fr 7.5rem; align-items: center; gap: .9rem; margin: .5rem 0; }}
.fila .lab {{ font-weight: 600; font-size: .98rem; }}
.fila .lab small {{ display: block; color: var(--muted); font-weight: 500; font-size: .82rem; }}
.pista {{ height: 1.15rem; background: var(--surf2); border-radius: 3px; overflow: hidden; }}
.barra {{ height: 100%; border-radius: 3px; }}
.barra.bot {{ background: var(--bot); }} .barra.coin {{ background: var(--gold); }}
.fila .val {{ font-weight: 800; font-size: 1.2rem; text-align: right; letter-spacing: -0.01em; }}
.val.bot {{ color: var(--bot); }} .val.coin {{ color: var(--gold); }}

/* Pasos del método */
.pasos {{ display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid var(--line); margin-top: .5rem; }}
.paso {{ padding: 1rem 1rem 0 0; }}
.paso + .paso {{ padding-left: 1rem; border-left: 1px solid var(--line); }}
.paso b {{ display: block; font-size: 1.02rem; margin-bottom: .25rem; }}
.paso span {{ color: var(--muted); font-size: .92rem; line-height: 1.45; }}

/* Marcador del simulador y tablas */
table.tabla {{ width: 100%; border-collapse: collapse; font-size: .98rem; margin: .4rem 0 1rem; border: 0; }}
.tabla th, .tabla td {{ border: 0 !important; background: transparent !important; }}
.tabla thead tr {{ border-bottom: 1px solid var(--line); }}
.tabla tbody tr {{ border-bottom: 1px solid var(--line); }}
.tabla th {{ text-align: right; color: var(--muted); font-weight: 600; font-size: .82rem; padding: .55rem .6rem;
  border-bottom: 1px solid var(--line); }}
.tabla th:first-child, .tabla td:first-child {{ text-align: left; padding-left: 0; }}
.tabla td {{ text-align: right; padding: .6rem .6rem; border-bottom: 1px solid var(--line); }}
.tabla tr.gana td {{ color: var(--gold); font-weight: 700; }}
.tabla td.mejor {{ color: var(--gold); font-weight: 700; }}
.punto {{ display: inline-block; width: .7rem; height: .7rem; border-radius: 2px; margin-right: .5rem; vertical-align: -1px; }}
.pos {{ color: var(--up); }} .neg {{ color: var(--down); }}
.scroll {{ overflow-x: auto; }}
.chip {{ display: inline-block; padding: .18rem .55rem; border-radius: 999px; font-size: .8rem; font-weight: 700;
  letter-spacing: .02em; }}
.chip.sube {{ background: rgba(47,191,113,.16); color: var(--up); }}
.chip.baja {{ background: rgba(240,86,91,.16); color: var(--down); }}
.resumen {{ display: flex; flex-wrap: wrap; gap: .4rem 1.6rem; margin: .2rem 0 .8rem; font-size: 1rem; }}
.resumen b {{ font-weight: 800; }}

/* Fallos */
.fallos {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }}
.fallo {{ background: var(--surf); border: 1px solid var(--line); border-radius: 14px; padding: 1.25rem 1.3rem 1.2rem; }}
.fallo .cuando {{ color: var(--muted); font-size: .9rem; font-weight: 600; }}
.fallo .golpe {{ display: flex; align-items: baseline; gap: .7rem; flex-wrap: wrap; margin: .6rem 0 .8rem; }}
.fallo .mov {{ font-size: 2rem; font-weight: 800; font-stretch: 112%; letter-spacing: -0.02em; }}
.fallo h3 {{ font-size: 1.08rem; font-weight: 700; margin: 0 0 .45rem; line-height: 1.3; }}
.fallo p {{ color: #C5CFDA; font-size: .96rem; line-height: 1.55; margin: 0 0 .8rem; }}
.fallo .pie {{ display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap; font-size: .88rem; color: var(--muted); }}

/* Aprende */
[data-testid="stExpander"] details {{ border: 1px solid var(--line); border-radius: 12px; background: var(--surf); }}
[data-testid="stExpander"] summary p {{ font-size: 1.06rem; font-weight: 700; }}
[data-testid="stExpander"] li, [data-testid="stExpander"] p {{ line-height: 1.6; max-width: 70ch; }}

.pie-pagina {{ border-top: 1px solid var(--line); margin-top: 3rem; padding-top: 1.2rem; color: var(--muted); font-size: .9rem; line-height: 1.6; }}

@media (max-width: 760px) {{
  [data-testid="stMainBlockContainer"] {{ padding: 5.4rem 1rem 3rem; }}
  .aviso {{ font-size: .86rem; padding: .55rem .8rem; }}
  .fila {{ grid-template-columns: 1fr 6.2rem; gap: .35rem .8rem; }}
  .fila .lab {{ grid-column: 1 / -1; }}
  .pasos {{ grid-template-columns: 1fr 1fr; }}
  .paso:nth-child(3) {{ border-left: 0; padding-left: 0; }}
  .fallos {{ grid-template-columns: 1fr; }}
  .scroll .tabla {{ font-size: .9rem; min-width: 36rem; }}
  .tabla th, .tabla td {{ padding: .5rem .45rem; white-space: nowrap; }}
  .tabla td:first-child {{ white-space: normal; min-width: 9.5rem; }}
}}
</style>
<div class="aviso" role="note"><b>Proyecto educativo.</b> No es un consejo financiero.</div>""")


def estilo_grafica(fig, alto=420):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Archivo, system-ui, sans-serif", color=TEXT, size=13),
        margin=dict(l=4, r=8, t=12, b=8), height=alto, separators=",.",
        legend=dict(orientation="h", yanchor="top", y=-0.12, x=0, font=dict(size=12), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor=SURF2, bordercolor=LINE, font=dict(family="Archivo", color=TEXT)),
        hovermode="x unified",
    )
    fig.update_xaxes(gridcolor=LINE, zeroline=False, showline=False, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=LINE, zeroline=False, showline=False, tickfont=dict(color=MUTED))
    return fig


def ejes_fecha(fig, inicio, fin, dias_bolsa=None, **kw):
    """Marcas del eje de fechas en español («jul 2025», «ago», …).
    Con dias_bolsa, cada marca se mueve al primer día de bolsa del mes (si el día 1 cae en
    fin de semana, la gráfica sin fines de semana la escondería)."""
    inicio, fin = pd.Timestamp(inicio), pd.Timestamp(fin)
    dias = (fin - inicio).days
    if dias > 500:   # periodos largos: solo los años, para que quepa en el móvil
        marcas = [m for m in pd.date_range(f"{inicio.year}-01-01", fin, freq="YS") if m >= inicio]
        texto = [str(m.year) for m in marcas]
    else:
        paso = 1 if dias <= 120 else 2 if dias <= 250 else 3
        marcas = [m for m in pd.date_range(inicio.to_period("M").to_timestamp(), fin, freq=f"{paso}MS")
                  if m >= inicio]
        texto = [f"{MESES[m.month - 1]} {m.year}" if (i == 0 or m.month <= paso) else MESES[m.month - 1]
                 for i, m in enumerate(marcas)]
    if dias_bolsa is not None:
        dias_bolsa = pd.DatetimeIndex(dias_bolsa)
        marcas = [dias_bolsa[dias_bolsa.searchsorted(m)] if dias_bolsa.searchsorted(m) < len(dias_bolsa) else m
                  for m in marcas]
    fig.update_xaxes(tickvals=marcas, ticktext=texto, tickangle=0, hoverformat="%d/%m/%Y", **kw)


def dibujar(fig):
    st.plotly_chart(fig, config={"displayModeBar": False, "scrollZoom": False}, width="stretch")


def elegir_empresa(clave: str) -> str:
    nombre = st.pills("Empresa", list(EMPRESAS.values()), default="Santander", key=clave)
    return NOMBRE_A_TICKER[nombre or "Santander"]


def elegir_periodo(clave: str) -> str:
    return st.segmented_control("Periodo", PERIODOS, default=PERIODOS[0], key=clave) or PERIODOS[0]


def duelo(titulo, nota, bot, coin, maximo, formato):
    """Dos barras enfrentadas: Bot (azul) contra Moneda (oro)."""
    filas = ""
    for (lab, sub, val), clase in [(bot, "bot"), (coin, "coin")]:
        ancho = max(2, 100 * val / maximo)
        filas += (f'<div class="fila"><div class="lab">{lab}<small>{sub}</small></div>'
                  f'<div class="pista"><div class="barra {clase}" style="width:{ancho:.1f}%"></div></div>'
                  f'<div class="val {clase}">{formato(val)}</div></div>')
    return f'<div class="duelo"><h3>{nbsp(titulo)}</h3><p class="nota">{nbsp(nota)}</p>{filas}</div>'


# ------------------------------------------------------------------ PESTAÑAS
t_inicio, t_sim, t_ia, t_fallos, t_epocas, t_aprende = st.tabs(
    ["Inicio", "Simulador", "La IA por dentro", "Los 5 fallos", "Épocas y 2.ª oportunidad", "Aprende"])

# ================================================================== 1. INICIO
with t_inicio:
    ia_23 = F.loc["IA original - Regresión logística", "€ 2023-25"]
    bh_23 = F.loc["Siempre sube (= comprar y no tocar)", "€ 2023-25"]
    mej_26 = F.loc["IA mejorada con validación", "€ 2026"]
    bh_26 = F.loc["Siempre sube (= comprar y no tocar)", "€ 2026"]
    ultimo = fecha(R["ultimo_dia_2026"])

    html('<h1 class="titulo">¿Bot <span class="q">o moneda</span>?</h1>'
         '<p class="subtitulo">¿Puede una IA predecir la bolsa española?</p>'
         '<p class="veredicto"><strong>No.</strong> Entrené una IA con los precios de cinco empresas del '
         'IBEX 35 para adivinar si mañana sube o baja. Con datos que nunca había visto, no consiguió ganar '
         'a la estrategia más aburrida: <strong>comprar y no tocar</strong>.</p>')

    html(duelo("Si pones 5.000 € en 2023 – 2025",
               "1.000 € en cada empresa, con una comisión del 0,1 % por compra o venta.",
               ("Sigue a la IA", "Regresión logística", ia_23),
               ("Compra y no toques", "La moneda: no predice nada", bh_23),
               bh_23 * 1.04, eur)
         + duelo("La mejor de 50 versiones de la IA contra la mejor de 50 monedas",
                 "Acierto en la validación 2021 – 2022. Si pruebas muchas cosas, alguna parece buena por suerte.",
                 ("Mejor versión de la IA", f"de {R['combinaciones']} combinaciones probadas", R["mejor_validacion"]),
                 ("Mejor moneda al azar", f"de {R['combinaciones']} monedas lanzadas", R["mejor_moneda"]),
                 60, pct)
         + duelo(f"2026: un examen totalmente nuevo",
                 f"Del 2 ene al {ultimo}. Datos descargados después de terminar el modelo. 5.000 € al empezar.",
                 ("IA mejorada con validación", "segunda oportunidad", mej_26),
                 ("Compra y no toques", "la misma moneda aburrida", bh_26),
                 bh_26 * 1.04, eur))

    html('<h2 class="sec">Cómo lo he comprobado</h2>'
         '<p class="lead">Sin trampas con las fechas: la IA nunca vio los años en los que se la examina.</p>'
         '<div class="pasos">'
         '<div class="paso"><b>Datos</b><span>Precios diarios desde 2015 de Inditex, Santander, Iberdrola, '
         'Telefónica y Repsol.</span></div>'
         '<div class="paso"><b>Aprende</b><span>2015 – 2022. Variables sencillas: subidas recientes, medias '
         'y volatilidad.</span></div>'
         '<div class="paso"><b>Examen</b><span>2023 – 2025, contra tres reglas simples y con comisiones '
         'reales.</span></div>'
         '<div class="paso"><b>Examen sorpresa</b><span>2026, con datos que no existían cuando se hizo '
         'el modelo.</span></div></div>')

# ================================================================== 2. SIMULADOR
with t_sim:
    html('<h2 class="sec">¿Cuánto tendrías con 1.000 €?</h2>'
         '<p class="lead">Cada tarde, si la estrategia dice «sube», compras (o sigues dentro); si dice «baja», '
         'vendes y esperas. Cada compra o venta cuesta un 0,1 %.</p>')
    tk = elegir_empresa("sim_empresa")
    per = elegir_periodo("sim_periodo")
    curvas, tabla = simulacion(per, tk)

    fig = go.Figure()
    fig.add_hline(y=CAPITAL, line=dict(color=MUTED, width=1, dash="dot"))
    for col, nombre, color, dash, ancho in ESTRATEGIAS[::-1]:
        c = curvas[col]
        fig.add_trace(go.Scatter(x=c.index, y=c.values, name=nombre, mode="lines",
                                 line=dict(color=color, dash=dash, width=ancho),
                                 hovertemplate="%{y:,.0f} €"))
    estilo_grafica(fig, 430)
    ejes_fecha(fig, curvas[ESTRATEGIAS[0][0]].index.min(), curvas[ESTRATEGIAS[0][0]].index.max())
    fig.update_yaxes(ticksuffix=" €", tickformat=",.0f")
    fig.update_layout(legend=dict(traceorder="reversed"))
    dibujar(fig)

    tabla = tabla.sort_values("final", ascending=False)
    filas = ""
    for i, r in enumerate(tabla.itertuples()):
        color = next(c for col, _, c, *_ in ESTRATEGIAS if col == r.col)
        gan = 100 * (r.final / CAPITAL - 1)
        filas += (f'<tr class="{"gana" if i == 0 else ""}"><td><span class="punto" style="background:{color}"></span>'
                  f'{r.nombre}</td><td>{eur(r.final)}</td>'
                  f'<td class="{"pos" if gan >= 0 else "neg"}">{pct(gan, 0, True)}</td>'
                  f'<td>{r.operaciones}</td><td>{eur(r.comisiones)}</td></tr>')
    html('<div class="scroll"><table class="tabla"><thead><tr><th>Estrategia</th><th>Al final</th>'
         '<th>Ganancia</th><th>Operaciones</th><th>Coste de comisiones</th></tr></thead>'
         f'<tbody>{filas}</tbody></table></div>')
    ia = tabla.set_index("col")
    st.caption(
        f"La IA (random forest) compró o vendió {ia.loc['pred_random_forest', 'operaciones']} veces y estuvo "
        f"invertida el {pct(ia.loc['pred_random_forest', 'dias_dentro'], 0)} de los días. "
        "«Coste de comisiones» = lo que tendrías de más si operar fuera gratis. "
        "«Siempre sube» da exactamente lo mismo que «comprar y no tocar»: compra el primer día y nunca vende.")

# ================================================================== 3. LA IA POR DENTRO
with t_ia:
    html('<h2 class="sec">Lo que ve la IA, día a día</h2>'
         '<p class="lead">Arriba, el precio en velas (verde: el día cerró más alto de lo que abrió; rojo: más '
         'bajo). Debajo, una raya por día: verde si la IA acertó si subía o bajaba, roja si falló.</p>')
    tk2 = elegir_empresa("ia_empresa")
    c1, c2 = st.columns([1, 1])
    with c1:
        per2 = elegir_periodo("ia_periodo")
    with c2:
        modelo = st.segmented_control("Modelo", ["Random forest", "Regresión logística"],
                                      default="Random forest", key="ia_modelo") or "Random forest"
    clave = "random_forest" if modelo == "Random forest" else "logistica"

    p = D["pred"][per2]
    p = p[p["ticker"] == tk2].copy()
    precios = D["precios"][per2][tk2]
    fechas = precios.index
    p["dia"] = [fechas[fechas.get_loc(d) + 1] for d in p.index]   # el día en que se ve el resultado
    p["acierto"] = p[f"pred_{clave}"] == p["objetivo"]

    n_ok, n = int(p["acierto"].sum()), len(p)
    html(f'<div class="resumen"><span>En todo el periodo: <b class="pos">{n_ok}</b> aciertos de {n} días '
         f'(<b>{pct(100 * n_ok / n)}</b>)</span><span>Fallos: <b class="neg">{n - n_ok}</b></span>'
         f'<span>Una moneda acertaría más o menos el 50 %</span></div>')

    ventana = st.segmented_control("Ver", ["3 meses", "6 meses", "1 año", "Todo"], default="6 meses",
                                   key="ia_ventana") or "6 meses"
    meses = {"3 meses": 3, "6 meses": 6, "1 año": 12, "Todo": None}[ventana]
    fin = p["dia"].max()
    pv = p if meses is None else p[p["dia"] > fin - pd.DateOffset(months=meses)]
    velas = precios.loc[pv["dia"].min():fin]
    nv = len(pv)
    # Días sin bolsa (fines de semana y festivos) fuera del eje, para que no queden huecos
    festivos = pd.bdate_range(velas.index.min(), fin).difference(velas.index)
    huecos = [dict(bounds=["sat", "mon"]), dict(values=[d.strftime("%Y-%m-%d") for d in festivos])]

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.8, 0.2], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(
        x=velas.index, open=velas["Open"], high=velas["High"], low=velas["Low"], close=velas["Close"],
        increasing=dict(line=dict(color=UP, width=1), fillcolor=UP),
        decreasing=dict(line=dict(color=DOWN, width=1), fillcolor=DOWN),
        name="Precio", showlegend=False), row=1, col=1)
    texto = np.where(pv[f"pred_{clave}"] == 1, "SUBE", "BAJA")
    fig.add_trace(go.Bar(
        x=pv["dia"], y=np.ones(nv), marker=dict(color=np.where(pv["acierto"], UP, DOWN), line=dict(width=0)),
        customdata=np.column_stack([texto, pv["rent_manana"].round(2),
                                    np.where(pv["acierto"], "acierto", "fallo")]),
        hovertemplate="%{x|%d/%m/%Y}: la IA dijo %{customdata[0]} · pasó %{customdata[1]:+.2f} % · "
                      "%{customdata[2]}<extra></extra>",
        showlegend=False, name=""), row=2, col=1)
    estilo_grafica(fig, 500)
    fig.update_layout(bargap=0.15, hovermode="closest", xaxis_rangeslider_visible=False)
    fig.update_xaxes(rangebreaks=huecos)
    ejes_fecha(fig, velas.index.min(), fin, dias_bolsa=velas.index)
    fig.update_yaxes(row=1, col=1, ticksuffix=" €")
    fig.update_yaxes(row=2, col=1, visible=False, range=[0, 1])
    dibujar(fig)

    html('<h2 class="sec">¿Cómo de segura está la IA?</h2>')
    prob = 100 * p[f"prob_{clave}"]
    cerca = ((prob > 45) & (prob < 55)).mean() * 100
    html(f'<p class="lead">Antes de decir «sube» o «baja», la IA calcula una probabilidad. El '
         f'<b style="color:var(--gold)">{pct(cerca, 0)}</b> de los días está entre el 45 % y el 55 %: '
         'casi siempre está diciendo «ni idea, 50/50».</p>')
    fig = go.Figure()
    fig.add_vrect(x0=45, x1=55, fillcolor=GOLD, opacity=0.10, line_width=0,
                  annotation_text="zona «50/50»", annotation_position="top left",
                  annotation_font=dict(color=GOLD, size=12))
    fig.add_trace(go.Histogram(x=prob, xbins=dict(start=30, end=70, size=1),
                               marker=dict(color=BOT2, line=dict(color=INK, width=1)),
                               hovertemplate="%{x} %: %{y} días<extra></extra>", name=""))
    fig.add_vline(x=50, line=dict(color=TEXT, width=1, dash="dot"))
    estilo_grafica(fig, 320)
    fig.update_layout(hovermode="closest", showlegend=False)
    fig.update_xaxes(range=[30, 70], ticksuffix=" %", title=dict(text="Probabilidad de que suba, según la IA",
                                                                 font=dict(color=MUTED, size=12)))
    fig.update_yaxes(title=dict(text="Días", font=dict(color=MUTED, size=12)))
    dibujar(fig)

# ================================================================== 4. LOS 5 FALLOS
with t_fallos:
    html('<h2 class="sec">Los 5 peores fallos</h2>'
         '<p class="lead">Los cinco días de 2023 – 2025 en que la acción más se movió y los dos modelos se '
         'equivocaron (como mucho uno por fecha). Detrás de cada uno hay una noticia que la IA no podía '
         'ver: solo mira precios de días anteriores.</p>')
    tarjetas = ""
    for f in D["fallos"].itertuples():
        sube = f.movimiento_pct > 0
        dominio = urlparse(f.fuente).netloc.removeprefix("www.")
        tarjetas += (
            f'<article class="fallo"><div class="cuando">{fecha(f.dia)} · {escape(f.empresa)}</div>'
            f'<div class="golpe"><span class="chip {"sube" if f.ia_dijo == "SUBE" else "baja"}">'
            f'La IA dijo {f.ia_dijo}</span>'
            f'<span class="mov {"pos" if sube else "neg"}">{pct(f.movimiento_pct, 1, True)}</span>'
            f'<span style="color:var(--muted)">{"subió" if sube else "bajó"} de verdad</span></div>'
            f'<h3>{nbsp(f.titular)}</h3><p>{nbsp(f.explicacion)}</p>'
            f'<div class="pie"><span>La IA daba un {pct(100 * f.prob_sube_random_forest, 0)} de que subiera '
            f'(random forest)</span><a href="{escape(f.fuente)}" target="_blank" rel="noopener">'
            f'Fuente: {escape(dominio)}{ICONO_ENLACE}</a></div></article>')
    html(f'<div class="fallos">{tarjetas}</div>')
    html('<p class="lead" style="margin-top:1.4rem">Cuatro de los cinco son días de <b>presentación de '
         'resultados</b>; el quinto, un pánico bancario que empezó en Suiza. Los días que más importan son '
         'los días de noticias, y esos son justo los que un bot de precios no puede ver.</p>')

# ================================================================== 5. ÉPOCAS Y 2.ª OPORTUNIDAD
with t_epocas:
    html('<h2 class="sec">¿Funciona al menos en alguna época?</h2>'
         '<p class="lead">Separé los días del examen en tres grupos iguales según los «nervios» del mercado '
         '(volatilidad de los 20 días anteriores). Acierto de cada estrategia en cada grupo:</p>')
    E = D["epocas"]
    alcance = st.pills("Empresas", ["Las 5 juntas"] + list(EMPRESAS.values()), default="Las 5 juntas",
                       key="ep_empresa") or "Las 5 juntas"
    e = E[E["empresa"] == alcance].set_index("epoca")
    cols = ["IA - Regresión logística", "IA - Random forest", "Regla: siempre sube", "Regla: mañana igual que hoy"]
    cab = ["IA logística", "IA random forest", "Siempre sube", "Mañana igual"]
    filas = ""
    for ep in ["Tranquila", "Normal", "Movida"]:
        fila = e.loc[ep]
        mejor = max(cols, key=lambda c: fila[c])
        celdas = "".join(f'<td class="{"mejor" if c == mejor else ""}">{pct(fila[c])}</td>' for c in cols)
        filas += (f'<tr><td>{ep}<br><small style="color:var(--muted)">se mueve {pct(fila["movimiento_medio"])}'
                  f'/día</small></td>{celdas}</tr>')
    html('<div class="scroll"><table class="tabla"><thead><tr><th>Época</th>'
         + "".join(f"<th>{c}</th>" for c in cab) + f'</tr></thead><tbody>{filas}</tbody></table></div>')
    st.caption(f"Margen de error por suerte: ±{pct(e['margen_error'].iloc[0])[:-2]} puntos. "
               "En oro, la mejor de cada fila.")
    html('<p class="lead">En ninguna época la IA pasa de la zona de «pura suerte». Y en las épocas '
         'movidas lo hace peor: los días en que dice «baja» la acción sube de media más que los días en que '
         'dice «sube». Se sale justo antes de los rebotes. Ojo: en 2023 – 2025 no hubo ningún crash grande, '
         'así que no sabemos cómo se portaría en una crisis de verdad.</p>')

    html('<h2 class="sec">Segunda oportunidad: validación y 2026</h2>'
         f'<p class="lead">Entrené con 2015 – 2020 y probé {R["combinaciones"]} combinaciones de variables y '
         'ajustes mirando solo 2021 – 2022. La ganadora se reentrenó con 2015 – 2022 y se examinó una sola '
         'vez en 2023 – 2025 y en 2026.</p>')
    html(duelo("¿Es buena la mejor versión?", "Acierto en la validación 2021 – 2022.",
               ("Mejor de 50 versiones de la IA", f"{R['elegido_modelo']}, {R['elegido_variables'].lower()}",
                R["mejor_validacion"]),
               ("Mejor de 50 monedas al azar", "media de 2.000 simulaciones", R["mejor_moneda"]),
               60, pct))
    orden = ["IA original - Regresión logística", "IA original - Random forest", "IA mejorada con validación",
             "Siempre sube (= comprar y no tocar)", "Mañana igual que hoy"]
    nombres = ["IA original · logística", "IA original · random forest", "IA mejorada (validación)",
               "Comprar y no tocar", "Mañana igual que hoy"]
    filas = ""
    for o, nmb in zip(orden, nombres):
        r = F.loc[o]
        celdas = ""
        for c in ["acierto 2023-25", "€ 2023-25", "acierto 2026", "€ 2026"]:
            mejor = F[c].idxmax() == o
            v = pct(r[c]) if c.startswith("acierto") else eur(r[c])
            celdas += f'<td class="{"mejor" if mejor else ""}">{v}</td>'
        filas += f"<tr><td>{nmb}</td>{celdas}</tr>"
    html('<div class="scroll"><table class="tabla"><thead><tr><th>Estrategia</th><th>Acierto 23–25</th>'
         '<th>5.000 € → 23–25</th><th>Acierto 2026</th><th>5.000 € → 2026</th></tr></thead>'
         f'<tbody>{filas}</tbody></table></div>')
    st.caption(f"2026: del 2 ene al {fecha(R['ultimo_dia_2026'])}. Margen por suerte: "
               f"±{pct(R['margen_2023_25'])[:-2]} puntos en 2023 – 25 y ±{pct(R['margen_2026'])[:-2]} en 2026.")
    html('<p class="lead">La validación eligió prácticamente el mismo modelo que ya tenía, y no mejoró. '
         'En 2026 la IA vuelve a quedarse por debajo de comprar y no tocar, en acierto y en dinero.</p>')
    with st.expander(f"Ver las {R['combinaciones']} combinaciones probadas"):
        v = D["validacion"].rename(columns={"acierto_validacion": "Acierto validación (%)",
                                            "pct_dice_sube": "Dice «sube» (%)"})
        st.dataframe(v.round(1), hide_index=True, width="stretch")

# ================================================================== 6. APRENDE
with t_aprende:
    rf = D["fase2"][D["fase2"]["modelo"] == "random_forest"]
    rf_train, rf_test = 100 * rf["acierto_train"].mean(), 100 * rf["acierto_test"].mean()
    log4 = D["fase4"][D["fase4"]["estrategia"] == "IA - Regresión logística"]
    log_sin, log_con = log4["final_sin_comision_eur"].sum(), log4["final_eur"].sum()
    html('<h2 class="sec">Aprende en 5 minutos</h2>'
         '<p class="lead">Lo justo para entender este proyecto y para no caer en las promesas de los '
         '«bots que te hacen rico».</p>')
    with st.expander("¿Qué es un baseline?", expanded=True):
        st.markdown(
            "Una **regla tonta** con la que comparar. Si una IA no gana a algo tan simple como "
            "*«siempre sube»* o *«compra y no toques»*, no sirve, por muy complicada que sea.\n\n"
            "Aquí usé tres: **siempre sube**, **mañana igual que hoy** y **comprar y no tocar**. "
            "La más aburrida ganó.")
    with st.expander("¿Qué es el sobreajuste?"):
        st.markdown(
            "Es **aprenderse de memoria los exámenes del año pasado** y suspender el nuevo.\n\n"
            f"El random forest acertaba un {pct(rf_train, 0)} de media con los años con los que aprendió, "
            f"pero solo un {pct(rf_test, 0)} con años nuevos. Muchos bots enseñan resultados "
            "espectaculares… con datos que ya conocían.")
    with st.expander("¿Qué es la validación?"):
        st.markdown(
            "Un **examen de práctica**. Separas unos años (aquí 2021 – 2022) para probar ideas, y guardas "
            "el examen de verdad (2023 – 2025) para el final, **una sola vez**.\n\n"
            "Si eliges el modelo mirando el examen final, ese examen ya no vale: has hecho trampa sin "
            "darte cuenta. Y cuidado: si pruebas 50 cosas, alguna parece buena **por pura suerte**.")
    with st.expander("¿Qué es la volatilidad?"):
        st.markdown(
            "Lo **nerviosa** que está una acción: cuánto sube y baja cada día. Aquí la mido con cuánto se "
            "movió en los 20 días anteriores.\n\n"
            "Mucha volatilidad = más riesgo: puedes ganar o perder mucho en poco tiempo.")
    with st.expander("¿Por qué importan las comisiones?"):
        st.markdown(
            "Cada vez que compras o vendes, el bróker se queda una parte (aquí, un 0,1 %). Parece nada, "
            "pero un bot que opera cientos de veces lo paga cientos de veces.\n\n"
            f"En 2023 – 2025, sin comisiones la IA (regresión logística) habría acabado con "
            f"{eur(log_sin)} en vez de {eur(log_con)}. "
            "Comprar y no tocar paga solo dos veces: al comprar y al vender.")
    with st.expander("¿Por qué desconfiar de los bots que prometen hacerte rico?"):
        st.markdown(
            "- **Si funcionara de verdad, no te lo venderían**: lo usarían ellos.\n"
            "- **Te enseñan el pasado**: es fácil ganar con datos que ya conoces (sobreajuste).\n"
            "- **Te enseñan la mejor de mil pruebas**: alguna sale bien por suerte.\n"
            "- **No te dicen las comisiones** ni con qué compararlo (baseline).\n"
            "- **Las noticias mueven la bolsa**, y un bot que mira precios no las ve venir.\n\n"
            "Pregunta siempre: *¿gana a comprar y no tocar, con comisiones, en años que no ha visto?*")
    with st.expander("Bonus: accuracy, precisión y recall"):
        st.markdown(
            "Imagina un amigo que cada noche te dice «mañana sube» o «mañana baja»:\n\n"
            "- **Accuracy (acierto):** de todos los días, ¿en cuántos acertó?\n"
            "- **Precisión:** cuando dijo «sube», ¿cuántas veces subió de verdad?\n"
            "- **Recall (cobertura):** de los días que subió, ¿cuántos avisó?")

html('<div class="pie-pagina">Datos: Yahoo Finance mediante <a href="https://github.com/ranaroussi/yfinance" '
     'target="_blank" rel="noopener">yfinance</a>. Modelos: <a href="https://scikit-learn.org" target="_blank" '
     'rel="noopener">scikit-learn</a>. Página: <a href="https://streamlit.io" target="_blank" rel="noopener">'
     'Streamlit</a> y Plotly. Programado con ayuda de Claude Code. '
     'Rentabilidades pasadas no garantizan rentabilidades futuras.</div>')
