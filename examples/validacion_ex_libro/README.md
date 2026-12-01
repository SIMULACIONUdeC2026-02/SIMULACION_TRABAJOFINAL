# Configuraciones de validación (Issue #18)

Ejercicios del curso con solución teórica conocida. Los usa
`tests/test_validacion_teorica.py` para comprobar que el motor y las métricas
dan los valores de la teoría de colas. La tabla completa de resultados está en
`docs/metricas.md`, sección "Validación contra teoría".

| Archivo | Ejercicio | Modelo | Resultado teórico |
|---|---|---|---|
| `ejercicio_5_12.json` | 5.12: dos estaciones en serie, λ = 20/h | M/M/1 → M/G/1 | Lq1 = 4/3, Lq2 = 7/27, W ≈ 8.28 min |
| `ejercicio_5_13.json` | 5.13: banco con 3 cajeros, λ = 40/h | M/G/3 | W ≈ 0.50 min, L ≈ 0.33 |

Ambos simulan 200 000 minutos para acercarse al estado estable. No están en
`examples/configs_ejemplo/` porque esa carpeta tiene las 8 variantes oficiales
y sus pruebas las recorren todas.

Para correr solo esta validación: `pytest tests/test_validacion_teorica.py`
(tarda unos segundos por los 200 000 minutos).
