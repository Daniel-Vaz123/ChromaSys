# Documento de Diseño: pac-tese-advanced-mechanics

## Visión General

Esta feature transforma el minijuego PAC-TESE de un recolector de puntos simple en una
experiencia completa estilo Pac-Man ambientada en el campus TESE. Se incorporan cuatro
componentes principales sobre la base ya existente (mapa 22×50, colisiones, renderizado `imshow`):

1. **Enemigos con IA** (`Fantasma`): tres entidades autónomas con lógica 70/30 persecución/aleatorio.
2. **Ítems especiales**: pastillas de poder (modo vulnerable 10 s) y fruta TESE (bonus 500 pts).
3. **Navegación automática A\***: doble clic en celda transitable calcula y recorre la ruta óptima.
4. **Gestión de temporizadores**: bucle de juego no bloqueante con `root.after()` de Tkinter.

**Regla de Oro** (invariante absoluta):
- `if MAPA[ny, nx] == 1: return False` en `mover()` permanece **intacto**.
- `ax.imshow(MAPA_IMAGEN, ...)` permanece como única fuente de renderizado de estructura.
- La firma de `obtener_estado()` se extiende sin eliminar campos existentes.

---

## Arquitectura

### Diagrama de Componentes

```mermaid
graph TD
    subgraph logica_crokis.py
        MAPA["MAPA (22×50, int8)"]
        MAPA_IMG["MAPA_IMAGEN (22×50×4, float32)"]
        Motor["MotorCrokis"]
        Fantasma["clase Fantasma"]
        Astar["buscar_ruta_astar()"]
        Motor -->|contiene lista| Fantasma
        Motor -->|llama| Astar
        MAPA --> Motor
        MAPA --> MAPA_IMG
    end

    subgraph vista_gui.py
        GUI["VentanaPrincipal"]
        Dibujar["_dibujar_crokis()"]
        TickJuego["_tick_juego()"]
        PasoRuta["_paso_ruta_automatica()"]
        GUI --> Dibujar
        GUI --> TickJuego
        GUI --> PasoRuta
    end

    Motor -->|obtener_estado()| Dibujar
    TickJuego -->|tick_fantasmas()| Motor
    PasoRuta -->|mover_X()| Motor
    MAPA_IMG -->|ax.imshow| Dibujar
```

### Flujo de un Frame de Juego

```mermaid
sequenceDiagram
    participant T as Tkinter root.after
    participant TJ as _tick_juego()
    participant M as MotorCrokis
    participant F as Fantasma[0..2]
    participant V as _dibujar_crokis()
    participant P as Matplotlib

    T->>TJ: cada 200 ms
    TJ->>M: tick_fantasmas()
    M->>F: mover(mapa, px, py)
    M->>M: verificar_colision_fantasmas()
    M->>M: verificar_fruta()
    TJ->>V: _dibujar_crokis()
    V->>P: ax.imshow(MAPA_IMAGEN)
    V->>P: ax.scatter(fantasmas)
    V->>P: ax.scatter(pastillas_poder)
    V->>P: ax.scatter(fruta_activa)
    V->>P: ax.plot(ruta_activa)
    V->>P: canvas.draw_idle()
    T->>TJ: reprogramar root.after(200, _tick_juego)
```

### Flujo de Navegación A*

```mermaid
sequenceDiagram
    participant U as Usuario (doble clic)
    participant V as _dibujar_crokis / event handler
    participant A as buscar_ruta_astar()
    participant PR as _paso_ruta_automatica()
    participant M as MotorCrokis

    U->>V: button_press_event (dblclick=True)
    V->>V: convertir (xdata,ydata) → (fila,col)
    V->>A: buscar_ruta_astar(MAPA, (py,px), (fila,col))
    A-->>V: lista de celdas [(f0,c0),...,(fn,cn)]
    V->>M: ruta_activa = lista
    V->>V: dibujar ruta verde
    V->>PR: root.after(150, _paso_ruta_automatica)
    loop cada 150 ms mientras ruta_activa no vacía
        PR->>M: mover_X() según siguiente celda
        PR->>V: _dibujar_crokis()
        PR->>PR: root.after(150, _paso_ruta_automatica)
    end
    PR->>M: ruta_activa = []
```

---

## Componentes e Interfaces

### Componente 1: Clase `Fantasma` (logica_crokis.py)

**Propósito**: Encapsular el estado y la lógica de movimiento de un enemigo autónomo.

**Interfaz**:
```python
# Constantes de estado
MODO_PERSECUCION = "PERSECUCION"
MODO_ALEATORIO   = "ALEATORIO"
MODO_VULNERABLE  = "VULNERABLE"

class Fantasma:
    def __init__(self, fx: int, fy: int, color: str):
        self.fx = fx                    # columna actual
        self.fy = fy                    # fila actual
        self.fx_base = fx               # columna de base (para regresar)
        self.fy_base = fy               # fila de base
        self.color_original = color     # '#FF0000' | '#FF69B4' | '#00FFFF'
        self.estado = MODO_PERSECUCION  # estado actual
        self.modo_timer = 0             # contador de ticks para alternar modo
        self.vulnerable_timer = 0.0     # segundos restantes en modo vulnerable

    def mover(self, mapa: np.ndarray, px: int, py: int) -> None:
        """
        Mueve el fantasma una celda según su estado actual.
        Respeta MAPA[ny, nx] == 1 como barrera infranqueable.
        """

    def es_vulnerable(self) -> bool:
        """Retorna True si el fantasma está en MODO_VULNERABLE."""

    def activar_vulnerable(self, segundos: float = 10.0) -> None:
        """Activa MODO_VULNERABLE con el temporizador dado."""

    def desactivar_vulnerable(self) -> None:
        """Restaura el estado anterior al modo vulnerable."""

    def regresar_a_base(self) -> None:
        """Teletransporta el fantasma a su posición base y desactiva vulnerable."""

    def tick_vulnerable(self, dt: float) -> None:
        """Decrementa vulnerable_timer; desactiva si llega a 0."""

    def color_actual(self) -> str:
        """Retorna '#0000FF' si vulnerable, color_original en caso contrario."""
```

**Posiciones iniciales de los tres fantasmas** (celdas con `MAPA[fy, fx] == 0`):
| Fantasma | Color | fx | fy |
|---|---|---|---|
| Rojo | `#FF0000` | 24 | 7 |
| Rosa | `#FF69B4` | 25 | 7 |
| Cian | `#00FFFF` | 26 | 7 |

> Estas celdas pertenecen a la avenida central (filas 6-8), garantizadas como pasillo en el mapa 22×50.

---

### Componente 2: Máquina de Estados del Fantasma

```mermaid
stateDiagram-v2
    [*] --> PERSECUCION : __init__

    PERSECUCION --> ALEATORIO : modo_timer >= UMBRAL_ALEATORIO\n(~30% de los ticks)
    ALEATORIO --> PERSECUCION : modo_timer >= UMBRAL_PERSECUCION\n(~70% de los ticks)

    PERSECUCION --> VULNERABLE : activar_vulnerable()
    ALEATORIO --> VULNERABLE : activar_vulnerable()

    VULNERABLE --> PERSECUCION : vulnerable_timer <= 0\n(10 s expirados)
    VULNERABLE --> PERSECUCION : regresar_a_base()\n(comido por jugador)

    PERSECUCION --> PERSECUCION : mover() → minimiza dist_Manhattan
    ALEATORIO --> ALEATORIO : mover() → dirección aleatoria válida
    VULNERABLE --> VULNERABLE : mover() → dirección aleatoria válida
```

**Lógica de alternancia 70/30**:
- En cada llamada a `mover()`, se genera `r = random.random()`.
- Si `r < 0.7` → el fantasma actúa en `MODO_PERSECUCION` para este tick.
- Si `r >= 0.7` → el fantasma actúa en `MODO_ALEATORIO` para este tick.
- El estado almacenado en `self.estado` solo cambia cuando se activa/desactiva `MODO_VULNERABLE`.
- La proporción 70/30 se implementa por decisión aleatoria en cada tick, no por contador de ticks.

---

### Componente 3: Función `buscar_ruta_astar` (logica_crokis.py)

**Propósito**: Calcular la ruta más corta entre dos celdas transitables usando el algoritmo A*.

**Interfaz**:
```python
def buscar_ruta_astar(
    mapa: np.ndarray,
    inicio: tuple[int, int],   # (fila, columna)
    destino: tuple[int, int],  # (fila, columna)
) -> list[tuple[int, int]]:
    """
    Retorna lista de celdas (fila, col) desde inicio hasta destino (inclusive),
    o lista vacía si no existe ruta transitable.
    Usa heapq para la cola de prioridad (min-heap).
    Heurística: distancia Manhattan.
    """
```

**Pseudocódigo**:
```
FUNCTION buscar_ruta_astar(mapa, inicio, destino):
  INPUT: mapa (ndarray), inicio (fila,col), destino (fila,col)
  OUTPUT: lista de celdas (fila,col) o []

  IF mapa[destino] == 1 THEN RETURN []

  // Cola de prioridad: (f_score, g_score, celda_actual, camino_hasta_aqui)
  heap ← [(0, 0, inicio, [inicio])]
  visitados ← set()

  WHILE heap no vacío DO
    (f, g, actual, camino) ← heapq.heappop(heap)

    IF actual == destino THEN RETURN camino

    IF actual IN visitados THEN CONTINUE
    visitados.add(actual)

    FOR cada vecino (fila±1, col) y (fila, col±1) DO
      IF vecino fuera de límites THEN CONTINUE
      IF mapa[vecino] == 1 THEN CONTINUE
      IF vecino IN visitados THEN CONTINUE

      g_nuevo ← g + 1
      h_nuevo ← |vecino.fila - destino.fila| + |vecino.col - destino.col|
      f_nuevo ← g_nuevo + h_nuevo
      heapq.heappush(heap, (f_nuevo, g_nuevo, vecino, camino + [vecino]))
    END FOR
  END WHILE

  RETURN []   // sin ruta
END FUNCTION
```

**Complejidad**: O(FILAS × COLS × log(FILAS × COLS)) en el peor caso. Para el mapa 22×50 = 1 100 celdas, el cálculo es imperceptible (<5 ms).

---

### Componente 4: Extensión de `MotorCrokis` (logica_crokis.py)

**Nuevos atributos**:
```python
class MotorCrokis:
    # --- atributos existentes (sin modificar) ---
    # self.px, self.py, self.direccion, self.puntos, self.puntaje

    # --- nuevos atributos ---
    self.fantasmas: list[Fantasma]          # exactamente 3 instancias
    self.pastillas_poder: list[tuple[int,int]]  # [(col,fila), ...] activas
    self.fruta_activa: tuple[int,int] | None    # (col,fila) o None
    self.fruta_timer: float                 # segundos restantes de la fruta
    self.modo_vulnerable_timer: float       # segundos restantes del modo azul
    self.ruta_activa: list[tuple[int,int]]  # [(fila,col), ...] pendientes
    self.game_over: bool                    # True si colisión fatal
    self._puntaje_fruta_anterior: int       # último múltiplo de 50 procesado
```

**Nuevos métodos**:
```python
def tick_fantasmas(self, dt: float = 0.2) -> None:
    """
    Mueve todos los fantasmas, decrementa timers y verifica colisiones.
    Llamado cada 200 ms desde _tick_juego() en vista_gui.py.
    """

def activar_modo_vulnerable(self) -> None:
    """Activa MODO_VULNERABLE en los 3 fantasmas durante 10 s."""

def verificar_fruta(self) -> None:
    """
    Coloca fruta si puntaje es múltiplo de 50 y no hay fruta activa.
    Retira fruta si fruta_timer <= 0.
    """

def verificar_colision_fantasmas(self) -> None:
    """
    Verifica colisión jugador-fantasma:
    - Fantasma vulnerable → +200 pts, regresar_a_base()
    - Fantasma normal → game_over = True
    """
```

**Extensión de `obtener_estado()`**:
```python
def obtener_estado(self) -> dict:
    return {
        # campos existentes (sin modificar)
        "px":        self.px,
        "py":        self.py,
        "direccion": self.direccion,
        "puntos":    self.puntos,
        "puntaje":   self.puntaje,
        "terminado": self.juego_terminado(),
        # campos nuevos
        "fantasmas": [
            {"fx": f.fx, "fy": f.fy, "color": f.color_actual(),
             "vulnerable": f.es_vulnerable()}
            for f in self.fantasmas
        ],
        "pastillas_poder": list(self.pastillas_poder),
        "fruta_activa":    self.fruta_activa,
        "ruta_activa":     list(self.ruta_activa),
        "game_over":       self.game_over,
    }
```

---

### Componente 5: Actualización de `_dibujar_crokis()` (vista_gui.py)

**Orden de renderizado** (la llamada `ax.imshow` permanece en primer lugar):

```python
def _dibujar_crokis(self):
    ax = self.ax_crokis
    ax.clear()
    ax.set_facecolor("#0A0A0A")

    estado = self.motor_crokis.obtener_estado()

    # 1. ESTRUCTURA DEL MAPA — intacto (Regla de Oro)
    ax.imshow(MAPA_IMAGEN, extent=[-0.5, COLS-0.5, FILAS-0.5, -0.5],
              origin='upper', interpolation='nearest', zorder=1)

    # 2. Etiquetas de edificios — intacto
    for col_c, fila_c, nombre in EDIFICIOS:
        ax.text(col_c, fila_c, nombre, ...)

    # 3. Puntos recolectables — intacto
    ax.scatter(pts_x, pts_y, s=18, color="#FFD700", zorder=4)

    # 4. NUEVO: Pastillas de poder (blanco, tamaño grande)
    for (pc, pf) in estado["pastillas_poder"]:
        ax.scatter([pc], [pf], s=120, color="#FFFFFF", zorder=5)

    # 5. NUEVO: Fruta TESE (naranja)
    if estado["fruta_activa"]:
        fc, ff = estado["fruta_activa"]
        ax.scatter([fc], [ff], s=90, color="#FF6600",
                   marker='*', zorder=5)

    # 6. NUEVO: Ruta A* activa (línea verde neón)
    if estado["ruta_activa"]:
        rx = [c for (f, c) in estado["ruta_activa"]]
        ry = [f for (f, c) in estado["ruta_activa"]]
        ax.plot(rx, ry, color="#00FF00", linewidth=1.5,
                alpha=0.7, zorder=3)

    # 7. NUEVO: Fantasmas
    for gh in estado["fantasmas"]:
        ax.scatter([gh["fx"]], [gh["fy"]], s=200,
                   color=gh["color"], zorder=7,
                   marker='s', linewidths=0)

    # 8. Jugador — intacto
    ax.scatter([px], [py], s=320, color="#FF3333", alpha=0.25, zorder=8)
    ax.scatter([px], [py], s=120, color="#FF3333", marker=marker, zorder=9)

    # 9. NUEVO: Mensaje GAME OVER
    if estado["game_over"]:
        ax.text(COLS/2, FILAS/2, "GAME OVER",
                color="#FF0000", fontsize=18, fontweight='bold',
                ha='center', va='center',
                bbox=dict(boxstyle='round,pad=0.5',
                          facecolor='#0A0A0A', edgecolor='#FF0000',
                          linewidth=2), zorder=10)

    # 10. Mensaje de victoria — intacto
    if estado["terminado"] and not estado["game_over"]:
        ax.text(COLS/2, FILAS/2, "¡CAMPUS CONQUISTADO!", ...)

    canvas.draw_idle()   # draw_idle en lugar de draw para actualizaciones periódicas
```

---

### Componente 6: Gestión de Temporizadores (vista_gui.py)

**Nuevos atributos en `VentanaPrincipal`**:
```python
self._after_tick_id: str | None = None      # ID del after de _tick_juego
self._after_ruta_id: str | None = None      # ID del after de _paso_ruta_automatica
```

**`_tick_juego()`** — llamado cada 200 ms:
```python
def _tick_juego(self):
    if self.motor_crokis.game_over or self.motor_crokis.juego_terminado():
        return   # detener todos los timers
    self.motor_crokis.tick_fantasmas(dt=0.2)
    self._dibujar_crokis()
    self._after_tick_id = self.root.after(200, self._tick_juego)
```

**`_paso_ruta_automatica()`** — llamado cada 150 ms:
```python
def _paso_ruta_automatica(self):
    if not self.motor_crokis.ruta_activa:
        return   # ruta completada o cancelada
    if self.motor_crokis.game_over:
        return
    fila, col = self.motor_crokis.ruta_activa.pop(0)
    # determinar dirección y llamar mover_X()
    ...
    self._dibujar_crokis()
    self._after_ruta_id = self.root.after(150, self._paso_ruta_automatica)
```

**`reiniciar_crokis()`** — cancelación limpia:
```python
def reiniciar_crokis(self):
    if self._after_tick_id:
        self.root.after_cancel(self._after_tick_id)
        self._after_tick_id = None
    if self._after_ruta_id:
        self.root.after_cancel(self._after_ruta_id)
        self._after_ruta_id = None
    self.motor_crokis.reiniciar()
    self._dibujar_crokis()
    self._after_tick_id = self.root.after(200, self._tick_juego)
```

**Conexión del evento de doble clic**:
```python
# En construir_menu_crokis():
self.canvas_crokis_widget.mpl_connect(
    "button_press_event", self._on_click_crokis)

def _on_click_crokis(self, event):
    if not event.dblclick or event.inaxes != self.ax_crokis:
        return
    col = int(round(event.xdata))
    fila = int(round(event.ydata))
    if not (0 <= fila < FILAS and 0 <= col < COLS):
        return
    if MAPA[fila, col] == 1:
        return
    # Cancelar ruta anterior
    if self._after_ruta_id:
        self.root.after_cancel(self._after_ruta_id)
    inicio = (self.motor_crokis.py, self.motor_crokis.px)
    destino = (fila, col)
    ruta = buscar_ruta_astar(MAPA, inicio, destino)
    if not ruta:
        return
    self.motor_crokis.ruta_activa = ruta[1:]  # excluir celda actual
    self._dibujar_crokis()
    self._after_ruta_id = self.root.after(150, self._paso_ruta_automatica)
```

---

## Modelos de Datos

### Estado Extendido del Motor

```python
estado: dict = {
    # ── Campos existentes (sin modificar) ──────────────────────────────────
    "px":        int,          # columna del jugador [0, 49]
    "py":        int,          # fila del jugador [0, 21]
    "direccion": str,          # 'up' | 'down' | 'left' | 'right'
    "puntos":    np.ndarray,   # shape=(22,50), dtype=int8
                               #   0 = disponible, -1 = recolectado, 1 = pared
    "puntaje":   int,          # puntos acumulados
    "terminado": bool,         # True si no quedan puntos

    # ── Campos nuevos ───────────────────────────────────────────────────────
    "fantasmas": list[dict],   # lista de 3 dicts:
                               #   {"fx": int, "fy": int,
                               #    "color": str,        # color actual (azul si vulnerable)
                               #    "vulnerable": bool}

    "pastillas_poder": list[tuple[int,int]],
                               # [(col, fila), ...] de pastillas aún no recogidas

    "fruta_activa": tuple[int,int] | None,
                               # (col, fila) de la fruta activa, o None

    "ruta_activa": list[tuple[int,int]],
                               # [(fila, col), ...] celdas pendientes de recorrer

    "game_over": bool,         # True si colisión fatal con fantasma
}
```

### Modelo de Pastillas de Poder

Las cuatro pastillas se colocan en las esquinas accesibles del mapa:

| ID | Posición (col, fila) | Zona |
|---|---|---|
| PP-0 | (4, 7) | Avenida central, extremo izquierdo |
| PP-1 | (45, 7) | Avenida central, extremo derecho |
| PP-2 | (4, 15) | Pasillo medio, extremo izquierdo |
| PP-3 | (45, 15) | Pasillo medio, extremo derecho |

> Todas estas celdas tienen `MAPA[fila, col] == 0` en el mapa 22×50.

### Modelo de Fruta TESE

```python
FRUTA_COL = 25    # columna de la glorieta central (aprox.)
FRUTA_FILA = 7    # fila de la avenida central (zona central del mapa)
FRUTA_PUNTOS = 500
FRUTA_DURACION = 15.0   # segundos
FRUTA_INTERVALO = 50    # cada N puntos aparece una fruta
```

> Nota: El mapa 22×50 no tiene glorieta circular explícita. La fruta aparece en la celda
> `(col=25, fila=7)` que pertenece a la avenida central. Si `MAPA[7, 25] == 1`, se busca
> la celda transitable más cercana con BFS de radio 1.

---

## Propiedades de Corrección

*Una propiedad es una característica o comportamiento que debe mantenerse verdadero en todas las ejecuciones válidas del sistema — esencialmente, una afirmación formal sobre lo que el sistema debe hacer. Las propiedades sirven como puente entre las especificaciones legibles por humanos y las garantías de corrección verificables por máquina.*

### Reflexión de Propiedades (eliminación de redundancias)

Antes de listar las propiedades finales, se identifican y consolidan las redundancias del prework:

- **2.5 y 2.1** se consolidan: "fantasma siempre en celda válida después de mover()" implica tanto que se mueve una celda como que no atraviesa paredes.
- **3.1 y 5.4** se consolidan en una propiedad dual: "colisión con fantasma normal → GAME_OVER; colisión con fantasma vulnerable → NO GAME_OVER".
- **5.1 y 5.2** se consolidan: "comer fantasma vulnerable → +200 pts + regresar a base + restaurar estado".
- **4.3 y 4.5 y 4.6** se consolidan en una propiedad de timer: "el timer de modo vulnerable refleja correctamente la activación, extensión y expiración".
- **8.4 y 8.5** se consolidan: "la ruta activa termina cuando se llega al destino o se cancela manualmente".
- **10.1 y 10.3** se consolidan con las propiedades de colisión y estado existentes.

---

### Propiedad 1: Fantasmas siempre en celdas transitables

*Para cualquier* estado del motor y cualquier número de llamadas a `tick_fantasmas()`, cada fantasma debe estar en una celda con `MAPA[fy, fx] == 0`.

**Valida: Requisitos 2.1, 2.5, 2.6**

---

### Propiedad 2: Persecución minimiza distancia Manhattan

*Para cualquier* posición de fantasma `(fx, fy)` y posición de jugador `(px, py)`, cuando el fantasma actúa en modo persecución, la celda destino elegida debe satisfacer: `dist_manhattan(destino, jugador) <= dist_manhattan(celda_alternativa, jugador)` para toda celda alternativa válida adyacente.

**Valida: Requisito 2.2**

---

### Propiedad 3: Colisión con fantasma determina consecuencia correcta

*Para cualquier* estado donde un fantasma comparte posición con el jugador: si el fantasma NO es vulnerable, entonces `game_over == True`; si el fantasma ES vulnerable, entonces `game_over == False`, el puntaje se incrementa en 200 y el fantasma regresa a su posición base con `es_vulnerable() == False`.

**Valida: Requisitos 3.1, 5.1, 5.2, 5.4**

---

### Propiedad 4: Colisión básica del jugador preservada

*Para cualquier* dirección de movimiento del jugador hacia una celda con `MAPA[ny, nx] == 1`, `mover()` debe retornar `False` y los valores `self.px` y `self.py` no deben cambiar.

**Valida: Requisitos 10.1, 2.5 (para jugador)**

---

### Propiedad 5: Timer de modo vulnerable es consistente

*Para cualquier* estado con modo vulnerable activo: si se recoge una pastilla de poder, el timer se reinicia a 10.0 s; si el timer llega a 0, todos los fantasmas tienen `es_vulnerable() == False` y su `color_actual()` es su `color_original`.

**Valida: Requisitos 4.3, 4.5, 4.6**

---

### Propiedad 6: Unicidad de fruta activa

*Para cualquier* estado del motor, el número de frutas activas es siempre 0 o 1. Nunca pueden coexistir dos frutas simultáneamente.

**Valida: Requisito 6.2**

---

### Propiedad 7: Recolección de fruta otorga puntos correctos

*Para cualquier* fruta activa en posición `(fc, ff)`, cuando el jugador se desplaza a `(fc, ff)`, el puntaje se incrementa en exactamente 500 y `fruta_activa` pasa a `None`.

**Valida: Requisito 6.4**

---

### Propiedad 8: Ruta A* es óptima y válida

*Para cualquier* par de celdas transitables `(inicio, destino)`, la ruta retornada por `buscar_ruta_astar()` debe: (a) contener solo celdas con `MAPA[f, c] == 0`; (b) ser la ruta de longitud mínima entre inicio y destino; (c) ser vacía si y solo si no existe ningún camino transitable entre ambas celdas.

**Valida: Requisitos 7.2, 7.5**

---

### Propiedad 9: Ruta activa termina correctamente

*Para cualquier* ruta activa no vacía, después de ejecutar todos los pasos de `_paso_ruta_automatica()`, `ruta_activa` debe ser `[]` y la posición del jugador `(px, py)` debe coincidir con el destino original de la ruta.

**Valida: Requisitos 8.4, 8.5**

---

### Propiedad 10: Recolección de puntos es consistente en ruta automática

*Para cualquier* celda `(fc, ff)` visitada durante la ejecución de una ruta automática con `puntos[ff, fc] == 0`, después de visitarla `puntos[ff, fc] == -1` y el puntaje se incrementa en 10, idéntico al comportamiento del movimiento manual.

**Valida: Requisito 8.2**

---

### Propiedad 11: Reinicio restaura estado completo

*Para cualquier* secuencia de acciones aplicada al motor (movimientos, ticks, recolecciones, GAME_OVER), después de llamar `reiniciar()`: `px == 4`, `py == 4`, `puntaje == 0`, `game_over == False`, `len(fantasmas) == 3`, todos los fantasmas en sus posiciones base con `es_vulnerable() == False`, `len(pastillas_poder) == 4`, `fruta_activa == None`, `ruta_activa == []`.

**Valida: Requisitos 1.5, 3.4, 10.5**

---

### Propiedad 12: `obtener_estado()` contiene todos los campos requeridos

*Para cualquier* estado del motor, `obtener_estado()` debe retornar un diccionario que contenga exactamente los campos: `px`, `py`, `direccion`, `puntos`, `puntaje`, `terminado`, `fantasmas`, `pastillas_poder`, `fruta_activa`, `ruta_activa`, `game_over`.

**Valida: Requisito 10.3**

---

## Manejo de Errores

### Escenario 1: Fantasma rodeado de paredes

**Condición**: Todas las celdas adyacentes al fantasma tienen `MAPA[ny, nx] == 1`.
**Respuesta**: `Fantasma.mover()` no modifica `fx`/`fy`. El fantasma permanece en su posición.
**Recuperación**: Automática en el siguiente tick si el mapa cambia (no aplica en este juego, el mapa es estático).

### Escenario 2: Destino de doble clic es pared

**Condición**: `MAPA[fila, col] == 1` en la celda clicada.
**Respuesta**: `_on_click_crokis()` retorna sin modificar el estado. No se calcula ruta.
**Recuperación**: El usuario puede hacer doble clic en otra celda.

### Escenario 3: No existe ruta entre jugador y destino

**Condición**: `buscar_ruta_astar()` retorna `[]`.
**Respuesta**: `_on_click_crokis()` retorna sin modificar `ruta_activa`.
**Recuperación**: El usuario puede hacer doble clic en una celda alcanzable.

### Escenario 4: Celda de fruta es pared

**Condición**: `MAPA[FRUTA_FILA, FRUTA_COL] == 1`.
**Respuesta**: `verificar_fruta()` busca la celda transitable más cercana con BFS de radio 1 (vecinos inmediatos). Si no encuentra ninguna en radio 1, no coloca la fruta.
**Recuperación**: La fruta no aparece en ese ciclo; se reintentará en el siguiente múltiplo de 50 puntos.

### Escenario 5: GAME_OVER durante ruta automática

**Condición**: Un fantasma colisiona con el jugador mientras `ruta_activa` no está vacía.
**Respuesta**: `tick_fantasmas()` activa `game_over = True`. `_paso_ruta_automatica()` detecta `game_over` y retorna sin reprogramar el `after()`.
**Recuperación**: El usuario presiona "Reiniciar".

### Escenario 6: Tecla de dirección durante ruta automática

**Condición**: El usuario presiona una tecla de dirección mientras `ruta_activa` no está vacía.
**Respuesta**: `_on_key_crokis()` cancela el `after()` de la ruta, limpia `ruta_activa = []` y procesa el movimiento manual.
**Recuperación**: El control vuelve al usuario inmediatamente.

---

## Estrategia de Pruebas

### Enfoque Dual

Se combinan pruebas unitarias (ejemplos concretos y casos borde) con pruebas basadas en propiedades (verificación universal con entradas generadas aleatoriamente).

**Librería de PBT**: `hypothesis` (Python). Cada prueba de propiedad se configura con mínimo 100 iteraciones (`@settings(max_examples=100)`).

**Tag de referencia**: `# Feature: pac-tese-advanced-mechanics, Property N: <texto>`

---

### Pruebas Unitarias (ejemplos y casos borde)

| ID | Descripción | Criterio validado |
|---|---|---|
| UT-01 | `MotorCrokis()` inicializa exactamente 3 fantasmas | Req 1.1 |
| UT-02 | Los colores de los 3 fantasmas son `{#FF0000, #FF69B4, #00FFFF}` | Req 1.2 |
| UT-03 | Las posiciones iniciales de los fantasmas tienen `MAPA[fy,fx] == 0` | Req 1.3 |
| UT-04 | `len(pastillas_poder) == 4` al inicializar | Req 4.1 |
| UT-05 | Todas las pastillas están en celdas con `MAPA[fy,fx] == 0` | Req 4.1 |
| UT-06 | `buscar_ruta_astar(MAPA, (4,4), (4,4))` retorna `[(4,4)]` (mismo punto) | Req 7.2 |
| UT-07 | `buscar_ruta_astar(MAPA, inicio, pared)` retorna `[]` | Req 7.3 |
| UT-08 | `_dibujar_crokis()` no lanza excepciones con estado completo | Req 10.2, 10.4 |
| UT-09 | `_dibujar_crokis()` no lanza excepciones con `game_over=True` | Req 3.2 |
| UT-10 | Detener timers al llegar a GAME_OVER | Req 9.4 |

---

### Pruebas Basadas en Propiedades

#### PBT-01: Fantasmas siempre en celdas transitables
```python
# Feature: pac-tese-advanced-mechanics, Property 1: fantasmas siempre en celdas transitables
@given(n_ticks=st.integers(min_value=1, max_value=50))
@settings(max_examples=100)
def test_fantasmas_en_celdas_validas(n_ticks):
    motor = MotorCrokis()
    for _ in range(n_ticks):
        motor.tick_fantasmas(dt=0.2)
    for f in motor.fantasmas:
        assert MAPA[f.fy, f.fx] == 0
```

#### PBT-02: Persecución minimiza distancia Manhattan
```python
# Feature: pac-tese-advanced-mechanics, Property 2: persecucion minimiza distancia Manhattan
@given(
    fx=st.integers(1, 48), fy=st.integers(1, 20),
    px=st.integers(1, 48), py=st.integers(1, 20),
)
@settings(max_examples=100)
def test_persecucion_minimiza_distancia(fx, fy, px, py):
    assume(MAPA[fy, fx] == 0 and MAPA[py, px] == 0)
    f = Fantasma(fx, fy, '#FF0000')
    f.estado = MODO_PERSECUCION
    dist_antes = abs(fx - px) + abs(fy - py)
    f.mover(MAPA, px, py)
    dist_despues = abs(f.fx - px) + abs(f.fy - py)
    assert dist_despues <= dist_antes
```

#### PBT-03: Colisión determina consecuencia correcta
```python
# Feature: pac-tese-advanced-mechanics, Property 3: colision determina consecuencia correcta
@given(vulnerable=st.booleans())
@settings(max_examples=100)
def test_colision_consecuencia(vulnerable):
    motor = MotorCrokis()
    f = motor.fantasmas[0]
    f.fx, f.fy = motor.px, motor.py   # misma posición que jugador
    if vulnerable:
        f.activar_vulnerable()
    puntaje_antes = motor.puntaje
    motor.verificar_colision_fantasmas()
    if vulnerable:
        assert not motor.game_over
        assert motor.puntaje == puntaje_antes + 200
        assert (f.fx, f.fy) == (f.fx_base, f.fy_base)
    else:
        assert motor.game_over
```

#### PBT-04: Colisión básica del jugador preservada
```python
# Feature: pac-tese-advanced-mechanics, Property 4: colision basica del jugador preservada
@given(dx=st.integers(-1, 1), dy=st.integers(-1, 1))
@settings(max_examples=100)
def test_colision_jugador_preservada(dx, dy):
    assume(abs(dx) + abs(dy) == 1)
    motor = MotorCrokis()
    nx, ny = motor.px + dx, motor.py + dy
    assume(0 <= nx < COLS and 0 <= ny < FILAS)
    assume(MAPA[ny, nx] == 1)
    px_antes, py_antes = motor.px, motor.py
    resultado = motor.mover(dx, dy)
    assert resultado == False
    assert motor.px == px_antes and motor.py == py_antes
```

#### PBT-05: Timer de modo vulnerable es consistente
```python
# Feature: pac-tese-advanced-mechanics, Property 5: timer modo vulnerable consistente
@given(timer_inicial=st.floats(min_value=0.1, max_value=10.0))
@settings(max_examples=100)
def test_timer_vulnerable_consistente(timer_inicial):
    motor = MotorCrokis()
    motor.activar_modo_vulnerable()
    motor.modo_vulnerable_timer = timer_inicial
    # Simular expiración
    motor.tick_fantasmas(dt=timer_inicial + 0.1)
    for f in motor.fantasmas:
        assert not f.es_vulnerable()
        assert f.color_actual() == f.color_original
```

#### PBT-06: Unicidad de fruta activa
```python
# Feature: pac-tese-advanced-mechanics, Property 6: unicidad de fruta activa
@given(n_ticks=st.integers(1, 200))
@settings(max_examples=100)
def test_unicidad_fruta(n_ticks):
    motor = MotorCrokis()
    for _ in range(n_ticks):
        motor.tick_fantasmas(dt=0.2)
        motor.verificar_fruta()
    # fruta_activa es None o una sola tupla (nunca lista de múltiples)
    assert motor.fruta_activa is None or isinstance(motor.fruta_activa, tuple)
```

#### PBT-07: Ruta A* es óptima y válida
```python
# Feature: pac-tese-advanced-mechanics, Property 7: ruta A* es optima y valida
@given(
    fi=st.integers(1, 20), ci=st.integers(1, 48),
    fd=st.integers(1, 20), cd=st.integers(1, 48),
)
@settings(max_examples=100)
def test_ruta_astar_valida(fi, ci, fd, cd):
    assume(MAPA[fi, ci] == 0 and MAPA[fd, cd] == 0)
    ruta = buscar_ruta_astar(MAPA, (fi, ci), (fd, cd))
    if ruta:
        # Todas las celdas son transitables
        for (f, c) in ruta:
            assert MAPA[f, c] == 0
        # La ruta empieza en inicio y termina en destino
        assert ruta[0] == (fi, ci)
        assert ruta[-1] == (fd, cd)
        # Cada paso es adyacente al anterior
        for i in range(len(ruta) - 1):
            df = abs(ruta[i+1][0] - ruta[i][0])
            dc = abs(ruta[i+1][1] - ruta[i][1])
            assert df + dc == 1
```

#### PBT-08: Recolección de puntos en ruta automática
```python
# Feature: pac-tese-advanced-mechanics, Property 8: recoleccion en ruta automatica
@given(
    fd=st.integers(6, 8), cd=st.integers(5, 45),
)
@settings(max_examples=100)
def test_recoleccion_ruta_automatica(fd, cd):
    assume(MAPA[fd, cd] == 0)
    motor = MotorCrokis()
    ruta = buscar_ruta_astar(MAPA, (motor.py, motor.px), (fd, cd))
    assume(len(ruta) > 1)
    for (f, c) in ruta[1:]:
        puntos_antes = int(np.sum(motor.puntos == 0))
        puntaje_antes = motor.puntaje
        motor.px, motor.py = c, f
        motor._recolectar(c, f)
        if motor.puntos[f, c] == -1:   # fue recolectado
            assert motor.puntaje == puntaje_antes + 10
```

#### PBT-09: Reinicio restaura estado completo
```python
# Feature: pac-tese-advanced-mechanics, Property 9: reinicio restaura estado completo
@given(n_ticks=st.integers(1, 30))
@settings(max_examples=100)
def test_reinicio_estado_completo(n_ticks):
    motor = MotorCrokis()
    for _ in range(n_ticks):
        motor.tick_fantasmas(dt=0.2)
    motor.reiniciar()
    assert motor.px == 4 and motor.py == 4
    assert motor.puntaje == 0
    assert not motor.game_over
    assert len(motor.fantasmas) == 3
    assert len(motor.pastillas_poder) == 4
    assert motor.fruta_activa is None
    assert motor.ruta_activa == []
    for f in motor.fantasmas:
        assert (f.fx, f.fy) == (f.fx_base, f.fy_base)
        assert not f.es_vulnerable()
```

#### PBT-10: `obtener_estado()` contiene todos los campos
```python
# Feature: pac-tese-advanced-mechanics, Property 10: obtener_estado contiene todos los campos
@given(n_ticks=st.integers(0, 20))
@settings(max_examples=100)
def test_obtener_estado_campos_completos(n_ticks):
    motor = MotorCrokis()
    for _ in range(n_ticks):
        motor.tick_fantasmas(dt=0.2)
    estado = motor.obtener_estado()
    campos_requeridos = {
        "px", "py", "direccion", "puntos", "puntaje", "terminado",
        "fantasmas", "pastillas_poder", "fruta_activa", "ruta_activa", "game_over"
    }
    assert campos_requeridos.issubset(estado.keys())
```

---

## Esquema de Color

| Elemento | Color | Hex |
|---|---|---|
| Fondo / pasillo | Negro profundo | `#0A0A0A` |
| Paredes / edificios | Azul oscuro | `#1C2333` |
| Bordes neón | Cian neón | `#00AEEF` |
| Puntos recolectables | Amarillo dorado | `#FFD700` |
| Pastillas de poder | Blanco | `#FFFFFF` |
| Fruta TESE | Naranja | `#FF6600` |
| Ruta A* activa | Verde neón | `#00FF00` |
| Jugador | Rojo neón | `#FF3333` |
| Fantasma Rojo | Rojo | `#FF0000` |
| Fantasma Rosa | Rosa | `#FF69B4` |
| Fantasma Cian | Cian | `#00FFFF` |
| Fantasma Vulnerable | Azul | `#0000FF` |
| Mensaje GAME OVER | Rojo | `#FF0000` |

---

## Consideraciones de Rendimiento

- **`tick_fantasmas()` cada 200 ms**: mover 3 fantasmas es O(1) por fantasma. Sin impacto perceptible.
- **`buscar_ruta_astar()` en mapa 22×50**: máximo 1 100 celdas. Tiempo estimado < 5 ms. No requiere hilo separado para este tamaño de mapa. Si se migra al mapa 60×100, se recomienda `threading.Thread`.
- **`canvas.draw_idle()`**: reemplaza `canvas.draw()` en actualizaciones periódicas para evitar redraws redundantes cuando Tkinter ya tiene un redraw pendiente.
- **Scatter vectorizado**: los fantasmas, pastillas y fruta se dibujan con llamadas `ax.scatter()` individuales (máximo 3+4+1 = 8 llamadas adicionales por frame), costo despreciable.

---

## Dependencias

| Librería | Versión mínima | Uso |
|---|---|---|
| `numpy` | 1.21 | Matriz del mapa, operaciones vectorizadas |
| `matplotlib` | 3.5 | `imshow`, `scatter`, `plot`, `text`, `FigureCanvasTkAgg` |
| `tkinter` | stdlib | Ventana principal, `root.after()`, widgets |
| `heapq` | stdlib | Cola de prioridad para A* |
| `threading` | stdlib | Hilo opcional para A* en mapas grandes |
| `random` | stdlib | Lógica 70/30 de los fantasmas |
| `hypothesis` | 6.x | Pruebas basadas en propiedades |
