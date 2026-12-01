# Topologías: las 8 variantes y los contratos de datos

Responsable: Equipo 2 (Topologías). Archivos: `src/topologias.py`,
`src/config.py`, `src/contrato_salida.py`. Lo revisa: Equipo 1 (Engine).

Topologías hizo dos cosas en el proyecto:

1. **Los contratos de datos.** Definió cómo se describe un sistema de colas
   (contrato de entrada) y qué devuelve una simulación (contrato de salida),
   con sus validadores. Son la base que permitió a los 4 equipos trabajar en
   paralelo. El formato completo está en `docs/contratos.md`.
2. **Las 8 variantes** (2 métodos × 4 variantes) como configuraciones listas
   para simular, con validación de parámetros y de estabilidad. Este documento
   las explica.

## 1. Los contratos y sus validadores

| Función | Archivo | Qué revisa | Devuelve |
|---|---|---|---|
| `validar_config(config)` | `src/config.py` | Que la configuración cumpla el contrato de entrada: tipos, rangos, `nan`/`inf`, colas ≠ servidores, probabilidades de salida que sumen 1, rutas sin ciclos, etc. | Lista de errores (vacía si está bien) |
| `validar_resultado(resultado, config, exigir_metricas=False)` | `src/contrato_salida.py` | Que la salida del motor cumpla el contrato de salida y sea coherente con su configuración (estaciones, servidores, colas y tiempos en orden) | Lista de errores (vacía si está bien) |

Los dos devuelven **todos** los errores a la vez, no solo el primero, para que
quien escribe la configuración pueda corregirlos de una sola vez. `simular`
(`src/engine.py`) los usa al principio y al final de cada corrida.

## 2. `construir_config`: configuraciones listas para simular

```python
from src.topologias import construir_config
from src.engine import simular

config = construir_config("paralelo", "colas_multiples_multiples_servidores",
                          lambda_por_hora=50, n_servidores=4, n_colas=4,
                          reparticion="mas_corta")
resultado = simular(config)["resultado"]
```

- **Con los valores por defecto**, cada variante devuelve exactamente su
  ejemplo de `examples/configs_ejemplo/`. Un test lo comprueba para las 8.
- **Todos los parámetros se pasan por nombre** y son opcionales.
- Antes de armar la configuración, se validan los parámetros y la
  **estabilidad** (ρ < 1). Si algo está mal, lanza `ValueError` con un mensaje
  que dice qué parámetro falló y por qué.

### Métodos y variantes

`metodo`: `"paralelo"` (Método 1) o `"secuencial"` (Método 2, con triaje
inicial).

| `variante` | Cómo se organiza la estación |
|---|---|
| `cola_unica_multiples_servidores` | Una fila FIFO para todos los servidores |
| `colas_multiples_multiples_servidores` | Una fila por servidor; reparto `round_robin`, `mas_corta` o `aleatoria` |
| `colas_multiples_preferencial_multiples_servidores` | Fila 1 para preferenciales y fila 2 para normales (prioridad no expropiativa) |
| `colas_multiples_servidor_unico` | Varias filas y un solo servidor |

En el Método 2, la variante describe la **segunda** estación. La primera
(triaje, recepción o filtro) envía a la segunda con probabilidad 1.

## 3. Parámetros de cada variante

λ = clientes por hora; tiempos en minutos. Entre paréntesis, el valor por
defecto.

### Método 1 (paralelo): una estación, `cajeros`

| # | Variante | Parámetros | Ejemplo | Responsable |
|---|---|---|---|---|
| 01 | Cola única | `lambda_por_hora` (40), `n_servidores` (3), `media_servicio` (4) | `01_paralelo_cola_unica.json` | Cristy |
| 02 | Colas múltiples | `lambda_por_hora` (40), `n_servidores` (3), `n_colas` (3, debe ser igual a `n_servidores`), `media_servicio` (4), `reparticion` (`"round_robin"`) | `02_paralelo_colas_multiples.json` | Pedro |
| 03 | Preferencial | `lambda_por_hora` (40), `n_servidores` (3), `media_servicio` (4), `proporcion_preferenciales` (0.2) | `03_paralelo_preferencial.json` | Cristy |
| 04 | Servidor único | `lambda_por_hora` (40), `n_colas` (2), `media_servicio` (1), `reparticion` (`"mas_corta"`) | `04_paralelo_servidor_unico.json` | Pedro |

### Método 2 (secuencial): dos estaciones en serie

| # | Variante | Estación 1 → Estación 2 | Parámetros | Ejemplo | Responsable |
|---|---|---|---|---|---|
| 05 | Cola única | triaje → atención | `lambda_por_hora` (20), `n_servidores_triaje` (2), `media_servicio_triaje` (2), `n_servidores_atencion` (2), `media_servicio_atencion` (4) | `05_secuencial_cola_unica.json` | Valeria |
| 06 | Colas múltiples | recepción (uniforme) → cajas | `lambda_por_hora` (15), `n_servidores_recepcion` (1), `min_servicio_recepcion` (1), `max_servicio_recepcion` (3), `n_servidores_cajas` (2), `media_servicio_cajas` **o** `medias_servicio_cajas` (por defecto 5 y 6), `reparticion` (`"mas_corta"`) | `06_secuencial_colas_multiples.json` | Valeria |
| 07 | Preferencial | triaje → especialistas | `lambda_por_hora` (18), `n_servidores_triaje` (1), `media_servicio_triaje` (2), `n_servidores_especialistas` (2), `media_servicio_especialistas` (5), `proporcion_preferenciales` (0.3) | `07_secuencial_preferencial.json` | Edwin |
| 08 | Servidor único | filtro → taquilla (uniforme) | `lambda_por_hora` (15), `n_servidores_filtro` (1), `media_servicio_filtro` (1), `n_colas_taquilla` (3), `min_servicio_taquilla` (2), `max_servicio_taquilla` (4), `reparticion` (`"aleatoria"`) | `08_secuencial_servidor_unico.json` | Edwin |

Todas aceptan además `duracion_minutos` (480) y `semilla` (42, salvo la 06
con 123, la 07 con 77 y la 08 con 88, iguales a sus ejemplos).

## 4. Validación de parámetros y estabilidad

Todas las variantes usan las mismas funciones auxiliares, así que los mensajes
de error son iguales en las 8:

| Función | Rechaza |
|---|---|
| `_validar_numero_positivo` | Valores ≤ 0, texto, `None`, booleanos, `nan` e `inf` |
| `_validar_entero_minimo` | Valores que no sean enteros o estén por debajo del mínimo (por ejemplo, colas múltiples necesitan al menos 2) |
| `_validar_proporcion` | Proporciones fuera de (0, 1) |
| `_validar_reparticion` | Reparticiones distintas de `round_robin`, `mas_corta` o `aleatoria` |
| `_validar_servicio_uniforme` | `min` negativo o `min ≥ max` |
| `_validar_semilla` | Semillas que no sean enteras |
| `_verificar_estabilidad` | ρ = (λ/60 · media) / servidores ≥ 1 |

**Estabilidad.** Si ρ ≥ 1, los clientes llegan más rápido de lo que se pueden
atender y la cola crece sin límite: la simulación no llega a un estado estable
y sus promedios no significan nada. Por eso `construir_config` lo rechaza
antes de simular. En el Método 2 se revisa **cada estación**, y el mensaje
dice cuál falla:

```
ValueError: El sistema es inestable en la estación 'triaje' (ρ = 1.5000 ≥ 1). ...
```

Para el servicio uniforme se usa su media, (min + max) / 2. El motor, en
cambio, no hace esta revisión: si recibe una configuración inestable, la
simula igual.

## 5. Cómo está organizado el código (tabla de despacho)

```python
_CONSTRUCTORES = {
    ("paralelo", "cola_unica_multiples_servidores"): _paralelo_cola_unica,
    ("paralelo", "colas_multiples_multiples_servidores"): _paralelo_colas_multiples,
    ...
}
```

`construir_config(metodo, variante, **parametros)` revisa que el método y la
variante existan y llama a la función que les corresponde en la tabla. Cada
variante vive en **su propia función**, con su responsable anotado encima.

Se diseñó así para trabajar en paralelo: cuatro personas implementaron sus
variantes al mismo tiempo dentro del mismo archivo, y los PRs nunca chocaron
porque cada una solo tocaba el cuerpo de su función.

## 6. Pruebas

| Archivo | Qué prueba |
|---|---|
| `tests/test_topologias.py` | La tabla cubre las 8 combinaciones, las 8 variantes reproducen su ejemplo y las funciones auxiliares |
| `tests/test_topologias_paralelo_02_04.py` | Variantes 02 y 04 |
| `tests/test_topologias_paralelo_preferencial.py` | Variante 03 |
| `tests/test_topologias_secuencial.py` | Variantes 05 a 08 |
| `tests/test_config.py` | `validar_config` |
| `tests/test_contrato_salida.py` | `validar_resultado` |

```bash
python -m pytest tests/test_topologias*.py tests/test_config.py tests/test_contrato_salida.py
```

Cada variante tiene, además, pruebas de parámetros inválidos, de sistemas
inestables y de que la configuración generada corre en el motor.

## 7. Relación con la interfaz

La interfaz arma su configuración a partir del formulario (`src/app.py`), o
carga directamente un ejemplo con el selector **Escenario**. Las dos vías
pasan por `validar_config` antes de simular, así que cumplen el mismo
contrato que `construir_config`.
