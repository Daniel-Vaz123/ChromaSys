"""
Buscaminas Cyber-Grid — ChromaSys  v4.0
Ventana: 800×600 px  |  Split-screen layout
  Panel izquierdo (HUD):  x=0,   w=300, h=600
  Panel derecho (Grid):   x=300, w=500, h=600
  Grid 10×10 @ 48 px = 480×480, centrado en el panel derecho
"""

import sys
import math
import random
import os
from dataclasses import dataclass

try:
    import pygame
except ImportError:
    pygame = None

# ---------------------------------------------------------------------------
# Constantes de layout  (todas derivadas matemáticamente)
# ---------------------------------------------------------------------------

FILAS     = 10
COLS      = 10
MINAS     = 15
FPS       = 60

# Ventana
ANCHO     = 800
ALTO      = 600

# Panel izquierdo (HUD)
HUD_W     = 300
HUD_H     = ALTO          # 600

# Panel derecho (tablero)
BOARD_X   = HUD_W         # 300  — origen X del panel derecho
BOARD_W   = ANCHO - HUD_W # 500
BOARD_H   = ALTO          # 600

# Grid
CELL_SIZE = 48            # 10 × 48 = 480 px
GRID_W    = COLS * CELL_SIZE   # 480
GRID_H    = FILAS * CELL_SIZE  # 480

# Offsets para centrar el grid dentro del panel derecho
GRID_OX   = BOARD_X + (BOARD_W - GRID_W) // 2   # 300 + 10 = 310
GRID_OY   = (BOARD_H - GRID_H) // 2             # 60

# Logo en el panel izquierdo
LOGO_SIZE = 200
LOGO_X    = (HUD_W - LOGO_SIZE) // 2   # 50  — centrado horizontalmente
LOGO_Y    = 20                          # margen superior

# Nombre del asset fotográfico
NOMBRE_ASSET = "image_44a107.jpg"

# ---------------------------------------------------------------------------
# Paleta de colores
# ---------------------------------------------------------------------------

C_FONDO       = (18,  18,  18)
C_PANEL_IZQ   = (12,  16,  22)    # fondo del panel izquierdo
C_PANEL_DER   = (15,  18,  24)    # fondo del panel derecho
C_DIVISOR     = (46,  74, 106)    # línea vertical divisoria
C_OCULTA      = (30,  42,  58)
C_BORDE       = (46,  74, 106)
C_REVELADA    = (13,  17,  23)
C_ACENTO      = (0,  229, 255)    # cyan neón
C_TEXTO       = (232, 234, 240)
C_MUTED       = (90, 110, 130)
C_MINA        = (255,   0,  64)
C_BANDERA     = (240, 192,  64)
C_VERDE       = (57,  255,  20)

COLORES_NUM = {
    1: (0,  174, 239),
    2: (57, 255,  20),
    3: (255, 49,  49),
    4: (191, 95, 255),
    5: (255, 140,   0),
    6: (0,  229, 255),
    7: (255, 255, 255),
    8: (200, 200, 200),
}

# ---------------------------------------------------------------------------
# Dataclass Celda
# ---------------------------------------------------------------------------

@dataclass
class Celda:
    mina:    bool = False
    vecinas: int  = 0
    estado:  str  = "OCULTA"   # "OCULTA" | "REVELADA" | "BANDERA"

# ---------------------------------------------------------------------------
# Motor de juego  (lógica pura — sin cambios)
# ---------------------------------------------------------------------------

class MotorBuscaminas:

    def __init__(self) -> None:
        self.tablero: list[list[Celda]] = [
            [Celda() for _ in range(COLS)] for _ in range(FILAS)
        ]
        self.estado_partida:    str  = "ESPERA"
        self.segundos:          int  = 0
        self.banderas:          int  = 0
        self.primer_clic_hecho: bool = False

    def reiniciar(self) -> None:
        self.tablero = [
            [Celda() for _ in range(COLS)] for _ in range(FILAS)
        ]
        self.estado_partida    = "ESPERA"
        self.segundos          = 0
        self.banderas          = 0
        self.primer_clic_hecho = False

    def primer_clic(self, fila: int, col: int) -> None:
        deltas = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,0),(0,1),(1,-1),(1,0),(1,1)]
        zona = {(fila+df, col+dc)
                for df, dc in deltas
                if 0 <= fila+df < FILAS and 0 <= col+dc < COLS}
        candidatos = [(f, c) for f in range(FILAS) for c in range(COLS)
                      if (f, c) not in zona]
        for f, c in random.sample(candidatos, MINAS):
            self.tablero[f][c].mina = True
        self._calcular_vecinas()
        self.primer_clic_hecho = True
        self.estado_partida    = "ACTIVA"

    def _calcular_vecinas(self) -> None:
        deltas = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
        for f in range(FILAS):
            for c in range(COLS):
                if not self.tablero[f][c].mina:
                    self.tablero[f][c].vecinas = sum(
                        1 for df, dc in deltas
                        if 0 <= f+df < FILAS and 0 <= c+dc < COLS
                        and self.tablero[f+df][c+dc].mina
                    )

    def flood_fill(self, fila: int, col: int) -> None:
        if not (0 <= fila < FILAS and 0 <= col < COLS):
            return
        celda = self.tablero[fila][col]
        if celda.estado in ("REVELADA", "BANDERA"):
            return
        celda.estado = "REVELADA"
        if celda.vecinas > 0:
            return
        for df, dc in [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]:
            self.flood_fill(fila+df, col+dc)

    def revelar(self, fila: int, col: int) -> None:
        celda = self.tablero[fila][col]
        if celda.estado != "OCULTA":
            return
        if celda.mina:
            self.estado_partida = "GAME_OVER"
            return
        self.flood_fill(fila, col)
        self.verificar_victoria()

    def verificar_victoria(self) -> bool:
        for fila in self.tablero:
            for celda in fila:
                if not celda.mina and celda.estado == "OCULTA":
                    return False
        self.estado_partida = "VICTORIA"
        return True

    def toggle_bandera(self, fila: int, col: int) -> None:
        celda = self.tablero[fila][col]
        if celda.estado == "REVELADA":
            return
        if celda.estado == "OCULTA":
            celda.estado = "BANDERA"
            self.banderas += 1
        else:
            celda.estado = "OCULTA"
            self.banderas -= 1

    def tick(self) -> None:
        if self.estado_partida == "ACTIVA":
            self.segundos += 1

    @property
    def minas_restantes(self) -> int:
        return MINAS - self.banderas

# ---------------------------------------------------------------------------
# Helper: icono vectorial de mina naval
# ---------------------------------------------------------------------------

def _icono_mina(surf, cx: int, cy: int, radio: int,
                color_cuerpo, color_picos, grosor: int = 2) -> None:
    """Esfera oscura + 8 picos radiales. Fallback cuando no hay asset."""
    for ang in range(0, 360, 45):
        rad = math.radians(ang)
        px = int(cx + math.cos(rad) * (radio + 6))
        py = int(cy + math.sin(rad) * (radio + 6))
        pygame.draw.line(surf, color_picos, (cx, cy), (px, py), grosor)
        pygame.draw.circle(surf, color_picos, (px, py), grosor)
    pygame.draw.circle(surf, color_cuerpo, (cx, cy), radio)
    brillo = tuple(min(v + 70, 255) for v in color_cuerpo)
    pygame.draw.circle(surf, brillo,
                       (cx - radio//3, cy - radio//3), max(radio//4, 2))

# ---------------------------------------------------------------------------
# Renderer
# ---------------------------------------------------------------------------

class RendererBuscaminas:

    def __init__(self, motor: MotorBuscaminas) -> None:
        self.motor  = motor
        self._frame = 0

        pygame.init()
        self.pantalla = pygame.display.set_mode((ANCHO, ALTO))
        pygame.display.set_caption("Buscaminas Cyber-Grid — ChromaSys")

        # ── Fuentes ───────────────────────────────────────────────────────
        self.f_titulo    = pygame.font.SysFont("Segoe UI",  12, bold=True)
        self.f_label     = pygame.font.SysFont("Segoe UI",  11, bold=True)
        self.f_valor     = pygame.font.SysFont("Consolas",  34, bold=True)
        self.f_ctrl_hdr  = pygame.font.SysFont("Segoe UI",  10, bold=True)
        self.f_ctrl      = pygame.font.SysFont("Consolas",  10)
        self.f_num       = pygame.font.SysFont("Consolas",  20, bold=True)
        self.f_over      = pygame.font.SysFont("Segoe UI",  52, bold=True)
        self.f_over_sm   = pygame.font.SysFont("Segoe UI",  18)
        self.f_hint      = pygame.font.SysFont("Segoe UI",  10)

        # ── Asset fotográfico ─────────────────────────────────────────────
        self.img_logo = None   # 200×200 para el panel izquierdo
        self.img_over = None   # 220×220 para el overlay de GAME OVER
        self._cargar_asset()

    # ── Carga del asset ───────────────────────────────────────────────────
    def _cargar_asset(self) -> None:
        ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            NOMBRE_ASSET)
        if not os.path.isfile(ruta):
            return
        try:
            raw = pygame.image.load(ruta).convert_alpha()
            self.img_logo = pygame.transform.smoothscale(raw, (LOGO_SIZE, LOGO_SIZE))
            self.img_over = pygame.transform.smoothscale(raw, (220, 220))
        except Exception:
            pass

    # ── Coordenadas de pantalla → celda ──────────────────────────────────
    def pixel_a_celda(self, px: int, py: int):
        """Devuelve (fila, col) si el clic cae dentro del grid, o None."""
        col  = (px - GRID_OX) // CELL_SIZE
        fila = (py - GRID_OY) // CELL_SIZE
        if 0 <= fila < FILAS and 0 <= col < COLS:
            # Verificar que el píxel está dentro del rectángulo exacto del grid
            if (GRID_OX <= px < GRID_OX + GRID_W and
                    GRID_OY <= py < GRID_OY + GRID_H):
                return (fila, col)
        return None

    # ── Panel izquierdo (HUD) ─────────────────────────────────────────────
    def _dibujar_panel_izq(self) -> None:
        # Fondo
        pygame.draw.rect(self.pantalla, C_PANEL_IZQ,
                         pygame.Rect(0, 0, HUD_W, HUD_H))
        # Línea divisoria derecha
        pygame.draw.line(self.pantalla, C_DIVISOR,
                         (HUD_W - 1, 0), (HUD_W - 1, HUD_H), 2)

        # ── Logo 200×200 ──────────────────────────────────────────────────
        if self.img_logo:
            # Marco neón cian
            pygame.draw.rect(self.pantalla, C_ACENTO,
                             pygame.Rect(LOGO_X - 3, LOGO_Y - 3,
                                         LOGO_SIZE + 6, LOGO_SIZE + 6),
                             2, border_radius=6)
            self.pantalla.blit(self.img_logo, (LOGO_X, LOGO_Y))
        else:
            # Fallback vectorial
            pygame.draw.rect(self.pantalla, C_ACENTO,
                             pygame.Rect(LOGO_X - 3, LOGO_Y - 3,
                                         LOGO_SIZE + 6, LOGO_SIZE + 6),
                             2, border_radius=6)
            _icono_mina(self.pantalla,
                        LOGO_X + LOGO_SIZE//2, LOGO_Y + LOGO_SIZE//2,
                        LOGO_SIZE//2 - 12,
                        color_cuerpo=(25, 25, 25),
                        color_picos=C_ACENTO, grosor=4)

        # ── Título del juego ──────────────────────────────────────────────
        y_cur = LOGO_Y + LOGO_SIZE + 18
        tit = self.f_titulo.render("BUSCAMINAS  CYBER-GRID", True, C_ACENTO)
        self.pantalla.blit(tit, tit.get_rect(centerx=HUD_W//2, top=y_cur))
        y_cur += tit.get_height() + 4

        # Separador
        pygame.draw.line(self.pantalla, C_DIVISOR,
                         (20, y_cur), (HUD_W - 20, y_cur), 1)
        y_cur += 14

        # ── Cronómetro ────────────────────────────────────────────────────
        mins, segs = divmod(self.motor.segundos, 60)
        lbl_t = self.f_label.render("TIEMPO", True, C_ACENTO)
        val_t = self.f_valor.render(f"{mins:02d}:{segs:02d}", True, C_TEXTO)
        self.pantalla.blit(lbl_t, lbl_t.get_rect(centerx=HUD_W//2, top=y_cur))
        y_cur += lbl_t.get_height() + 2
        self.pantalla.blit(val_t, val_t.get_rect(centerx=HUD_W//2, top=y_cur))
        y_cur += val_t.get_height() + 16

        # ── Contador de minas ─────────────────────────────────────────────
        lbl_m = self.f_label.render("MINAS RESTANTES", True, C_ACENTO)
        val_m = self.f_valor.render(f"{self.motor.minas_restantes:02d}", True, C_MINA)
        self.pantalla.blit(lbl_m, lbl_m.get_rect(centerx=HUD_W//2, top=y_cur))
        y_cur += lbl_m.get_height() + 2
        self.pantalla.blit(val_m, val_m.get_rect(centerx=HUD_W//2, top=y_cur))
        y_cur += val_m.get_height() + 16

        # Separador
        pygame.draw.line(self.pantalla, C_DIVISOR,
                         (20, y_cur), (HUD_W - 20, y_cur), 1)
        y_cur += 14

        # ── Guía de controles ─────────────────────────────────────────────
        hdr = self.f_ctrl_hdr.render("CONTROLES", True, C_ACENTO)
        self.pantalla.blit(hdr, hdr.get_rect(centerx=HUD_W//2, top=y_cur))
        y_cur += hdr.get_height() + 8

        controles = [
            ("Clic Izq",  "Revelar celda"),
            ("Clic Der",  "Colocar bandera"),
            ("R",         "Reiniciar partida"),
            ("ESC",       "Cerrar juego"),
        ]
        for tecla, accion in controles:
            s_k = self.f_ctrl.render(f"{tecla:<10}", True, C_ACENTO)
            s_a = self.f_ctrl.render(accion,          True, C_TEXTO)
            x_k = 22
            x_a = x_k + s_k.get_width() + 4
            self.pantalla.blit(s_k, (x_k, y_cur))
            self.pantalla.blit(s_a, (x_a, y_cur))
            y_cur += s_k.get_height() + 5

        # ── Estado de la partida (pie del panel) ──────────────────────────
        estado_txt = {
            "ESPERA":    ("Esperando primer clic...", C_MUTED),
            "ACTIVA":    ("Partida en curso",         C_VERDE),
            "VICTORIA":  ("¡Victoria!",               C_VERDE),
            "GAME_OVER": ("Game Over",                C_MINA),
        }.get(self.motor.estado_partida, ("", C_TEXTO))

        s_est = self.f_hint.render(estado_txt[0], True, estado_txt[1])
        self.pantalla.blit(s_est, s_est.get_rect(
            centerx=HUD_W//2, bottom=HUD_H - 12))

    # ── Panel derecho (tablero) ───────────────────────────────────────────
    def _dibujar_panel_der(self) -> None:
        # Fondo del panel derecho
        pygame.draw.rect(self.pantalla, C_PANEL_DER,
                         pygame.Rect(BOARD_X, 0, BOARD_W, BOARD_H))

        # Borde exterior del grid (marco neón sutil)
        pygame.draw.rect(self.pantalla, C_DIVISOR,
                         pygame.Rect(GRID_OX - 1, GRID_OY - 1,
                                     GRID_W + 2, GRID_H + 2), 1)

        # Celdas
        for f in range(FILAS):
            for c in range(COLS):
                self._dibujar_celda(f, c, self.motor.tablero[f][c])

    def _dibujar_celda(self, fila: int, col: int, celda: Celda) -> None:
        x    = GRID_OX + col  * CELL_SIZE
        y    = GRID_OY + fila * CELL_SIZE
        rect = pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)

        if celda.estado == "OCULTA":
            pygame.draw.rect(self.pantalla, C_OCULTA, rect)
            pygame.draw.rect(self.pantalla, C_BORDE,  rect, 1)
            # Bisel superior-izquierdo
            pygame.draw.line(self.pantalla, (60, 90, 130),
                             (x, y), (x + CELL_SIZE - 1, y), 1)
            pygame.draw.line(self.pantalla, (60, 90, 130),
                             (x, y), (x, y + CELL_SIZE - 1), 1)

        elif celda.estado == "BANDERA":
            pygame.draw.rect(self.pantalla, C_OCULTA, rect)
            pygame.draw.rect(self.pantalla, C_BORDE,  rect, 1)
            cx, cy = x + CELL_SIZE//2, y + CELL_SIZE//2
            pygame.draw.line(self.pantalla, C_BANDERA,
                             (cx, cy - 13), (cx, cy + 13), 2)
            pygame.draw.polygon(self.pantalla, C_BANDERA,
                                [(cx, cy - 13), (cx + 12, cy - 5), (cx, cy + 2)])

        elif celda.estado == "REVELADA":
            pygame.draw.rect(self.pantalla, C_REVELADA, rect)
            pygame.draw.rect(self.pantalla, (25, 30, 40), rect, 1)

            if celda.mina:
                pygame.draw.rect(self.pantalla, (55, 0, 8), rect)
                cx, cy = x + CELL_SIZE//2, y + CELL_SIZE//2
                _icono_mina(self.pantalla, cx, cy, CELL_SIZE//2 - 8,
                            color_cuerpo=(15, 15, 15),
                            color_picos=C_MINA, grosor=2)
            elif celda.vecinas > 0:
                color = COLORES_NUM.get(celda.vecinas, (255, 255, 255))
                s = self.f_num.render(str(celda.vecinas), True, color)
                self.pantalla.blit(s, s.get_rect(
                    center=(x + CELL_SIZE//2, y + CELL_SIZE//2)))

    # ── Overlay de fin de juego (cubre toda la ventana) ───────────────────
    def _dibujar_overlay(self) -> None:
        estado = self.motor.estado_partida
        if estado not in ("VICTORIA", "GAME_OVER"):
            return

        self._frame += 1

        # Velo semitransparente sobre toda la ventana
        velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        velo.fill((0, 0, 0, 185))
        self.pantalla.blit(velo, (0, 0))

        cx = ANCHO // 2
        cy = ALTO  // 2

        if estado == "VICTORIA":
            s_t = self.f_over.render("¡VICTORIA!", True, C_VERDE)
            mins, segs = divmod(self.motor.segundos, 60)
            s_s = self.f_over_sm.render(f"Tiempo: {mins:02d}:{segs:02d}", True, C_TEXTO)
            s_h = self.f_hint.render("Presiona  R  para reiniciar", True, (140, 160, 140))
            self.pantalla.blit(s_t, s_t.get_rect(centerx=cx, centery=cy - 30))
            self.pantalla.blit(s_s, s_s.get_rect(centerx=cx, centery=cy + 24))
            self.pantalla.blit(s_h, s_h.get_rect(centerx=cx, centery=cy + 56))

        else:  # GAME_OVER
            pulso = math.sin(self._frame * 0.07)

            # Halo rojo pulsante
            halo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            pygame.draw.circle(halo, (*C_MINA, int(55 + abs(pulso) * 85)),
                               (cx, cy - 70), int(130 + pulso * 18))
            self.pantalla.blit(halo, (0, 0))

            # Asset fotográfico o icono vectorial
            if self.img_over:
                tam = int(200 + pulso * 16)
                img_s = pygame.transform.smoothscale(self.img_over, (tam, tam))
                r = img_s.get_rect(centerx=cx, centery=cy - 70)
                self.pantalla.blit(img_s, r)
                pygame.draw.rect(self.pantalla, C_MINA,
                                 r.inflate(6, 6), 3, border_radius=8)
            else:
                radio = int(80 + pulso * 14)
                _icono_mina(self.pantalla, cx, cy - 70, radio,
                            color_cuerpo=(12, 12, 12),
                            color_picos=C_MINA, grosor=4)

            s_go = self.f_over.render("GAME  OVER", True, C_MINA)
            s_h  = self.f_over_sm.render(
                "R: reiniciar  |  ESC: salir", True, C_TEXTO)
            self.pantalla.blit(s_go, s_go.get_rect(centerx=cx, centery=cy + 80))
            self.pantalla.blit(s_h,  s_h.get_rect(centerx=cx,  centery=cy + 128))

    # ── Frame completo ────────────────────────────────────────────────────
    def dibujar(self) -> None:
        self.pantalla.fill(C_FONDO)          # limpia artefactos
        self._dibujar_panel_izq()
        self._dibujar_panel_der()
        self._dibujar_overlay()
        pygame.display.flip()

# ---------------------------------------------------------------------------
# Bucle principal
# ---------------------------------------------------------------------------

def main() -> None:
    motor    = MotorBuscaminas()
    renderer = RendererBuscaminas(motor)
    clock    = pygame.time.Clock()

    EVENTO_TICK = pygame.USEREVENT + 1
    pygame.time.set_timer(EVENTO_TICK, 1000)

    corriendo = True
    while corriendo:
        for evento in pygame.event.get():

            if evento.type == pygame.QUIT:
                corriendo = False

            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    corriendo = False
                elif evento.key == pygame.K_r:
                    motor.reiniciar()

            elif evento.type == EVENTO_TICK:
                motor.tick()

            elif evento.type == pygame.MOUSEBUTTONDOWN:
                if motor.estado_partida in ("VICTORIA", "GAME_OVER"):
                    continue
                pos = renderer.pixel_a_celda(evento.pos[0], evento.pos[1])
                if pos is None:
                    continue
                fila, col = pos

                if evento.button == 1:
                    if not motor.primer_clic_hecho:
                        motor.primer_clic(fila, col)
                    motor.revelar(fila, col)
                elif evento.button == 3:
                    if motor.estado_partida in ("ESPERA", "ACTIVA"):
                        motor.toggle_bandera(fila, col)

        renderer.dibujar()
        clock.tick(FPS)

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
