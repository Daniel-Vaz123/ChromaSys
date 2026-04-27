# Importo las bibliotecas para manejo de arreglos y resolución de sistemas lineales
import numpy as np
from scipy.interpolate import interp1d, CubicSpline

# Defino mi clase especializada en generación de trayectorias curvas
class MotorCurvas:
    def __init__(self):
        # Almaceno los puntos de control base como una matriz de 2xN
        self.puntos_control = None
        # Guardo la curva resultante para ser renderizada
        self.curva_generada = None

    # Recibo los puntos y los preparo para el procesamiento numérico
    def establecer_puntos(self, lista_puntos):
        # Convierto la entrada en un arreglo de NumPy para operar matricialmente
        self.puntos_control = np.array(lista_puntos)

    # Implemento el método de Interpolación de Newton
    def interpolacion_newton(self):
        if self.puntos_control is None or len(self.puntos_control) < 2: return
        
        x = self.puntos_control[:, 0]
        y = self.puntos_control[:, 1]
        n = len(x)
        
        # Aquí implemento mi Matriz de Diferencias Divididas
        # Creo una matriz cuadrada de ceros de n x n
        coef = np.zeros([n, n])
        # La primera columna de mi matriz son las coordenadas Y de mis puntos
        coef[:, 0] = y
        
        # Calculo los coeficientes iterando sobre las columnas de la matriz
        for j in range(1, n):
            for i in range(n - j):
                coef[i, j] = (coef[i + 1, j - 1] - coef[i, j - 1]) / (x[i + j] - x[i])
        
        # El vector de coeficientes finales es la primera fila de mi matriz calculada
        c = coef[0, :]
        
        # Genero la curva evaluando el polinomio en un rango fino de puntos
        x_new = np.linspace(min(x), max(x), 100)
        y_new = c[n-1]
        for k in range(1, n):
            y_new = c[n-1-k] + (x_new - x[n-1-k]) * y_new
            
        self.curva_generada = list(zip(x_new, y_new))

    # Implemento el método de Interpolación de Lagrange
    def interpolacion_lagrange(self):
        if self.puntos_control is None or len(self.puntos_control) < 2: return
        
        x = self.puntos_control[:, 0]
        y = self.puntos_control[:, 1]
        x_new = np.linspace(min(x), max(x), 100)
        y_new = np.zeros_like(x_new)
        
        # Calculo el polinomio base L_i(x) para cada punto
        for i in range(len(x)):
            p = 1
            for j in range(len(x)):
                if i != j:
                    # Aplico el producto escalar de las diferencias
                    p = p * (x_new - x[j]) / (x[i] - x[j])
            y_new += y[i] * p
            
        self.curva_generada = list(zip(x_new, y_new))

    # Implemento Interpolación Segmentaria (Splines) de distintos grados
    def interpolacion_spline(self, grado='cubica'):
        if self.puntos_control is None or len(self.puntos_control) < 2: return
        
        # Ordeno los puntos por su componente X para evitar errores en la función
        puntos_ordenados = self.puntos_control[self.puntos_control[:, 0].argsort()]
        x = puntos_ordenados[:, 0]
        y = puntos_ordenados[:, 1]
        x_new = np.linspace(min(x), max(x), 100)
        
        if grado == 'lineal':
            # Utilizo la función interp1d de scipy para una interpolación de primer grado
            f = interp1d(x, y, kind='linear')
            y_new = f(x_new)
        elif grado == 'cuadratica':
            # Utilizo una interpolación de segundo grado (polinomios cuadráticos por tramos)
            f = interp1d(x, y, kind='quadratic')
            y_new = f(x_new)
        elif grado == 'cubica':
            # Aquí implemento el Spline Cúbico, que resuelve internamente un sistema 
            # de ecuaciones matriciales para garantizar continuidad en la primera y segunda derivada
            cs = CubicSpline(x, y)
            y_new = cs(x_new)
            
        self.curva_generada = list(zip(x_new, y_new))

    # Extraigo la trayectoria calculada para que la vista pueda dibujarla
    def obtener_curva(self):
        return self.curva_generada if self.curva_generada else []