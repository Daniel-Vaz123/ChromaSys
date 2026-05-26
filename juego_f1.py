"""
juego_f1.py  –  Simulador 2D de Fórmula 1 (ChromaSys)
Versión 9: Doble mapa, audio .ogg, minimapa con backdrop, flechas de dirección.
"""

import pygame
import math
import sys
import os
import random

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------
SCREEN_W, SCREEN_H = 800, 600
CENTER_X, CENTER_Y = SCREEN_W // 2, SCREEN_H // 2

WORLD_SIZE    = 4000   # la imagen se escala a este tamaño

BG_GRASS      = (26, 51, 26)   # #1A331A

# ── Layout de las 4 esquinas ──────────────────────────────────────────────
UI_MARGIN     = 20

# Esquina superior derecha: Minimapa
MAP_SIZE      = 200                  # imagen del minimapa
MAP_BACKDROP  = 210                  # backdrop negro con borde
MAP_OX        = SCREEN_W - MAP_BACKDROP - UI_MARGIN
MAP_OY        = UI_MARGIN
MAP_BORDER    = (0, 220, 255)        # cian neón
MAP_PLAYER    = (220, 30,  30)

# Esquina inferior derecha: Telemetría circular
TELEM_R       = 52               # radio exterior del velocímetro
TELEM_CX      = SCREEN_W - TELEM_R - UI_MARGIN - 10
TELEM_CY      = SCREEN_H - TELEM_R - UI_MARGIN - 10

# Esquina inferior izquierda: PiP cámara a bordo
_PIP_W, _PIP_H = 280, 160
PIP_X         = UI_MARGIN
PIP_Y         = SCREEN_H - _PIP_H - UI_MARGIN

# Esquina superior izquierda: HUD de telemetría de texto
HUD_X         = UI_MARGIN
HUD_Y         = UI_MARGIN

ACCEL         = 0.25
BRAKE         = 0.40
FRICTION_ON   = 0.98
FRICTION_OFF  = 0.85
MAX_SPEED     = 12.0
MAX_SPEED_OFF = MAX_SPEED * 0.20
STEER_SPEED   = 3.0
KMH_FACTOR    = 18.0

CAR_BODY      = (220, 30,  30)
CAR_NOSE      = (255, 200,  0)
CAR_WING      = (30,  30,  30)

# Posición de salida detectada por análisis de píxeles de pista_cota.png
# Imagen original 800×760 → asfalto recta principal en norm (0.355, 0.900)
START_NX      = 0.355
START_NY      = 0.900
START_ANGLE   = 180.0   # apunta hacia T1 (izquierda)

TOTAL_LAPS    = 3

# Tiempo máximo en el pasto antes del rescate (ms)
GRASS_RESCUE_MS = 3000

# Estados
STATE_WAITING  = "WAITING"
STATE_RACING   = "RACING"
STATE_FINISHED = "FINISHED"

LIGHT_DURATION = 1000
LIGHTS_SEQ     = ["3", "2", "1", "GO!"]

# Checkpoints en coordenadas normalizadas
# FINISH: recta principal (línea de meta)
# CP_MITAD: recta trasera opuesta (antifraude)
FINISH_NORM   = (0.355, 0.895)
CP_MITAD_NORM = (0.680, 0.190)   # recta trasera opuesta

_CW, _CH = 120, 24   # tamaño de las cajas de colisión de checkpoints

# Línea de meta extendida
FINISH_W = 600
FINISH_H = 80

# ── Waypoints COTA (coordenadas absolutas en mundo 4000×4000, sentido antihorario) ──
WAYPOINTS = [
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
WAYPOINT_RADIUS  = 150   # px — umbral para avanzar al siguiente waypoint
STEER_SPEED_BOT  = 2.8   # grados/frame máximo de giro de los bots


def norm_to_world_rect(nx, ny, w=_CW, h=_CH):
    return pygame.Rect(
        int(nx * WORLD_SIZE) - w // 2,
        int(ny * WORLD_SIZE) - h // 2,
        w, h
    )


# ---------------------------------------------------------------------------
# Fondo enriquecido (gradas, paddock) — generado una sola vez
# ---------------------------------------------------------------------------

def build_background(world_size, seed=42):
    rng  = random.Random(seed)
    surf = pygame.Surface((world_size, world_size))
    surf.fill(BG_GRASS)
    colors = [
        (55, 55, 55), (70, 70, 70), (80, 65, 50),
        (40, 40, 40), (90, 90, 90),
    ]
    for _ in range(60):
        x = rng.randint(0, world_size - 300)
        y = rng.randint(0, world_size - 200)
        w = rng.randint(80, 300)
        h = rng.randint(40, 180)
        pygame.draw.rect(surf, rng.choice(colors), pygame.Rect(x, y, w, h))
    for _ in range(30):
        x = rng.randint(0, world_size - 200)
        y = rng.randint(0, world_size - 200)
        for k in range(6):
            pygame.draw.line(surf, (60, 60, 60),
                             (x + k * 30, y), (x + k * 30, y + 60), 2)
    for _ in range(20):
        cx = rng.randint(100, world_size - 100)
        cy = rng.randint(100, world_size - 100)
        pts = [(cx + rng.randint(-60, 60), cy + rng.randint(-60, 60))
               for _ in range(6)]
        pygame.draw.polygon(surf, rng.choice(colors), pts)
    return surf


# ---------------------------------------------------------------------------
# Línea de meta (damero)
# ---------------------------------------------------------------------------

def build_finish_line_surf(width=FINISH_W, height=FINISH_H, squares=10):
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    sq_w = width // squares
    sq_h = height // 2
    for i in range(squares):
        for j in range(2):
            color = (255, 255, 255) if (i + j) % 2 == 0 else (0, 0, 0)
            pygame.draw.rect(surf, color,
                             pygame.Rect(i * sq_w, j * sq_h, sq_w, sq_h))
    return surf


# ---------------------------------------------------------------------------
# Monoplaza
# ---------------------------------------------------------------------------

def build_car_surface():
    w, h = 44, 20
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(surf, CAR_BODY, pygame.Rect(4, 5, 32, 10), border_radius=3)
    pygame.draw.polygon(surf, CAR_NOSE, [(36, 10), (44, 8), (44, 12)])
    pygame.draw.line(surf, CAR_WING, (4, 2), (4, 18), 4)
    pygame.draw.line(surf, CAR_WING, (34, 4), (34, 16), 2)
    for wx, wy in [(7, 2), (7, 15), (25, 2), (25, 15)]:
        pygame.draw.rect(surf, (20, 20, 20), pygame.Rect(wx, wy, 8, 3))
    return surf


def draw_car(surface, car_surf, angle, off_track):
    rotated = pygame.transform.rotate(car_surf, angle)
    rect    = rotated.get_rect(center=(CENTER_X, CENTER_Y))
    surface.blit(rotated, rect)
    if off_track:
        pygame.draw.circle(surface, (0, 200, 0), (CENTER_X, CENTER_Y), 28, 2)


# ---------------------------------------------------------------------------
# Minimapa
# ---------------------------------------------------------------------------

def draw_minimap(surface, minimap_surf, player_nx, player_ny, font_s,
                 rivales=None):
    """Minimapa en la esquina superior derecha con backdrop negro y borde cian."""
    BD = MAP_BACKDROP
    MS = MAP_SIZE
    # Offset para centrar la imagen de 200 dentro del backdrop de 210
    img_off = (BD - MS) // 2

    # ── Backdrop negro semitransparente ───────────────────────────────────────
    backdrop = pygame.Surface((BD, BD), pygame.SRCALPHA)
    backdrop.fill((0, 0, 0, 180))
    surface.blit(backdrop, (MAP_OX, MAP_OY))

    # ── Borde cian neón ───────────────────────────────────────────────────────
    pygame.draw.rect(surface, MAP_BORDER,
                     pygame.Rect(MAP_OX, MAP_OY, BD, BD), 2)

    # ── Imagen de la pista centrada ───────────────────────────────────────────
    surface.blit(minimap_surf, (MAP_OX + img_off, MAP_OY + img_off))

    # ── Puntos de los rivales ─────────────────────────────────────────────────
    if rivales:
        for rival in rivales:
            rnx, rny = rival.get_minimap_pos()
            rx = max(MAP_OX + img_off + 2,
                     min(MAP_OX + img_off + MS - 2,
                         int(MAP_OX + img_off + rnx * MS)))
            ry = max(MAP_OY + img_off + 2,
                     min(MAP_OY + img_off + MS - 2,
                         int(MAP_OY + img_off + rny * MS)))
            pygame.draw.circle(surface, rival.color, (rx, ry), 3)
            pygame.draw.circle(surface, (0, 0, 0), (rx, ry), 3, 1)

    # ── Punto del jugador ─────────────────────────────────────────────────────
    px = max(MAP_OX + img_off + 3,
             min(MAP_OX + img_off + MS - 3,
                 int(MAP_OX + img_off + player_nx * MS)))
    py = max(MAP_OY + img_off + 3,
             min(MAP_OY + img_off + MS - 3,
                 int(MAP_OY + img_off + player_ny * MS)))
    pygame.draw.circle(surface, MAP_PLAYER, (px, py), 4)
    pygame.draw.circle(surface, (255, 255, 255), (px, py), 4, 1)

    # ── Etiqueta ──────────────────────────────────────────────────────────────
    surface.blit(font_s.render("COTA", True, (200, 200, 200)),
                 (MAP_OX + img_off + 4, MAP_OY + img_off + 4))


# ---------------------------------------------------------------------------
# HUD
# ---------------------------------------------------------------------------

def fmt_time(ms):
    if ms is None:
        return "--:--.---"
    total_s = ms // 1000
    return f"{total_s // 60:02d}:{total_s % 60:02d}.{ms % 1000:03d}"


def draw_hud(surface, font_hud, font_small,
             state, lap, total_laps,
             lap_time_ms, best_lap_ms, speed_kmh, off_track,
             posiciones=None):
    """HUD de telemetría de texto — esquina superior izquierda."""
    PW = 240
    PH = 130 if not posiciones else 210   # se extiende para la tabla
    panel = pygame.Surface((PW, PH), pygame.SRCALPHA)
    panel.fill((0, 0, 0, 160))
    surface.blit(panel, (HUD_X, HUD_Y))
    # Borde azul corporativo
    pygame.draw.rect(surface, (0, 174, 239),
                     pygame.Rect(HUD_X, HUD_Y, PW, PH), 2)

    GOLD  = (255, 215,   0)
    WHITE = (220, 220, 220)
    RED   = (220,  80,  80)
    GREEN = ( 80, 200,  80)
    CYAN  = (  0, 200, 220)

    x0 = HUD_X + 8
    surface.blit(font_hud.render(f"VUELTA  {lap} / {total_laps}", True, GOLD),
                 (x0, HUD_Y + 8))
    surface.blit(font_small.render("Tiempo :", True, WHITE), (x0, HUD_Y + 30))
    surface.blit(font_small.render(fmt_time(lap_time_ms), True, CYAN), (x0 + 90, HUD_Y + 30))
    surface.blit(font_small.render("Mejor  :", True, WHITE), (x0, HUD_Y + 48))
    surface.blit(font_small.render(fmt_time(best_lap_ms), True, GOLD), (x0 + 90, HUD_Y + 48))
    surface.blit(font_small.render(f"Vel    : {speed_kmh:5.1f} km/h", True, WHITE),
                 (x0, HUD_Y + 66))
    estado_txt = "FUERA DE PISTA" if off_track else "EN PISTA"
    surface.blit(font_small.render(estado_txt, True, RED if off_track else GREEN),
                 (x0, HUD_Y + 84))
    if state == STATE_FINISHED:
        surface.blit(font_small.render("CARRERA TERMINADA", True, GOLD),
                     (x0, HUD_Y + 102))

    # ── Tabla de posiciones ───────────────────────────────────────────────────
    if posiciones:
        pygame.draw.line(surface, (0, 174, 239),
                         (HUD_X + 4, HUD_Y + 135), (HUD_X + PW - 4, HUD_Y + 135), 1)
        surface.blit(font_small.render("POSICIONES", True, GOLD), (x0, HUD_Y + 140))
        for i, entrada in enumerate(posiciones):
            color_txt = entrada["color"] if entrada["nombre"] != "Jugador" else WHITE
            txt = f"{i+1}. {entrada['nombre']}"
            surface.blit(font_small.render(txt, True, color_txt),
                         (x0, HUD_Y + 155 + i * 14))


# ---------------------------------------------------------------------------
# Semáforo
# ---------------------------------------------------------------------------

def draw_semaphore(surface, font_big, phase_index, phase_elapsed_ms):
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))
    surface.blit(overlay, (0, 0))

    label      = LIGHTS_SEQ[phase_index]
    color_txt  = (30, 220, 30) if label == "GO!" else (220, 220, 220)
    light_on   = [(200, 30, 30), (200, 30, 30), (200, 30, 30), (30, 200, 30)]
    light_off  = (60, 20, 20)

    n, r, spacing = 5, 22, 60
    start_lx = SCREEN_W // 2 - (n * spacing) // 2 + spacing // 2
    ly = SCREEN_H // 2 - 80

    for i in range(n):
        lit   = (phase_index >= 3) or (i < (3 - phase_index))
        color = light_on[phase_index] if lit else light_off
        pygame.draw.circle(surface, color, (start_lx + i * spacing, ly), r)
        pygame.draw.circle(surface, (80, 80, 80), (start_lx + i * spacing, ly), r, 2)

    txt = font_big.render(label, True, color_txt)
    surface.blit(txt, txt.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2)))

    bar_w = int(200 * min(phase_elapsed_ms / LIGHT_DURATION, 1.0))
    pygame.draw.rect(surface, (80, 80, 80),
                     pygame.Rect(SCREEN_W // 2 - 100, SCREEN_H // 2 + 50, 200, 8))
    pygame.draw.rect(surface, color_txt,
                     pygame.Rect(SCREEN_W // 2 - 100, SCREEN_H // 2 + 50, bar_w, 8))


# ---------------------------------------------------------------------------
# Pantalla de fin
# ---------------------------------------------------------------------------

def draw_finish_screen(surface, font_big, font_med, best_lap_ms, total_time_ms):
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    surface.blit(overlay, (0, 0))
    GOLD  = (255, 215, 0)
    WHITE = (220, 220, 220)
    for txt, color, dy in [
        ("CARRERA TERMINADA",                    GOLD,  -60),
        (f"Mejor vuelta : {fmt_time(best_lap_ms)}", WHITE,   0),
        (f"Tiempo total : {fmt_time(total_time_ms)}", WHITE,  40),
        ("ESC salir  |  R reiniciar",            (160, 160, 160), 90),
    ]:
        s = font_big.render(txt, True, color) if dy == -60 else font_med.render(txt, True, color)
        surface.blit(s, s.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 + dy)))


# ---------------------------------------------------------------------------
# Telemetría circular estilo F1
# ---------------------------------------------------------------------------

def _draw_arc_safe(surface, color, rect, start_angle, stop_angle, width):
    """Wrapper que evita el crash de pygame.draw.arc cuando start >= stop."""
    if stop_angle > start_angle + 0.01:
        pygame.draw.arc(surface, color, rect, start_angle, stop_angle, width)


def _gear_from_speed(speed_kmh):
    """Marcha simulada basada en velocidad."""
    thresholds = [30, 60, 90, 120, 160, 200, 240]
    for i, t in enumerate(thresholds):
        if speed_kmh < t:
            return i + 1
    return 8


def draw_telemetria_f1(surface, fonts, cx, cy,
                       speed_kmh, max_speed_kmh,
                       acelerando, frenando):
    """
    Velocímetro circular — esquina inferior derecha.
    Radio exterior = TELEM_R (definido en constantes).
    """
    R_OUT   = TELEM_R
    R_IN    = int(R_OUT * 0.73)
    ARC_W   = 7
    RPM_W   = 5

    ARC_START = math.radians(210)
    ARC_END   = math.radians(330)
    ARC_SPAN  = ARC_END - ARC_START

    # Fondo circular semitransparente
    bg = pygame.Surface((R_OUT * 2 + 20, R_OUT * 2 + 20), pygame.SRCALPHA)
    pygame.draw.circle(bg, (0, 0, 0, 190), (R_OUT + 10, R_OUT + 10), R_OUT + 8)
    # Borde azul corporativo
    pygame.draw.circle(bg, (0, 174, 239), (R_OUT + 10, R_OUT + 10), R_OUT + 8, 2)
    surface.blit(bg, (cx - R_OUT - 10, cy - R_OUT - 10))

    rect_out = pygame.Rect(cx - R_OUT, cy - R_OUT, R_OUT * 2, R_OUT * 2)
    rect_in  = pygame.Rect(cx - R_IN,  cy - R_IN,  R_IN  * 2, R_IN  * 2)

    # Arcos base
    _draw_arc_safe(surface, (60, 60, 60), rect_out, ARC_START, ARC_END, ARC_W)
    _draw_arc_safe(surface, (50, 50, 50), rect_in,  ARC_START, ARC_END, RPM_W)

    # Throttle
    throttle = min(max(speed_kmh / max_speed_kmh, 0.0), 1.0) if acelerando else 0.0
    if throttle > 0:
        _draw_arc_safe(surface, (0, 210, 80), rect_out,
                       ARC_START, ARC_START + ARC_SPAN * throttle, ARC_W)

    # Brake
    if frenando:
        _draw_arc_safe(surface, (220, 30, 30), rect_out,
                       ARC_END - ARC_SPAN * 0.85, ARC_END, ARC_W)

    # RPM
    rpm_pct = min(speed_kmh / max_speed_kmh, 1.0)
    rpm_color = (0, 200, 80) if rpm_pct < 0.6 else \
                (220, 200, 0) if rpm_pct < 0.85 else (200, 0, 180)
    _draw_arc_safe(surface, rpm_color, rect_in,
                   ARC_START, ARC_START + ARC_SPAN * rpm_pct, RPM_W)

    # Texto central
    font_vel, font_unit, font_gear = fonts
    sv = font_vel.render(f"{int(speed_kmh):3d}", True, (0, 220, 240))
    su = font_unit.render("km/h", True, (160, 160, 160))
    sg = font_gear.render(str(_gear_from_speed(speed_kmh)), True, (255, 215, 0))

    surface.blit(sv, sv.get_rect(center=(cx, cy - 6)))
    surface.blit(su, su.get_rect(center=(cx, cy + 18)))
    surface.blit(sg, sg.get_rect(midleft=(cx + R_OUT + 6, cy)))


# ---------------------------------------------------------------------------
# Cámara a bordo pseudo-3D (Picture-in-Picture)
# ---------------------------------------------------------------------------

# Surface del PiP reutilizable (se crea una vez en main y se pasa aquí)
# _PIP_W y _PIP_H se definen en las constantes de layout arriba.

def draw_pip_camera(surface, pip_surf,
                    speed_kmh, max_speed_kmh,
                    steering, pip_x, pip_y):
    """
    Vista a bordo pseudo-3D con cockpit 100% por código.
    Perspectiva T-Cam / sobre el hombro derecho.

    Capas (de fondo a frente):
      1. Cielo + asfalto
      2. Líneas de fuga sutiles
      3. Neumático delantero izquierdo
      4. Morro / chasis (trapecio plateado)
      5. Suspensión (líneas)
      6. Volante + pantalla de RPM
      7. Casco del piloto (esquina inferior derecha)
      8. Borde + etiqueta CAM
    """
    W, H = _PIP_W, _PIP_H
    pip_surf.fill((0, 0, 0, 0))

    # ── 1. Cielo y asfalto ────────────────────────────────────────────────────
    pygame.draw.rect(pip_surf, (28, 48, 85),  pygame.Rect(0, 0,      W, H // 2))
    pygame.draw.rect(pip_surf, (50, 80, 118), pygame.Rect(0, H // 4, W, H // 4))
    pygame.draw.rect(pip_surf, (38, 38, 38),  pygame.Rect(0, H // 2, W, H // 2))

    # ── 2. Líneas de fuga sutiles ─────────────────────────────────────────────
    speed_ratio = min(speed_kmh / max_speed_kmh, 1.0)
    vp_x = W // 2 - steering * 26
    vp_y = H // 2
    for i in range(8):
        t      = i / 7
        expand = 0.10 + speed_ratio * 0.28
        bx     = int(W * (t - 0.5) * (1.0 + expand) + W * 0.5)
        bx     = max(0, min(W, bx))
        pygame.draw.line(pip_surf, (75, 75, 75), (vp_x, vp_y), (bx, H), 1)
    for j in range(1, 5):
        frac   = j / 5.0
        y_line = int(vp_y + (H - vp_y) * (frac ** 1.8))
        xl     = int(vp_x + (0 - vp_x) * frac)
        xr     = int(vp_x + (W - vp_x) * frac)
        pygame.draw.line(pip_surf, (60, 60, 60), (xl, y_line), (xr, y_line), 1)

    # ── 3. Neumático delantero izquierdo ──────────────────────────────────────
    # Llanta gruesa gris muy oscuro, vista lateral-frontal
    tyre_pts = [
        (0,   H),
        (72,  H),
        (80,  H - 55),
        (12,  H - 55),
    ]
    pygame.draw.polygon(pip_surf, (17, 17, 17), tyre_pts)
    # Aro metálico
    rim_pts = [
        (18,  H - 10),
        (62,  H - 10),
        (68,  H - 48),
        (22,  H - 48),
    ]
    pygame.draw.polygon(pip_surf, (80, 80, 85), rim_pts)
    pygame.draw.polygon(pip_surf, (110, 110, 115), rim_pts, 2)
    # Detalle de rayos del aro
    rim_cx, rim_cy = 43, H - 29
    for ang in range(0, 360, 60):
        rad = math.radians(ang)
        pygame.draw.line(pip_surf, (130, 130, 135),
                         (rim_cx, rim_cy),
                         (int(rim_cx + 18 * math.cos(rad)),
                          int(rim_cy + 18 * math.sin(rad))), 1)

    # ── 4. Morro y chasis (trapecio plateado central) ─────────────────────────
    chassis_pts = [
        (W // 2 - 70, H),          # base izquierda
        (W // 2 + 90, H),          # base derecha (asimétrico: T-Cam izquierda)
        (W // 2 + 55, H - 60),     # tope derecho
        (W // 2 - 30, H - 60),     # tope izquierdo
    ]
    pygame.draw.polygon(pip_surf, (195, 195, 200), chassis_pts)   # plateado
    # Línea de borde del chasis
    pygame.draw.polygon(pip_surf, (240, 240, 245), chassis_pts, 2)
    # Franja de color del equipo (rojo Ferrari-ish)
    stripe_pts = [
        (W // 2 - 65, H - 5),
        (W // 2 + 85, H - 5),
        (W // 2 + 82, H - 18),
        (W // 2 - 62, H - 18),
    ]
    pygame.draw.polygon(pip_surf, (200, 25, 25), stripe_pts)

    # ── 5. Suspensión (líneas que conectan chasis con neumático) ──────────────
    pygame.draw.line(pip_surf, (30, 30, 30),
                     (W // 2 - 30, H - 58), (62, H - 50), 4)
    pygame.draw.line(pip_surf, (50, 50, 50),
                     (W // 2 - 28, H - 45), (68, H - 38), 3)

    # ── 6. Volante + pantalla de RPM ──────────────────────────────────────────
    # Volante: rectángulo negro redondeado
    wheel_rect = pygame.Rect(W // 2 + 10, H - 52, 52, 30)
    pygame.draw.rect(pip_surf, (12, 12, 12), wheel_rect, border_radius=6)
    pygame.draw.rect(pip_surf, (60, 60, 60), wheel_rect, 2, border_radius=6)
    # Pantalla de RPM (rectángulo cian/verde neón)
    rpm_pct   = min(speed_kmh / max_speed_kmh, 1.0)
    rpm_color = (0, 220, 180) if rpm_pct < 0.75 else (0, 255, 80)
    screen_rect = pygame.Rect(W // 2 + 16, H - 48, 40, 10)
    pygame.draw.rect(pip_surf, (5, 5, 5), screen_rect)
    filled = pygame.Rect(W // 2 + 16, H - 48, int(40 * rpm_pct), 10)
    pygame.draw.rect(pip_surf, rpm_color, filled)
    pygame.draw.rect(pip_surf, (80, 80, 80), screen_rect, 1)

    # ── 7. Casco del piloto (esquina inferior derecha) ────────────────────────
    hx, hy = W - 52, H - 38   # centro del casco
    # Cuerpo del casco (elipse blanca)
    pygame.draw.ellipse(pip_surf, (230, 230, 230),
                        pygame.Rect(hx - 34, hy - 28, 68, 52))
    # Visera (rectángulo oscuro curvo)
    pygame.draw.rect(pip_surf, (15, 15, 15),
                     pygame.Rect(hx - 26, hy - 10, 52, 18),
                     border_radius=4)
    pygame.draw.rect(pip_surf, (0, 180, 220),
                     pygame.Rect(hx - 26, hy - 10, 52, 18), 1,
                     border_radius=4)
    # Franjas de diseño del casco
    pygame.draw.line(pip_surf, (200, 25, 25),
                     (hx - 34, hy - 14), (hx + 34, hy - 14), 4)
    pygame.draw.line(pip_surf, (200, 25, 25),
                     (hx - 30, hy - 22), (hx + 30, hy - 22), 3)
    # Borde del casco
    pygame.draw.ellipse(pip_surf, (160, 160, 160),
                        pygame.Rect(hx - 34, hy - 28, 68, 52), 2)

    # ── 8. Borde azul corporativo + etiqueta ──────────────────────────────────
    pygame.draw.rect(pip_surf, (0, 174, 239), pygame.Rect(0, 0, W, H), 2)
    cam_font = pygame.font.SysFont("consolas", 10, bold=True)
    pip_surf.blit(cam_font.render("● CAM", True, (220, 30, 30)), (6, 4))

    surface.blit(pip_surf, (pip_x, pip_y))


# ---------------------------------------------------------------------------
# Flechas de dirección antihoraria sobre el mundo
# ---------------------------------------------------------------------------

def build_arrows_surf(world_size):
    """
    Dibuja 4 flechas blancas (triángulos) sobre una surface transparente
    del mismo tamaño que el mundo.  Las coordenadas están hardcodeadas
    sobre la pista COTA en coordenadas normalizadas → mundo 4000×4000.

    Flechas (sentido antihorario):
      1. Recta principal  → apunta izquierda (hacia T1)
      2. Recta trasera    → apunta derecha (hacia T12)
      3. Zona de las eses → apunta abajo-izquierda
      4. Zona del estadio → apunta arriba-derecha
    """
    surf = pygame.Surface((world_size, world_size), pygame.SRCALPHA)
    COLOR  = (255, 255, 255, 210)
    SHADOW = (0,   0,   0,   120)
    SZ     = 60   # tamaño base de la flecha

    def arrow(cx, cy, dx, dy):
        """Triángulo apuntando en dirección (dx, dy), centrado en (cx, cy)."""
        length = math.hypot(dx, dy)
        ux, uy = dx / length, dy / length          # unitario adelante
        px, py = -uy, ux                           # perpendicular

        tip  = (cx + ux * SZ,       cy + uy * SZ)
        bl   = (cx - ux * SZ * 0.5 + px * SZ * 0.5,
                cy - uy * SZ * 0.5 + py * SZ * 0.5)
        br   = (cx - ux * SZ * 0.5 - px * SZ * 0.5,
                cy - uy * SZ * 0.5 - py * SZ * 0.5)
        # Sombra desplazada
        off = 4
        shadow_pts = [(p[0] + off, p[1] + off) for p in (tip, bl, br)]
        pygame.draw.polygon(surf, SHADOW, shadow_pts)
        pygame.draw.polygon(surf, COLOR,  [tip, bl, br])

    W = world_size
    # Flecha 1: recta principal, apunta hacia la izquierda (T1)
    arrow(int(0.355 * W), int(0.860 * W), -1,  0)
    # Flecha 2: recta trasera larga, apunta hacia la derecha (T12)
    arrow(int(0.620 * W), int(0.200 * W),  1,  0)
    # Flecha 3: zona de las eses (sector medio), apunta abajo-izquierda
    arrow(int(0.480 * W), int(0.500 * W), -1,  1)
    # Flecha 4: zona del estadio (curva amplia), apunta arriba-derecha
    arrow(int(0.750 * W), int(0.420 * W),  1, -1)

    return surf


# ---------------------------------------------------------------------------
# Clase Rival — IA por waypoints
# ---------------------------------------------------------------------------

class Rival:
    """Coche rival controlado por IA que sigue WAYPOINTS en sentido antihorario."""

    def __init__(self, nombre, color, velocidad, wp_start=0):
        self.nombre          = nombre
        self.color           = color
        self.velocidad       = velocidad
        # Posición inicial: waypoint de salida con pequeño offset para no solaparse
        self.pos_x           = float(WAYPOINTS[wp_start][0])
        self.pos_y           = float(WAYPOINTS[wp_start][1])
        self.angulo          = 180.0
        self.target_waypoint = wp_start
        self.paso_mitad      = False
        self.vueltas         = 0
        self.ultimo_cruce_meta = 0

    def update(self, waypoints):
        """Navega hacia el waypoint objetivo; avanza al siguiente si está cerca."""
        tx, ty = waypoints[self.target_waypoint]
        dx = tx - self.pos_x
        dy = ty - self.pos_y
        dist = math.hypot(dx, dy)

        if dist < WAYPOINT_RADIUS:
            self.target_waypoint = (self.target_waypoint + 1) % len(waypoints)
            tx, ty = waypoints[self.target_waypoint]
            dx = tx - self.pos_x
            dy = ty - self.pos_y

        # Ángulo objetivo en grados (pygame: Y invertido)
        target_ang = math.degrees(math.atan2(-dy, dx))
        # Diferencia angular mínima
        diff = (target_ang - self.angulo + 180) % 360 - 180
        # Giro suave acotado
        giro = max(-STEER_SPEED_BOT, min(STEER_SPEED_BOT, diff))
        self.angulo += giro

        rad = math.radians(self.angulo)
        self.pos_x += self.velocidad * math.cos(rad)
        self.pos_y -= self.velocidad * math.sin(rad)

    def check_checkpoints(self, cp_mitad_rect, finish_rect_world):
        """Actualiza paso_mitad y vueltas según colisiones con checkpoints (debounce 3 s)."""
        tiempo_actual = pygame.time.get_ticks()
        car_pt = pygame.Rect(int(self.pos_x) - 5, int(self.pos_y) - 5, 10, 10)
        if car_pt.colliderect(cp_mitad_rect):
            self.paso_mitad = True
        if (self.paso_mitad
                and car_pt.colliderect(finish_rect_world)
                and (tiempo_actual - self.ultimo_cruce_meta) > 3000):
            self.vueltas              += 1
            self.paso_mitad            = False
            self.ultimo_cruce_meta  = tiempo_actual

    def draw(self, screen, ox, oy):
        """Dibuja el monoplaza como polígono simplificado (trapecio + nariz)."""
        sx = int(self.pos_x - ox)
        sy = int(self.pos_y - oy)
        # Solo dibujar si está en pantalla (margen de 60 px)
        if not (-60 <= sx <= SCREEN_W + 60 and -60 <= sy <= SCREEN_H + 60):
            return

        rad = math.radians(self.angulo)
        cos_a, sin_a = math.cos(rad), math.sin(rad)

        def rot(lx, ly):
            return (sx + int(lx * cos_a - ly * sin_a),
                    sy - int(lx * sin_a + ly * cos_a))

        # Cuerpo (trapecio)
        body = [rot(-16, -7), rot(14, -7), rot(14, 7), rot(-16, 7)]
        pygame.draw.polygon(screen, self.color, body)
        # Nariz
        nose = [rot(14, -4), rot(22, 0), rot(14, 4)]
        pygame.draw.polygon(screen, (200, 200, 200), nose)
        # Alerón trasero
        pygame.draw.line(screen, (30, 30, 30), rot(-16, -9), rot(-16, 9), 3)
        # Nombre encima
        font_tiny = pygame.font.SysFont("consolas", 10)
        lbl = font_tiny.render(self.nombre, True, (255, 255, 255))
        screen.blit(lbl, lbl.get_rect(center=(sx, sy - 18)))

    def get_minimap_pos(self):
        return self.pos_x / WORLD_SIZE, self.pos_y / WORLD_SIZE


# ---------------------------------------------------------------------------
# Tabla de posiciones
# ---------------------------------------------------------------------------

def calcular_posiciones(jugador_vueltas, jugador_wp, rivales):
    """
    Ordena jugador y rivales por vueltas completadas (desc),
    con target_waypoint como desempate (desc).
    """
    entradas = [{"nombre": "Jugador",
                 "color":  (220, 220, 220),
                 "vueltas": jugador_vueltas,
                 "wp":      jugador_wp}]
    for r in rivales:
        entradas.append({"nombre":  r.nombre,
                         "color":   r.color,
                         "vueltas": r.vueltas,
                         "wp":      r.target_waypoint})
    entradas.sort(key=lambda e: (e["vueltas"], e["wp"]), reverse=True)
    return entradas


# ---------------------------------------------------------------------------
# Etiqueta del jugador
# ---------------------------------------------------------------------------

def draw_player_label(surface, font_small):
    """Dibuja '(Jugador)' 30 px sobre el sprite del jugador."""
    lbl = font_small.render("(Jugador)", True, (255, 255, 255))
    surface.blit(lbl, lbl.get_rect(center=(CENTER_X, CENTER_Y - 30)))


# ---------------------------------------------------------------------------
# Bucle principal
# ---------------------------------------------------------------------------

def main():
    # ── Sin audio: motor en silencio total ────────────────────────────────────
    pygame.init()

    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("ChromaSys – F1 Simulator  |  COTA  v9")
    clock = pygame.time.Clock()

    base_dir = os.path.dirname(os.path.abspath(__file__))

    font_big   = pygame.font.SysFont("consolas", 52, bold=True)
    font_hud   = pygame.font.SysFont("consolas", 15, bold=True)
    font_med   = pygame.font.SysFont("consolas", 18, bold=True)
    font_small = pygame.font.SysFont("consolas", 13)
    font_s     = pygame.font.SysFont("consolas", 10)

    # Fuentes para la telemetría circular
    font_vel  = pygame.font.SysFont("consolas", 22, bold=True)
    font_unit = pygame.font.SysFont("consolas", 10)
    font_gear = pygame.font.SysFont("consolas", 20, bold=True)
    telem_fonts = (font_vel, font_unit, font_gear)

    # Surface del PiP
    pip_surf = pygame.Surface((_PIP_W, _PIP_H), pygame.SRCALPHA)

    # ── Mapa principal del mundo: pista_cota2.png (colisiones) ───────────────
    track_loaded = False
    for track_file in ("pista_cota2.png", "pista_cota.png"):
        try:
            raw_world = pygame.image.load(
                os.path.join(base_dir, track_file)
            ).convert_alpha()
            track_loaded = True
            print(f"[INFO] Mapa del mundo cargado: {track_file}")
            break
        except pygame.error as e:
            print(f"[WARN] No se pudo cargar {track_file}: {e}")
    if not track_loaded:
        print("[ERROR] No se encontró ningún archivo de pista.")
        pygame.quit()
        sys.exit(1)

    track_image = pygame.transform.smoothscale(raw_world, (WORLD_SIZE, WORLD_SIZE))
    track_mask  = pygame.mask.from_surface(track_image)

    # ── Minimapa HUD: pista_cota.png (200×200) ────────────────────────────────
    try:
        raw_mini = pygame.image.load(
            os.path.join(base_dir, "pista_cota.png")
        ).convert_alpha()
        minimap_surf = pygame.transform.smoothscale(raw_mini, (MAP_SIZE, MAP_SIZE))
    except pygame.error as e:
        print(f"[WARN] No se pudo cargar pista_cota.png para minimapa: {e}")
        # Fallback: usar el mismo mapa del mundo escalado
        minimap_surf = pygame.transform.smoothscale(raw_world, (MAP_SIZE, MAP_SIZE))

    finish_surf = build_finish_line_surf()

    # ── Flechas de dirección (pre-renderizadas sobre el mundo) ────────────────
    arrows_surf = build_arrows_surf(WORLD_SIZE)

    # ── Textura de pasto (tiling) ─────────────────────────────────────────────
    try:
        pasto_img = pygame.image.load(
            os.path.join(base_dir, "pasto.png")
        ).convert()
        ancho_pasto, alto_pasto = pasto_img.get_size()
    except pygame.error as e:
        print(f"[WARN] No se pudo cargar pasto.png: {e}. Usando color sólido.")
        pasto_img = None
        ancho_pasto = alto_pasto = 1

    # ── Sprite del monoplaza ──────────────────────────────────────────────────
    try:
        img_auto = pygame.image.load(
            os.path.join(base_dir, "auto.png")
        ).convert_alpha()
        img_auto = pygame.transform.smoothscale(img_auto, (40, 20))
    except pygame.error as e:
        print(f"[WARN] No se pudo cargar auto.png: {e}. Usando sprite por código.")
        img_auto = None

    finish_rect_world = norm_to_world_rect(*FINISH_NORM, w=FINISH_W, h=FINISH_H)
    cp_mitad_rect     = norm_to_world_rect(*CP_MITAD_NORM, w=160, h=30)

    # car_surf se usa como fallback si auto.png no está disponible
    car_surf = build_car_surface() if img_auto is None else None

    # ── Función de reinicio ───────────────────────────────────────────────────
    def reset_game():
        nonlocal pos_x, pos_y, speed, angle
        nonlocal last_valid_x, last_valid_y
        nonlocal state, semaphore_phase, semaphore_timer
        nonlocal lap, lap_start_ms, best_lap_ms, race_start_ms
        nonlocal paso_mitad
        nonlocal grass_entry_time, ultimo_cruce_meta

        pos_x  = START_NX * WORLD_SIZE
        pos_y  = START_NY * WORLD_SIZE
        speed  = 0.0
        angle  = START_ANGLE

        last_valid_x = pos_x
        last_valid_y = pos_y

        state           = STATE_WAITING
        semaphore_phase = 0
        semaphore_timer = pygame.time.get_ticks()

        lap           = 1
        lap_start_ms  = None
        best_lap_ms   = None
        race_start_ms = None

        paso_mitad = False

        grass_entry_time     = None
        ultimo_cruce_meta = 0

        # Reiniciar rivales
        for i, rival in enumerate(rivales):
            wp_idx = (i * 4) % len(WAYPOINTS)
            rival.pos_x           = float(WAYPOINTS[wp_idx][0])
            rival.pos_y           = float(WAYPOINTS[wp_idx][1])
            rival.angulo          = 180.0
            rival.target_waypoint = wp_idx
            rival.paso_mitad      = False
            rival.vueltas         = 0
            rival.ultimo_cruce_meta = 0

    # Variables declaradas antes de reset_game para que nonlocal funcione
    pos_x = pos_y = speed = angle = 0.0
    last_valid_x = last_valid_y = 0.0
    state = semaphore_phase = semaphore_timer = None
    lap = lap_start_ms = best_lap_ms = race_start_ms = None
    paso_mitad = False
    ultimo_cruce_meta = 0
    grass_entry_time = None

    # ── Instanciar rivales ────────────────────────────────────────────────────
    rivales = [
        Rival("Azul",     (  0,   0, 255), velocidad=6.2, wp_start=4),
        Rival("Verde",    (  0, 255,   0), velocidad=5.8, wp_start=8),
        Rival("Amarillo", (255, 255,   0), velocidad=6.8, wp_start=12),
    ]

    reset_game()

    running = True
    while running:
        now = pygame.time.get_ticks()
        clock.tick(60)

        # ── Eventos ──────────────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if event.key == pygame.K_r:
                    reset_game()
                    now = pygame.time.get_ticks()

        # ── Semáforo ──────────────────────────────────────────────────────────
        if state == STATE_WAITING:
            if now - semaphore_timer >= LIGHT_DURATION:
                semaphore_phase += 1
                semaphore_timer  = now
                if semaphore_phase >= len(LIGHTS_SEQ):
                    state         = STATE_RACING
                    lap_start_ms  = now
                    race_start_ms = now

        # ── Controles ─────────────────────────────────────────────────────────
        off = False
        if state == STATE_RACING:
            keys = pygame.key.get_pressed()
            if keys[pygame.K_UP]:
                speed = min(speed + ACCEL, MAX_SPEED)
            if keys[pygame.K_DOWN]:
                speed = max(speed - BRAKE, -MAX_SPEED * 0.35)
            if abs(speed) > 0.3:
                turn = 0
                if keys[pygame.K_LEFT]:
                    turn = 1
                if keys[pygame.K_RIGHT]:
                    turn = -1
                effective = STEER_SPEED * max(0.4, 1.0 - 0.04 * abs(speed))
                angle += turn * effective

            # ── Física ───────────────────────────────────────────────────────
            rad    = math.radians(angle)
            pos_x += speed * math.cos(rad)
            pos_y -= speed * math.sin(rad)

            # ── Detección pixel-perfect (sin modificar) ───────────────────────
            img_x  = int(pos_x)
            img_y  = int(pos_y)
            on_map = (0 <= img_x < WORLD_SIZE and 0 <= img_y < WORLD_SIZE)

            if on_map:
                on_track = track_mask.get_at((img_x, img_y)) != 0
            else:
                on_track = False

            off = not on_track

            # ── Fricción y límite de velocidad ────────────────────────────────
            speed *= FRICTION_ON if on_track else FRICTION_OFF
            if off:
                speed = max(min(speed, MAX_SPEED_OFF), -MAX_SPEED_OFF * 0.5)

            # ── Sistema de rescate ("la manita") ──────────────────────────────
            if on_track:
                # Actualizar última posición válida solo en asfalto
                last_valid_x = pos_x
                last_valid_y = pos_y
                grass_entry_time = None          # resetear temporizador de pasto
            else:
                # Iniciar temporizador si acaba de salir
                if grass_entry_time is None:
                    grass_entry_time = now

                # Rescate por tiempo (> 3 s en pasto) o por salir del mapa
                tiempo_en_pasto = now - grass_entry_time
                if tiempo_en_pasto >= GRASS_RESCUE_MS or not on_map:
                    pos_x  = last_valid_x
                    pos_y  = last_valid_y
                    speed  = 0.0
                    angle  = START_ANGLE
                    grass_entry_time = None
                    off    = False

            # ── Checkpoints y vueltas (antifraude + debounce 3 s) ────────────
            car_pt = pygame.Rect(int(pos_x) - 5, int(pos_y) - 5, 10, 10)

            if car_pt.colliderect(cp_mitad_rect):
                paso_mitad = True

            if (paso_mitad
                    and car_pt.colliderect(finish_rect_world)
                    and (now - ultimo_cruce_meta) > 3000):
                lap_time = now - lap_start_ms
                if best_lap_ms is None or lap_time < best_lap_ms:
                    best_lap_ms = lap_time
                paso_mitad           = False
                ultimo_cruce_meta = now
                lap_start_ms         = now
                if lap >= TOTAL_LAPS:
                    state = STATE_FINISHED
                else:
                    lap += 1

            # ── Actualizar rivales ────────────────────────────────────────────
            for rival in rivales:
                rival.update(WAYPOINTS)
                rival.check_checkpoints(cp_mitad_rect, finish_rect_world)

        # ── Cámara (sin modificar) ────────────────────────────────────────────
        ox = pos_x - CENTER_X
        oy = pos_y - CENTER_Y

        # ── Render ───────────────────────────────────────────────────────────
        # 1. Fondo de pasto con tiling dinámico (sigue a la cámara)
        if pasto_img is not None:
            start_x = -(ox % ancho_pasto)
            start_y = -(oy % alto_pasto)
            x = int(start_x)
            while x < SCREEN_W:
                y = int(start_y)
                while y < SCREEN_H:
                    screen.blit(pasto_img, (x, y))
                    y += alto_pasto
                x += ancho_pasto
        else:
            screen.fill(BG_GRASS)

        # 2. Pista COTA
        screen.blit(track_image, (-ox, -oy))

        # 2b. Flechas de dirección antihoraria (sobre el asfalto)
        screen.blit(arrows_surf, (-ox, -oy))

        # Línea de meta anclada a las coordenadas del asfalto
        screen.blit(finish_surf,
                    (finish_rect_world.x - int(ox),
                     finish_rect_world.y - int(oy)))

        # 3. Auto (sprite rotado o fallback por código)
        if img_auto is not None:
            auto_rotado = pygame.transform.rotate(img_auto, angle)
            rect_rotado = auto_rotado.get_rect(center=(CENTER_X, CENTER_Y))
            screen.blit(auto_rotado, rect_rotado.topleft)
            if off:
                pygame.draw.circle(screen, (0, 200, 0), (CENTER_X, CENTER_Y), 28, 2)
        else:
            draw_car(screen, car_surf, angle, off)

        # 3b. Rivales
        for rival in rivales:
            rival.draw(screen, ox, oy)

        # 3c. Etiqueta del jugador
        draw_player_label(screen, font_small)

        draw_minimap(screen, minimap_surf,
                     pos_x / WORLD_SIZE, pos_y / WORLD_SIZE, font_s,
                     rivales)

        # Calcular tabla de posiciones
        jugador_vueltas = lap - 1   # vueltas completadas (lap empieza en 1)
        # Estimar waypoint del jugador: el más cercano ya superado
        jugador_wp = min(
            range(len(WAYPOINTS)),
            key=lambda i: math.hypot(pos_x - WAYPOINTS[i][0],
                                     pos_y - WAYPOINTS[i][1])
        )
        posiciones = calcular_posiciones(jugador_vueltas, jugador_wp, rivales)

        lap_time_ms = (now - lap_start_ms) if lap_start_ms else 0
        draw_hud(screen, font_hud, font_small,
                 state, lap, TOTAL_LAPS,
                 lap_time_ms, best_lap_ms,
                 abs(speed) * KMH_FACTOR, off,
                 posiciones)

        if state == STATE_WAITING:
            draw_semaphore(screen, font_big,
                           semaphore_phase, now - semaphore_timer)

        if state == STATE_FINISHED:
            draw_finish_screen(screen, font_big, font_med,
                               best_lap_ms, now - race_start_ms)

        # ── Telemetría circular (esquina inferior derecha, sobre el minimapa) ─
        acelerando = (state == STATE_RACING and
                      pygame.key.get_pressed()[pygame.K_UP])
        frenando   = (state == STATE_RACING and
                      pygame.key.get_pressed()[pygame.K_DOWN])
        draw_telemetria_f1(screen, telem_fonts,
                           TELEM_CX, TELEM_CY,
                           abs(speed) * KMH_FACTOR,
                           MAX_SPEED * KMH_FACTOR,
                           acelerando, frenando)

        # ── Cámara a bordo PiP (esquina inferior izquierda) ───────────────────
        if state == STATE_RACING:
            keys_now = pygame.key.get_pressed()
            steering = 0
            if keys_now[pygame.K_LEFT]:
                steering = -1
            elif keys_now[pygame.K_RIGHT]:
                steering = 1
        else:
            steering = 0

        draw_pip_camera(screen, pip_surf,
                        abs(speed) * KMH_FACTOR,
                        MAX_SPEED * KMH_FACTOR,
                        steering, PIP_X, PIP_Y)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
