# Design: ¿Bot o moneda?

Terminal de bolsa nocturna. Cada vista enfrenta al **Bot** (azul acero) contra la **Moneda** (latón: comprar y no tocar / el azar). Verde y rojo solo indican si el precio sube o baja, o si la IA acertó o falló.

## Tokens

| Token | Valor | Uso |
|---|---|---|
| ink | `#0A0E13` | Fondo de la página |
| surf | `#111821` | Tarjetas (fallos, desplegables) |
| surf2 | `#18212C` | Pista de las barras, tooltips |
| line | `#243040` | Filetes de 1px, bordes |
| text | `#E8EDF2` | Texto principal |
| muted | `#97A6B6` | Texto secundario |
| gold | `#E3B341` | La Moneda, aviso fijo, selección, foco, «mejor» en tablas |
| bot | `#8AB4F8` / `#4F86EC` / `#C3D2EA` | IA logística / random forest / mejorada |
| grey | `#8C96A3` | Regla «mañana igual que hoy» |
| up / down | `#2FBF71` / `#F0565B` | Subida o acierto / bajada o fallo |

## Tipografía

Archivo (Google Fonts, eje de anchura 62–125). Titulares con `font-stretch` 112–118 %, peso 750–800, tracking −0.02/−0.03em. Cifras tabulares en toda la app. El separador decimal es la coma y el de miles, el punto (formato español).

## Componentes

- **Aviso fijo:** barra dorada `position: fixed` arriba del todo, siempre visible.
- **Duelo:** barras horizontales pareadas Bot/Moneda en una pista común, con la cifra al final; en móvil, la etiqueta va encima y la columna de la cifra tiene ancho fijo.
- **Tabla:** solo filetes horizontales; números alineados a la derecha; la mejor celda o fila en oro; en móvil se desliza en horizontal.
- **Tarjeta de fallo:** radio 14px, borde de 1px, sin sombra; chip con lo que dijo la IA y el movimiento real grande en verde o rojo.
- **Velas + código de barras:** velas arriba y una raya verde o roja por día debajo (acierto o fallo); sin fines de semana ni festivos.
- **Gráficas Plotly:** fondo transparente, rejilla `line`, fechas en español, sin barra de herramientas.

## Reglas

- Sin animaciones en las barras de datos: una captura o un móvil lento nunca deben enseñar un valor falso.
- Ninguna cifra escrita a mano: todo se lee de `resultados/` y `data/`.
