# Documento de Diseño: f1-competitive-loop

## Overview

Este documento describe la expansión del simulador 2D de Fórmula 1 (`juego_f1.py`) con un
bucle de juego competitivo completo. Se añaden cuatro subsistemas: audio forzado con orden
correcto de inicialización, línea de meta extendida con sistema antifraude de vueltas,
inteligencia artificial de rivales por waypoints, e interfaz competitiva con tabla de
posiciones en tiempo real.

**Regla de oro**: las físicas del jugador, el renderizado de `pista_cota2.png`, el minimapa
y el layout de los HUDs actuales **no se modifican**. Todos los cambios son aditivos o
reemplazan únicamente la lógica de checkpoints existente (`cp1_passed` / `cp2_passed`).

---

## Architecture

### Diagrama de Componentes

```mermaid
graph TD
    subgraph Inicialización
        A1[pygame.mixer.pre_init] --> A2[pygame.init]
        A2 --> A3[Cargar musica_f1.ogg]
    end

    subgraph Datos_Globales
        B1[WAYPOINTS lista 20 coords]
        B2[FINISH_NORM / CP_MITAD_NORM]
        B3[finish_rect_world / cp_mitad_rect]
    end

    subgraph Entidades
        C1[Jugador\npos_x, pos_y, angle\nspeed, paso_mitad, vueltas]
        C2[Rival Azul\nClase Rival]
        C3[Rival Verde\nClase Rival]
        C4[Rival Amarillo\nClase Rival]
    end

    subgraph Lógica_por_Frame
        D1[update_rival\nIA waypoints]
        D2[check_checkpoints_rival\nantifraude bots]
        D3[check_checkpoints_jugador\nantifraude jugador]
        D4[calcular_posiciones\nordenar entidades]
    end

    subgraph Renderizado
        E1[draw_rivals\npolígono monoplaza]
        E2[draw_player_label\nJugador 30px arriba]
        E3[draw_hud_extendido\npanel 240x200 + tabla]
    end

    Datos_Globales --> Lógica_por_Frame
    Entidades --> Lógica_por_Frame
    Lógica_por_Frame --> Renderizado
```

### Diagrama de Flujo de Estados del Juego

```mermaid
stateDiagram-v2
    [*] --> STATE_WAITING : reset_game()
    STATE_WAITING --> STATE_RACING : semáforo completo GO!
    STATE_RACING --> STATE_FINISHED : jugador completa TOTAL_LAPS vueltas
    STATE_FINISHED --> STATE_WAITING : tecla R reinicio

    state STATE_RACING {
        [*] --> Movimiento
        Movimiento --> CheckCP_Mitad : colisión cp_mitad_rect
        CheckCP_Mitad --> paso_mitad_True
        paso_mitad_True --> CheckMeta : colisión finish_rect_world
        CheckMeta --> VueltaValida : paso_mitad == True
        VueltaValida --> [*] : lap += 1 paso_mitad = False
    }
```

### Diagrama de Secuencia — Vuelta Antifraude

```mermaid
sequenceDiagram
    participant E as Entidad jugador o bot
    participant CP as Checkpoint Mitad
    participant FM as Línea de Meta

    E->>CP: colisiona con cp_mitad_rect
    CP-->>E: paso_mitad = True

    E->>FM: colisiona con finish_rect_world
    alt paso_mitad == True
        FM-->>E: vueltas += 1 paso_mitad = False
    else paso_mitad == False
        FM-->>E: ignorado vuelta inválida
    end
```

---

## Components and Interfaces

### Componente 1: Sistema de Audio

**Propósito**: Garantizar que el mixer de Pygame se inicialice con los parámetros correctos
antes de cargar el archivo `.ogg`.

**Interfaz**:
```python
# Orden obligatorio en main()
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()

try:
    pygame.mixer.music.load(os.path.join(base_dir, "musica_f1.ogg"))
    pygame.mixer.music.set_volume(0.5)
    pygame.mixer.music.play(-1)
except Exception as e:
    print(f"[WARN] Audio no disponible: {e}")
```

**Responsabilidades**:
- Llamar `pre_init` antes de `pygame.init()` para fijar frecuencia y buffer
- Envolver la carga en `try/except` para no bloquear el juego si falta el archivo

---

### Componente 2: Sistema de Checkpoints Antifraude

**Propósito**: Reemplazar el sistema de dos checkpoints (`cp1_passed`, `cp2_passed`) por
un único checkpoint intermedio (`paso_mitad`) que valida vueltas en sentido correcto.

**Interfaz**:
```python
def build_finish_line_surf(width: int = 250, height: int = 40,
                           squares: int = 10) -> pygame.Surface: ...

def check_checkpoints_jugador(
    car_pt:            pygame.Rect,
    cp_mitad_rect:     pygame.Rect,
    finish_rect_world: pygame.Rect
) -> None: ...   # modifica paso_mitad, lap, best_lap_ms, state (nonlocal)
```

**Responsabilidades**:
- Detectar cruce del checkpoint intermedio (recta trasera)
- Validar que el cruce de meta sea precedido por el checkpoint intermedio
- Actualizar `lap`, `best_lap_ms` y `state` del jugador

---

### Componente 3: Clase `Rival`

**Propósito**: Representar un coche rival controlado por IA que sigue una lista de waypoints
en sentido antihorario alrededor del circuito COTA.

**Interfaz**:
```python
class Rival:
    def __init__(self, nombre: str, color: tuple[int,int,int],
                 velocidad: float, wp_start: int = 0) -> None: ...

    def update(self, waypoints: list[tuple[float, float]]) -> None: ...

    def check_checkpoints(self, cp_mitad_rect: pygame.Rect,
                          finish_rect_world: pygame.Rect) -> None: ...

    def draw(self, screen: pygame.Surface, ox: float, oy: float) -> None: ...

    def get_minimap_pos(self) -> tuple[float, float]: ...
```

**Responsabilidades**:
- Navegar el circuito siguiendo waypoints con giro suave
- Mantener su propio estado antifraude (`paso_mitad`, `vueltas`)
- Renderizarse como polígono de monoplaza simplificado (trapecio + nariz)

---

### Componente 4: Interfaz Competitiva

**Propósito**: Mostrar la posición del jugador respecto a los rivales y etiquetar el sprite
del jugador en pantalla.

**Interfaz**:
```python
def calcular_posiciones(
    jugador_vueltas: int,
    jugador_wp:      int,
    rivales:         list[Rival]
) -> list[dict]: ...   # retorna lista ordenada de {"nombre", "color", "vueltas", "wp"}

def draw_hud(
    surface: pygame.Surface, font_hud: pygame.font.Font,
    font_small: pygame.font.Font, state: str, lap: int,
    total_laps: int, lap_time_ms: int, best_lap_ms: int | None,
    speed_kmh: float, off_track: bool,
    posiciones: list[dict]   # NUEVO
) -> None: ...

def draw_player_label(screen: pygame.Surface,
                      font_small: pygame.font.Font) -> None: ...
```

**Responsabilidades**:
- Ordenar las 4 entidades por vueltas completadas y waypoint actual
- Extender el panel HUD de 130 px a 200 px de altura
- Dibujar la etiqueta "(Jugador)" centrada 30 px sobre el sprite

---

## Data Models

### Modelo 1: Estado del Jugador (variables en `main`)

```python
# Variables existentes (sin cambios)
pos_x:  float   # posición X en mundo
pos_y:  float   # posición Y en mundo
speed:  float   # velocidad en px/frame
angle:  float   # ángulo en grados
lap:    int     # vuelta actual (empieza en 1)

# Variables reemplazadas / nuevas
paso_mitad: bool = False   # reemplaza cp1_passed y cp2_passed
# 'lap' ya existía; se usa como vueltas_completadas = lap - 1
```

**Reglas de validación**:
- `paso_mitad` solo puede ser `True` si la entidad cruzó `cp_mitad_rect` en la vuelta actual
- `lap` nunca supera `TOTAL_LAPS + 1`

---

### Modelo 2: Clase `Rival`

```python
class Rival:
    pos_x:           float   # coordenada X en mundo [0, WORLD_SIZE]
    pos_y:           float   # coordenada Y en mundo [0, WORLD_SIZE]
    velocidad:       float   # px/frame, rango [5.5, 7.5]
    angulo:          float   # grados, rango [0, 360)
    target_waypoint: int     # índice en WAYPOINTS, rango [0, len(WAYPOINTS)-1]
    paso_mitad:      bool    # antifraude
    vueltas:         int     # vueltas completadas >= 0
    color:           tuple   # (R, G, B), valores en [0, 255]
    nombre:          str     # identificador para HUD
```

**Reglas de validación**:
- `velocidad` en `[5.5, 7.5]` px/frame
- `target_waypoint` siempre en `[0, len(WAYPOINTS) - 1]` (módulo circular)
- `vueltas >= 0` en todo momento

---

### Modelo 3: Waypoints COTA

```python
WAYPOINTS: list[tuple[float, float]] = [
    (1200, 3520),  # 0  Recta principal
    ( 720, 3280),  # 1  T1
    ( 480, 2880),  # 2  T2
    ( 600, 2400),  # 3  T3
    ( 880, 2080),  # 4  Eses inicio
    (1200, 1920),  # 5  Eses medio
    (1520, 1680),  # 6  Eses salida
    (1800, 1520),  # 7  T8
    (2080, 1280),  # 8  T9
    (2320,  880),  # 9  T10
    (2600,  720),  # 10 T11
    (2880,  800),  # 11 Recta trasera inicio
    (3120, 1120),  # 12 T12
    (3200, 1600),  # 13 T13
    (3000, 2080),  # 14 T14
    (2720, 2480),  # 15 T15
    (2400, 2800),  # 16 T16
    (2080, 3120),  # 17 T17
    (1760, 3360),  # 18 T18
    (1440, 3520),  # 19 Vuelta a meta
]
WAYPOINT_RADIUS = 150   # px — umbral para avanzar al siguiente punto
```

---

### Modelo 4: Entrada de Clasificación

```python
# Diccionario retornado por calcular_posiciones()
EntradaClasificacion = {
    "nombre":  str,              # "Jugador", "Azul", "Verde", "Amarillo"
    "color":   tuple[int,int,int],
    "vueltas": int,              # vueltas completadas
    "wp":      int,              # target_waypoint actual (desempate)
}
```

---

## Correctness Properties

### Property 1: Antifraude — vueltas solo cuentan con checkpoint intermedio

Para toda entidad (jugador o rival), `vueltas` solo incrementa si `paso_mitad == True`
en el momento de cruzar `finish_rect_world`. Tras el incremento, `paso_mitad` se resetea
a `False` inmediatamente. `paso_mitad` solo puede volverse `True` al colisionar con
`cp_mitad_rect`.

### Property 2: Waypoint circular de rivales

Para todo rival, `target_waypoint` siempre pertenece al rango `[0, len(WAYPOINTS) - 1]`
en cualquier frame. El avance es estrictamente circular: al llegar al último waypoint,
el siguiente es el índice 0.

### Property 3: Orden de clasificación consistente

La lista retornada por `calcular_posiciones` siempre tiene exactamente 4 elementos.
Para todo par de posiciones `i < j`: `posiciones[i].vueltas >= posiciones[j].vueltas`.
Si `posiciones[i].vueltas == posiciones[j].vueltas`, entonces
`posiciones[i].wp >= posiciones[j].wp`.

### Property 4: Giro suave de rivales acotado

El cambio de ángulo de un rival por frame nunca supera `STEER_SPEED_BOT` grados en
valor absoluto, garantizando que los bots no teletransporten su orientación.

### Property 5: Renderizado de etiqueta del jugador

La etiqueta "(Jugador)" siempre se renderiza centrada en `(CENTER_X, CENTER_Y - 30)`,
independientemente de la posición del jugador en el mundo.

---

## Error Handling

### Escenario 1: Archivo de audio no disponible

**Condición**: `musica_f1.ogg` no existe o está corrupto.
**Respuesta**: El bloque `try/except` captura la excepción y muestra un `[WARN]` en consola.
**Recuperación**: El juego continúa sin música; todas las demás funciones operan normalmente.

---

### Escenario 2: Rival fuera del mapa

**Condición**: Un waypoint apunta a coordenadas fuera del asfalto visible.
**Respuesta**: El rival navega hacia el waypoint igualmente; no hay detección de colisión
con la máscara para los bots (por diseño, para mantener rendimiento).
**Recuperación**: El rival vuelve al asfalto al alcanzar el siguiente waypoint válido.

---

### Escenario 3: División por cero en cálculo de ángulo

**Condición**: `dx == 0` y `dy == 0` (rival exactamente sobre el waypoint objetivo).
**Respuesta**: `math.atan2(0, 0)` retorna `0.0` en Python — comportamiento seguro.
**Recuperación**: El rival avanza al siguiente waypoint en el mismo frame (distancia < WAYPOINT_RADIUS).

---

### Escenario 4: Reinicio durante la carrera

**Condición**: El jugador presiona `R` en cualquier estado.
**Respuesta**: `reset_game()` reinicia todas las variables del jugador Y de los rivales.
**Recuperación**: Estado completamente limpio; los rivales vuelven a sus waypoints de inicio.

---

## Testing Strategy

### Enfoque de Pruebas Unitarias

Probar cada componente de forma aislada:

- `build_finish_line_surf(250, 40, 10)` → verificar tamaño y patrón damero
- `calcular_posiciones(...)` → verificar orden con casos de empate y sin empate
- `Rival.update(waypoints)` → verificar avance de `target_waypoint` al entrar en radio
- Lógica antifraude → verificar que `vueltas` no incrementa sin `paso_mitad == True`

### Enfoque de Pruebas Basadas en Propiedades

**Librería**: `hypothesis` (ya presente en el proyecto)

Propiedades a verificar:
- Para cualquier secuencia de colisiones, `vueltas` nunca es negativo
- Para cualquier lista de 4 entidades, `calcular_posiciones` retorna exactamente 4 elementos ordenados
- Para cualquier ángulo inicial y waypoint objetivo, `target_waypoint` siempre queda en `[0, N-1]`

### Enfoque de Pruebas de Integración

- Ejecutar el juego en modo headless (sin display) durante N frames y verificar que
  los rivales avanzan waypoints y acumulan vueltas correctamente
- Verificar que `reset_game()` deja todos los contadores en cero

---

## Performance Considerations

- Los rivales no usan detección de colisión con la máscara de pista (solo waypoints),
  manteniendo el costo por frame en O(n_rivales × 1) ≈ O(3) operaciones de navegación.
- `calcular_posiciones` ordena 4 elementos → costo despreciable O(4 log 4).
- La geometría de cada rival se calcula en tiempo real con 7 puntos por polígono;
  no se necesita pre-renderizado ni caché de superficies.
- El panel HUD extendido (200 px vs 130 px) no impacta el rendimiento de renderizado.

---

## Security Considerations

No aplica para un juego local de escritorio. Sin embargo:

- El bloque `try/except` en la carga de audio evita que archivos externos malformados
  detengan la ejecución.
- No se leen archivos de configuración externos ni se aceptan entradas de red.

---

## Dependencies

- `pygame >= 2.0` (ya presente) — soporte nativo `.ogg` vía SDL_mixer
- `math` (stdlib) — `atan2`, `cos`, `sin`, `radians`, `degrees`, `sqrt`, `hypot`
- `musica_f1.ogg` (ya presente en el directorio del proyecto)
- `pista_cota2.png` (ya presente) — no se modifica
- `auto.png` (ya presente) — no se modifica
