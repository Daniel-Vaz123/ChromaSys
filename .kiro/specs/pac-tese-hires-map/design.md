# Documento de Diseño: pac-tese-hires-map

## Visión General

Esta feature reemplaza el mapa de baja resolución (22 × 50) del minijuego PAC-TESE por un mapa de alta resolución (60 × 100) que representa fielmente la distribución geográfica del campus TESE, incluyendo formas orgánicas (glorieta circular, caminos diagonales) y huellas reales de todos los edificios. Simultáneamente, el renderizado se optimiza sustituyendo el bucle de hasta 1 100 `Rectangle` patches individuales por una llamada única a `ax.imshow()` para la estructura del mapa, reduciendo drásticamente el tiempo de redibujado.

La **Regla de Oro** del proyecto se respeta en su totalidad: la clase `MotorCrokis` y su lógica de colisiones (`if MAPA[ny, nx] == 1: return False`) permanecen **intactas**. Solo se modifica la función `_hacer_mapa()` en `logica_crokis.py` y el método `_dibujar_crokis()` en `vista_gui.py`.

---

## Arquitectura

```mermaid
graph TD
    A[logica_crokis.py] -->|exporta MAPA 60×100, EDIFICIOS, FILAS, COLS| B[vista_gui.py]
    A --> C[MotorCrokis]
    C -->|obtener_estado| B
    B -->|ax.imshow mapa_imagen| D[Matplotlib Figure]
    B -->|ax.scatter puntos| D
    B -->|ax.scatter jugador| D
    B -->|ax.text etiquetas| D
    D --> E[FigureCanvasTkAgg]
    E --> F[Ventana Tkinter]
```

### Flujo de datos en cada frame

```mermaid
sequenceDiagram
    participant U as Usuario (teclado)
    participant M as MotorCrokis
    participant V as _dibujar_crokis
    participant P as Matplotlib

    U->>M: mover_arriba/abajo/derecha/izquierda()
    M->>M: colisión MAPA[ny,nx]==1 ?
    M-->>V: obtener_estado() → {px, py, puntos, puntaje, terminado}
    V->>P: ax.imshow(MAPA_IMAGEN)
    V->>P: ax.scatter(puntos disponibles)
    V->>P: ax.scatter(jugador)
    V->>P: ax.text(etiquetas edificios)
    P-->>U: canvas.draw()
```

---

## Componentes e Interfaces

### Componente 1: `_hacer_mapa()` (logica_crokis.py)

**Propósito**: Construir la matriz numpy `int8` de 60 × 100 que codifica la estructura del campus TESE en alta resolución.

**Interfaz**:
```python
def _hacer_mapa() -> np.ndarray:
    """
    Retorna matriz shape=(60, 100), dtype=int8.
    0 = pasillo transitable (punto recolectable)
    1 = edificio / pared impenetrable
    """
```

**Responsabilidades**:
- Inicializar la matriz con ceros (todo transitable)
- Colocar bordes exteriores con `1`
- Dibujar bloques rectangulares de edificios con la función auxiliar `bloque(f0, f1, c0, c1)`
- Dibujar la glorieta circular con la función auxiliar `_anillo_circular()`
- Dibujar caminos diagonales con la función auxiliar `_diagonal()`
- Exportar las constantes `MAPA`, `FILAS=60`, `COLS=100`

### Componente 2: `EDIFICIOS` (logica_crokis.py)

**Propósito**: Lista de tuplas `(col_centro, fila_centro, texto)` para las etiquetas de cada edificio, ajustadas a la nueva resolución 60 × 100.

**Interfaz**:
```python
EDIFICIOS: list[tuple[float, float, str]]
# Ejemplo: (3.5, 9.0, "W\nAeronáutica")
```

### Componente 3: `_hacer_imagen_mapa()` (logica_crokis.py)

**Propósito**: Convertir `MAPA` en un array RGBA de forma `(60, 100, 4)` listo para `ax.imshow()`.

**Interfaz**:
```python
def _hacer_imagen_mapa(mapa: np.ndarray) -> np.ndarray:
    """
    Retorna array shape=(FILAS, COLS, 4), dtype=float32.
    Celdas con valor 1 → color pared (#1C2333 con borde neón simulado)
    Celdas con valor 0 → color fondo (#0A0A0A transparente)
    """
```

**Responsabilidades**:
- Mapear `mapa == 1` → color RGBA `(0.110, 0.137, 0.200, 1.0)` (≈ #1C2333)
- Mapear `mapa == 0` → color RGBA `(0.039, 0.039, 0.039, 1.0)` (≈ #0A0A0A)
- Retornar array float32 normalizado [0, 1]

> **Nota**: El efecto de borde neón (#00AEEF) se logra con `ax.imshow(..., interpolation='nearest')` y un contorno separado opcional; no requiere procesamiento píxel a píxel.

### Componente 4: `_dibujar_crokis()` (vista_gui.py)

**Propósito**: Renderizar un frame completo del minijuego usando la nueva API optimizada.

**Interfaz**:
```python
def _dibujar_crokis(self) -> None:
    """Renderiza mapa, puntos y jugador en self.ax_crokis."""
```

**Responsabilidades**:
- Llamar `ax.imshow(MAPA_IMAGEN, ...)` **una sola vez** para toda la estructura
- Llamar `ax.scatter()` para puntos recolectables disponibles
- Llamar `ax.scatter()` para el jugador (aura + cuerpo)
- Llamar `ax.text()` para etiquetas de edificios
- Actualizar etiquetas Tkinter de puntaje

---

## Modelos de Datos

### Matriz del Mapa (MAPA)

```python
MAPA: np.ndarray  # shape=(60, 100), dtype=int8
# Valores:
#   0 → pasillo transitable
#   1 → edificio / pared
```

**Reglas de validación**:
- `MAPA.shape == (60, 100)`
- `MAPA.dtype == np.int8`
- `MAPA[0, :] == 1` (borde superior)
- `MAPA[59, :] == 1` (borde inferior)
- `MAPA[:, 0] == 1` (borde izquierdo)
- `MAPA[:, 99] == 1` (borde derecho)
- Al menos un pasillo continuo conecta la posición inicial del jugador con todos los puntos recolectables

### Imagen del Mapa (MAPA_IMAGEN)

```python
MAPA_IMAGEN: np.ndarray  # shape=(60, 100, 4), dtype=float32
# Canal 4 = RGBA, valores en [0.0, 1.0]
```

### Estado del Motor

```python
estado: dict = {
    "px":        int,    # columna del jugador [0, 99]
    "py":        int,    # fila del jugador [0, 59]
    "direccion": str,    # 'up' | 'down' | 'left' | 'right'
    "puntos":    np.ndarray,  # shape=(60,100), dtype=int8; 0=disponible, -1=recolectado, 1=pared
    "puntaje":   int,
    "terminado": bool,
}
```

---

## Diseño Detallado de la Matriz 60 × 100

### Distribución Geográfica

```
ZONA NORTE (filas 1-18):
  Aeronáutica:          filas 1-10,  cols 1-6
  Biblioteca Digital:   filas 1-10,  cols 8-16
  Sistemas Comp.:       filas 1-10,  cols 18-26
  Gimnasio:             filas 1-10,  cols 28-34
  Cancha:               filas 1-10,  cols 36-44
  Centro de Cómputo:    filas 1-10,  cols 46-54
  Hangar (enorme):      filas 1-22,  cols 60-98

AVENIDA PRINCIPAL (filas 19-22): pasillo horizontal de 4 celdas de ancho

GLORIETA CENTRAL (filas 23-30, cols 40-55):
  Anillo de 0s simulando un círculo (radio ~4 celdas)
  Centro aproximado: fila 26, col 47

ZONA CENTRAL (filas 31-44):
  Gestión:              filas 31-40, cols 1-6
  Labs Pesados:         filas 31-40, cols 8-16
  Mecatrónica:          filas 31-40, cols 18-24
  Dirección Académica:  filas 31-40, cols 26-32
  Laboratorios:         filas 31-40, cols 34-42
  Electrónica y Sist.:  filas 31-40, cols 44-54
  Talleres/Almacenes:   filas 31-40, cols 56-98

PASILLO MEDIO (filas 45-48): pasillo horizontal de 4 celdas de ancho

ZONA SUR (filas 49-58):
  Idiomas:              filas 49-58, cols 1-6
  Contaduría:           filas 49-58, cols 8-12
  C. Información:       filas 49-58, cols 14-18
  Gobierno:             filas 49-58, cols 20-28
  Vinculación:          filas 49-58, cols 30-36
  Registro:             filas 49-58, cols 38-42
  Química:              filas 49-58, cols 44-50
  Bioquímica:           filas 49-58, cols 52-58
  Física:               filas 49-58, cols 60-66
  Matemáticas:          filas 49-58, cols 68-74
  Servicios/Estac.:     filas 49-58, cols 76-98

PASILLOS VERTICALES (cols 7, 17, 27, 35, 43, 55, 59):
  Conectan zonas norte, central y sur de arriba a abajo
```

### Glorieta Central — Algoritmo de Anillo

La glorieta se construye como un anillo de celdas `0` (pasillo) dentro de una zona que de otro modo sería `1` (pared). El algoritmo usa la ecuación de círculo discreta:

```pascal
PROCEDURE _anillo_circular(mapa, fila_c, col_c, radio_ext, radio_int)
  INPUT: mapa (matriz), centro (fila_c, col_c), radios exterior e interior
  OUTPUT: mapa modificado in-place

  SEQUENCE
    // Primero rellenar el disco exterior con 1 (pared)
    FOR df ← -radio_ext TO radio_ext DO
      FOR dc ← -radio_ext TO radio_ext DO
        IF df² + dc² ≤ radio_ext² THEN
          mapa[fila_c + df, col_c + dc] ← 1
        END IF
      END FOR
    END FOR

    // Luego excavar el anillo interior con 0 (pasillo)
    FOR df ← -radio_ext TO radio_ext DO
      FOR dc ← -radio_ext TO radio_ext DO
        dist² ← df² + dc²
        IF radio_int² ≤ dist² ≤ radio_ext² THEN
          mapa[fila_c + df, col_c + dc] ← 0
        END IF
      END FOR
    END FOR
  END SEQUENCE
END PROCEDURE
```

Parámetros concretos: `fila_c=26, col_c=47, radio_ext=4, radio_int=2`

### Caminos Diagonales — Algoritmo

```pascal
PROCEDURE _diagonal(mapa, f0, c0, longitud, df, dc)
  INPUT: punto de inicio (f0, c0), longitud de pasos, dirección (df, dc) ∈ {(1,1),(1,-1),(-1,1),(-1,-1)}
  OUTPUT: mapa modificado in-place

  SEQUENCE
    f ← f0
    c ← c0
    FOR paso ← 0 TO longitud - 1 DO
      IF 0 ≤ f < FILAS AND 0 ≤ c < COLS THEN
        mapa[f, c] ← 0   // abrir pasillo diagonal
      END IF
      f ← f + df
      c ← c + dc
    END FOR
  END SEQUENCE
END PROCEDURE
```

---

## Algoritmo de Renderizado Optimizado

### Antes (lento)

```pascal
// O(FILAS × COLS) patches individuales
FOR fila ← 0 TO FILAS-1 DO
  FOR col ← 0 TO COLS-1 DO
    IF MAPA[fila, col] == 1 THEN
      ax.add_patch(Rectangle(...))   // hasta 6000 objetos
    END IF
  END FOR
END FOR
```

### Después (optimizado)

```pascal
PROCEDURE _dibujar_crokis(self)
  SEQUENCE
    ax.clear()
    ax.set_facecolor("#0A0A0A")

    // 1. Estructura del mapa — UNA sola llamada
    ax.imshow(MAPA_IMAGEN,
              extent=[-0.5, COLS-0.5, FILAS-0.5, -0.5],
              origin='upper',
              interpolation='nearest',
              zorder=1)

    // 2. Etiquetas de edificios
    FOR (col_c, fila_c, nombre) IN EDIFICIOS DO
      ax.text(col_c, fila_c, nombre, color="#00AEEF", ...)
    END FOR

    // 3. Puntos recolectables — scatter vectorizado
    pts_coords ← [(c, f) FOR f,c IN indices WHERE puntos[f,c] == 0]
    ax.scatter(pts_x, pts_y, s=8, color="#FFD700", zorder=4)

    // 4. Jugador
    ax.scatter([px], [py], s=320, color="#FF3333", alpha=0.25, zorder=5)  // aura
    ax.scatter([px], [py], s=120, color="#FF3333", marker=flecha, zorder=6)

    // 5. Mensaje de victoria (condicional)
    IF terminado THEN
      ax.text(COLS/2, FILAS/2, "¡CAMPUS CONQUISTADO!", ...)
    END IF

    canvas.draw()
  END SEQUENCE
END PROCEDURE
```

**Complejidad**: O(1) para la estructura del mapa (imshow), O(puntos_disponibles) para scatter.

---

## Esquema de Color

| Elemento | Color | Hex |
|---|---|---|
| Fondo / pasillo | Negro profundo | `#0A0A0A` |
| Paredes / edificios | Azul oscuro | `#1C2333` |
| Bordes neón | Cian neón | `#00AEEF` |
| Puntos recolectables | Amarillo dorado | `#FFD700` |
| Jugador | Rojo neón | `#FF3333` |
| Etiquetas | Cian neón | `#00AEEF` |

---

## Manejo de Errores

### Escenario 1: Posición inicial del jugador en pared

**Condición**: `MAPA[py_inicial, px_inicial] == 1` tras reconstruir el mapa  
**Respuesta**: La posición inicial se define en `MotorCrokis.__init__` como `px=4, py=21` (avenida principal, garantizada como pasillo)  
**Recuperación**: Si se cambia la posición inicial, se debe verificar que `MAPA[py, px] == 0`

### Escenario 2: Coordenadas de etiqueta fuera de rango

**Condición**: `col_c` o `fila_c` en `EDIFICIOS` fuera de `[0, COLS-1]` o `[0, FILAS-1]`  
**Respuesta**: Matplotlib simplemente no renderiza el texto fuera del viewport; no lanza excepción  
**Recuperación**: Validar coordenadas en pruebas unitarias

### Escenario 3: Mapa sin pasillos conectados

**Condición**: El jugador queda encerrado sin acceso a todos los puntos  
**Respuesta**: El juego sigue funcionando pero `juego_terminado()` nunca retorna `True`  
**Recuperación**: Verificar conectividad con BFS desde la posición inicial durante desarrollo

---

## Estrategia de Pruebas

### Pruebas Unitarias

- Verificar `MAPA.shape == (60, 100)` y `MAPA.dtype == np.int8`
- Verificar bordes exteriores todos en `1`
- Verificar que la posición inicial del jugador `(px=4, py=21)` sea `0` en el mapa
- Verificar que `MAPA_IMAGEN.shape == (60, 100, 4)` y valores en `[0.0, 1.0]`
- Verificar que cada edificio en `EDIFICIOS` tenga coordenadas dentro del rango del mapa

### Pruebas Basadas en Propiedades

Ver sección **Propiedades de Corrección** más abajo.

### Pruebas de Integración

- Instanciar `MotorCrokis` con el nuevo mapa y verificar que `mover_derecha()` funciona desde la posición inicial
- Verificar que `_dibujar_crokis()` no lanza excepciones con el nuevo mapa

---

## Consideraciones de Rendimiento

- **imshow vs patches**: `ax.imshow()` delega el renderizado a una textura GPU/CPU única. Con 60 × 100 = 6 000 celdas, el ahorro es de ~3 000–5 000 objetos Matplotlib eliminados por frame.
- **scatter vectorizado**: Construir las listas `pts_x`, `pts_y` con list comprehension es O(n) pero se ejecuta en Python puro; para 6 000 celdas es despreciable (<1 ms).
- **ax.clear()**: Limpiar el eje en cada frame es necesario para actualizar puntos y jugador. El costo de `imshow` es constante y bajo.

---

## Consideraciones de Seguridad

No aplica (aplicación de escritorio local sin red ni persistencia de datos externos).

---

## Dependencias

| Librería | Versión mínima | Uso |
|---|---|---|
| `numpy` | 1.21 | Matriz del mapa, operaciones vectorizadas |
| `matplotlib` | 3.5 | `imshow`, `scatter`, `text`, `FigureCanvasTkAgg` |
| `tkinter` | stdlib | Ventana principal, widgets |

---

## Propiedades de Corrección

*Una propiedad es una característica o comportamiento que debe mantenerse verdadero en todas las ejecuciones válidas del sistema — esencialmente, una afirmación formal sobre lo que el sistema debe hacer. Las propiedades sirven como puente entre las especificaciones legibles por humanos y las garantías de corrección verificables por máquina.*

### Propiedad 1: Dimensiones y tipo del mapa

*Para cualquier* invocación de `_hacer_mapa()`, la matriz resultante debe tener exactamente `shape == (60, 100)` y `dtype == np.int8`.

**Valida: Requisitos 1.1, 6.1**

### Propiedad 2: Solo valores binarios en el mapa

*Para cualquier* celda `(f, c)` del mapa generado por `_hacer_mapa()`, el valor debe ser exactamente `0` o `1`; no existen valores intermedios, negativos ni mayores que 1.

**Valida: Requisito 1.2**

### Propiedad 3: Bordes siempre impenetrables

*Para cualquier* mapa generado por `_hacer_mapa()`, todas las celdas del borde exterior (fila 0, fila 59, columna 0, columna 99) deben tener valor `1`.

**Valida: Requisito 1.3**

### Propiedad 4: Colisiones preservadas por el motor

*Para cualquier* estado del motor `MotorCrokis` y cualquier dirección de movimiento, si la celda destino `(nx, ny)` satisface `MAPA[ny, nx] == 1`, entonces `mover()` debe retornar `False` y los valores `self.px` y `self.py` no deben cambiar.

**Valida: Requisitos 1.5, 6.3**

### Propiedad 5: Edificios correctamente marcados como paredes

*Para cualquier* edificio definido en la lista de bloques de `_hacer_mapa()`, todas las celdas dentro de su rango rectangular `[f0:f1+1, c0:c1+1]` deben tener valor `1` en el mapa resultante.

**Valida: Requisito 2.1**

### Propiedad 6: Pasillos horizontales y verticales no sobreescritos

*Para cualquier* celda que pertenezca a los pasillos horizontales (filas 19-22 y 45-48) o a los pasillos verticales (columnas 7, 17, 27, 35, 43, 55, 59) en las zonas de conexión, el valor en el mapa final debe ser `0` (no sobreescrito por ningún edificio).

**Valida: Requisitos 2.4, 2.5, 2.6, 2.7**

### Propiedad 7: Correspondencia bidireccional imagen-mapa

*Para cualquier* mapa `M` generado por `_hacer_mapa()` y su imagen `I = _hacer_imagen_mapa(M)`: si `M[f,c] == 1` entonces `I[f,c]` debe ser el color RGBA de pared (`#1C2333`), y si `M[f,c] == 0` entonces `I[f,c]` debe ser el color RGBA de fondo (`#0A0A0A`). La correspondencia es completa y sin excepciones.

**Valida: Requisitos 3.1, 3.2, 3.3**

### Propiedad 8: Imagen RGBA en rango y forma válidos

*Para cualquier* imagen generada por `_hacer_imagen_mapa()`, el array debe tener `shape == (60, 100, 4)`, `dtype == float32`, y todos sus valores deben estar en el rango cerrado `[0.0, 1.0]`.

**Valida: Requisito 3.1**

### Propiedad 9: Reinicio restaura estado inicial completo

*Para cualquier* secuencia de movimientos aplicada a una instancia de `MotorCrokis`, después de llamar `reiniciar()`, el estado debe ser idéntico al estado inicial: `px == 4`, `py == 21`, `puntaje == 0`, y `puntos` es una copia fresca de `MAPA` con la celda inicial marcada como recolectada.

**Valida: Requisitos 6.2, 6.4**

### Propiedad 10: Etiquetas de edificios dentro del rango del mapa

*Para cualquier* tupla `(col_c, fila_c, texto)` en la lista `EDIFICIOS`, las coordenadas deben satisfacer `0 <= col_c < 100` y `0 <= fila_c < 60`.

**Valida: Requisito 5.1**
