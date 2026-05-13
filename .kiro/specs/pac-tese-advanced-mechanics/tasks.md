# Plan de Implementación: pac-tese-advanced-mechanics

## Visión General

Transformar el minijuego PAC-TESE de un recolector de puntos simple en una experiencia
completa estilo Pac-Man. La implementación sigue un orden incremental: primero la lógica
pura (`logica_crokis.py`), luego la vista (`vista_gui.py`) y finalmente la integración
y el cableado de todos los componentes.

**Lenguaje**: Python 3.10+  
**Librerías nuevas**: `heapq` (stdlib), `hypothesis` (solo para pruebas PBT)

---

## Tareas

- [ ] 1. Preparar constantes, clase `Fantasma` y función A* en `logica_crokis.py`
  - [ ] 1.1 Añadir constantes de estado y clase `Fantasma`
    - Declarar `MODO_PERSECUCION = "PERSECUCION"`, `MODO_ALEATORIO = "ALEATORIO"`,
      `MODO_VULNERABLE = "VULNERABLE"` al inicio del módulo, después de los imports.
    - Implementar `class Fantasma` con `__init__(fx, fy, color)` que inicialice todos
      los atributos descritos en el diseño: `fx`, `fy`, `fx_base`, `fy_base`,
      `color_original`, `estado`, `modo_timer`, `vulnerable_timer`.
    - Implementar `es_vulnerable()`, `activar_vulnerable(segundos=10.0)`,
      `desactivar_vulnerable()`, `regresar_a_base()`, `tick_vulnerable(dt)`,
      `color_actual()`.
    - Implementar `mover(mapa, px, py)`: lógica 70/30 persecución/aleatorio con
      `random.random()`, respetando `MAPA[ny, nx] == 1` como barrera infranqueable.
      En modo persecución, elegir la dirección adyacente válida que minimice la
      distancia Manhattan al jugador. En modo aleatorio/vulnerable, elegir dirección
      aleatoria entre las válidas. Si no hay dirección válida, no mover.
    - _Requisitos: 1.2, 1.3, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 4.3, 4.5, 5.2, 5.3_

  - [ ]* 1.2 Escribir prueba de propiedad PBT-01: fantasmas siempre en celdas transitables
    - **Propiedad 1: Fantasmas siempre en celdas transitables**
    - Crear archivo `tests/test_pac_tese_pbt.py` con `@given(n_ticks=st.integers(1, 50))`.
    - Instanciar `MotorCrokis()`, ejecutar `n_ticks` llamadas a `tick_fantasmas(dt=0.2)`,
      verificar `MAPA[f.fy, f.fx] == 0` para cada fantasma.
    - **Valida: Requisitos 2.1, 2.5, 2.6**

  - [ ]* 1.3 Escribir prueba de propiedad PBT-02: persecución minimiza distancia Manhattan
    - **Propiedad 2: Persecución minimiza distancia Manhattan**
    - `@given(fx, fy, px, py)` con `assume(MAPA[fy,fx]==0 and MAPA[py,px]==0)`.
    - Crear `Fantasma(fx, fy, '#FF0000')`, forzar `estado = MODO_PERSECUCION`,
      llamar `mover(MAPA, px, py)`, verificar que la distancia Manhattan no aumentó.
    - **Valida: Requisito 2.2**

  - [ ] 1.4 Implementar `buscar_ruta_astar(mapa, inicio, destino)`
    - Añadir `import heapq` al inicio del módulo.
    - Implementar la función siguiendo el pseudocódigo del diseño: cola de prioridad
      `(f_score, g_score, celda_actual, camino)`, heurística Manhattan, conjunto
      `visitados`, retornar `[]` si destino es pared o no hay ruta.
    - Manejar el caso `inicio == destino` retornando `[inicio]`.
    - _Requisitos: 7.2, 7.3, 7.5, 9.1_

  - [ ]* 1.5 Escribir prueba de propiedad PBT-08: ruta A* es óptima y válida
    - **Propiedad 8: Ruta A* es óptima y válida**
    - `@given(f1, c1, f2, c2)` con `assume(MAPA[f1,c1]==0 and MAPA[f2,c2]==0)`.
    - Verificar que todas las celdas de la ruta tienen `MAPA[f,c]==0` y que la
      longitud es mínima (comparar con BFS de referencia o verificar que no existe
      ruta más corta).
    - **Valida: Requisitos 7.2, 7.5**

- [ ] 2. Punto de control — lógica de `Fantasma` y A*
  - Asegurarse de que `Fantasma.mover()` no lanza excepciones con posiciones válidas.
  - Verificar manualmente que `buscar_ruta_astar(MAPA, (7,4), (7,45))` retorna una
    lista no vacía de celdas con `MAPA[f,c]==0`.
  - Ejecutar las pruebas unitarias UT-06 y UT-07 del diseño.
  - Preguntar al usuario si hay dudas antes de continuar.

- [ ] 3. Extender `MotorCrokis.__init__()` con los nuevos atributos
  - [ ] 3.1 Añadir atributos de fantasmas, pastillas, fruta y estado de juego
    - En `MotorCrokis.__init__()`, después de los atributos existentes, añadir:
      - `self.fantasmas`: lista con tres instancias de `Fantasma` en posiciones
        `(fx=24, fy=7, '#FF0000')`, `(fx=25, fy=7, '#FF69B4')`, `(fx=26, fy=7, '#00FFFF')`.
      - `self.pastillas_poder`: lista con las cuatro posiciones `[(4,7),(45,7),(4,15),(45,15)]`
        (formato `(col, fila)`).
      - `self.fruta_activa`: `None`.
      - `self.fruta_timer`: `0.0`.
      - `self.modo_vulnerable_timer`: `0.0`.
      - `self.ruta_activa`: `[]`.
      - `self.game_over`: `False`.
      - `self._puntaje_fruta_anterior`: `0`.
    - _Requisitos: 1.1, 1.2, 1.3, 4.1, 6.2_

  - [ ]* 3.2 Escribir prueba unitaria UT-01 a UT-05: inicialización del motor
    - Crear `tests/test_pac_tese_unit.py`.
    - UT-01: `len(motor.fantasmas) == 3`.
    - UT-02: colores son `{'#FF0000', '#FF69B4', '#00FFFF'}`.
    - UT-03: `MAPA[f.fy, f.fx] == 0` para cada fantasma inicial.
    - UT-04: `len(motor.pastillas_poder) == 4`.
    - UT-05: todas las pastillas en celdas con `MAPA[pf, pc] == 0`.
    - _Requisitos: 1.1, 1.2, 1.3, 4.1_

- [ ] 4. Implementar métodos de lógica de juego en `MotorCrokis`
  - [ ] 4.1 Implementar `tick_fantasmas(dt=0.2)`
    - Iterar sobre `self.fantasmas`, llamar `f.mover(MAPA, self.px, self.py)`.
    - Llamar `f.tick_vulnerable(dt)` en cada fantasma.
    - Decrementar `self.modo_vulnerable_timer` si es > 0.
    - Llamar `self.verificar_colision_fantasmas()` al final.
    - _Requisitos: 2.1, 2.4, 4.5, 9.2_

  - [ ] 4.2 Implementar `activar_modo_vulnerable()`
    - Llamar `f.activar_vulnerable(10.0)` en los tres fantasmas.
    - Actualizar `self.modo_vulnerable_timer = 10.0`.
    - _Requisitos: 4.3, 4.6_

  - [ ] 4.3 Implementar `verificar_fruta()`
    - Si `self.puntaje` es múltiplo de 50 y `self.puntaje > self._puntaje_fruta_anterior`
      y `self.fruta_activa is None`: colocar fruta en `(FRUTA_COL, FRUTA_FILA)` si
      `MAPA[FRUTA_FILA, FRUTA_COL] == 0`; si no, buscar celda transitable adyacente
      con BFS de radio 1. Actualizar `self._puntaje_fruta_anterior = self.puntaje`.
    - Si `self.fruta_activa is not None`: decrementar `self.fruta_timer`; si llega a 0,
      poner `self.fruta_activa = None`.
    - Si el jugador está en la celda de la fruta: retirar fruta, sumar 500 al puntaje.
    - Añadir constantes `FRUTA_COL = 25`, `FRUTA_FILA = 7`, `FRUTA_PUNTOS = 500`,
      `FRUTA_DURACION = 15.0`, `FRUTA_INTERVALO = 50` al módulo.
    - _Requisitos: 6.1, 6.2, 6.4, 6.5, 6.6_

  - [ ] 4.4 Implementar `verificar_colision_fantasmas()`
    - Para cada fantasma: si `f.fx == self.px and f.fy == self.py`:
      - Si `f.es_vulnerable()`: `self.puntaje += 200`, `f.regresar_a_base()`.
      - Si no: `self.game_over = True`.
    - _Requisitos: 3.1, 5.1, 5.2, 5.4_

  - [ ]* 4.5 Escribir prueba de propiedad PBT-03: colisión determina consecuencia correcta
    - **Propiedad 3: Colisión con fantasma determina consecuencia correcta**
    - `@given(vulnerable=st.booleans())`.
    - Colocar fantasma en posición del jugador, activar/no vulnerable, llamar
      `verificar_colision_fantasmas()`, verificar `game_over` y puntaje según estado.
    - **Valida: Requisitos 3.1, 5.1, 5.2, 5.4**

  - [ ]* 4.6 Escribir prueba de propiedad PBT-05: timer de modo vulnerable es consistente
    - **Propiedad 5: Timer de modo vulnerable es consistente**
    - `@given(n_ticks=st.integers(1, 60))`.
    - Activar modo vulnerable, ejecutar `n_ticks` ticks de 0.2 s, verificar que
      tras 50 ticks (10 s) todos los fantasmas tienen `es_vulnerable() == False`
      y `color_actual() == color_original`.
    - **Valida: Requisitos 4.3, 4.5, 4.6**

  - [ ]* 4.7 Escribir prueba de propiedad PBT-06: unicidad de fruta activa
    - **Propiedad 6: Unicidad de fruta activa**
    - `@given(n_puntos=st.integers(0, 500))`.
    - Simular puntaje creciente, verificar que en ningún momento hay más de una
      fruta activa (`fruta_activa` es `None` o una tupla, nunca una lista).
    - **Valida: Requisito 6.2**

  - [ ]* 4.8 Escribir prueba de propiedad PBT-07: recolección de fruta otorga puntos correctos
    - **Propiedad 7: Recolección de fruta otorga puntos correctos**
    - Colocar fruta manualmente en `(fc, ff)`, mover jugador a esa celda,
      verificar que el puntaje aumentó exactamente 500 y `fruta_activa is None`.
    - **Valida: Requisito 6.4**

- [ ] 5. Extender `obtener_estado()` y `reiniciar()` en `MotorCrokis`
  - [ ] 5.1 Extender `obtener_estado()` con los nuevos campos
    - Añadir al diccionario retornado los campos: `"fantasmas"` (lista de dicts con
      `fx`, `fy`, `color`, `vulnerable`), `"pastillas_poder"`, `"fruta_activa"`,
      `"ruta_activa"`, `"game_over"`.
    - No eliminar ni renombrar ningún campo existente (`px`, `py`, `direccion`,
      `puntos`, `puntaje`, `terminado`).
    - _Requisitos: 10.3_

  - [ ] 5.2 Extender `reiniciar()` para resetear todos los nuevos atributos
    - Después del código existente de reinicio, añadir:
      - Recrear los tres fantasmas en sus posiciones base.
      - Restaurar `pastillas_poder` a las cuatro posiciones originales.
      - Poner `fruta_activa = None`, `fruta_timer = 0.0`,
        `modo_vulnerable_timer = 0.0`, `ruta_activa = []`,
        `game_over = False`, `_puntaje_fruta_anterior = 0`.
    - _Requisitos: 1.5, 3.4, 10.5_

  - [ ]* 5.3 Escribir prueba de propiedad PBT-11: reinicio restaura estado completo
    - **Propiedad 11: Reinicio restaura estado completo**
    - `@given(n_ticks=st.integers(0, 30), n_movs=st.integers(0, 20))`.
    - Aplicar ticks y movimientos aleatorios, llamar `reiniciar()`, verificar
      `px==4`, `py==4`, `puntaje==0`, `game_over==False`, `len(fantasmas)==3`,
      todos los fantasmas en base con `es_vulnerable()==False`,
      `len(pastillas_poder)==4`, `fruta_activa is None`, `ruta_activa==[]`.
    - **Valida: Requisitos 1.5, 3.4, 10.5**

  - [ ]* 5.4 Escribir prueba de propiedad PBT-12: `obtener_estado()` contiene todos los campos
    - **Propiedad 12: `obtener_estado()` contiene todos los campos requeridos**
    - `@given(n_ticks=st.integers(0, 20))`.
    - Verificar que el diccionario retornado contiene exactamente las claves:
      `px`, `py`, `direccion`, `puntos`, `puntaje`, `terminado`, `fantasmas`,
      `pastillas_poder`, `fruta_activa`, `ruta_activa`, `game_over`.
    - **Valida: Requisito 10.3**

- [ ] 6. Punto de control — lógica completa del motor
  - Ejecutar todas las pruebas unitarias y PBT del módulo `logica_crokis`.
  - Verificar que `MotorCrokis()` inicializa sin errores y que `obtener_estado()`
    retorna todos los campos esperados.
  - Verificar que `reiniciar()` restaura el estado completo.
  - Preguntar al usuario si hay dudas antes de continuar con la vista.

- [ ] 7. Actualizar `_dibujar_crokis()` en `vista_gui.py`
  - [ ] 7.1 Reemplazar `ax.scatter` de edificios por `ax.imshow(MAPA_IMAGEN, ...)`
    - Importar o crear `MAPA_IMAGEN` (array `(22, 50, 4)` float32) en `logica_crokis.py`:
      celdas `MAPA==1` → color azul oscuro `#1C2333` con borde `#00AEEF`, celdas `MAPA==0`
      → transparente. Exportar como `MAPA_IMAGEN`.
    - En `_dibujar_crokis()`, reemplazar el bucle de `Rectangle` por
      `ax.imshow(MAPA_IMAGEN, extent=[-0.5, COLS-0.5, FILAS-0.5, -0.5], origin='upper',
      interpolation='nearest', zorder=1)`.
    - Mantener el bloque de etiquetas de edificios (`ax.text`) intacto.
    - _Requisitos: 10.2_

  - [ ] 7.2 Añadir renderizado de pastillas de poder, fruta y ruta A*
    - Después del scatter de puntos recolectables, añadir:
      - Scatter de pastillas de poder: `s=120`, `color="#FFFFFF"`, `zorder=5`.
      - Scatter de fruta activa: `s=90`, `color="#FF6600"`, `marker='*'`, `zorder=5`.
      - Plot de ruta activa: `color="#00FF00"`, `linewidth=1.5`, `alpha=0.7`, `zorder=3`.
    - _Requisitos: 4.2, 6.3, 7.4, 10.4_

  - [ ] 7.3 Añadir renderizado de fantasmas y mensajes GAME OVER
    - Añadir scatter de fantasmas: `s=200`, `marker='s'`, `zorder=7`, color desde
      `gh["color"]` (azul si vulnerable, original si no).
    - Añadir mensaje GAME OVER centrado con `color="#FF0000"` y `zorder=10`.
    - Cambiar `canvas.draw()` por `canvas.draw_idle()`.
    - _Requisitos: 1.4, 3.2, 9.5_

  - [ ]* 7.4 Escribir prueba unitaria UT-08 y UT-09: `_dibujar_crokis()` no lanza excepciones
    - UT-08: llamar `_dibujar_crokis()` con estado completo (motor recién inicializado).
    - UT-09: activar `motor.game_over = True`, llamar `_dibujar_crokis()`, verificar
      que no lanza excepciones.
    - _Requisitos: 3.2, 10.2, 10.4_

- [ ] 8. Añadir gestión de temporizadores y eventos en `vista_gui.py`
  - [ ] 8.1 Añadir atributos de IDs de `after()` en `VentanaPrincipal.__init__()`
    - Añadir `self._after_tick_id: str | None = None` y
      `self._after_ruta_id: str | None = None` en el constructor de `VentanaPrincipal`,
      cerca de donde se inicializa `self.motor_crokis`.
    - _Requisitos: 9.2, 9.3_

  - [ ] 8.2 Implementar `_tick_juego()`
    - Si `motor.game_over` o `motor.juego_terminado()`: retornar sin reprogramar.
    - Llamar `motor.tick_fantasmas(dt=0.2)`, luego `motor.verificar_fruta()`,
      luego `self._dibujar_crokis()`.
    - Reprogramar: `self._after_tick_id = self.root.after(200, self._tick_juego)`.
    - _Requisitos: 2.1, 9.2, 9.4_

  - [ ] 8.3 Implementar `_paso_ruta_automatica()`
    - Si `ruta_activa` está vacía o `game_over`: retornar sin reprogramar.
    - Extraer `(fila, col) = motor.ruta_activa.pop(0)`.
    - Determinar `dx = col - motor.px`, `dy = fila - motor.py` y llamar el método
      de movimiento correspondiente (`mover_derecha`, `mover_izquierda`, etc.).
    - Llamar `self._dibujar_crokis()`.
    - Reprogramar: `self._after_ruta_id = self.root.after(150, self._paso_ruta_automatica)`.
    - _Requisitos: 8.1, 8.2, 8.3, 8.4, 9.3_

  - [ ] 8.4 Implementar `_on_click_crokis(event)` para doble clic con A*
    - Importar `buscar_ruta_astar` y `MAPA` desde `logica_crokis`.
    - Verificar `event.dblclick`, `event.inaxes == self.ax_crokis`, límites y
      `MAPA[fila, col] != 1`.
    - Cancelar `_after_ruta_id` anterior si existe.
    - Calcular ruta con `buscar_ruta_astar(MAPA, inicio, destino)`.
    - Si ruta vacía: retornar. Si no: asignar `motor.ruta_activa = ruta[1:]`,
      dibujar y programar `_paso_ruta_automatica`.
    - _Requisitos: 7.1, 7.2, 7.3, 7.5, 7.6_

  - [ ]* 8.5 Escribir prueba de propiedad PBT-09: ruta activa termina correctamente
    - **Propiedad 9: Ruta activa termina correctamente**
    - Simular la ejecución completa de `_paso_ruta_automatica()` sin Tkinter
      (llamadas directas al motor), verificar que al final `ruta_activa == []`
      y `(motor.px, motor.py) == destino`.
    - **Valida: Requisitos 8.4, 8.5**

  - [ ]* 8.6 Escribir prueba de propiedad PBT-10: recolección de puntos consistente en ruta automática
    - **Propiedad 10: Recolección de puntos es consistente en ruta automática**
    - Para cada celda visitada durante la ruta, verificar que `puntos[ff, fc] == -1`
      y que el puntaje aumentó en 10, igual que con movimiento manual.
    - **Valida: Requisito 8.2**

  - [ ]* 8.7 Escribir prueba de propiedad PBT-04: colisión básica del jugador preservada
    - **Propiedad 4: Colisión básica del jugador preservada**
    - `@given(dx=st.integers(-1,1), dy=st.integers(-1,1))` con
      `assume(abs(dx)+abs(dy)==1)` y `assume(MAPA[ny,nx]==1)`.
    - Verificar que `mover(dx, dy)` retorna `False` y `px`/`py` no cambian.
    - **Valida: Requisitos 10.1, 2.5**

- [ ] 9. Actualizar `construir_menu_crokis()` y `reiniciar_crokis()` en `vista_gui.py`
  - [ ] 9.1 Conectar evento de doble clic e iniciar `_tick_juego()` en `construir_menu_crokis()`
    - Añadir `self.canvas_crokis_widget.mpl_connect("button_press_event", self._on_click_crokis)`
      junto al `mpl_connect` existente de `key_press_event`.
    - Al final de `construir_menu_crokis()`, después de `self._dibujar_crokis()`,
      añadir `self._after_tick_id = self.root.after(200, self._tick_juego)`.
    - _Requisitos: 7.1, 9.2_

  - [ ] 9.2 Actualizar `reiniciar_crokis()` para cancelar `after()` pendientes
    - Cancelar `_after_tick_id` y `_after_ruta_id` con `self.root.after_cancel()`
      si no son `None`, y ponerlos a `None`.
    - Llamar `self.motor_crokis.reiniciar()` y `self._dibujar_crokis()`.
    - Reprogramar `_tick_juego`: `self._after_tick_id = self.root.after(200, self._tick_juego)`.
    - _Requisitos: 3.4, 9.4, 10.5_

  - [ ] 9.3 Actualizar `_on_key_crokis()` para cancelar ruta activa al presionar tecla
    - Antes de procesar el movimiento manual, si `_after_ruta_id` no es `None`:
      cancelarlo, ponerlo a `None` y limpiar `motor.ruta_activa = []`.
    - _Requisitos: 3.3, 8.5_

  - [ ]* 9.4 Escribir prueba unitaria UT-10: detener timers al llegar a GAME_OVER
    - Simular GAME_OVER activando `motor.game_over = True`, llamar `_tick_juego()`
      y verificar que no se reprograma (el ID de `after` no cambia).
    - _Requisitos: 9.4_

- [ ] 10. Punto de control final — integración completa
  - Ejecutar todas las pruebas unitarias y PBT del proyecto.
  - Verificar manualmente que el juego arranca, los fantasmas se mueven, las pastillas
    de poder activan el modo azul, la fruta aparece cada 50 puntos, el doble clic
    calcula y recorre la ruta verde, y el botón "Reiniciar" restaura todo el estado.
  - Verificar que `canvas.draw_idle()` se usa en lugar de `canvas.draw()`.
  - Preguntar al usuario si hay dudas o ajustes finales.

---

## Notas

- Las tareas marcadas con `*` son opcionales y pueden omitirse para un MVP más rápido.
- Cada tarea referencia requisitos específicos de `requirements.md` para trazabilidad.
- Los puntos de control (tareas 2, 6 y 10) garantizan validación incremental.
- Las pruebas PBT usan `hypothesis` con `@settings(max_examples=100)`.
- La **Regla de Oro** (`if MAPA[ny, nx] == 1: return False`) nunca se modifica.
- `MAPA_IMAGEN` se genera una sola vez al importar el módulo para no recalcularla en cada frame.
- El orden de renderizado en `_dibujar_crokis()` es: imshow → etiquetas → puntos →
  pastillas → fruta → ruta → fantasmas → jugador → mensajes.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.4"] },
    { "id": 1, "tasks": ["1.2", "1.3", "1.5", "3.1"] },
    { "id": 2, "tasks": ["3.2", "4.1", "4.2", "4.3", "4.4"] },
    { "id": 3, "tasks": ["4.5", "4.6", "4.7", "4.8", "5.1", "5.2"] },
    { "id": 4, "tasks": ["5.3", "5.4", "7.1"] },
    { "id": 5, "tasks": ["7.2", "7.3"] },
    { "id": 6, "tasks": ["7.4", "8.1"] },
    { "id": 7, "tasks": ["8.2", "8.3", "8.4"] },
    { "id": 8, "tasks": ["8.5", "8.6", "8.7", "9.1", "9.2", "9.3"] },
    { "id": 9, "tasks": ["9.4"] }
  ]
}
```
