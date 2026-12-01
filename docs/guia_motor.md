# Guía del motor de simulación

Responsable: Equipo 1 (Engine). Archivo: `src/engine.py`.

Esta guía explica **cómo funciona el motor** con el lenguaje de la clase de
Simulación. Sirve para la sustentación y para quien quiera modificarlo. El
formato exacto de la entrada y la salida está en `docs/contratos.md`, y las
fórmulas de las métricas en `docs/metricas.md`.

## 1. Qué es y qué no es

El motor es un **simulador de eventos discretos** hecho con
[SimPy](https://simpy.readthedocs.io/). Recibe la descripción de un sistema de
colas (la configuración) y produce **la historia de cada cliente**: cuándo
llegó, en qué estaciones esperó, cuándo lo atendieron, qué servidor y qué cola
le tocaron y cuándo salió.

El motor **no calcula métricas**: eso lo hace `calcular_metricas`
(`src/metrics.py`) a partir de esa historia. Separarlo así permitió que
Engine y Métricas trabajaran al mismo tiempo, cada uno contra el contrato de
salida.

## 2. Las dos funciones públicas

| Función | Qué hace | Quién la usa |
|---|---|---|
| `ejecutar_simulacion(config)` | Simula y devuelve los datos crudos: `simulacion_id`, `duracion_total_minutos` y `eventos_clientes` | Tests del motor, `simular` |
| `simular(config)` | Recorrido completo: valida la configuración → simula → calcula las métricas → valida el resultado. Devuelve `{"resultado": {...}}` | La interfaz (botón **Simular**) y la terminal |

```
simular(config)
 ├─ validar_config(config)            → ValueError si la configuración es inválida
 ├─ ejecutar_simulacion(config)       → eventos de cada cliente
 ├─ calcular_metricas(eventos, ...)   → bloque "metricas"
 ├─ validar_resultado(resultado, ...) → RuntimeError si la salida no cumple el contrato
 └─ {"resultado": resultado}
```

Un `RuntimeError` en el último paso indicaría un error del propio motor, no
de quien escribió la configuración: el motor nunca entrega una salida que no
cumpla el contrato.

## 3. Conceptos de la clase y dónde están en el código

| Concepto | En el motor |
|---|---|
| **Reloj de simulación** | `entorno = simpy.Environment()`. `entorno.now` es el tiempo actual, en minutos. El reloj salta de evento en evento; no avanza de a un minuto. |
| **Llegadas de Poisson** | `generar_llegadas()`. Los tiempos entre llegadas son exponenciales con tasa λ = `lambda_por_hora / 60` por minuto (`azar.expovariate(tasa)`). Llegadas de Poisson ⇔ tiempos entre llegadas exponenciales. |
| **Tiempo de servicio** | `_generar_servicio()`. Exponencial con la media del servidor (`expovariate(1 / media)`) o uniforme entre `min` y `max` (`uniform(min, max)`). Cada servidor tiene su propia distribución. |
| **Servidores** | Recursos de SimPy (`Resource`, `PriorityResource`) o un `Store` con los números de los servidores libres. |
| **Entidad (cliente)** | Un diccionario por cliente y un proceso `proceso_cliente()` que lo lleva de estación en estación. |
| **Eventos** | Llegada, inicio de servicio y fin de servicio. Cada parada registra sus tres instantes: `tiempo_inicio_espera` (llega a la estación), `tiempo_inicio_servicio` y `tiempo_fin_servicio`. |
| **Números aleatorios** | Un solo generador, `random.Random(semilla)`. La **misma semilla produce exactamente la misma corrida**, sin depender de otras partes del programa. |

## 4. Recorrido de un cliente

1. `generar_llegadas()` sortea cuánto falta para la próxima llegada y avanza
   el reloj hasta ese instante.
2. Crea el cliente: número, si es preferencial (se sortea con la
   `proporcion` configurada), hora de entrada y lista de paradas vacía.
3. Lanza su proceso `proceso_cliente()`, que empieza en la
   `estacion_entrada` (o en la primera estación si no se indica).
4. En cada estación, `atender_en_estacion()`:
   - anota la hora de llegada a la estación;
   - elige la cola según el tipo de estación (sección 5);
   - **espera** a que haya un servidor disponible;
   - sortea el tiempo de servicio y **espera** a que termine;
   - libera el servidor y guarda la parada;
   - si la estación tiene `salidas`, sortea el destino siguiente con sus
     probabilidades; si no tiene, el cliente sale del sistema.
5. Al salir de la última estación se registra `tiempo_salida_sistema`.

Ejemplo real, ejemplo 01 (3 cajeros, λ = 40/h, semilla 42). Los tres primeros
clientes llegan cuando los cajeros están libres, así que no esperan (inicio de
espera = inicio de servicio) y a cada uno le toca un cajero distinto:

| Cliente | Llega (min) | Empieza servicio | Termina | Servidor |
|---|---|---|---|---|
| 1 | 1.53 | 1.53 | 2.82 | 1 |
| 2 | 1.57 | 1.57 | 6.90 | 2 |
| 3 | 1.95 | 1.95 | 10.86 | 3 |

## 5. Los tipos de estación

### Cola única, uno o varios servidores (`"tipo": "unica"`)

Una sola fila FIFO para todos los servidores. Los números de los servidores
libres están en un `simpy.Store`: el cliente toma el primero disponible y lo
devuelve al terminar. Así se sabe **qué servidor** atendió a cada cliente, que
es lo que necesita Métricas para la utilización.

### Colas múltiples, varios servidores (`"tipo": "multiple"`)

Una fila por servidor (cola 1 → servidor 1, cola 2 → servidor 2…); cada fila
es un `Resource` de capacidad 1. Al llegar, el cliente elige fila según la
`reparticion`, y **no cambia de fila** después:

| Repartición | Cómo elige |
|---|---|
| `round_robin` | En turno: 1, 2, 3, 1, 2, 3… |
| `aleatoria` | Al azar, con la misma probabilidad para cada fila |
| `mas_corta` | La fila con menos gente (atendiéndose + esperando); en empate, la de menor número |

### Colas múltiples, un solo servidor

Varias filas y **un** servidor. El servidor atiende siempre **al cliente que
lleva más tiempo esperando**, sin importar su fila (FIFO global). La fila se
registra para medir la longitud de cada una.

### Clientes preferenciales (`"tipo": "preferencial"`)

Dos filas: la 1 para preferenciales y la 2 para normales. Se usa un
`PriorityResource` con **prioridad no expropiativa**: cuando un servidor se
libera, atiende primero a los preferenciales (en orden de llegada); a un
cliente que ya está en servicio nunca se le interrumpe. Si en la estación no
hay colas preferenciales (por ejemplo, el triaje del ejemplo 07), la clase del
cliente no importa allí.

## 6. Método 1 y Método 2

- **Paralelo:** una estación. El cliente llega, se atiende y sale.
- **Secuencial:** varias estaciones conectadas por `salidas`
  (`{"hacia": "...", "probabilidad": p}`). Con probabilidad 1.0 es una serie
  (triaje → atención); con varias salidas, el destino se sortea. La
  configuración no puede tener ciclos (`validar_config` lo revisa), así que
  todo cliente termina saliendo.

## 7. Cuándo termina la simulación

- Las llegadas se generan **solo dentro de** `duracion_minutos`: una llegada
  que caería en ese instante o después ya no ocurre.
- Los clientes que ya estaban en el sistema **terminan de atenderse**
  (vaciado), aunque eso pase después del cierre.
- `duracion_total_minutos = max(duracion_minutos, última salida)`. Es la T que
  usan las métricas de tiempo promedio.

Ejemplo: en el 01, las llegadas paran en 480 min y el último cliente sale en el
minuto 485.33, así que T = 485.33.

## 8. Errores que puede lanzar

| Error | Cuándo |
|---|---|
| `ValueError` | La configuración no cumple el contrato de entrada (valores negativos, `nan`, colas ≠ servidores en colas múltiples, preferenciales sin `proporcion`, etc.). El mensaje lista todos los problemas. |
| `NotImplementedError` | Un tipo de llegada, servicio, cola o repartición que el motor no soporta (por ejemplo, llegadas que no sean Poisson). |
| `RuntimeError` | Solo en `simular`: el resultado no cumple el contrato de salida. Sería un error interno. |

El motor **no rechaza sistemas inestables** (ρ ≥ 1): los simula, y la cola
crece durante toda la corrida. Esa revisión la hace `construir_config` en
`src/topologias.py` antes de armar una configuración.

## 9. Cómo se validó

| Prueba | Resultado |
|---|---|
| Ejercicio 5.12 (M/M/1 → M/G/1 en serie) | Lq₁ y Lq₂ a menos de 1 % de la teoría (promedio de 10 semillas) |
| Ejercicio 5.13 (M/G/3) | W y L a menos de 1 % (`tests/test_ejercicio_5_13.py`) |
| Colas múltiples `aleatoria` y `round_robin` | Contra M/M/1 por fila y E₃/M/1: menos de 2 % |
| Prioridad no expropiativa | Contra las fórmulas de Cobham: menos de 1 % |
| Reglas de reparto | FIFO por fila, `round_robin` en orden, `mas_corta` sin servidores ociosos con gente esperando (20 semillas) |
| Contrato | Los 8 ejemplos pasan `validar_resultado` con métricas |

Detalles en el README (sección "Validación") y en `docs/metricas.md`.

## 10. Probarlo

```bash
python -m examples.ejecutar_engine --lista   # lista los 8 ejemplos
python -m examples.ejecutar_engine 07        # imprime el resultado del ejemplo 07
python -m pytest tests/test_engine.py tests/test_simular.py tests/test_ejercicio_5_13.py
```

Desde Python:

```python
import json
from src.engine import ejecutar_simulacion, simular

config = json.load(open("examples/configs_ejemplo/01_paralelo_cola_unica.json"))
crudo = ejecutar_simulacion(config)        # sin métricas
completo = simular(config)["resultado"]    # con métricas
print(len(crudo["eventos_clientes"]), completo["metricas"]["sistema_completo"])
```

## 11. Preguntas frecuentes para la sustentación

**¿Por qué SimPy y no un ciclo con un reloj que avanza de a un minuto?**
Porque en eventos discretos el reloj salta directamente al siguiente evento:
es exacto (no hay error de redondeo por el paso de tiempo) y mucho más rápido.

**¿Por qué se puede repetir exactamente una corrida?**
Todo el azar sale de un solo `random.Random(semilla)`. Con la misma semilla y
la misma configuración, los números se sortean en el mismo orden.

**¿Qué pasa con los clientes que siguen en el sistema al cierre?**
Se terminan de atender (sección 7). Así ningún cliente queda a medias y las
métricas incluyen a todos los que llegaron.

**¿Cómo se sabe que el simulador está bien?**
Comparando con la teoría en los casos que tienen solución exacta (sección 9).
Con 200 000 minutos simulados, las diferencias quedan por debajo del 1–3 %.
