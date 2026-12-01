# Métricas: definiciones y supuestos (Equipo 3)

Complementa la sección "Definiciones de métricas" de `docs/contratos.md`.
Todo se calcula en `src/metrics.py` a partir de `eventos_clientes`; la UI solo
muestra los resultados. Unidades: minutos.

## Supuestos sobre `eventos_clientes` (a confirmar con Engine, Issue #5)

- Un cliente que sigue dentro del sistema al terminar la simulación trae
  `tiempo_salida_sistema: null`. No cuenta como atendido.
- Un servicio que no terminó trae `tiempo_fin_servicio: null`; un cliente que
  sigue en cola trae `tiempo_inicio_servicio: null` y `servidor_asignado: null`.

## Regla de corte en `T = duracion_total_minutos` (revisión del PR #28)

- **Atendido = salió del sistema antes de terminar la simulación**
  (`tiempo_salida_sistema` definido y `<= T`). Un cliente que sale después de
  `T` se trata igual que uno que sigue dentro (`null`): no cuenta como
  atendido, no entra en W ni en la Ley de Little.
- **W no se recorta:** es el tiempo real (`salida - entrada`) de los atendidos.
- **Lo que suma tiempo sí se recorta a `[0, T]`:** la integración de N(t) (y,
  en el Issue #15, la ocupación de cada servidor) solo cuenta los minutos que
  caen dentro de la simulación.

Ejemplo (el de la revisión): un cliente entra a los 15 y sale a los 30, con
`T = 20`. No es atendido, así que W = 0, atendidos = 0 y L por Little = 0; la
integración cuenta sus 5 minutos dentro de `[0, 20]` y da L = 5 / 20 = 0.25.
Las dos L difieren porque el sistema no está vacío al final: en ese caso la
integración es la más fiel. Lo comprueban los tests
`test_cliente_que_sale_despues_del_final_*` y
`test_salir_despues_del_final_equivale_a_seguir_dentro`.

## Sistema completo (Issues #13 y #14)

| Métrica | Función | Fórmula |
|---|---|---|
| `clientes_totales_atendidos` | `clientes_totales_atendidos()` | clientes con `tiempo_salida_sistema` definido y `<= T` |
| `tiempo_promedio_en_sistema` (W) | `tiempo_promedio_en_sistema()` | promedio de `salida - entrada` de los atendidos (sin recortar) |
| `clientes_promedio_en_sistema` (L) | `clientes_promedio_en_sistema()` | Ley de Little: `L = λ · W`, con `λ = atendidos / T` |
| L por integración (verificación) | `clientes_promedio_por_integracion()` | `(1/T) · ∫ N(t) dt` = suma de minutos que cada cliente pasó dentro de `[0, T]` dividido por `T` |

Todas reciben `duracion_total_minutos` (mayor que 0; si no, `ValueError`) y
devuelven 0 cuando no hay clientes.

Si todos los clientes entran y salen dentro de `[0, T]`, las dos formas de
calcular L dan lo mismo (lo comprueba `tests/test_metrics.py`). Si quedan
clientes dentro al final, o salen después de `T`, la integración es más fiel
porque los cuenta.

## Cálculo de ocio (Issue #15)

La estación se identifica por su `id` de texto (`estacion_id` en cada parada).
Dentro de cada estación, un servidor se identifica por su posición, empezando
por 1, en la lista `servidores` de la configuración. Esa posición es
`servidor_asignado` en las paradas y se refleja en las claves `servidor_N` del
resultado; no se usa el `id` de texto del servidor para indexar estas métricas.

Para cada servidor, el intervalo de atención de una parada va de
`tiempo_inicio_servicio` a `tiempo_fin_servicio`. El tiempo ocupado suma los
minutos de esos intervalos que caen dentro de `[0, T]`, donde
`T = duracion_total_minutos`. Los huecos antes del primer servicio, entre el fin
de un servicio y el inicio del siguiente, y después del último servicio son
minutos ociosos. En particular, el hueco entre servicios refleja el tiempo
muerto del servidor mientras no tiene un cliente que atender, por ejemplo, el
tiempo hasta la llegada del siguiente cliente cuando la cola está vacía.

| Métrica | Función | Fórmula |
|---|---|---|
| `tiempo_ocioso_minutos` | `calculo_ocioso_servidor()` | `T - tiempo_ocupado_en_[0,T]` |
| `utilizacion` | `calculo_ocioso_servidor()` | `tiempo_ocupado_en_[0,T] / T`, equivalente a `(T - tiempo_ocioso_minutos) / T` |
| `clientes_atendidos` por servidor | `calculo_ocioso_servidor()` | paradas asignadas a ese servidor cuyo `tiempo_fin_servicio` está definido y es `<= T` |
| `por_servidor` | `calculo_ocioso_estacion()` | una entrada `servidor_N` por cada posición de la lista `servidores` de la estación |

Los intervalos se recortan a `[0, T]`: un servicio que termina después de `T`
solo aporta el tramo hasta `T`, y uno que empieza en o después de `T` no aporta
tiempo ocupado. Si `tiempo_fin_servicio` es `null`, se considera que el servicio
sigue activo hasta `T`. Ese servicio no cuenta como atendido, porque no terminó
dentro de la simulación. Un servicio que termina exactamente en `T` sí cuenta
como atendido. Un cliente que sigue en cola (`tiempo_inicio_servicio: null` y
`servidor_asignado: null`) no ocupa ningún servidor.

`calculo_ocioso_estacion()` incluye también a los servidores sin servicios:
para ellos `tiempo_ocioso_minutos = T`, `utilizacion = 0` y
`clientes_atendidos = 0`. Ambas funciones reciben `duracion_total_minutos`, que
debe ser mayor que 0 (`ValueError` en caso contrario). `paradas_por_estacion()`
reúne las paradas filtrando por el `estacion_id` de texto.

## Colas (Issue #16)

Una cola se identifica con `(estacion_id, cola_asignada)`. Un cliente está en
la cola desde `tiempo_inicio_espera` hasta `tiempo_inicio_servicio`; Lq(t) es
la cantidad de clientes esperando en el instante t. Un cliente que no esperó
(`inicio_espera == inicio_servicio`) no cuenta.

| Métrica | Función | Fórmula |
|---|---|---|
| `por_cola[cola_N].longitud_promedio` | `longitud_cola()` | `(1/T) · ∫ Lq(t) dt` sobre `[0, T]` = suma de los minutos que cada cliente esperó en esa cola, dividida por `T` |
| `por_cola[cola_N].longitud_maxima` | `longitud_cola()` | mayor cantidad de clientes esperando a la vez en esa cola |
| `por_cola` completo | `metricas_por_cola()` | una entrada por cada cola de la configuración (`colas.cantidad`), aunque nadie haya esperado en ella |
| `longitud_promedio_cola` | `longitud_cola_estacion()` | lo mismo con todas las colas de la estación juntas; es igual a la suma de los promedios de sus colas |
| `longitud_maxima_cola` | `longitud_cola_estacion()` | mayor cantidad de clientes esperando a la vez en **toda** la estación. No es la suma de los máximos de cada cola, porque pueden ocurrir en momentos distintos |
| `cola_mas_larga` | `cola_mas_larga()` | ver el criterio abajo |

**Criterio de `cola_mas_larga` (para que UI lo muestre igual):** es la cola con
mayor `longitud_promedio`, no la de mayor `longitud_maxima`. En un empate gana
la de menor número (`cola_1` antes que `cola_2`); si todas están vacías, es
`cola_1`. Es el criterio de los resultados de ejemplo.

Numeración de las colas, según el tipo:

- `unica`: solo `cola_1`.
- `multiple`: `cola_1` ... `cola_k`, en el orden de la configuración.
- `preferencial`: `cola_1` = preferenciales y `cola_2` = normales.

Reglas de tiempo:

- En un empate de tiempos, primero sale el cliente que pasa a servicio y luego
  entra el que llega (así lo calculan los ejemplos a mano: en el ejemplo 01, en
  t = 4 la cola sigue en 1, no en 2).
- La espera se recorta a `[0, T]`, igual que la integración de N(t). Un cliente
  que sigue en cola al final (`tiempo_inicio_servicio: null`) cuenta hasta `T`.

Ejemplo 01 (cola única, T = 20): esperan los clientes 4 (3-4), 5 (4-5) y 6
(6-7) → área 3, longitud promedio 3 / 20 = **0.15**, longitud máxima **1**.

## Por estación y resumen completo (Issue #17)

| Métrica | Función | Fórmula |
|---|---|---|
| `tiempo_promedio_espera_cola` (Wq) | `tiempo_promedio_espera_cola()` | promedio de `tiempo_inicio_servicio - tiempo_inicio_espera` de las paradas de la estación que empezaron a ser atendidas antes de `T` |
| `tiempo_promedio_atencion` | `tiempo_promedio_atencion()` | promedio de `tiempo_fin_servicio - tiempo_inicio_servicio` de las paradas cuyo servicio terminó antes de `T` |
| `longitud_promedio_cola`, `longitud_maxima_cola`, `por_cola`, `cola_mas_larga` | ver la sección **Colas** | |
| `por_servidor` | `calculo_ocioso_estacion()` | utilización, tiempo ocioso y clientes atendidos (Issue #15) |

Todas usan `paradas_por_estacion()`: un cliente que pasa por varias estaciones
aporta a cada una solo su parada en esa estación. Con una sola estación,
`Wq + tiempo de atención = W`.

### `calcular_metricas(eventos_clientes, config, duracion_total_minutos)`

Arma el bloque `metricas` completo de `docs/contratos.md`:

- `sistema_completo`: `tiempo_promedio_en_sistema`, `clientes_promedio_en_sistema`
  (Little) y `clientes_totales_atendidos`.
- `por_estacion`: una entrada por **cada estación de la configuración**, en el
  mismo orden, con las 7 claves del contrato (`metricas_estacion()`). Una
  estación por la que no pasó nadie aparece con sus valores en 0, sus servidores
  ociosos todo el tiempo y `cola_mas_larga = "cola_1"`.

Los valores no se redondean: la interfaz decide cuántos decimales mostrar.

`simular(config)` (src/engine.py) ya la llama, así que la interfaz recibe el
bloque `metricas` en cada simulación. Las pruebas lo comprueban con los 8
ejemplos de `examples/configs_ejemplo/`: el resultado pasa
`validar_resultado(..., exigir_metricas=True)` y la L por Little coincide con la
L por integración (el motor atiende a todos antes de `T`). También reproducen
las métricas calculadas a mano en `examples/resultados_ejemplo/`.

## Validación contra teoría (Issue #18)

`tests/test_validacion_teorica.py` corre los ejercicios del curso con
`simular(config)` (motor + `calcular_metricas`, lo mismo que usa la interfaz)
durante **200 000 minutos** y compara con el estado estable teórico. Las
configuraciones están en `examples/validacion_ex_libro/`.

Fórmulas usadas (λ y tiempos en minutos):

- M/M/1: `Lq = ρ² / (1 − ρ)`, con `ρ = λ · E[S]`.
- M/G/1 (Pollaczek-Khinchine): `Lq = (λ² · Var[S] + ρ²) / (2 · (1 − ρ))`.
- M/G/c (aproximación): `Lq ≈ Lq(M/M/c) · (1 + Cs²) / 2`, con
  `Cs² = Var[S] / E[S]²` y `Lq(M/M/c)` por Erlang C.
- Little: `Wq = Lq / λ`, `W = Wq + E[S]`, `L = λ · W`.

### Ejercicio 5.12: dos estaciones en serie

λ = 20 clientes/hora. Estación 1: M/M/1 con servicio exponencial de media
2 min (ρ = 2/3). Estación 2: M/G/1 con servicio uniforme entre 1 y 2 min
(ρ = 1/2). Las salidas de una M/M/1 también son Poisson, así que cada estación
se analiza por separado. Semilla 12345, 66 865 clientes.

| Métrica | Teoría | Simulación | Diferencia |
|---|---|---|---|
| Lq estación 1 | 1.3333 (4/3) | 1.4097 | +5.7 % |
| Lq estación 2 | 0.2593 (7/27) | 0.2650 | +2.2 % |
| Wq estación 1 (min) | 4.0000 | 4.2168 | +5.4 % |
| Wq estación 2 (min) | 0.7778 | 0.7926 | +1.9 % |
| ρ estación 1 | 0.6667 | 0.6744 | +1.2 % |
| ρ estación 2 | 0.5000 | 0.5021 | +0.4 % |
| W sistema (min) | 8.2778 | 8.5284 | +3.0 % |
| L sistema | 2.7593 | 2.8511 | +3.3 % |

La cola más larga es la de la estación 1 (Lq1 > Lq2), igual que en la teoría.
La estación 1 es la que más se aleja: con ρ = 2/3 la cola de una M/M/1 varía
mucho de un momento a otro, y con una sola corrida (una semilla) la diferencia
queda cerca del 5 %. Las tolerancias del test son las mismas que usó Engine en
`tests/test_engine.py` (7 % para Lq y Wq, 5 % para W y L).

### Ejercicio 5.13: banco con 3 cajeros

λ = 40 clientes/hora, una sola cola que alimenta a los 3 cajeros, transacción
uniforme entre 0 y 1 min (M/G/3, E[S] = 0.5 min, ρ = 1/9). Semilla 2026,
134 014 clientes.

| Métrica | Teoría | Simulación | Diferencia |
|---|---|---|---|
| **W: tiempo promedio en el sistema (min)** | **0.5006** | **0.4986** | −0.4 % |
| **L: clientes promedio en el sistema** | **0.3337** | **0.3341** | +0.1 % |
| Lq | 0.0004 | 0.0005 | +0.0001 |
| Wq (min) | 0.0006 | 0.0007 | +0.0001 |
| Tiempo de atención (min) | 0.5000 | 0.4979 | −0.4 % |
| ρ de cada cajero | 0.1111 | 0.1111 / 0.1111 / 0.1114 | ≤ 0.3 % |

Respuesta del ejercicio: el tiempo promedio en el sistema es de unos
**0.50 minutos (30 segundos)** y hay en promedio **0.33 clientes** en el banco.
Con ρ = 1/9 casi nadie hace cola: W es prácticamente el tiempo de la
transacción. Lq y Wq son tan pequeños que la diferencia relativa no dice nada;
el test los compara con tolerancia absoluta (0.001).
