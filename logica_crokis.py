"""
Motor lógico del minijuego PAC-TESE.
Arquitectura de cuadrícula (Grid 2D):
  0 = pasillo transitable (contiene punto recolectable)
  1 = edificio / pared impenetrable

Mapa basado en la distribución real del campus TESE.
Filas de arriba a abajo, columnas de izquierda a derecha.
"""
import numpy as np
import random
import heapq

# ── Constantes de estado de los fantasmas ────────────────────────────────────
MODO_PERSECUCION = "PERSECUCION"
MODO_ALEATORIO   = "ALEATORIO"
MODO_VULNERABLE  = "VULNERABLE"

# ── Constantes de ítems especiales ───────────────────────────────────────────
FRUTA_COL      = 25      # columna de aparición de la fruta (avenida central)
FRUTA_FILA     = 7       # fila de aparición de la fruta
FRUTA_PUNTOS   = 500
FRUTA_DURACION = 15.0    # segundos antes de desaparecer
FRUTA_INTERVALO = 50     # cada N puntos aparece una fruta

PODER_DURACION  = 10.0   # segundos de modo vulnerable

# ── Posiciones iniciales de los fantasmas (base) ─────────────────────────────
_BASE_FANTASMAS = [
    (24, 7, "#FF0000"),   # Rojo
    (25, 7, "#FF69B4"),   # Rosa
    (26, 7, "#00FFFF"),   # Cian
]

# ── Posiciones de las pastillas de poder ─────────────────────────────────────
_PASTILLAS_INICIALES = [
    (4,  7),   # avenida central, extremo izquierdo
    (45, 7),   # avenida central, extremo derecho
    (4,  15),  # pasillo medio, extremo izquierdo
    (45, 15),  # pasillo medio, extremo derecho
]


# ─────────────────────────────────────────────────────────────────────────────
# Clase Fantasma
# ─────────────────────────────────────────────────────────────────────────────

class Fantasma:
    """Entidad enemiga autónoma con lógica de IA 70/30 persecución/aleatorio."""

    def __init__(self, fx: int, fy: int, color: str):
        self.fx = fx
        self.fy = fy
        self.fx_base = fx
        self.fy_base = fy
        self.color_original = color
        self.estado = MODO_PERSECUCION
        self.vulnerable_timer = 0.0

    # ── Consultas de estado ───────────────────────────────────────────────────

    def es_vulnerable(self) -> bool:
        return self.estado == MODO_VULNERABLE

    def color_actual(self) -> str:
        return "#0000FF" if self.es_vulnerable() else self.color_original

    # ── Gestión del modo vulnerable ───────────────────────────────────────────

    def activar_vulnerable(self, segundos: float = PODER_DURACION) -> None:
        self.estado = MODO_VULNERABLE
        self.vulnerable_timer = segundos

    def desactivar_vulnerable(self) -> None:
        self.estado = MODO_PERSECUCION
        self.vulnerable_timer = 0.0

    def tick_vulnerable(self, dt: float) -> None:
        """Decrementa el timer; desactiva si llega a 0."""
        if self.estado == MODO_VULNERABLE:
            self.vulnerable_timer -= dt
            if self.vulnerable_timer <= 0.0:
                self.desactivar_vulnerable()

    def regresar_a_base(self) -> None:
        """Teletransporta el fantasma a su posición base y desactiva vulnerable."""
        self.fx = self.fx_base
        self.fy = self.fy_base
        self.desactivar_vulnerable()

    # ── Movimiento ────────────────────────────────────────────────────────────

    def mover(self, mapa: np.ndarray, px: int, py: int) -> None:
        """
        Mueve el fantasma una celda respetando las paredes.
        Lógica 70/30: 70% persecución (minimiza distancia Manhattan),
                      30% aleatorio (dirección válida al azar).
        En modo vulnerable también se mueve aleatoriamente.
        """
        filas, cols = mapa.shape
        direcciones = [(0, -1), (0, 1), (-1, 0), (1, 0)]  # arriba, abajo, izq, der

        # Filtrar direcciones válidas (sin paredes ni fuera de límites)
        validas = []
        for dc, df in direcciones:
            nx, ny = self.fx + dc, self.fy + df
            if 0 <= nx < cols and 0 <= ny < filas and mapa[ny, nx] == 0:
                validas.append((dc, df))

        if not validas:
            return  # sin salida, no mover

        if self.estado == MODO_PERSECUCION and random.random() < 0.70:
            # Persecución: elegir la dirección que minimice distancia Manhattan
            def dist(d):
                dc, df = d
                return abs((self.fx + dc) - px) + abs((self.fy + df) - py)
            dc, df = min(validas, key=dist)
        else:
            # Aleatorio (también usado en VULNERABLE)
            dc, df = random.choice(validas)

        self.fx += dc
        self.fy += df


# ─────────────────────────────────────────────────────────────────────────────
# Algoritmo A* (búsqueda de ruta más corta)
# ─────────────────────────────────────────────────────────────────────────────

def buscar_ruta_astar(
    mapa: np.ndarray,
    inicio: tuple,   # (fila, columna)
    destino: tuple,  # (fila, columna)
) -> list:
    """
    Retorna lista de celdas (fila, col) desde inicio hasta destino (inclusive),
    o lista vacía si no existe ruta transitable.
    Usa heapq (min-heap) con heurística Manhattan.
    """
    fi, ci = inicio
    fd, cd = destino
    filas, cols = mapa.shape

    if mapa[fd, cd] == 1:
        return []
    if inicio == destino:
        return [inicio]

    # heap: (f_score, g_score, fila, col, camino)
    heap = [(0, 0, fi, ci, [inicio])]
    visitados = set()

    while heap:
        f, g, fila, col, camino = heapq.heappop(heap)

        if (fila, col) == destino:
            return camino

        if (fila, col) in visitados:
            continue
        visitados.add((fila, col))

        for df, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nf, nc = fila + df, col + dc
            if 0 <= nf < filas and 0 <= nc < cols and mapa[nf, nc] == 0:
                if (nf, nc) not in visitados:
                    g_nuevo = g + 1
                    h_nuevo = abs(nf - fd) + abs(nc - cd)
                    heapq.heappush(heap, (g_nuevo + h_nuevo, g_nuevo,
                                          nf, nc, camino + [(nf, nc)]))
    return []


# ─────────────────────────────────────────────────────────────────────────────
# Construcción del mapa
# ─────────────────────────────────────────────────────────────────────────────

def _hacer_mapa():
    F, C = 22, 50
    m = np.zeros((F, C), dtype=np.int8)

    # Bordes exteriores
    m[0, :]   = 1
    m[F-1, :] = 1
    m[:, 0]   = 1
    m[:, C-1] = 1

    def bloque(f0, f1, c0, c1):
        m[f0:f1+1, c0:c1+1] = 1

    # ── ZONA NORTE ────────────────────────────────────────────────────────────
    bloque(1, 5,  1,  3)   # W — Aeronáutica
    bloque(1, 5,  5,  8)   # V — Biblioteca Digital
    bloque(1, 5, 10, 13)   # Q — Sistemas Computacionales
    bloque(1, 5, 15, 17)   # O — Gimnasio
    bloque(1, 5, 19, 21)   # R — Cancha
    bloque(1, 5, 23, 26)   # N — Centro de Cómputo
    bloque(1, 5, 28, 48)   # Hangar (bloque grande)

    # ── ZONA CENTRAL ──────────────────────────────────────────────────────────
    bloque(9, 14,  1,  3)   # Z — Gestión
    bloque(9, 14,  5,  9)   # U/T — Laboratorios Pesados
    bloque(9, 14, 11, 13)   # K — Mecatrónica
    bloque(9, 14, 15, 17)   # J — Dirección Académica
    bloque(9, 14, 19, 22)   # L — Laboratorios
    bloque(9, 14, 24, 27)   # B — Electrónica
    bloque(9, 14, 29, 32)   # Aulas adicionales
    bloque(9, 14, 34, 37)   # Taller
    bloque(9, 14, 39, 42)   # Almacén
    bloque(9, 14, 44, 48)   # Área técnica

    # ── ZONA SUR ──────────────────────────────────────────────────────────────
    bloque(17, 21,  1,  3)   # P — Idiomas
    bloque(17, 21,  5,  7)   # H — Contaduría
    bloque(17, 21,  9, 11)   # G — Centro de Información
    bloque(17, 21, 13, 16)   # A — Gobierno
    bloque(17, 21, 18, 20)   # I — Vinculación
    bloque(17, 21, 22, 24)   # D — Registro
    bloque(17, 21, 26, 28)   # E — Química
    bloque(17, 21, 30, 32)   # C — Bioquímica
    bloque(17, 21, 34, 36)   # F — Física
    bloque(17, 21, 38, 40)   # M — Matemáticas
    bloque(17, 21, 42, 44)   # Servicios
    bloque(17, 21, 46, 48)   # Estacionamiento

    # Garantizar que las pastillas de poder estén en pasillos
    for pc, pf in _PASTILLAS_INICIALES:
        m[pf, pc] = 0

    return m


MAPA = _hacer_mapa()

# ── Imagen RGBA del mapa para ax.imshow() ─────────────────────────────────────
def _hacer_imagen_mapa(mapa: np.ndarray) -> np.ndarray:
    """Convierte MAPA en array RGBA float32 para renderizado con imshow."""
    filas, cols = mapa.shape
    imagen = np.zeros((filas, cols, 4), dtype=np.float32)
    # Paredes: azul oscuro #1C2333
    pared = mapa == 1
    imagen[pared, 0] = 0.1098   # R
    imagen[pared, 1] = 0.1373   # G
    imagen[pared, 2] = 0.2000   # B
    imagen[pared, 3] = 1.0      # A
    # Pasillos: negro profundo #0A0A0A
    pasillo = mapa == 0
    imagen[pasillo, 0] = 0.0392
    imagen[pasillo, 1] = 0.0392
    imagen[pasillo, 2] = 0.0392
    imagen[pasillo, 3] = 1.0
    return imagen

MAPA_IMAGEN = _hacer_imagen_mapa(MAPA)

# Etiquetas: (col_centro_float, fila_centro_float, texto)
EDIFICIOS = [
    # Zona Norte
    (2.0,  3.0, "W\nAeronáutica"),
    (6.5,  3.0, "V\nBiblioteca"),
    (11.5, 3.0, "Q\nSistemas"),
    (16.0, 3.0, "O\nGimnasio"),
    (20.0, 3.0, "R\nCancha"),
    (24.5, 3.0, "N\nCómputo"),
    (38.0, 3.0, "Hangar"),
    # Zona Central
    (2.0,  11.5, "Z\nGestión"),
    (7.0,  11.5, "U/T\nLabs"),
    (12.0, 11.5, "K\nMecatrónica"),
    (16.0, 11.5, "J\nDir.Acad"),
    (20.5, 11.5, "L\nLaboratorios"),
    (25.5, 11.5, "B\nElectrónica"),
    (30.5, 11.5, "Aulas"),
    (35.5, 11.5, "Taller"),
    (40.5, 11.5, "Almacén"),
    (46.0, 11.5, "Área\nTécnica"),
    # Zona Sur
    (2.0,  19.0, "P\nIdiomas"),
    (6.0,  19.0, "H\nContaduría"),
    (10.0, 19.0, "G\nC.Info"),
    (14.5, 19.0, "A\nGobierno"),
    (19.0, 19.0, "I\nVinculación"),
    (23.0, 19.0, "D\nRegistro"),
    (27.0, 19.0, "E\nQuímica"),
    (31.0, 19.0, "C\nBioquímica"),
    (35.0, 19.0, "F\nFísica"),
    (39.0, 19.0, "M\nMatemáticas"),
    (43.0, 19.0, "Servicios"),
    (47.0, 19.0, "Estac."),
]

FILAS, COLS = MAPA.shape


# ─────────────────────────────────────────────────────────────────────────────
# Motor principal del juego
# ─────────────────────────────────────────────────────────────────────────────

class MotorCrokis:
    """
    Motor del minijuego PAC-TESE.
    Gestiona la cuadrícula, colisiones, puntos, puntaje,
    fantasmas, pastillas de poder, fruta TESE y navegación A*.
    """

    def __init__(self):
        # ── Jugador ───────────────────────────────────────────────────────────
        self.px = 4    # columna inicial (pasillo central)
        self.py = 4    # fila inicial (avenida)
        self.direccion = 'right'

        # ── Puntos recolectables ──────────────────────────────────────────────
        self.puntos = MAPA.copy().astype(np.int8)
        self.puntaje = 0
        self._recolectar(self.px, self.py)

        # ── Fantasmas ─────────────────────────────────────────────────────────
        self.fantasmas = [Fantasma(fx, fy, color)
                          for fx, fy, color in _BASE_FANTASMAS]

        # ── Pastillas de poder ────────────────────────────────────────────────
        self.pastillas_poder = list(_PASTILLAS_INICIALES)  # [(col, fila), ...]

        # ── Fruta TESE ────────────────────────────────────────────────────────
        self.fruta_activa = None   # (col, fila) o None
        self.fruta_timer  = 0.0
        self._puntaje_fruta_anterior = 0

        # ── Modo vulnerable global ────────────────────────────────────────────
        self.modo_vulnerable_timer = 0.0

        # ── Ruta A* activa ────────────────────────────────────────────────────
        self.ruta_activa = []   # [(fila, col), ...] celdas pendientes

        # ── Estado del juego ──────────────────────────────────────────────────
        self.game_over = False

    # ── Movimiento y colisiones del jugador ───────────────────────────────────

    def mover(self, dx, dy):
        """
        Intenta mover al jugador (dx, dy) celdas.
        Retorna True si el movimiento fue exitoso.
        Colisión: si MAPA[nueva_fila][nueva_col] == 1, el movimiento se anula.
        """
        nx = self.px + dx
        ny = self.py + dy

        if nx < 0 or nx >= COLS or ny < 0 or ny >= FILAS:
            return False
        if MAPA[ny, nx] == 1:
            return False

        self.px = nx
        self.py = ny
        self._recolectar(nx, ny)
        self._verificar_pastilla(nx, ny)
        return True

    def mover_arriba(self):
        self.direccion = 'up'
        return self.mover(0, -1)

    def mover_abajo(self):
        self.direccion = 'down'
        return self.mover(0, 1)

    def mover_derecha(self):
        self.direccion = 'right'
        return self.mover(1, 0)

    def mover_izquierda(self):
        self.direccion = 'left'
        return self.mover(-1, 0)

    def _recolectar(self, col, fila):
        """Recoge el punto en (col, fila) si existe."""
        if self.puntos[fila, col] == 0:
            self.puntos[fila, col] = -1
            self.puntaje += 10

    def _verificar_pastilla(self, col, fila):
        """Comprueba si el jugador pisó una pastilla de poder."""
        if (col, fila) in self.pastillas_poder:
            self.pastillas_poder.remove((col, fila))
            self.activar_modo_vulnerable()

    # ── Lógica de fantasmas ───────────────────────────────────────────────────

    def tick_fantasmas(self, dt: float = 0.2) -> None:
        """
        Mueve todos los fantasmas, decrementa timers y verifica colisiones.
        Llamado cada 200 ms desde _tick_juego() en vista_gui.py.
        """
        if self.game_over:
            return

        # Decrementar timer global de modo vulnerable
        if self.modo_vulnerable_timer > 0:
            self.modo_vulnerable_timer -= dt

        # Mover cada fantasma y decrementar su timer individual
        for f in self.fantasmas:
            f.mover(MAPA, self.px, self.py)
            f.tick_vulnerable(dt)

        # Verificar colisiones jugador-fantasma
        self.verificar_colision_fantasmas()

        # Verificar aparición/desaparición de fruta
        self.verificar_fruta(dt)

    def activar_modo_vulnerable(self) -> None:
        """Activa MODO_VULNERABLE en los 3 fantasmas durante PODER_DURACION segundos."""
        self.modo_vulnerable_timer = PODER_DURACION
        for f in self.fantasmas:
            f.activar_vulnerable(PODER_DURACION)

    def verificar_colision_fantasmas(self) -> None:
        """
        Verifica colisión jugador-fantasma:
        - Fantasma vulnerable → +200 pts, regresar a base
        - Fantasma normal     → GAME OVER
        """
        for f in self.fantasmas:
            if f.fx == self.px and f.fy == self.py:
                if f.es_vulnerable():
                    self.puntaje += 200
                    f.regresar_a_base()
                else:
                    self.game_over = True
                    return

    # ── Fruta TESE ────────────────────────────────────────────────────────────

    def verificar_fruta(self, dt: float = 0.2) -> None:
        """
        Coloca fruta si el puntaje alcanzó un nuevo múltiplo de FRUTA_INTERVALO.
        Retira la fruta si expiró el timer o si el jugador la recogió.
        """
        # ¿El jugador está sobre la fruta?
        if self.fruta_activa is not None:
            fc, ff = self.fruta_activa
            if self.px == fc and self.py == ff:
                self.puntaje += FRUTA_PUNTOS
                self.fruta_activa = None
                self.fruta_timer  = 0.0
                return

        # Decrementar timer de fruta activa
        if self.fruta_activa is not None:
            self.fruta_timer -= dt
            if self.fruta_timer <= 0.0:
                self.fruta_activa = None
                self.fruta_timer  = 0.0

        # ¿Hay que colocar una nueva fruta?
        umbral = (self.puntaje // FRUTA_INTERVALO) * FRUTA_INTERVALO
        if (umbral > 0
                and umbral > self._puntaje_fruta_anterior
                and self.fruta_activa is None):
            self._puntaje_fruta_anterior = umbral
            # Buscar celda transitable para la fruta
            col_f, fil_f = self._celda_fruta()
            if col_f is not None:
                self.fruta_activa = (col_f, fil_f)
                self.fruta_timer  = FRUTA_DURACION

    def _celda_fruta(self):
        """Retorna (col, fila) para colocar la fruta; busca la más cercana si la preferida es pared."""
        if MAPA[FRUTA_FILA, FRUTA_COL] == 0:
            return FRUTA_COL, FRUTA_FILA
        # BFS de radio 1 para encontrar celda transitable cercana
        for df in range(-1, 2):
            for dc in range(-1, 2):
                nf, nc = FRUTA_FILA + df, FRUTA_COL + dc
                if 0 <= nf < FILAS and 0 <= nc < COLS and MAPA[nf, nc] == 0:
                    return nc, nf
        return None, None

    # ── Consultas de estado ───────────────────────────────────────────────────

    def puntos_restantes(self):
        return int(np.sum(self.puntos == 0))

    def juego_terminado(self):
        return self.puntos_restantes() == 0

    def obtener_estado(self):
        """Devuelve todo lo necesario para dibujar un frame."""
        return {
            # Campos existentes (sin modificar)
            "px":        self.px,
            "py":        self.py,
            "direccion": self.direccion,
            "puntos":    self.puntos,
            "puntaje":   self.puntaje,
            "terminado": self.juego_terminado(),
            # Campos nuevos
            "fantasmas": [
                {
                    "fx":         f.fx,
                    "fy":         f.fy,
                    "color":      f.color_actual(),
                    "vulnerable": f.es_vulnerable(),
                }
                for f in self.fantasmas
            ],
            "pastillas_poder":      list(self.pastillas_poder),
            "fruta_activa":         self.fruta_activa,
            "ruta_activa":          list(self.ruta_activa),
            "game_over":            self.game_over,
            "modo_vulnerable_timer": self.modo_vulnerable_timer,
        }

    # ── Reinicio completo ─────────────────────────────────────────────────────

    def reiniciar(self):
        """Reinicia el juego al estado inicial completo."""
        # Jugador
        self.px = 4
        self.py = 4
        self.direccion = 'right'
        self.puntos = MAPA.copy().astype(np.int8)
        self.puntaje = 0
        self._recolectar(self.px, self.py)

        # Fantasmas
        self.fantasmas = [Fantasma(fx, fy, color)
                          for fx, fy, color in _BASE_FANTASMAS]

        # Pastillas de poder
        self.pastillas_poder = list(_PASTILLAS_INICIALES)

        # Fruta
        self.fruta_activa = None
        self.fruta_timer  = 0.0
        self._puntaje_fruta_anterior = 0

        # Modo vulnerable
        self.modo_vulnerable_timer = 0.0

        # Ruta A*
        self.ruta_activa = []

        # Estado del juego
        self.game_over = False

    # ── Alias de compatibilidad ───────────────────────────────────────────────

    def obtener_posicion_avatar(self):
        return float(self.px), float(self.py)

    def establecer_limites_mapa(self, ancho, alto):
        pass

    def reiniciar_posicion(self):
        self.reiniciar()
