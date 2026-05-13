# Documento de Requisitos: pac-tese-hires-map

## Introducción

Esta feature actualiza el minijuego PAC-TESE para usar un mapa de alta resolución (60 × 100 celdas) que representa fielmente la distribución geográfica del campus TESE, incluyendo formas orgánicas (glorieta circular, caminos diagonales) y las huellas reales de todos los edificios. Adicionalmente, el renderizado se optimiza reemplazando el bucle de patches individuales por una llamada única a `ax.imshow()`, mejorando significativamente el rendimiento visual.

La **Regla de Oro** es no negociable: la clase `MotorCrokis` y su lógica de colisiones permanecen intactas. Solo se modifican `_hacer_mapa()` en `logica_crokis.py` y `_dibujar_crokis()` en `vista_gui.py`.

---

## Glosario

- **MAPA**: Matriz numpy `int8` de shape `(FILAS, COLS)` que codifica la estructura del campus. `0` = pasillo transitable, `1` = edificio/pared.
- **MAPA_IMAGEN**: Array numpy `float32` de shape `(FILAS, COLS, 4)` en formato RGBA, derivado de `MAPA`, usado por `ax.imshow()`.
- **MotorCrokis**: Clase en `logica_crokis.py` que gestiona la lógica del juego (colisiones, puntos, puntaje). No se modifica.
- **Glorieta**: Estructura circular de pasillos (`0`) rodeada de pared (`1`), que simula la glorieta real del campus.
- **Diagonal**: Pasillo que avanza simultáneamente en fila y columna, simulando avenidas en ángulo.
- **Bloque**: Región rectangular de celdas `1` que representa un edificio.
- **Punto recolectable**: Celda con valor `0` en la matriz `puntos` del motor (aún no recolectada).
- **Pasillo**: Celda con valor `0` en `MAPA`, transitable por el jugador.
- **Pared**: Celda con valor `1` en `MAPA`, impenetrable para el jugador.
- **FILAS**: Constante entera = 60 (número de filas del nuevo mapa).
- **COLS**: Constante entera = 100 (número de columnas del nuevo mapa).
- **Posición inicial**: Coordenada `(px=4, py=21)` donde el jugador comienza cada partida.
- **Renderizador**: El método `_dibujar_crokis()` en `vista_gui.py`.
- **Etiqueta**: Texto superpuesto sobre el mapa que identifica un edificio, renderizado con `ax.text()`.

---

## Requisitos

### Requisito 1: Matriz de Alta Resolución

**Historia de usuario:** Como jugador del PAC-TESE, quiero que el mapa del campus tenga mayor resolución y detalle geográfico, para que la experiencia de juego sea más inmersiva y reconocible.

#### Criterios de Aceptación

1. THE `_hacer_mapa` SHALL retornar una matriz numpy con `shape == (60, 100)` y `dtype == np.int8`.
2. THE `_hacer_mapa` SHALL producir una matriz cuyos únicos valores posibles sean `0` (pasillo) y `1` (pared).
3. WHEN `_hacer_mapa` genera el mapa, THE `_hacer_mapa` SHALL asignar valor `1` a todas las celdas del borde exterior (fila 0, fila 59, columna 0, columna 99).
4. THE `MAPA` SHALL tener valor `0` en la posición inicial del jugador `(fila=21, col=4)`, garantizando que el jugador no comience dentro de una pared.
5. WHEN el jugador intenta moverse a una celda con `MAPA[ny, nx] == 1`, THE `MotorCrokis` SHALL rechazar el movimiento retornando `False` sin modificar la posición del jugador.
6. THE `logica_crokis` SHALL exportar las constantes `FILAS = 60` y `COLS = 100` para uso del renderizador.

---

### Requisito 2: Trazado Orgánico del Campus

**Historia de usuario:** Como jugador del PAC-TESE, quiero que el mapa incluya la glorieta central, caminos diagonales y las huellas reales de todos los edificios del campus TESE, para que el mapa sea geográficamente reconocible.

#### Criterios de Aceptación

1. THE `_hacer_mapa` SHALL incluir bloques rectangulares de celdas `1` para cada uno de los siguientes edificios en las coordenadas especificadas en el diseño: Aeronáutica, Biblioteca Digital, Sistemas Computacionales, Gimnasio, Cancha, Centro de Cómputo, Hangar, Gestión, Labs Pesados, Mecatrónica, Dirección Académica, Laboratorios, Electrónica y Sistemas, Talleres/Almacenes, Idiomas, Contaduría, Centro de Información, Gobierno, Vinculación, Registro, Química, Bioquímica, Física, Matemáticas, Servicios/Estacionamiento.
2. THE `_hacer_mapa` SHALL incluir una glorieta circular en la zona central (filas 23-30, cols 40-55) implementada como un anillo de celdas `0` con radio exterior 4 y radio interior 2, centrado en `(fila=26, col=47)`.
3. THE `_hacer_mapa` SHALL incluir al menos dos caminos diagonales que conecten zonas del campus, avanzando simultáneamente una celda en fila y una celda en columna.
4. THE `_hacer_mapa` SHALL incluir una avenida principal horizontal (filas 19-22) de 4 celdas de ancho que conecte la zona norte con la zona central.
5. THE `_hacer_mapa` SHALL incluir un pasillo medio horizontal (filas 45-48) de 4 celdas de ancho que conecte la zona central con la zona sur.
6. THE `_hacer_mapa` SHALL incluir pasillos verticales en las columnas 7, 17, 27, 35, 43, 55 y 59 que conecten las tres zonas horizontales del campus.
7. WHEN se genera el mapa, THE `_hacer_mapa` SHALL garantizar que no existan celdas con valor `1` (pared) en las coordenadas de los pasillos horizontales y verticales definidos.

---

### Requisito 3: Optimización del Renderizado con imshow

**Historia de usuario:** Como desarrollador del proyecto, quiero que el renderizado del mapa use `ax.imshow()` en lugar de patches individuales, para que el redibujado sea significativamente más rápido y fluido.

#### Criterios de Aceptación

1. THE `_hacer_imagen_mapa` SHALL retornar un array numpy con `shape == (60, 100, 4)`, `dtype == float32`, y todos los valores en el rango `[0.0, 1.0]`.
2. WHEN `_hacer_imagen_mapa` procesa una celda con `MAPA[f, c] == 1`, THE `_hacer_imagen_mapa` SHALL asignar el color RGBA correspondiente a `#1C2333` (azul oscuro, opacidad 1.0).
3. WHEN `_hacer_imagen_mapa` procesa una celda con `MAPA[f, c] == 0`, THE `_hacer_imagen_mapa` SHALL asignar el color RGBA correspondiente a `#0A0A0A` (negro profundo, opacidad 1.0).
4. THE `_dibujar_crokis` SHALL renderizar la estructura completa del mapa mediante una única llamada a `ax.imshow(MAPA_IMAGEN, ...)` sin usar `Rectangle` patches para las paredes.
5. THE `_dibujar_crokis` SHALL renderizar los puntos recolectables disponibles mediante `ax.scatter()` únicamente en las coordenadas donde `puntos[f, c] == 0`.
6. THE `_dibujar_crokis` SHALL renderizar el jugador con un marcador de flecha (`>`, `<`, `^`, `v`) en color `#FF3333` y un aura circular semitransparente del mismo color.
7. WHEN `_dibujar_crokis` configura el eje, THE `_dibujar_crokis` SHALL establecer `origin='upper'` en `ax.imshow()` para que la fila 0 quede en la parte superior de la pantalla.

---

### Requisito 4: Esquema de Color Profesional

**Historia de usuario:** Como jugador del PAC-TESE, quiero que el mapa tenga un esquema de color neón oscuro consistente, para que la experiencia visual sea atractiva y coherente.

#### Criterios de Aceptación

1. THE `_dibujar_crokis` SHALL usar `#0A0A0A` como color de fondo del eje y de la figura Matplotlib.
2. THE `_hacer_imagen_mapa` SHALL usar `#1C2333` como color de relleno para las celdas de pared.
3. THE `_dibujar_crokis` SHALL usar `#FFD700` (amarillo dorado) como color para los puntos recolectables en `ax.scatter()`.
4. THE `_dibujar_crokis` SHALL usar `#FF3333` (rojo neón) como color para el jugador (aura y cuerpo).
5. THE `_dibujar_crokis` SHALL usar `#00AEEF` (cian neón) como color para las etiquetas de edificios en `ax.text()`.

---

### Requisito 5: Etiquetas de Edificios Reubicadas

**Historia de usuario:** Como jugador del PAC-TESE, quiero que las etiquetas de los edificios estén correctamente posicionadas sobre los bloques del nuevo mapa 60 × 100, para que pueda identificar cada edificio del campus.

#### Criterios de Aceptación

1. THE `EDIFICIOS` SHALL contener una tupla `(col_centro, fila_centro, texto)` para cada uno de los 25 edificios/zonas definidos en el diseño, con coordenadas ajustadas a la resolución 60 × 100.
2. WHEN `_dibujar_crokis` renderiza las etiquetas, THE `_dibujar_crokis` SHALL posicionar cada etiqueta en el centro geométrico del bloque de edificio correspondiente.
3. THE `_dibujar_crokis` SHALL usar `fontsize` entre 4 y 7 para las etiquetas, apropiado para la nueva resolución del mapa.
4. WHEN se renderiza una etiqueta, THE `_dibujar_crokis` SHALL usar `ha='center'` y `va='center'` para centrar el texto sobre el edificio.

---

### Requisito 6: Compatibilidad con MotorCrokis

**Historia de usuario:** Como desarrollador del proyecto, quiero que el nuevo mapa sea completamente compatible con la clase `MotorCrokis` existente sin modificarla, para preservar la lógica de juego probada.

#### Criterios de Aceptación

1. THE `logica_crokis` SHALL exportar `MAPA`, `EDIFICIOS`, `FILAS` y `COLS` con los mismos nombres que en la versión anterior, para que `_dibujar_crokis` y `MotorCrokis` los importen sin cambios.
2. WHEN `MotorCrokis` se instancia con el nuevo mapa, THE `MotorCrokis` SHALL inicializar correctamente `self.puntos` como copia de `MAPA` con `dtype=int8`.
3. THE `MotorCrokis.mover()` SHALL funcionar correctamente con el nuevo mapa de 60 × 100 sin ninguna modificación a su código.
4. WHEN `MotorCrokis.reiniciar()` es llamado, THE `MotorCrokis` SHALL restablecer la posición del jugador a `(px=4, py=21)`, que debe ser un pasillo en el nuevo mapa.
5. THE `_dibujar_crokis` SHALL importar `MAPA_IMAGEN` desde `logica_crokis` (o calcularla localmente) sin modificar la firma del método ni los parámetros de `MotorCrokis`.
