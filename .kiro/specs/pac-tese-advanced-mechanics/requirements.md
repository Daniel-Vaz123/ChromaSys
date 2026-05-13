# Documento de Requisitos: pac-tese-advanced-mechanics

## Introduction

Esta feature añade mecánicas de juego avanzadas al minijuego PAC-TESE, transformándolo de un
recolector de puntos simple en una experiencia completa estilo Pac-Man ambientada en el campus
TESE. Se incorporan cuatro componentes: enemigos con inteligencia artificial (fantasmas),
ítems especiales (pastillas de poder y frutas), navegación automática mediante el algoritmo A*,
y optimizaciones de rendimiento para mantener la fluidez de la interfaz Tkinter/Matplotlib.

**Regla de Oro**: No se modifica la lógica de colisiones básica
(`if MAPA[ny, nx] == 1: return False`), la matriz `MAPA` ni el sistema de renderizado
`ax.imshow()` ya implementados en `logica_crokis.py` y `vista_gui.py`.

---

## Glosario

- **Sistema**: El minijuego PAC-TESE en su conjunto (lógica + vista).
- **Motor**: La clase `MotorCrokis` en `logica_crokis.py`, responsable del estado del juego.
- **Renderizador**: El método `_dibujar_crokis()` en `vista_gui.py`, responsable de dibujar cada frame.
- **MAPA**: La matriz `numpy.ndarray` de forma `(60, 100)` y tipo `int8` que codifica la estructura del campus (`0` = pasillo, `1` = pared).
- **Jugador**: El avatar controlado por el usuario, representado por su posición `(px, py)` en coordenadas de cuadrícula.
- **Fantasma**: Entidad enemiga autónoma que se desplaza por el mapa siguiendo una lógica de IA.
- **Modo_Persecución**: Estado de un Fantasma en el que se dirige hacia el Jugador usando distancia Manhattan.
- **Modo_Aleatorio**: Estado de un Fantasma en el que elige una dirección de movimiento al azar.
- **Modo_Vulnerable**: Estado de un Fantasma activado por la Pastilla_de_Poder; el Fantasma puede ser comido por el Jugador.
- **Pastilla_de_Poder**: Ítem especial de gran tamaño ubicado en las esquinas del mapa que activa el Modo_Vulnerable en todos los Fantasmas.
- **Fruta_TESE**: Ítem especial de aparición periódica en la Glorieta Central que otorga puntos bonus al Jugador.
- **Glorieta_Central**: Zona circular del mapa centrada aproximadamente en la fila 26, columna 47.
- **Base_Fantasmas**: Zona central del mapa donde los Fantasmas se inicializan y regresan al ser comidos.
- **Navegador_A_Estrella**: Componente que calcula la ruta más corta entre dos celdas transitables usando el algoritmo A*.
- **Ruta_Activa**: Secuencia de celdas calculada por el Navegador_A_Estrella que el Jugador recorre automáticamente.
- **Tick**: Unidad de tiempo del bucle del juego, implementada con `root.after()` de Tkinter.
- **Celda_Transitable**: Celda del MAPA con valor `0` (pasillo).
- **Celda_Pared**: Celda del MAPA con valor `1` (edificio o borde).
- **Distancia_Manhattan**: Suma de las diferencias absolutas de fila y columna entre dos celdas: `|f1 - f2| + |c1 - c2|`.
- **GAME_OVER**: Estado terminal del juego activado cuando un Fantasma en Modo_Persecución o Modo_Aleatorio colisiona con el Jugador.
- **Puntaje**: Contador numérico acumulado de puntos obtenidos por el Jugador durante la partida.

---

## Requirements

### Requirement 1: Enemigos — Inicialización y Representación Visual

**User Story:** Como jugador, quiero ver tres enemigos de colores distintos en el mapa
desde el inicio de la partida, para saber a qué entidades debo evitar.

#### Acceptance Criteria

1. THE Motor SHALL inicializar exactamente tres Fantasmas al comenzar o reiniciar una partida.
2. THE Motor SHALL asignar a cada Fantasma un color único: Rojo (`#FF0000`), Rosa (`#FF69B4`) y Cian (`#00FFFF`).
3. THE Motor SHALL posicionar a los tres Fantasmas en la Base_Fantasmas al inicio de la partida, en celdas distintas con valor `0` en el MAPA.
4. THE Renderizador SHALL representar cada Fantasma como un marcador `ax.scatter()` con su color asignado en la posición de cuadrícula correspondiente, con `zorder` superior al de los puntos recolectables.
5. WHEN el Motor reinicia la partida, THE Motor SHALL restaurar las posiciones de los tres Fantasmas a la Base_Fantasmas y restablecer su estado a Modo_Persecución.

---

### Requirement 2: Enemigos — Lógica de Movimiento con IA

**User Story:** Como jugador, quiero que los fantasmas se muevan de forma inteligente
por el mapa, para que el juego represente un desafío real.

#### Acceptance Criteria

1. WHEN el Motor ejecuta un Tick, THE Motor SHALL mover cada Fantasma exactamente una celda en alguna dirección válida.
2. WHILE un Fantasma está en Modo_Persecución, THE Motor SHALL calcular la dirección de movimiento del Fantasma que minimice la Distancia_Manhattan entre la posición del Fantasma y la posición del Jugador.
3. WHILE un Fantasma está en Modo_Aleatorio, THE Motor SHALL elegir una dirección de movimiento al azar entre las direcciones que no conduzcan a una Celda_Pared.
4. THE Motor SHALL alternar el estado de cada Fantasma entre Modo_Persecución y Modo_Aleatorio con una proporción de 70% Modo_Persecución y 30% Modo_Aleatorio, controlada por un temporizador interno.
5. IF la celda destino calculada para un Fantasma satisface `MAPA[ny, nx] == 1`, THEN THE Motor SHALL descartar esa dirección y elegir una dirección alternativa válida para ese Fantasma.
6. IF no existe ninguna dirección válida para un Fantasma (celda completamente rodeada de paredes), THEN THE Motor SHALL mantener al Fantasma en su posición actual durante ese Tick.

---

### Requirement 3: Enemigos — Colisión con el Jugador (GAME OVER)

**User Story:** Como jugador, quiero que el juego termine cuando un fantasma me
alcanza en modo normal, para que la mecánica de evasión tenga consecuencias reales.

#### Acceptance Criteria

1. WHEN la posición de un Fantasma en Modo_Persecución o Modo_Aleatorio coincide con la posición del Jugador, THE Motor SHALL activar el estado GAME_OVER.
2. WHEN el estado GAME_OVER está activo, THE Renderizador SHALL mostrar un mensaje de "GAME OVER" centrado en el canvas con color `#FF0000` y fondo oscuro.
3. WHILE el estado GAME_OVER está activo, THE Motor SHALL ignorar los eventos de teclado de movimiento del Jugador.
4. WHEN el estado GAME_OVER está activo y el usuario presiona el botón "Reiniciar", THE Motor SHALL restablecer el juego al estado inicial completo.

---

### Requirement 4: Pastilla de Poder — Activación del Modo Vulnerable

**User Story:** Como jugador, quiero poder recoger pastillas de poder en las esquinas
del mapa para tener la oportunidad de comerme a los fantasmas temporalmente.

#### Acceptance Criteria

1. THE Motor SHALL colocar exactamente cuatro Pastillas_de_Poder en el mapa, una en cada esquina accesible próxima al Hangar y al edificio de Idiomas/P, en celdas con valor `0` en el MAPA.
2. THE Renderizador SHALL representar cada Pastilla_de_Poder activa como un marcador `ax.scatter()` de tamaño notablemente mayor que los puntos recolectables ordinarios, con color `#FFFFFF` (blanco).
3. WHEN el Jugador se desplaza a la celda que contiene una Pastilla_de_Poder, THE Motor SHALL retirar la Pastilla_de_Poder del mapa y activar el Modo_Vulnerable en los tres Fantasmas durante exactamente 10 segundos.
4. WHILE los Fantasmas están en Modo_Vulnerable, THE Renderizador SHALL representar a todos los Fantasmas con color `#0000FF` (azul) independientemente de su color original.
5. WHEN transcurren 10 segundos desde la activación del Modo_Vulnerable, THE Motor SHALL restaurar el color original de cada Fantasma y reanudar su comportamiento de Modo_Persecución o Modo_Aleatorio.
6. IF el Jugador recoge una segunda Pastilla_de_Poder mientras el Modo_Vulnerable ya está activo, THEN THE Motor SHALL reiniciar el temporizador de 10 segundos desde cero.

---

### Requirement 5: Pastilla de Poder — Comer Fantasmas

**User Story:** Como jugador, quiero poder comerme a los fantasmas mientras están
vulnerables para obtener puntos extra y eliminarlos temporalmente del campo de juego.

#### Acceptance Criteria

1. WHILE un Fantasma está en Modo_Vulnerable, WHEN la posición del Jugador coincide con la posición de ese Fantasma, THE Motor SHALL incrementar el Puntaje en 200 puntos y regresar al Fantasma a la Base_Fantasmas.
2. WHEN un Fantasma regresa a la Base_Fantasmas tras ser comido, THE Motor SHALL restaurar su color original y reanudar su comportamiento de IA (Modo_Persecución o Modo_Aleatorio).
3. WHILE un Fantasma está en Modo_Vulnerable, THE Motor SHALL mantener activa la lógica de movimiento del Fantasma (el Fantasma sigue moviéndose).
4. WHILE un Fantasma está en Modo_Vulnerable, THE Motor SHALL ignorar la colisión de ese Fantasma con el Jugador como evento GAME_OVER.

---

### Requirement 6: Fruta TESE — Aparición y Recolección

**User Story:** Como jugador, quiero que aparezca una fruta bonus en la Glorieta
Central cada vez que acumulo 50 puntos, para tener incentivos adicionales de exploración.

#### Acceptance Criteria

1. WHEN el Puntaje del Jugador alcanza un múltiplo de 50 puntos y no existe una Fruta_TESE activa en el mapa, THE Motor SHALL colocar una Fruta_TESE en la celda de la Glorieta_Central (fila 26, columna 47) si esa celda tiene valor `0` en el MAPA.
2. THE Motor SHALL garantizar que solo puede existir una Fruta_TESE activa en el mapa en cualquier momento.
3. THE Renderizador SHALL representar la Fruta_TESE activa como un marcador `ax.scatter()` de color `#FF6600` (naranja) con tamaño visualmente distinguible de los puntos ordinarios.
4. WHEN el Jugador se desplaza a la celda que contiene la Fruta_TESE, THE Motor SHALL retirar la Fruta_TESE del mapa e incrementar el Puntaje en 500 puntos.
5. WHEN han transcurrido 15 segundos desde la aparición de la Fruta_TESE sin que el Jugador la haya recolectado, THE Motor SHALL retirar la Fruta_TESE del mapa sin otorgar puntos.
6. IF la celda de la Glorieta_Central tiene valor `1` en el MAPA, THEN THE Motor SHALL buscar la Celda_Transitable más cercana a la Glorieta_Central para colocar la Fruta_TESE.

---

### Requirement 7: Navegación Automática — Cálculo de Ruta A*

**User Story:** Como jugador, quiero hacer doble clic en cualquier celda transitable
del mapa para que el personaje navegue automáticamente hasta ese punto, para explorar el campus
de forma cómoda.

#### Acceptance Criteria

1. WHEN el usuario realiza un doble clic (`event.dblclick == True`) sobre el canvas de Matplotlib, THE Navegador_A_Estrella SHALL convertir las coordenadas del clic en coordenadas de cuadrícula `(fila, columna)`.
2. WHEN la celda destino del doble clic satisface `MAPA[fila, columna] == 0`, THE Navegador_A_Estrella SHALL calcular la ruta más corta desde la posición actual del Jugador hasta la celda destino usando el algoritmo A* con heurística de Distancia_Manhattan.
3. IF la celda destino del doble clic satisface `MAPA[fila, columna] == 1`, THEN THE Navegador_A_Estrella SHALL ignorar el evento de doble clic sin modificar el estado del juego.
4. WHEN el Navegador_A_Estrella encuentra una ruta válida, THE Renderizador SHALL resaltar brevemente la Ruta_Activa en el canvas con una línea de color `#00FF00` (verde neón) antes de iniciar el movimiento automático.
5. IF no existe ninguna ruta transitable entre la posición del Jugador y la celda destino, THEN THE Navegador_A_Estrella SHALL ignorar el evento de doble clic sin modificar el estado del juego.
6. WHEN existe una Ruta_Activa en ejecución y el usuario realiza un nuevo doble clic, THE Navegador_A_Estrella SHALL cancelar la Ruta_Activa actual y calcular una nueva ruta desde la posición actual del Jugador.

---

### Requirement 8: Navegación Automática — Movimiento Paso a Paso

**User Story:** Como jugador, quiero que el personaje se mueva paso a paso por la ruta
calculada sin bloquear la interfaz, para que el juego siga siendo interactivo durante la
navegación automática.

#### Acceptance Criteria

1. WHEN el Navegador_A_Estrella ha calculado una Ruta_Activa válida, THE Motor SHALL mover al Jugador un paso por la ruta en cada llamada programada con `root.after()`, sin bloquear el event loop de Tkinter.
2. WHILE el Jugador recorre la Ruta_Activa automáticamente, THE Motor SHALL aplicar la lógica de recolección de puntos en cada celda visitada, igual que con el movimiento manual.
3. WHILE el Jugador recorre la Ruta_Activa automáticamente, THE Motor SHALL evaluar colisiones con Fantasmas en cada paso, activando GAME_OVER si corresponde.
4. WHEN el Jugador llega a la celda destino de la Ruta_Activa, THE Motor SHALL finalizar el movimiento automático y devolver el control al usuario para movimiento manual.
5. WHEN el usuario presiona una tecla de dirección durante la ejecución de una Ruta_Activa, THE Motor SHALL cancelar la Ruta_Activa y procesar el movimiento manual inmediatamente.

---

### Requirement 9: Rendimiento — No Bloqueo de la Interfaz

**User Story:** Como jugador, quiero que el juego responda fluidamente en todo momento,
sin congelarse durante el cálculo de rutas ni durante la actualización de los fantasmas.

#### Acceptance Criteria

1. THE Navegador_A_Estrella SHALL completar el cálculo de la ruta A* en un tiempo que no bloquee perceptiblemente la interfaz de Tkinter; IF el cálculo supera 100 ms, THEN THE Sistema SHALL ejecutarlo en un hilo separado usando `threading.Thread`.
2. THE Motor SHALL actualizar las posiciones de los tres Fantasmas en cada Tick del temporizador del juego usando `root.after()`, sin bloquear el event loop de Tkinter.
3. THE Motor SHALL ejecutar el movimiento automático paso a paso de la Ruta_Activa usando `root.after()` con un intervalo de 150 ms por paso.
4. WHEN el juego está en estado GAME_OVER o en estado de victoria, THE Motor SHALL detener todos los temporizadores activos de `root.after()` para liberar recursos.
5. THE Renderizador SHALL invocar `canvas.draw_idle()` en lugar de `canvas.draw()` durante las actualizaciones periódicas de los Fantasmas para evitar redraws redundantes.

---

### Requirement 10: Integración con el Sistema Existente

**User Story:** Como desarrollador, quiero que las nuevas mecánicas se integren con el
código existente sin romper la lógica de colisiones ni el renderizado imshow ya implementados,
para mantener la estabilidad del proyecto.

#### Acceptance Criteria

1. THE Sistema SHALL preservar intacta la condición de colisión `if MAPA[ny, nx] == 1: return False` en el método `mover()` de `MotorCrokis` para el movimiento del Jugador.
2. THE Sistema SHALL preservar intacta la llamada `ax.imshow(MAPA_IMAGEN, ...)` en `_dibujar_crokis()` como única fuente de renderizado de la estructura del mapa.
3. THE Motor SHALL extender `obtener_estado()` para incluir las posiciones y estados de los Fantasmas, las Pastillas_de_Poder activas, la Fruta_TESE activa y la Ruta_Activa, sin eliminar ningún campo existente del diccionario.
4. THE Renderizador SHALL dibujar los nuevos elementos (Fantasmas, Pastillas_de_Poder, Fruta_TESE, Ruta_Activa) usando llamadas adicionales a `ax.scatter()`, `ax.plot()` o `ax.text()` después de la llamada existente a `ax.imshow()`.
5. WHEN el Motor reinicia la partida, THE Motor SHALL restablecer el estado de todos los componentes nuevos (Fantasmas, Pastillas_de_Poder, Fruta_TESE, Ruta_Activa, temporizadores) al estado inicial, además del estado existente del Jugador y los puntos.
