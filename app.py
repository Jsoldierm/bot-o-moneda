"""
FASE 7 - LA PÁGINA: "¿Bot o moneda?"  (español / English)
App de Streamlit que ENSEÑA los resultados de las fases 1-6B.
No entrena ni cambia ningún modelo: solo lee los CSV de resultados/ y data/.

Para abrirla: doble clic en "Abrir app.bat" (Windows) o, en una terminal:
    .venv\\Scripts\\python -m streamlit run app.py
"""

import json
from html import escape
from io import StringIO
from urllib.parse import urlparse

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
import streamlit.components.v1 as components
from plotly.subplots import make_subplots

import carrera
from comun import DATOS, EMPRESAS, RESULTADOS, cargar_precios
from fase4_simulador import CAPITAL, simular

st.set_page_config(page_title="¿Bot o moneda?", page_icon=":material/toll:", layout="wide")

# ------------------------------------------------------------------ IDIOMA
# Se elige con el botón de arriba; también vale el enlace ...?lang=en
if "idioma" not in st.session_state:
    st.session_state.idioma = "EN" if st.query_params.get("lang", "").lower() == "en" else "ES"
EN = st.session_state.idioma == "EN"


def L(es: str, en: str) -> str:
    """Devuelve el texto en el idioma elegido."""
    return en if EN else es


# ------------------------------------------------------------------ COLORES
INK, SURF, SURF2, LINE = "#0A0E13", "#111821", "#18212C", "#243040"
TEXT, MUTED = "#E8EDF2", "#97A6B6"
GOLD = "#E3B341"          # la "moneda": comprar y no tocar
BOT1, BOT2, BOT3 = "#8AB4F8", "#4F86EC", "#C3D2EA"   # la familia del "bot"
GREY = "#8C96A3"
UP, DOWN = "#2FBF71", "#F0565B"

ESTRATEGIAS = [  # columna, nombre, color, estilo de línea, grosor
    ("pred_comprar_y_no_tocar", L("Comprar y no tocar", "Buy and hold"), GOLD, "solid", 3.2),
    ("pred_logistica", L("IA · Regresión logística", "AI · Logistic regression"), BOT1, "solid", 1.8),
    ("pred_random_forest", L("IA · Random forest", "AI · Random forest"), BOT2, "solid", 1.8),
    ("pred_mejorada", L("IA mejorada (validación)", "Improved AI (validation)"), BOT3, "dash", 1.6),
    ("pred_igual_que_hoy", L("Regla · Mañana igual que hoy", "Rule · Tomorrow like today"), GREY, "dot", 1.6),
]
NOMBRE_A_TICKER = {v: k for k, v in EMPRESAS.items()}
PERIODOS = ["2023 – 2025", "2026"]
MESES_ES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MESES = MESES_EN if EN else MESES_ES
EPOCA = {"Tranquila": L("Tranquila", "Calm"), "Normal": "Normal", "Movida": L("Movida", "Volatile")}
# Traducción de los nombres que guardó la Fase 6B
TRAD_6B = {
    "Base (6 de la Fase 2)": "Base (the 6 from Phase 2)", "Base + tendencia larga": "Base + long trend",
    "Base + volumen": "Base + volume", "Base + mercado (IBEX)": "Base + market (IBEX)",
    "Todas (12)": "All (12)", "Logística muy prudente (C=0,01)": "Very cautious logistic (C=0.01)",
    "Logística normal (C=1)": "Normal logistic (C=1)", "Random forest pequeño (prof. 3)": "Small random forest (depth 3)",
    "Random forest medio (prof. 4)": "Medium random forest (depth 4)",
    "Random forest grande (prof. 6)": "Large random forest (depth 6)",
    "Un modelo por empresa": "One model per company", "Un modelo con las 5 juntas": "One model for all 5",
}
ICONO_ENLACE = ('<svg aria-hidden="true" width="13" height="13" viewBox="0 0 24 24" fill="none" '
                'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
                'style="margin-left:.3rem;vertical-align:-1px"><path d="M7 17 17 7"/><path d="M8 7h9v9"/></svg>')


def tr6b(s: str) -> str:
    return TRAD_6B.get(s, s) if EN else s


# ------------------------------------------------------------------ FORMATO
NBSP = " "   # espacio que no se parte de línea


def eur(x: float) -> str:
    if EN:
        return f"€{x:,.0f}"
    return f"{x:,.0f}".replace(",", ".") + NBSP + "€"


def pct(x: float, dec: int = 1, signo: bool = False) -> str:
    s = f"{x:+.{dec}f}" if signo else f"{x:.{dec}f}"
    return s + "%" if EN else s.replace(".", ",") + NBSP + "%"


def num(x: float, dec: int = 1) -> str:
    s = f"{x:.{dec}f}"
    return s if EN else s.replace(".", ",")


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
    for col, *_ in ESTRATEGIAS:
        curva, ops = simular(p[col], p["rent_manana"])
        sin_com, _ = simular(p[col], p["rent_manana"], comision=0)
        curvas[col] = curva
        filas.append({"col": col, "final": curva.iloc[-1], "operaciones": ops,
                      "comisiones": sin_com.iloc[-1] - curva.iloc[-1], "dias_dentro": 100 * p[col].mean()})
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
/* ---------- Microinteracciones (skill emil-design-eng) ----------
   Solo controles: los datos (barras, cifras, gráficas) no se animan nunca. */
:root {{ --ease-out: cubic-bezier(0.23, 1, 0.32, 1); --ease-in-out: cubic-bezier(0.77, 0, 0.175, 1); }}

/* Enlaces: cambio de color suave; el hover solo con ratón (en el móvil se quedaría pegado) */
a {{ color: var(--bot); text-underline-offset: 3px;
     text-decoration-color: color-mix(in srgb, currentColor 45%, transparent);
     transition: color 150ms ease, text-decoration-color 150ms ease; }}
@media (hover: hover) and (pointer: fine) {{
  a:hover {{ color: var(--text); text-decoration-color: currentColor; }}
}}

/* Botones de empresa, periodo, modelo e idioma: se hunden un poco al pulsar */
button[data-variant="pills"], button[data-variant="segmented_control"] {{
  transition: transform 160ms var(--ease-out), background-color 150ms ease, border-color 150ms ease, color 150ms ease; }}
button[data-variant="pills"][data-pressed] {{ transform: scale(0.95); }}
button[data-variant="segmented_control"][data-pressed] {{ transform: scale(0.95); }}

/* Pestañas: color suave al pasar, hundimiento al pulsar, indicador que se desliza */
[data-testid="stTab"] {{ transition: color 150ms ease, transform 160ms var(--ease-out); padding: .45rem .6rem;
  border-radius: 6px; }}
[data-testid="stTab"][data-pressed] {{ transform: scale(0.95); }}
[role="tablist"] [data-testid="stTab"] .react-aria-SelectionIndicator {{
  transition: translate 200ms var(--ease-in-out), background-color 200ms ease; }}
/* Con el teclado (flechas), el indicador salta sin animación */
[role="tablist"]:has([data-focus-visible]) [data-testid="stTab"] .react-aria-SelectionIndicator {{ transition: none; }}

/* Desplegables de Aprende: el hover nativo solo con ratón */
[data-testid="stExpander"] summary {{ transition: background-color 150ms ease; }}
@media (hover: none) {{ [data-testid="stExpander"] summary:hover:not(:active) {{ background-color: transparent; }} }}

/* Enlace a la fuente de cada fallo: se hunde al pulsar */
.fallo .pie a {{ display: inline-flex; align-items: center; transition: transform 160ms var(--ease-out), color 150ms ease,
  text-decoration-color 150ms ease; }}
.fallo .pie a:active {{ transform: scale(0.95); }}

/* Foco con teclado: el mismo contorno dorado en todo, y sin transición (aparece al instante) */
a:focus-visible, button[data-variant][data-focus-visible], [data-testid="stExpander"] summary:focus-visible {{
  outline: 2px solid var(--gold); outline-offset: 2px; box-shadow: none !important; border-radius: 4px; }}
[data-testid="stTab"][data-focus-visible] {{ outline: 2px solid var(--gold); outline-offset: -2px;
  box-shadow: none !important; border-radius: 4px; }}

/* Entrada del título al abrir la app: el texto está SIEMPRE a opacidad completa; solo sube 8 px.
   Si la animación no llega a ejecutarse, el texto se lee igual (como mucho, 8 px más abajo). */
@keyframes subir {{ from {{ transform: translateY(8px); }} to {{ transform: translateY(0); }} }}
@media (prefers-reduced-motion: no-preference) {{
  .titulo {{ animation: subir 320ms var(--ease-out) backwards; }}
  .subtitulo {{ animation: subir 320ms var(--ease-out) 45ms backwards; }}
  .veredicto {{ animation: subir 320ms var(--ease-out) 100ms backwards; }}
}}

/* Movimiento reducido: fuera los movimientos, se quedan los cambios de color */
@media (prefers-reduced-motion: reduce) {{
  button[data-variant][data-pressed], [data-testid="stTab"][data-pressed], .fallo .pie a:active {{ transform: none; }}
  [role="tablist"] [data-testid="stTab"] .react-aria-SelectionIndicator {{ transition: none; }}
}}

/* Aviso siempre visible */
.aviso {{ position: fixed; inset: 0 0 auto 0; z-index: 999990; background: var(--gold); color: #17130A;
  font-weight: 700; font-size: .95rem; letter-spacing: .005em; text-align: center; padding: .6rem 1rem;
  box-shadow: 0 6px 18px rgba(0,0,0,.45); }}
.aviso b {{ font-weight: 800; }}

/* Pestañas */
[data-testid="stTab"] p {{ font-size: 1rem; font-weight: 600; white-space: nowrap; }}

/* Cabecera */
.titulo {{ font-stretch: 118%; font-weight: 800; font-size: clamp(2.6rem, 8vw, 5rem); line-height: .95;
  letter-spacing: -0.03em; margin: 1.2rem 0 .5rem; color: var(--text); }}
.titulo .q {{ color: var(--gold); }}
.subtitulo {{ font-size: clamp(1.1rem, 2.6vw, 1.45rem); color: var(--muted); margin: 0 0 2rem; font-weight: 500; }}
.veredicto {{ font-size: clamp(1.15rem, 2.4vw, 1.4rem); line-height: 1.5; max-width: 62ch; margin: 0 0 2.4rem; }}
.veredicto strong {{ color: var(--gold); font-weight: 800; }}
h2.sec {{ font-stretch: 112%; font-weight: 750; font-size: clamp(1.45rem, 3.4vw, 2rem); letter-spacing: -0.02em;
  margin: 2.6rem 0 .5rem; }}
h3.sub {{ font-stretch: 112%; font-weight: 750; font-size: 1.25rem; letter-spacing: -0.02em; margin: .4rem 0 .3rem; }}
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

/* Tablas */
table.tabla {{ width: 100%; border-collapse: collapse; font-size: .98rem; margin: .4rem 0 1rem; border: 0; }}
.tabla th, .tabla td {{ border: 0 !important; background: transparent !important; }}
.tabla thead tr {{ border-bottom: 1px solid var(--line); }}
.tabla tbody tr {{ border-bottom: 1px solid var(--line); }}
.tabla th {{ text-align: right; color: var(--muted); font-weight: 600; font-size: .82rem; padding: .55rem .6rem; }}
.tabla th:first-child, .tabla td:first-child {{ text-align: left; padding-left: 0; }}
.tabla td {{ text-align: right; padding: .6rem .6rem; }}
.tabla tr.gana td {{ color: var(--gold); font-weight: 700; }}
.tabla td.mejor {{ color: var(--gold); font-weight: 700; }}
.tabla td small, .tabla th small {{ display: block; color: var(--muted); font-weight: 500; font-size: .78rem; }}
.punto {{ display: inline-block; width: .7rem; height: .7rem; border-radius: 2px; margin-right: .5rem; vertical-align: -1px; }}
.pos {{ color: var(--up); }} .neg {{ color: var(--down); }}
.scroll {{ overflow-x: auto; }}
.chip {{ display: inline-block; padding: .18rem .55rem; border-radius: 999px; font-size: .8rem; font-weight: 700;
  letter-spacing: .02em; }}
.chip.sube {{ background: rgba(47,191,113,.16); color: var(--up); }}
.chip.baja {{ background: rgba(240,86,91,.16); color: var(--down); }}
.resumen {{ display: flex; flex-wrap: wrap; gap: .4rem 1.6rem; margin: .2rem 0 .8rem; font-size: 1rem; }}
.resumen b {{ font-weight: 800; }}
.medidas {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1.2rem; border-top: 1px solid var(--line);
  padding-top: 1rem; margin: 0 0 1rem; max-width: 62rem; }}
.medidas b {{ display: block; margin-bottom: .2rem; }}
.medidas span {{ color: var(--muted); font-size: .93rem; line-height: 1.5; }}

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

/* Reseñas */
.resena-media {{ display: flex; align-items: baseline; gap: .7rem; margin: .4rem 0 1.4rem; }}
.resena-media b {{ font-size: 2.4rem; font-weight: 750; color: var(--text); }}
.resena-media span {{ color: var(--muted); }}
.resena {{ background: {SURF}; border: 1px solid var(--line); border-radius: 12px; padding: .9rem 1.1rem; margin-bottom: .7rem; }}
.resena .estrellas {{ color: {GOLD}; letter-spacing: .1em; }}
.resena .fecha {{ color: var(--muted); font-size: .85rem; margin-left: .6rem; }}
.resena p {{ margin: .45rem 0 0; color: var(--text); white-space: pre-wrap; overflow-wrap: anywhere; }}
.pie-pagina {{ border-top: 1px solid var(--line); margin-top: 3rem; padding-top: 1.2rem; color: var(--muted); font-size: .9rem; line-height: 1.6; }}

@media (max-width: 760px) {{
  [data-testid="stMainBlockContainer"] {{ padding: 5.4rem 1rem 3rem; }}
  .aviso {{ font-size: .86rem; padding: .55rem .8rem; }}
  .fila {{ grid-template-columns: 1fr 6.2rem; gap: .35rem .8rem; }}
  .fila .lab {{ grid-column: 1 / -1; }}
  .pasos {{ grid-template-columns: 1fr 1fr; }}
  .paso:nth-child(3) {{ border-left: 0; padding-left: 0; }}
  .fallos, .medidas {{ grid-template-columns: 1fr; }}
  .scroll .tabla {{ font-size: .9rem; min-width: 36rem; }}
  .tabla th, .tabla td {{ padding: .5rem .45rem; white-space: nowrap; }}
  .tabla td:first-child {{ white-space: normal; min-width: 9.5rem; }}
}}
</style>
<div class="aviso" role="note"><b>{L("Proyecto educativo.", "Educational project.")}</b>
{L("No es un consejo financiero.", "Not financial advice.")}</div>""")


def estilo_grafica(fig, alto=420):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Archivo, system-ui, sans-serif", color=TEXT, size=13),
        margin=dict(l=4, r=8, t=12, b=8), height=alto, separators=".," if EN else ",.",
        legend=dict(orientation="h", yanchor="top", y=-0.12, x=0, font=dict(size=12), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor=SURF2, bordercolor=LINE, font=dict(family="Archivo", color=TEXT)),
        hovermode="x unified",
    )
    fig.update_xaxes(gridcolor=LINE, zeroline=False, showline=False, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=LINE, zeroline=False, showline=False, tickfont=dict(color=MUTED))
    return fig


def ejes_euros(fig, **kw):
    if EN:
        fig.update_yaxes(tickprefix="€", tickformat=",.0f", **kw)
    else:
        fig.update_yaxes(ticksuffix=" €", tickformat=",.0f", **kw)


def ejes_fecha(fig, inicio, fin, dias_bolsa=None, **kw):
    """Marcas del eje de fechas en el idioma elegido («jul 2025», «ago», …).
    Con dias_bolsa, cada marca se mueve al primer día de bolsa del mes (si el día 1 cae en
    fin de semana, la gráfica sin fines de semana la escondería)."""
    inicio, fin = pd.Timestamp(inicio), pd.Timestamp(fin)
    dias = (fin - inicio).days
    if dias > 500:   # periodos largos: solo los años, para que quepa en el móvil
        # Si el periodo empieza en los primeros días de enero (2-ene), su año también lleva marca
        marcas = [max(m, inicio) for m in pd.date_range(f"{inicio.year}-01-01", fin, freq="YS")
                  if m >= inicio - pd.Timedelta(days=10)]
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
    fig.update_xaxes(tickvals=marcas, ticktext=texto, tickangle=0,
                     hoverformat="%b %d, %Y" if EN else "%d/%m/%Y", **kw)


def dibujar(fig):
    st.plotly_chart(fig, config={"displayModeBar": False, "scrollZoom": False}, width="stretch")


def elegir_empresa(clave: str) -> str:
    nombre = st.pills(L("Empresa", "Company"), list(EMPRESAS.values()), default="Santander", key=clave)
    return NOMBRE_A_TICKER[nombre or "Santander"]


def elegir_periodo(clave: str) -> str:
    return st.segmented_control(L("Periodo", "Period"), PERIODOS, default=PERIODOS[0], key=clave) or PERIODOS[0]


def duelo(titulo, nota, bot, coin, maximo, formato):
    """Dos barras enfrentadas: Bot (azul) contra Moneda (oro)."""
    filas = ""
    for (lab, sub, val), clase in [(bot, "bot"), (coin, "coin")]:
        ancho = max(2, 100 * val / maximo)
        filas += (f'<div class="fila"><div class="lab">{lab}<small>{sub}</small></div>'
                  f'<div class="pista"><div class="barra {clase}" style="width:{ancho:.1f}%"></div></div>'
                  f'<div class="val {clase}">{formato(val)}</div></div>')
    return f'<div class="duelo"><h3>{nbsp(titulo)}</h3><p class="nota">{nbsp(nota)}</p>{filas}</div>'


# ------------------------------------------------------------------ BOTÓN DE IDIOMA
_, c_idioma = st.columns([4, 1])
with c_idioma:
    elegido = st.segmented_control("Idioma / Language", ["ES", "EN"], default=st.session_state.idioma,
                                   key="selector_idioma", label_visibility="collapsed")
if elegido and elegido != st.session_state.idioma:
    st.session_state.idioma = elegido
    st.query_params["lang"] = elegido.lower()
    st.rerun()

# ------------------------------------------------------------------ PESTAÑAS
t_inicio, t_sim, t_ia, t_fallos, t_epocas, t_aprende, t_resenas = st.tabs([
    L("Inicio", "Home"), L("Simulador", "Simulator"), L("La IA por dentro", "Inside the AI"),
    L("Los 5 fallos", "The 5 misses"), L("Épocas y 2.ª oportunidad", "Regimes & 2nd chance"),
    L("Aprende", "Learn"), L("Reseñas", "Reviews")])

# ================================================================== 1. INICIO
with t_inicio:
    ia_23 = F.loc["IA original - Regresión logística", "€ 2023-25"]
    bh_23 = F.loc["Siempre sube (= comprar y no tocar)", "€ 2023-25"]
    mej_26 = F.loc["IA mejorada con validación", "€ 2026"]
    bh_26 = F.loc["Siempre sube (= comprar y no tocar)", "€ 2026"]
    ultimo = fecha(R["ultimo_dia_2026"])

    html(L('<h1 class="titulo">¿Bot <span class="q">o moneda</span>?</h1>',
           '<h1 class="titulo">Bot <span class="q">or coin</span>?</h1>')
         + f'<p class="subtitulo">{L("¿Puede una IA predecir la bolsa española?", "Can an AI predict the Spanish stock market?")}</p>'
         + L('<p class="veredicto"><strong>No.</strong> Entrené una IA con los precios de cinco empresas del '
             'IBEX 35 para adivinar si mañana sube o baja. Con datos que nunca había visto, no consiguió ganar '
             'a la estrategia más aburrida: <strong>comprar y no tocar</strong>.</p>',
             '<p class="veredicto"><strong>No.</strong> I trained an AI on the prices of five IBEX 35 '
             'companies to guess whether tomorrow the stock goes up or down. On data it had never seen, it '
             'could not beat the most boring strategy: <strong>buy and hold</strong>.</p>'))

    html(duelo(L("Si pones 5.000 € en 2023 – 2025", "If you invest €5,000 in 2023 – 2025"),
               L("1.000 € en cada empresa, con una comisión del 0,1 % por compra o venta.",
                 "€1,000 in each company, with a 0.1% fee per buy or sell."),
               (L("Sigue a la IA", "Follow the AI"), L("Regresión logística", "Logistic regression"), ia_23),
               (L("Compra y no toques", "Buy and hold"), L("La moneda: no predice nada", "The coin: predicts nothing"), bh_23),
               bh_23 * 1.04, eur)
         + duelo(L("La mejor de 50 versiones de la IA contra la mejor de 50 monedas",
                   "The best of 50 AI versions against the best of 50 coins"),
                 L("Acierto en la validación 2021 – 2022. Si pruebas muchas cosas, alguna parece buena por suerte.",
                   "Accuracy on the 2021 – 2022 validation set. Try enough things and one looks good by luck."),
                 (L("Mejor versión de la IA", "Best AI version"),
                  L(f"de {R['combinaciones']} combinaciones probadas", f"out of {R['combinaciones']} combinations tried"),
                  R["mejor_validacion"]),
                 (L("Mejor moneda al azar", "Best random coin"),
                  L(f"de {R['combinaciones']} monedas lanzadas", f"out of {R['combinaciones']} coins tossed"),
                  R["mejor_moneda"]),
                 60, pct)
         + duelo(L("2026: un examen totalmente nuevo", "2026: a completely new exam"),
                 L(f"Del 2 ene al {ultimo}. Datos descargados después de terminar el modelo. 5.000 € al empezar.",
                   f"From 2 Jan to {ultimo}. Data downloaded after the model was finished. €5,000 to start."),
                 (L("IA mejorada con validación", "AI improved with validation"),
                  L("segunda oportunidad", "second chance"), mej_26),
                 (L("Compra y no toques", "Buy and hold"), L("la misma moneda aburrida", "the same boring coin"), bh_26),
                 bh_26 * 1.04, eur))

    html(f'<h2 class="sec">{L("Cómo lo he comprobado", "How I tested it")}</h2>'
         f'<p class="lead">{L("Sin trampas con las fechas: la IA nunca vio los años en los que se la examina.", "No cheating with dates: the AI never saw the years it is tested on.")}</p>'
         '<div class="pasos">'
         + L('<div class="paso"><b>Datos</b><span>Precios diarios desde 2015 de Inditex, Santander, Iberdrola, '
             'Telefónica y Repsol.</span></div>'
             '<div class="paso"><b>Aprende</b><span>2015 – 2022. Variables sencillas: subidas recientes, medias '
             'y volatilidad.</span></div>'
             '<div class="paso"><b>Examen</b><span>2023 – 2025, contra tres reglas simples y con comisiones '
             'reales.</span></div>'
             '<div class="paso"><b>Examen sorpresa</b><span>2026, con datos que no existían cuando se hizo '
             'el modelo.</span></div>',
             '<div class="paso"><b>Data</b><span>Daily prices since 2015 for Inditex, Santander, Iberdrola, '
             'Telefónica and Repsol.</span></div>'
             '<div class="paso"><b>Learn</b><span>2015 – 2022. Simple features: recent gains, moving averages '
             'and volatility.</span></div>'
             '<div class="paso"><b>Exam</b><span>2023 – 2025, against three simple rules and with real '
             'fees.</span></div>'
             '<div class="paso"><b>Surprise exam</b><span>2026, with data that did not exist when the model '
             'was built.</span></div>')
         + '</div>')

# ================================================================== 2. SIMULADOR
with t_sim:
    html(f'<h2 class="sec">{L("¿Cuánto tendrías con 1.000 €?", "How much would you have with €1,000?")}</h2>'
         + L('<p class="lead">Cada tarde, si la estrategia dice «sube», compras (o sigues dentro); si dice «baja», '
             'vendes y esperas. Cada compra o venta cuesta un 0,1 %.</p>',
             '<p class="lead">Every afternoon, if the strategy says “up”, you buy (or stay in); if it says '
             '“down”, you sell and wait. Every buy or sell costs 0.1%.</p>'))
    tk = elegir_empresa("sim_empresa")
    per = elegir_periodo("sim_periodo")
    curvas, tabla = simulacion(per, tk)
    nombres = {col: nombre for col, nombre, *_ in ESTRATEGIAS}

    fig = go.Figure()
    fig.add_hline(y=CAPITAL, line=dict(color=MUTED, width=1, dash="dot"))
    for col, nombre, color, dash, ancho in ESTRATEGIAS[::-1]:
        c = curvas[col]
        fig.add_trace(go.Scatter(x=c.index, y=c.values, name=nombre, mode="lines",
                                 line=dict(color=color, dash=dash, width=ancho),
                                 hovertemplate="€%{y:,.0f}" if EN else "%{y:,.0f} €"))
    estilo_grafica(fig, 430)
    ejes_fecha(fig, curvas[ESTRATEGIAS[0][0]].index.min(), curvas[ESTRATEGIAS[0][0]].index.max())
    ejes_euros(fig)
    fig.update_layout(legend=dict(traceorder="reversed"))
    dibujar(fig)

    tabla = tabla.sort_values("final", ascending=False)
    filas = ""
    for i, r in enumerate(tabla.itertuples()):
        color = next(c for col, _, c, *_ in ESTRATEGIAS if col == r.col)
        gan = 100 * (r.final / CAPITAL - 1)
        filas += (f'<tr class="{"gana" if i == 0 else ""}"><td><span class="punto" style="background:{color}"></span>'
                  f'{nombres[r.col]}</td><td>{eur(r.final)}</td>'
                  f'<td class="{"pos" if gan >= 0 else "neg"}">{pct(gan, 0, True)}</td>'
                  f'<td>{r.operaciones}</td><td>{eur(r.comisiones)}</td></tr>')
    html(f'<div class="scroll"><table class="tabla"><thead><tr><th>{L("Estrategia", "Strategy")}</th>'
         f'<th>{L("Al final", "At the end")}</th><th>{L("Ganancia", "Return")}</th>'
         f'<th>{L("Operaciones", "Trades")}</th><th>{L("Coste de comisiones", "Cost of fees")}</th></tr></thead>'
         f'<tbody>{filas}</tbody></table></div>')
    ia = tabla.set_index("col")
    ops_rf, dentro_rf = ia.loc["pred_random_forest", "operaciones"], pct(ia.loc["pred_random_forest", "dias_dentro"], 0)
    st.caption(L(
        f"La IA (random forest) compró o vendió {ops_rf} veces y estuvo invertida el {dentro_rf} de los días. "
        "«Coste de comisiones» = lo que tendrías de más si operar fuera gratis. "
        "«Siempre sube» da exactamente lo mismo que «comprar y no tocar»: compra el primer día y nunca vende.",
        f"The AI (random forest) bought or sold {ops_rf} times and was invested {dentro_rf} of the days. "
        "“Cost of fees” = how much more you would have if trading were free. "
        "“Always up” gives exactly the same as “buy and hold”: it buys on day one and never sells."))

# ================================================================== 3. LA IA POR DENTRO
with t_ia:
    html(f'<h2 class="sec">{L("Lo que ve la IA, día a día", "What the AI sees, day by day")}</h2>'
         + L('<p class="lead">Arriba, el precio en velas (verde: el día cerró más alto de lo que abrió; rojo: más '
             'bajo). Debajo, una raya por día: verde si la IA acertó si subía o bajaba, roja si falló.</p>',
             '<p class="lead">Top: the price as candles (green: the day closed higher than it opened; red: '
             'lower). Below: one stripe per day, green if the AI guessed up/down right, red if it was wrong.</p>'))
    tk2 = elegir_empresa("ia_empresa")
    c1, c2 = st.columns([1, 1])
    with c1:
        per2 = elegir_periodo("ia_periodo")
    with c2:
        modelo = st.segmented_control(L("Modelo", "Model"), ["Random forest", L("Regresión logística", "Logistic regression")],
                                      default="Random forest", key=f"ia_modelo_{EN}") or "Random forest"
    clave = "random_forest" if modelo == "Random forest" else "logistica"

    p = D["pred"][per2]
    p = p[p["ticker"] == tk2].copy()
    precios = D["precios"][per2][tk2]
    fechas = precios.index
    p["dia"] = [fechas[fechas.get_loc(d) + 1] for d in p.index]   # el día en que se ve el resultado
    p["acierto"] = p[f"pred_{clave}"] == p["objetivo"]

    n_ok, n = int(p["acierto"].sum()), len(p)
    html(L(f'<div class="resumen"><span>En todo el periodo: <b class="pos">{n_ok}</b> aciertos de {n} días '
           f'(<b>{pct(100 * n_ok / n)}</b>)</span><span>Fallos: <b class="neg">{n - n_ok}</b></span>'
           f'<span>Una moneda acertaría más o menos el 50 %</span></div>',
           f'<div class="resumen"><span>Whole period: <b class="pos">{n_ok}</b> right out of {n} days '
           f'(<b>{pct(100 * n_ok / n)}</b>)</span><span>Wrong: <b class="neg">{n - n_ok}</b></span>'
           f'<span>A coin would get about 50%</span></div>'))

    ventanas = [L("3 meses", "3 months"), L("6 meses", "6 months"), L("1 año", "1 year"), L("Todo", "All")]
    ventana = st.segmented_control(L("Ver", "Show"), ventanas, default=ventanas[1], key=f"ia_ventana_{EN}") or ventanas[1]
    meses = dict(zip(ventanas, [3, 6, 12, None]))[ventana]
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
        name=L("Precio", "Price"), showlegend=False), row=1, col=1)
    dijo = np.where(pv[f"pred_{clave}"] == 1, L("SUBE", "UP"), L("BAJA", "DOWN"))
    fig.add_trace(go.Bar(
        x=pv["dia"], y=np.ones(nv), marker=dict(color=np.where(pv["acierto"], UP, DOWN), line=dict(width=0)),
        customdata=np.column_stack([dijo, pv["rent_manana"].round(2),
                                    np.where(pv["acierto"], L("acierto", "right"), L("fallo", "wrong"))]),
        hovertemplate=L("%{x|%d/%m/%Y}: la IA dijo %{customdata[0]} · pasó %{customdata[1]:+.2f} % · ",
                        "%{x|%b %d, %Y}: the AI said %{customdata[0]} · actual %{customdata[1]:+.2f}% · ")
                      + "%{customdata[2]}<extra></extra>",
        showlegend=False, name=""), row=2, col=1)
    estilo_grafica(fig, 500)
    fig.update_layout(bargap=0.15, hovermode="closest", xaxis_rangeslider_visible=False)
    fig.update_xaxes(rangebreaks=huecos)
    ejes_fecha(fig, velas.index.min(), fin, dias_bolsa=velas.index)
    ejes_euros(fig, row=1, col=1)
    fig.update_yaxes(row=1, col=1, tickformat=",.1f")
    fig.update_yaxes(row=2, col=1, visible=False, range=[0, 1])
    dibujar(fig)

    html(f'<h2 class="sec">{L("¿Cómo de segura está la IA?", "How sure is the AI?")}</h2>')
    prob = 100 * p[f"prob_{clave}"]
    cerca = ((prob > 45) & (prob < 55)).mean() * 100
    html(L(f'<p class="lead">Antes de decir «sube» o «baja», la IA calcula una probabilidad. El '
           f'<b style="color:var(--gold)">{pct(cerca, 0)}</b> de los días está entre el 45 % y el 55 %: '
           'casi siempre está diciendo «ni idea, 50/50».</p>',
           f'<p class="lead">Before saying “up” or “down”, the AI computes a probability. On '
           f'<b style="color:var(--gold)">{pct(cerca, 0)}</b> of the days it is between 45% and 55%: '
           'it is almost always saying “no idea, 50/50”.</p>'))
    fig = go.Figure()
    fig.add_vrect(x0=45, x1=55, fillcolor=GOLD, opacity=0.10, line_width=0,
                  annotation_text=L("zona «50/50»", "“50/50” zone"), annotation_position="top left",
                  annotation_font=dict(color=GOLD, size=12))
    fig.add_trace(go.Histogram(x=prob, xbins=dict(start=30, end=70, size=1),
                               marker=dict(color=BOT2, line=dict(color=INK, width=1)),
                               hovertemplate=L("%{x} %: %{y} días", "%{x}%: %{y} days") + "<extra></extra>", name=""))
    fig.add_vline(x=50, line=dict(color=TEXT, width=1, dash="dot"))
    estilo_grafica(fig, 320)
    fig.update_layout(hovermode="closest", showlegend=False)
    fig.update_xaxes(range=[30, 70], ticksuffix="%" if EN else " %",
                     title=dict(text=L("Probabilidad de que suba, según la IA", "Probability of going up, according to the AI"),
                                font=dict(color=MUTED, size=12)))
    fig.update_yaxes(title=dict(text=L("Días", "Days"), font=dict(color=MUTED, size=12)))
    dibujar(fig)

# ================================================================== 4. LOS 5 FALLOS
with t_fallos:
    html(f'<h2 class="sec">{L("Los 5 peores fallos", "The 5 worst misses")}</h2>'
         + L('<p class="lead">Los cinco días de 2023 – 2025 en que la acción más se movió y los dos modelos se '
             'equivocaron (como mucho uno por fecha). Detrás de cada uno hay una noticia que la IA no podía '
             'ver: solo mira precios de días anteriores.</p>',
             '<p class="lead">The five days in 2023 – 2025 when the stock moved most and both models were '
             'wrong (at most one per date). Behind each one there is news the AI could not see: it only looks '
             'at prices from previous days.</p>'))
    tarjetas = ""
    for f in D["fallos"].itertuples():
        sube = f.movimiento_pct > 0
        dominio = urlparse(f.fuente).netloc.removeprefix("www.")
        dijo_sube = f.ia_dijo == "SUBE"
        tarjetas += (
            f'<article class="fallo"><div class="cuando">{fecha(f.dia)} · {escape(f.empresa)}</div>'
            f'<div class="golpe"><span class="chip {"sube" if dijo_sube else "baja"}">'
            f'{L("La IA dijo", "The AI said")} {L("SUBE", "UP") if dijo_sube else L("BAJA", "DOWN")}</span>'
            f'<span class="mov {"pos" if sube else "neg"}">{pct(f.movimiento_pct, 1, True)}</span>'
            f'<span style="color:var(--muted)">{L("subió de verdad", "it actually rose") if sube else L("bajó de verdad", "it actually fell")}</span></div>'
            f'<h3>{nbsp(f.titular_en if EN else f.titular)}</h3>'
            f'<p>{nbsp(f.explicacion_en if EN else f.explicacion)}</p>'
            f'<div class="pie"><span>{L("La IA daba un", "The AI gave a")} {pct(100 * f.prob_sube_random_forest, 0)} '
            f'{L("de que subiera (random forest)", "chance of a rise (random forest)")}</span>'
            f'<a href="{escape(f.fuente)}" target="_blank" rel="noopener">'
            f'{L("Fuente", "Source")}: {escape(dominio)}{ICONO_ENLACE}</a></div></article>')
    html(f'<div class="fallos">{tarjetas}</div>')
    html(L('<p class="lead" style="margin-top:1.4rem">Cuatro de los cinco son días de <b>presentación de '
           'resultados</b>; el quinto, un pánico bancario que empezó en Suiza. Los días que más importan son '
           'los días de noticias, y esos son justo los que un bot de precios no puede ver.</p>',
           '<p class="lead" style="margin-top:1.4rem">Four of the five are <b>earnings days</b>; the fifth, a '
           'banking panic that started in Switzerland. The days that matter most are news days, and those are '
           'exactly the ones a price-only bot cannot see.</p>'))

# ================================================================== 5. ÉPOCAS Y 2.ª OPORTUNIDAD
with t_epocas:
    html(f'<h2 class="sec">{L("¿Funciona al menos en alguna época?", "Does it work in at least some regime?")}</h2>'
         + L('<p class="lead">Separé los días del examen en tres grupos iguales según los «nervios» del mercado '
             'en los 20 días anteriores. Acierto de cada estrategia en cada grupo:</p>',
             '<p class="lead">I split the exam days into three equal groups by how “nervous” the market was '
             'over the previous 20 days. Accuracy of each strategy in each group:</p>'))
    html('<div class="medidas">'
         + L('<div><b>Volatilidad (20 días antes)</b><span>Lo que separa los grupos. Es la desviación típica '
             'de las subidas y bajadas diarias de los 20 días anteriores: se conoce antes de predecir.</span></div>'
             '<div><b>Movimiento medio (día siguiente)</b><span>Cuánto se movió de media la acción, hacia arriba '
             'o hacia abajo, el día que la IA intentaba adivinar. Es otra medida y suele salir más baja.</span></div>',
             '<div><b>Volatility (previous 20 days)</b><span>What splits the groups. It is the standard '
             'deviation of the daily ups and downs over the previous 20 days: known before predicting.</span></div>'
             '<div><b>Average move (next day)</b><span>How much the stock moved on average, up or down, on the '
             'day the AI was trying to guess. It is a different measure and usually comes out lower.</span></div>')
         + '</div>')
    E = D["epocas"]
    todas = L("Las 5 juntas", "All 5")
    alcance = st.pills(L("Empresas", "Companies"), [todas] + list(EMPRESAS.values()), default=todas,
                       key=f"ep_empresa_{EN}") or todas
    e = E[E["empresa"] == ("Las 5 juntas" if alcance == todas else alcance)].set_index("epoca")
    cols = ["IA - Regresión logística", "IA - Random forest", "Regla: siempre sube", "Regla: mañana igual que hoy"]
    cab = [L("IA logística", "AI logistic"), L("IA random forest", "AI random forest"),
           L("Siempre sube", "Always up"), L("Mañana igual", "Like today")]
    filas = ""
    for ep in ["Tranquila", "Normal", "Movida"]:
        fila = e.loc[ep]
        mejor = max(cols, key=lambda c: fila[c])
        celdas = "".join(f'<td class="{"mejor" if c == mejor else ""}">{pct(fila[c])}</td>' for c in cols)
        filas += (f'<tr><td>{EPOCA[ep]}</td><td>{pct(fila["volatilidad_media"])}</td>'
                  f'<td>{pct(fila["movimiento_medio"])}</td>{celdas}</tr>')
    html(f'<div class="scroll"><table class="tabla"><thead><tr><th>{L("Época", "Regime")}</th>'
         f'<th>{L("Volatilidad", "Volatility")}<small>{L("20 días antes", "previous 20 days")}</small></th>'
         f'<th>{L("Movimiento medio", "Average move")}<small>{L("día siguiente", "next day")}</small></th>'
         + "".join(f"<th>{c}<small>{L('acierto', 'accuracy')}</small></th>" for c in cab)
         + f'</tr></thead><tbody>{filas}</tbody></table></div>')
    st.caption(L(f"Margen de error por suerte: ±{num(e['margen_error'].iloc[0])} puntos. En oro, el mejor acierto de cada fila.",
                 f"Margin of error from luck: ±{num(e['margen_error'].iloc[0])} points. In gold, the best accuracy in each row."))
    html(L('<p class="lead">En ninguna época la IA pasa de la zona de «pura suerte». Y en las épocas '
           'movidas lo hace peor: los días en que dice «baja» la acción sube de media más que los días en que '
           'dice «sube». Se sale justo antes de los rebotes. Ojo: en 2023 – 2025 no hubo ningún crash grande, '
           'así que no sabemos cómo se portaría en una crisis de verdad.</p>',
           '<p class="lead">In no regime does the AI get out of the “pure luck” zone. And in volatile '
           'regimes it does worse: on days it says “down”, the stock rises more on average than on days it '
           'says “up”. It gets out right before the rebounds. Note: there was no big crash in 2023 – 2025, '
           'so we do not know how it would behave in a real crisis.</p>'))

    html(f'<h2 class="sec">{L("Segunda oportunidad: validación y 2026", "Second chance: validation and 2026")}</h2>'
         + L(f'<p class="lead">Entrené con 2015 – 2020 y probé {R["combinaciones"]} combinaciones de variables y '
             'ajustes mirando solo 2021 – 2022. La ganadora se reentrenó con 2015 – 2022 y se examinó una sola '
             'vez en 2023 – 2025 y en 2026.</p>',
             f'<p class="lead">I trained on 2015 – 2020 and tried {R["combinaciones"]} combinations of features '
             'and settings, looking only at 2021 – 2022. The winner was retrained on 2015 – 2022 and tested '
             'only once on 2023 – 2025 and on 2026.</p>'))
    html(duelo(L("¿Es buena la mejor versión?", "Is the best version any good?"),
               L("Acierto en la validación 2021 – 2022.", "Accuracy on the 2021 – 2022 validation set."),
               (L("Mejor de 50 versiones de la IA", "Best of 50 AI versions"),
                f"{tr6b(R['elegido_modelo'])}, {tr6b(R['elegido_variables']).lower()}", R["mejor_validacion"]),
               (L("Mejor de 50 monedas al azar", "Best of 50 random coins"),
                L("media de 2.000 simulaciones", "average of 2,000 simulations"), R["mejor_moneda"]),
               60, pct))
    orden = ["IA original - Regresión logística", "IA original - Random forest", "IA mejorada con validación",
             "Siempre sube (= comprar y no tocar)", "Mañana igual que hoy"]
    nombres6b = [L("IA original · logística", "Original AI · logistic"),
                 L("IA original · random forest", "Original AI · random forest"),
                 L("IA mejorada (validación)", "Improved AI (validation)"),
                 L("Comprar y no tocar", "Buy and hold"), L("Mañana igual que hoy", "Tomorrow like today")]
    filas = ""
    for o, nmb in zip(orden, nombres6b):
        r = F.loc[o]
        celdas = ""
        for c in ["acierto 2023-25", "€ 2023-25", "acierto 2026", "€ 2026"]:
            v = pct(r[c]) if c.startswith("acierto") else eur(r[c])
            celdas += f'<td class="{"mejor" if F[c].idxmax() == o else ""}">{v}</td>'
        filas += f"<tr><td>{nmb}</td>{celdas}</tr>"
    html(f'<div class="scroll"><table class="tabla"><thead><tr><th>{L("Estrategia", "Strategy")}</th>'
         f'<th>{L("Acierto 23–25", "Accuracy 23–25")}</th><th>{L("5.000 € → 23–25", "€5,000 → 23–25")}</th>'
         f'<th>{L("Acierto 2026", "Accuracy 2026")}</th><th>{L("5.000 € → 2026", "€5,000 → 2026")}</th></tr></thead>'
         f'<tbody>{filas}</tbody></table></div>')
    st.caption(L(f"2026: del 2 ene al {fecha(R['ultimo_dia_2026'])}. Margen por suerte: ±{num(R['margen_2023_25'])} "
                 f"puntos en 2023 – 25 y ±{num(R['margen_2026'])} en 2026.",
                 f"2026: from 2 Jan to {fecha(R['ultimo_dia_2026'])}. Margin from luck: ±{num(R['margen_2023_25'])} "
                 f"points in 2023 – 25 and ±{num(R['margen_2026'])} in 2026."))
    html(L('<p class="lead">La validación eligió prácticamente el mismo modelo que ya tenía, y no mejoró. '
           'En 2026 la IA vuelve a quedarse por debajo de comprar y no tocar, en acierto y en dinero.</p>',
           '<p class="lead">Validation picked practically the same model I already had, and it did not '
           'improve. In 2026 the AI again falls short of buy and hold, in accuracy and in money.</p>'))
    with st.expander(L(f"Ver las {R['combinaciones']} combinaciones probadas", f"See all {R['combinaciones']} combinations tried")):
        v = D["validacion"].copy()
        for c in ["variables", "modelo", "modo"]:
            v[c] = v[c].map(tr6b)
        v = v.rename(columns={"variables": L("Variables", "Features"), "modelo": L("Modelo", "Model"),
                              "modo": L("Modo", "Mode"),
                              "acierto_validacion": L("Acierto validación (%)", "Validation accuracy (%)"),
                              "pct_dice_sube": L("Dice «sube» (%)", "Says “up” (%)")})
        st.dataframe(v.round(1), hide_index=True, width="stretch")

# ================================================================== 6. APRENDE
with t_aprende:
    rf = D["fase2"][D["fase2"]["modelo"] == "random_forest"]
    rf_train, rf_test = 100 * rf["acierto_train"].mean(), 100 * rf["acierto_test"].mean()
    log4 = D["fase4"][D["fase4"]["estrategia"] == "IA - Regresión logística"]
    log_sin, log_con = log4["final_sin_comision_eur"].sum(), log4["final_eur"].sum()

    html(f'<h2 class="sec">{L("Aprende en 5 minutos", "Learn in 5 minutes")}</h2>'
         + L('<p class="lead">Lo justo para entender este proyecto y para no caer en las promesas de los '
             '«bots que te hacen rico».</p>',
             '<p class="lead">Just enough to understand this project and not fall for the promises of '
             '“bots that make you rich”.</p>'))


    with st.expander(L("¿Qué es un baseline?", "What is a baseline?"), expanded=True):
        st.markdown(L(
            "Una **regla muy simple** con la que comparar. Si una IA no gana a algo tan simple como "
            "*«siempre sube»* o *«compra y no toques»*, no sirve, por muy complicada que sea.\n\n"
            "Aquí usé tres: **siempre sube**, **mañana igual que hoy** y **comprar y no tocar**. "
            "La más aburrida ganó.",
            "A **very simple rule** to compare against. If an AI cannot beat something as simple as "
            "*“always up”* or *“buy and hold”*, it is useless, however complicated it is.\n\n"
            "I used three: **always up**, **tomorrow like today** and **buy and hold**. "
            "The most boring one won."))
    with st.expander(L("¿Qué es el sobreajuste?", "What is overfitting?")):
        st.markdown(L(
            "Es **aprenderse de memoria los exámenes del año pasado** y suspender el nuevo.\n\n"
            f"El random forest acertaba un {pct(rf_train, 0)} de media con los años con los que aprendió, "
            f"pero solo un {pct(rf_test, 0)} con años nuevos. Muchos bots enseñan resultados "
            "espectaculares… con datos que ya conocían.",
            "It is **memorising last year's exams** and failing the new one.\n\n"
            f"The random forest got {pct(rf_train, 0)} right on average in the years it learned from, "
            f"but only {pct(rf_test, 0)} on new years. Many bots show spectacular results… on data they "
            "already knew."))
    with st.expander(L("¿Qué es la validación?", "What is validation?")):
        st.markdown(L(
            "Un **examen de práctica**. Separas unos años (aquí 2021 – 2022) para probar ideas, y guardas "
            "el examen de verdad (2023 – 2025) para el final, **una sola vez**.\n\n"
            "Si eliges el modelo mirando el examen final, ese examen ya no vale: has hecho trampa sin "
            "darte cuenta. Y cuidado: si pruebas 50 cosas, alguna parece buena **por pura suerte**.",
            "A **practice exam**. You set some years aside (here 2021 – 2022) to try ideas, and keep the "
            "real exam (2023 – 2025) for the end, **only once**.\n\n"
            "If you choose the model by looking at the final exam, that exam no longer counts: you cheated "
            "without noticing. And careful: if you try 50 things, one looks good **by pure luck**."))
    with st.expander(L("¿Qué es la volatilidad?", "What is volatility?")):
        st.markdown(L(
            "Lo **nerviosa** que está una acción: cuánto sube y baja cada día. Aquí la mido con cuánto se "
            "movió en los 20 días anteriores.\n\n"
            "Mucha volatilidad = más riesgo: puedes ganar o perder mucho en poco tiempo.",
            "How **nervous** a stock is: how much it goes up and down each day. Here I measure it by how "
            "much it moved over the previous 20 days.\n\n"
            "High volatility = more risk: you can win or lose a lot in a short time."))
    with st.expander(L("¿Por qué importan las comisiones?", "Why do fees matter?")):
        st.markdown(L(
            "Cada vez que compras o vendes, el bróker se queda una parte (aquí, un 0,1 %). Parece nada, "
            "pero un bot que opera cientos de veces lo paga cientos de veces.\n\n"
            f"En 2023 – 2025, sin comisiones la IA (regresión logística) habría acabado con "
            f"{eur(log_sin)} en vez de {eur(log_con)}. "
            "Comprar y no tocar paga solo dos veces: al comprar y al vender.",
            "Every time you buy or sell, the broker takes a cut (here, 0.1%). It looks like nothing, "
            "but a bot that trades hundreds of times pays it hundreds of times.\n\n"
            f"In 2023 – 2025, without fees the AI (logistic regression) would have ended with "
            f"{eur(log_sin)} instead of {eur(log_con)}. "
            "Buy and hold pays only twice: when buying and when selling."))
    with st.expander(L("¿Por qué desconfiar de los bots que prometen hacerte rico?",
                       "Why distrust bots that promise to make you rich?")):
        st.markdown(L(
            "- **Si funcionara de verdad, ¿por qué te lo venderían en vez de usarlo ellos?**\n"
            "- **Te enseñan el pasado**: es fácil ganar con datos que ya conoces (sobreajuste).\n"
            "- **Te enseñan la mejor de mil pruebas**: alguna sale bien por suerte.\n"
            "- **No te dicen las comisiones** ni con qué compararlo (baseline).\n"
            "- **Las noticias mueven la bolsa**, y un bot que mira precios no las ve venir.\n\n"
            "Pregunta siempre: *¿gana a comprar y no tocar, con comisiones, en años que no ha visto?*",
            "- **If it really worked, why would they sell it to you instead of using it themselves?**\n"
            "- **They show you the past**: it is easy to win on data you already know (overfitting).\n"
            "- **They show you the best of a thousand tries**: one works out by luck.\n"
            "- **They do not tell you the fees** or what to compare it with (baseline).\n"
            "- **News moves the market**, and a bot that only looks at prices cannot see it coming.\n\n"
            "Always ask: *does it beat buy and hold, after fees, in years it has not seen?*"))
    with st.expander(L("Bonus: accuracy, precisión y recall", "Bonus: accuracy, precision and recall")):
        st.markdown(L(
            "Imagina un amigo que cada noche te dice «mañana sube» o «mañana baja»:\n\n"
            "- **Accuracy (acierto):** de todos los días, ¿en cuántos acertó?\n"
            "- **Precisión:** cuando dijo «sube», ¿cuántas veces subió de verdad?\n"
            "- **Recall (cobertura):** de los días que subió, ¿cuántos avisó?",
            "Imagine a friend who tells you every night “tomorrow it goes up” or “tomorrow it goes down”:\n\n"
            "- **Accuracy:** out of all the days, how many did they get right?\n"
            "- **Precision:** when they said “up”, how often did it really go up?\n"
            "- **Recall:** out of the days it went up, how many did they call?"))


    @st.cache_data(show_spinner=L("Preparando el juego… (la primera vez tarda hasta un minuto)",
                                 "Preparing the game… (the first time takes up to a minute)"))
    def datos_juego(periodo: str, columna: str, mercado: bool) -> dict:
        """Prepara (una sola vez) los datos del juego: tus 5 empresas, el IBEX 35, Europa y el S&P 500 si los descargaste,
        y, si mercado=True, la IA que puede invertir en cualquier empresa."""
        return carrera.datos(D["pred"][periodo], columna, mercado)

    # ---- Juego: dos oficinas, tú contra la IA que invierte sola (precios reales, día a día)
    html(f'<h3 class="sub">{L("Juega: tu oficina contra la de la IA", "Play: your office against the AI’s")}</h3>'
         + L('<p class="lead">Cada uno tiene 1.000 € y su oficina. El robot es una IA que invierte sola. '
             'El personaje con sudadera eres <b>tú</b>: <b>tócalo</b> para poner tu dinero en cualquier empresa del '
             'IBEX 35, de Europa o del S&P 500 o venderlo. Toca al robot para ver dónde ha invertido. Los días pasan solos con los '
             'precios reales y al final verás el resultado de cada inversión.</p>',
             '<p class="lead">Each of you has €1,000 and an office. The robot is an AI that invests on its own. '
             'The character in the hoodie is <b>you</b>: <b>tap it</b> to put your money in any IBEX 35, '
             'European or S&P 500 company or to sell. Tap the robot to see where it has invested. The days go by on their own with '
             'real prices, and at the end you will see the result of each investment.</p>'))
    c1, c2 = st.columns([1, 1])
    with c1:
        per_c = elegir_periodo("carrera_periodo")
    with c2:
        mod_c = st.segmented_control(L("IA rival", "Rival AI"), ["Random forest", L("Regresión logística", "Logistic regression")],
                                     default="Random forest", key=f"carrera_modelo_{EN}") or "Random forest"
    col_c = "pred_random_forest" if mod_c == "Random forest" else "pred_logistica"
    donde_c = st.segmented_control(L("Dónde invierte la IA", "Where the AI invests"),
                                   [L("En cualquier empresa", "In any company"), L("Solo en mis 5 empresas", "Only in my 5 companies")],
                                   default=L("En cualquier empresa", "In any company"), key=f"carrera_donde_{EN}") \
        or L("En cualquier empresa", "In any company")
    mercado_c = donde_c == L("En cualquier empresa", "In any company")
    textos_c = {
        "meses": MESES, "modelo": mod_c,
        "alt_escena": L("Dos oficinas separadas por una pared: a la izquierda, un robot que invierte solo; "
                        "a la derecha, tu personaje con sudadera, móvil y café.",
                        "Two offices separated by a wall: on the left, a robot that invests on its own; "
                        "on the right, your character in a hoodie with a phone and a coffee."),
        "sala_ia": L("OFICINA DE LA IA", "THE AI’S OFFICE"), "sala_tu": L("TU OFICINA", "YOUR OFFICE"),
        "toca": L("Toca", "Tap"),
        "n_ia": L("La IA", "The AI"), "s_ia": mod_c + (L(" · elige entre todas las empresas", " · picks from every company") if mercado_c
                         else L(" · 200 € en cada una de tus 5", " · €200 in each of your 5")),
        "empresas": L("empresas", "companies"),
        "p_iam_sub": L(mod_c + ": cada tarde puntúa las {n} empresas y se queda con las 5 con más probabilidad de subir (si pasan del 50 %).",
                       mod_c + ": every afternoon it scores all {n} companies and keeps the 5 most likely to rise (if above 50%)."),
        "ia_espera": L("Aún no ha empezado.", "Not started yet."),
        "ia_efectivo": L("Hoy no ve ninguna empresa con más de un 50 % de subir: está en efectivo.",
                         "Today it sees no company above 50% to rise: it is in cash."),
        "n_tu": L("Tú", "You"), "s_tu": L("reparte tus 1.000 € como quieras", "split your €1,000 as you like"),
        "bh": L("Comprar y no tocar (las 5)", "Buy and hold (all 5)"),
        "ops": L("Operaciones", "Trades"), "com": L("Comisiones", "Fees"),
        "fuera": L("En efectivo", "In cash"), "ia_en": L("Invertida en", "Invested in"), "de": L("de", "of"),
        "tu_en": L("Invertido en", "Invested in"), "tu_efectivo": L("en efectivo", "in cash"),
        "compro": L("¡Compro", "Buy"), "vendo": L("¡Vendo!", "Sell!"), "ordenes": L("órdenes", "orders"),
        "p_tu": L("¿Dónde pongo mi dinero?", "Where do I put my money?"),
        "efectivo": L("Efectivo", "Cash"), "invertido": L("Invertido", "Invested"), "importe": L("Cantidad:", "Amount:"),
        "todo": L("Todo", "All"), "buscar": L("Buscar empresa", "Search company"), "sin_result": L("Ninguna empresa coincide.", "No company matches."), "tienes": L("Tienes", "You have"), "al_cierre": L("al cierre", "at close"),
        "metido": L("Metido", "Put in"), "sacado": L("Sacado", "Taken out"), "ahora": L("Ahora", "Now"),
        "t_inv": L("Cómo van tus inversiones", "How your investments are doing"),
        "vacio_inv": L("Toca a tu personaje y reparte tus 1.000 € entre las empresas que quieras.",
                       "Tap your character and split your €1,000 among the companies you like."),
        "p_ia": L("Lo que hace la IA", "What the AI is doing"),
        "p_ia_sub": L(f"{mod_c}: decide sola cada tarde, con 200 € en cada empresa.",
                      f"{mod_c}: it decides on its own every afternoon, with €200 in each company."),
        "comprar": L("Comprar", "Buy"), "cambiar": L("Cambiar aquí", "Switch here"), "vender": L("Vender", "Sell"),
        "aqui": L("Aquí", "Here"), "orden": L("Compras al cierre", "Buying at close"),
        "saliendo": L("Vendes al cierre", "Selling at close"),
        "ultimo": L("Último día", "Last day"), "cerrar": L("Cerrar", "Close"),
        "dentro_c": L("Dentro", "In"), "fuera_c": L("Fuera", "Out"),
        "pie_tu": L("Elige la cantidad y compra o vende en las empresas que quieras. El tiempo se para mientras eliges; "
                    "las órdenes se ejecutan al cierre del día y cada compra o venta cuesta un 0,1 %.",
                    "Pick the amount and buy or sell in any companies you like. Time stops while you choose; "
                    "orders run at the day's close and every buy or sell costs 0.1%."),
        "pie_ia": L("No le puedes dar órdenes: decide con sus predicciones, igual que en el resto de la app.",
                    "You cannot give it orders: it decides with its predictions, as in the rest of the app."),
        "ayuda_inicio": L("<b>Toca a tu personaje</b> y elige dónde invertir: la partida empieza cuando cierres el panel.",
                          "<b>Tap your character</b> and choose where to invest: the game starts when you close the panel."),
        "ayuda_fuera": L("Tu dinero está en efectivo. <b>Toca a tu personaje</b> para invertir.",
                         "Your money is in cash. <b>Tap your character</b> to invest."),
        "ayuda_dentro": L("Tu dinero sube y baja con la empresa. <b>Tócate</b> para vender o cambiar.",
                          "Your money moves with the company. <b>Tap yourself</b> to sell or switch."),
        "ayuda_orden": L("Orden enviada: se ejecuta al cierre de hoy.", "Order sent: it runs at today's close."),
        "ayuda_panel": L("Pausa mientras eliges. Cierra el panel para seguir.", "Paused while you choose. Close the panel to continue."),
        "lento": L("Lento", "Slow"), "normal": "Normal", "rapido": L("Rápido", "Fast"),
        "empezar": L("▶ Empezar", "▶ Start"), "seguir": L("▶ Seguir", "▶ Resume"), "pausa": L("❚❚ Pausa", "❚❚ Pause"),
        "otra": L("↺ Jugar otra vez", "↺ Play again"), "reiniciar": L("Reiniciar", "Reset"), "dia": L("Día", "Day"), "pausado": L("en pausa", "paused"),
        "antes": L("Aún no ha empezado", "Not started yet"), "final": L("Fin: se vende todo", "End: everything is sold"),
        "t_lista": L("Resultado por empresa", "Result per company"), "ganadoras": L("con ganancia", "making money"),
        "abierta": L("Abierta", "Open"), "empresa": L("Empresa", "Company"), "compra": L("Compra", "Buy"),
        "venta": L("Venta", "Sell"), "dias": L("Días", "Days"), "resultado": L("Resultado", "Result"),
        "vacio": L("Aún no has invertido. Aquí verás cuánto has metido en cada empresa y cuánto ganas o pierdes.",
                   "You have not invested yet. Here you will see how much you put in each company and how much you win or lose."),
        "t_resumen": L("Resultado final", "Final result"),
        "t_hist": L("Tus partidas anteriores", "Your previous games"),
        "hist_aqui": L("se guardan solo en este navegador", "saved only in this browser"),
        "hist_vacio": L("Cuando termines una partida, aquí verás sus datos y una foto de la gráfica.",
                        "When you finish a game, its data and a picture of the chart will appear here."),
        "borrar_hist": L("Borrar historial", "Clear history"),
        "borrar_seguro": L("¿Borrar todas las partidas guardadas en este navegador?", "Delete all games saved in this browser?"),
        "foto_alt": L("Gráfica de la partida", "Chart of the game"),
        "hist_pista": L("Toca una partida para verla en grande con todos sus datos.", "Tap a game to see it bigger with all its data."),
        "ver_partida": L("Ver esta partida en grande", "See this game bigger"), "volver": L("← Volver", "← Back"),
        "final_eur": L("Final", "Final"), "rentab": L("Rentab.", "Return"), "ganancia": L("Ganancia", "Gain"),
        "ganaste_ia": L("Le sacaste {x} a la IA.", "You beat the AI by {x}."),
        "perdiste_ia": L("La IA te sacó {x}.", "The AI beat you by {x}."),
        "ganaste_bh": L("Y {x} más que comprar y no tocar.", "And {x} more than buy and hold."),
        "perdiste_bh": L("Comprar y no tocar habría ganado {x} más.", "Buy and hold would have made {x} more."),
        "por_empresa": L("Por empresa", "By company"), "metido": L("Metido", "Put in"),
        "recuperado": L("Recuperado", "Got back"), "resultado": L("Resultado", "Result"),
        "jugada": L("Jugada el", "Played on"), "operaciones": L("Operaciones", "Trades"), "comisiones": L("Comisiones", "Fees"),
        "msg_gana_bh": L("¡Has ganado incluso a comprar y no tocar! Juega otra vez o cambia de periodo: ¿era habilidad o suerte?",
                         "You even beat buy and hold! Play again or change the period: was it skill or luck?"),
        "msg_gana_ia": L("Has ganado a la IA, pero comprar y no tocar ha ganado a los dos. Operar mucho cuesta comisiones y es fácil salirse justo antes de una subida.",
                         "You beat the AI, but buy and hold beat you both. Trading a lot costs fees, and it is easy to get out right before a rise."),
        "msg_pierde": L("La IA te ha ganado, y comprar y no tocar suele ganar a los dos. Adivinar el día a día es muy difícil, para ti y para una IA.",
                        "The AI beat you, and buy and hold usually beats both. Guessing day to day is very hard, for you and for an AI."),
        "nota": L(f"Precios reales {per_c}. " + ("La IA usa un solo modelo entrenado con tus 5 empresas antes del periodo "
                  "(mismas 6 variables) y puede comprar cualquier empresa disponible; " if mercado_c else
                  "La IA son los resultados de la Fase 4 con 200 € en cada una de tus 5 empresas; ") +
                  "«comprar y no tocar» son 200 € en cada una de tus 5 empresas. Las acciones de EE. UU. se pasan a euros con el cambio "
                  "de cada día. Tu dinero se calcula con la misma regla "
                  "(orden al cierre, comisión del 0,1 %, el último día se vende todo). Los días solo pasan deprisa: "
                  "cada cifra es la de la fecha que ves arriba.",
                  f"Real {per_c} prices. " + ("The AI uses one model trained on your 5 companies before the period "
                  "(same 6 variables) and can buy any available company; " if mercado_c else
                  "The AI is the Phase 4 result with €200 in each of your 5 companies; ") +
                  "“buy and hold” is €200 in each of your 5 companies. US shares are converted to euros with each day's "
                  "exchange rate. Your money uses the same rule (order at the "
                  "close, 0.1% fee, everything sold on the last day). The days just go by fast: every figure is the "
                  "one for the date shown above."),
    }
    components.html(carrera.html(datos_juego(per_c, col_c, mercado_c), textos_c, EN), height=1950)


# ================================================================== 7. RESEÑAS
# Se envían a un Formulario de Google y se leen del CSV público de su Hoja (sin claves).
FORM_URL = ("https://docs.google.com/forms/d/e/1FAIpQLSfLhtdpfb3BiqNbuvO0h6o25UVWzJtJzgZtsx6rObNmyQ5EFw/"
            "formResponse")
HOJA_CSV = ("https://docs.google.com/spreadsheets/d/1rDS2TFyei6yZmGDQsJxfydxi8qgoK5rkIm_ImVQaoxk/"
            "export?format=csv&gid=1793831405")
MAX_COMENTARIO = 500


@st.cache_data(ttl=60, show_spinner=False)
def leer_resenas() -> pd.DataFrame:
    r = requests.get(HOJA_CSV, timeout=10)
    r.raise_for_status()
    r.encoding = "utf-8"
    df = pd.read_csv(StringIO(r.text))
    df = df.iloc[:, :4]
    df.columns = ["fecha", "estrellas", "comentario", "idioma"]
    df["estrellas"] = pd.to_numeric(df["estrellas"], errors="coerce")
    df = df[df["estrellas"].between(1, 5)].copy()
    df["estrellas"] = df["estrellas"].astype(int)
    df["comentario"] = df["comentario"].fillna("").astype(str)
    df["fecha"] = pd.to_datetime(df["fecha"], dayfirst=True, errors="coerce")
    return df.sort_values("fecha", ascending=False, na_position="last")


def limpiar_comentario(texto: str) -> str:
    """Quita etiquetas HTML y recorta a 500 caracteres."""
    import re
    texto = re.sub(r"<[^>]*>", "", texto or "")
    return texto.strip()[:MAX_COMENTARIO]


def texto_plano(texto: str) -> str:
    """Escapa HTML y Markdown para que el comentario se vea tal cual, como texto."""
    especiales = set("\\`*_[]()#+-!|~<>{}$:&\"'\n")
    return "".join(f"&#{ord(c)};" if c in especiales else c for c in texto.replace("\r", ""))


def enviar_resena(estrellas: int, comentario: str) -> bool:
    try:
        r = requests.post(FORM_URL, timeout=10, data={
            "entry.1384596746": str(estrellas),
            "entry.478667831": comentario,
            "entry.1415500384": "en" if EN else "es",
        })
        return r.status_code == 200
    except requests.RequestException:
        return False


with t_resenas:
    html(f'<h2 class="sec">{L("Reseñas", "Reviews")}</h2>')

    if st.session_state.get("resena_enviada"):
        st.success(L("¡Gracias por tu reseña!", "Thanks for your review!"))
    else:
        with st.form("form_resena", clear_on_submit=True, border=False):
            st.markdown(L("**¿Qué te parece la app?**", "**What do you think of the app?**"))
            valor = st.feedback("stars", key="estrellas_resena")
            comentario = st.text_area(L("¿Por qué? (opcional)", "Why? (optional)"), max_chars=MAX_COMENTARIO,
                                      placeholder=L("Cuéntanos qué te ha gustado o qué mejorarías",
                                                    "Tell us what you liked or what you would improve"))
            enviar = st.form_submit_button(L("Enviar", "Send"))
        if enviar:
            if valor is None:
                st.warning(L("Elige de 1 a 5 estrellas.", "Pick 1 to 5 stars."))
            elif enviar_resena(valor + 1, limpiar_comentario(comentario)):
                st.session_state.resena_enviada = True
                leer_resenas.clear()
                st.rerun()
            else:
                st.warning(L("No se ha podido enviar la reseña. Inténtalo de nuevo más tarde.",
                             "The review could not be sent. Please try again later."))

    try:
        resenas = leer_resenas()
    except Exception:
        resenas = None
        st.warning(L("Ahora mismo no se pueden cargar las reseñas.", "Reviews cannot be loaded right now."))

    if resenas is not None:
        if resenas.empty:
            st.info(L("Todavía no hay reseñas. ¡Sé el primero!", "No reviews yet. Be the first!"))
        else:
            n = len(resenas)
            media = resenas["estrellas"].mean()
            media_txt = f"{media:.1f}".replace(".", ",") if not EN else f"{media:.1f}"
            html(f'<div class="resena-media"><b>{media_txt} ★</b><span>'
                 + (f"{n} review" + ("s" if n != 1 else "") if EN else f"{n} reseña" + ("s" if n != 1 else ""))
                 + '</span></div>')
            tarjetas = []
            for _, fila in resenas.iterrows():
                fecha = fila["fecha"].strftime("%d/%m/%Y") if pd.notna(fila["fecha"]) else ""
                estrellas = "★" * fila["estrellas"] + "☆" * (5 - fila["estrellas"])
                texto = f'<p>{texto_plano(fila["comentario"])}</p>' if fila["comentario"].strip() else ""
                tarjetas.append(f'<div class="resena"><span class="estrellas">{estrellas}</span>'
                                f'<span class="fecha">{fecha}</span>{texto}</div>')
            html("".join(tarjetas))

html(L('<div class="pie-pagina">Datos: Yahoo Finance mediante ', '<div class="pie-pagina">Data: Yahoo Finance via ')
     + '<a href="https://github.com/ranaroussi/yfinance" target="_blank" rel="noopener">yfinance</a>. '
     + L("Modelos", "Models") + ': <a href="https://scikit-learn.org" target="_blank" rel="noopener">scikit-learn</a>. '
     + L("Página", "Page") + ': <a href="https://streamlit.io" target="_blank" rel="noopener">Streamlit</a> '
     + L("y Plotly. Programado con ayuda de Claude Code. Rentabilidades pasadas no garantizan rentabilidades "
         "futuras.</div>",
         "and Plotly. Coded with help from Claude Code. Past returns do not guarantee future returns.</div>"))
