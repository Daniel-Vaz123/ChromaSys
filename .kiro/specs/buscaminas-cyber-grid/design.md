# Design Document — Buscaminas Cyber-Grid

## Overview

Buscaminas Cyber-Grid es un módulo Python/Pygame standalone que implementa el clásico Minesweeper con estética cyberpunk. El módulo se divide en tres capas bien separadas:

1. **Motor** (`MotorBuscaminas`) — lógica pura del juego: tablero, distribución de minas, flood-fill, detección de victoria/derrota.
2. **Renderer** (`RendererBuscaminas`) — renderizado Pygame: HUD, tablero, pantallas de fin de juego.
3. **Bucle principal** (`main()`) — event loop de Pygame que conecta Motor y Renderer.

La integración con ChromaSys se realiza añadiendo una tarjeta en `vista_gui.py` y un launcher `_lanzar_buscaminas()` que ejecuta `juego_buscaminas.py` como subproceso independiente, idéntico al patrón ya usado por `_lanzar_barcos()`.

---

## Architecture

```mermaid
graph TD
    A[vista_gui.py<br/>ChromaSys GUI] -->|subprocess.Popen| B[juego_buscaminas.py<br/>Proceso independiente]
    B --> C[main()]
    C --> D[MotorBuscaminas]
    C --> E[RendererBuscaminas]
    D -->|estado del tablero| E
    E -->|eventos Pygame| C
    C -->|eventos ratón/teclado| D
```

El proceso `juego_buscaminas.py` es completamente autónomo: no comparte memoria ni sockets con ChromaSys. La comunicación es unidireccional (ChromaSys lo lanza; el proceso termina cuando el usuario presiona ESC).

---

## Components and Interfaces

### `Celda` (dataclass)

```python
@dataclass
class Celda:
    mina:    bool = False
    vecinas: int  = 0          # 0-8
    estado:  str  = "OCULTA"   # "OCULTA" | "REVELADA" | "BANDERA"
```

### `MotorBuscaminas`

| Método | Firma | Descripción |
|---|---|---|
| `__init__` | `() -> None` | Crea tablero 10×10 de Celdas en estado OCULTA. |
| `reiniciar` | `() -> None` | Resetea tablero, cronómetro y estado de partida. |
| `primer_clic` | `(fila: int, col: int) -> None` | Distribuye 15 minas evitando zona segura; calcula vecinas. |
| `revelar` | `(fila: int, col: int) -> None` | Revela celda; dispara flood-fill si vecinas==0; detecta victoria/derrota. |
| `toggle_bandera` | `(fila: int, col: int) -> None` | Alterna OCULTA↔BANDERA. |
| `flood_fill` | `(fila: int, col: int) -> None` | Recursión interna; no debe llamarse desde fuera. |
| `verificar_victoria` | `() -> bool` | True si todas las celdas no-mina están REVELADAS. |
| `tick` | `() -> None` | Incrementa cronómetro si estado == ACTIVA. Llamar cada segundo. |

**Atributos públicos:**

| Atributo | Tipo | Descripción |
|---|---|---|
| `tablero` | `list[list[Celda]]` | Matriz 10×10. |
| `estado_partida` | `str` | `"ESPERA"` \| `"ACTIVA"` \| `"VICTORIA"` \| `"GAME_OVER"` |
| `segundos` | `int` | Tiempo transcurrido en segundos. |
| `banderas` | `int` | Número de banderas colocadas. |
| `primer_clic_hecho` | `bool` | False hasta el primer clic izquierdo. |

### `RendererBuscaminas`

| Método | Firma | Descripción |
|---|---|---|
| `__init__` | `(motor: MotorBuscaminas) -> None` | Inicializa Pygame, crea ventana 600×700. |
| `dibujar` | `() -> None` | Dibuja HUD + tablero en cada frame. |
| `dibujar_hud` | `() -> None` | Cronómetro MM:SS + contador minas. |
| `dibujar_tablero` | `() -> None` | Itera tablero y dibuja cada celda. |
| `dibujar_celda` | `(fila: int, col: int, celda: Celda) -> None` | Dibuja una celda individual. |
| `dibujar_overlay` | `() -> None` | Pantalla de VICTORIA o GAME_OVER. |
| `pixel_a_celda` | `(px: int, py: int) -> tuple[int,int] \| None` | Convierte coordenadas de pantalla a (fila, col). |

### `main()` — Bucle principal

```
inicializar Pygame
motor = MotorBuscaminas()
renderer = RendererBuscaminas(motor)
clock = pygame.time.Clock()
ultimo_tick = tiempo_actual()

loop:
    for evento in pygame.event.get():
        si QUIT o ESC → salir
        si KEYDOWN R → motor.reiniciar()
        si MOUSEBUTTONDOWN botón=1 (izquierdo):
            (fila, col) = renderer.pixel_a_celda(evento.pos)
            si fila,col válidos y estado_partida en {ESPERA, ACTIVA}:
                si no primer_clic_hecho → motor.primer_clic(fila, col)
                motor.revelar(fila, col)
        si MOUSEBUTTONDOWN botón=3 (derecho):
            (fila, col) = renderer.pixel_a_celda(evento.pos)
            si fila,col válidos y estado_partida en {ESPERA, ACTIVA}:
                motor.toggle_bandera(fila, col)

    si tiempo_actual() - ultimo_tick >= 1000ms:
        motor.tick()
        ultimo_tick = tiempo_actual()

    renderer.dibujar()
    clock.tick(60)
```

---

## Data Models

### Estructura de la Matriz

```
tablero[fila][col]   fila ∈ [0,9],  col ∈ [0,9]

Índices visuales:
  fila 0 = fila superior del tablero
  col  0 = columna izquierda del tablero

Coordenadas de pantalla → celda:
  col  = (px - 0)   // CELL_SIZE          (CELL_SIZE = 60 px)
  fila = (py - 100) // CELL_SIZE          (HUD ocupa 100 px superiores)
```

### Paleta de Colores

| Elemento | Color Hex |
|---|---|
| Fondo ventana / HUD | `#121212` |
| Celda OCULTA relleno | `#1E2A3A` |
| Celda OCULTA borde | `#2E4A6A` |
| Celda REVELADA relleno | `#0D1117` |
| Número 1 | `#00AEEF` |
| Número 2 | `#39FF14` |
| Número 3 | `#FF3131` |
| Número 4 | `#BF5FFF` |
| Número 5 | `#FF8C00` |
| Números 6-8 | `#FFFFFF` |
| Bandera | `#F0C040` |
| Mina (derrota) | `#FF0040` |
| Texto HUD / overlay | `#E8EAF0` |
| Acento cyan | `#00E5FF` |

### Constantes del Módulo

```python
FILAS       = 10
COLS        = 10
MINAS       = 15
CELL_SIZE   = 60      # px por celda
HUD_HEIGHT  = 100     # px del HUD
ANCHO       = COLS * CELL_SIZE          # 600
ALTO        = HUD_HEIGHT + FILAS * CELL_SIZE  # 700
FPS         = 60
```

---

## Pseudocódigo del Flood-Fill

```
función flood_fill(fila, col):
    # Condición de parada: fuera de límites
    SI fila < 0 O fila >= FILAS O col < 0 O col >= COLS:
        RETORNAR

    celda = tablero[fila][col]

    # Condición de parada: celda ya procesada o protegida
    SI celda.estado == REVELADA O celda.estado == BANDERA:
        RETORNAR

    # Revelar la celda actual
    celda.estado = REVELADA

    # Condición de parada: celda con vecinas (borde de zona vacía)
    SI celda.vecinas > 0:
        RETORNAR

    # Propagar a las 8 direcciones
    PARA CADA (df, dc) EN [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]:
        flood_fill(fila + df, col + dc)
```

**Análisis de terminación:** La recursión termina porque cada llamada marca la celda como REVELADA antes de propagar, y la condición de parada `estado == REVELADA` impide revisitar celdas. El número de celdas es finito (100), por lo que la profundidad máxima de recursión es 100.

### Pseudocódigo de Distribución de Minas (Primer Clic Seguro)

```
función primer_clic(fila_clic, col_clic):
    # Construir zona segura
    zona_segura = conjunto vacío
    PARA CADA (df, dc) EN [(-1,-1),(-1,0),(-1,1),(0,-1),(0,0),(0,1),(1,-1),(1,0),(1,1)]:
        nf = fila_clic + df
        nc = col_clic  + dc
        SI 0 <= nf < FILAS Y 0 <= nc < COLS:
            zona_segura.agregar((nf, nc))

    # Candidatos para minas
    candidatos = [(f, c) PARA f EN 0..9, c EN 0..9 SI (f,c) NO EN zona_segura]

    # Seleccionar 15 posiciones aleatorias sin reemplazo
    posiciones_minas = muestra_aleatoria(candidatos, MINAS)

    # Colocar minas
    PARA CADA (f, c) EN posiciones_minas:
        tablero[f][c].mina = True

    # Calcular vecinas para todas las celdas
    PARA CADA fila EN 0..9:
        PARA CADA col EN 0..9:
            SI NO tablero[fila][col].mina:
                tablero[fila][col].vecinas = contar_minas_adyacentes(fila, col)

    primer_clic_hecho = True
    estado_partida    = "ACTIVA"

función contar_minas_adyacentes(fila, col):
    conteo = 0
    PARA CADA (df, dc) EN [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]:
        nf = fila + df
        nc = col  + dc
        SI 0 <= nf < FILAS Y 0 <= nc < COLS Y tablero[nf][nc].mina:
            conteo += 1
    RETORNAR conteo
```

---

## Correctness Properties

*Una propiedad es una característica o comportamiento que debe mantenerse verdadero en todas las ejecuciones válidas del sistema — esencialmente, una declaración formal sobre lo que el sistema debe hacer. Las propiedades sirven como puente entre especificaciones legibles por humanos y garantías de corrección verificables por máquina.*

### Propiedad 1: Conteo exacto de minas

*Para cualquier* tablero inicializado tras el primer clic, la suma de `celda.mina == True` sobre todas las celdas debe ser exactamente 15.

**Valida: Requisito 1.2**

---

### Propiedad 2: Zona segura libre de minas

*Para cualquier* posición de primer clic `(f, c)` válida, ninguna de las celdas en la zona segura (la celda misma y sus hasta 8 vecinas) debe contener mina después de la distribución.

**Valida: Requisito 1.2, Requisito 3.6**

---

### Propiedad 3: Consistencia del conteo de vecinas

*Para cualquier* celda no-mina `(f, c)` en un tablero inicializado, el valor `tablero[f][c].vecinas` debe ser igual al número de celdas adyacentes que tienen `mina == True`.

**Valida: Requisito 1.3, Requisito 1.4**

---

### Propiedad 4: Flood-fill no revela celdas con bandera

*Para cualquier* tablero con al menos una celda en estado BANDERA, ejecutar flood-fill desde cualquier celda vacía no debe cambiar el estado de ninguna celda BANDERA.

**Valida: Requisito 2.4**

---

### Propiedad 5: Flood-fill es idempotente

*Para cualquier* tablero, ejecutar flood-fill dos veces desde la misma celda debe producir el mismo estado del tablero que ejecutarlo una sola vez.

**Valida: Requisito 2.3, Requisito 2.6**

---

### Propiedad 6: Toggle de bandera es round-trip

*Para cualquier* celda con `estado == OCULTA`, aplicar `toggle_bandera` dos veces debe devolver la celda al estado OCULTA.

**Valida: Requisito 3.3, Requisito 3.4**

---

### Propiedad 7: Minas restantes = 15 − banderas

*Para cualquier* estado del tablero, el valor `minas_restantes` mostrado en el HUD debe ser igual a `15 − número de celdas con estado == BANDERA`.

**Valida: Requisito 4.4**

---

### Propiedad 8: Victoria implica cero celdas OCULTA no-mina

*Para cualquier* tablero en estado VICTORIA, no debe existir ninguna celda con `mina == False` y `estado == OCULTA`.

**Valida: Requisito 5.1**

---

## Error Handling

| Situación | Manejo |
|---|---|
| `pixel_a_celda` recibe coordenadas fuera del tablero | Retorna `None`; el bucle principal ignora el evento. |
| `flood_fill` con índices fuera de rango | Condición de guarda al inicio de la función; retorna sin excepción. |
| `subprocess.Popen` falla al lanzar `juego_buscaminas.py` | `_lanzar_buscaminas()` captura la excepción y muestra mensaje de error en `lbl_estado_buscaminas`. |
| Archivo `juego_buscaminas.py` no encontrado | `_lanzar_buscaminas()` verifica existencia con `os.path.isfile` antes de llamar a Popen. |
| Proceso ya en ejecución | `_lanzar_buscaminas()` verifica `poll() is None` y muestra advertencia sin lanzar nuevo proceso. |
| Pygame no inicializado correctamente | `main()` captura `pygame.error` y termina con mensaje en stderr. |

---

## Testing Strategy

### Enfoque dual

El módulo combina **tests unitarios** para casos concretos y **tests de propiedades** para invariantes universales.

- **Tests unitarios** (`test_buscaminas_unit.py`): verifican comportamientos específicos con ejemplos concretos (tablero vacío, celda en esquina, derrota inmediata).
- **Tests de propiedades** (`test_buscaminas_property.py`): usan **Hypothesis** (biblioteca PBT para Python) para verificar las 8 propiedades del diseño con entradas generadas aleatoriamente. Cada test ejecuta mínimo 100 iteraciones.

### Biblioteca PBT

**Hypothesis** — instalación: `pip install hypothesis`

Cada test de propiedad lleva un comentario de trazabilidad:
```python
# Feature: buscaminas-cyber-grid, Property N: <texto de la propiedad>
```

### Cobertura por capa

| Capa | Estrategia |
|---|---|
| `MotorBuscaminas` | Tests unitarios + tests de propiedades (Hypothesis) |
| `RendererBuscaminas` | Tests unitarios con superficie Pygame offscreen (sin ventana) |
| Integración `vista_gui.py` | Test unitario que verifica que `construir_menu_arcade` crea 4 columnas y el botón de Buscaminas existe |
| Bucle principal `main()` | No se testea directamente; se cubre mediante tests de Motor y Renderer |

### Configuración de Hypothesis

```python
from hypothesis import given, settings
from hypothesis import strategies as st

@settings(max_examples=100)
@given(st.integers(min_value=0, max_value=9),
       st.integers(min_value=0, max_value=9))
def test_zona_segura_libre_de_minas(fila, col):
    ...
```
