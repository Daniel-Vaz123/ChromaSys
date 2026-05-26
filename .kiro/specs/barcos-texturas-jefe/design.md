# Documento de Diseño: barcos-texturas-jefe

## Visión General

Expansión del arcade top-down *Ronin Waves* (`juego_barcos.py`) para añadir texturas PNG a todos los sprites y un jefe final activado al expirar el temporizador de 60 s cuando el jugador no alcanzó la meta de cajas. Las físicas de movimiento, colisiones, disparo y el temporizador permanecen **intactos**; únicamente se "viste" el juego y se agrega la fase de combate final.

El cambio estructural principal es reemplazar los dos booleanos `game_over / victory` por una cadena de estado `gameState` con cuatro valores posibles: `"PLAYING"`, `"FIGHT_BOSS"`, `"GAME_OVER"` y `"VICTORY"`.

---

## HIGH-LEVEL DESIGN

### Diagrama de Estados del Juego

```mermaid
stateDiagram-v2
    [*] --> PLAYING : reset() / inicio

    PLAYING --> VICTORY   : score >= BOXES_GOAL\n(en cualquier momento)
    PLAYING --> FIGHT_BOSS: time_left == 0\nAND score < BOXES_GOAL
    PLAYING --> GAME_OVER : player.lives <= 0

    FIGHT_BOSS --> VICTORY  : boss.vida <= 0
    FIGHT_BOSS --> GAME_OVER: player.lives <= 0

    VICTORY  --> PLAYING : tecla R (reset)
    GAME_OVER --> PLAYING: tecla R (reset)
```

> **Nota de compatibilidad**: `gs.game_over` y `gs.victory` se mantienen como propiedades calculadas (`@property`) para no romper el bucle principal existente.

---

### Diagrama de Componentes

```mermaid
graph TD
    subgraph Carga["Módulo de Assets (asset_loader)"]
        AL[load_assets] --> |dict de superficies| ASSETS[(assets{})]
        AL --> |fallback| DRAW[pygame.draw primitivas]
    end

    subgraph Entidades
        P[Player]
        E[Enemy]
        B[Box]
        BS[Boss]
        BU[Bullet / BulletEnemy]
    end

    subgraph Renderizado
        SEA[draw_sea_tiled]
        DOCKS[draw_docks]
        HUD[draw_hud]
        BOSS_HUD[draw_boss_hud]
        END[draw_end_screen]
    end

    subgraph Estado
        GS[GameState]
    end

    ASSETS --> P
    ASSETS --> E
    ASSETS --> B
    ASSETS --> BS
    ASSETS --> SEA

    GS --> P
    GS --> E
    GS --> B
    GS --> BS
    GS --> BU

    GS --> SEA
    GS --> DOCKS
    GS --> HUD
    GS --> BOSS_HUD
    GS --> END
```

---

### Flujo de Carga de Assets

```mermaid
sequenceDiagram
    participant M  as main()
    participant AL as load_assets()
    participant FS as Sistema de Archivos
    participant GS as GameState

    M->>AL: load_assets()
    loop Para cada (clave, archivo, tamaño)
        AL->>FS: pygame.image.load(archivo)
        alt Archivo existe
            FS-->>AL: Surface cruda
            AL->>AL: convert() / convert_alpha()
            AL->>AL: pygame.transform.scale(surface, tamaño)
        else FileNotFoundError / pygame.error
            AL->>AL: assets[clave] = None  (fallback)
        end
    end
    AL-->>M: dict assets
    M->>GS: GameState(assets)
```

---

### Diagrama de Secuencia — Fase FIGHT_BOSS

```mermaid
sequenceDiagram
    participant BL as Bucle Principal
    participant GS as GameState
    participant BS as Boss
    participant P  as Player

    BL->>GS: update(now, keys)
    GS->>GS: time_left(now) == 0 AND score < BOXES_GOAL
    GS->>GS: gameState = "FIGHT_BOSS"
    GS->>GS: enemies.clear()
    GS->>BS: Boss() — spawn en (SCREEN_W//2, 100)

    loop Cada frame en FIGHT_BOSS
        BL->>GS: update(now, keys)
        GS->>BS: boss.update(now)
        BS->>BS: mover horizontal + rebotar
        BS->>BS: disparar cada 1500 ms → 3 BulletEnemy
        GS->>GS: colisión bala_jugador ↔ boss → boss.vida -= 10
        GS->>GS: colisión bala_boss ↔ jugador → player.hit(now)
        alt boss.vida <= 0
            GS->>GS: gameState = "VICTORY"
        else player.lives <= 0
            GS->>GS: gameState = "GAME_OVER"
        end
    end
```

---

## LOW-LEVEL DESIGN

### Sistema de Fallback de Assets

#### Constantes de configuración de assets

```python
# Tabla de assets: (clave, archivo, (ancho, alto), usar_alpha)
ASSET_TABLE = [
    ("agua",    "aguas.png",   (64, 64),    False),  # tile seamless
    ("jugador", "jugador.png", (60, 60),    True),
    ("enemigo", "enemi.png",   (40, 40),    True),
    ("cofre",   "cofre.png",   (30, 30),    True),
    ("boss",    "boos.png",    (200, 150),  True),
]
```

#### Función `load_assets()`

```python
def load_assets() -> dict[str, pygame.Surface | None]:
    """
    Carga y escala todos los assets del juego.

    Precondiciones:
        - pygame.display ya fue inicializado (necesario para convert/convert_alpha)

    Postcondiciones:
        - Retorna dict con exactamente len(ASSET_TABLE) claves
        - assets[clave] es pygame.Surface escalada si el archivo existe
        - assets[clave] es None si el archivo falta o falla la carga
        - Nunca lanza excepción; errores se registran en stderr

    Loop invariant (for loop interno):
        - Todas las claves procesadas hasta el momento están en assets
    """
    assets: dict = {}
    for key, filename, size, alpha in ASSET_TABLE:
        try:
            raw = pygame.image.load(filename)
            img = raw.convert_alpha() if alpha else raw.convert()
            assets[key] = pygame.transform.scale(img, size)
        except (FileNotFoundError, pygame.error) as exc:
            print(f"[assets] fallback para '{key}': {exc}", file=sys.stderr)
            assets[key] = None
    return assets
```

---

### Tiling del Fondo de Agua

#### Función `draw_sea_tiled()`

```python
def draw_sea_tiled(surface: pygame.Surface,
                   agua_img: pygame.Surface | None,
                   now: int) -> None:
    """
    Reemplaza draw_sea() y screen.fill(C_SEA).

    Precondiciones:
        - surface es la pantalla principal (800×600)
        - agua_img es Surface 64×64 o None

    Postcondiciones:
        - Cada píxel de surface queda cubierto por el mosaico o por C_SEA
        - draw_docks() debe llamarse DESPUÉS para quedar encima

    Algoritmo:
        Si agua_img es None → surface.fill(C_SEA) y retornar
        tile_w, tile_h = agua_img.get_size()   # 64, 64
        Para y en range(0, SCREEN_H, tile_h):
            Para x en range(0, SCREEN_W, tile_w):
                surface.blit(agua_img, (x, y))
    """
```

**Precondiciones:**
- `pygame.display` inicializado antes de llamar
- `agua_img` ya escalada a 64×64 (o `None`)

**Postcondiciones:**
- Toda la superficie queda pintada sin huecos
- No modifica `agua_img`

**Loop invariants:**
- Fila exterior: todas las filas `[0, y)` están completamente pintadas
- Columna interior: todas las columnas `[0, x)` de la fila actual están pintadas

---

### Rotación de Sprites

#### Método `Player.draw()` con textura

```python
def draw(self, surface: pygame.Surface, now: int,
         jugador_img: pygame.Surface | None) -> None:
    """
    Precondiciones:
        - jugador_img es Surface 60×60 con canal alpha, o None
        - self.angle en grados (0 = derecha, crece antihorario)

    Postcondiciones:
        - Si jugador_img disponible: blit de imagen rotada centrada en (self.x, self.y)
        - Si jugador_img es None: dibuja triángulo original (fallback)
        - Parpadeo de invulnerabilidad respetado en ambos casos

    Algoritmo de rotación:
        rotated = pygame.transform.rotate(jugador_img, self.angle)
        rect    = rotated.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(rotated, rect)
    """
```

#### Método `Enemy.draw()` con textura

```python
def draw(self, surface: pygame.Surface, now: int,
         target_x: float, target_y: float,
         enemigo_img: pygame.Surface | None) -> None:
    """
    Precondiciones:
        - enemigo_img es Surface 40×40 con canal alpha, o None
        - (target_x, target_y) es la posición actual del jugador

    Postcondiciones:
        - Imagen rotada apuntando hacia el jugador, centrada en (self.x, self.y)
        - Si enemigo_img es None: dibuja círculo rojo original (fallback)

    Algoritmo de ángulo hacia objetivo:
        dx = target_x - self.x
        dy = target_y - self.y
        angle = vec_to_angle(dx, dy)   # reutiliza función existente
        rotated = pygame.transform.rotate(enemigo_img, angle)
        rect    = rotated.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(rotated, rect)
    """
```

#### Método `Box.draw()` con textura y pulso

```python
def draw(self, surface: pygame.Surface, now: int,
         cofre_img: pygame.Surface | None) -> None:
    """
    Precondiciones:
        - cofre_img es Surface 30×30 con canal alpha, o None
        - now es timestamp en ms

    Postcondiciones:
        - Si cofre_img disponible: imagen escalada con pulso senoidal, centrada en (self.x, self.y)
        - Si cofre_img es None: dibuja cuadrado dorado original (fallback)

    Algoritmo de pulso:
        pulse  = int(3 * math.sin(now / 300.0))   # ±3 px
        size   = BOX_SIZE + pulse                  # 22 ± 3
        scaled = pygame.transform.scale(cofre_img, (size, size))
        rect   = scaled.get_rect(center=(self.x, self.y))
        surface.blit(scaled, rect)
    """
```

---

### Clase Boss

```python
class Boss:
    WIDTH  = 200
    HEIGHT = 150
    VIDA_MAX = 100
    SPEED    = 2.5          # px/frame horizontal
    SHOOT_INTERVAL_MS = 1500

    def __init__(self, boss_img: pygame.Surface | None):
        self.x    = SCREEN_W // 2   # 400
        self.y    = 100
        self.vida = self.VIDA_MAX
        self.vx   = self.SPEED      # velocidad horizontal (positivo = derecha)
        self.boss_img = boss_img
        self.last_shot_ms = 0

    def update(self, now: int) -> list["Bullet"]:
        """
        Actualiza posición y genera balas.

        Precondiciones:
            - now >= 0 (timestamp pygame en ms)
            - self.vida > 0

        Postcondiciones:
            - self.x actualizado con rebote en bordes [WIDTH//2, SCREEN_W - WIDTH//2]
            - Retorna lista de 0 o 3 Bullet (BulletEnemy) si toca disparar
            - self.last_shot_ms actualizado si se disparó

        Algoritmo de movimiento:
            self.x += self.vx
            mitad = self.WIDTH // 2
            IF self.x <= mitad OR self.x >= SCREEN_W - mitad:
                self.vx = -self.vx
                self.x  = clamp(self.x, mitad, SCREEN_W - mitad)

        Algoritmo de disparo (spread de 3 balas):
            IF now - self.last_shot_ms >= SHOOT_INTERVAL_MS:
                self.last_shot_ms = now
                balas = []
                PARA offset EN [-15, 0, 15]:
                    angulo = 270 + offset   # 270° = abajo
                    dx, dy = angle_to_vec(angulo)
                    balas.append(Bullet(self.x, self.y + HEIGHT//2, dx, dy,
                                        color=C_BOSS_BULLET))
                RETORNAR balas
            RETORNAR []
        """

    def recibir_impacto(self) -> None:
        """
        Precondiciones:  self.vida > 0
        Postcondiciones: self.vida -= 10; self.vida >= 0
        """
        self.vida = max(0, self.vida - 10)

    @property
    def muerto(self) -> bool:
        """Retorna True si self.vida <= 0."""
        return self.vida <= 0

    def collides_bullet(self, bx: float, by: float) -> bool:
        """
        Precondiciones:  (bx, by) es posición de una bala del jugador
        Postcondiciones: True si la bala está dentro del rectángulo del boss
        """
        half_w = self.WIDTH  // 2
        half_h = self.HEIGHT // 2
        return (self.x - half_w <= bx <= self.x + half_w and
                self.y - half_h <= by <= self.y + half_h)

    def draw(self, surface: pygame.Surface) -> None:
        """
        Precondiciones:  surface es la pantalla principal
        Postcondiciones:
            - Si boss_img disponible: blit centrado en (self.x, self.y)
            - Si boss_img es None: rectángulo rojo oscuro con borde neón como fallback
        """
```

---

### HUD del Jefe

#### Función `draw_boss_hud()`

```python
def draw_boss_hud(surface: pygame.Surface,
                  font_big: pygame.font.Font,
                  font_med: pygame.font.Font,
                  boss: Boss) -> None:
    """
    Reemplaza el temporizador en la barra superior cuando gameState == "FIGHT_BOSS".

    Precondiciones:
        - boss.vida en [0, boss.VIDA_MAX]
        - Barra superior (38 px) ya dibujada por draw_hud()

    Postcondiciones:
        - Texto "COMBATE JEFE" centrado en barra superior (reemplaza timer)
        - Barra de vida del boss dibujada debajo de la barra superior:
            · Fondo gris  200×16 centrado en SCREEN_W//2, y=44
            · Relleno rojo proporcional a boss.vida / boss.VIDA_MAX
            · Borde neón cian 2 px
            · Texto "JEFE" en dorado encima (y=30)

    Algoritmo de barra de vida:
        bar_w   = 200
        bar_h   = 16
        bar_x   = SCREEN_W // 2 - bar_w // 2   # 300
        bar_y   = 44
        fill_w  = int(bar_w * boss.vida / boss.VIDA_MAX)

        pygame.draw.rect(surface, C_GRAY,  (bar_x, bar_y, bar_w, bar_h))
        pygame.draw.rect(surface, C_RED,   (bar_x, bar_y, fill_w, bar_h))
        pygame.draw.rect(surface, C_CYAN,  (bar_x, bar_y, bar_w, bar_h), 2)
        surface.blit(font_med.render("JEFE", True, C_GOLD),
                     (bar_x + bar_w // 2 - 20, bar_y - 18))
    """
```

---

### Integración en `GameState`

#### Cambios en `GameState.reset()`

```python
def reset(self) -> None:
    # ... campos existentes sin cambios ...
    self.gameState = "PLAYING"   # reemplaza game_over y victory booleanos
    self.boss: Boss | None = None
    self.boss_bullets: list[Bullet] = []

# Propiedades de compatibilidad (no rompen el bucle principal)
@property
def game_over(self) -> bool:
    return self.gameState == "GAME_OVER"

@property
def victory(self) -> bool:
    return self.gameState == "VICTORY"
```

#### Lógica de transición en `GameState.update()`

```python
# Dentro de update(now, keys):

IF self.gameState == "PLAYING":
    tl = self.time_left(now)
    IF tl == 0:
        IF self.score >= BOXES_GOAL:
            self.gameState = "VICTORY"
        ELSE:
            self.gameState = "FIGHT_BOSS"
            self.enemies.clear()
            self.boss = Boss(self.assets.get("boss"))
        RETORNAR

ELSE IF self.gameState == "FIGHT_BOSS":
    # Temporizador detenido (no llamar time_left)
    self._update_boss_phase(now, keys)
```

#### Método `_update_boss_phase()`

```python
def _update_boss_phase(self, now: int, keys) -> None:
    """
    Precondiciones:
        - self.gameState == "FIGHT_BOSS"
        - self.boss no es None

    Postcondiciones:
        - boss actualizado (posición + disparo)
        - balas del boss actualizadas y filtradas
        - colisiones bala_jugador ↔ boss procesadas
        - colisiones bala_boss ↔ jugador procesadas
        - gameState cambia a "VICTORY" si boss.muerto
        - gameState cambia a "GAME_OVER" si player.lives <= 0

    Algoritmo:
        1. Mover jugador (handle_input — sin cambios)
        2. Actualizar balas del jugador (bullets)
        3. nuevas_balas_boss = self.boss.update(now)
           self.boss_bullets.extend(nuevas_balas_boss)
        4. Actualizar y filtrar boss_bullets (misma lógica que bullets)
        5. Colisión bala_jugador ↔ boss:
               PARA b EN self.bullets:
                   SI self.boss.collides_bullet(b.x, b.y):
                       self.boss.recibir_impacto()
                       eliminar b
               SI self.boss.muerto:
                   self.gameState = "VICTORY"; RETORNAR
        6. Colisión bala_boss ↔ jugador:
               PARA b EN self.boss_bullets:
                   SI distancia(b, jugador) < BULLET_RADIUS + Player.SIZE * 0.7:
                       self.player.hit(now)
                       eliminar b
               SI self.player.lives <= 0:
                   self.gameState = "GAME_OVER"; RETORNAR
        7. Colisión boss (cuerpo) ↔ jugador:
               SI self.boss.collides_bullet(self.player.x, self.player.y):
                   self.player.hit(now)
               SI self.player.lives <= 0:
                   self.gameState = "GAME_OVER"
    """
```

---

### Constantes Nuevas

```python
# Colores adicionales
C_GRAY        = (100, 100, 100)
C_BOSS_BULLET = (255,  80,   0)   # naranja-rojo para balas del jefe

# Parámetros del jefe
BOSS_VIDA_MAX      = 100
BOSS_SPEED         = 2.5
BOSS_SHOOT_MS      = 1500
BOSS_BULLET_ANGLES = [-15, 0, 15]   # offsets desde 270° (abajo)
```

---

## Consideraciones de Rendimiento

- `pygame.transform.rotate()` crea una nueva superficie cada frame; para el jugador y el jefe (superficies grandes) se puede cachear el último ángulo y solo rotar cuando cambia. Para los enemigos (hasta 12) el costo es aceptable a 60 FPS.
- El tiling de agua con tiles 64×64 requiere ≈ 120 blits por frame (800/64 × 600/64 ≈ 13×10). Es negligible comparado con el resto del render.
- `pygame.transform.scale()` en `Box.draw()` se llama cada frame con tamaño variable; dado que solo hay una caja activa, el impacto es mínimo.

## Consideraciones de Seguridad / Robustez

- Toda carga de imagen está envuelta en `try/except (FileNotFoundError, pygame.error)` para garantizar que el juego arranca aunque falten assets.
- El fallback reproduce exactamente el comportamiento visual original (`pygame.draw`), por lo que el juego es completamente jugable sin ningún PNG.
- Las balas del jefe reutilizan la clase `Bullet` existente con un parámetro de color opcional, evitando duplicación de lógica de colisión y ciclo de vida.

## Dependencias

- Python ≥ 3.10 (para `X | None` en anotaciones de tipo)
- pygame ≥ 2.0
- Archivos PNG opcionales: `aguas.png`, `jugador.png`, `enemi.png`, `cofre.png`, `boos.png`
