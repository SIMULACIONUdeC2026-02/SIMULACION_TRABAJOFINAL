"""
topologias.py - Las 8 variantes de sistema de colas.

Responsables: Equipo 2 (Topologías). Revisa: Equipo 1 (Engine).

Arma configuraciones válidas (contrato de entrada) para cada combinación de
método y variante. No simula nada: eso lo hace engine.py.

Método 1 (paralelo)  x  4 variantes
Método 2 (secuencial, con triaje inicial)  x  4 variantes

Cómo está organizado (tabla de despacho)
----------------------------------------
Cada combinación (metodo, variante) tiene su propia función constructora, y
la tabla _CONSTRUCTORES (al final del archivo) dice cuál usar. Así cada
persona trabaja solo dentro de su función y los PRs no se pisan.

Para implementar una variante:
1. Reemplaza el `raise NotImplementedError` de tu función por la
   construcción de la config. Usa las funciones auxiliares de la sección
   "Funciones auxiliares compartidas" para validar parámetros y estabilidad.
2. Con los valores por defecto, tu función debe devolver exactamente el
   ejemplo indicado en su docstring (examples/configs_ejemplo/...).
3. No hace falta tocar la tabla ni los tests existentes: el test
   test_variante_por_defecto_coincide_con_su_ejemplo empieza a verificar tu
   variante en cuanto deja de lanzar NotImplementedError. Agrega tus propios
   tests de parámetros inválidos y de estabilidad en tests/test_topologias.py.
"""

import math

VARIANTES = (
    "cola_unica_multiples_servidores",
    "colas_multiples_multiples_servidores",
    "colas_multiples_preferencial_multiples_servidores",
    "colas_multiples_servidor_unico",
)


METODOS = ("paralelo", "secuencial")


def _es_numero(valor) -> bool:
    """Verifica si el valor es un número finito (int o float), excluyendo bool."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return False
    return math.isfinite(valor)


def _es_entero(valor) -> bool:
    """Verifica si el valor es int, excluyendo bool."""
    return isinstance(valor, int) and not isinstance(valor, bool)


def construir_config(metodo: str, variante: str, **parametros) -> dict:
    """
    Construye una configuración completa para una variante dada.

    Args:
        metodo: "paralelo" o "secuencial".
        variante: uno de los valores de VARIANTES.
        **parametros: lambda, número de servidores y colas, distribuciones,
            proporción de clientes preferenciales, etc. Cada variante
            documenta los suyos en su función constructora.

    Returns:
        Configuración que cumple el contrato de entrada (config.validar_config).

    Raises:
        ValueError: si *metodo* o *variante* no existen, o si los parámetros son inválidos.
        NotImplementedError: si la combinación aún no se ha implementado.
    """
    if metodo not in METODOS:
        raise ValueError(
            f"Método desconocido: {metodo!r}. "
            f"Los métodos válidos son: {METODOS}"
        )
    if variante not in VARIANTES:
        raise ValueError(
            f"Variante desconocida: {variante!r}. "
            f"Las variantes válidas son: {VARIANTES}"
        )

    constructor = _CONSTRUCTORES[(metodo, variante)]
    return constructor(**parametros)


# ==========================================================================
# Funciones auxiliares compartidas
# Úsalas en tu variante para que todos los mensajes de error sean iguales.
# ==========================================================================

def _validar_numero_positivo(nombre: str, valor) -> None:
    """Lanza ValueError si *valor* no es un número finito mayor que 0."""
    if not _es_numero(valor) or valor <= 0:
        raise ValueError(
            f"{nombre} debe ser un número mayor que 0, recibido: {valor!r}"
        )


def _validar_entero_minimo(nombre: str, valor, minimo: int = 1) -> None:
    """Lanza ValueError si *valor* no es un entero mayor o igual a *minimo*."""
    if not _es_entero(valor) or valor < minimo:
        raise ValueError(
            f"{nombre} debe ser un entero mayor o igual a {minimo}, recibido: {valor!r}"
        )


def _validar_semilla(semilla) -> None:
    """Lanza ValueError si *semilla* no es un entero."""
    if not _es_entero(semilla):
        raise ValueError(
            f"semilla debe ser un número entero, recibido: {semilla!r}"
        )


def _validar_proporcion(nombre: str, valor) -> None:
    """Lanza ValueError si *valor* no está estrictamente entre 0 y 1 (p. ej. proporción de preferenciales)."""
    if not _es_numero(valor) or not 0 < valor < 1:
        raise ValueError(
            f"{nombre} debe ser un número entre 0 y 1 (sin incluirlos), recibido: {valor!r}"
        )


def _validar_servicio_uniforme(nombre_min: str, minimo, nombre_max: str, maximo) -> None:
    """Valida los límites de un servicio uniforme [min, max] con min >= 0, max > 0 y min < max."""
    if not _es_numero(minimo) or minimo < 0:
        raise ValueError(
            f"{nombre_min} debe ser un número mayor o igual a 0, recibido: {minimo!r}"
        )
    _validar_numero_positivo(nombre_max, maximo)
    if minimo >= maximo:
        raise ValueError(f"{nombre_min} debe ser menor que {nombre_max}")


def _validar_reparticion(reparticion) -> None:
    """Lanza ValueError si *reparticion* no es una estrategia válida para colas múltiples."""
    reparticiones_validas = ("round_robin", "aleatoria", "mas_corta")
    if reparticion not in reparticiones_validas:
        raise ValueError(
            f"reparticion debe ser una de {reparticiones_validas}, "
            f"recibido: {reparticion!r}"
        )


def _verificar_estabilidad(lambda_por_hora, media_servicio, n_servidores,
                           estacion: str | None = None) -> None:
    """
    Lanza ValueError si la estación es inestable: ρ = (λ/60 · media) / c ≥ 1.

    Si ρ ≥ 1 la cola crece sin control y la simulación no tiene sentido.
    En el método secuencial llámala una vez por estación (con la λ que llega
    a esa estación y la media de servicio de sus servidores).

    Args:
        lambda_por_hora: llegadas por hora a la estación.
        media_servicio: tiempo medio de servicio en minutos (para una
            uniforme [a, b], usa (a + b) / 2).
        n_servidores: número de servidores de la estación.
        estacion: nombre de la estación, solo para el mensaje de error.
    """
    rho = (lambda_por_hora / 60 * media_servicio) / n_servidores
    if rho >= 1:
        donde = f" en la estación {estacion!r}" if estacion else ""
        raise ValueError(
            f"El sistema es inestable{donde} (ρ = {rho:.4f} ≥ 1). "
            f"Con λ={lambda_por_hora}/h, media_servicio={media_servicio} min "
            f"y n_servidores={n_servidores}, la cola crece sin control. "
            "Reduce λ, reduce media_servicio o aumenta n_servidores."
        )


def _servidores_exponenciales(n_servidores: int, media_servicio,
                              prefijo: str = "s") -> list[dict]:
    """Lista de *n_servidores* servidores exponenciales con ids prefijo1, prefijo2, ..."""
    return [
        {
            "id": f"{prefijo}{i + 1}",
            "servicio": {"tipo": "exponencial", "media": media_servicio},
        }
        for i in range(n_servidores)
    ]


# ==========================================================================
# Método 1 (paralelo)
# ==========================================================================

def _paralelo_cola_unica(
    *,
    lambda_por_hora: int | float = 40,
    n_servidores: int = 3,
    media_servicio: int | float = 4,
    duracion_minutos: int | float = 480,
    semilla: int = 42,
) -> dict:
    """
    Variante 1: método paralelo, cola única con múltiples servidores.

    Con los valores por defecto reproduce
    examples/configs_ejemplo/01_paralelo_cola_unica.json.

    Antes de construir la configuración, valida los parámetros y verifica
    la condición de estabilidad del sistema M/M/c:
        ρ = (λ/60 · media_servicio) / n_servidores < 1.
    """
    # --- Validación de parámetros --------------------------------------------
    _validar_entero_minimo("n_servidores", n_servidores)
    _validar_numero_positivo("lambda_por_hora", lambda_por_hora)
    _validar_numero_positivo("media_servicio", media_servicio)
    _validar_numero_positivo("duracion_minutos", duracion_minutos)
    _validar_semilla(semilla)

    # --- Validación de estabilidad -------------------------------------------
    _verificar_estabilidad(lambda_por_hora, media_servicio, n_servidores)

    # --- Configuración completa ----------------------------------------------
    return {
        "simulacion": {
            "nombre": "Ejemplo - Método 1, cola única, múltiples servidores",
            "metodo": "paralelo",
            "duracion_minutos": duracion_minutos,
            "semilla": semilla,
            "llegada": {
                "distribucion": "poisson",
                "lambda_por_hora": lambda_por_hora,
            },
        },
        "estaciones": [
            {
                "id": "cajeros",
                "nombre": "Atención de cajeros",
                "servidores": _servidores_exponenciales(n_servidores, media_servicio),
                "colas": {
                    "tipo": "unica",
                    "cantidad": 1,
                    "reparticion": None,
                },
                "salidas": [],
            }
        ],
    }


# --------------------------------------------------------------------------
# Paralelo: colas múltiples con múltiples servidores · Responsable: PedroP
# --------------------------------------------------------------------------

def _paralelo_colas_multiples(
    *,
    lambda_por_hora: int | float = 40,
    n_servidores: int = 3,
    n_colas: int = 3,
    media_servicio: int | float = 4,
    reparticion: str = "round_robin",
    duracion_minutos: int | float = 480,
    semilla: int = 42,
) -> dict:
    """
    Variante 2: método paralelo, colas múltiples con múltiples servidores.

    Con los valores por defecto reproduce
    examples/configs_ejemplo/02_paralelo_colas_multiples.json
    (3 servidores exponenciales de media 4, 3 colas con reparto "round_robin").

    Antes de construir la configuración, valida los parámetros y verifica
    la condición de estabilidad:
        ρ = (λ/60 · media_servicio) / n_servidores < 1.
    """
    # --- Validación de parámetros --------------------------------------------
    _validar_entero_minimo("n_servidores", n_servidores, minimo=2)
    _validar_entero_minimo("n_colas", n_colas, minimo=2)
    if n_colas != n_servidores:
        raise ValueError(
            f"n_colas ({n_colas}) debe ser igual a n_servidores ({n_servidores}) "
            "en la variante de colas múltiples con múltiples servidores"
        )
    _validar_numero_positivo("lambda_por_hora", lambda_por_hora)
    _validar_numero_positivo("media_servicio", media_servicio)
    _validar_numero_positivo("duracion_minutos", duracion_minutos)
    _validar_semilla(semilla)

    reparticiones_validas = ("round_robin", "mas_corta", "aleatoria")
    if reparticion not in reparticiones_validas:
        raise ValueError(
            f"reparticion debe ser una de {reparticiones_validas}, "
            f"recibido: {reparticion!r}"
        )

    # --- Validación de estabilidad -------------------------------------------
    _verificar_estabilidad(lambda_por_hora, media_servicio, n_servidores)

    # --- Configuración completa ----------------------------------------------
    return {
        "simulacion": {
            "nombre": "Ejemplo - Método 1, colas múltiples, múltiples servidores",
            "metodo": "paralelo",
            "duracion_minutos": duracion_minutos,
            "semilla": semilla,
            "llegada": {
                "distribucion": "poisson",
                "lambda_por_hora": lambda_por_hora,
            },
        },
        "estaciones": [
            {
                "id": "cajeros",
                "nombre": "Atención de cajeros",
                "servidores": _servidores_exponenciales(n_servidores, media_servicio),
                "colas": {
                    "tipo": "multiple",
                    "cantidad": n_colas,
                    "reparticion": reparticion,
                },
                "salidas": [],
            }
        ],
    }


# --------------------------------------------------------------------------
# Paralelo: colas múltiples con servidor único · Responsable: PedroP
# --------------------------------------------------------------------------

def _paralelo_servidor_unico(
    *,
    lambda_por_hora: int | float = 40,
    n_colas: int = 2,
    media_servicio: int | float = 1,
    reparticion: str = "mas_corta",
    duracion_minutos: int | float = 480,
    semilla: int = 42,
) -> dict:
    """
    Variante 4: método paralelo, varias colas atendidas por un solo servidor.

    Con los valores por defecto reproduce
    examples/configs_ejemplo/04_paralelo_servidor_unico.json
    (1 servidor exponencial de media 1, 2 colas con reparto "mas_corta").

    Antes de construir la configuración, valida los parámetros y verifica
    la condición de estabilidad con un único servidor:
        ρ = (λ/60 · media_servicio) / 1 < 1.
    """
    # --- Validación de parámetros --------------------------------------------
    _validar_entero_minimo("n_colas", n_colas, minimo=2)
    _validar_numero_positivo("lambda_por_hora", lambda_por_hora)
    _validar_numero_positivo("media_servicio", media_servicio)
    _validar_numero_positivo("duracion_minutos", duracion_minutos)
    _validar_semilla(semilla)

    reparticiones_validas = ("round_robin", "mas_corta", "aleatoria")
    if reparticion not in reparticiones_validas:
        raise ValueError(
            f"reparticion debe ser una de {reparticiones_validas}, "
            f"recibido: {reparticion!r}"
        )

    # --- Validación de estabilidad -------------------------------------------
    _verificar_estabilidad(lambda_por_hora, media_servicio, 1)

    # --- Configuración completa ----------------------------------------------
    return {
        "simulacion": {
            "nombre": "Ejemplo - Método 1, colas múltiples, servidor único",
            "metodo": "paralelo",
            "duracion_minutos": duracion_minutos,
            "semilla": semilla,
            "llegada": {
                "distribucion": "poisson",
                "lambda_por_hora": lambda_por_hora,
            },
        },
        "estaciones": [
            {
                "id": "cajeros",
                "nombre": "Atención de cajeros",
                "servidores": _servidores_exponenciales(1, media_servicio),
                "colas": {
                    "tipo": "multiple",
                    "cantidad": n_colas,
                    "reparticion": reparticion,
                },
                "salidas": [],
            }
        ],
    }


# --------------------------------------------------------------------------
# Paralelo: clientes preferenciales · Responsable: Cristy
# --------------------------------------------------------------------------

def _paralelo_preferencial(
    *,
    lambda_por_hora: int | float = 40,
    n_servidores: int = 3,
    media_servicio: int | float = 4,
    proporcion_preferenciales: int | float = 0.2,
    duracion_minutos: int | float = 480,
    semilla: int = 42,
) -> dict:
    """
    Variante 3: método paralelo, colas con clientes preferenciales.

    Una sola estación con *n_servidores* servidores exponenciales y dos
    colas de tipo "preferencial": la cola 1 es para clientes preferenciales
    y la cola 2 para clientes normales. Cuando un servidor queda libre
    atiende primero la cola 1 (prioridad no expropiativa: no interrumpe a
    quien ya está en servicio). Ver docs/contratos.md.

    Con los valores por defecto reproduce
    examples/configs_ejemplo/03_paralelo_preferencial.json.

    Antes de construir la configuración valida los parámetros y verifica la
    estabilidad del sistema M/M/c. La prioridad solo cambia el orden de
    atención, no la carga total, así que la condición sigue siendo:
        ρ = (λ/60 · media_servicio) / n_servidores < 1.

    Args:
        lambda_por_hora: llegadas por hora (proceso de Poisson), mayor que 0.
        n_servidores: número de servidores de la estación, entero ≥ 1.
        media_servicio: tiempo medio de servicio en minutos (exponencial),
            mayor que 0.
        proporcion_preferenciales: fracción de clientes que llegan como
            preferenciales, estrictamente entre 0 y 1.
        duracion_minutos: duración de la simulación en minutos, mayor que 0.
        semilla: semilla del generador aleatorio, entero.

    Returns:
        Configuración que cumple el contrato de entrada (config.validar_config),
        con "clientes_preferenciales": {"proporcion": ...} dentro de
        "simulacion" y colas {"tipo": "preferencial", "cantidad": 2,
        "reparticion": None}.

    Raises:
        ValueError: si algún parámetro no es válido (tipo o rango), si
            proporcion_preferenciales no está entre 0 y 1 (sin incluirlos),
            o si el sistema es inestable (ρ ≥ 1).
    """
    # --- Validación de parámetros --------------------------------------------
    _validar_entero_minimo("n_servidores", n_servidores)
    _validar_numero_positivo("lambda_por_hora", lambda_por_hora)
    _validar_numero_positivo("media_servicio", media_servicio)
    _validar_proporcion("proporcion_preferenciales", proporcion_preferenciales)
    _validar_numero_positivo("duracion_minutos", duracion_minutos)
    _validar_semilla(semilla)

    # --- Validación de estabilidad -------------------------------------------
    _verificar_estabilidad(lambda_por_hora, media_servicio, n_servidores)

    # --- Configuración completa ----------------------------------------------
    return {
        "simulacion": {
            "nombre": "Ejemplo - Método 1, colas múltiples, clientes preferenciales",
            "metodo": "paralelo",
            "duracion_minutos": duracion_minutos,
            "semilla": semilla,
            "llegada": {
                "distribucion": "poisson",
                "lambda_por_hora": lambda_por_hora,
            },
            "clientes_preferenciales": {
                "proporcion": proporcion_preferenciales,
            },
        },
        "estaciones": [
            {
                "id": "cajeros",
                "nombre": "Atención de cajeros",
                "servidores": _servidores_exponenciales(n_servidores, media_servicio),
                # Cola 1: preferenciales · Cola 2: normales.
                "colas": {
                    "tipo": "preferencial",
                    "cantidad": 2,
                    "reparticion": None,
                },
                "salidas": [],
            }
        ],
    }


# ==========================================================================
# Método 2 (secuencial, con triaje inicial)
# Todas las variantes tienen 2 estaciones en serie: la primera es la de
# entrada ("estacion_entrada") y envía a la segunda con probabilidad 1.0.
# Verifica la estabilidad de CADA estación.
# ==========================================================================

# --------------------------------------------------------------------------
# Secuencial: cola única · Responsable: Valeria
# --------------------------------------------------------------------------

def _secuencial_cola_unica(
    *,
    lambda_por_hora: int | float = 20,
    n_servidores_triaje: int = 2,
    media_servicio_triaje: int | float = 2,
    n_servidores_atencion: int = 2,
    media_servicio_atencion: int | float = 4,
    duracion_minutos: int | float = 480,
    semilla: int = 42,
) -> dict:
    """
    Variante 1 (Método 2): método secuencial, cola única en cada estación.

    Con los valores por defecto reproduce
    examples/configs_ejemplo/05_secuencial_cola_unica.json
    (triaje: 2 servidores exponenciales de media 2 → atención: 2 servidores
    exponenciales de media 4; λ = 20/h).
    """
    # --- Validación de parámetros --------------------------------------------
    _validar_numero_positivo("lambda_por_hora", lambda_por_hora)
    _validar_entero_minimo("n_servidores_triaje", n_servidores_triaje)
    _validar_numero_positivo("media_servicio_triaje", media_servicio_triaje)
    _validar_entero_minimo("n_servidores_atencion", n_servidores_atencion)
    _validar_numero_positivo("media_servicio_atencion", media_servicio_atencion)
    _validar_numero_positivo("duracion_minutos", duracion_minutos)
    _validar_semilla(semilla)

    # --- Validación de estabilidad por estación ------------------------------
    _verificar_estabilidad(
        lambda_por_hora, media_servicio_triaje, n_servidores_triaje,
        estacion="triaje",
    )
    _verificar_estabilidad(
        lambda_por_hora, media_servicio_atencion, n_servidores_atencion,
        estacion="atencion",
    )

    # --- Configuración completa ----------------------------------------------
    return {
        "simulacion": {
            "nombre": "Método 2 - Cola única, múltiples servidores",
            "metodo": "secuencial",
            "duracion_minutos": duracion_minutos,
            "semilla": semilla,
            "llegada": {
                "distribucion": "poisson",
                "lambda_por_hora": lambda_por_hora,
            },
            "estacion_entrada": "triaje",
        },
        "estaciones": [
            {
                "id": "triaje",
                "nombre": "Triaje inicial",
                "servidores": _servidores_exponenciales(
                    n_servidores_triaje, media_servicio_triaje, prefijo="t"
                ),
                "colas": {
                    "tipo": "unica",
                    "cantidad": 1,
                },
                "salidas": [
                    {"hacia": "atencion", "probabilidad": 1.0},
                ],
            },
            {
                "id": "atencion",
                "nombre": "Atención principal",
                "servidores": _servidores_exponenciales(
                    n_servidores_atencion, media_servicio_atencion, prefijo="a"
                ),
                "colas": {
                    "tipo": "unica",
                    "cantidad": 1,
                },
                "salidas": [],
            },
        ],
    }


# --------------------------------------------------------------------------
# Secuencial: colas múltiples · Responsable: Valeria
# --------------------------------------------------------------------------

def _secuencial_colas_multiples(
    *,
    lambda_por_hora: int | float = 15,
    n_servidores_recepcion: int = 1,
    min_servicio_recepcion: int | float = 1,
    max_servicio_recepcion: int | float = 3,
    n_servidores_cajas: int = 2,
    media_servicio_cajas: int | float | None = None,
    medias_servicio_cajas: tuple[int | float, ...] | list[int | float] | None = None,
    reparticion: str = "mas_corta",
    duracion_minutos: int | float = 480,
    semilla: int = 123,
) -> dict:
    """
    Variante 2 (Método 2): método secuencial, colas múltiples en la segunda estación.

    Con los valores por defecto reproduce
    examples/configs_ejemplo/06_secuencial_colas_multiples.json
    (recepción: 1 servidor uniforme [1, 3] → cajas: 2 servidores
    exponenciales de medias 5 y 6, 2 colas "mas_corta"; λ = 15/h, semilla 123).
    """
    # --- Validación de parámetros --------------------------------------------
    _validar_numero_positivo("lambda_por_hora", lambda_por_hora)
    _validar_entero_minimo("n_servidores_recepcion", n_servidores_recepcion)

    _validar_servicio_uniforme(
        "min_servicio_recepcion", min_servicio_recepcion,
        "max_servicio_recepcion", max_servicio_recepcion,
    )

    _validar_entero_minimo("n_servidores_cajas", n_servidores_cajas, minimo=2)

    _validar_reparticion(reparticion)

    if medias_servicio_cajas is not None and media_servicio_cajas is not None:
        raise ValueError(
            "Especifica solo 'media_servicio_cajas' o 'medias_servicio_cajas', no ambos"
        )
    if medias_servicio_cajas is not None:
        if (
            not isinstance(medias_servicio_cajas, (list, tuple))
            or len(medias_servicio_cajas) != n_servidores_cajas
        ):
            raise ValueError(
                "medias_servicio_cajas debe ser una lista o tupla con "
                f"{n_servidores_cajas} valores"
            )
        for m in medias_servicio_cajas:
            _validar_numero_positivo("medias_servicio_cajas", m)
        medias_cajas = list(medias_servicio_cajas)
    elif media_servicio_cajas is not None:
        _validar_numero_positivo("media_servicio_cajas", media_servicio_cajas)
        medias_cajas = [media_servicio_cajas] * n_servidores_cajas
    else:
        medias_cajas = [5, 6] if n_servidores_cajas == 2 else [5] * n_servidores_cajas

    _validar_numero_positivo("duracion_minutos", duracion_minutos)
    _validar_semilla(semilla)

    # --- Validación de estabilidad por estación ------------------------------
    media_recepcion = (min_servicio_recepcion + max_servicio_recepcion) / 2
    _verificar_estabilidad(
        lambda_por_hora, media_recepcion, n_servidores_recepcion,
        estacion="recepcion",
    )
    media_promedio_cajas = sum(medias_cajas) / len(medias_cajas)
    _verificar_estabilidad(
        lambda_por_hora, media_promedio_cajas, n_servidores_cajas,
        estacion="cajas",
    )

    # --- Configuración completa ----------------------------------------------
    servidores_recepcion = [
        {
            "id": f"r{i + 1}",
            "servicio": {
                "tipo": "uniforme",
                "min": min_servicio_recepcion,
                "max": max_servicio_recepcion,
            },
        }
        for i in range(n_servidores_recepcion)
    ]
    servidores_cajas = [
        {
            "id": f"c{i + 1}",
            "servicio": {"tipo": "exponencial", "media": media},
        }
        for i, media in enumerate(medias_cajas)
    ]

    return {
        "simulacion": {
            "nombre": "Método 2 - Colas múltiples, múltiples servidores",
            "metodo": "secuencial",
            "duracion_minutos": duracion_minutos,
            "semilla": semilla,
            "llegada": {
                "distribucion": "poisson",
                "lambda_por_hora": lambda_por_hora,
            },
            "estacion_entrada": "recepcion",
        },
        "estaciones": [
            {
                "id": "recepcion",
                "servidores": servidores_recepcion,
                "colas": {
                    "tipo": "unica",
                    "cantidad": 1,
                },
                "salidas": [
                    {"hacia": "cajas", "probabilidad": 1.0},
                ],
            },
            {
                "id": "cajas",
                "servidores": servidores_cajas,
                "colas": {
                    "tipo": "multiple",
                    "cantidad": n_servidores_cajas,
                    "reparticion": reparticion,
                },
                "salidas": [],
            },
        ],
    }


# --------------------------------------------------------------------------
# Secuencial: clientes preferenciales · Responsable: Edwin
# --------------------------------------------------------------------------

def _secuencial_preferencial(
    *,
    lambda_por_hora: int | float = 18,
    n_servidores_triaje: int = 1,
    media_servicio_triaje: int | float = 2,
    n_servidores_especialistas: int = 2,
    media_servicio_especialistas: int | float = 5,
    proporcion_preferenciales: int | float = 0.3,
    duracion_minutos: int | float = 480,
    semilla: int = 77,
) -> dict:
    """
    Variante 3 (Método 2): método secuencial, clientes preferenciales en la segunda estación.

    Con los valores por defecto reproduce
    examples/configs_ejemplo/07_secuencial_preferencial.json
    (triaje: 1 servidor exponencial de media 2 → especialistas: 2 servidores
    exponenciales de media 5, colas "preferencial" con cantidad 2;
    λ = 18/h, proporción 0.3, semilla 77).

    Args:
        lambda_por_hora: llegadas por hora (proceso de Poisson), mayor que 0.
        n_servidores_triaje: servidores en triaje, entero >= 1.
        media_servicio_triaje: tiempo medio de servicio en triaje (exponencial), > 0.
        n_servidores_especialistas: servidores en especialistas, entero >= 1.
        media_servicio_especialistas: tiempo medio de servicio en especialistas (exponencial), > 0.
        proporcion_preferenciales: fracción de clientes preferenciales en (0, 1).
        duracion_minutos: duración de la simulación en minutos, > 0.
        semilla: semilla entera del generador aleatorio.

    Returns:
        Configuración válida según el contrato de entrada (config.validar_config).
    """
    # --- Validación de parámetros --------------------------------------------
    _validar_numero_positivo("lambda_por_hora", lambda_por_hora)
    _validar_entero_minimo("n_servidores_triaje", n_servidores_triaje)
    _validar_numero_positivo("media_servicio_triaje", media_servicio_triaje)
    _validar_entero_minimo("n_servidores_especialistas", n_servidores_especialistas)
    _validar_numero_positivo("media_servicio_especialistas", media_servicio_especialistas)
    _validar_proporcion("proporcion_preferenciales", proporcion_preferenciales)
    _validar_numero_positivo("duracion_minutos", duracion_minutos)
    _validar_semilla(semilla)

    # --- Validación de estabilidad por estación ------------------------------
    _verificar_estabilidad(
        lambda_por_hora, media_servicio_triaje, n_servidores_triaje,
        estacion="triaje",
    )
    _verificar_estabilidad(
        lambda_por_hora, media_servicio_especialistas, n_servidores_especialistas,
        estacion="especialistas",
    )

    # --- Configuración completa ----------------------------------------------
    return {
        "simulacion": {
            "nombre": "Método 2 - Preferencial",
            "metodo": "secuencial",
            "duracion_minutos": duracion_minutos,
            "semilla": semilla,
            "llegada": {
                "distribucion": "poisson",
                "lambda_por_hora": lambda_por_hora,
            },
            "clientes_preferenciales": {
                "proporcion": proporcion_preferenciales,
            },
            "estacion_entrada": "triaje",
        },
        "estaciones": [
            {
                "id": "triaje",
                "servidores": _servidores_exponenciales(
                    n_servidores_triaje, media_servicio_triaje, prefijo="t"
                ),
                "colas": {
                    "tipo": "unica",
                    "cantidad": 1,
                },
                "salidas": [
                    {"hacia": "especialistas", "probabilidad": 1.0},
                ],
            },
            {
                "id": "especialistas",
                "servidores": _servidores_exponenciales(
                    n_servidores_especialistas, media_servicio_especialistas, prefijo="e"
                ),
                "colas": {
                    "tipo": "preferencial",
                    "cantidad": 2,
                },
                "salidas": [],
            },
        ],
    }


# --------------------------------------------------------------------------
# Secuencial: colas múltiples con servidor único · Responsable: Edwin
# --------------------------------------------------------------------------

def _secuencial_servidor_unico(
    *,
    lambda_por_hora: int | float = 15,
    n_servidores_filtro: int = 1,
    media_servicio_filtro: int | float = 1,
    n_colas_taquilla: int = 3,
    min_servicio_taquilla: int | float = 2,
    max_servicio_taquilla: int | float = 4,
    reparticion: str = "aleatoria",
    duracion_minutos: int | float = 480,
    semilla: int = 88,
) -> dict:
    """
    Variante 4 (Método 2): método secuencial, varias colas y un solo servidor en la segunda estación.

    Con los valores por defecto reproduce
    examples/configs_ejemplo/08_secuencial_servidor_unico.json
    (filtro: 1 servidor exponencial de media 1 → taquilla: 1 servidor
    uniforme [2, 4] con id "s_unico", 3 colas "aleatoria"; λ = 15/h, semilla 88).

    Args:
        lambda_por_hora: llegadas por hora (proceso de Poisson), mayor que 0.
        n_servidores_filtro: servidores en filtro, entero >= 1.
        media_servicio_filtro: tiempo medio de servicio en filtro (exponencial), > 0.
        n_colas_taquilla: número de colas en taquilla, entero >= 2.
        min_servicio_taquilla: límite inferior del servicio uniforme en taquilla (>= 0).
        max_servicio_taquilla: límite superior del servicio uniforme en taquilla (> min).
        reparticion: estrategia de reparto en taquilla ("round_robin", "aleatoria", "mas_corta").
        duracion_minutos: duración de la simulación en minutos, > 0.
        semilla: semilla entera del generador aleatorio.

    Returns:
        Configuración válida según el contrato de entrada (config.validar_config).
    """
    # --- Validación de parámetros --------------------------------------------
    _validar_numero_positivo("lambda_por_hora", lambda_por_hora)
    _validar_entero_minimo("n_servidores_filtro", n_servidores_filtro)
    _validar_numero_positivo("media_servicio_filtro", media_servicio_filtro)
    _validar_entero_minimo("n_colas_taquilla", n_colas_taquilla, minimo=2)
    _validar_servicio_uniforme(
        "min_servicio_taquilla", min_servicio_taquilla,
        "max_servicio_taquilla", max_servicio_taquilla,
    )
    _validar_reparticion(reparticion)
    _validar_numero_positivo("duracion_minutos", duracion_minutos)
    _validar_semilla(semilla)

    # --- Validación de estabilidad por estación ------------------------------
    _verificar_estabilidad(
        lambda_por_hora, media_servicio_filtro, n_servidores_filtro,
        estacion="filtro",
    )
    media_taquilla = (min_servicio_taquilla + max_servicio_taquilla) / 2
    _verificar_estabilidad(
        lambda_por_hora, media_taquilla, 1,
        estacion="taquilla",
    )

    # --- Configuración completa ----------------------------------------------
    return {
        "simulacion": {
            "nombre": "Método 2 - Colas múltiples, servidor único",
            "metodo": "secuencial",
            "duracion_minutos": duracion_minutos,
            "semilla": semilla,
            "llegada": {
                "distribucion": "poisson",
                "lambda_por_hora": lambda_por_hora,
            },
            "estacion_entrada": "filtro",
        },
        "estaciones": [
            {
                "id": "filtro",
                "servidores": _servidores_exponenciales(
                    n_servidores_filtro, media_servicio_filtro, prefijo="f"
                ),
                "colas": {
                    "tipo": "unica",
                    "cantidad": 1,
                },
                "salidas": [
                    {"hacia": "taquilla", "probabilidad": 1.0},
                ],
            },
            {
                "id": "taquilla",
                "servidores": [
                    {
                        "id": "s_unico",
                        "servicio": {
                            "tipo": "uniforme",
                            "min": min_servicio_taquilla,
                            "max": max_servicio_taquilla,
                        },
                    }
                ],
                "colas": {
                    "tipo": "multiple",
                    "cantidad": n_colas_taquilla,
                    "reparticion": reparticion,
                },
                "salidas": [],
            },
        ],
    }


# ==========================================================================
# Tabla de despacho: (metodo, variante) -> función constructora.
# Cubre las 8 combinaciones; no hace falta editarla para implementar una.
# ==========================================================================

_CONSTRUCTORES = {
    ("paralelo", "cola_unica_multiples_servidores"): _paralelo_cola_unica,
    ("paralelo", "colas_multiples_multiples_servidores"): _paralelo_colas_multiples,
    ("paralelo", "colas_multiples_preferencial_multiples_servidores"): _paralelo_preferencial,
    ("paralelo", "colas_multiples_servidor_unico"): _paralelo_servidor_unico,
    ("secuencial", "cola_unica_multiples_servidores"): _secuencial_cola_unica,
    ("secuencial", "colas_multiples_multiples_servidores"): _secuencial_colas_multiples,
    ("secuencial", "colas_multiples_preferencial_multiples_servidores"): _secuencial_preferencial,
    ("secuencial", "colas_multiples_servidor_unico"): _secuencial_servidor_unico,
}
