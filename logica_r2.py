# Importo las bibliotecas necesarias para operaciones matriciales y trigonométricas
import numpy as np
import math

# Defino mi clase principal para gestionar el álgebra lineal y geometría en el plano
class MotorGeometria:
    def __init__(self):
        # Inicializo mi estructura de datos central como una matriz de 3 filas por N columnas.
        # Implemento coordenadas homogéneas (X, Y, W) donde la fila 2 (W) siempre es 1.
        self.vertices = None
        self.aristas = []
        self.circulos_nativos = []
        self.historial = []

    # Almaceno una copia profunda del estado actual (vértices, aristas y círculos) para el ghosting
    def guardar_estado(self):
        if self.vertices is not None:
            self.historial.append({
                'vertices': self.vertices.copy(),
                'aristas': list(self.aristas),
                'circulos': list(self.circulos_nativos)
            })
            if len(self.historial) > 15:
                self.historial.pop(0)

    # Reemplazo mi matriz de vértices actual por el último diccionario de mi pila de historial
    def deshacer(self):
        if len(self.historial) > 0:
            estado = self.historial.pop()
            self.vertices = estado['vertices']
            self.aristas = estado['aristas']
            self.circulos_nativos = estado['circulos']
            return True
        return False

    # Genero los puntos de un polígono y los convierto en mi matriz operativa de 3xN
    def generar_poligono_regular(self, lados, radio=100.0): 
        if lados < 3: raise ValueError("Mínimo 3 lados.")
        self.guardar_estado()
        
        self.aristas = []
        self.circulos_nativos = []
        
        longitud_lado = 2 * radio * math.sin(math.pi / lados)
        puntos = []
        x, y = 0.0, 0.0 
        
        angulo_actual = 0.0 
        angulo_exterior = 2 * math.pi / lados 
        
        for i in range(lados):
            puntos.append([x, y, 1])
            x += longitud_lado * math.cos(angulo_actual)
            y += longitud_lado * math.sin(angulo_actual)
            angulo_actual += angulo_exterior
            # Defino mis aristas conectando el vértice actual con el siguiente
            self.aristas.append((i, (i + 1) % lados))

        self.vertices = np.array(puntos).T

    # Calculo recursivamente los vectores para el fractal de Koch y los empaqueto en mi matriz
    def generar_fractal_koch(self, iteraciones=3, tamaño=200.0):
        self.guardar_estado()
        self.aristas = []
        self.circulos_nativos = []
        
        p0 = (0.0, 0.0)
        p1 = (float(tamaño), 0.0)
        p2 = (tamaño * math.cos(math.pi/3), tamaño * math.sin(math.pi/3)) 
        
        puntos = [p0, p1, p2]
        
        for _ in range(iteraciones):
            nuevos_puntos = []
            for i in range(len(puntos)):
                p1_v = puntos[i]
                p2_v = puntos[(i + 1) % len(puntos)]
                dx, dy = p2_v[0] - p1_v[0], p2_v[1] - p1_v[1]
                pA = (p1_v[0] + dx / 3, p1_v[1] + dy / 3)
                pC = (p1_v[0] + 2 * dx / 3, p1_v[1] + 2 * dy / 3)
                vx, vy = dx / 3, dy / 3
                cos60, sin60 = math.cos(-math.pi/3), math.sin(-math.pi/3) 
                pB = (pA[0] + vx * cos60 - vy * sin60, pA[1] + vx * sin60 + vy * cos60)
                nuevos_puntos.extend([p1_v, pA, pB, pC])
            puntos = nuevos_puntos

        min_x = min(p[0] for p in puntos)
        min_y = min(p[1] for p in puntos)
        p_homogeneos = [[x - min_x, y - min_y, 1] for x, y in puntos]
        
        for i in range(len(p_homogeneos)):
            self.aristas.append((i, (i + 1) % len(p_homogeneos)))
            
        self.vertices = np.array(p_homogeneos).T

    # Cargo la estructura de mi grafo de estudio escalando los valores algebraicos base
    def cargar_demostracion_bicicleta(self):
        self.guardar_estado()
        self.aristas = []
        self.circulos_nativos = []
        escala = 50.0 
        
        # Defino los 8 vectores base extraídos exactamente de la matriz del caso de estudio.
        # Multiplico por el factor de escala visual para que no queden agrupados en (0,0).
        puntos = [
            [ 0.0 * escala,  2.0 * escala, 1], 
            [ 0.0 * escala,  1.0 * escala, 1], 
            [ 0.5 * escala,  0.5 * escala, 1], 
            [ 0.0 * escala,  0.0 * escala, 1], 
            [ 1.0 * escala,  0.0 * escala, 1], 
            [ 1.0 * escala,  1.0 * escala, 1], 
            [-1.0 * escala,  1.0 * escala, 1], 
            [-1.0 * escala,  0.0 * escala, 1]  
        ]
        self.vertices = np.array(puntos).T
        
        # Defino el grafo de conexiones uniendo los índices de mis vectores columna
        self.aristas = [
            (0, 1), (1, 5), (1, 6), (6, 7), (5, 4), (1, 2), (2, 3)
        ]
        
        # Asigno los círculos nativos: (Índice del vértice, Radio escalar puro)
        self.circulos_nativos = [
            (0, 0.25), 
            (4, 0.35), 
            (7, 0.35)  
        ]

    # Genero un octágono regular basado en una lista de vectores de posición
    def cargar_octagono_profesor(self):
        self.guardar_estado()
        self.aristas = []
        self.circulos_nativos = []
        escala = 50.0
        puntos_base = [
            (1, 0), (0.7, 0.7), (0, 1), (-0.7, 0.7), 
            (-1, 0), (-0.7, -0.7), (0, -1), (0.7, -0.7)
        ]
        p_homogeneos = [[x * escala, y * escala, 1] for x, y in puntos_base]
        for i in range(len(p_homogeneos)):
            self.aristas.append((i, (i + 1) % len(p_homogeneos)))
        self.vertices = np.array(p_homogeneos).T

    # Defino una matriz afín de 3x3 compuesta para resolver la transformación requerida
    def resolver_transformacion_t(self):
        escala = 50.0
        # Mi matriz T aplica simultáneamente un sesgo en X (shear) y una traslación al plano
        self.aplicar_transformacion(np.array([
            [1.0, 0.5,  0.75 * escala], 
            [0.0, 1.0,  0.50 * escala], 
            [0.0, 0.0,  1.0]
        ]))

    # Método central donde ejecuto el producto punto (multiplicación matricial)
    def aplicar_transformacion(self, matriz_transformacion):
        if self.vertices is not None:
            self.guardar_estado()
            # Utilizo 'np.dot' para multiplicar mi matriz de transformación (3x3) por mis vértices (3xN)
            self.vertices = np.dot(matriz_transformacion, self.vertices)

    # Construyo mi propia matriz de traslación de 3x3
    def trasladar(self, tx, ty):
        self.aplicar_transformacion(np.array([[1.0, 0.0, tx], [0.0, 1.0, ty], [0.0, 0.0, 1.0]]))

    # Construyo mi propia matriz de escalamiento de 3x3
    def escalar(self, sx, sy):
        self.aplicar_transformacion(np.array([[sx, 0.0, 0.0], [0.0, sy, 0.0], [0.0, 0.0, 1.0]]))

    # Construyo mi propia matriz trigonométrica de rotación 2D
    def rotar(self, angulo_grados):
        rad = math.radians(angulo_grados)
        c, s = math.cos(rad), math.sin(rad)
        self.aplicar_transformacion(np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]))

    # Construyo mi propia matriz de sesgo (Shear) en el eje X
    def sesgar_x(self, factor):
        self.aplicar_transformacion(np.array([[1.0, factor, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]))

    # Construyo mi propia matriz de sesgo (Shear) en el eje Y
    def sesgar_y(self, factor):
        self.aplicar_transformacion(np.array([[1.0, 0.0, 0.0], [factor, 1.0, 0.0], [0.0, 0.0, 1.0]]))

    # Construyo mi propia matriz de reflexión horizontal (espejo en X)
    def reflejar_x(self):
        self.aplicar_transformacion(np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, 1.0]]))

    # Construyo mi propia matriz de reflexión vertical (espejo en Y)
    def reflejar_y(self):
        self.aplicar_transformacion(np.array([[-1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]))

    # Proceso el recorte matricial para mantener los vértices en el área visual
    def recortar_limites(self, limite_caja=100):
        if self.vertices is None or self.vertices.shape[1] < 3: return
        self.guardar_estado()
        puntos = [(self.vertices[0, i], self.vertices[1, i]) for i in range(self.vertices.shape[1])]

        def recortar_borde(puntos_in, borde):
            if not puntos_in: return []
            puntos_out = []
            p1 = puntos_in[-1] 
            for p2 in puntos_in:
                if borde == 'izq': adentro_p1, adentro_p2 = p1[0] >= -limite_caja, p2[0] >= -limite_caja
                elif borde == 'der': adentro_p1, adentro_p2 = p1[0] <= limite_caja, p2[0] <= limite_caja
                elif borde == 'aba': adentro_p1, adentro_p2 = p1[1] >= -limite_caja, p2[1] >= -limite_caja
                elif borde == 'arr': adentro_p1, adentro_p2 = p1[1] <= limite_caja, p2[1] <= limite_caja
                if adentro_p1 != adentro_p2:
                    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
                    if dx != 0 and (borde == 'izq' or borde == 'der'):
                        x = -limite_caja if borde == 'izq' else limite_caja
                        y = p1[1] + dy * (x - p1[0]) / dx
                        puntos_out.append((x, y))
                    elif dy != 0 and (borde == 'aba' or borde == 'arr'):
                        y = -limite_caja if borde == 'aba' else limite_caja
                        x = p1[0] + dx * (y - p1[1]) / dy
                        puntos_out.append((x, y))
                if adentro_p2: puntos_out.append(p2)
                p1 = p2 
            return puntos_out

        for frontera in ['izq', 'der', 'aba', 'arr']: puntos = recortar_borde(puntos, frontera)

        if len(puntos) < 3:
            self.vertices = None
            return

        p_homogeneos = [[x, y, 1] for x, y in puntos]
        self.aristas = []
        self.circulos_nativos = []
        for i in range(len(p_homogeneos)):
            self.aristas.append((i, (i + 1) % len(p_homogeneos)))
            
        self.vertices = np.array(p_homogeneos).T

    # Extraigo mi paquete de datos visuales actual
    def obtener_datos_dibujo(self):
        if self.vertices is None: return [], [], []
        coordenadas = list(zip(self.vertices[0, :], self.vertices[1, :]))
        return coordenadas, self.aristas, self.circulos_nativos

    # Extraigo la matriz del estado inmediatamente anterior para el efecto de sombra visual
    def obtener_datos_anteriores_dibujo(self):
        if len(self.historial) > 0:
            estado_previo = self.historial[-1]
            prev_v = estado_previo['vertices']
            aristas_prev = estado_previo['aristas']
            circulos_prev = estado_previo['circulos']
            coordenadas_prev = list(zip(prev_v[0, :], prev_v[1, :]))
            return coordenadas_prev, aristas_prev, circulos_prev
        return [], [], []