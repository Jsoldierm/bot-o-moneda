"""
JUEGO DE 1.000 € (pestaña Aprende): tú contra la IA que invierte sola.

Dos oficinas separadas por una pared:
- La oficina de la IA: un robot que compra y vende solo según sus predicciones.
  Reparte sus 1.000 € en 200 € por empresa (igual que el proyecto, pero a escala).
- Tu oficina: el personaje eres TÚ. Al tocarlo se abre un panel y puedes poner tu
  dinero en cualquiera de las 5 empresas (todo en una a la vez) o pasarlo a efectivo.
- De referencia, "comprar y no tocar" con 200 € en cada empresa.

Los números NO se inventan: la IA y "comprar y no tocar" salen del mismo simulador de la
Fase 4 (se comprueba que el resultado final es idéntico al de simular()), y tu dinero se
calcula en la página con la misma regla. La animación solo hace pasar los días deprisa.
"""

import json
from pathlib import Path

import pandas as pd

import numpy as np

from comun import DATOS, EMPRESAS, VARIABLES, crear_variables
from fase2_modelo import crear_modelos
from fase4_simulador import CAPITAL, COMISION, simular


def recorrido(senal: pd.Series, rent_manana: pd.Series) -> dict:
    """Igual que simular() de la Fase 4, pero guardando también qué pasa cada día
    (si compra o vende, cuántas operaciones lleva y cuánto ha pagado en comisiones)."""
    dinero, dentro, ops, comisiones = CAPITAL, False, 0, 0.0
    valores, accion, n_ops, pagado, invertido = [], [], [], [], []
    for s, r in zip(senal, rent_manana):
        a = 0
        if s == 1 and not dentro:          # compra
            comisiones += dinero * COMISION
            dinero *= 1 - COMISION
            dentro, ops, a = True, ops + 1, 1
        elif s == 0 and dentro:            # vende
            comisiones += dinero * COMISION
            dinero *= 1 - COMISION
            dentro, ops, a = False, ops + 1, -1
        if dentro:
            dinero *= 1 + r / 100
        valores.append(dinero)
        accion.append(a)
        n_ops.append(ops)
        pagado.append(comisiones)
        invertido.append(int(dentro))
    if dentro:                             # el último día se vende todo
        comisiones += dinero * COMISION
        dinero *= 1 - COMISION
        valores[-1], n_ops[-1], pagado[-1], accion[-1], invertido[-1] = dinero, ops + 1, comisiones, -1, 0

    # Comprobación: tiene que dar EXACTAMENTE lo mismo que el simulador de la Fase 4
    oficial, _ = simular(senal, rent_manana)
    assert abs(oficial.iloc[-1] - valores[-1]) < 1e-6, "La carrera no coincide con la Fase 4"

    return {"v": [round(x, 2) for x in valores], "a": accion, "o": n_ops,
            "c": [round(x, 2) for x in pagado], "d": invertido}


def _cierre(ruta: Path) -> pd.Series:
    df = pd.read_csv(ruta, index_col=0, parse_dates=True)
    col = df["Close"] if "Close" in df.columns else df.iloc[:, 0]
    return pd.to_numeric(col, errors="coerce").dropna()


def _alinear(cierre: pd.Series, calendario: pd.DatetimeIndex) -> pd.Series:
    """Último precio conocido en cada día de la bolsa española (la de EE. UU. abre otros días)."""
    cierre = cierre.dropna().sort_index()
    cierre = cierre[~cierre.index.duplicated(keep="last")]
    return cierre.reindex(cierre.index.union(calendario)).ffill().reindex(calendario)


def otras_empresas(fechas: pd.DatetimeIndex) -> list[dict]:
    """Rentabilidad del día siguiente (%) del índice IBEX 35 y de las empresas del IBEX 35, de Europa (unas 490 grandes empresas, pasadas a euros) y del S&P 500
    descargadas con fase7_mercados.py. Las de EE. UU. se pasan a euros con el cambio EUR/USD de cada día.
    Solo entran las que tienen precio desde el primer día del periodo."""
    ibex = pd.concat([_cierre(r) for r in (Path("data/IBEX.csv"), Path("data/2026/IBEX.csv")) if r.exists()])
    ibex = ibex[~ibex.index.duplicated(keep="last")].sort_index()
    calendario = ibex.index                       # días de la bolsa española (incluye el día después del último)
    series = {"^IBEX": ("IBEX 35 (índice)", "", ibex)}
    nativo = {"^IBEX": ibex}
    carpeta = Path("data/mercados")
    if (carpeta / "nombres.csv").exists():
        nombres = pd.read_csv(carpeta / "nombres.csv").set_index("ticker")
        fx = _cierre(carpeta / "eurusd.csv") if (carpeta / "eurusd.csv").exists() else None
        for archivo, en_dolares in (("cierres_ibex35.csv", False), ("cierres_europa.csv", False), ("cierres_sp500.csv", True),
                                     ("cierres_otros.csv", False)):   # bitcoin, oro, plata, cobre y dólar (ya en euros)
            if not (carpeta / archivo).exists() or (en_dolares and fx is None):
                continue
            tabla = pd.read_csv(carpeta / archivo, index_col=0, parse_dates=True)
            for t in tabla.columns:
                if t in EMPRESAS or t not in nombres.index:
                    continue
                c = pd.to_numeric(tabla[t], errors="coerce")
                nativo[t] = c.dropna()
                if en_dolares:
                    c = c / _alinear(fx, c.dropna().index)      # dólares -> euros con el cambio de ese día
                series[t] = (nombres.at[t, "nombre"], nombres.at[t, "mercado"], c)
    salida = []
    for t, (nombre, mercado, cierre) in series.items():
        nativo.setdefault(t, cierre)
        c = _alinear(cierre, calendario)
        rent = ((c.shift(-1) / c - 1) * 100).reindex(fechas)
        if rent.isna().any():          # le faltan días (por ejemplo, empezó a cotizar más tarde): no entra
            continue
        salida.append({"t": t, "n": str(nombre), "m": mercado, "rx": ",".join(str(int(round(x * 100))) for x in rent),
                       "rent": rent.to_numpy(), "cierre_nativo": nativo[t]})
    return sorted(salida, key=lambda e: (e["t"] != "^IBEX", ORDEN_MERCADOS.get(e["m"], 9), e["n"].lower()))


ORDEN_MERCADOS = {"Cripto": -3, "Materias primas": -2, "Divisas": -1,   # orden de la lista del juego
                  "IBEX 35": 0, "Europa": 1, "S&P 500": 2}
NO_EMPRESAS = {"Cripto", "Materias primas", "Divisas"}   # solo para ti: la IA aprendió con acciones


HUECOS = 5          # la IA de mercado tiene como mucho 5 empresas a la vez


def _variables(cierre: pd.Series, fechas: pd.DatetimeIndex) -> pd.DataFrame:
    """Las 6 variables del proyecto (comun.crear_variables) en cada fecha, con el último dato conocido ese día."""
    v = crear_variables(pd.DataFrame({"Close": cierre.dropna().sort_index()}))[list(VARIABLES)]
    v = v[~v.index.duplicated(keep="last")]
    return v.reindex(v.index.union(fechas)).ffill().reindex(fechas)


def ia_mercado(pred: pd.DataFrame, otras: list[dict], modelo: str) -> dict:
    """La IA puede invertir en CUALQUIER empresa: un solo modelo, entrenado con las 5 empresas del proyecto
    (mismas 6 variables, mismo corte de fechas), puntúa cada día todas las empresas. La IA tiene como mucho
    5 a la vez: se queda las que siguen entre las 5 con más probabilidad de subir (> 50 %), vende las que salen
    y reparte el efectivo entre las que entran. Comisión del 0,1 % en cada compra y venta; el último día vende todo."""
    fechas = pred.index.unique().sort_values()
    corte = fechas[0]
    # entrenamiento: las 5 empresas, solo días ANTERIORES al periodo (2015-2022 para 2023-25; hasta 2025 para 2026)
    filas = []
    for t in EMPRESAS:
        precios = pd.concat([pd.read_csv(r, index_col="Date", parse_dates=True)
                             for r in (DATOS / f"{t}.csv", DATOS / "2026" / f"{t}.csv") if r.exists()])
        precios = precios[~precios.index.duplicated(keep="last")].sort_index()
        df = crear_variables(precios)
        filas.append(df[df.index < corte].iloc[:-1])          # el último día de train tendría el objetivo dentro del test
    train = pd.concat(filas)
    m = crear_modelos()[modelo]
    m.fit(train[list(VARIABLES)], train["objetivo"])

    # todas las empresas: las 5 del proyecto + las demás
    univ = [{"t": t, "n": n, "rent": pred[pred["ticker"] == t]["rent_manana"].to_numpy(),
             "cierre_nativo": pd.concat([pd.read_csv(r, index_col="Date", parse_dates=True)["Close"]
                                         for r in (DATOS / f"{t}.csv", DATOS / "2026" / f"{t}.csv") if r.exists()])}
            for t, n in EMPRESAS.items()] + otras
    N, E = len(fechas), len(univ)
    prob = np.full((N, E), np.nan)
    bloques, sitios = [], []                                       # se puntúan todas de una vez (mucho más rápido)
    for j, e in enumerate(univ):
        v = _variables(e["cierre_nativo"], fechas)
        ok = v.notna().all(axis=1).to_numpy()
        if ok.any():
            bloques.append(v[ok]); sitios.append((j, ok))
    if bloques:
        todas_p = m.predict_proba(pd.concat(bloques))[:, 1]
        pos0 = 0
        for j, ok in sitios:
            n = int(ok.sum()); prob[ok, j] = todas_p[pos0:pos0 + n]; pos0 += n
    R = np.column_stack([e["rent"] for e in univ]) / 100

    caja, pos = float(CAPITAL), np.zeros(E)
    valores, ops_l, com_l, acc, nom, cartera = [], [], [], [], [], []
    ops = com = 0.0
    for k in range(N):
        p = np.where(np.isnan(prob[k]), -1, prob[k])
        mejores = [j for j in np.argsort(-p)[:HUECOS] if p[j] > 0.5]
        a, primero = 0, None
        for j in np.nonzero(pos)[0]:                               # vende las que ya no están entre las mejores
            if j not in mejores:
                fee = pos[j] * COMISION; caja += pos[j] - fee; com += fee; ops += 1; pos[j] = 0; a = -1
                primero = primero or univ[j]["t"]
        nuevas = [j for j in mejores if pos[j] == 0]
        if nuevas and caja > 1:                                     # reparte el efectivo entre las que entran
            parte = caja / len(nuevas)
            for j in nuevas:
                fee = parte * COMISION; pos[j] = parte - fee; caja -= parte; com += fee; ops += 1
            a, primero = 1, univ[nuevas[0]]["t"]
        pos *= 1 + R[k]                                             # al día siguiente, cada una se mueve como su acción
        valores.append(caja + pos.sum()); ops_l.append(int(ops)); com_l.append(round(com, 2))
        acc.append(a); nom.append(primero)
        cartera.append([[univ[j]["t"], round(float(pos[j]), 2)] for j in np.nonzero(pos)[0]])
    for j in np.nonzero(pos)[0]:                                    # último día: vende todo
        fee = pos[j] * COMISION; caja += pos[j] - fee; com += fee; ops += 1; pos[j] = 0
    valores[-1], ops_l[-1], com_l[-1], acc[-1], cartera[-1] = caja, int(ops), round(com, 2), -1, []
    return {"v": [round(x, 2) for x in valores], "o": ops_l, "c": com_l, "a": acc, "n": nom, "h": cartera, "universo": E}


def datos(pred: pd.DataFrame, col_ia: str, mercado: bool = False) -> dict:
    """Todo lo que necesita la página, para las 5 empresas a la vez."""
    por = {t: pred[pred["ticker"] == t] for t in EMPRESAS}
    fechas = por["ITX.MC"].index
    assert all(p.index.equals(fechas) for p in por.values()), "Las empresas no tienen las mismas fechas"
    otras = otras_empresas(fechas)      # el resto del IBEX 35 (solo para ti; la IA sigue con sus 5)
    return {
        "fechas": [d.strftime("%Y-%m-%d") for d in fechas],
        "emp": [{"t": t, "n": n} for t, n in EMPRESAS.items()],
        "r": {**{t: [float(x) for x in p["rent_manana"]] for t, p in por.items()},   # para el jugador
              },
        "ia": {t: recorrido(p[col_ia], p["rent_manana"]) for t, p in por.items()},
        "bh": {t: recorrido(p["pred_comprar_y_no_tocar"], p["rent_manana"]) for t, p in por.items()},
        "capital": CAPITAL, "comision": COMISION,
        "extra": [{"t": e["t"], "n": e["n"], "m": e["m"]} for e in otras],
        "iam": ia_mercado(pred, [e for e in otras if e["m"] not in NO_EMPRESAS], col_ia.replace("pred_", "")) if mercado else None,
        "rx": {e["t"]: e["rx"] for e in otras},                       # resto: centésimas de %, para ocupar menos
    }


def html(d: dict, t: dict, en: bool) -> str:
    """Devuelve la página (HTML + CSS + JS) que se mete en la app con components.html."""
    return (PLANTILLA
            .replace("__DATOS__", json.dumps(d, separators=(",", ":")))
            .replace("__TEXTOS__", json.dumps(t, ensure_ascii=False))
            .replace("__EN__", "true" if en else "false")
            .replace("__ESCENA_ALT__", t["alt_escena"])
            .replace("__SALA_IA__", t["sala_ia"]).replace("__SALA_TU__", t["sala_tu"])
            .replace("__TOCA__", t["toca"]))


# ------------------------------------------------------------------ DIBUJOS 3D (isométricos, de bloques)
C, S = 0.866, 1.1          # proyección isométrica: 1 unidad = 1,5 px
VB = (-106, -116, 212, 176)  # viewBox de la escena


def _p(x, y, z):
    return (x - y) * C * S, (x + y) * 0.5 * S - z * S


def _tono(hexcol, f):
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(v * f))) for v in (r, g, b))


def _pol(pts, fill, extra=""):
    return '<polygon points="%s" fill="%s"%s/>' % (" ".join("%.1f,%.1f" % q for q in pts), fill, extra)


def caja(x0, y0, z0, w, d, h, col, cara=""):
    """Un bloque: arriba claro, cara delantera-izquierda normal, delantera-derecha oscura.
    'cara' es SVG que se dibuja sobre la cara delantera-izquierda (u = ancho, v = alto hacia abajo)."""
    x1, y1, z1 = x0 + w, y0 + d, z0 + h
    s = (_pol([_p(x0, y0, z1), _p(x1, y0, z1), _p(x1, y1, z1), _p(x0, y1, z1)], _tono(col, 1.25))
         + _pol([_p(x0, y1, z1), _p(x1, y1, z1), _p(x1, y1, z0), _p(x0, y1, z0)], col)
         + _pol([_p(x1, y0, z1), _p(x1, y1, z1), _p(x1, y1, z0), _p(x1, y0, z0)], _tono(col, 0.7)))
    if cara:
        ox, oy = _p(x0, y1, z1)
        s += '<g transform="matrix(%.3f,%.3f,0,%.3f,%.1f,%.1f)">%s</g>' % (C * S, 0.5 * S, S, ox, oy, cara)
    return s


def cristal(pts, color, op=".07"):
    return _pol(pts, color, f' fill-opacity="{op}" stroke="{color}" stroke-opacity=".6" stroke-width="1"')


def cartel(x, y, z, texto, color):
    px, py = _p(x, y, z)
    return (f'<g class="cartel"><rect x="{px - 31:.1f}" y="{py - 8:.1f}" width="62" height="13" rx="3" fill="#0A0E13" '
            f'stroke="{color}" stroke-width="1"/><text x="{px:.1f}" y="{py + 1.6:.1f}" fill="{color}">{texto}</text></g>')


def anillo(x, y):
    px, py = _p(x, y, 0)
    return (f'<ellipse class="sombra" cx="{px:.1f}" cy="{py:.1f}" rx="24" ry="13"/>'
            f'<ellipse class="anillo" cx="{px:.1f}" cy="{py:.1f}" rx="30" ry="16.5"/>')


AZ, AZ2, OSC, ORO = "#4F86EC", "#8AB4F8", "#18212C", "#E3B341"
PIEL, SUD, VAQ = "#D6A07A", "#5B6B5A", "#3E5478"


def robot(bx, by):
    """Robot SENTADO, con los brazos rectos hacia el ordenador, programando."""
    c = lambda x, y, z, w, d, h, col, cara="": caja(bx + x, by + y, z, w, d, h, col, cara)
    cara_r = ('<rect x="2" y="2.5" width="18" height="15" rx="3" fill="#0A0E13"/>'
              '<g class="ojos"><rect x="5.5" y="6" width="3" height="4" rx="1"/><rect x="13.5" y="6" width="3" height="4" rx="1"/></g>'
              '<path class="boca" d="M7 14 Q11 17 15 14" fill="none" stroke-width="1.4" stroke-linecap="round"/>')
    pecho = ('<rect x="3" y="4" width="12" height="9" rx="1.5" fill="#0A0E13"/>'
             '<polyline class="pecho" points="4.5,11 7,9 9.5,10 13,6" fill="none" stroke-width="1.2" stroke-linecap="round"/>')
    return ('<g class="flota">'
            + c(-8, 8, 0, 6, 4, 8, AZ) + c(2, 8, 0, 6, 4, 8, AZ)                 # espinillas
            + '<g class="brazo-i">' + c(-14, -3, 21, 5, 17, 5, AZ)              # brazo izquierdo recto hacia el ordenador
            + '<g class="mano">' + c(-14, 14, 21.5, 5, 3, 4, AZ2) + '</g></g>'
            + c(-9, -6, 12, 18, 12, 22, OSC, pecho)
            + c(-8, 6, 8, 6, 6, 4.5, AZ) + c(2, 6, 8, 6, 6, 4.5, AZ)             # muslos: salen por delante del cuerpo
            + '<g class="brazo-d">' + c(9, -3, 21, 5, 17, 5, AZ)                # brazo derecho recto hacia el ordenador
            + '<g class="mano d">' + c(9, 14, 21.5, 5, 3, 4, AZ2) + '</g></g>'
            + c(-2, -2, 34, 4, 4, 2, AZ)
            + c(-11, -9, 36, 22, 18, 20, OSC, cara_r)
            + c(-1, -1, 56, 2, 2, 6, AZ2)
            + '<g class="antena">' + c(-2, -2, 62, 4, 4, 4, ORO) + '</g></g>')


def persona(bx, by):
    """Tú, SENTADO con sudadera, con los brazos rectos hacia el ordenador, programando."""
    c = lambda x, y, z, w, d, h, col, cara="": caja(bx + x, by + y, z, w, d, h, col, cara)
    cara_p = ('<rect x="0" y="0" width="16" height="3" fill="#2B1E16"/><rect x="0" y="3" width="3" height="2" fill="#2B1E16"/>'
              '<g class="ojos-p"><rect x="4" y="5" width="2.2" height="2.2" fill="#1A1410"/>'
              '<rect x="9.8" y="5" width="2.2" height="2.2" fill="#1A1410"/></g>'
              '<path class="boca-p" d="M5 9 Q8 11.5 11 9" fill="none" stroke="#6B3A2A" stroke-width="1.2" stroke-linecap="round"/>')
    sudadera = ('<rect x="6" y="2" width="1" height="7" fill="#E8EDF2"/><rect x="11" y="2" width="1" height="7" fill="#E8EDF2"/>'
                '<rect x="4" y="13" width="10" height="5" fill="#4F5E4E"/>')
    return ('<g class="respira">'
            + c(-7.5, 9, 0, 7, 6, 3, "#E8EDF2") + c(.5, 9, 0, 7, 6, 3, "#E8EDF2")   # zapatillas
            + c(-7, 8, 3, 6, 5, 7, VAQ) + c(1, 8, 3, 6, 5, 7, VAQ)                   # espinillas
            + '<g class="brazo-movil">' + c(-14, -3, 19, 5, 17, 5, SUD)            # brazo izquierdo recto hacia el ordenador
            + '<g class="mano">' + c(-13.5, 14, 19.5, 4, 3, 4, PIEL) + '</g></g>'
            + c(-9, -5, 11, 18, 10, 21, SUD, sudadera)
            + c(-7, 5, 9, 6, 8, 3.5, VAQ) + c(1, 5, 9, 6, 8, 3.5, VAQ)               # muslos: salen por delante del cuerpo
            + '<g class="brazo-cafe">' + c(9, -3, 19, 5, 17, 5, SUD)               # brazo derecho recto hacia el ordenador
            + '<g class="mano d">' + c(9.5, 14, 19.5, 4, 3, 4, PIEL) + '</g></g>'
            + c(-3, -3, 32, 6, 6, 2, PIEL)
            + c(-8, -8, 34, 16, 16, 14, PIEL, cara_p)
            + c(-8.5, -8.5, 47, 17, 17, 5, "#2B1E16")
            + '</g>')


def _zona(bx, by, alto):
    """Zona invisible para tocar al personaje (un rectángulo que lo cubre de sobra)."""
    x0, y0 = _p(bx - 16, by + 16, 0)
    x1, _ = _p(bx + 16, by - 16, 0)
    _, ytop = _p(bx, by, alto)
    _, ybot = _p(bx + 14, by + 14, 0)
    return f'<rect class="zona" x="{x0:.1f}" y="{ytop - 6:.1f}" width="{x1 - x0:.1f}" height="{ybot - ytop + 10:.1f}" rx="10"/>'


def cara_derecha(x1, y0, z1, contenido):
    """Dibuja algo sobre la cara delantera-derecha (x = x1) de un bloque: u a lo largo de y, v hacia abajo."""
    ox, oy = _p(x1, y0, z1)
    return '<g transform="matrix(%.3f,%.3f,0,%.3f,%.1f,%.1f)">%s</g>' % (-C * S, 0.5 * S, S, ox, oy, contenido)


def suelo(x0, y0, x1, y1, patron, z=0):
    """Pinta un rectángulo del suelo (baldosas, madera, alfombra) proyectado en isométrico."""
    ox, oy = _p(x0, y0, z)
    return ('<g transform="matrix(%.3f,%.3f,%.3f,%.3f,%.1f,%.1f)"><rect width="%g" height="%g" fill="%s"/></g>'
            % (C * S, 0.5 * S, -C * S, 0.5 * S, ox, oy, x1 - x0, y1 - y0, patron))


DEFS = """<defs>
  <pattern id="ladrillo" width="12" height="6" patternUnits="userSpaceOnUse">
    <rect width="12" height="6" fill="#5A3328"/>
    <path d="M0 0.25H12M0 3.25H12M0.25 0V3M6.25 3V6" stroke="#2E1C17" stroke-width=".5"/>
  </pattern>
  <pattern id="muro_panel" width="17" height="30" patternUnits="userSpaceOnUse">
    <rect width="17" height="30" fill="#262B33"/><path d="M0.3 0V30M0 21H17" stroke="#1A1E24" stroke-width=".6"/>
  </pattern>
  <pattern id="baldosa" width="10" height="10" patternUnits="userSpaceOnUse">
    <rect width="10" height="10" fill="#151D28"/><path d="M0 0.2H10M0.2 0V10" stroke="#202B3A" stroke-width=".4"/>
  </pattern>
  <pattern id="madera" width="34" height="5" patternUnits="userSpaceOnUse">
    <rect width="34" height="5" fill="#3A2A1F"/><path d="M0 0.2H34M0.2 0V5" stroke="#2A1E16" stroke-width=".4"/>
    <path d="M17 2.7V5" stroke="#2A1E16" stroke-width=".4"/>
  </pattern>
</defs>"""

NOGAL, NOGAL2, NEGRO, GRAFITO = "#6B4A35", "#4A3326", "#1F2630", "#2B3442"


def alfombra(x0, y0, x1, y1, color, borde):
    return (suelo(x0, y0, x1, y1, borde, .1) + suelo(x0 + 2, y0 + 2, x1 - 2, y1 - 2, color, .15))


def silla_ejecutiva(x, y):
    """Silla de oficina con ruedas y respaldo alto, detrás del personaje."""
    s = ""
    for dx, dy in ((-6, 0), (6, 0), (0, -6), (0, 6)):            # base de 4 patas con ruedas
        s += caja(x + dx - 1, y + dy - 1, 0, 2, 2, 1.5, "#11161D")
    s += caja(x - 6, y - 1, 1.5, 12, 2, 1, NEGRO) + caja(x - 1, y - 6, 1.5, 2, 12, 1, NEGRO)
    s += caja(x - 1, y - 1, 2.5, 2, 2, 5, "#3A4452")                # pistón
    s += caja(x - 7, y - 7, 7.5, 14, 13, 2.5, GRAFITO)              # asiento
    s += caja(x - 8, y - 10, 8, 16, 3, 30, GRAFITO)                 # respaldo alto
    s += caja(x - 9, y - 4, 11, 2, 9, 1.5, NEGRO) + caja(x + 7, y - 4, 11, 2, 9, 1.5, NEGRO)   # reposabrazos
    return s


def mesa_despacho(x, y, w, d, color, pantallas=""):
    """Mesa de despacho mirando hacia fuera: panel frontal con cajones y tablero."""
    frente = ''.join(f'<rect x="{u:.1f}" y="2" width="{w * .22:.1f}" height="{h}" fill="none" stroke="#00000055" stroke-width=".5"/>'
                     for u, h in ((1.5, 4.2), (1.5, 8.6)))
    frente += f'<rect x="{w * .3:.1f}" y="2" width="{w * .4:.1f}" height="9" fill="#00000022"/>'
    frente += ''.join(f'<rect x="{1.5 + w * .11 - 1.2:.1f}" y="{v}" width="2.4" height=".6" fill="#C8A26B"/>' for v in (3.6, 8.2))
    return (caja(x, y + 2, 0, w, d - 2, 12.5, _tono(color, .85), frente)
            + caja(x - 1, y, 12.5, w + 2, d + 1, 1.5, color) + pantallas)


def pantalla_trasera(x, y, z, w, h=8):
    """Monitor visto por detrás (la pantalla mira al personaje)."""
    return (caja(x + w / 2 - 1, y + 1, z, 2, 2, 3, NEGRO)
            + caja(x, y, z + 3, w, 1.5, h, "#141A22", f'<circle cx="{w / 2:.1f}" cy="{h / 2:.1f}" r=".8" fill="#2B3442"/>'))


def estanteria(x, y):
    libros = "".join(f'<rect x="{1 + k * 2.3:.1f}" y="{2 + f * 8.2 + (k % 3) * .6:.1f}" width="1.9" height="{5.4 - (k % 3) * .6:.1f}" '
                     f'fill="{c}"/>' for f in range(3) for k, c in enumerate(
                         ["#8E3B2E", "#C9A24A", "#3E5F8A", "#2F6B4A", "#A9B4C2", "#5E4A6E"][f:] + ["#8E3B2E"] * f))
    baldas = "".join(f'<rect x=".6" y="{7.6 + f * 8.2:.1f}" width="14.8" height=".7" fill="{NOGAL2}"/>' for f in range(3))
    return caja(x, y, 0, 16, 5, 26, NOGAL, '<rect x=".6" y=".6" width="14.8" height="24.8" fill="#2A211B"/>' + libros + baldas)


def archivador(x, y):
    cajones = "".join(f'<rect x="1" y="{1 + k * 5:.0f}" width="7" height="4.2" fill="none" stroke="#0000004D" stroke-width=".4"/>'
                      f'<rect x="3.5" y="{2.6 + k * 5:.1f}" width="2" height=".6" fill="#C3D2EA"/>' for k in range(3))
    return caja(x, y, 0, 9, 7, 16, "#3A4452", cajones)


def planta(x, y, alta=False):
    s = caja(x, y, 0, 7, 7, 7, "#2B3442") + caja(x + 1, y + 1, 7, 5, 5, 7, "#2F8F57")
    s += caja(x + 2, y + 2, 14, 3, 3, 6 if alta else 4, "#38A865")
    if alta:
        s += caja(x + .5, y + 2.5, 18, 3, 2, 5, "#2F8F57") + caja(x + 3.5, y + 1, 20, 3, 3, 5, "#38A865")
    return s


def _escala(x, y, f, contenido):
    """Hace un personaje más pequeño sin moverle los pies."""
    px, py = _p(x, y, 0)
    return f'<g transform="translate({px:.1f},{py:.1f}) scale({f}) translate({-px:.1f},{-py:.1f})">{contenido}</g>'


ESC = .9                                  # tamaño de los personajes
IA_POS, TU_POS = (-22, -4), (40, -4)      # dónde se sientan
ALTO_IA, ALTO_TU = 66, 52                 # altura de la cabeza (para bocadillos y etiquetas)


def cara_frente_x(x1, y1, z1, contenido):
    """Dibuja algo sobre la cara x = x1 SIN espejo: u crece hacia la derecha de la pantalla, v hacia abajo."""
    ox, oy = _p(x1, y1, z1)
    return '<g transform="matrix(%.3f,%.3f,0,%.3f,%.1f,%.1f)">%s</g>' % (C * S, -0.5 * S, S, ox, oy, contenido)


def pantalla_pared(xp, y0, z0, q, color, w=24, h=14):
    """Pantalla grande colgada en la pared de la izquierda (x = xp), mirando hacia la oficina.
    Enseña el dinero de ese personaje desde el primer día."""
    cont = (f'<rect width="{w}" height="{h}" fill="#0B0F14"/><rect x=".8" y=".8" width="{w - 1.6}" height="{h - 1.6}" fill="#05080C"/>'
            + "".join(f'<path d="M1.5 {v:.1f}H{w - 1.5}" stroke="#1A222D" stroke-width=".25"/>' for v in (h * .3, h * .55, h * .8))
            + f'<rect x="1.5" y="1.6" width="5" height="1.2" rx=".4" fill="{color}" fill-opacity=".85"/>'
            + f'<circle cx="{w - 2.5}" cy="2.2" r=".6" class="vivo"/>'
            + f'<polyline id="tv_{q}" data-w="{w}" data-h="{h}" fill="none" stroke="{color}" stroke-width=".6" stroke-linejoin="round"/>'
            + f'<rect x="-.3" y="-.3" width="{w + .6}" height="{h + .6}" fill="none" stroke="{color}" stroke-opacity=".6" stroke-width=".6"/>')
    return caja(xp, y0, z0, 1.5, w, h, "#0B0F14") + cara_frente_x(xp + 1.5, y0 + w, z0 + h, cont)


def ordenador_mesa(cx, cy, color):
    """Ordenador profesional en la mesa, de cara al personaje (cx, cy = dónde se sienta).
    Lo vemos por detrás: pie, rejillas, logo y borde iluminado; su luz cae sobre la mesa y el teclado."""
    trasera = (f'<rect x=".8" y=".8" width="20.4" height="11.4" rx="1" fill="#1A212B"/>'
               f'<rect x="7" y="3.5" width="8" height="5" rx=".8" fill="#141A22" stroke="#0B0F14" stroke-width=".4"/>'
               f'<circle cx="11" cy="6" r="1.2" fill="none" stroke="{color}" stroke-opacity=".8" stroke-width=".45"/>'
               + "".join(f'<path d="M{2.5 + k * 1.1:.1f} 9.8V11.2" stroke="#0B0F14" stroke-width=".45"/>' for k in range(4))
               + "".join(f'<path d="M{15.5 + k * 1.1:.1f} 9.8V11.2" stroke="#0B0F14" stroke-width=".45"/>' for k in range(4))
               + f'<rect x="-.3" y="-.3" width="22.6" height="13.6" rx="1.2" fill="none" stroke="{color}" stroke-opacity=".8" stroke-width=".7"/>')
    luz = suelo(cx - 16, cy + 12.5, cx + 6, cy + 18, color, 14.06).replace('fill="' + color + '"', f'fill="{color}" fill-opacity=".14"')
    return (luz
            + caja(cx - 12, cy + 10, 14, 20, 3.5, .8, "#1C232D", '<rect x=".5" y=".1" width="19" height=".5" fill="#2B3442"/>')   # teclado
            + caja(cx + 10, cy + 10.5, 14, 2.2, 3, .9, "#1C232D")                                                               # ratón
            + caja(cx - 9, cy + 15, 14, 8, 4, .8, NEGRO) + caja(cx - 6, cy + 17, 14.8, 2, 1.5, 4, "#2B3442")                    # pie
            + caja(cx - 16, cy + 18.5, 18.5, 22, 1.8, 13, "#141A22", trasera))                                                  # pantalla


def escena() -> str:
    L, H, AW = 70, 34, 30   # oficinas: IA en x -70..-2, tú en x 2..70; y -34..34; paredes de 30 de alto
    (ix, iy), (tx, ty) = IA_POS, TU_POS
    s = f'<svg class="escena-svg" viewBox="{" ".join(map(str, VB))}" role="img" aria-label="__ESCENA_ALT__">' + DEFS
    # suelo: baldosas en la oficina de la IA, madera en la tuya, con borde de neón
    s += caja(-L - 3, -H - 3, -3, 2 * L + 3, 2 * H + 3, 3, "#0E141B")
    s += suelo(-L, -H, -2, H, "url(#baldosa)") + suelo(2, -H, L, H, "url(#madera)")
    # borde de neón por el perímetro del suelo de cada oficina, doblando por las 4 esquinas
    s += _pol([_p(-L, -H, 0), _p(-2, -H, 0), _p(-2, H, 0), _p(-L, H, 0)], "none",
              f' stroke="{AZ2}" stroke-width="1.6" stroke-linejoin="round"')
    s += _pol([_p(2, -H, 0), _p(L, -H, 0), _p(L, H, 0), _p(2, H, 0)], "none",
              f' stroke="{ORO}" stroke-width="1.6" stroke-linejoin="round"')
    # paredes gris oscuro con tira de luz: en la de la IA una pizarra con una gráfica; en la tuya, cuadro y diploma
    pizarra = ('<rect x="42" y="4" width="24" height="14" fill="#E8EDF2" stroke="#97A6B6" stroke-width=".6"/>'
               '<polyline points="44,15 48,12 52,13.5 56,9 60,10.5 64,6" fill="none" stroke="#4F86EC" stroke-width=".7"/>'
               '<path d="M44 16.5H65M44 5.5V16.5" stroke="#97A6B6" stroke-width=".3"/>'
               '')
    cuadros = ('<rect x="34" y="3" width="16" height="10" fill="#1F2630"/><rect x="35.2" y="4.2" width="13.6" height="7.6" fill="#7FA7C9"/>'
               '<path d="M35.2 11.8 L40 7 L43 9.8 L45.5 7.8 L48.8 11.8Z" fill="#2F8F57"/><circle cx="46" cy="6" r="1.1" fill="#E3B341"/>'
               '<rect x="22" y="4" width="10" height="7.5" fill="#C9A24A"/><rect x="23" y="5" width="8" height="5.5" fill="#F3EEDF"/>'
               '<path d="M24.5 6.6H29.5M24.5 8H28.5" stroke="#97A6B6" stroke-width=".4"/><circle cx="29" cy="9.4" r=".7" fill="#B4543E"/>')
    pared = lambda w, h, luz, extra="": (f'<rect width="{w}" height="{h}" fill="url(#muro_panel)"/>'
                                        f'<rect y="1.2" width="{w}" height=".9" fill="{luz}" class="luz"/>'
                                        f'<rect y="{h - 1.4}" width="{w}" height="1.4" fill="#15181D"/>' + extra)
    MURO = "#2A2F37"
    # columnas de las esquinas, detrás de las paredes (así no tapan las tiras de luz)
    s += caja(-L - 3, -H - 3, 0, 3, 3, AW, MURO) + caja(-2, -H - 3, 0, 4, 3, AW, MURO)
    s += caja(-L, -H - 3, 0, L - 2, 3, AW, MURO, pared(L - 2, AW, AZ2, pizarra))
    s += caja(2, -H - 3, 0, L - 2, 3, AW, MURO, pared(L - 2, AW, ORO, cuadros))
    # esquina y pared izquierda: la pared empieza justo en la esquina para que las tiras de luz se toquen
    s += caja(-L - 3, -H, 0, 3, 2 * H, AW, MURO) + cara_derecha(-L, -H, AW, pared(2 * H, AW, AZ2))

    # ---- oficina de la IA
    for k, (x, y) in enumerate([(-68, -32), (-68, -21)]):          # servidores
        s += caja(x, y, 0, 9, 10, 28, "#1C2633")
        for i in range(4):
            cx, cy = _p(x + 9, y + 3 + (i % 2) * 4, 6 + i * 5)
            s += f'<circle class="led" cx="{cx:.1f}" cy="{cy:.1f}" r="1.1" style="animation-delay:{(i + k) * .19:.2f}s"/>'
    s += planta(-11, -31, alta=True)
    s += pantalla_pared(-70, -9, 11, "ia", AZ2)
    s += alfombra(ix - 24, iy - 16, ix + 24, iy + 24, "#1E2A3B", "#2C3E57")
    s += (f'<g class="pj robot" id="pj_ia" tabindex="0" role="button" aria-label="__SALA_IA__">'
          + anillo(ix, iy + 22) + silla_ejecutiva(ix, iy) + _escala(ix, iy, ESC, robot(ix, iy)) + _zona(ix, iy + 6, ALTO_IA * ESC))
    s += mesa_despacho(ix - 18, iy + 9, 36, 12, "#3B4A5E",
                       caja(ix + 9, iy + 15.5, 14, 7, 5, .6, "#E8EDF2") + caja(ix + 14, iy + 11, 14, 3, 3, 4, "#E8EDF2")
                       + ordenador_mesa(ix, iy, AZ2)) + '</g>'

    # pared que separa las dos oficinas
    s += caja(-2, -H, 0, 4, 2 * H, AW, MURO) + cara_derecha(2, -H, AW, pared(2 * H, AW, ORO))   # misma altura que el fondo

    # ---- tu oficina
    s += archivador(38, -32)
    s += estanteria(50, -33)
    s += pantalla_pared(2, -16, 8, "tu", ORO, 24, 13)
    s += alfombra(tx - 24, ty - 16, tx + 24, ty + 24, "#5A4433", "#6E5440")
    s += (f'<g class="pj persona" id="pj_tu" tabindex="0" role="button" aria-label="__SALA_TU__">'
          + anillo(tx, ty + 22) + silla_ejecutiva(tx, ty) + _escala(tx, ty, ESC, persona(tx, ty)) + _zona(tx, ty + 6, ALTO_TU * ESC))
    s += mesa_despacho(tx - 18, ty + 9, 36, 12, NOGAL,
                       caja(tx + 8, ty + 16, 14, 6, 4, .6, "#E8EDF2") + caja(tx + 14, ty + 11, 14, 3, 3, 1, NEGRO)
                       + caja(tx + 15, ty + 12, 15, 1, 1, 7, NEGRO) + caja(tx + 13.5, ty + 10.5, 22, 4, 4, 2.5, ORO)
                       + ordenador_mesa(tx, ty, ORO)) + '</g>'
    s += planta(63, 8)

    # carteles en el suelo, delante, y etiquetas «toca» junto a cada cabeza
    s += cartel(-36, H, 0, "__SALA_IA__", AZ2) + cartel(36, H, 0, "__SALA_TU__", ORO)
    for q, (x, y), alto in (("ia", IA_POS, ALTO_IA), ("tu", TU_POS, ALTO_TU)):
        px, py = _p(x, y, alto * ESC * .55)
        px -= 30
        s += (f'<g class="toca" id="toca_{q}"><rect x="{px - 17:.1f}" y="{py - 9:.1f}" width="34" height="12" rx="6"/>'
              f'<text x="{px:.1f}" y="{py - .7:.1f}">__TOCA__</text></g>')
    return s + '</svg>'


def _pos_pct(x, y, z):
    """Posición de un punto de la escena en % del recuadro (para los bocadillos HTML)."""
    px, py = _p(x, y, z)
    return 100 * (px - VB[0]) / VB[2], 100 * (py - VB[1]) / VB[3]


_bia, _btu = _pos_pct(*IA_POS, ALTO_IA * ESC), _pos_pct(*TU_POS, ALTO_TU * ESC)

# ------------------------------------------------------------------ PÁGINA (juego)
PLANTILLA = r"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..800&display=swap');
:root{--ink:#0A0E13;--surf:#111821;--surf2:#18212C;--line:#243040;--text:#E8EDF2;--muted:#97A6B6;
 --gold:#E3B341;--bot:#8AB4F8;--bot2:#4F86EC;--up:#2FBF71;--down:#F0565B;--grey:#8C96A3}
*{box-sizing:border-box}
html,body{margin:0;background:transparent;color:var(--text);font-family:Archivo,system-ui,sans-serif;
 font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
.arena{border:1px solid var(--line);border-radius:14px;background:var(--surf);padding:14px 16px 12px}
.barra-sup{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.fecha{font-weight:750;font-stretch:112%;font-size:1.05rem;letter-spacing:-.01em}
.fecha small{display:block;color:var(--muted);font-weight:500;font-size:.78rem;font-stretch:100%;letter-spacing:0}
.mandos{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
button{font:inherit;font-weight:700;font-size:.9rem;color:var(--ink);background:var(--gold);border:0;border-radius:999px;
 padding:.5rem 1rem;cursor:pointer;min-height:40px;touch-action:manipulation}
button.sec{background:transparent;color:var(--text);border:1.5px solid var(--text)}
button:disabled{opacity:.35;cursor:not-allowed}
button:focus-visible,.pj:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
@media (hover:hover){button:not(:disabled):hover{filter:brightness(1.1)}}
.vel{display:flex;border:1px solid var(--line);border-radius:999px;overflow:hidden}
.vel button{border-radius:0;background:transparent;color:var(--muted);min-height:36px;padding:.35rem .7rem;font-size:.8rem}
.vel button[aria-pressed="true"]{background:var(--surf2);color:var(--text)}
.progreso{height:4px;background:var(--surf2);border-radius:4px;margin:10px 0 0;overflow:hidden}
.progreso div{height:100%;background:var(--muted);width:0}

.escena{position:relative;width:100%;max-width:560px;margin:0 auto}
.escena-svg{width:100%;height:auto;display:block;overflow:visible}
.escena-svg text{font-family:Archivo,system-ui,sans-serif}
.cartel text{font-size:5.4px;font-weight:800;letter-spacing:.06em;text-anchor:middle}
.toca rect{fill:var(--text)} .toca text{fill:var(--ink);font-size:6.5px;font-weight:800;text-anchor:middle}
.toca{pointer-events:none} .escena.panel-on .toca{display:none}
.pj{cursor:pointer;outline:none}
.zona{fill:transparent}
.anillo{fill:none;stroke-width:1.2;opacity:0}
.robot .anillo{stroke:var(--bot)} .persona .anillo{stroke:var(--gold)}
.pj:hover .anillo,.pj:focus-visible .anillo,.pj.abierto .anillo{opacity:.9}
.bocadillo{position:absolute;transform:translate(-10%,-100%);background:var(--text);color:var(--ink);font-weight:750;font-size:.78rem;
 padding:3px 9px;border-radius:10px;white-space:nowrap;opacity:0;transition:opacity .18s ease;pointer-events:none}
.bocadillo.on{opacity:1}
.bocadillo.compra{background:var(--up);color:#06140C} .bocadillo.vende{background:var(--down);color:#1A0506}

.marcadores{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:2px}
.lado{text-align:center;padding:8px 6px;border-radius:12px;border:1px solid var(--line);background:var(--ink)}
.quien{font-weight:750;font-size:.95rem;font-stretch:108%}
.lado.ia .quien{color:var(--bot)} .lado.tu .quien{color:var(--gold)}
.quien small{display:block;color:var(--muted);font-weight:500;font-size:.76rem;font-stretch:100%;margin-top:1px}
.dinero{font-size:clamp(1.5rem,6vw,2.2rem);font-weight:800;font-stretch:115%;letter-spacing:-.03em;line-height:1.1;margin-top:2px}
.cambio{font-weight:700;font-size:.92rem}
.pos{color:var(--up)} .neg{color:var(--down)} .cero{color:var(--muted)}
.datos{color:var(--muted);font-size:.78rem;margin-top:4px;line-height:1.45}
.datos b{color:var(--text);font-weight:650}
.ayuda{color:var(--muted);font-size:.86rem;text-align:center;margin:10px 0 0;min-height:1.3em}
.ayuda b{color:var(--gold)}

/* Panel que se abre al tocar a un personaje */
.panel{position:absolute;left:0;right:0;top:0;z-index:5;background:var(--surf);border:1px solid var(--line);border-radius:14px;
 padding:12px 14px;box-shadow:0 18px 40px rgba(0,0,0,.55);display:none}
.panel.on{display:block}
.panel.ia{border-color:var(--bot2)} .panel.tu{border-color:var(--gold)}
.panel .cab{display:flex;justify-content:space-between;align-items:flex-start;gap:10px}
.panel h3{margin:0;font-size:1rem;font-weight:750;font-stretch:110%}
.panel .cab p{margin:2px 0 0;color:var(--muted);font-size:.82rem;line-height:1.4}
.cerrar{background:var(--surf2);color:var(--text);border:1px solid var(--line);min-width:40px;padding:0;font-size:1.1rem}
.filas-emp{margin:8px 0 4px}
.emp{display:grid;grid-template-columns:1fr auto auto;align-items:center;gap:6px 10px;padding:7px 0;border-top:1px solid var(--line)}
.emp .nom{font-weight:700;font-size:.92rem}
.emp .nom small{display:block;color:var(--muted);font-weight:500;font-size:.75rem}
.emp .mov{font-size:.85rem;font-weight:650;text-align:right;min-width:4.5rem}
.emp button{min-width:5.6rem;min-height:38px;padding:.35rem .7rem;font-size:.85rem}
.emp .bots{display:flex;gap:6px}
.emp{grid-template-columns:1fr auto!important}
.pto{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;vertical-align:1px}
.lista-emp{max-height:300px;overflow:auto;scrollbar-color:var(--line) transparent}
.emp[hidden]{display:none!important}
#buscar{width:100%;margin:6px 0 2px;padding:.5rem .7rem;border-radius:10px;border:1px solid var(--line);background:var(--ink);color:var(--text);font:inherit;font-size:.9rem}
.importes{display:flex;align-items:center;gap:6px;margin:8px 0 2px;color:var(--muted);font-size:.82rem;flex-wrap:wrap}
.importes .imp{min-height:32px;padding:.2rem .7rem;font-size:.8rem;background:transparent;color:var(--muted);border:1px solid var(--line)}
.importes .imp[aria-pressed="true"]{background:var(--surf2);color:var(--text);border-color:var(--gold)}
#g_inv{height:90px}
.leyenda b{color:var(--text);font-weight:650}
.chip{display:inline-block;font-size:.72rem;font-weight:700;padding:2px 7px;border-radius:999px;margin-left:4px;vertical-align:1px}
.chip.aqui{background:var(--gold);color:var(--ink)} .chip.orden{background:var(--surf2);color:var(--text);border:1px solid var(--line)}
.chip.dentro{background:rgba(47,191,113,.15);color:var(--up)} .chip.fuera{background:var(--surf2);color:var(--muted)}
.panel .pie{color:var(--muted);font-size:.76rem;line-height:1.4;margin:6px 0 0}
.panel .efectivo{margin-top:6px;display:flex;justify-content:flex-end}

.grafica{width:100%;height:100px;display:block;margin-top:10px}
.leyenda{display:flex;gap:14px;flex-wrap:wrap;font-size:.78rem;color:var(--muted);margin-top:4px}
.leyenda i{display:inline-block;width:14px;height:3px;border-radius:2px;vertical-align:middle;margin-right:5px}
h4{margin:14px 0 6px;font-size:.95rem;font-weight:750;font-stretch:108%}
h4 small{color:var(--muted);font-weight:500;font-size:.8rem;margin-left:6px}
.lista{height:150px;overflow:auto;border-top:1px solid var(--line)}
table{width:100%;border-collapse:collapse;font-size:.82rem}
th{color:var(--muted);font-weight:600;font-size:.74rem;text-align:right;padding:.4rem .35rem;position:sticky;top:0;background:var(--surf)}
td{text-align:right;padding:.42rem .35rem;border-bottom:1px solid var(--line);white-space:nowrap}
th:nth-child(-n+2),td:nth-child(-n+2){text-align:left}
th:first-child,td:first-child{padding-left:0}
tr.abierta td{color:var(--muted);font-style:italic}
.vacio{color:var(--muted);font-size:.85rem;padding:.6rem 0}
.resumen{display:none;margin:12px 0 0;padding:12px 14px;border:1px solid var(--gold);border-radius:12px}
.resumen.on{display:block}
.resumen .filas{display:grid;grid-template-columns:1fr auto;gap:4px 14px;margin:8px 0;font-size:.95rem}
.resumen .msg{line-height:1.5;font-size:.92rem;margin:0}
.nota{color:var(--muted);font-size:.76rem;line-height:1.45;margin:10px 0 0}

/* Historial de partidas (se guarda en este navegador) */
.hist-cab{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-top:18px}
.hist-cab h4{margin:0}
.hist-cab .bots{display:flex;gap:6px}
.hist-cab button,.det button{min-height:34px;padding:.3rem .8rem;font-size:.8rem}
.hist{display:flex;gap:10px;overflow-x:auto;padding:8px 0 6px;scrollbar-color:var(--line) transparent}
.partida{flex:0 0 250px;background:var(--surf);border:1px solid var(--line);border-radius:12px;padding:10px 12px;font-size:.8rem;cursor:pointer;transition:border-color .15s ease,transform .15s ease}
@media (hover:hover){.partida:hover{border-color:var(--gold)}}
.partida:active{transform:scale(.98)}
.partida:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.partida img{width:100%;height:auto;display:block;border-radius:8px;background:var(--ink);margin-bottom:8px}
.partida .cuando{color:var(--muted);font-size:.74rem}
.partida .per{font-weight:700;margin:2px 0 6px}
.partida .res{display:grid;grid-template-columns:1fr auto auto;gap:2px 8px;margin-bottom:6px}
.partida .res span:nth-child(3n+2),.partida .res span:nth-child(3n){text-align:right;font-weight:650}
.partida .emps{color:var(--muted);font-size:.74rem;line-height:1.35;margin-bottom:8px;min-height:2em}
.hist-pista{color:var(--muted);font-size:.78rem;margin:2px 0 0}
.det{display:none;background:var(--surf);border:1px solid var(--gold);border-radius:14px;padding:12px 14px;margin-top:8px}
.det.on{display:block}
.det .cab{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;margin-bottom:10px}
.det .cab b{display:block;font-size:1rem;font-weight:750;font-stretch:108%}
.det .cab span{color:var(--muted);font-size:.8rem}
.det .cuerpo{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:14px;align-items:start}
@media (max-width:900px){.det .cuerpo{grid-template-columns:1fr}}
.hist[hidden],.hist-pista[hidden]{display:none}
.det td:first-child{white-space:normal}
.det img{width:100%;height:auto;display:block;border-radius:10px;background:var(--ink)}
.det table{font-size:.85rem}
.det td,.det th{padding:.35rem .3rem}
.det .msg{margin:8px 0 0;font-size:.88rem;line-height:1.45}
.det .extra{color:var(--muted);font-size:.8rem;margin:8px 0 0;line-height:1.45}
.det h5{margin:12px 0 2px;font-size:.85rem;font-weight:700}
.partida .gana{display:inline-block;font-size:.7rem;font-weight:700;padding:1px 7px;border-radius:999px;margin-left:4px}

/* personajes */
.sombra{fill:#000;opacity:.35}
.ojos rect{fill:var(--bot)} .boca{stroke:var(--bot)} .pecho{stroke:var(--muted)}
.robot.dentro .pecho{stroke:var(--up)}
.persona .movil{stroke:var(--muted)} .persona.dentro .movil{stroke:var(--up)} .persona.dentro.baja .movil{stroke:var(--down)}
.brazo-i,.brazo-d,.brazo-movil,.brazo-cafe{transition:transform .15s ease}
.robot.compra .brazo-d,.robot.vende .brazo-i{transform:translateY(-12px)}
.persona.compra .brazo-movil,.persona.vende .brazo-cafe{transform:translateY(-12px)}
.led{fill:var(--up)}
.vivo{fill:var(--down)}
.luz{opacity:.85}
@media (prefers-reduced-motion:no-preference){
 .flota{animation:flota 2.4s ease-in-out infinite}
 .antena{animation:parpadeo 1.2s steps(2,end) infinite}
 .ojos{transform-box:fill-box;transform-origin:center;animation:guino 4s infinite}
 .respira{transform-box:fill-box;transform-origin:50% 100%;animation:respira 3.2s ease-in-out infinite}
 .ojos-p{transform-box:fill-box;transform-origin:center;animation:guino 5s infinite 1s}
 .vapor{animation:vapor 2s ease-in-out infinite}
 .led{animation:parpadeo .9s steps(2,end) infinite}
 .mano{animation:teclea .32s ease-in-out infinite} .mano.d{animation-delay:.16s}
 .vivo{animation:parpadeo 1.4s steps(2,end) infinite}
 .toca{animation:salta 1.6s ease-in-out infinite}
}
@keyframes flota{50%{transform:translateY(-6px)}}
@keyframes parpadeo{50%{opacity:.35}}
@keyframes guino{0%,94%,100%{transform:scaleY(1)}97%{transform:scaleY(.1)}}
@keyframes respira{50%{transform:scaleY(1.015)}}
@keyframes vapor{0%,100%{opacity:.2;transform:translateY(0)}50%{opacity:.9;transform:translateY(-2px)}}
@keyframes teclea{50%{transform:translateY(-1.2px)}}
@keyframes salta{50%{transform:translateY(-3px)}}

@media (max-width:520px){
 .arena{padding:12px 10px 10px}
 .quien small{display:none}
 .datos{font-size:.72rem}
 table{font-size:.74rem} .col-dias{display:none}
 .emp{grid-template-columns:1fr auto}
 .emp .mov{display:none}
 .emp button{min-width:4.6rem;padding:.3rem .5rem}
}
</style></head><body>
<div class="arena">
  <div class="barra-sup">
    <div class="fecha"><span id="fecha"></span><small id="estado"></small></div>
    <div class="mandos">
      <div class="vel" role="group" id="vel"></div>
      <button id="play" type="button"></button>
      <button id="reset" type="button" class="sec"></button>
    </div>
  </div>
  <div class="progreso" aria-hidden="true"><div id="barra"></div></div>
  <div class="escena" id="escena">
    __ESCENA__
    <div class="bocadillo" id="b_ia" style="left:__BIA_X__%;top:__BIA_Y__%"></div>
    <div class="bocadillo" id="b_tu" style="left:__BTU_X__%;top:__BTU_Y__%"></div>
    <div class="panel" id="panel" role="dialog" aria-modal="false"></div>
  </div>
  <div class="marcadores">
    <div class="lado ia"><div class="quien" id="n_ia"></div><div class="dinero" id="d_ia" style="color:var(--bot)"></div>
      <div class="cambio" id="c_ia"></div><div class="datos" id="x_ia"></div></div>
    <div class="lado tu"><div class="quien" id="n_tu"></div><div class="dinero" id="d_tu" style="color:var(--gold)"></div>
      <div class="cambio" id="c_tu"></div><div class="datos" id="x_tu"></div></div>
  </div>
  <p class="ayuda" id="ayuda" aria-live="polite"></p>
  <div class="resumen" id="resumen" role="status"></div>
  <svg class="grafica" viewBox="0 0 600 100" preserveAspectRatio="none" aria-hidden="true">
    <line id="base" x1="0" x2="600" stroke="#97A6B6" stroke-width="1" stroke-dasharray="2 5" vector-effect="non-scaling-stroke"/>
    <polyline id="l_bh" fill="none" stroke="#8C96A3" stroke-width="1.4" stroke-dasharray="5 4" vector-effect="non-scaling-stroke"/>
    <polyline id="l_ia" fill="none" stroke="#8AB4F8" stroke-width="1.8" vector-effect="non-scaling-stroke" stroke-linejoin="round"/>
    <polyline id="l_tu" fill="none" stroke="#E3B341" stroke-width="2.6" vector-effect="non-scaling-stroke" stroke-linejoin="round"/>
  </svg>
  <div class="leyenda"><span><i style="background:#E3B341"></i><span id="ley_tu"></span></span>
    <span><i style="background:#8AB4F8"></i><span id="ley_ia"></span></span>
    <span><i style="background:none;border-top:2px dashed #8C96A3;height:0"></i><span id="ley_bh"></span></span></div>
  <h4 id="t_inv"></h4>
  <svg class="grafica" id="g_inv" viewBox="0 0 600 110" preserveAspectRatio="none" aria-hidden="true"></svg>
  <div class="leyenda" id="ley_inv"></div>
  <h4 id="t_lista"></h4>
  <div class="lista" id="lista"></div>
  <p class="nota" id="nota"></p>
  <div class="hist-cab"><h4 id="t_hist"></h4>
    <div class="bots"><button id="borrar_hist" type="button" class="sec"></button></div></div>
  <p class="hist-pista" id="hist_pista"></p>
  <div class="hist" id="hist"></div>
  <div class="det" id="hist_det" role="region" aria-live="polite"></div>
</div>
<script>
const D = __DATOS__, T = __TEXTOS__, EN = __EN__;
const N = D.fechas.length, CAP = D.capital, COM = D.comision, EMP = D.emp, NE = EMP.length;
const TODAS = EMP.concat(D.extra || []);
for (const t in (D.rx || {})) D.r[t] = D.rx[t].split(",").map(x => x / 100);   // extra: en centésimas de %
const NOMBRE = Object.fromEntries(TODAS.map(e => [e.t, e.n]));
const COLOR = Object.fromEntries(TODAS.map((e, k) => [e.t, ["#B39DDB", "#FF8A65", "#4DB6AC", "#64B5F6", "#F2C94C"][k] || "hsl(" + ((k * 47) % 360) + " 65% 68%)"]));
const VELOCIDADES = [[T.lento, 90], [T.normal, 45], [T.rapido, 18]];   // milisegundos por día
const $ = id => document.getElementById(id);
const fmtEur = (x, signo) => { const s = Math.round(Math.abs(x)).toString().replace(/\B(?=(\d{3})+(?!\d))/g, EN ? "," : ".");
  const pre = signo ? (x >= 0 ? "+" : "−") : (x < 0 ? "−" : "");
  return EN ? pre + "€" + s : pre + s + " €"; };
const fmtPct = x => { const s = (x >= 0 ? "+" : "−") + Math.abs(x).toFixed(1);
  return EN ? s + "%" : s.replace(".", ",") + " %"; };
const fmtFecha = f => { const [y, m, d] = f.split("-").map(Number); return d + " " + T.meses[m - 1] + " " + y; };
const corta = f => { const [y, m, d] = f.split("-").map(Number); return d + "/" + m + "/" + String(y).slice(2); };

// ---------- La IA y «comprar y no tocar»: 200 € en cada empresa (curvas de la Fase 4 a escala)
const suma = (fuente, campo, k, escala) => EMP.reduce((s, e) => s + fuente[e.t][campo][k], 0) * escala;
const IA = { v: [], o: [], c: [] }, BH = { v: [] };
for (let k = 0; k < N; k++) {
  IA.v.push(suma(D.ia, "v", k, 1 / NE)); IA.o.push(suma(D.ia, "o", k, 1)); IA.c.push(suma(D.ia, "c", k, 1 / NE));
  BH.v.push(suma(D.bh, "v", k, 1 / NE));
}
if (D.iam) { IA.v = D.iam.v; IA.o = D.iam.o; IA.c = D.iam.c; }   // la IA que puede invertir en cualquier empresa

// ---------- Motor del jugador: la misma regla que simular() de la Fase 4.
// Todo tu dinero va a UNA empresa a la vez (o está en efectivo). La orden se ejecuta al cierre del día.
function nuevoJugador() {
  const z = () => Object.fromEntries(TODAS.map(e => [e.t, 0]));
  return { cash: CAP, pos: z(), ord: z(), metido: z(), sacado: z(), hist: Object.fromEntries(TODAS.map(e => [e.t, []])),
           ops: 0, com: 0, v: [], accion: [], compra: [] };
}
const total = J => J.cash + TODAS.reduce((s, e) => s + J.pos[e.t], 0);
const invertido = J => TODAS.reduce((s, e) => s + J.pos[e.t], 0);
// Las órdenes se ejecutan al cierre del día k (primero ventas, luego compras), con comisión del 0,1 %;
// después cada posición se mueve como su acción. Igual que simular() de la Fase 4, pero con varias empresas.
function paso(J, k) {
  let a = 0, nombre = null;
  for (const e of TODAS) { const t = e.t; if (J.ord[t] < 0) {
    const x = Math.min(-J.ord[t], J.pos[t]);
    if (x > 0.005) { const fee = x * COM; J.pos[t] -= x; if (J.pos[t] < 0.005) J.pos[t] = 0; J.cash += x - fee; J.com += fee; J.ops++; J.sacado[t] += x - fee; a = -1; }
    J.ord[t] = 0; } }
  for (const e of TODAS) { const t = e.t; if (J.ord[t] > 0) {
    const x = Math.min(J.ord[t], J.cash);
    if (x > 0.005) { const fee = x * COM; J.cash -= x; J.pos[t] += x - fee; J.com += fee; J.ops++; J.metido[t] += x; a = 1; nombre = nombre || t; }
    J.ord[t] = 0; } }
  for (const e of TODAS) { const t = e.t; if (J.pos[t] > 0) J.pos[t] *= 1 + D.r[t][k] / 100; J.hist[t].push(J.pos[t]); }
  J.v.push(total(J)); J.accion.push(a); J.compra.push(nombre);
}
function cerrar(J) {                                // el último día se vende todo
  let a = 0;
  for (const e of TODAS) { const t = e.t, x = J.pos[t]; if (x > 0) {
    const fee = x * COM; J.cash += x - fee; J.com += fee; J.ops++; J.sacado[t] += x - fee; J.pos[t] = 0; a = -1; } }
  if (a) { J.v[N - 1] = J.cash; J.accion[N - 1] = -1; }
}
window.__motor = (t, senal) => { const J = nuevoJugador();
  for (let k = 0; k < N; k++) { if (senal[k] && !J.pos[t]) J.ord[t] = J.cash; else if (!senal[k] && J.pos[t]) J.ord[t] = -1e12; paso(J, k); }
  cerrar(J); return J.cash; };
window.__ia = () => [IA.v[N - 1], BH.v[N - 1]];

// ---------- Textos fijos
$("n_ia").innerHTML = T.n_ia + "<small>" + T.s_ia + "</small>";
$("n_tu").innerHTML = T.n_tu + "<small>" + T.s_tu + "</small>";
$("ley_tu").textContent = T.n_tu; $("ley_ia").textContent = T.n_ia; $("ley_bh").textContent = T.bh;
$("nota").textContent = T.nota; $("t_inv").textContent = T.t_inv;
const robot = $("pj_ia"), persona = $("pj_tu");
const puntos = (v, n, Y) => { let s = ""; for (let k = 0; k < n; k++) s += (N === 1 ? 0 : k / (N - 1) * 600).toFixed(1) + "," + Y(v[k]).toFixed(1) + " "; return s; };

// Antes de empezar no hay datos: la pantalla enseña una línea de reposo (decorativa, sin cifras)
const REPOSO = [0, -1.2, .6, -.4, -2, -1, .4, -1.8, -2.8, -1.9, -.9, -2.5, -3.4, -2.3, -3.7, -2.9, -4, -3.4, -2.6, -4.3, -3.9];
function tele(id, v, n) {                     // todo el recorrido en la pantalla de la pared
  const el = $(id), w = +el.dataset.w, h = +el.dataset.h;
  const tramo = n ? v.slice(0, n) : [CAP], lo = Math.min(...tramo, CAP), hi = Math.max(...tramo, CAP), m = (hi - lo) || 1;
  el.setAttribute("points", tramo.length < 2 ? REPOSO.map((d, k) => (1.5 + k / (REPOSO.length - 1) * (w - 3)).toFixed(2) + "," + (h * .62 + d).toFixed(2)).join(" ")
    : tramo.map((x, k) => (1.5 + k / (tramo.length - 1) * (w - 3)).toFixed(2) + "," + (h - 1.6 - (x - lo) / m * (h - 5)).toFixed(2)).join(" "));
}
// ---------- Estado de la partida
let importe = "250", filtro = "", J, i, rafId = null, t0 = 0, msDia = VELOCIDADES[1][1], terminado = false, panelAbierto = null, seguirAlCerrar = false;
let ultimo = { ia: -1e9, tu: -1e9 };
function bocadillo(q, texto, clase, ahora) {
  const b = $("b_" + q);
  if (!texto) { if (ahora - ultimo[q] > 700) b.className = "bocadillo"; return; }
  b.textContent = texto; b.className = "bocadillo on " + clase; ultimo[q] = ahora;
}
function cara(boca, v, sonrisa) { boca.setAttribute("d", sonrisa); }   // siempre contentos
function marcador(q, v, ops, com, estado) {
  const g = 100 * (v / CAP - 1);
  $("d_" + q).textContent = fmtEur(v);
  const c = $("c_" + q); c.textContent = fmtPct(g); c.className = "cambio " + (g > 0.05 ? "pos" : g < -0.05 ? "neg" : "cero");
  $("x_" + q).innerHTML = T.ops + " <b>" + ops + "</b> · " + T.com + " <b>" + fmtEur(com) + "</b><br>" + estado;
}
const iaDentro = k => k < 0 ? [] : D.iam ? D.iam.h[k].map(x => NOMBRE[x[0]] || x[0]) : EMP.filter(e => D.ia[e.t].d[k]).map(e => e.n);

function pintarLista() {
  const filas = [];
  let nEmp = 0, ganan = 0;
  for (const e of TODAS) { const t = e.t; if (!J.metido[t]) continue;
    nEmp++; const ahora = J.pos[t], g = ahora + J.sacado[t] - J.metido[t], cl = g >= 0 ? "pos" : "neg"; if (g > 0) ganan++;
    filas.push('<tr><td><i class="pto" style="background:' + COLOR[t] + '"></i>' + e.n + '</td><td>' + fmtEur(J.metido[t]) + '</td><td class="col-dias">'
      + fmtEur(J.sacado[t]) + '</td><td>' + fmtEur(ahora) + '</td><td class="' + cl + '">' + fmtEur(g, true) + '</td><td class="' + cl + '">'
      + fmtPct(100 * g / J.metido[t]) + '</td></tr>'); }
  $("t_lista").innerHTML = T.t_lista + (nEmp ? "<small>" + ganan + " " + T.de + " " + nEmp + " " + T.ganadoras + "</small>" : "");
  $("lista").innerHTML = filas.length
    ? '<table><thead><tr><th>' + T.empresa + '</th><th>' + T.metido + '</th><th class="col-dias">' + T.sacado + '</th><th>' + T.ahora
      + '</th><th>' + T.resultado + '</th><th>%</th></tr></thead><tbody>' + filas.join("") + '</tbody></table>'
    : '<div class="vacio">' + T.vacio + '</div>';
  // gráfica: cuánto vale cada inversión día a día
  const n = J.hist[TODAS[0].t].length, usadas = TODAS.filter(e => J.metido[e.t] > 0);
  let mx = 1; for (const e of usadas) for (const x of J.hist[e.t]) mx = Math.max(mx, x);
  $("g_inv").innerHTML = usadas.map(e => '<polyline fill="none" stroke="' + COLOR[e.t] + '" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round" points="'
    + J.hist[e.t].map((x, k) => (N === 1 ? 0 : k / (N - 1) * 600).toFixed(1) + "," + (106 - x / mx * 100).toFixed(1)).join(" ") + '"/>').join("");
  $("ley_inv").innerHTML = usadas.length ? usadas.map(e => '<span><i style="background:' + COLOR[e.t] + '"></i>' + e.n + ' <b>' + fmtEur(J.pos[e.t]) + '</b></span>').join("")
    : '<span>' + T.vacio_inv + '</span>';
}

// ---------- Paneles al tocar a los personajes
const esc = x => String(x).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
const libreTu = () => J.cash - TODAS.reduce((s, e) => s + Math.max(J.ord[e.t], 0), 0);
// Qué empresas enseña la lista: sin buscar, todas (primero las 5 del proyecto y el índice; luego IBEX 35,
// Europa y S&P 500, bajando con scroll); al buscar, las que coincidan por nombre o ticker.
function visibles() {
  const f = filtro.trim().toLowerCase();
  if (!f) return TODAS;
  return TODAS.filter(e => e.n.toLowerCase().includes(f) || e.t.toLowerCase().startsWith(f));
}
function filasTu() {
  const k = Math.max(i, 0), libre = libreTu(), lista = visibles();
  if (!lista.length) return '<div class="vacio">' + T.sin_result + '</div>';
  return lista.map(e => {
    const t = e.t, o = J.ord[t], r = D.r[t][k];
    const chip = o > 0 ? '<span class="chip orden">+' + fmtEur(o) + ' ' + T.al_cierre + '</span>'
      : o < 0 ? '<span class="chip orden">−' + (o < -1e11 ? T.todo : fmtEur(-o)) + ' ' + T.al_cierre + '</span>' : "";
    return '<div class="emp"><div class="nom"><i class="pto" style="background:' + COLOR[t] + '"></i>' + esc(e.n) + chip
      + '<small>' + (e.m ? e.m + ' · ' : '') + T.tienes + ' ' + fmtEur(J.pos[t])
      + (i < 0 ? '' : ' · ' + T.ultimo + ' <span class="' + (r >= 0 ? "pos" : "neg") + '">' + fmtPct(r) + '</span>') + '</small></div>'
      + '<div class="bots"><button type="button" data-t="' + esc(t) + '" data-op="c"' + (libre < 1 ? " disabled" : "") + '>' + T.comprar + '</button>'
      + '<button type="button" class="sec" data-t="' + esc(t) + '" data-op="v"' + (J.pos[t] + o > 0.5 ? "" : " disabled") + '>' + T.vender + '</button></div></div>';
  }).join("");
}
function pintarPanel() {
  const p = $("panel");
  if (!panelAbierto) { p.className = "panel"; $("escena").classList.remove("panel-on"); return; }
  const k = Math.max(i, 0), mov = t => i < 0 ? "" : '<span class="' + (D.r[t][k] >= 0 ? "pos" : "neg") + '">' + fmtPct(D.r[t][k]) + '</span>';
  let h;
  if (panelAbierto === "tu") {
    h = '<div class="cab"><div><h3>' + T.p_tu + '</h3><p>' + T.efectivo + ' <b>' + fmtEur(Math.max(libreTu(), 0)) + '</b> · ' + T.invertido + ' <b>' + fmtEur(invertido(J)) + '</b></p></div>'
      + '<button class="cerrar" type="button" aria-label="' + T.cerrar + '">×</button></div>'
      + '<div class="importes" role="group">' + T.importe + ' ' + [["50", "50 €"], ["100", "100 €"], ["250", "250 €"], ["todo", T.todo]].map(([v, l]) =>
        '<button type="button" class="imp" data-imp="' + v + '" aria-pressed="' + (importe === v) + '">' + (EN && v !== "todo" ? "€" + v : l) + '</button>').join("") + '</div>'
      + (TODAS.length > NE + 1 ? '<input id="buscar" type="search" autocomplete="off" placeholder="' + T.buscar + ' (' + TODAS.length + ')" value="' + esc(filtro) + '">' : '')
      + '<div class="filas-emp lista-emp">' + filasTu() + '</div><p class="pie">' + T.pie_tu + '</p>';
  } else {
    h = '<div class="cab"><div><h3>' + T.p_ia + '</h3><p>' + (D.iam ? T.p_iam_sub.replace("{n}", D.iam.universo) : T.p_ia_sub) + '</p></div>'
      + '<button class="cerrar" type="button" aria-label="' + T.cerrar + '">×</button></div><div class="filas-emp">';
    if (D.iam) {                      // la IA de mercado: enseña las empresas que tiene ahora
      const h0 = i < 0 ? [] : D.iam.h[i];
      h += h0.length ? h0.map(([t, v]) => '<div class="emp"><div class="nom"><i class="pto" style="background:' + COLOR[t] + '"></i>' + esc(NOMBRE[t] || t)
          + '<span class="chip dentro">' + T.dentro_c + '</span></div><div class="mov">' + mov(t) + '</div><div><b>' + fmtEur(v) + '</b></div></div>').join("")
        : '<div class="vacio">' + (i < 0 ? T.ia_espera : T.ia_efectivo) + '</div>';
    } else for (const e of EMP) {
      const r = D.ia[e.t], dentro = i >= 0 && r.d[i], v = i < 0 ? CAP / NE : r.v[i] / NE;
      h += '<div class="emp"><div class="nom">' + e.n + '<span class="chip ' + (dentro ? "dentro" : "fuera") + '">' + (dentro ? T.dentro_c : T.fuera_c)
        + '</span><small>' + T.ops + ' ' + (i < 0 ? 0 : r.o[i]) + '</small></div><div class="mov">' + mov(e.t) + '</div><div><b>' + fmtEur(v) + '</b></div></div>';
    }
    h += '</div><p class="pie">' + T.pie_ia + '</p>';
  }
  p.innerHTML = h; p.className = "panel on " + panelAbierto; $("escena").classList.add("panel-on");
  const bus = p.querySelector("#buscar");
  if (bus) bus.oninput = () => { filtro = bus.value; p.querySelector(".lista-emp").innerHTML = filasTu(); };
}
// Un solo «escuchador» para todos los botones del panel (la lista cambia al buscar)
$("panel").addEventListener("click", ev => {
  const b = ev.target.closest("button"); if (!b) return;
  if (b.classList.contains("cerrar")) return cerrarPanel();
  if (b.dataset.imp) { importe = b.dataset.imp; return pintarPanel(); }
  const t = b.dataset.t; if (!t) return;
  if (b.dataset.op === "c") {
    const libre = libreTu(), x = importe === "todo" ? libre : Math.min(+importe, libre);
    if (x >= 1) J.ord[t] += x;
  } else {
    const limite = J.pos[t] + J.ord[t];
    if (importe === "todo") J.ord[t] = J.pos[t] > 0 ? -1e12 : 0;   // vender todo (o anular la compra pendiente)
    else J.ord[t] -= Math.min(+importe, limite);
    if (!J.pos[t] && J.ord[t] < 0) J.ord[t] = 0;
  }
  if (i < 0 && !rafId) seguirAlCerrar = true;   // si aún no ha empezado, empieza al cerrar el panel
  pintar(performance.now());
});
function abrirPanel(q) {
  if (terminado) return;
  panelAbierto = q; robot.classList.toggle("abierto", q === "ia"); persona.classList.toggle("abierto", q === "tu");
  if (rafId) { seguirAlCerrar = true; parar(); }
  $("toca_" + q).style.display = "none";
  pintar(performance.now());
  const b = $("panel").querySelector("button[data-t]") || $("panel").querySelector(".cerrar"); b && b.focus({ preventScroll: true });
}
function cerrarPanel() {
  const q = panelAbierto; panelAbierto = null; robot.classList.remove("abierto"); persona.classList.remove("abierto");
  pintar(performance.now());
  if (seguirAlCerrar && !terminado) { seguirAlCerrar = false; arrancar(); }
  (q === "ia" ? robot : persona).focus({ preventScroll: true });
}
for (const [q, el] of [["ia", robot], ["tu", persona]]) {
  el.addEventListener("click", () => panelAbierto === q ? cerrarPanel() : abrirPanel(q));
  el.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); el.click(); } });
}

function pintar(ahora) {
  const k = Math.max(i, 0), animando = rafId !== null;
  $("fecha").textContent = fmtFecha(D.fechas[k]);
  $("estado").textContent = terminado ? T.final : i < 0 ? T.antes : T.dia + " " + (i + 1) + " / " + N + (animando ? "" : " · " + T.pausado);
  $("barra").style.width = (100 * (i + 1) / N) + "%";
  const vIA = i < 0 ? CAP : IA.v[i], vTu = i < 0 ? CAP : J.v[i], dentroIA = iaDentro(i);
  marcador("ia", vIA, i < 0 ? 0 : IA.o[i], i < 0 ? 0 : IA.c[i], dentroIA.length ? T.ia_en + " " + (D.iam ? dentroIA.length + " " + T.empresas : dentroIA.length + " " + T.de + " " + NE) : T.fuera);
  const nTu = TODAS.filter(e => J.pos[e.t] > 0).length;
  marcador("tu", vTu, J.ops, J.com, nTu ? T.tu_en + " " + nTu + " " + T.de + " " + NE : T.fuera);

  const n = i + 1, vistos = IA.v.slice(0, n).concat(BH.v.slice(0, n), J.v, [CAP]);
  const lo = Math.min(...vistos), hi = Math.max(...vistos), pad = (hi - lo) * .08 || 1;
  const Y = v => 96 - (v - lo + pad) / (hi - lo + 2 * pad) * 92;
  $("base").setAttribute("y1", Y(CAP)); $("base").setAttribute("y2", Y(CAP));
  $("l_ia").setAttribute("points", puntos(IA.v, n, Y));
  $("l_bh").setAttribute("points", puntos(BH.v, n, Y));
  $("l_tu").setAttribute("points", puntos(J.v, n, Y));
  tele("tv_ia", IA.v, n); tele("tv_tu", J.v, n);

  // Robot: brazo arriba y bocadillo si hoy compra o vende en alguna empresa
  const hoy = i < 0 ? [] : D.iam ? (D.iam.a[i] ? [{ n: NOMBRE[D.iam.n[i]] || D.iam.n[i] || "" }] : []) : EMP.filter(e => D.ia[e.t].a[i] !== 0);
  const aIA = !hoy.length ? 0 : D.iam ? D.iam.a[i] : D.ia[hoy[0].t].a[i];
  robot.classList.toggle("dentro", dentroIA.length > 0);
  robot.classList.toggle("compra", aIA === 1); robot.classList.toggle("vende", aIA === -1);
  bocadillo("ia", !hoy.length ? "" : hoy.length > 1 ? hoy.length + " " + T.ordenes : (aIA === 1 ? T.compro : T.vendo) + " " + hoy[0].n,
            aIA === 1 ? "compra" : "vende", ahora);
  const aTu = i >= 0 ? J.accion[i] : 0;
  persona.classList.toggle("dentro", nTu > 0); persona.classList.toggle("baja", vTu < CAP);
  persona.classList.toggle("compra", aTu === 1); persona.classList.toggle("vende", aTu === -1);
  bocadillo("tu", aTu === 1 ? T.compro + " " + NOMBRE[J.compra[i]] : aTu === -1 ? T.vendo : "", aTu === 1 ? "compra" : "vende", ahora);
  cara(robot.querySelector(".boca"), vIA, "M7 14 Q11 17 15 14", "M7 15 L15 15", "M7 16 Q11 13 15 16");
  cara(persona.querySelector(".boca-p"), vTu, "M5 9 Q8 11.5 11 9", "M5.5 10 L10.5 10", "M5 11 Q8 8.5 11 11");

  $("ayuda").innerHTML = terminado ? "" : panelAbierto ? T.ayuda_panel
    : TODAS.some(e => J.ord[e.t]) ? T.ayuda_orden : nTu ? T.ayuda_dentro : (i < 0 ? T.ayuda_inicio : T.ayuda_fuera);
  $("play").textContent = terminado ? T.otra : animando ? T.pausa : i < 0 ? T.empezar : T.seguir;
  $("reset").textContent = T.reiniciar;   // vuelve a empezar con 1.000 € y sin inversiones
  $("reset").disabled = i < 0 && !TODAS.some(e => J.ord[e.t] || J.pos[e.t] > 0);
  pintarLista(); pintarPanel();
}

function terminar(ahora) {
  cerrar(J); terminado = true; rafId = null; panelAbierto = null; pintar(ahora);
  $("toca_ia").style.display = "none"; $("toca_tu").style.display = "none";
  const tu = J.cash, bh = BH.v[N - 1], ia = IA.v[N - 1];
  const filas = [[T.n_tu, tu], [T.n_ia + " (" + T.modelo + ")", ia], [T.bh, bh]].sort((a, b) => b[1] - a[1]);
  const msg = tu >= bh ? T.msg_gana_bh : tu >= ia ? T.msg_gana_ia : T.msg_pierde;
  $("resumen").innerHTML = "<b>" + T.t_resumen + "</b><div class='filas'>"
    + filas.map((f, n) => "<span>" + (n + 1) + ". " + f[0] + "</span><b>" + fmtEur(f[1]) + "</b>").join("") + "</div><p class='msg'>" + msg + "</p>";
  $("resumen").classList.add("on");
  guardarPartida(tu, ia, bh);
}

// ---------- Historial: cada partida terminada se guarda en este navegador (datos + foto de la gráfica)
const CLAVE_HIST = "bot_o_moneda_partidas_v1", MAX_HIST = 12;
function leerHist() { try { return JSON.parse(localStorage.getItem(CLAVE_HIST)) || []; } catch (e) { return []; } }
function escribirHist(h) {
  for (let n = h.length; n > 0; n--) {   // si no cabe, se quitan las más antiguas
    try { localStorage.setItem(CLAVE_HIST, JSON.stringify(h.slice(0, n))); return true; } catch (e) {}
  }
  return false;
}
function fotoSVG(tu, ia, bh) {           // la gráfica final con los tres resultados, como imagen SVG
  const g = document.querySelector(".grafica").cloneNode(true);
  const lin = ["base", "l_bh", "l_ia", "l_tu"].map(id => { const e = g.querySelector("#" + id); e.removeAttribute("id");
    e.removeAttribute("vector-effect"); return e.outerHTML; }).join("");
  const esc = x => String(x).replace(/[&<>"]/g, c => "&#" + c.charCodeAt(0) + ";");
  const txt = (x, col, nombre, v) => '<text x="' + x + '" y="22" fill="' + col + '" font-size="12">' + esc(nombre) + "</text>"
    + '<text x="' + x + '" y="46" fill="' + col + '" font-size="21" font-weight="700">' + esc(fmtEur(v)) + "</text>";
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 190" width="600" height="190" font-family="system-ui,sans-serif">'
    + '<rect width="600" height="190" rx="10" fill="#111821"/>'
    + txt(16, "#E3B341", T.n_tu, tu) + txt(216, "#8AB4F8", T.n_ia, ia) + txt(416, "#97A6B6", T.bh, bh)
    + '<text x="16" y="182" fill="#97A6B6" font-size="12">' + esc(fmtFecha(D.fechas[0]) + " – " + fmtFecha(D.fechas[N - 1]) + " · " + T.modelo) + "</text>"
    + '<g transform="translate(0,56) scale(1,1.08)" stroke-width="2">' + lin + "</g></svg>";
}
function guardarPartida(tu, ia, bh) {
  const emps = TODAS.filter(e => J.metido[e.t] > 0).map(e => e.n);
  const h = leerHist();
  h.unshift({ jugada: new Date().toISOString(), desde: D.fechas[0], hasta: D.fechas[N - 1], modelo: T.modelo,
              tu: Math.round(tu * 100) / 100, ia: Math.round(ia * 100) / 100, bh: Math.round(bh * 100) / 100,
              ops: J.ops, com: Math.round(J.com * 100) / 100, emps, foto: fotoSVG(tu, ia, bh),
              det: TODAS.filter(e => J.metido[e.t] > 0).map(e => [e.n, Math.round(J.metido[e.t] * 100) / 100, Math.round(J.sacado[e.t] * 100) / 100]) });
  escribirHist(h.slice(0, MAX_HIST)); pintarHist();
}
const urlFoto = p => "data:image/svg+xml;charset=utf-8," + encodeURIComponent(p.foto);
function pintarHist() {
  const h = leerHist(), caja = $("hist");
  $("t_hist").innerHTML = T.t_hist + " <small>" + T.hist_aqui + "</small>";
  $("borrar_hist").textContent = T.borrar_hist; $("borrar_hist").disabled = !h.length;
  $("hist_pista").textContent = h.length ? T.hist_pista : "";
  caja.textContent = ""; $("hist_det").classList.remove("on"); caja.hidden = false;
  if (!h.length) { const v = document.createElement("p"); v.className = "vacio"; v.textContent = T.hist_vacio; caja.appendChild(v); return; }
  h.forEach(p => {
    const d = document.createElement("div"); d.className = "partida";
    d.tabIndex = 0; d.setAttribute("role", "button"); d.setAttribute("aria-label", T.ver_partida);
    d.onclick = () => verPartida(p);
    d.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); verPartida(p); } };
    const img = document.createElement("img"); img.src = urlFoto(p); img.alt = T.foto_alt; d.appendChild(img);
    const cuando = new Date(p.jugada);
    const add = (tag, cls, t) => { const e = document.createElement(tag); if (cls) e.className = cls; e.textContent = t; d.appendChild(e); return e; };
    add("div", "cuando", T.jugada + " " + cuando.toLocaleString(EN ? "en-GB" : "es-ES", { dateStyle: "short", timeStyle: "short" }));
    add("div", "per", corta(p.desde) + " – " + corta(p.hasta) + " · " + p.modelo);
    const res = add("div", "res", "");
    const mejor = Math.max(p.tu, p.ia, p.bh);
    [[T.n_tu, p.tu, "#E3B341"], [T.n_ia, p.ia, "#8AB4F8"], [T.bh, p.bh, "#97A6B6"]].forEach(([n, v, col]) => {
      const a = document.createElement("span"); a.textContent = n; a.style.color = col;
      if (v === mejor) { const g = document.createElement("span"); g.className = "gana"; g.textContent = "1.º"; g.style.background = col; g.style.color = "#0A0E13"; if (EN) g.textContent = "1st"; a.appendChild(g); }
      const b = document.createElement("span"); b.textContent = fmtEur(v);
      const c = document.createElement("span"); c.textContent = fmtPct((v / CAP - 1) * 100); c.style.color = v >= CAP ? "var(--up)" : "var(--down)";
      res.append(a, b, c);
    });
    add("div", "emps", T.operaciones + " " + p.ops + " · " + T.comisiones + " " + fmtEur(p.com) + (p.emps.length ? " · " + p.emps.join(", ") : ""));
    caja.appendChild(d);
  });
}
$("borrar_hist").onclick = () => { if (confirm(T.borrar_seguro)) { try { localStorage.removeItem(CLAVE_HIST); } catch (e) {} pintarHist(); } };
function verPartida(p) {                 // la partida en grande, con todos sus datos
  const det = $("hist_det"), caja = $("hist"); det.textContent = "";
  const el = (tag, padre, cls, t) => { const e = document.createElement(tag); if (cls) e.className = cls; if (t != null) e.textContent = t; padre.appendChild(e); return e; };
  const cab = el("div", det, "cab"), tit = el("div", cab);
  el("b", tit, null, fmtFecha(p.desde) + " – " + fmtFecha(p.hasta));
  el("span", tit, null, T.jugada + " " + new Date(p.jugada).toLocaleString(EN ? "en-GB" : "es-ES", { dateStyle: "long", timeStyle: "short" }) + " · " + p.modelo);
  const volver = el("button", cab, "sec", T.volver); volver.type = "button";
  volver.onclick = () => { det.classList.remove("on"); caja.hidden = false; $("hist_pista").hidden = false; };
  const cuerpo = el("div", det, "cuerpo");
  const img = el("img", cuerpo); img.src = urlFoto(p); img.alt = T.foto_alt;
  const datos = el("div", cuerpo);
  const tabla = el("table", datos), cabT = el("tr", el("thead", tabla)), tb = el("tbody", tabla);
  ["", T.final_eur, T.rentab, T.ganancia].forEach(x => el("th", cabT, null, x));
  [[T.n_tu, p.tu, "#E3B341"], [T.n_ia, p.ia, "#8AB4F8"], [T.bh, p.bh, "#97A6B6"]].sort((a, b) => b[1] - a[1]).forEach(([n, v, col], k) => {
    const tr = el("tr", tb); const c0 = el("td", tr, null, (k + 1) + ". " + n); c0.style.color = col; c0.style.fontWeight = "700";
    el("td", tr, null, fmtEur(v));
    const c2 = el("td", tr, null, fmtPct((v / CAP - 1) * 100)); c2.style.color = v >= CAP ? "var(--up)" : "var(--down)";
    const c3 = el("td", tr, null, fmtEur(v - CAP, true)); c3.style.color = v >= CAP ? "var(--up)" : "var(--down)";
  });
  const dIA = p.tu - p.ia, dBH = p.tu - p.bh;
  el("p", datos, "msg", (dIA >= 0 ? T.ganaste_ia : T.perdiste_ia).replace("{x}", fmtEur(Math.abs(dIA))) + " "
     + (dBH >= 0 ? T.ganaste_bh : T.perdiste_bh).replace("{x}", fmtEur(Math.abs(dBH))));
  el("p", datos, "extra", T.operaciones + " " + p.ops + " · " + T.comisiones + " " + fmtEur(p.com));
  if (p.det && p.det.length) {
    el("h5", datos, null, T.por_empresa);
    const t2 = el("table", datos), c2 = el("tr", el("thead", t2)), b2 = el("tbody", t2);
    ["", T.metido, T.recuperado, T.resultado].forEach(x => el("th", c2, null, x));
    p.det.forEach(([n, m, r]) => { const tr = el("tr", b2); el("td", tr, null, n); el("td", tr, null, fmtEur(m)); el("td", tr, null, fmtEur(r));
      const c = el("td", tr, null, fmtEur(r - m, true)); c.style.color = r >= m ? "var(--up)" : "var(--down)"; });
  } else if (p.emps.length) el("p", datos, "extra", p.emps.join(", "));
  caja.hidden = true; $("hist_pista").hidden = true; det.classList.add("on"); volver.focus({ preventScroll: true });
  det.scrollIntoView({ block: "nearest", behavior: "smooth" });
}
pintarHist();
function bucle(ahora) {
  const objetivo = Math.min(N - 1, Math.floor((ahora - t0) / msDia));
  if (objetivo > i) {
    while (i < objetivo) { i++; paso(J, i); }
    if (i >= N - 1) { terminar(ahora); return; }
    pintar(ahora);
  }
  rafId = requestAnimationFrame(bucle);
}
function arrancar() { t0 = performance.now() - (i + 1) * msDia; rafId = requestAnimationFrame(bucle); pintar(performance.now()); }
function parar() { cancelAnimationFrame(rafId); rafId = null; pintar(performance.now()); }
function reiniciar() {
  J = nuevoJugador(); i = -1; terminado = false; panelAbierto = null; seguirAlCerrar = false;
  $("resumen").classList.remove("on"); $("toca_ia").style.display = ""; $("toca_tu").style.display = ""; pintar(0);
}
$("reset").onclick = () => {
  cancelAnimationFrame(rafId); rafId = null;
  robot.classList.remove("abierto"); persona.classList.remove("abierto");
  reiniciar();
};
$("play").onclick = () => {
  if (terminado) { reiniciar(); arrancar(); }
  else if (rafId) parar();
  else if (i < 0 && !TODAS.some(e => J.ord[e.t] > 0)) abrirPanel("tu");   // no empieza hasta que eliges dónde invertir
  else { if (panelAbierto) { seguirAlCerrar = true; cerrarPanel(); } else arrancar(); }
};
document.addEventListener("keydown", e => { if (e.key === "Escape" && panelAbierto) cerrarPanel(); });
VELOCIDADES.forEach(([nombre, ms], n) => {
  const b = document.createElement("button"); b.type = "button"; b.textContent = nombre; b.setAttribute("aria-pressed", n === 1);
  b.onclick = () => { msDia = ms; document.querySelectorAll(".vel button").forEach(x => x.setAttribute("aria-pressed", x === b));
    if (rafId) { cancelAnimationFrame(rafId); arrancar(); } };
  $("vel").appendChild(b);
});
reiniciar();
</script></body></html>"""

PLANTILLA = (PLANTILLA.replace("__ESCENA__", escena())
             .replace("__BIA_X__", f"{_bia[0]:.1f}").replace("__BIA_Y__", f"{_bia[1]:.1f}")
             .replace("__BTU_X__", f"{_btu[0]:.1f}").replace("__BTU_Y__", f"{_btu[1]:.1f}"))
