# Requirements Document

## Introduction

Buscaminas Cyber-Grid es el cuarto juego de la suite gráfica ChromaSys. Se implementa como un módulo standalone en `juego_buscaminas.py` (ventana Pygame independiente) y se integra como la 4ª tarjeta del panel Arcade en `vista_gui.py`. El juego recrea el clásico Buscaminas con estética cyberpunk/neon-dark: tablero 10×10, 15 minas, distribución segura en el primer clic, algoritmo flood-fill recursivo para revelar zonas vacías, HUD con cronómetro y contador de minas, y condiciones de victoria/derrota claramente definidas.

## Glosario

- **Tablero**: Matriz 10×10 de objetos `Celda` que representa el campo de juego.
- **Celda**: Unidad mínima del tablero con atributos `mina` (bool), `vecinas` (int 0-8) y `estado` (OCULTA | REVELADA | BANDERA).
- **Motor**: Módulo `MotorBuscaminas` que encapsula la lógica del tablero, distribución de minas y flood-fill.
- **HUD**: Cabecera visual de 100 px que muestra el cronómetro y el contador de minas restantes.
- **Flood-Fill**: Algoritmo recursivo que revela automáticamente celdas adyacentes cuando la celda origen tiene `vecinas == 0`.
- **Primer clic seguro**: Garantía de que la celda clickeada en el primer turno y sus 8 vecinas nunca contienen mina.
- **Zona segura**: Conjunto formado por la celda del primer clic y sus hasta 8 vecinas adyacentes.
- **Minas restantes**: Valor calculado como `15 − número de banderas colocadas`.
- **Renderer**: Módulo `RendererBuscaminas` responsable de dibujar el tablero y el HUD en la superficie Pygame.
- **Launcher**: Método `_lanzar_buscaminas()` en `vista_gui.py` que inicia `juego_buscaminas.py` como proceso independiente.
- **ChromaSys**: Suite gráfica principal cuya GUI se define en `vista_gui.py`.

---

## Requisitos

### Requisito 1 — Motor de Tablero

**User Story:** Como jugador, quiero que el tablero se inicialice correctamente con celdas, minas y conteos de vecinas, para que el juego sea jugable y matemáticamente consistente.

#### Criterios de Aceptación

1. THE Motor SHALL representar el tablero como una matriz 10×10 de objetos Celda, donde cada Celda contiene los campos `mina` (bool), `vecinas` (int en el rango 0-8) y `estado` (uno de los valores OCULTA, REVELADA o BANDERA).
2. WHEN el jugador realiza el primer clic, THE Motor SHALL distribuir exactamente 15 minas en posiciones aleatorias del tablero, excluyendo la celda clickeada y sus hasta 8 celdas vecinas adyacentes.
3. WHEN las 15 minas han sido distribuidas, THE Motor SHALL calcular y asignar el valor `vecinas` de cada Celda no-mina como el conteo de minas en las 8 posiciones adyacentes.
4. IF una Celda se encuentra en el borde del tablero, THEN THE Motor SHALL calcular `vecinas` considerando únicamente las posiciones adyacentes que existen dentro de los límites de la matriz 10×10.
5. THE Motor SHALL inicializar todas las Celdas con `estado = OCULTA` al comenzar una nueva partida.
6. WHEN el jugador presiona la tecla R, THE Motor SHALL reiniciar el tablero completo a su estado inicial, con todas las Celdas en estado OCULTA y sin minas distribuidas.

---

### Requisito 2 — Algoritmo Flood-Fill Recursivo

**User Story:** Como jugador, quiero que al revelar una celda vacía se descubran automáticamente las zonas contiguas sin minas, para no tener que hacer clic en cada celda individualmente.

#### Criterios de Aceptación

1. WHEN el jugador revela una Celda con `vecinas == 0` y `estado == OCULTA`, THE Motor SHALL cambiar su estado a REVELADA y propagar la revelación recursivamente a las 8 celdas adyacentes.
2. WHEN el flood-fill alcanza una Celda con `vecinas > 0` y `estado == OCULTA`, THE Motor SHALL cambiar su estado a REVELADA pero NO propagar la recursión desde esa celda.
3. WHEN el flood-fill alcanza una Celda con `estado == REVELADA`, THE Motor SHALL detener la recursión en esa dirección sin modificar la celda.
4. WHEN el flood-fill alcanza una Celda con `estado == BANDERA`, THE Motor SHALL detener la recursión en esa dirección sin modificar la celda.
5. WHEN el flood-fill intenta acceder a una posición fuera de los límites de la matriz 10×10, THE Motor SHALL detener la recursión en esa dirección sin lanzar excepción.
6. THE Motor SHALL garantizar que el flood-fill no visite la misma Celda más de una vez por llamada de revelación, evitando recursión infinita.

---

### Requisito 3 — Interacción del Jugador

**User Story:** Como jugador, quiero controlar el juego con clics del ratón y teclas del teclado, para revelar celdas y marcar posibles minas de forma intuitiva.

#### Criterios de Aceptación

1. WHEN el jugador hace clic izquierdo sobre una Celda con `estado == OCULTA`, THE Motor SHALL cambiar el estado de esa Celda a REVELADA e iniciar el flood-fill si corresponde.
2. WHEN el jugador hace clic izquierdo sobre una Celda con `estado == REVELADA` o `estado == BANDERA`, THE Motor SHALL ignorar el evento sin modificar ninguna Celda.
3. WHEN el jugador hace clic derecho sobre una Celda con `estado == OCULTA`, THE Motor SHALL cambiar su estado a BANDERA.
4. WHEN el jugador hace clic derecho sobre una Celda con `estado == BANDERA`, THE Motor SHALL cambiar su estado a OCULTA (toggle).
5. WHEN el jugador hace clic derecho sobre una Celda con `estado == REVELADA`, THE Motor SHALL ignorar el evento sin modificar ninguna Celda.
6. WHEN el jugador realiza el primer clic izquierdo de la partida, THE Motor SHALL garantizar que la Celda clickeada no contiene mina, distribuyendo las minas después de registrar la posición del primer clic.
7. WHILE la partida está en estado GAME_OVER o VICTORIA, THE Motor SHALL ignorar todos los clics del ratón sobre el tablero.

---

### Requisito 4 — Interfaz Visual Cyberpunk/Neon Dark

**User Story:** Como jugador, quiero una interfaz visual con estética cyberpunk y colores neon, para que la experiencia de juego sea inmersiva y coherente con la suite ChromaSys.

#### Criterios de Aceptación

1. THE Renderer SHALL crear una ventana Pygame de exactamente 600×700 píxeles con título "Buscaminas Cyber-Grid — ChromaSys".
2. THE Renderer SHALL dibujar el HUD en la región superior de 600×100 píxeles con fondo de color #121212.
3. THE Renderer SHALL mostrar en el HUD un cronómetro en formato MM:SS que se actualiza en tiempo real durante la partida activa.
4. THE Renderer SHALL mostrar en el HUD el contador de minas restantes calculado como `15 − número de banderas colocadas`, con un ícono de mina.
5. THE Renderer SHALL dibujar el tablero en la región de 600×600 píxeles debajo del HUD.
6. THE Renderer SHALL dibujar las Celdas con `estado == OCULTA` con color de relleno #1E2A3A y borde #2E4A6A.
7. THE Renderer SHALL dibujar las Celdas con `estado == REVELADA` con color de relleno #0D1117.
8. WHEN una Celda REVELADA tiene `vecinas > 0`, THE Renderer SHALL dibujar el número de vecinas con los siguientes colores: 1=#00AEEF, 2=#39FF14, 3=#FF3131, 4=#BF5FFF, 5=#FF8C00, y para valores 6-8 un color visible sobre fondo oscuro.
9. THE Renderer SHALL dibujar las Celdas con `estado == BANDERA` con un símbolo de bandera en color dorado #F0C040.
10. WHEN se activa la condición de derrota, THE Renderer SHALL revelar todas las Celdas que contienen mina dibujándolas en color rojo #FF0040.
11. THE Renderer SHALL mantener una tasa de refresco mínima de 30 FPS durante toda la ejecución del juego.

---

### Requisito 5 — Condiciones de Fin de Juego

**User Story:** Como jugador, quiero que el juego detecte correctamente la victoria y la derrota, para recibir retroalimentación clara sobre el resultado de la partida.

#### Criterios de Aceptación

1. WHEN todas las Celdas que no contienen mina tienen `estado == REVELADA`, THE Motor SHALL cambiar el estado de la partida a VICTORIA.
2. WHEN el estado de la partida es VICTORIA, THE Renderer SHALL mostrar una pantalla de victoria con el tiempo total de la partida en formato MM:SS.
3. WHEN el jugador hace clic izquierdo sobre una Celda que contiene mina, THE Motor SHALL cambiar el estado de la partida a GAME_OVER.
4. WHEN el estado de la partida es GAME_OVER, THE Renderer SHALL revelar todas las Celdas con mina dibujándolas en color #FF0040 y mostrar el texto "GAME OVER" en pantalla.
5. WHEN el jugador presiona la tecla R en cualquier estado de la partida (ACTIVA, VICTORIA o GAME_OVER), THE Motor SHALL reiniciar la partida completamente.
6. WHEN el jugador presiona la tecla ESC en cualquier estado de la partida, THE Renderer SHALL cerrar la ventana Pygame y terminar el proceso.
7. WHILE el estado de la partida es ACTIVA, THE Motor SHALL incrementar el cronómetro cada segundo.
8. WHEN el estado de la partida cambia a VICTORIA o GAME_OVER, THE Motor SHALL detener el cronómetro.

---

### Requisito 6 — Integración en vista_gui.py

**User Story:** Como usuario de ChromaSys, quiero acceder a Buscaminas Cyber-Grid desde el panel Arcade de la GUI principal, para lanzarlo con un solo clic sin abandonar la suite.

#### Criterios de Aceptación

1. THE ChromaSys SHALL agregar una 4ª tarjeta en el método `construir_menu_arcade()` ubicada en la columna 3 del `cols_frame`.
2. THE ChromaSys SHALL actualizar `cols_frame` para configurar 4 columnas (índices 0, 1, 2 y 3) con `columnconfigure` y `weight=1, uniform="card"`.
3. THE ChromaSys SHALL mostrar en la 4ª tarjeta el emoji 💣, el título "Buscaminas Cyber-Grid" y el subtítulo "Despeja el tablero sin activar los pulsos".
4. THE ChromaSys SHALL mostrar en la descripción de la tarjeta el texto: "Pon a prueba tu lógica. Despeja el tablero sin activar los pulsos electromagnéticos. Implementa lógica recursiva avanzada."
5. THE ChromaSys SHALL mostrar en la sección de controles de la tarjeta: "Clic Izq" → "Revelar celda", "Clic Der" → "Colocar bandera", "R" → "Reiniciar", "ESC" → "Cerrar".
6. THE ChromaSys SHALL incluir un botón con texto "💣  Iniciar Buscaminas" y estilo "Danger.TButton" que invoca el método `_lanzar_buscaminas()`.
7. THE ChromaSys SHALL implementar el método `_lanzar_buscaminas()` que lanza `juego_buscaminas.py` como proceso independiente usando `subprocess.Popen`, siguiendo el mismo patrón que `_lanzar_barcos()`.
8. IF `_lanzar_buscaminas()` detecta que el proceso ya está en ejecución, THEN THE ChromaSys SHALL mostrar el mensaje "⚠  Buscaminas ya está en ejecución." en la etiqueta de estado de la tarjeta.
9. IF `_lanzar_buscaminas()` no encuentra el archivo `juego_buscaminas.py`, THEN THE ChromaSys SHALL mostrar el mensaje "✗  No se encontró juego_buscaminas.py." en la etiqueta de estado de la tarjeta.
