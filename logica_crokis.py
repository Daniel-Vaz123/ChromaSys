# Motor logico para el mapa interactivo tipo Crokis
import numpy as np

class MotorCrokis:
    def __init__(self):
        # Posicion del avatar en el mapa
        self.avatar_x = 400.0
        self.avatar_y = 300.0
        
        # Velocidad de movimiento (pixeles por tecla)
        self.velocidad = 10.0
        
        # Limites del mapa (se actualizan al cargar la imagen)
        self.mapa_ancho = 800
        self.mapa_alto = 600
        
    def mover_arriba(self):
        """Mueve el avatar hacia arriba (aumenta Y)"""
        self.avatar_y = min(self.avatar_y + self.velocidad, self.mapa_alto - 20)
        
    def mover_abajo(self):
        """Mueve el avatar hacia abajo (disminuye Y)"""
        self.avatar_y = max(self.avatar_y - self.velocidad, 20)
        
    def mover_derecha(self):
        """Mueve el avatar hacia la derecha (aumenta X)"""
        self.avatar_x = min(self.avatar_x + self.velocidad, self.mapa_ancho - 20)
        
    def mover_izquierda(self):
        """Mueve el avatar hacia la izquierda (disminuye X)"""
        self.avatar_x = max(self.avatar_x - self.velocidad, 20)
        
    def establecer_limites_mapa(self, ancho, alto):
        """Define los limites del mapa basado en la imagen cargada"""
        self.mapa_ancho = ancho
        self.mapa_alto = alto
        
    def obtener_posicion_avatar(self):
        """Retorna la posicion actual del avatar"""
        return self.avatar_x, self.avatar_y
    
    def reiniciar_posicion(self):
        """Reinicia el avatar al centro del mapa"""
        self.avatar_x = self.mapa_ancho / 2
        self.avatar_y = self.mapa_alto / 2
