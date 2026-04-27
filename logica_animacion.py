# Importo las bibliotecas necesarias para operaciones matriciales
import numpy as np
import math

# Defino mi clase dedicada a la interpolación temporal (Animación 2D)
class MotorAnimacion2D:
    def __init__(self):
        # Mis estructuras de datos para el renderizado del frame actual
        self.vertices = None
        self.aristas = []
        self.circulos_nativos = []
        self.frame_actual = 0
        
        # Variables para controlar la física de la animación
        self.escala = 50.0
        self.velocidad_x = 4.0  # Píxeles de avance por cada frame

    # Inicializo mi matriz con el grafo de la bicicleta en su posición de salida
    def cargar_escena_bicicleta(self):
        # Reinicio el contador de tiempo
        self.frame_actual = 0
        
        # Defino los 8 vectores base de la bicicleta (las mismas coordenadas de mi demostración 2D)
        # Multiplico por el factor de escala para que empiece en el tamaño correcto
        puntos = [
            [ 0.0 * self.escala,  2.0 * self.escala, 1], 
            [ 0.0 * self.escala,  1.0 * self.escala, 1], 
            [ 0.5 * self.escala,  0.5 * self.escala, 1], 
            [ 0.0 * self.escala,  0.0 * self.escala, 1], 
            [ 1.0 * self.escala,  0.0 * self.escala, 1], 
            [ 1.0 * self.escala,  1.0 * self.escala, 1], 
            [-1.0 * self.escala,  1.0 * self.escala, 1], 
            [-1.0 * self.escala,  0.0 * self.escala, 1]  
        ]
        self.vertices = np.array(puntos).T
        
        # Defino el grafo de conexiones (aristas)
        self.aristas = [
            (0, 1), (1, 5), (1, 6), (6, 7), (5, 4), (1, 2), (2, 3)
        ]
        
        # Asigno los círculos nativos (Cabeza y Llantas)
        self.circulos_nativos = [
            (0, 0.25), 
            (4, 0.35), 
            (7, 0.35)  
        ]

    # Ejecuto la matemática para calcular la nueva posición en el instante de tiempo actual (Delta T)
    def procesar_siguiente_frame(self):
        if self.vertices is None: return False
        
        # Construyo mi matriz afín de traslación para simular el avance de la bicicleta
        # Coloco mi velocidad en la componente de Traslación X (Fila 0, Columna 2)
        matriz_traslacion = np.array([
            [1.0, 0.0, self.velocidad_x], 
            [0.0, 1.0, 0.0], 
            [0.0, 0.0, 1.0]
        ])
        
        # Aplico el producto punto para desplazar todos los puntos de la figura en una sola operación de CPU
        self.vertices = np.dot(matriz_traslacion, self.vertices)
        
        # Aumento mi contador de frames
        self.frame_actual += 1
        return True

    # Extraigo los datos matriciales calculados para que la interfaz los dibuje
    def obtener_datos_frame(self):
        if self.vertices is None: return [], [], []
        coordenadas = list(zip(self.vertices[0, :], self.vertices[1, :]))
        return coordenadas, self.aristas, self.circulos_nativos