"""
juego_barcos.py  –  Ronin Waves
Arcade top-down de barcos. Texturas PNG con fallback a pygame.draw.
Fase final: combate contra el jefe al expirar el temporizador.

Controles:
  Flechas   → mover la lancha
  ESPACIO   → disparar en la dirección actual
  R         → reiniciar (desde pantalla de fin)
  ESC       → salir
"""

import pygame
import math
import sys
import random

# ---------------------------------------------------------------------------
# Constantes globales
# ---------------------------------------------------------------------------
SCREEN_W, SCREEN_H = 800, 600
FPS          = 60
GAME_TIME_S  = 60
BOXES_GOAL   = 15
PLAYER_LIVES = 3

# Colores
C_SEA        = (30,  144, 255)
C_DOCK       = (139,  69,  19)
C_PLAYER     = (240, 240, 240)
C_BULLET     = (255, 230,   0)
C_BOX        = (255, 215,   0)
C_ENEMY      = (255,   0,   0)
C_HUD_BG     = (  0,   0,   0, 160)
C_WHITE      = (255, 255, 255)
C_BLACK      = (  0,   0,   0)
C_GOLD       = (255, 215,   0)
C_GREEN      = ( 50, 220,  80)
C_RED        = (220,  50,  50)
C_CYAN       = (  0, 220, 240)
C_GRAY       = (100, 100, 100)
C_BOSS_BULLET = (255,  80,   0)

# Física del jugador
PLAYER_SPEED   = 4.0
BULLET_SPEED   = 9.0
BULLET_RADIUS  = 5
BULLET_LIFE_MS = 1400

# Enemigos
ENEMY_RADIUS   = 14
ENEMY_SPEED    = 1.6
ENEMY_SPAWN_MS = 2000
MAX_ENEMIES    = 12

# Cajas
BOX_SIZE   = 22
INVULN_MS  = 1200

# Jefe
BOSS_VIDA_MAX   = 100
BOSS_SPEED      = 2.5
BOSS_SHOOT_MS   = 1500
BOSS_W, BOSS_H  = 200, 150

# Muelles
DOCKS = [
    pygame.Rect( 80, 120, 120, 30),
    pygame.Rect(580,  80, 140, 30),
    pygame.Rect(150, 420,  30, 120),
    pygame.Rect(600, 380, 120,  30),
    pygame.Rect(340, 260,  30, 100),
]

# Tabla de assets: (clave, archivo, (w, h), alpha)
ASSET_TABLE = [
    ("agua",    "aguas.png",   (64,  64),   False),
    ("jugador", "jugador.png", (60,  60),   True),
    ("enemigo", "enemi.png",   (40,  40),   True),
    ("cofre",   "cofre.png",   (30,  30),   True),
    ("boss",    "boos.png",    (200, 150),  True),
]


# ---------------------------------------------------------------------------
# Carga de assets con fallback
# ---------------------------------------------------------------------------

def load_assets():
    """Carga y escala todos los PNGs. Retorna dict; None si falta el archivo."""
    assets = {}
    for key, filename, size, alpha in ASSET_TABLE:
        try:
            raw = pygame.image.load(filename)
            img = raw.convert_alpha() if alpha else raw.convert()
            assets[key] = pygame.transform.scale(img, size)
        except (FileNotFoundError, pygame.error) as exc:
            print(f"[assets] fallback para '{key}': {exc}", file=sys.stderr)
            assets[key] = None
    return assets


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def angle_to_vec(deg):
    r = math.radians(deg)
    return math.cos(r), -math.sin(r)


def vec_to_angle(dx, dy):
    return math.degrees(math.atan2(-dy, dx))


def clamp(val, lo, hi):
    return max(lo, min(hi, val))


def random_box_pos(exclude_rects):
    margin = 40
    for _ in range(200):
        x = random.randint(margin, SCREEN_W - margin)
        y = random.randint(margin + 40, SCREEN_H - margin)
        r = pygame.Rect(x - BOX_SIZE // 2, y - BOX_SIZE // 2, BOX_SIZE, BOX_SIZE)
        if not any(r.colliderect(d) for d in exclude_rects):
            return x, y
    return SCREEN_W // 2, SCREEN_H // 2


def spawn_enemy_pos():
    side = random.randint(0, 3)
    if side == 0: return random.randint(0, SCREEN_W), -ENEMY_RADIUS
    if side == 1: return random.randint(0, SCREEN_W), SCREEN_H + ENEMY_RADIUS
    if side == 2: return -ENEMY_RADIUS, random.randint(0, SCREEN_H)
    return SCREEN_W + ENEMY_RADIUS, random.randint(0, SCREEN_H)


# ---------------------------------------------------------------------------
# Clases de entidades
# ---------------------------------------------------------------------------

class Player:
    SIZE = 18

    def __init__(self):
        self.x     = SCREEN_W // 2
        self.y     = SCREEN_H // 2
        self.angle = 0.0
        self.lives = PLAYER_LIVES
        self.invuln_until = 0

    def rect(self):
        s = self.SIZE
        return pygame.Rect(self.x - s, self.y - s, s * 2, s * 2)

    def handle_input(self, keys):
        dx = dy = 0
        if keys[pygame.K_RIGHT]: dx += 1
        if keys[pygame.K_LEFT]:  dx -= 1
        if keys[pygame.K_DOWN]:  dy += 1
        if keys[pygame.K_UP]:    dy -= 1
        if dx != 0 or dy != 0:
            self.angle = vec_to_angle(dx, dy)
            length = math.hypot(dx, dy)
            nx, ny = dx / length, dy / length
            new_x = clamp(self.x + nx * PLAYER_SPEED, self.SIZE, SCREEN_W - self.SIZE)
            new_y = clamp(self.y + ny * PLAYER_SPEED, self.SIZE + 40, SCREEN_H - self.SIZE)
            test_rect = pygame.Rect(new_x - self.SIZE, new_y - self.SIZE,
                                    self.SIZE * 2, self.SIZE * 2)
            if not any(test_rect.colliderect(d) for d in DOCKS):
                self.x, self.y = new_x, new_y

    def shoot(self):
        dx, dy = angle_to_vec(self.angle)
        return Bullet(self.x + dx * (self.SIZE + 4),
                      self.y + dy * (self.SIZE + 4),
                      dx, dy)

    def hit(self, now):
        if now >= self.invuln_until:
            self.lives -= 1
            self.invuln_until = now + INVULN_MS

    def draw(self, surface, now, jugador_img=None):
        # Parpadeo durante invulnerabilidad
        if now < self.invuln_until and (now // 80) % 2 == 0:
            return
        if jugador_img is not None:
            rotated = pygame.transform.rotate(jugador_img, self.angle)
            rect = rotated.get_rect(center=(int(self.x), int(self.y)))
            surface.blit(rotated, rect)
        else:
            # Fallback: triángulo original
            def pt(dist, ang_offset):
                a = math.radians(self.angle + ang_offset)
                return (self.x + dist * math.cos(a),
                        self.y - dist * math.sin(a))
            tip   = pt(self.SIZE,       0)
            left  = pt(self.SIZE * 0.7, 140)
            right = pt(self.SIZE * 0.7, -140)
            back  = pt(self.SIZE * 0.4, 180)
            pygame.draw.polygon(surface, C_PLAYER, [tip, left, back, right])
            pygame.draw.polygon(surface, C_CYAN,   [tip, left, back, right], 2)
            cx = int(self.x + math.cos(math.radians(self.angle)) * self.SIZE * 0.25)
            cy = int(self.y - math.sin(math.radians(self.angle)) * self.SIZE * 0.25)
            pygame.draw.circle(surface, C_CYAN, (cx, cy), 5)
        # Vidas como puntos rojos
        for i in range(self.lives):
            lx = int(self.x - 10 + i * 12)
            ly = int(self.y + self.SIZE + 8)
            pygame.draw.circle(surface, C_RED, (lx, ly), 5)
            pygame.draw.circle(surface, C_WHITE, (lx, ly), 5, 1)


class Bullet:
    def __init__(self, x, y, dx, dy, color=None):
        self.x    = float(x)
        self.y    = float(y)
        self.dx   = dx
        self.dy   = dy
        self.born = pygame.time.get_ticks()
        self.color = color if color is not None else C_BULLET

    def update(self):
        self.x += self.dx * BULLET_SPEED
        self.y += self.dy * BULLET_SPEED

    def alive(self, now):
        if now - self.born > BULLET_LIFE_MS:
            return False
        if not (0 <= self.x <= SCREEN_W and 0 <= self.y <= SCREEN_H):
            return False
        br = pygame.Rect(self.x - BULLET_RADIUS, self.y - BULLET_RADIUS,
                         BULLET_RADIUS * 2, BULLET_RADIUS * 2)
        if any(br.colliderect(d) for d in DOCKS):
            return False
        return True

    def draw(self, surface):
        pygame.draw.circle(surface, self.color,
                           (int(self.x), int(self.y)), BULLET_RADIUS)
        pygame.draw.circle(surface, C_WHITE,
                           (int(self.x), int(self.y)), BULLET_RADIUS - 2)


class Box:
    def __init__(self):
        self.x, self.y = random_box_pos(DOCKS)
        self._build_rect()

    def _build_rect(self):
        h = BOX_SIZE
        self.rect = pygame.Rect(self.x - h // 2, self.y - h // 2, h, h)

    def respawn(self):
        self.x, self.y = random_box_pos(DOCKS)
        self._build_rect()

    def draw(self, surface, now, cofre_img=None):
        pulse = int(3 * math.sin(now / 300.0))
        if cofre_img is not None:
            size = BOX_SIZE + pulse
            size = max(10, size)
            scaled = pygame.transform.scale(cofre_img, (size, size))
            rect = scaled.get_rect(center=(self.x, self.y))
            surface.blit(scaled, rect)
        else:
            h = BOX_SIZE + pulse
            r = pygame.Rect(self.x - h // 2, self.y - h // 2, h, h)
            pygame.draw.rect(surface, C_BOX, r, border_radius=3)
            pygame.draw.rect(surface, C_WHITE, r, 2, border_radius=3)
            pygame.draw.line(surface, C_WHITE,
                             (self.x - h // 4, self.y), (self.x + h // 4, self.y), 2)
            pygame.draw.line(surface, C_WHITE,
                             (self.x, self.y - h // 4), (self.x, self.y + h // 4), 2)


class Enemy:
    def __init__(self):
        self.x, self.y = spawn_enemy_pos()
        self.hp = 1

    def update(self, target_x, target_y):
        dx = target_x - self.x
        dy = target_y - self.y
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.x += (dx / dist) * ENEMY_SPEED
            self.y += (dy / dist) * ENEMY_SPEED

    def collides_point(self, px, py, radius):
        return math.hypot(self.x - px, self.y - py) < ENEMY_RADIUS + radius

    def draw(self, surface, now, target_x=0, target_y=0, enemigo_img=None):
        if enemigo_img is not None:
            dx = target_x - self.x
            dy = target_y - self.y
            angle = vec_to_angle(dx, dy) if (dx != 0 or dy != 0) else 0
            rotated = pygame.transform.rotate(enemigo_img, angle)
            rect = rotated.get_rect(center=(int(self.x), int(self.y)))
            surface.blit(rotated, rect)
        else:
            pygame.draw.circle(surface, C_ENEMY, (int(self.x), int(self.y)), ENEMY_RADIUS)
            pygame.draw.circle(surface, (140, 0, 0), (int(self.x), int(self.y)), ENEMY_RADIUS, 2)
            pygame.draw.circle(surface, C_WHITE, (int(self.x), int(self.y)), 5)
            pygame.draw.circle(surface, C_BLACK, (int(self.x), int(self.y)), 3)


class Boss:
    """Jefe final: se mueve horizontalmente y dispara patrones de 3 balas."""

    def __init__(self, boss_img=None):
        self.x    = SCREEN_W // 2
        self.y    = 100
        self.vida = BOSS_VIDA_MAX
        self.vx   = BOSS_SPEED
        self.boss_img    = boss_img
        self.last_shot_ms = 0

    def update(self, now):
        """Mueve el jefe y retorna lista de balas nuevas."""
        self.x += self.vx
        mitad = BOSS_W // 2
        if self.x <= mitad or self.x >= SCREEN_W - mitad:
            self.vx = -self.vx
            self.x  = clamp(self.x, mitad, SCREEN_W - mitad)

        nuevas = []
        if now - self.last_shot_ms >= BOSS_SHOOT_MS:
            self.last_shot_ms = now
            for offset in [-15, 0, 15]:
                ang = 270 + offset
                dx, dy = angle_to_vec(ang)
                nuevas.append(Bullet(self.x, self.y + BOSS_H // 2,
                                     dx, dy, color=C_BOSS_BULLET))
        return nuevas

    def recibir_impacto(self):
        self.vida = max(0, self.vida - 10)

    @property
    def muerto(self):
        return self.vida <= 0

    def collides_bullet(self, bx, by):
        hw = BOSS_W // 2
        hh = BOSS_H // 2
        return (self.x - hw <= bx <= self.x + hw and
                self.y - hh <= by <= self.y + hh)

    def draw(self, surface):
        if self.boss_img is not None:
            rect = self.boss_img.get_rect(center=(int(self.x), int(self.y)))
            surface.blit(self.boss_img, rect)
        else:
            # Fallback: rectángulo rojo oscuro con borde neón
            hw, hh = BOSS_W // 2, BOSS_H // 2
            r = pygame.Rect(self.x - hw, self.y - hh, BOSS_W, BOSS_H)
            pygame.draw.rect(surface, (160, 0, 0), r, border_radius=8)
            pygame.draw.rect(surface, C_CYAN, r, 3, border_radius=8)
            # Ojo central
            pygame.draw.circle(surface, C_RED, (int(self.x), int(self.y)), 30)
            pygame.draw.circle(surface, C_BLACK, (int(self.x), int(self.y)), 18)
            pygame.draw.circle(surface, C_CYAN, (int(self.x), int(self.y)), 8)


# ---------------------------------------------------------------------------
# Renderizado del entorno
# ---------------------------------------------------------------------------

def draw_sea_tiled(surface, agua_img):
    """Fondo de agua con mosaico seamless. Fallback a color sólido."""
    if agua_img is None:
        surface.fill(C_SEA)
        return
    tw, th = agua_img.get_size()
    for y in range(0, SCREEN_H, th):
        for x in range(0, SCREEN_W, tw):
            surface.blit(agua_img, (x, y))


def draw_docks(surface):
    """Muelles marrones con detalle de tablones."""
    for dock in DOCKS:
        pygame.draw.rect(surface, C_DOCK, dock, border_radius=4)
        plank_color = (100, 50, 10)
        if dock.width > dock.height:
            for px in range(dock.x + 15, dock.right, 20):
                pygame.draw.line(surface, plank_color,
                                 (px, dock.y + 2), (px, dock.bottom - 2), 1)
        else:
            for py in range(dock.y + 15, dock.bottom, 20):
                pygame.draw.line(surface, plank_color,
                                 (dock.x + 2, py), (dock.right - 2, py), 1)
        pygame.draw.rect(surface, (80, 35, 5), dock, 2, border_radius=4)


# ---------------------------------------------------------------------------
# HUD
# ---------------------------------------------------------------------------

def draw_hud(surface, font_big, font_med, font_small,
             score, time_left_s, lives, fight_boss=False):
    bar = pygame.Surface((SCREEN_W, 38), pygame.SRCALPHA)
    bar.fill((0, 0, 0, 160))
    surface.blit(bar, (0, 0))
    pygame.draw.line(surface, C_CYAN, (0, 38), (SCREEN_W, 38), 1)

    if fight_boss:
        txt = font_big.render("COMBATE JEFE", True, C_RED)
        surface.blit(txt, txt.get_rect(center=(SCREEN_W // 2, 19)))
    else:
        t_color = C_RED if time_left_s <= 10 else C_WHITE
        surface.blit(font_big.render(f"{time_left_s:02d}s", True, t_color),
                     (SCREEN_W // 2 - 28, 4))

    surface.blit(font_med.render(f"Cajas: {score} / {BOXES_GOAL}", True, C_GOLD),
                 (16, 8))

    for i in range(lives):
        lx = SCREEN_W - 30 - i * 26
        ly = 19
        pts = [(lx, ly - 9), (lx - 7, ly + 7), (lx + 7, ly + 7)]
        pygame.draw.polygon(surface, C_WHITE, pts)
        pygame.draw.polygon(surface, C_CYAN, pts, 1)


def draw_boss_hud(surface, font_big, font_med, boss):
    """Barra de vida del jefe debajo de la barra superior."""
    bar_w  = 300
    bar_h  = 18
    bar_x  = SCREEN_W // 2 - bar_w // 2
    bar_y  = 44
    fill_w = int(bar_w * boss.vida / BOSS_VIDA_MAX)

    pygame.draw.rect(surface, C_GRAY, (bar_x, bar_y, bar_w, bar_h))
    if fill_w > 0:
        pygame.draw.rect(surface, C_RED, (bar_x, bar_y, fill_w, bar_h))
    pygame.draw.rect(surface, C_CYAN, (bar_x, bar_y, bar_w, bar_h), 2)

    lbl = font_med.render("JEFE", True, C_GOLD)
    surface.blit(lbl, lbl.get_rect(center=(SCREEN_W // 2, bar_y - 10)))


def draw_end_screen(surface, font_giant, font_med, won, score, elapsed_s):
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 190))
    surface.blit(overlay, (0, 0))

    txt   = "¡VICTORIA!" if won else "GAME OVER"
    color = C_GOLD if won else C_RED
    s = font_giant.render(txt, True, color)
    surface.blit(s, s.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 - 60)))

    surface.blit(font_med.render(f"Cajas recogidas: {score} / {BOXES_GOAL}",
                                 True, C_WHITE),
                 pygame.Rect(0, 0, SCREEN_W, 40).move(0, SCREEN_H // 2))
    surface.blit(font_med.render(f"Tiempo: {elapsed_s}s", True, C_WHITE),
                 pygame.Rect(0, 0, SCREEN_W, 40).move(0, SCREEN_H // 2 + 34))
    hint = font_med.render("R  reiniciar   |   ESC  salir", True, (160, 160, 160))
    surface.blit(hint, hint.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 + 100)))


# ---------------------------------------------------------------------------
# Estado del juego
# ---------------------------------------------------------------------------

class GameState:
    def __init__(self, assets):
        self.assets = assets
        self.reset()

    def reset(self):
        self.player           = Player()
        self.bullets          = []        # balas del jugador
        self.boss_bullets     = []        # balas del jefe
        self.enemies          = []
        self.box              = Box()
        self.boss             = None
        self.score            = 0
        self.start_ticks      = pygame.time.get_ticks()
        self.last_enemy_spawn = self.start_ticks
        self.elapsed_s        = 0
        self.shoot_cooldown   = 0
        self.gameState        = "PLAYING"  # PLAYING | FIGHT_BOSS | GAME_OVER | VICTORY

    # Propiedades de compatibilidad
    @property
    def game_over(self):
        return self.gameState == "GAME_OVER"

    @property
    def victory(self):
        return self.gameState == "VICTORY"

    def time_left(self, now):
        elapsed = (now - self.start_ticks) // 1000
        self.elapsed_s = elapsed
        return max(0, GAME_TIME_S - elapsed)

    # ── Lógica principal ──────────────────────────────────────────────────────

    def update(self, now, keys):
        if self.gameState in ("GAME_OVER", "VICTORY"):
            return

        if self.gameState == "PLAYING":
            self._update_playing(now, keys)
        elif self.gameState == "FIGHT_BOSS":
            self._update_boss_phase(now, keys)

    def _update_playing(self, now, keys):
        tl = self.time_left(now)

        if tl == 0:
            if self.score >= BOXES_GOAL:
                self.gameState = "VICTORY"
            else:
                self.gameState = "FIGHT_BOSS"
                self.enemies.clear()
                self.boss = Boss(self.assets.get("boss"))
            return

        self.player.handle_input(keys)

        for b in self.bullets:
            b.update()
        self.bullets = [b for b in self.bullets if b.alive(now)]

        if (now - self.last_enemy_spawn >= ENEMY_SPAWN_MS
                and len(self.enemies) < MAX_ENEMIES):
            self.enemies.append(Enemy())
            self.last_enemy_spawn = now

        for e in self.enemies:
            e.update(self.player.x, self.player.y)

        # Bala jugador ↔ enemigo
        surviving = []
        for e in self.enemies:
            hit = False
            for b in self.bullets:
                if e.collides_point(b.x, b.y, BULLET_RADIUS):
                    hit = True
                    if b in self.bullets:
                        self.bullets.remove(b)
                    break
            if not hit:
                surviving.append(e)
        self.enemies = surviving

        # Enemigo ↔ jugador
        for e in self.enemies:
            if e.collides_point(self.player.x, self.player.y, Player.SIZE * 0.7):
                self.player.hit(now)
                if self.player.lives <= 0:
                    self.gameState = "GAME_OVER"
                    return

        # Jugador ↔ caja
        if self.player.rect().colliderect(self.box.rect):
            self.score += 1
            if self.score >= BOXES_GOAL:
                self.gameState = "VICTORY"
                return
            self.box.respawn()

    def _update_boss_phase(self, now, keys):
        self.player.handle_input(keys)

        # Balas del jugador
        for b in self.bullets:
            b.update()
        self.bullets = [b for b in self.bullets if b.alive(now)]

        # Jefe: movimiento + disparo
        nuevas = self.boss.update(now)
        self.boss_bullets.extend(nuevas)

        # Balas del jefe
        for b in self.boss_bullets:
            b.update()
        self.boss_bullets = [b for b in self.boss_bullets if b.alive(now)]

        # Bala jugador ↔ jefe
        bullets_restantes = []
        for b in self.bullets:
            if self.boss.collides_bullet(b.x, b.y):
                self.boss.recibir_impacto()
            else:
                bullets_restantes.append(b)
        self.bullets = bullets_restantes

        if self.boss.muerto:
            self.gameState = "VICTORY"
            return

        # Bala jefe ↔ jugador
        boss_bullets_restantes = []
        for b in self.boss_bullets:
            if math.hypot(b.x - self.player.x, b.y - self.player.y) < BULLET_RADIUS + Player.SIZE * 0.7:
                self.player.hit(now)
            else:
                boss_bullets_restantes.append(b)
        self.boss_bullets = boss_bullets_restantes

        if self.player.lives <= 0:
            self.gameState = "GAME_OVER"
            return

        # Cuerpo del jefe ↔ jugador
        if self.boss.collides_bullet(self.player.x, self.player.y):
            self.player.hit(now)
            if self.player.lives <= 0:
                self.gameState = "GAME_OVER"

    # ── Renderizado ───────────────────────────────────────────────────────────

    def draw(self, surface, now, fonts):
        font_giant, font_big, font_med, font_small = fonts

        draw_sea_tiled(surface, self.assets.get("agua"))
        draw_docks(surface)

        self.box.draw(surface, now, self.assets.get("cofre"))

        for e in self.enemies:
            e.draw(surface, now,
                   self.player.x, self.player.y,
                   self.assets.get("enemigo"))

        for b in self.bullets:
            b.draw(surface)

        if self.boss is not None:
            self.boss.draw(surface)
            for b in self.boss_bullets:
                b.draw(surface)

        self.player.draw(surface, now, self.assets.get("jugador"))

        fight_boss = (self.gameState == "FIGHT_BOSS")
        draw_hud(surface, font_big, font_med, font_small,
                 self.score,
                 self.time_left(now) if not fight_boss else 0,
                 self.player.lives,
                 fight_boss=fight_boss)

        if fight_boss and self.boss is not None:
            draw_boss_hud(surface, font_big, font_med, self.boss)

        if self.gameState in ("GAME_OVER", "VICTORY"):
            draw_end_screen(surface, font_giant, font_med,
                            self.gameState == "VICTORY",
                            self.score, self.elapsed_s)


# ---------------------------------------------------------------------------
# Bucle principal
# ---------------------------------------------------------------------------

def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Ronin Waves  –  Arcade Top-Down")
    clock = pygame.time.Clock()

    font_giant = pygame.font.SysFont("consolas", 72, bold=True)
    font_big   = pygame.font.SysFont("consolas", 26, bold=True)
    font_med   = pygame.font.SysFont("consolas", 18, bold=True)
    font_small = pygame.font.SysFont("consolas", 13)
    fonts = (font_giant, font_big, font_med, font_small)

    assets = load_assets()
    gs = GameState(assets)

    running = True
    while running:
        now  = pygame.time.get_ticks()
        keys = pygame.key.get_pressed()
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if event.key == pygame.K_r and gs.gameState in ("GAME_OVER", "VICTORY"):
                    gs.reset()
                if (event.key == pygame.K_SPACE
                        and gs.gameState in ("PLAYING", "FIGHT_BOSS")
                        and now >= gs.shoot_cooldown):
                    gs.bullets.append(gs.player.shoot())
                    gs.shoot_cooldown = now + 220

        gs.update(now, keys)
        gs.draw(screen, now, fonts)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
