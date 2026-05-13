# Plan de Implementación: pac-tese-hires-map

## Visión General

Implementar el mapa de alta resolución (60 × 100) del campus TESE para el minijuego PAC-TESE, incluyendo formas orgánicas (glorieta, diagonales), huellas reales de edificios y renderizado optimizado con `ax.imshow()`. La implementación se divide en dos archivos: `logica_crokis.py` (construcción del mapa) y `vista_gui.py` (renderizado optimizado).

**Lenguaje de implementación**: Python (con numpy y matplotlib, ya presentes en el proyecto).

---

## Tareas

- [ ] 1. Preparar estructura auxiliar en `logica_crokis.py`
  - Agregar las funciones auxiliares `_anillo_circular(mapa, fila_c, col_c, radio_ext, radio_int)` y `_diagonal(mapa, f0, c0, longitud, df, dc)` antes de `_hacer_mapa()`
  - `_anillo_circular`: primero rellena el disco exterior con `1`, luego excava el anillo con `0` usando la ecuación `radio_int² ≤ df²+dc² ≤ radio_ext²`
  - `_diagonal`: recorre `longitud` pasos avanzando `(df, dc)` simultáneamente, poniendo `0` en cada celda válida
  - Ambas funciones deben verificar límites `0 ≤ f < FILAS` y `0 ≤ c < COLS` antes de escribir
  - _Requisitos: 2.2, 2.3_

- [ ] 2. Reescribir `_hacer_mapa()` con la nueva matriz 60 × 100
  - [ ] 2.1 Inicializar la matriz y colocar bordes exteriores
    - Crear `m = np.zeros((60, 100), dtype=np.int8)`
    - Asignar `m[0,:] = 1`, `m[59,:] = 1`, `m[:,0] = 1`, `m[:,99] = 1`
    - _Requisitos: 1.1, 1.2, 1.3_

  - [ ] 2.2 Dibujar bloques de la Zona Norte (filas 1-18)
    - Aeronáutica: `bloque(1, 10, 1, 6)`
    - Biblioteca Digital: `bloque(1, 10, 8, 16)`
    - Sistemas Computacionales: `bloque(1, 10, 18, 26)`
    - Gimnasio: `bloque(1, 10, 28, 34)`
    - Cancha: `bloque(1, 10, 36, 44)`
    - Centro de Cómputo: `bloque(1, 10, 46, 54)`
    - Hangar (enorme): `bloque(1, 22, 60, 98)`
    - _Requisitos: 2.1_

  - [ ] 2.3 Dibujar bloques de la Zona Central (filas 31-44)
    - Gestión: `bloque(31, 40, 1, 6)`
    - Labs Pesados: `bloque(31, 40, 8, 16)`
    - Mecatrónica: `bloque(31, 40, 18, 24)`
    - Dirección Académica: `bloque(31, 40, 26, 32)`
    - Laboratorios: `bloque(31, 40, 34, 42)`
    - Electrónica y Sistemas: `bloque(31, 40, 44, 54)`
    - Talleres/Almacenes: `bloque(31, 40, 56, 98)`
    - _Requisitos: 2.1_

  - [ ] 2.4 Dibujar bloques de la Zona Sur (filas 49-58)
    - Idiomas: `bloque(49, 58, 1, 6)`
    - Contaduría: `bloque(49, 58, 8, 12)`
    - Centro de Información: `bloque(49, 58, 14, 18)`
    - Gobierno: `bloque(49, 58, 20, 28)`
    - Vinculación: `bloque(49, 58, 30, 36)`
    - Registro: `bloque(49, 58, 38, 42)`
    - Química: `bloque(49, 58, 44, 50)`
    - Bioquímica: `bloque(49, 58, 52, 58)`
    - Física: `bloque(49, 58, 60, 66)`
    - Matemáticas: `bloque(49, 58, 68, 74)`
    - Servicios/Estacionamiento: `bloque(49, 58, 76, 98)`
    - _Requisitos: 2.1_

  - [ ] 2.5 Dibujar glorieta central y caminos diagonales
    - Llamar `_anillo_circular(m, 26, 47, 4, 2)` para la glorieta frente a Electrónica
    - Llamar `_diagonal(m, 19, 56, 8, 1, 1)` para diagonal noreste (conecta avenida con zona hangar)
    - Llamar `_diagonal(m, 19, 58, 8, 1, -1)` para diagonal noroeste (conecta avenida con zona central)
    - _Requisitos: 2.2, 2.3_

  - [ ] 2.6 Verificar que los pasillos horizontales y verticales no estén sobreescritos
    - Las filas 19-22 (avenida principal) deben quedar como `0` en las columnas que no son Hangar
    - Las filas 45-48 (pasillo medio) deben quedar como `0` en toda su extensión
    - Las columnas 7, 17, 27, 35, 43, 55, 59 deben tener `0` en las filas de conexión entre zonas
    - Si algún bloque sobreescribió un pasillo, ajustar los rangos de los bloques para dejar un pasillo de al menos 1 celda
    - _Requisitos: 2.4, 2.5, 2.6, 2.7_

  - [ ]* 2.7 Escribir prueba de propiedad: dimensiones y valores binarios del mapa
    - **Propiedad 1: Dimensiones y tipo del mapa**
    - **Valida: Requisitos 1.1, 6.1**
    - Verificar `MAPA.shape == (60, 100)` y `MAPA.dtype == np.int8`
    - **Propiedad 2: Solo valores binarios en el mapa**
    - **Valida: Requisito 1.2**
    - Verificar `np.all((MAPA == 0) | (MAPA == 1))`

  - [ ]* 2.8 Escribir prueba de propiedad: bordes impenetrables
    - **Propiedad 3: Bordes siempre impenetrables**
    - **Valida: Requisito 1.3**
    - Verificar que `MAPA[0,:]`, `MAPA[59,:]`, `MAPA[:,0]`, `MAPA[:,99]` sean todos `1`

  - [ ]* 2.9 Escribir prueba de propiedad: edificios correctamente marcados
    - **Propiedad 5: Edificios correctamente marcados como paredes**
    - **Valida: Requisito 2.1**
    - Para cada bloque de edificio definido, verificar que todas las celdas en `[f0:f1+1, c0:c1+1]` sean `1`

  - [ ]* 2.10 Escribir prueba de propiedad: pasillos no sobreescritos
    - **Propiedad 6: Pasillos horizontales y verticales no sobreescritos**
    - **Valida: Requisitos 2.4, 2.5, 2.6, 2.7**
    - Verificar que las celdas de los pasillos horizontales (filas 19-22, 45-48) y verticales (cols 7, 17, 27, 35, 43, 55, 59) sean `0` en el mapa final

- [ ] 3. Punto de control — Verificar la lógica del mapa
  - Asegurarse de que todas las pruebas de propiedades del mapa pasen. Preguntar al usuario si hay dudas sobre la distribución geográfica antes de continuar.

- [ ] 4. Actualizar constantes `FILAS`, `COLS`, `EDIFICIOS` y `MAPA_IMAGEN` en `logica_crokis.py`
  - [ ] 4.1 Actualizar constantes de dimensión y posición inicial
    - Cambiar `FILAS, COLS = MAPA.shape` (resultará en `60, 100` automáticamente)
    - Actualizar `MotorCrokis.__init__`: cambiar `self.py = 4` a `self.py = 21` (avenida principal en el nuevo mapa)
    - Actualizar `MotorCrokis.reiniciar()`: cambiar `self.py = 4` a `self.py = 21`
    - _Requisitos: 1.4, 1.6, 6.4_

  - [ ] 4.2 Reescribir la lista `EDIFICIOS` con coordenadas para la resolución 60 × 100
    - Zona Norte (fila centro ≈ 5.5): Aeronáutica `(3.5, 5.5)`, Biblioteca `(12.0, 5.5)`, Sistemas `(22.0, 5.5)`, Gimnasio `(31.0, 5.5)`, Cancha `(40.0, 5.5)`, Cómputo `(50.0, 5.5)`, Hangar `(79.0, 11.5)`
    - Zona Central (fila centro ≈ 35.5): Gestión `(3.5, 35.5)`, Labs `(12.0, 35.5)`, Mecatrónica `(21.0, 35.5)`, Dir.Acad `(29.0, 35.5)`, Laboratorios `(38.0, 35.5)`, Electrónica `(49.0, 35.5)`, Talleres `(77.0, 35.5)`
    - Zona Sur (fila centro ≈ 53.5): Idiomas `(3.5, 53.5)`, Contaduría `(10.0, 53.5)`, C.Info `(16.0, 53.5)`, Gobierno `(24.0, 53.5)`, Vinculación `(33.0, 53.5)`, Registro `(40.0, 53.5)`, Química `(47.0, 53.5)`, Bioquímica `(55.0, 53.5)`, Física `(63.0, 53.5)`, Matemáticas `(71.0, 53.5)`, Servicios `(87.0, 53.5)`
    - _Requisitos: 5.1, 5.2_

  - [ ] 4.3 Implementar `_hacer_imagen_mapa(mapa)` en `logica_crokis.py`
    - Crear array `imagen = np.zeros((FILAS, COLS, 4), dtype=np.float32)`
    - Color pared `#1C2333` → RGBA `(0.1098, 0.1373, 0.2000, 1.0)`: asignar donde `mapa == 1`
    - Color fondo `#0A0A0A` → RGBA `(0.0392, 0.0392, 0.0392, 1.0)`: asignar donde `mapa == 0`
    - Exportar `MAPA_IMAGEN = _hacer_imagen_mapa(MAPA)` como constante de módulo
    - _Requisitos: 3.1, 3.2, 3.3, 4.2_

  - [ ]* 4.4 Escribir prueba de propiedad: imagen RGBA válida
    - **Propiedad 8: Imagen RGBA en rango y forma válidos**
    - **Valida: Requisito 3.1**
    - Verificar `MAPA_IMAGEN.shape == (60, 100, 4)`, `dtype == float32`, `np.all((MAPA_IMAGEN >= 0.0) & (MAPA_IMAGEN <= 1.0))`

  - [ ]* 4.5 Escribir prueba de propiedad: correspondencia bidireccional imagen-mapa
    - **Propiedad 7: Correspondencia bidireccional imagen-mapa**
    - **Valida: Requisitos 3.1, 3.2, 3.3**
    - Para todas las celdas con `MAPA[f,c] == 1`, verificar que `MAPA_IMAGEN[f,c]` sea el color de pared
    - Para todas las celdas con `MAPA[f,c] == 0`, verificar que `MAPA_IMAGEN[f,c]` sea el color de fondo

  - [ ]* 4.6 Escribir prueba de propiedad: etiquetas dentro del rango
    - **Propiedad 10: Etiquetas de edificios dentro del rango del mapa**
    - **Valida: Requisito 5.1**
    - Para cada `(col_c, fila_c, texto)` en `EDIFICIOS`, verificar `0 <= col_c < 100` y `0 <= fila_c < 60`

- [ ] 5. Punto de control — Verificar constantes y datos del módulo
  - Asegurarse de que todas las pruebas de propiedades de imagen y etiquetas pasen. Preguntar al usuario si hay dudas.

- [ ] 6. Reescribir `_dibujar_crokis()` en `vista_gui.py` con renderizado optimizado
  - [ ] 6.1 Reemplazar el bucle de patches por `ax.imshow()`
    - Eliminar el bloque `for fila in range(FILAS): for col in range(COLS): if MAPA[...] == 1: ax.add_patch(Rectangle(...))`
    - Agregar `from logica_crokis import MAPA_IMAGEN` al import existente
    - Agregar llamada: `ax.imshow(MAPA_IMAGEN, extent=[-0.5, COLS-0.5, FILAS-0.5, -0.5], origin='upper', interpolation='nearest', zorder=1, aspect='auto')`
    - Mantener `ax.set_xlim(-0.5, COLS-0.5)`, `ax.set_ylim(FILAS-0.5, -0.5)`, `ax.set_aspect('equal')`, `ax.set_axis_off()`
    - _Requisitos: 3.4, 3.7, 4.1_

  - [ ] 6.2 Actualizar renderizado de puntos recolectables
    - Mantener la lógica de `ax.scatter()` para puntos donde `puntos[f,c] == 0`
    - Reducir el tamaño del marcador de `s=18` a `s=8` para adaptarse a la mayor densidad de celdas
    - _Requisitos: 3.5, 4.3_

  - [ ] 6.3 Actualizar renderizado del jugador
    - Mantener el marcador de flecha y el aura sin cambios funcionales
    - Verificar que los tamaños `s=320` (aura) y `s=120` (cuerpo) sean visibles en la nueva resolución; ajustar si es necesario
    - _Requisitos: 3.6, 4.4_

  - [ ] 6.4 Actualizar etiquetas de edificios con el nuevo fontsize
    - Cambiar `fontsize=5.5` a `fontsize=5` para adaptarse a la mayor densidad del mapa 60 × 100
    - Mantener `color="#00AEEF"`, `ha='center'`, `va='center'`, `fontweight='bold'`
    - _Requisitos: 5.3, 5.4, 4.5_

  - [ ]* 6.5 Escribir prueba de integración: `_dibujar_crokis` no lanza excepciones
    - Instanciar `MotorCrokis` con el nuevo mapa
    - Crear una figura Matplotlib de prueba
    - Llamar `_dibujar_crokis()` y verificar que no lanza excepciones
    - Llamar `mover_derecha()` y `_dibujar_crokis()` nuevamente para verificar actualización de estado
    - _Requisitos: 3.4, 3.5, 3.6, 6.3_

- [ ] 7. Verificar compatibilidad completa con `MotorCrokis`
  - [ ] 7.1 Verificar posición inicial y colisiones con el nuevo mapa
    - Instanciar `MotorCrokis()` y verificar `motor.px == 4`, `motor.py == 21`
    - Verificar `MAPA[21, 4] == 0` (posición inicial es pasillo)
    - Intentar mover hacia una celda de pared conocida y verificar que retorna `False`
    - _Requisitos: 1.4, 1.5_

  - [ ]* 7.2 Escribir prueba de propiedad: colisiones preservadas
    - **Propiedad 4: Colisiones preservadas por el motor**
    - **Valida: Requisitos 1.5, 6.3**
    - Para múltiples posiciones adyacentes a paredes en el nuevo mapa, verificar que `mover()` retorna `False` y la posición no cambia

  - [ ]* 7.3 Escribir prueba de propiedad: reinicio restaura estado inicial
    - **Propiedad 9: Reinicio restaura estado inicial completo**
    - **Valida: Requisitos 6.2, 6.4**
    - Realizar una secuencia de movimientos válidos, llamar `reiniciar()`, verificar `px==4`, `py==21`, `puntaje==0`, y que `puntos` es copia fresca de `MAPA`

- [ ] 8. Punto de control final — Verificar integración completa
  - Asegurarse de que todas las pruebas pasen (propiedades e integración). Verificar visualmente que el mapa se renderiza correctamente en la aplicación. Preguntar al usuario si hay ajustes de coordenadas de etiquetas o tamaños de marcadores necesarios.

---

## Notas

- Las tareas marcadas con `*` son opcionales y pueden omitirse para una implementación más rápida (MVP)
- Cada tarea referencia requisitos específicos para trazabilidad
- Los puntos de control garantizan validación incremental
- La **Regla de Oro** se respeta: `MotorCrokis.mover()` y la lógica de colisiones no se modifican; solo se actualiza `self.py` en `__init__` y `reiniciar()` para la nueva posición inicial
- El orden de las tareas garantiza que nunca haya código huérfano: primero se construye el mapa, luego las constantes derivadas, finalmente el renderizador que las consume
