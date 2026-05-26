# Implementation Plan: Buscaminas Cyber-Grid

## Overview

Implementación incremental del módulo `juego_buscaminas.py` y su integración en `vista_gui.py`. Las tareas siguen el orden: estructura de datos → motor de lógica → renderer → bucle principal → integración GUI. Cada tarea de implementación tiene sub-tareas de test opcionales que validan la corrección antes de continuar.

El lenguaje de implementación es **Python 3** con **Pygame** para el juego y **Hypothesis** para los tests de propiedades.

---

## Tasks

- [x] 1. Crear estructura de datos y constantes del módulo
  - Crear el archivo `juego_buscaminas.py` con las constantes globales: `FILAS=10`, `COLS=10`, `MINAS=15`, `CELL_SIZE=60`, `HUD_HEIGHT=100`, `ANCHO=600`, `ALTO=700`, `FPS=60`.
  - Definir la dataclass `Celda` con campos `mina: bool = False`, `vecinas: int = 0`, `estado: str = "OCULTA"`.
  - Definir la paleta de colores como constantes: `COLOR_FONDO`, `COLOR_OCULTA`, `COLOR_BORDE`, `COLOR_REVELADA`, `COLORES_NUMEROS` (dict 1-8), `COLOR_BANDERA`, `COLOR_MINA`, `COLOR_TEXTO`.
  - _Requisitos: 1.1, 4.6, 4.7, 4.8, 4.9, 4.10_

- [x] 2. Implementar `MotorBuscaminas` — inicialización y distribución de minas
  - Crear la clase `MotorBuscaminas` con `__init__` que inicializa la matriz `tablero` como lista 10×10 de `Celda()`, y los atributos `estado_partida="ESPERA"`, `segundos=0`, `banderas=0`, `primer_clic_hecho=False`.
  - Implementar el método `reiniciar()` que resetea todos los atributos al estado inicial.
  - Implementar el método `primer_clic(fila, col)` que: (a) construye la zona segura, (b) selecciona 15 posiciones candidatas fuera de la zona segura con `random.sample`, (c) coloca minas, (d) llama a `_calcular_vecinas()`, (e) establece `primer_clic_hecho=True` y `estado_partida="ACTIVA"`.
  - Implementar el método privado `_calcular_vecinas()` que itera todas las celdas no-mina y asigna `vecinas` contando minas adyacentes con verificación de límites.
  - _Requisitos: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6_

  - [ ]* 2.1 Escribir test de propiedad: conteo exacto de minas
    - **Propiedad 1: Conteo exacto de minas**
    - Crear `test_buscaminas_property.py`. Usar `@given(st.integers(0,9), st.integers(0,9))` para generar posiciones de primer clic. Verificar que `sum(c.mina for fila in motor.tablero for c in fila) == 15`.
    - **Valida: Requisito 1.2**

  - [ ]* 2.2 Escribir test de propiedad: zona segura libre de minas
    - **Propiedad 2: Zona segura libre de minas**
    - Generar posición de primer clic aleatoria. Verificar que ninguna celda en la zona segura (celda + 8 vecinas) tiene `mina == True`.
    - **Valida: Requisitos 1.2, 3.6**

  - [ ]* 2.3 Escribir test de propiedad: consistencia del conteo de vecinas
    - **Propiedad 3: Consistencia del conteo de vecinas**
    - Para cada celda no-mina, verificar que `celda.vecinas == sum(1 for (df,dc) en deltas si tablero[f+df][c+dc].mina)`.
    - **Valida: Requisitos 1.3, 1.4**

- [x] 3. Implementar `MotorBuscaminas` — revelación y flood-fill
  - Implementar el método `flood_fill(fila, col)` siguiendo el pseudocódigo del diseño: condición de guarda para límites, condición de parada para REVELADA/BANDERA, revelar celda, propagar si `vecinas == 0`.
  - Implementar el método `revelar(fila, col)` que: (a) ignora si `estado != OCULTA`, (b) si la celda tiene mina → `estado_partida = "GAME_OVER"`, (c) si no → llama a `flood_fill`, (d) llama a `verificar_victoria()`.
  - Implementar el método `verificar_victoria()` que retorna `True` si no existe ninguna celda con `mina==False` y `estado=="OCULTA"`, y en ese caso establece `estado_partida = "VICTORIA"`.
  - _Requisitos: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 5.1, 5.3_

  - [ ]* 3.1 Escribir test de propiedad: flood-fill no revela celdas con bandera
    - **Propiedad 4: Flood-fill no revela celdas con bandera**
    - Generar tablero con banderas en posiciones aleatorias. Ejecutar flood-fill. Verificar que todas las celdas que eran BANDERA siguen siendo BANDERA.
    - **Valida: Requisito 2.4**

  - [ ]* 3.2 Escribir test de propiedad: flood-fill es idempotente
    - **Propiedad 5: Flood-fill es idempotente**
    - Ejecutar `revelar(f, c)` dos veces sobre el mismo tablero (segunda vez no debe cambiar nada). Comparar estado del tablero antes y después de la segunda llamada.
    - **Valida: Requisitos 2.3, 2.6**

- [x] 4. Implementar `MotorBuscaminas` — banderas, cronómetro y condiciones de fin
  - Implementar `toggle_bandera(fila, col)` que: (a) ignora si `estado == REVELADA`, (b) si OCULTA → BANDERA e incrementa `self.banderas`, (c) si BANDERA → OCULTA y decrementa `self.banderas`.
  - Implementar `tick()` que incrementa `self.segundos` solo si `estado_partida == "ACTIVA"`.
  - Añadir propiedad calculada `minas_restantes` como `MINAS - self.banderas`.
  - _Requisitos: 3.3, 3.4, 3.5, 5.7, 5.8_

  - [ ]* 4.1 Escribir test de propiedad: toggle de bandera es round-trip
    - **Propiedad 6: Toggle de bandera es round-trip**
    - Para cualquier celda OCULTA, llamar `toggle_bandera` dos veces debe devolver `estado == "OCULTA"`.
    - **Valida: Requisitos 3.3, 3.4**

  - [ ]* 4.2 Escribir test de propiedad: minas restantes = 15 − banderas
    - **Propiedad 7: Minas restantes = 15 − banderas**
    - Generar número aleatorio de banderas colocadas en celdas OCULTA. Verificar que `motor.minas_restantes == 15 - motor.banderas`.
    - **Valida: Requisito 4.4**

- [x] 5. Checkpoint — Verificar motor completo
  - Asegurar que todos los tests de propiedades y unitarios del motor pasan. Preguntar al usuario si hay dudas antes de continuar con el renderer.

- [x] 6. Implementar `RendererBuscaminas` — inicialización y dibujo de celdas
  - Crear la clase `RendererBuscaminas` con `__init__(motor)` que inicializa Pygame, crea la ventana 600×700 con título "Buscaminas Cyber-Grid — ChromaSys", carga la fuente para números y HUD.
  - Implementar `pixel_a_celda(px, py)` que convierte coordenadas de pantalla a `(fila, col)` o `None` si están fuera del tablero (considerar offset del HUD de 100 px).
  - Implementar `dibujar_celda(fila, col, celda)` que dibuja: OCULTA con relleno #1E2A3A y borde #2E4A6A; REVELADA con relleno #0D1117 y número coloreado si `vecinas > 0`; BANDERA con símbolo dorado; mina revelada en rojo #FF0040.
  - Implementar `dibujar_tablero()` que itera `motor.tablero` y llama a `dibujar_celda` para cada posición.
  - _Requisitos: 4.1, 4.5, 4.6, 4.7, 4.8, 4.9, 4.10_

- [x] 7. Implementar `RendererBuscaminas` — HUD y overlays de fin de juego
  - Implementar `dibujar_hud()` que dibuja la barra superior 600×100 px con: cronómetro en formato MM:SS (usando `divmod(motor.segundos, 60)`) y contador de minas restantes con ícono.
  - Implementar `dibujar_overlay()` que: si `estado_partida == "VICTORIA"` muestra panel semitransparente con texto de victoria y tiempo final; si `estado_partida == "GAME_OVER"` muestra panel con texto "GAME OVER" en rojo.
  - Implementar `dibujar()` que llama en orden: `dibujar_hud()`, `dibujar_tablero()`, `dibujar_overlay()` si aplica, y `pygame.display.flip()`.
  - _Requisitos: 4.2, 4.3, 4.4, 5.2, 5.4_

  - [ ]* 7.1 Escribir test de propiedad: formato MM:SS del cronómetro
    - **Propiedad 8 (derivada): Formato correcto del cronómetro**
    - Generar valores aleatorios de `segundos` en [0, 5999]. Verificar que `formatear_tiempo(segundos)` produce una cadena con formato `MM:SS` donde MM ∈ [00,99] y SS ∈ [00,59].
    - **Valida: Requisito 4.3**

- [x] 8. Implementar el bucle principal `main()`
  - Implementar la función `main()` con el event loop de Pygame según el pseudocódigo del diseño: manejo de QUIT, ESC, tecla R, clic izquierdo (con lógica de primer clic seguro), clic derecho.
  - Añadir el timer de 1 segundo para llamar a `motor.tick()`.
  - Añadir el bloque `if __name__ == "__main__": main()` al final del archivo.
  - Asegurar que los clics se ignoran cuando `estado_partida` es VICTORIA o GAME_OVER.
  - _Requisitos: 3.1, 3.2, 3.6, 3.7, 5.5, 5.6_

- [x] 9. Checkpoint — Verificar juego standalone completo
  - Ejecutar `python juego_buscaminas.py` manualmente para verificar que la ventana abre, el tablero se dibuja, el primer clic es seguro, el flood-fill funciona, y las condiciones de victoria/derrota se detectan correctamente.
  - Asegurar que todos los tests pasan con `python -m pytest test_buscaminas_property.py test_buscaminas_unit.py -v`.

- [x] 10. Integrar en `vista_gui.py` — actualizar `construir_menu_arcade()`
  - En `construir_menu_arcade()`, añadir `cols_frame.columnconfigure(3, weight=1, uniform="card")` para la 4ª columna.
  - Añadir la llamada a `make_card(...)` para la tarjeta de Buscaminas con: `col=3`, `emoji="💣"`, `titulo="Buscaminas Cyber-Grid"`, `subtitulo="Despeja el tablero sin activar los pulsos"`, descripción, controles y `btn_style="Danger.TButton"`.
  - Inicializar `self._buscaminas_proceso = None` antes de la llamada a `make_card`.
  - _Requisitos: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6_

- [x] 11. Integrar en `vista_gui.py` — implementar `_lanzar_buscaminas()`
  - Implementar el método `_lanzar_buscaminas()` siguiendo exactamente el patrón de `_lanzar_barcos()`: verificar si el proceso ya corre con `poll() is None`, verificar existencia del archivo con `os.path.isfile`, lanzar con `subprocess.Popen([sys.executable, ruta_juego], creationflags=flags)`, actualizar `lbl_estado_buscaminas` con mensajes de éxito, advertencia o error.
  - Verificar que el estilo `"Danger.TButton"` existe en la configuración de estilos de `vista_gui.py`; si no existe, añadirlo con colores apropiados (rojo/naranja para el tema cyberpunk).
  - _Requisitos: 6.7, 6.8, 6.9_

  - [ ]* 11.1 Escribir test de integración: tarjeta de Buscaminas en el panel Arcade
    - Crear `test_buscaminas_integracion.py`. Instanciar la GUI en modo headless (sin mostrar ventana). Verificar que `cols_frame` tiene 4 columnas configuradas y que existe un botón con texto que contiene "Buscaminas".
    - **Valida: Requisitos 6.1, 6.2, 6.6**

- [x] 12. Checkpoint final — Verificar integración completa
  - Ejecutar todos los tests: `python -m pytest test_buscaminas_property.py test_buscaminas_unit.py test_buscaminas_integracion.py -v`.
  - Verificar manualmente que el botón "💣  Iniciar Buscaminas" en el panel Arcade lanza el juego correctamente.
  - Verificar que ChromaSys no se bloquea mientras el juego está abierto.
  - Asegurar que todos los tests pasan antes de dar por completada la implementación.

---

## Notes

- Las sub-tareas marcadas con `*` son opcionales y pueden omitirse para un MVP más rápido.
- Cada tarea de propiedad referencia explícitamente la propiedad del diseño que valida.
- El orden de las tareas garantiza que nunca hay código huérfano: el motor se completa antes del renderer, y el renderer antes del bucle principal.
- El estilo `"Danger.TButton"` debe verificarse en `vista_gui.py`; si no existe, añadirlo en la sección de configuración de estilos ttk.
- Hypothesis requiere instalación previa: `pip install hypothesis`. Si el entorno no lo tiene, los tests de propiedades pueden omitirse y reemplazarse por tests unitarios parametrizados con `pytest.mark.parametrize`.
- La función `formatear_tiempo(segundos)` puede extraerse como función pura del módulo para facilitar su testeo independiente del renderer.
