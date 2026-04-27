# Importar las bibliotecas matemáticas necesarias
import numpy as np
import math

# Defino la clase principal para el manejo de geometría y álgebra lineal en 3D
class MotorGeometria3D:
    def __init__(self):
        # Inicializo la matriz de vértices. 
        # mi matriz será de 4 filas por N columnas (X, Y, Z, W).
        self.vertices = None
        self.aristas = []
        self.historial = []

    # Guardo una copia de la matriz actual en el historial para permitir deshacer cambios
    def guardar_estado(self):
        if self.vertices is not None:
            self.historial.append(self.vertices.copy())
            if len(self.historial) > 15:
                self.historial.pop(0)

    # Restauro la matriz de vértices a su estado inmediatamente anterior
    def deshacer(self):
        if len(self.historial) > 0:
            self.vertices = self.historial.pop()
            return True
        return False

    # Borro la matriz actual para comenzar a dibujar figuras desde cero en el Modo Libre
    def limpiar_espacio(self):
        self.guardar_estado()
        self.vertices = None
        self.aristas = []

    # Inyecto una nueva coordenada manual al espacio y la conecto con el punto anterior
    def agregar_punto_libre(self, x, y, z):
        self.guardar_estado()
        # Construyo el vector columna homogéneo para la nueva coordenada (4x1)
        nuevo_punto = np.array([[x], [y], [z], [1.0]])
        
        # Si el espacio está vacío, inicializo la matriz con este primer vector
        if self.vertices is None:
            self.vertices = nuevo_punto
            self.aristas = []
        else:
            # Si ya existen puntos, concateno la matriz (agrego una columna a la derecha con hstack)
            idx_nuevo = self.vertices.shape[1]
            self.vertices = np.hstack((self.vertices, nuevo_punto))
            # Genero una arista para unir el punto anterior con el que acabo de crear para el trazo continuo
            self.aristas.append((idx_nuevo - 1, idx_nuevo))

    # Genero la matriz de vértices y las aristas para un cubo centrado 
    def generar_cubo(self, lado=100):
        self.guardar_estado()
        r = lado / 2.0
        
        # Defino los 8 vértices del cubo agregando el factor W=1 para la homogeneidad (x, y, z, 1)
        puntos = [
            [-r, -r, -r, 1], [ r, -r, -r, 1], [ r,  r, -r, 1], [-r,  r, -r, 1], 
            [-r, -r,  r, 1], [ r, -r,  r, 1], [ r,  r,  r, 1], [-r,  r,  r, 1]  
        ]
        
        # Transpongo la lista de puntos para convertirla en mi matriz operativa de 4xN
        self.vertices = np.array(puntos).T
        
        self.aristas = [
            (0,1), (1,2), (2,3), (3,0), 
            (4,5), (5,6), (6,7), (7,4), 
            (0,4), (1,5), (2,6), (3,7)  
        ]

    # Genero la matriz de vértices y las aristas para una pirámide de base cuadrada
    def generar_piramide(self, base=100, altura=120):
        self.guardar_estado()
        r = base / 2.0
        z_base = -altura / 2.0
        z_punta = altura / 2.0
        
        # Defino los 5 vértices agregando el factor W=1
        puntos = [
            [-r, -r, z_base, 1], [r, -r, z_base, 1], 
            [r,   r, z_base, 1], [-r, r, z_base, 1],
            [ 0,  0, z_punta, 1] 
        ]
        
        self.vertices = np.array(puntos).T
        
        self.aristas = [
            (0,1), (1,2), (2,3), (3,0), 
            (0,4), (1,4), (2,4), (3,4)  
        ]

    # Método central para aplicar el álgebra lineal de las transformaciones 3D
    def aplicar_transformacion_3d(self, matriz_4x4):
        if self.vertices is not None:
            self.guardar_estado()
            # Utilizo la función 'dot' de NumPy para ejecutar el producto punto.
            # Multiplico mi matriz de transformación afín (4x4) por mi matriz de vértices actual (4xN).
            # El resultado sobrescribe mis vértices con las nuevas coordenadas espaciales.
            self.vertices = np.dot(matriz_4x4, self.vertices)

    # Genero y aplico mi matriz de traslación afín en R3
    def trasladar_3d(self, tx, ty, tz):
        # Defino una matriz de 4x4. Los factores de desplazamiento se colocan en la última columna.
        matriz = np.array([
            [1, 0, 0, tx],
            [0, 1, 0, ty],
            [0, 0, 1, tz],
            [0, 0, 0,  1]
        ])
        self.aplicar_transformacion_3d(matriz)

    # Genero y aplico mi matriz de escalamiento afín en R3
    def escalar_3d(self, sx, sy, sz):
        # Defino una matriz de 4x4. Los factores de escala se sitúan en la diagonal principal.
        matriz = np.array([
            [sx,  0,  0, 0],
            [ 0, sy,  0, 0],
            [ 0,  0, sz, 0],
            [ 0,  0,  0, 1]
        ])
        self.aplicar_transformacion_3d(matriz)

    # Genero y aplico mi matriz de rotación sobre el eje X (Cabeceo / Pitch)
    def rotar_x(self, angulo_grados):
        rad = math.radians(angulo_grados)
        c, s = math.cos(rad), math.sin(rad)
        # El eje X (fila 0, col 0) se mantiene en 1 para fungir como pivote inmóvil.
        matriz = np.array([
            [1,  0,  0, 0],
            [0,  c, -s, 0],
            [0,  s,  c, 0],
            [0,  0,  0, 1]
        ])
        self.aplicar_transformacion_3d(matriz)

    # Genero y aplico mi matriz de rotación sobre el eje Y (Guiñada / Yaw)
    def rotar_y(self, angulo_grados):
        rad = math.radians(angulo_grados)
        c, s = math.cos(rad), math.sin(rad)
        # El eje Y (fila 1, col 1) se mantiene en 1 para fungir como pivote inmóvil.
        matriz = np.array([
            [ c,  0,  s, 0],
            [ 0,  1,  0, 0],
            [-s,  0,  c, 0],
            [ 0,  0,  0, 1]
        ])
        self.aplicar_transformacion_3d(matriz)

    # Genero y aplico mi matriz de rotación sobre el eje Z (Alabeo / Roll)
    def rotar_z(self, angulo_grados):
        rad = math.radians(angulo_grados)
        c, s = math.cos(rad), math.sin(rad)
        # El eje Z (fila 2, col 2) se mantiene en 1 para fungir como pivote inmóvil.
        matriz = np.array([
            [c, -s, 0, 0],
            [s,  c, 0, 0],
            [0,  0, 1, 0],
            [0,  0, 0, 1]
        ])
        self.aplicar_transformacion_3d(matriz)

    # Genero y aplico mi matriz de reflexión sobre el plano XY
    def reflejar_plano_xy(self):
        matriz = np.array([
            [1, 0,  0, 0], 
            [0, 1,  0, 0], 
            [0, 0, -1, 0], 
            [0, 0,  0, 1]
        ])
        self.aplicar_transformacion_3d(matriz)

    # Genero y aplico mi matriz de reflexión sobre el plano XZ
    def reflejar_plano_xz(self):
        matriz = np.array([
            [1,  0, 0, 0], 
            [0, -1, 0, 0], 
            [0,  0, 1, 0], 
            [0,  0, 0, 1]
        ])
        self.aplicar_transformacion_3d(matriz)

    # Genero y aplico mi matriz de reflexión sobre el plano YZ
    def reflejar_plano_yz(self):
        matriz = np.array([
            [-1, 0, 0, 0], 
            [ 0, 1, 0, 0], 
            [ 0, 0, 1, 0], 
            [ 0, 0, 0, 1]
        ])
        self.aplicar_transformacion_3d(matriz)

    # Extraigo los vectores de la matriz (X, Y, Z) de manera aislada para el renderizado en Matplotlib
    def obtener_datos_3d(self):
        if self.vertices is None or len(self.vertices[0]) == 0: 
            return None, None
            
        X = self.vertices[0, :]
        Y = self.vertices[1, :]
        Z = self.vertices[2, :]
        return (X, Y, Z), self.aristas

    # Extraigo los vectores del estado matemático anterior para el efecto de sombra visual (Ghosting)
    def obtener_datos_anteriores_3d(self):
        if len(self.historial) == 0 or self.historial[-1] is None or len(self.historial[-1][0]) == 0:
            return None, None
            
        prev_vertices = self.historial[-1]
        X = prev_vertices[0, :]
        Y = prev_vertices[1, :]
        Z = prev_vertices[2, :]
        return (X, Y, Z), self.aristas