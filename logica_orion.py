# Motor lógico para la simulación de la Misión Orion 3D
# Responsabilidad: calcular posiciones, trayectorias y geometría de esferas
import numpy as np

class MotorOrion:
    def __init__(self):
        # ── Parámetros orbitales ──────────────────────────────────────────────
        # Distancia Tierra-Luna normalizada para la visualización
        self.DIST_LUNA   = 3.0
        # Radio de la órbita de la cápsula alrededor de la Luna
        self.RADIO_ORBITA = 0.55
        # Duración total de la misión en frames (viaje + órbita)
        self.FRAMES_VIAJE  = 300   # frames para ir de la Tierra a la Luna
        self.FRAMES_ORBITA = 240   # frames para completar una órbita lunar

        # ── Estado de la simulación ───────────────────────────────────────────
        self.frame_actual = 0
        self.total_frames = self.FRAMES_VIAJE + self.FRAMES_ORBITA
        self.en_orbita    = False
        
        # ── Control de velocidad ──────────────────────────────────────────────
        # Multiplicador del avance por frame: 1 = normal, 2 = rápido, 0.5 = lento
        self.factor_velocidad = 1.0

        # ── Posiciones fijas de los cuerpos celestes ──────────────────────────
        self.pos_tierra = np.array([0.0, 0.0, 0.0])
        self.pos_luna   = np.array([self.DIST_LUNA, 0.0, 0.0])

        # ── Historial de trayectoria (para dibujar la estela) ─────────────────
        self.trayectoria = []

    # ─────────────────────────────────────────────────────────────────────────
    # Genera la malla de una esfera usando coordenadas esféricas
    # Devuelve (X, Y, Z) como matrices 2D listas para ax.plot_surface
    # ─────────────────────────────────────────────────────────────────────────
    def generar_esfera(self, cx, cy, cz, radio, resolucion=50):
        u = np.linspace(0, 2 * np.pi, resolucion)
        v = np.linspace(0, np.pi,     resolucion)
        # Producto exterior para construir la malla de la superficie
        X = cx + radio * np.outer(np.cos(u), np.sin(v))
        Y = cy + radio * np.outer(np.sin(u), np.sin(v))
        Z = cz + radio * np.outer(np.ones_like(u), np.cos(v))
        return X, Y, Z

    # ─────────────────────────────────────────────────────────────────────────
    # Reinicia la simulación al frame 0
    # ─────────────────────────────────────────────────────────────────────────
    def reiniciar(self):
        self.frame_actual = 0
        self.en_orbita    = False
        self.trayectoria  = []

    # ─────────────────────────────────────────────────────────────────────────
    # Avanza un frame y devuelve la posición actual de la cápsula
    # ─────────────────────────────────────────────────────────────────────────
    def procesar_siguiente_frame(self):
        t = self.frame_actual

        if t <= self.FRAMES_VIAJE:
            # ── Fase 1: Trayectoria de transferencia (arco parabólico) ────────
            # Interpolación paramétrica normalizada [0, 1]
            alpha = t / self.FRAMES_VIAJE

            # Interpolación lineal en X entre Tierra y Luna
            x = self.pos_tierra[0] + alpha * (self.pos_luna[0] - self.pos_tierra[0])

            # Arco en Z para simular la trayectoria curva de transferencia
            # Función seno: máximo a la mitad del viaje, cero en los extremos
            z = 0.8 * np.sin(np.pi * alpha)

            # Y permanece en 0 (plano de la eclíptica)
            y = 0.0

            pos_capsula = np.array([x, y, z])
            self.en_orbita = False

        else:
            # ── Fase 2: Órbita lunar ──────────────────────────────────────────
            self.en_orbita = True
            # Frames transcurridos dentro de la fase orbital
            t_orbita = t - self.FRAMES_VIAJE
            # Ángulo que avanza en cada frame para completar 2π en FRAMES_ORBITA
            angulo = (2 * np.pi * t_orbita) / self.FRAMES_ORBITA

            # Posición en la órbita circular alrededor de la Luna
            x = self.pos_luna[0] + self.RADIO_ORBITA * np.cos(angulo)
            y = self.pos_luna[1] + self.RADIO_ORBITA * np.sin(angulo)
            z = self.pos_luna[2]

            pos_capsula = np.array([x, y, z])

        # Registra la posición en el historial de trayectoria
        self.trayectoria.append(pos_capsula.copy())

        # Avanza el contador según el factor de velocidad y lo reinicia en bucle
        # factor_velocidad permite acelerar (2x) o ralentizar (0.5x) la animación
        self.frame_actual = int(self.frame_actual + self.factor_velocidad) % self.total_frames
        # Al reiniciar el ciclo, limpiamos la estela para que se redibuje
        if self.frame_actual == 0:
            self.trayectoria = []

        return pos_capsula

    # ─────────────────────────────────────────────────────────────────────────
    # Empaqueta todos los datos necesarios para que la vista renderice el frame
    # ─────────────────────────────────────────────────────────────────────────
    def obtener_datos_escena(self, pos_capsula):
        # Esferas: (cx, cy, cz, radio, resolucion)
        tierra = self.generar_esfera(
            self.pos_tierra[0], self.pos_tierra[1], self.pos_tierra[2],
            radio=0.40, resolucion=30
        )
        luna = self.generar_esfera(
            self.pos_luna[0], self.pos_luna[1], self.pos_luna[2],
            radio=0.18, resolucion=20
        )
        return {
            "tierra":      tierra,
            "luna":        luna,
            "capsula":     pos_capsula,
            "trayectoria": list(self.trayectoria),
            "en_orbita":   self.en_orbita,
            "frame":       self.frame_actual,
            "total":       self.total_frames,
        }
