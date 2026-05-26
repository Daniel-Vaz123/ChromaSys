"""
Tests de propiedades para MotorBuscaminas — Buscaminas Cyber-Grid.
Usa Hypothesis para verificar invariantes universales del motor de juego.
"""

import sys
import os

# Asegurar que el directorio del proyecto está en el path
sys.path.insert(0, os.path.dirname(__file__))

from hypothesis import given, settings
from hypothesis import strategies as st

from juego_buscaminas import MotorBuscaminas, Celda, MINAS, FILAS, COLS


# ---------------------------------------------------------------------------
# Propiedad 6: Toggle de bandera es round-trip
# Feature: buscaminas-cyber-grid, Property 6: Toggle de bandera es round-trip
# ---------------------------------------------------------------------------

@settings(max_examples=100)
@given(
    st.integers(min_value=0, max_value=FILAS - 1),
    st.integers(min_value=0, max_value=COLS - 1),
)
def test_toggle_bandera_round_trip(fila: int, col: int) -> None:
    """
    Para cualquier celda OCULTA, llamar toggle_bandera dos veces debe devolver
    el estado a "OCULTA" y el contador de banderas al valor original.

    Valida: Requisitos 3.3, 3.4
    """
    motor = MotorBuscaminas()
    # La celda en (fila, col) comienza en estado OCULTA
    assert motor.tablero[fila][col].estado == "OCULTA"
    banderas_inicial = motor.banderas

    # Primer toggle: OCULTA → BANDERA
    motor.toggle_bandera(fila, col)
    assert motor.tablero[fila][col].estado == "BANDERA"
    assert motor.banderas == banderas_inicial + 1

    # Segundo toggle: BANDERA → OCULTA (round-trip)
    motor.toggle_bandera(fila, col)
    assert motor.tablero[fila][col].estado == "OCULTA"
    assert motor.banderas == banderas_inicial


# ---------------------------------------------------------------------------
# Propiedad 7: Minas restantes = 15 − banderas
# Feature: buscaminas-cyber-grid, Property 7: Minas restantes = 15 − banderas
# ---------------------------------------------------------------------------

@settings(max_examples=100)
@given(
    st.lists(
        st.tuples(
            st.integers(min_value=0, max_value=FILAS - 1),
            st.integers(min_value=0, max_value=COLS - 1),
        ),
        min_size=0,
        max_size=FILAS * COLS,
        unique=True,
    )
)
def test_minas_restantes_igual_minas_menos_banderas(posiciones: list) -> None:
    """
    Para cualquier número de banderas colocadas en celdas OCULTA,
    motor.minas_restantes debe ser igual a MINAS - motor.banderas.

    Valida: Requisito 4.4
    """
    motor = MotorBuscaminas()

    # Colocar banderas en las posiciones indicadas (todas parten en OCULTA)
    for fila, col in posiciones:
        motor.toggle_bandera(fila, col)

    # La propiedad debe mantenerse independientemente del número de banderas
    assert motor.minas_restantes == MINAS - motor.banderas


# ---------------------------------------------------------------------------
# Propiedad adicional: toggle_bandera ignora celdas REVELADAS
# ---------------------------------------------------------------------------

@settings(max_examples=100)
@given(
    st.integers(min_value=0, max_value=FILAS - 1),
    st.integers(min_value=0, max_value=COLS - 1),
)
def test_toggle_bandera_ignora_reveladas(fila: int, col: int) -> None:
    """
    toggle_bandera no debe modificar el estado ni el contador de banderas
    cuando la celda ya está REVELADA.

    Valida: Requisito 3.3
    """
    motor = MotorBuscaminas()
    # Forzar estado REVELADA directamente
    motor.tablero[fila][col].estado = "REVELADA"
    banderas_antes = motor.banderas

    motor.toggle_bandera(fila, col)

    assert motor.tablero[fila][col].estado == "REVELADA"
    assert motor.banderas == banderas_antes
