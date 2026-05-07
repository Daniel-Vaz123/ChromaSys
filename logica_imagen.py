# Importar las bibliotecas necesarias para el procesamiento de tensores e imágenes
import cv2
import numpy as np
from PIL import Image, ImageTk

# Defino la clase principal para manipular imágenes como matrices multidimensionales
class ProcesadorImagen:
    
    def __init__(self):
        # Inicializo la variable donde guardaré mi imagen como un tensor de NumPy
        self.imagen_cv = None
        self.historial = [] 

    # Guardo una copia exacta de la matriz actual en el historial para la función deshacer
    def guardar_estado(self):
        if self.imagen_cv is not None:
            self.historial.append(self.imagen_cv.copy())
            if len(self.historial) > 10:
                self.historial.pop(0)

    # Recupero la última matriz guardada en el historial y la establezco como la actual
    def deshacer(self):
        if len(self.historial) > 0:
            self.imagen_cv = self.historial.pop()
            return True
        return False

    # Cargo la imagen desde el disco y la convierto en una matriz de píxeles
    def cargar_imagen(self, ruta):
        self.imagen_cv = cv2.imread(ruta)
        self.historial.clear() 
        return self.imagen_cv is not None

    # Escalo la matriz dinámicamente para renderizarla en la interfaz sin que se desborde
    def obtener_imagen_tk(self, max_width=800, max_height=500):
        if self.imagen_cv is None: return None
        
        if len(self.imagen_cv.shape) == 3 and self.imagen_cv.shape[2] == 4:
            imagen_color = cv2.cvtColor(self.imagen_cv, cv2.COLOR_BGRA2RGBA)
        else:
            imagen_color = cv2.cvtColor(self.imagen_cv, cv2.COLOR_BGR2RGB)
        
        h, w = imagen_color.shape[:2]
        
        escala_w = max_width / w if w > max_width else 1.0
        escala_h = max_height / h if h > max_height else 1.0
        escala_final = min(escala_w, escala_h)
        
        if escala_final < 1.0:
            nueva_h, nuevo_w = int(h * escala_final), int(w * escala_final)
            imagen_color = cv2.resize(imagen_color, (nuevo_w, nueva_h), interpolation=cv2.INTER_AREA)
            
        imagen_pil = Image.fromarray(imagen_color)
        return ImageTk.PhotoImage(imagen_pil)

    # Busco los píxeles no transparentes y recorto la matriz a su cuadro delimitador mínimo
    def recortar_transparencia(self):
        if self.imagen_cv is not None and self.imagen_cv.shape[2] == 4:
            alfa = self.imagen_cv[:, :, 3]
            coordenadas = cv2.findNonZero(alfa)
            if coordenadas is not None:
                x, y, w, h = cv2.boundingRect(coordenadas)
                self.imagen_cv = self.imagen_cv[y:y+h, x:x+w]

    # Aplico un producto punto para fusionar los canales RGB en un solo canal de luminosidad
    def aplicar_escala_grises(self):
        if self.imagen_cv is not None:
            self.guardar_estado()
            if self.imagen_cv.shape[2] == 4:
                b, g, r, a = cv2.split(self.imagen_cv)
                gris = cv2.cvtColor(cv2.merge((b, g, r)), cv2.COLOR_BGR2GRAY)
                gris_bgr = cv2.cvtColor(gris, cv2.COLOR_GRAY2BGR)
                self.imagen_cv = cv2.merge((gris_bgr[:,:,0], gris_bgr[:,:,1], gris_bgr[:,:,2], a))
            else:
                gris = cv2.cvtColor(self.imagen_cv, cv2.COLOR_BGR2GRAY)
                self.imagen_cv = cv2.cvtColor(gris, cv2.COLOR_GRAY2BGR)

    # Invierto las columnas de la matriz para lograr una reflexión horizontal en el eje X
    def voltear_horizontal(self):
        if self.imagen_cv is not None:
            self.guardar_estado()
            self.imagen_cv = cv2.flip(self.imagen_cv, 1)

    # Multiplico el canal alfa (profundidad Z=3) por un factor escalar para alterar la opacidad
    def aplicar_transparencia(self, alfa):
        if self.imagen_cv is not None:
            self.guardar_estado()
            if self.imagen_cv.shape[2] == 3:
                self.imagen_cv = cv2.cvtColor(self.imagen_cv, cv2.COLOR_BGR2BGRA)
            canal_alfa = self.imagen_cv[:, :, 3].astype(float)
            canal_alfa = canal_alfa * alfa
            self.imagen_cv[:, :, 3] = canal_alfa.astype(np.uint8)

    # Multiplico las dimensiones de la matriz por un factor escalar y recalculo con interpolación
    def redimensionar_imagen(self, escala):
        if self.imagen_cv is not None:
            self.guardar_estado()
            alto, ancho = self.imagen_cv.shape[:2]
            nuevo_ancho = max(1, int(ancho * escala))
            nuevo_alto = max(1, int(alto * escala))
            self.imagen_cv = cv2.resize(self.imagen_cv, (nuevo_ancho, nuevo_alto), interpolation=cv2.INTER_AREA)

    # Aplico una transformación afín de rotación espacial sobre la matriz de la imagen
    def rotar_imagen(self, angulo_grados):
        if self.imagen_cv is not None:
            self.guardar_estado()
            if self.imagen_cv.shape[2] == 3:
                self.imagen_cv = cv2.cvtColor(self.imagen_cv, cv2.COLOR_BGR2BGRA)
                
            alto, ancho = self.imagen_cv.shape[:2]
            
            # Calculo el centro de gravedad (cx, cy) sobre el cual rotará la matriz
            cx, cy = (ancho // 2, alto // 2)

            # Genero mi matriz de rotación 2D (una matriz de 2x3).
            # Internamente, esta matriz distribuye el coseno, seno y traslación de la forma:
            # [ cos(theta)  -sen(theta)   tx ]
            # [ sen(theta)   cos(theta)   ty ]
            matriz_M = cv2.getRotationMatrix2D((cx, cy), -angulo_grados, 1.0)
            
            # Extraigo los valores absolutos del coseno y seno de la matriz generada
            cos = np.abs(matriz_M[0, 0])
            sen = np.abs(matriz_M[0, 1])

            # Calculo las nuevas dimensiones del plano para que las esquinas no se recorten
            nuevo_ancho = int((alto * sen) + (ancho * cos))
            nuevo_alto = int((alto * cos) + (ancho * sen))

            # Ajusto la última columna de mi matriz (los factores de traslación tx y ty)
            # Esto desplaza el centro de rotación para re-acomodar la imagen en el nuevo plano
            matriz_M[0, 2] += (nuevo_ancho / 2) - cx
            matriz_M[1, 2] += (nuevo_alto / 2) - cy

            # Ejecuto el producto matricial entre la imagen y mi matriz afín modificada
            self.imagen_cv = cv2.warpAffine(
                self.imagen_cv, matriz_M, (nuevo_ancho, nuevo_alto),
                borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)
            )
            self.recortar_transparencia()

    # Aplico una transformación lineal escalar: NuevoPixel = (Pixel * Contraste) + Brillo
    def ajustar_brillo_contraste(self, contraste, brillo):
        if self.imagen_cv is not None:
            self.guardar_estado()
            if self.imagen_cv.shape[2] == 4:
                b, g, r, a = cv2.split(self.imagen_cv)
                bgr = cv2.merge((b, g, r))
                bgr_mod = cv2.convertScaleAbs(bgr, alpha=contraste, beta=brillo)
                b2, g2, r2 = cv2.split(bgr_mod)
                self.imagen_cv = cv2.merge((b2, g2, r2, a))
            else:
                self.imagen_cv = cv2.convertScaleAbs(self.imagen_cv, alpha=contraste, beta=brillo)

    # Recorto el tensor conservando únicamente el 50% de las filas y columnas centrales
    def recortar_centro(self):
        if self.imagen_cv is not None:
            self.guardar_estado()
            alto, ancho = self.imagen_cv.shape[:2]
            h_inicio, h_fin = int(alto/4), int(alto*3/4)
            w_inicio, w_fin = int(ancho/4), int(ancho*3/4)
            self.imagen_cv = self.imagen_cv[h_inicio:h_fin, w_inicio:w_fin]

    # Genero una representación visual del conjunto de Mandelbrot iterando sobre el plano complejo
    def generar_fractal(self, cx=-0.5, cy=0.0, zoom=1.0, max_iter=None):
        self.guardar_estado()

        # Iteraciones adaptativas: más zoom → más detalle matemático necesario
        # Fórmula: base 80 + escala logarítmica del nivel de zoom
        if max_iter is None:
            max_iter = int(80 + 50 * np.log2(max(zoom, 1.0)))
            max_iter = min(max_iter, 512)   # techo para no colapsar el CPU

        # Calculo el ancho visual del plano algebraico según el nivel de zoom
        rango_x = 3.0 / zoom
        rango_y = 3.0 / zoom

        x_min, x_max = cx - rango_x / 2, cx + rango_x / 2
        y_min, y_max = cy - rango_y / 2, cy + rango_y / 2

        # Genero una malla de vectores en el espacio complejo definido
        # 500j da una resolución de 500×500 — buen equilibrio calidad/velocidad
        x, y = np.ogrid[x_min:x_max:500j, y_min:y_max:500j]
        c = x + 1j * y
        z = c.copy()

        # Mapa de escape: guarda en qué iteración cada punto "escapa" del radio 2
        escape = np.full(z.shape, max_iter, dtype=np.float32)

        for i in range(max_iter):
            mask = np.abs(z) < 2.0
            z[mask] = z[mask] ** 2 + c[mask]
            # Registra la iteración de escape solo la primera vez que el punto sale
            escaped_now = mask & (np.abs(z) >= 2.0)
            escape[escaped_now] = i

        # Normaliza a uint8 para el mapa de color
        fractal = (escape / max_iter * 255).astype(np.uint8)

        # Aplico un mapa de color sobre los resultados matemáticos para visualizarlos
        self.imagen_cv = cv2.applyColorMap(fractal, cv2.COLORMAP_TURBO)

        # Devuelve los límites del plano complejo para que la vista pueda mapear clics
        return x_min, x_max, y_min, y_max