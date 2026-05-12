# Importo las bibliotecas necesarias para operaciones matriciales
import numpy as np
import math

# Defino mi clase dedicada a la interpolacion temporal (Animacion 2D)
class MotorAnimacion2D:
    def __init__(self):
        # ── Chasis de la bicicleta ────────────────────────────────────────────
        self.vertices = None
        self.aristas  = []

        # ── Ruedas ────────────────────────────────────────────────────────────
        self.ruedas = []

        # ── Cabeza del ciclista ───────────────────────────────────────────────
        self.cabeza = None

        # ── Extremidades del ciclista (poligonos) ─────────────────────────────
        self.torso = None
        self.muslo_izq = None
        self.muslo_der = None
        self.pantorrilla_izq = None
        self.pantorrilla_der = None
        self.brazo_izq = None
        self.brazo_der = None

        # ── Fisica ────────────────────────────────────────────────────────────
        self.escala      = 50.0
        self.velocidad_x = 8.0   # OBJETIVO 2: velocidad base = 8 px/frame (antes 4)
        self.vel_angular = 0.0
        self.frame_actual = 0

        # ── Ciclo dia/noche ───────────────────────────────────────────────────
        self.tiempo_dia = 0.0
        self.velocidad_dia = 0.0008

        # ── Camara de seguimiento ─────────────────────────────────────────────
        self.camara_offset_x = 0.0  # desplazamiento de la camara
        self.posicion_inicial_x = 0.0  # posicion inicial para calcular offset

    # ─────────────────────────────────────────────────────────────────────────
    # Inicializa la escena con bicicleta y ciclista poligonal
    # ─────────────────────────────────────────────────────────────────────────
    def cargar_escena_bicicleta(self):
        self.frame_actual = 0
        self.tiempo_dia = 0.0
        self.camara_offset_x = 0.0
        e = self.escala

        # ── Chasis de la bicicleta ───────────────────────────────
        puntos_chasis = [
            [ 0.0*e,  1.2*e, 1],
            [ 0.5*e,  0.5*e, 1],
            [ 0.0*e,  0.0*e, 1],
            [ 0.0*e,  0.3*e, 1],
            [ 1.0*e,  0.3*e, 1],
            [-1.0*e,  0.3*e, 1],
        ]
        self.vertices = np.array(puntos_chasis).T

        self.aristas = [
            (0, 2),
            (2, 4),
            (2, 5),
            (0, 4),
            (0, 5),
        ]

        # ── Ruedas ────────────────────────────────────────────────────────────
        radio_rueda = 0.35 * e

        n_radios = 8
        angulos_radio = [i * math.pi / n_radios for i in range(n_radios)]
        spokes = []
        for a in angulos_radio:
            spokes.append([ radio_rueda * math.cos(a),  radio_rueda * math.sin(a), 1])
            spokes.append([-radio_rueda * math.cos(a), -radio_rueda * math.sin(a), 1])
        spokes_mat = np.array(spokes).T

        self.ruedas = [
            {
                'centro'  : np.array([ 1.0*e, 0.0, 1.0]),
                'radio'   : radio_rueda,
                'angulo'  : 0.0,
                'radios_v': spokes_mat.copy(),
            },
            {
                'centro'  : np.array([-1.0*e, 0.0, 1.0]),
                'radio'   : radio_rueda,
                'angulo'  : 0.0,
                'radios_v': spokes_mat.copy(),
            },
        ]

        self.vel_angular = self.velocidad_x / radio_rueda
        self.posicion_inicial_x = self.ruedas[0]['centro'][0]

        # ── Cabeza del ciclista ───────────────────────────────────────────────
        self.cabeza = {
            'centro': np.array([0.15*e, 2.2*e, 1.0]),
            'radio' : 0.22 * e,
        }

        # ── Torso ──────────────────────────────────────
        self.torso = {
            'origen': np.array([0.0*e, 1.8*e, 1.0]),
            'vertices_locales': np.array([
                [-0.12*e,  0.0*e, 1],
                [ 0.12*e,  0.0*e, 1],
                [ 0.10*e, -0.5*e, 1],
                [-0.10*e, -0.5*e, 1],
            ]).T,
        }

        # ── Extremidades inferiores ──────────────────
        longitud_muslo = 0.35 * e
        longitud_pantorrilla = 0.35 * e

        self.muslo_izq = {
            'longitud': longitud_muslo,
            'ancho': 0.08 * e,
            'origen': np.array([-0.08*e, 1.3*e, 1.0]),
        }
        self.muslo_der = {
            'longitud': longitud_muslo,
            'ancho': 0.08 * e,
            'origen': np.array([ 0.08*e, 1.3*e, 1.0]),
        }

        self.pantorrilla_izq = {
            'longitud': longitud_pantorrilla,
            'ancho': 0.06 * e,
        }
        self.pantorrilla_der = {
            'longitud': longitud_pantorrilla,
            'ancho': 0.06 * e,
        }

        # ── Brazos ────────────────────────────────────
        self.brazo_izq = {
            'origen': np.array([-0.10*e, 1.8*e, 1.0]),
            'destino': np.array([0.6*e, 1.1*e, 1.0]),
            'ancho': 0.05 * e,
        }
        self.brazo_der = {
            'origen': np.array([ 0.10*e, 1.8*e, 1.0]),
            'destino': np.array([0.6*e, 1.1*e, 1.0]),
            'ancho': 0.05 * e,
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Avanza un frame
    # ─────────────────────────────────────────────────────────────────────────
    def procesar_siguiente_frame(self):
        if self.vertices is None:
            return False

        # ── Matriz de traslacion global ───────────────────────────────────────
        T = np.array([
            [1.0, 0.0, self.velocidad_x],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
        ])

        self.vertices = T @ self.vertices
        self.cabeza['centro'] = T @ self.cabeza['centro']
        self.torso['origen'] = T @ self.torso['origen']
        self.muslo_izq['origen'] = T @ self.muslo_izq['origen']
        self.muslo_der['origen'] = T @ self.muslo_der['origen']
        self.brazo_izq['origen'] = T @ self.brazo_izq['origen']
        self.brazo_izq['destino'] = T @ self.brazo_izq['destino']
        self.brazo_der['origen'] = T @ self.brazo_der['origen']
        self.brazo_der['destino'] = T @ self.brazo_der['destino']

        # ── Ruedas ───────────────────────────────────────────
        for rueda in self.ruedas:
            rueda['centro'] = T @ rueda['centro']
            rueda['angulo'] += self.vel_angular

            a = rueda['angulo']
            c, s = math.cos(a), math.sin(a)
            R = np.array([
                [ c, -s, 0.0],
                [ s,  c, 0.0],
                [0.0, 0.0, 1.0],
            ])
            rueda['radios_v'] = R @ rueda['radios_v']

        # ── Ciclo dia/noche ─────────────────────────────────────────
        self.tiempo_dia += self.velocidad_dia
        if self.tiempo_dia >= 1.0:
            self.tiempo_dia = 0.0

        self.frame_actual += 1
        return True

    # ─────────────────────────────────────────────────────────────────────────
    # Obtiene la posicion X actual de la bicicleta (para camara)
    # ─────────────────────────────────────────────────────────────────────────
    def obtener_posicion_x(self):
        if self.ruedas:
            return self.ruedas[0]['centro'][0]
        return 0.0

    # ─────────────────────────────────────────────────────────────────────────
    # Calcula extremidad
    # ─────────────────────────────────────────────────────────────────────────
    def _calcular_extremidad(self, origen, longitud, angulo, ancho):
        c, s = math.cos(angulo), math.sin(angulo)
        R = np.array([
            [ c, -s, 0.0],
            [ s,  c, 0.0],
            [0.0, 0.0, 1.0],
        ])

        medio_ancho = ancho / 2
        vertices_locales = np.array([
            [-medio_ancho, 0.0, 1],
            [ medio_ancho, 0.0, 1],
            [ medio_ancho, -longitud, 1],
            [-medio_ancho, -longitud, 1],
        ]).T

        vertices_rotados = R @ vertices_locales

        T_local = np.array([
            [1.0, 0.0, origen[0]],
            [0.0, 1.0, origen[1]],
            [0.0, 0.0, 1.0],
        ])

        return T_local @ vertices_rotados

    # ─────────────────────────────────────────────────────────────────────────
    # Interpolacion trigonometrica para el pedaleo
    # ─────────────────────────────────────────────────────────────────────────
    def _calcular_angulos_pedal(self):
        angulo_base = self.ruedas[0]['angulo'] * 0.3

        amplitud_muslo = math.pi / 4
        angulo_muslo_izq = amplitud_muslo * math.sin(angulo_base)
        angulo_muslo_der = amplitud_muslo * math.sin(angulo_base + math.pi)

        amplitud_pantorrilla = math.pi / 6
        angulo_pantorrilla_izq = amplitud_pantorrilla * math.sin(angulo_base + math.pi/4)
        angulo_pantorrilla_der = amplitud_pantorrilla * math.sin(angulo_base + math.pi + math.pi/4)

        return (angulo_muslo_izq, angulo_muslo_der,
                angulo_pantorrilla_izq, angulo_pantorrilla_der)

    # ─────────────────────────────────────────────────────────────────────────
    # Calcula el color del cielo
    # ─────────────────────────────────────────────────────────────────────────
    def obtener_color_cielo(self):
        t = self.tiempo_dia

        colores = {
            'amanecer': (0.29, 0.33, 0.41),
            'dia':      (0.53, 0.81, 0.92),
            'atardecer': (1.0, 0.42, 0.21),
            'noche':    (0.05, 0.07, 0.09),
        }

        if t < 0.25:
            factor = t / 0.25
            c1, c2 = colores['amanecer'], colores['dia']
        elif t < 0.5:
            factor = (t - 0.25) / 0.25
            c1, c2 = colores['dia'], colores['atardecer']
        elif t < 0.75:
            factor = (t - 0.5) / 0.25
            c1, c2 = colores['atardecer'], colores['noche']
        else:
            factor = (t - 0.75) / 0.25
            c1, c2 = colores['noche'], colores['amanecer']

        r = c1[0] + (c2[0] - c1[0]) * factor
        g = c1[1] + (c2[1] - c1[1]) * factor
        b = c1[2] + (c2[2] - c1[2]) * factor

        return '#{:02X}{:02X}{:02X}'.format(
            int(r * 255), int(g * 255), int(b * 255)
        )

    # ─────────────────────────────────────────────────────────────────────────
    # Empaqueta todos los datos del frame
    # ─────────────────────────────────────────────────────────────────────────
    def obtener_datos_frame(self):
        if self.vertices is None:
            return None

        coords_chasis = list(zip(self.vertices[0, :], self.vertices[1, :]))

        (ang_muslo_izq, ang_muslo_der,
         ang_pant_izq, ang_pant_der) = self._calcular_angulos_pedal()

        verts_muslo_izq = self._calcular_extremidad(
            self.muslo_izq['origen'],
            self.muslo_izq['longitud'],
            ang_muslo_izq,
            self.muslo_izq['ancho']
        )
        verts_muslo_der = self._calcular_extremidad(
            self.muslo_der['origen'],
            self.muslo_der['longitud'],
            ang_muslo_der,
            self.muslo_der['ancho']
        )

        rodilla_izq = self.muslo_izq['origen'].copy()
        rodilla_izq[0] += self.muslo_izq['longitud'] * math.sin(ang_muslo_izq)
        rodilla_izq[1] -= self.muslo_izq['longitud'] * math.cos(ang_muslo_izq)

        rodilla_der = self.muslo_der['origen'].copy()
        rodilla_der[0] += self.muslo_der['longitud'] * math.sin(ang_muslo_der)
        rodilla_der[1] -= self.muslo_der['longitud'] * math.cos(ang_muslo_der)

        verts_pantorrilla_izq = self._calcular_extremidad(
            rodilla_izq,
            self.pantorrilla_izq['longitud'],
            ang_pant_izq,
            self.pantorrilla_izq['ancho']
        )
        verts_pantorrilla_der = self._calcular_extremidad(
            rodilla_der,
            self.pantorrilla_der['longitud'],
            ang_pant_der,
            self.pantorrilla_der['ancho']
        )

        torso_origen = self.torso['origen']
        T_torso = np.array([
            [1.0, 0.0, torso_origen[0]],
            [0.0, 1.0, torso_origen[1]],
            [0.0, 0.0, 1.0],
        ])
        verts_torso = T_torso @ self.torso['vertices_locales']

        brazos = [
            (self.brazo_izq['origen'], self.brazo_izq['destino'], self.brazo_izq['ancho']),
            (self.brazo_der['origen'], self.brazo_der['destino'], self.brazo_der['ancho']),
        ]

        return {
            'chasis': (coords_chasis, self.aristas),
            'ruedas': self.ruedas,
            'cabeza': self.cabeza,
            'torso': verts_torso,
            'muslos': (verts_muslo_izq, verts_muslo_der),
            'pantorrillas': (verts_pantorrilla_izq, verts_pantorrilla_der),
            'brazos': brazos,
            'color_cielo': self.obtener_color_cielo(),
            'posicion_x': self.obtener_posicion_x(),
        }
