# Simulación de sistemas de colas

Proyecto final de Simulación (Universidad de Cartagena, 2026-02). Aplicación que
permite configurar y resolver problemas de teoría de colas mediante **simulación
de eventos discretos** con SimPy: llegadas de Poisson, atención exponencial o
uniforme y distintas configuraciones de estaciones, servidores y colas. Los
resultados se ven en una interfaz web hecha con Streamlit.

![Resultados de una simulación del Método 2 con clientes preferenciales](docs/img/app_resultados.png)

## Qué simula

- **Método 1 (paralelo):** el cliente va directo a un objetivo final (una estación).
- **Método 2 (secuencial):** el cliente pasa primero por un triaje inicial y
  luego por un objetivo específico (varias estaciones en serie o con rutas
  probabilísticas).

En cada método hay **4 variantes**:

| Variante | Cómo se organiza la estación |
|---|---|
| Cola única, múltiples servidores | Todos los servidores atienden de una misma fila (FIFO) |
| Colas múltiples, múltiples servidores | Una fila por servidor; el cliente elige fila por `round_robin`, `mas_corta` o `aleatoria` |
| Colas múltiples con clientes preferenciales | Fila 1 para preferenciales y fila 2 para normales, con prioridad no expropiativa |
| Colas múltiples, servidor único | Varias filas y un solo servidor, que atiende al cliente que lleva más tiempo esperando |

**Métricas que calcula:** tiempo promedio en el sistema, clientes promedio en el
sistema, clientes atendidos y, por estación, tiempo promedio de espera y de
atención, longitud promedio y máxima de la cola, cuál es la cola más larga, y la
utilización y el tiempo ocioso de cada servidor.

## Instalación y uso

Requiere Python 3.11 o superior.

```bash
git clone https://github.com/SIMULACIONUdeC2026-02/SIMULACION_TRABAJOFINAL.git
cd SIMULACION_TRABAJOFINAL

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Interfaz web

```bash
python -m streamlit run src/app.py   # siempre desde la raíz del repo
```

1. En **Configuración**, elige un **Escenario** de ejemplo (los 8 de
   `examples/configs_ejemplo/`) o deja **Personalizado** y llena el formulario.

   ![Selector de escenarios](docs/img/app_configuracion.png)

2. Pulsa **Simular**.

   ![Simulación lista](docs/img/app_simular.png)

3. Abre **Resultados**: datos de la corrida, métricas del sistema, resumen por
   estación, comparación de colas, utilización por servidor y el esquema de cada
   estación (llegadas → colas → servidores).

   El esquema dibuja la topología real de cada estación: las celdas llenas son
   la longitud máxima que alcanzó cada cola (en amarillo, la más larga) y el
   anillo de cada servidor es su utilización.

   ![Esquema de cada estación](docs/img/app_esquema.png)

**Generar JSON** muestra la configuración que se va a simular y la valida sin
ejecutarla.

### Desde la terminal

```bash
python -m examples.ejecutar_engine --lista   # lista los 8 ejemplos
python -m examples.ejecutar_engine 07        # simula el ejemplo 07 e imprime el resultado (JSON)
```

### Desde Python

```python
from src.engine import simular
from src.topologias import construir_config

config = construir_config("paralelo", "cola_unica_multiples_servidores", lambda_por_hora=40)
salida = simular(config)                       # {"resultado": {...}}
metricas = salida["resultado"]["metricas"]
print(metricas["sistema_completo"]["tiempo_promedio_en_sistema"])
```

### Pruebas

```bash
python -m pytest
```

GitHub Actions corre la suite completa (más de 500 tests) en cada Pull Request y
en cada cambio a `main`.

![Resultado de las pruebas](docs/img/tests.png)

## Cómo funciona

```
configuración (JSON)                 contrato de entrada · docs/contratos.md §1
   │  validar_config        src/config.py
   ▼
ejecutar_simulacion         src/engine.py      SimPy: llegadas, colas, servidores
   │  eventos_clientes      (una "parada" por estación visitada)
   ▼
calcular_metricas           src/metrics.py     sistema completo y por estación
   │
   ▼
validar_resultado           src/contrato_salida.py   contrato de salida · docs/contratos.md §2
   │
   ▼
{"resultado": {...}}  ──►  interfaz Streamlit  src/app.py + src/estilo.py
```

`simular(config)` (en `src/engine.py`) hace todo el recorrido: valida, simula,
calcula las métricas y valida la salida. Es la única función que llama la
interfaz.

Los equipos trabajaron en paralelo gracias a dos **contratos de datos**
(`docs/contratos.md`): el de **entrada** (cómo se describe un sistema de colas)
y el de **salida** (qué devuelve una simulación). Cada equipo pudo avanzar con
datos de ejemplo que cumplen el contrato, sin esperar a los demás.

**Supuestos principales:**

- Las llegadas se detienen en `duracion_minutos`; los clientes que ya estaban en
  el sistema terminan de atenderse. La duración total es el máximo entre el
  cierre y la última salida.
- Tiempo ocioso de un servidor = T − Σ(fin − inicio de cada servicio);
  utilización = tiempo ocupado / T.
- Las longitudes de cola son promedios en el tiempo, (1/T)·∫ Lq(t) dt.
- Cola más larga = la de mayor longitud promedio (en empate, la de menor número).

Las definiciones completas están en `docs/metricas.md`.

## Validación

El motor y las métricas se compararon con resultados teóricos de teoría de
colas. Las corridas de validación usan 200 000 minutos y varias semillas.
Todos los casos quedan dentro de una tolerancia de ±5 %, y la mayoría por
debajo del 1 %.

![Diferencia entre la simulación y la teoría en cada caso](docs/img/validacion.png)

| Caso | Teórico | Simulado | Diferencia | Dónde |
|---|---|---|---|---|
| Ejercicio 5.12, estación 1 (M/M/1, media 2 min, λ = 20/h) | Lq = 4/3 | 1.343 | < 1 % | `tests/test_engine.py` |
| Ejercicio 5.12, estación 2 (M/G/1, uniforme [1, 2]) | Lq = 7/27 | 0.260 | < 1 % | `tests/test_engine.py` |
| Ejercicio 5.13 (M/G/3, uniforme [0, 1], λ = 40/h) | W = 0.5006 min, L = 0.3337 | W ≈ 0.500, L ≈ 0.333 | < 1 % | `tests/test_ejercicio_5_13.py` |
| M/M/3, ρ = 0.8 | Lq y L (Erlang C) | — | Lq −3.2 %, L −1.6 % | revisión del PR #46 |
| Prioridad no expropiativa M/M/3 (Cobham), 20 % preferenciales | Wq₁ = 1.03, Wq₂ = 5.14 min | 1.03 y 5.18 min | < 1 % | revisión del PR #40 |
| Colas múltiples `aleatoria` (3 × M/M/1) y `round_robin` (E₃/M/1) | Wq = 12.50 y 7.81 min | 12.25 y 7.71 min | < 2 % | revisión del PR #39 |

Además, se comprobó que:

- los 8 ejemplos cumplen el contrato de salida completo, con métricas;
- los resultados de `examples/resultados_ejemplo/` coinciden con los cálculos
  hechos a mano;
- en todas las corridas se cumple la ley de Little en cola (Lq = λ·Wq) y la cola
  de cada estación es la suma de sus filas.

## Estructura

```
.
├── .github/
│   ├── workflows/            # tests en cada PR, formato de commits, panel de estado
│   ├── ISSUE_TEMPLATE/       # plantilla de tareas
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── CODEOWNERS            # revisión cruzada automática
├── .streamlit/
│   └── config.toml           # paleta de colores de la interfaz
├── docs/
│   ├── contratos.md          # contratos de entrada y de salida (LEER PRIMERO)
│   ├── metricas.md           # definiciones y supuestos de las métricas
│   └── img/                  # capturas y gráficas de este README
├── examples/
│   ├── configs_ejemplo/      # los 8 escenarios (2 métodos × 4 variantes)
│   ├── resultados_ejemplo/   # resultados calculados a mano para pruebas
│   └── ejecutar_engine.py    # correr un escenario desde la terminal
├── scripts/estado/           # panel de estado del proyecto (GitHub Pages)
├── src/
│   ├── config.py             # contrato de entrada y validar_config
│   ├── contrato_salida.py    # contrato de salida y validar_resultado
│   ├── engine.py             # motor SimPy y simular(config)
│   ├── metrics.py            # calcular_metricas
│   ├── topologias.py         # construir_config para las 8 variantes
│   ├── app.py                # interfaz Streamlit
│   └── estilo.py             # identidad visual "plano técnico"
└── tests/                    # pruebas de cada módulo y validación teórica
```

## Equipos

14 estudiantes organizados en 4 equipos. Cada equipo es dueño de sus archivos y
otro equipo revisa sus Pull Requests.

| Equipo | Responsabilidad | Archivos | Lo revisa |
|---|---|---|---|
| 1 · Engine | Motor de simulación en SimPy | `src/engine.py` | Topologías |
| 2 · Topologías | Contratos de datos y las 8 variantes | `src/config.py`, `src/contrato_salida.py`, `src/topologias.py` | Engine |
| 3 · Métricas | Cálculo de indicadores | `src/metrics.py` | UI |
| 4 · UI | Interfaz y visualizaciones | `src/app.py`, `src/estilo.py` | Métricas |

### Integrantes y aportes

<!-- [COMPLETAR] Revisar nombres completos y la correspondencia usuario ↔ persona. -->

**Engine**

| Integrante | GitHub | Aportes principales |
|---|---|---|
| Cristóbal Padilla Ruiz (líder) | @Cristobal1234 | Primera versión del motor (cola única) |
| Vladimir Precia [CONFIRMAR] | @VladDracula2312 | Método secuencial, colas múltiples, clientes preferenciales y `simular(config)` (#30, #32, #39, #40, #43) |
| Samir Otero | @coleto12 [CONFIRMAR] | Validación contra el ejercicio 5.13 (#49) |

**Topologías**

| Integrante | GitHub | Aportes principales |
|---|---|---|
| Cristina Orozco (líder y gestión del proyecto) | @Crisiszzz07 | Contratos de entrada y salida, `validar_config` y `validar_resultado`, tabla de despacho de variantes, variante 03, integración del estilo visual, tests en CI y revisión de PRs |
| Valeria [CONFIRMAR] | @7Val07 | Variantes secuenciales 05 y 06 (#50) |
| Edwin Cañas [CONFIRMAR] | @Wittiry443 | Variantes secuenciales 07 y 08 (#52) |
| Pedro Eli Olarte | @pdEliOlarte | Ejemplos del Método 1 y variantes paralelas 02 y 04 [CONFIRMAR cuando entren] |

**Métricas**

| Integrante | GitHub | Aportes principales |
|---|---|---|
| Adrián Angulo (líder) | @Adrianco205 | Longitud de colas y cola más larga (#16), documentación de métricas, resultados de ejemplo |
| Samuel Molina Romero | @TheOnemoxh | Métricas del sistema completo y `calcular_metricas` (#17, #46) |
| Carroco [CONFIRMAR] | @carrodrigueco | Utilización y tiempo ocioso por servidor (#15, #36) |

**UI**

| Integrante | GitHub | Aportes principales |
|---|---|---|
| Gabriel Lombana (líder) | @GabrielLombana1 | Formulario de configuración, selector de escenarios y pruebas de la interfaz con los 8 escenarios (#42, #47) |
| Diego Moreno Vergara | @dieg0move03 | Gráfica de comparación de colas (#21, #38) |
| Esteban Ávila | @Esteban-Avila | Tabla resumen por estación (#20, #41) |
| Camilo [CONFIRMAR] | @KmiloDLP | Vista de utilización por servidor (#22, #42) |

## Cómo trabajamos

**Nadie hace push directo a `main`.** Todo cambio entra por Pull Request.

1. Toma un Issue del tablero y muévelo a "En progreso".
2. Crea tu rama desde `main` actualizada: `feature/<equipo>-<tarea>`, por
   ejemplo `feature/engine-generador-llegadas`.
3. Haz commits pequeños y frecuentes con prefijo:
   - `feat:` funcionalidad nueva
   - `fix:` corrección de un error
   - `docs:` documentación

   Opcional: alcance entre paréntesis, p. ej. `feat(engine): agrega generador de llegadas`.
   Un workflow avisa en el PR si algún commit no sigue el formato (no bloquea el merge).
4. Abre el Pull Request con la plantilla y escribe `Closes #N` con el número del
   Issue.
5. Antes de pedir revisión, el check **Tests** del PR debe estar en verde.
6. Necesitas al menos 1 aprobación. Nadie aprueba su propio PR.
7. Cuando se fusiona, el Issue pasa a "Hecho".

### Tablero

| Columna | Significado |
|---|---|
| Backlog | Identificada, aún sin priorizar |
| Por hacer | Priorizada para este sprint |
| En progreso | Alguien trabaja en ella |
| En revisión (PR) | Hay un PR esperando aprobación |
| Hecho | Fusionada en `main` |

### Convenciones de código

- Nombres en español, coherentes con el dominio (`cliente`, `estacion`,
  `servidor`).
- `snake_case` para funciones y variables, `PascalCase` para clases.
- Imports siempre desde la raíz del paquete: `from src.config import validar_config`.
- Toda función lleva docstring que diga qué recibe y qué devuelve.
- Si un cambio modifica un contrato de datos, se actualiza `docs/contratos.md`
  en el mismo PR y se avisa a los equipos afectados.
