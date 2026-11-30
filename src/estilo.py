"""Identidad visual "plano técnico": estilos y componentes de presentación.

Responsables: Equipo 4 (UI). Este módulo solo se ocupa de cómo se ve: no calcula
métricas ni llama al motor. La interfaz le entrega datos ya calculados.

Idea de diseño
    La aplicación se ve como una hoja de dibujo técnico: marco, cuadrícula fina,
    cajetín con los datos de la corrida y cotas para las cifras. Cada estación
    se dibuja como un esquema del sistema real (llegada, cola con sus celdas,
    servidores), de modo que el dibujo muestra la topología y no es decoración.

Cómo se usa desde app.py
    from src.estilo import aplicar_estilo, cabecera, cajetin, estacion, estilo_figura
    aplicar_estilo()      # una vez, justo después de st.set_page_config
    cabecera()            # encabezado de la hoja
    cajetin([("Simulación", "banco_1"), ("Duración total", "480 min")])
    cotas([("Tiempo en el sistema", "6.90", "min"), ...])
    estacion(1, "triaje", datos)     # datos = metricas["por_estacion"]["triaje"]
    estilo_figura(fig)               # antes de st.plotly_chart; no cambia títulos ni datos

Qué entrega cada equipo a esta capa
    - Métricas (Equipo 3): el diccionario de métricas del contrato (docs/contratos.md).
    - Engine (Equipo 1): el resultado, para el cajetín (simulacion_id, duración total).
    - Topologías (Equipo 2): la configuración, si se quiere mostrar semilla o método.

Las fuentes (Barlow) se cargan desde Google Fonts; sin conexión se usan fuentes
del sistema parecidas y la interfaz sigue siendo legible.
"""
import html
import math

import streamlit as st

FONDO = "#F4F7F9"
LINEA = "#1B2A38"
CIAN = "#0B6E85"
AMARILLO = "#B45F06"
REVISION = "#C0392B"
SECUENCIA = [CIAN, AMARILLO, LINEA, REVISION]

CONDENSADA = "'Barlow Condensed','Arial Narrow',sans-serif"
TEXTO = "'Barlow','Helvetica Neue',Arial,sans-serif"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=Barlow+Condensed:wght@500;600&display=swap');
:root{--fondo:#F4F7F9;--panel:rgba(255,255,255,.85);--linea:#1B2A38;--linea-suave:rgba(27,42,56,.38);
--cian:#0B6E85;--amarillo:#B45F06;--revision:#C0392B;
--cond:'Barlow Condensed','Arial Narrow',sans-serif;--texto:'Barlow','Helvetica Neue',Arial,sans-serif}

.stApp{background-color:var(--fondo);color:#1B2A38;font-family:var(--texto);counter-reset:seccion;
background-image:linear-gradient(rgba(27,42,56,.09) 1px,transparent 1px),
linear-gradient(90deg,rgba(27,42,56,.09) 1px,transparent 1px),
linear-gradient(rgba(27,42,56,.035) 1px,transparent 1px),
linear-gradient(90deg,rgba(27,42,56,.035) 1px,transparent 1px);
background-size:120px 120px,120px 120px,24px 24px,24px 24px}
.stApp::before{content:"";position:fixed;inset:10px;border:1px solid var(--linea-suave);
pointer-events:none;z-index:999}
[data-testid="stHeader"]{background:transparent}
[data-testid="stAppDeployButton"]{display:none}
html{font-size:112%}
.block-container{padding-top:2.6rem;max-width:1180px}
.stApp p,.stApp li,.stApp label,[data-testid="stWidgetLabel"] p,[data-testid="stCaptionContainer"]{
font-family:var(--texto)}
[data-testid="stWidgetLabel"] p{font-family:var(--cond);font-weight:500;text-transform:uppercase;
letter-spacing:.09em;font-size:1rem;color:var(--linea)}

h1,h2,h3{font-family:var(--cond)!important;font-weight:600!important;text-transform:uppercase;
letter-spacing:.07em;color:#0E1A24}
h3{font-size:1.35rem!important;border-bottom:1px solid var(--linea-suave);padding-bottom:.35rem!important;
margin-top:1.6rem;display:flex;align-items:baseline;gap:.8rem}
h3::before{counter-increment:seccion;content:counter(seccion,decimal-leading-zero);
color:var(--cian);font-weight:500;font-size:1rem}

[role="tablist"]{gap:1.6rem;border-bottom:1px solid var(--linea-suave)}
[data-testid="stTab"]{background:transparent;border:none;border-bottom:3px solid transparent;
padding:.3rem 0 .5rem;height:auto;color:var(--linea);opacity:.75}
[data-testid="stTab"] p{font-family:var(--cond);font-weight:600;text-transform:uppercase;
letter-spacing:.12em;font-size:1.05rem;color:inherit;margin:0}
[data-testid="stTab"][aria-selected="true"]{color:var(--cian);border-bottom-color:var(--cian);opacity:1}
.react-aria-SelectionIndicator{display:none!important}

[data-testid="stTextInputRootElement"],[data-testid="stNumberInputContainer"],
[data-testid="stSelectbox"] div[role="group"]{border:1px solid var(--linea-suave)!important;
border-radius:0!important;background:rgba(255,255,255,.7)!important}
[data-testid="stTextInputRootElement"]:focus-within,[data-testid="stNumberInputContainer"]:focus-within,
[data-testid="stSelectbox"] div[role="group"]:focus-within{border-color:var(--cian)!important;
box-shadow:0 0 0 1px var(--cian)!important}
input{font-family:var(--texto)!important;color:#0E1A24!important}

[data-testid="stBaseButton-secondary"],[data-testid="stBaseButton-primary"]{background:transparent;
color:var(--cian);border:1px solid var(--cian);border-radius:0;font-family:var(--cond);
font-weight:600;text-transform:uppercase;letter-spacing:.14em;padding:.35rem 1.3rem}
[data-testid="stBaseButton-secondary"]:hover,[data-testid="stBaseButton-primary"]:hover{
background:var(--cian);color:var(--fondo);border-color:var(--cian)}

[data-testid="stPlotlyChart"]{border:1px solid var(--linea-suave);background:var(--panel);
margin-bottom:1.2rem}
[data-testid="stAlert"]{border-radius:0}
[data-testid="stMetricLabel"] p{font-family:var(--cond);font-weight:500;text-transform:uppercase;
letter-spacing:.1em;font-size:.95rem;white-space:normal}
[data-testid="stMetricLabel"] div{overflow:visible;white-space:normal}
[data-testid="stMetricValue"]{font-family:var(--cond);font-weight:500;color:#0E1A24;
font-size:clamp(1.6rem,3vw,2.8rem)}
[data-testid="stMetricValue"] div{overflow:visible;text-overflow:clip}
[data-testid="stColumn"] [data-testid="stColumn"] [data-testid="stMetricValue"]{font-size:1.6rem}
[data-testid="stColumn"] [data-testid="stColumn"] [data-testid="stMetricLabel"] p{font-size:.8rem;
letter-spacing:.05em;white-space:nowrap}

.cab{display:flex;align-items:center;gap:1.1rem;padding-bottom:.95rem;border-bottom:3px double var(--linea);
margin-bottom:1.3rem}
.cab svg{flex:none}
.cab .kicker{font-family:var(--cond);font-weight:500;letter-spacing:.22em;font-size:.98rem;
text-transform:uppercase;color:var(--cian)}
.cab h1{font-size:clamp(1.7rem,3.6vw,2.4rem);line-height:1;margin:.1rem 0 0!important;padding:0!important}

.nota{display:inline-block;border:1px solid var(--amarillo);color:var(--amarillo);padding:.12rem .7rem;
font-family:var(--cond);font-weight:600;letter-spacing:.14em;text-transform:uppercase;font-size:.98rem;
margin:.2rem 0 1rem}

.caj{display:grid;grid-template-columns:minmax(0,2fr) repeat(3,minmax(0,1fr));border:1px solid var(--linea);background:var(--panel);
margin-bottom:1.4rem}
.caj div{padding:.5rem .9rem;border-left:1px solid var(--linea-suave)}
.caj div:first-child{border-left:none}
.caj small{display:block;font-family:var(--cond);font-size:.95rem;letter-spacing:.14em;
text-transform:uppercase;color:var(--linea);opacity:.8}
.caj b{font-family:var(--cond);font-weight:500;font-size:1.25rem;color:#0E1A24;letter-spacing:.03em;
overflow-wrap:anywhere}
.caj small{overflow-wrap:anywhere}

.cotas{display:grid;grid-template-columns:repeat(3,1fr);gap:2.2rem;margin:0 0 1.8rem}
.cota{padding-bottom:1rem;
background:linear-gradient(var(--linea),var(--linea)) left bottom/100% 1px no-repeat,
linear-gradient(var(--linea),var(--linea)) left bottom/1px 12px no-repeat,
linear-gradient(var(--linea),var(--linea)) right bottom/1px 12px no-repeat}
.cota small{display:block;font-family:var(--cond);font-size:.98rem;letter-spacing:.14em;
text-transform:uppercase;color:var(--linea);opacity:.85}
.cota b{font-family:var(--cond);font-weight:500;font-size:clamp(2.4rem,5vw,3.8rem);color:#0E1A24;line-height:1.05}
.cota i{font-style:normal;font-family:var(--cond);font-size:1.1rem;color:var(--cian);margin-left:.4rem;
letter-spacing:.06em}

.est{border:1px solid var(--linea-suave);background:var(--panel);margin-bottom:1.5rem}
.est-cab{display:flex;align-items:baseline;gap:.9rem;padding:.55rem .95rem;
border-bottom:1px solid var(--linea-suave);font-family:var(--cond);text-transform:uppercase;letter-spacing:.1em}
.est-cab .n{color:var(--cian);font-weight:500}
.est-cab .nom{font-weight:600;font-size:1.25rem;color:#0E1A24}
.est-cab .meta{margin-left:auto;font-size:1rem;color:var(--linea);opacity:.8}
.est-cuerpo{display:grid;grid-template-columns:1.55fr 1fr}
.esq{padding:.9rem .6rem .6rem .9rem}
.esq svg{width:100%;max-width:560px;height:auto;max-height:290px}
.esq text{font-family:var(--cond);fill:var(--linea);font-size:14px;letter-spacing:.06em}
.esq .fuerte{font-size:16px;font-weight:600;fill:#0E1A24}
.esq .l{stroke:var(--linea);fill:none;stroke-width:1.2}
.esq .celda{fill:none;stroke:var(--linea);stroke-opacity:.35;stroke-width:1}
.esq .llena{fill:var(--cian);fill-opacity:.9;stroke:var(--linea);stroke-opacity:1}
.esq .larga{fill:var(--amarillo);stroke:var(--linea);stroke-opacity:1}
.esq .pista{fill:none;stroke:var(--linea);stroke-opacity:.25;stroke-width:5}
.esq .punta{fill:var(--linea)}
.tabla{width:100%;border-collapse:collapse;border-left:1px solid var(--linea-suave)}
.tabla td,.tabla th{padding:.55rem .9rem;border-bottom:1px solid var(--linea-suave);text-align:left;font-weight:400}
.tabla tr:last-child td,.tabla tr:last-child th{border-bottom:none}
.tabla th{font-family:var(--cond);font-size:.98rem;letter-spacing:.12em;text-transform:uppercase;
color:var(--linea);opacity:.85;width:48%}
.tabla td.v{font-family:var(--cond);font-weight:500;font-size:1.7rem;color:#0E1A24;text-align:right;
white-space:nowrap}
.tabla td.u{font-family:var(--cond);font-size:1rem;letter-spacing:.08em;color:var(--cian);width:22%}

@media (max-width:820px){
.caj{grid-template-columns:repeat(2,1fr)}
.cotas{grid-template-columns:1fr;gap:1.2rem}
.est-cuerpo{grid-template-columns:1fr}
.tabla{border-left:none;border-top:1px solid var(--linea-suave)}}
"""


def aplicar_estilo() -> None:
    """Inyecta las fuentes y los estilos. Llamar una vez, tras st.set_page_config."""
    st.markdown("<style>" + CSS + "</style>", unsafe_allow_html=True)


def _e(valor) -> str:
    """Escapa texto para HTML (los nombres de estaciones los escribe el usuario)."""
    return html.escape(str(valor))


def cabecera() -> None:
    """Encabezado de la hoja, con una marca que dibuja una cola y su servidor."""
    marca = (
        "<svg width='64' height='40' viewBox='0 0 64 40' fill='none' stroke='#1B2A38' "
        "stroke-width='1.4' aria-hidden='true'>"
        "<rect x='1' y='13' width='11' height='14' fill='#0B6E85' fill-opacity='.9'/>"
        "<rect x='15' y='13' width='11' height='14' fill='#0B6E85' fill-opacity='.9'/>"
        "<rect x='29' y='13' width='11' height='14'/>"
        "<path d='M41 20h8'/><circle cx='56' cy='20' r='7'/><path d='M51 20l-3-3m3 3l-3 3'/></svg>"
    )
    st.markdown(
        f"<div class='cab'>{marca}<div><div class='kicker'>Simulación de eventos discretos</div>"
        "<h1>Simulador de sistemas de colas</h1></div></div>",
        unsafe_allow_html=True,
    )


def nota(texto: str) -> None:
    """Etiqueta con borde amarillo para avisos breves (por ejemplo, "datos de ejemplo")."""
    st.markdown(f"<span class='nota'>Nota · {_e(texto)}</span>", unsafe_allow_html=True)


def cajetin(campos: list[tuple[str, str]]) -> None:
    """Cajetín de la corrida: lista de (etiqueta, valor), como el de un plano."""
    celdas = "".join(f"<div><small>{_e(e)}</small><b>{_e(v)}</b></div>" for e, v in campos)
    st.markdown(f"<div class='caj'>{celdas}</div>", unsafe_allow_html=True)


def cotas(lecturas: list[tuple[str, str, str]]) -> None:
    """Cifras del sistema como cotas: lista de (etiqueta, valor, unidad)."""
    celdas = "".join(
        f"<div class='cota'><small>{_e(e)}</small><b>{_e(v)}</b><i>{_e(u)}</i></div>"
        for e, v, u in lecturas
    )
    st.markdown(f"<div class='cotas'>{celdas}</div>", unsafe_allow_html=True)


def _color_utilizacion(utilizacion: float) -> str:
    """Cian si hay holgura, amarillo si se acerca al límite, rojo de revisión si satura."""
    if utilizacion >= 0.9:
        return REVISION
    if utilizacion >= 0.7:
        return AMARILLO
    return CIAN


def _flecha(x: float, y: float) -> str:
    """Punta de flecha hacia la derecha, con su punta en (x, y)."""
    return f"<polygon class='punta' points='{x},{y} {x - 6},{y - 3.5} {x - 6},{y + 3.5}'/>"


def _esquema(datos: dict, max_celdas: int = 12) -> str:
    """Dibuja la estación: llegadas -> colas (celdas) -> servidores (anillos de utilización)."""
    colas = list(datos["por_cola"].items())
    servidores = list(datos["por_servidor"].items())
    capacidad = max(4, min(max_celdas, max((int(c["longitud_maxima"]) for _, c in colas), default=0)))
    paso, celda, x0 = 25, 20, 42
    x_fin = x0 + capacidad * paso
    mas_larga = datos.get("cola_mas_larga") if len(colas) > 1 else None
    x_bus = x_fin + (80 if mas_larga else 24)
    x_srv = x_bus + 46
    alto_carril, alto_srv = 44, 66
    alto = max(len(colas) * alto_carril, len(servidores) * alto_srv) + 26
    ancho = x_srv + 66
    y_carril = [(alto - len(colas) * alto_carril) / 2 + alto_carril * (i + 0.5) for i in range(len(colas))]
    y_srv = [(alto - len(servidores) * alto_srv) / 2 + alto_srv * (j + 0.5) for j in range(len(servidores))]

    partes = []
    for (nombre, cola), yc in zip(colas, y_carril):
        largo = int(cola["longitud_maxima"])
        clase = "larga" if nombre == mas_larga else "llena"
        partes.append(f"<line class='l' x1='4' y1='{yc}' x2='{x0 - 6}' y2='{yc}'/>{_flecha(x0 - 6, yc)}")
        etiqueta = f"{nombre} · máx {largo}" + (" ◄ mayor" if nombre == mas_larga else "")
        partes.append(f"<text x='{x0}' y='{yc - 14}'>{_e(etiqueta)}</text>")
        for k in range(capacidad):
            estilo = clase if k < largo else "celda"
            partes.append(f"<rect class='{estilo}' x='{x0 + k * paso}' y='{yc - 8}' width='{celda}' height='16'/>")
        if largo > capacidad:
            partes.append(f"<text class='fuerte' x='{x_fin + 2}' y='{yc + 4}'>+{largo - capacidad}</text>")
        partes.append(f"<line class='l' x1='{x_fin + 12}' y1='{yc}' x2='{x_bus}' y2='{yc}'/>")
    ys = y_carril + y_srv
    partes.append(f"<line class='l' x1='{x_bus}' y1='{min(ys)}' x2='{x_bus}' y2='{max(ys)}'/>")

    radio = 16
    circunferencia = 2 * math.pi * radio
    for (nombre, srv), yc in zip(servidores, y_srv):
        u = max(0.0, min(1.0, float(srv["utilizacion"])))
        color = _color_utilizacion(u)
        partes.append(f"<line class='l' x1='{x_bus}' y1='{yc}' x2='{x_srv - radio - 3}' y2='{yc}'/>")
        partes.append(f"<circle class='pista' cx='{x_srv}' cy='{yc}' r='{radio}'/>")
        partes.append(
            f"<circle cx='{x_srv}' cy='{yc}' r='{radio}' fill='none' stroke='{color}' stroke-width='5' "
            f"stroke-dasharray='{circunferencia * u:.2f} {circunferencia:.2f}' "
            f"transform='rotate(-90 {x_srv} {yc})'/>"
        )
        partes.append(f"<text class='fuerte' x='{x_srv}' y='{yc + 4}' text-anchor='middle'>"
                      f"{_e(nombre.replace('servidor_', 'S'))}</text>")
        partes.append(f"<text x='{x_srv + radio + 8}' y='{yc + 4}'>{u * 100:.0f}%</text>")
    return (f"<svg viewBox='0 0 {ancho} {alto}' role='img' aria-label='Esquema de la estación'>"
            + "".join(partes) + "</svg>")


CLAVES_ESTACION = (
    "tiempo_promedio_espera_cola", "tiempo_promedio_atencion",
    "longitud_promedio_cola", "longitud_maxima_cola", "por_cola", "por_servidor",
)


def estacion_dibujable(datos) -> bool:
    """True si ``datos`` trae todo lo que necesita la ficha de estación.

    La interfaz la usa para no dibujar fichas con métricas incompletas
    (por ejemplo, si calcular_metricas cambia o falla): en ese caso solo se
    muestran la tabla y las gráficas de siempre.
    """
    return (
        isinstance(datos, dict)
        and all(clave in datos for clave in CLAVES_ESTACION)
        and bool(datos["por_cola"]) and bool(datos["por_servidor"])
    )


def estacion(numero: int, estacion_id: str, datos: dict) -> None:
    """Ficha de una estación. ``datos`` es metricas["por_estacion"][estacion_id]."""
    def fila(etiqueta, valor, unidad):
        return f"<tr><th>{_e(etiqueta)}</th><td class='v'>{_e(valor)}</td><td class='u'>{_e(unidad)}</td></tr>"

    tabla = (
        fila("Espera promedio", f"{datos['tiempo_promedio_espera_cola']:.2f}", "min")
        + fila("Atención promedio", f"{datos['tiempo_promedio_atencion']:.2f}", "min")
        + fila("Cola promedio", f"{datos['longitud_promedio_cola']:.2f}", "clientes")
        + fila("Cola máxima", f"{datos['longitud_maxima_cola']}", "clientes")
    )
    n_srv, n_col = len(datos["por_servidor"]), len(datos["por_cola"])
    meta = f"{n_srv} servidor{'es' if n_srv != 1 else ''} · {n_col} cola{'s' if n_col != 1 else ''}"
    st.markdown(
        f"<section class='est'><div class='est-cab'><span class='n'>E{numero}</span>"
        f"<span class='nom'>{_e(estacion_id)}</span><span class='meta'>{meta}</span></div>"
        f"<div class='est-cuerpo'><div class='esq'>{_esquema(datos)}</div>"
        f"<table class='tabla'>{tabla}</table></div></section>",
        unsafe_allow_html=True,
    )


def estilo_figura(figura):
    """Aplica la tipografía, el fondo y las líneas finas del tema a una figura de Plotly.

    No cambia los datos, el texto del título ni los colores o bordes de las
    barras: eso lo decide quien crea la gráfica (por ejemplo, el borde y la
    estrella con que se resalta la cola más larga). Devuelve la misma figura.
    """
    figura.update_layout(
        title_font=dict(family=CONDENSADA, size=19, color="#0E1A24"), title_x=0.02,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=CONDENSADA, color=LINEA, size=15),
        margin=dict(t=60, l=64, r=20, b=64), legend_title_text="", bargap=0.35,
    )
    figura.update_xaxes(showgrid=False, linecolor=LINEA, linewidth=1, ticks="outside", tickcolor=LINEA)
    figura.update_yaxes(gridcolor="rgba(27,42,56,.18)", griddash="dot", linecolor=LINEA,
                        linewidth=1, zeroline=False)
    return figura
