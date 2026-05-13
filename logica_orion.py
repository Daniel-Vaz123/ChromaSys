import numpy as np

MU_T    = 398600.4418   # km³/s²  — Tierra
MU_LUNA = 4904.7        # km³/s²  — Luna
N_TOTAL = 1500          # puntos totales — distribuidos proporcionalmente


def _arco(X, Y):
    """Longitud de arco aproximada de una curva 2D."""
    return float(np.sum(np.sqrt(np.diff(X)**2 + np.diff(Y)**2)))


class MotorOrion:
    """
    F0 (Despegue) + F1 (LEO) + F2 (TLI) + F3 (LOR) +
    F4 (Regreso) + F5 (Reentrada).
    1 500 puntos totales distribuidos por longitud de arco.
    Velocidad visual constante en toda la misión.
    """

    def __init__(self):
        self.factor_velocidad = 2.0
        self.frame_actual     = 0
        self.trayectoria      = []
        self._max_estela      = 200
        self._calcular_trayectoria()

    # ──────────────────────────────────────────────────────────────────────────
    def _calcular_trayectoria(self):

        # ── Parámetros globales ───────────────────────────────────────────────
        a1          = 6700.0
        a_t, e_t    = 200000.0, 0.7
        n_t         = np.sqrt(MU_T / a_t**3)
        a_l         = 1800.0
        n_l         = np.sqrt(MU_LUNA / a_l**3)
        T_l         = 2.0 * np.pi / n_l
        r_sup       = 6371.0

        # ── PASO 1: curvas provisionales (50 pts c/u) para medir arcos ────────
        N_P = 50

        # F0 — Despegue
        th0_p  = np.linspace(np.pi - 0.5, np.pi, N_P)
        r0_p   = np.linspace(r_sup, a1, N_P)
        X0_p   = r0_p * np.cos(th0_p)
        Y0_p   = r0_p * np.sin(th0_p)

        # F1 — LEO
        th1_p  = np.linspace(np.pi, 3.0 * np.pi, N_P)
        X1_p   = a1 * np.cos(th1_p)
        Y1_p   = a1 * np.sin(th1_p)

        # F2 — TLI
        t2_p   = np.linspace(0.0, 2.0 * 86400.0, N_P)
        th2b_p = n_t * t2_p
        r2b_p  = (a_t * (1.0 - e_t**2)) / (1.0 + e_t * np.cos(th2b_p))
        X2b_p  = r2b_p * np.cos(th2b_p)
        Y2b_p  = r2b_p * np.sin(th2b_p)
        ang_p  = np.arctan2(float(Y1_p[-1]), float(X1_p[-1]))
        ca, sa = np.cos(ang_p), np.sin(ang_p)
        X2r_p  = X2b_p * ca - Y2b_p * sa
        Y2r_p  = X2b_p * sa + Y2b_p * ca
        esc_p  = np.sqrt(float(X1_p[-1])**2 + float(Y1_p[-1])**2) / \
                 max(np.sqrt(float(X2r_p[0])**2 + float(Y2r_p[0])**2), 1e-9)
        X2_p   = X2r_p * esc_p
        Y2_p   = Y2r_p * esc_p

        # F3 — LOR
        dx_p   = float(X2_p[-1]) - float(X2_p[-2])
        dy_p   = float(Y2_p[-1]) - float(Y2_p[-2])
        av_p   = np.arctan2(dy_p, dx_p)
        Xl_p   = float(X2_p[-1]) + a_l * np.cos(av_p - np.pi / 2.0)
        Yl_p   = float(Y2_p[-1]) + a_l * np.sin(av_p - np.pi / 2.0)
        th0f3_p = np.arctan2(float(Y2_p[-1]) - Yl_p, float(X2_p[-1]) - Xl_p)
        t3_p   = np.linspace(0.0, T_l, N_P)
        th3_p  = th0f3_p - n_l * t3_p
        X3_p   = Xl_p + a_l * np.cos(th3_p)
        Y3_p   = Yl_p + a_l * np.sin(th3_p)

        # F4 — Regreso
        Xf3_p  = float(X3_p[-1])
        Yf3_p  = float(Y3_p[-1])
        d_p    = np.sqrt(Xf3_p**2 + Yf3_p**2)
        aR_p   = (d_p + a1) / 2.0
        eR_p   = (d_p - a1) / (d_p + a1)
        th4_p  = np.linspace(np.pi, 2.0 * np.pi, N_P)
        r4_p   = aR_p * (1.0 - eR_p**2) / (1.0 + eR_p * np.cos(th4_p))
        X4b_p  = r4_p * np.cos(th4_p)
        Y4b_p  = r4_p * np.sin(th4_p)
        alp_p  = np.arctan2(Yf3_p, Xf3_p) - np.pi
        X4_p   = X4b_p * np.cos(alp_p) - Y4b_p * np.sin(alp_p)
        Y4_p   = X4b_p * np.sin(alp_p) + Y4b_p * np.cos(alp_p)

        # F5 — Reentrada (termina en θ = π, detrás de la Tierra)
        Xf4_p  = float(X4_p[-1])
        Yf4_p  = float(Y4_p[-1])
        r_ll_p = np.sqrt(Xf4_p**2 + Yf4_p**2)
        ang_ll_p = np.arctan2(Yf4_p, Xf4_p)
        # Forzar que el ángulo final sea π (detrás de la Tierra)
        th5_p  = np.linspace(ang_ll_p, np.pi, N_P)
        tn_p   = np.linspace(0.0, 1.0, N_P)
        r5_p   = r_sup + (r_ll_p - r_sup) * (1.0 - tn_p)**2
        X5_p   = r5_p * np.cos(th5_p)
        Y5_p   = r5_p * np.sin(th5_p)

        # ── PASO 2: longitudes de arco ────────────────────────────────────────
        L = [_arco(X0_p, Y0_p), _arco(X1_p, Y1_p), _arco(X2_p, Y2_p),
             _arco(X3_p, Y3_p), _arco(X4_p, Y4_p), _arco(X5_p, Y5_p)]
        L_total = sum(L)
        # Mínimo 10 pts por fase para que no queden vacías
        Ns = [max(10, int(N_TOTAL * li / L_total)) for li in L]
        # Ajustar para que sumen exactamente N_TOTAL
        diff = N_TOTAL - sum(Ns)
        Ns[2] += diff   # F2 es la más larga, absorbe el ajuste

        N0, N1, N2, N3, N4, N5 = Ns
        print(f"[MotorOrion] Arcos  — F0:{L[0]:.0f} F1:{L[1]:.0f} F2:{L[2]:.0f} "
              f"F3:{L[3]:.0f} F4:{L[4]:.0f} F5:{L[5]:.0f} km")
        print(f"[MotorOrion] Puntos — F0:{N0} F1:{N1} F2:{N2} "
              f"F3:{N3} F4:{N4} F5:{N5} total:{sum(Ns)}")

        # ── PASO 3: curvas finales con N exactos ──────────────────────────────

        # Puerto espacial: coordenada absoluta de despegue y aterrizaje
        r_tierra     = 6371.0
        theta_puerto = np.pi   # detrás de la Tierra → X=-6371, Y=0

        # ── F0 — Despegue inclinado ───────────────────────────────────────────
        # Ecuación implementada: espiral paramétrica de ascenso
        #   r(t) = linspace(r_sup, a1)   →  radio crece linealmente
        #   θ(t) = linspace(π, π+0.5)   →  ángulo avanza 0.5 rad
        #   X = r·cos(θ),  Y = r·sin(θ)
        th0  = np.linspace(theta_puerto, theta_puerto + 0.5, N0)
        r0   = np.linspace(r_tierra, a1, N0)
        X0   = r0 * np.cos(th0);  Y0 = r0 * np.sin(th0);  Z0 = np.zeros(N0)

        # ── F1 — LEO: órbita circular ─────────────────────────────────────────
        # Ecuación implementada: órbita circular (e=0)
        #   r(θ) = a1  (constante, excentricidad = 0)
        #   X = a1·cos(θ),  Y = a1·sin(θ)
        #   θ ∈ [π+0.5, π+0.5+2π]  →  una vuelta completa
        th1  = np.linspace(theta_puerto + 0.5, theta_puerto + 0.5 + 2.0 * np.pi, N1)
        X1   = a1 * np.cos(th1);  Y1 = a1 * np.sin(th1);  Z1 = np.zeros(N1)

        # ── F2 — TLI: elipse de transferencia translunar ─────────────────────
        # Ecuación implementada: órbita kepleriana (Ley de Kepler)
        #   n = √(μ_T / a³)          →  movimiento medio (rad/s)
        #   θ(t) = n·t               →  ángulo verdadero aproximado
        #   r(θ) = a(1-e²) / (1 + e·cos(θ))   →  ecuación de la cónica
        #   X_base = r·cos(θ),  Y_base = r·sin(θ)
        #   Rotación de continuidad C0: [X,Y] = R(α)·[X_base,Y_base]
        #   donde α = arctan2(Y1[-1], X1[-1])  →  ángulo del último punto de F1
        t2   = np.linspace(0.0, 2.0 * 86400.0, N2)
        th2b = n_t * t2
        r2b  = (a_t * (1.0 - e_t**2)) / (1.0 + e_t * np.cos(th2b))
        X2b  = r2b * np.cos(th2b);  Y2b = r2b * np.sin(th2b)
        ang  = np.arctan2(float(Y1[-1]), float(X1[-1]))
        ca, sa = np.cos(ang), np.sin(ang)
        X2r  = X2b * ca - Y2b * sa;  Y2r = X2b * sa + Y2b * ca
        esc  = np.sqrt(float(X1[-1])**2 + float(Y1[-1])**2) / \
               max(np.sqrt(float(X2r[0])**2 + float(Y2r[0])**2), 1e-9)
        X2   = X2r * esc;  Y2 = Y2r * esc;  Z2 = np.zeros(N2)

        # ── F3 — LOR: órbita lunar circular (sentido horario) ────────────────
        # Ecuación implementada: órbita circular alrededor de la Luna
        #   n_l = √(μ_Luna / a_l³)   →  movimiento medio lunar
        #   T_l = 2π / n_l           →  período orbital lunar
        #   Centro lunar: desplazado 90° a la derecha del vector de llegada de F2
        #     X_luna = X2[-1] + a_l·cos(α_v - π/2)
        #     Y_luna = Y2[-1] + a_l·sin(α_v - π/2)
        #   θ_0 = arctan2(Y2[-1]-Y_luna, X2[-1]-X_luna)  →  ángulo de inserción
        #   θ(t) = θ_0 - n_l·t   →  sentido horario (θ decrece)
        #   X3 = X_luna + a_l·cos(θ),  Y3 = Y_luna + a_l·sin(θ)
        dx   = float(X2[-1]) - float(X2[-2])
        dy   = float(Y2[-1]) - float(Y2[-2])
        av   = np.arctan2(dy, dx)
        X_luna = float(X2[-1]) + a_l * np.cos(av - np.pi / 2.0)
        Y_luna = float(Y2[-1]) + a_l * np.sin(av - np.pi / 2.0)
        Z_luna = 0.0
        th0f3 = np.arctan2(float(Y2[-1]) - Y_luna, float(X2[-1]) - X_luna)
        t3   = np.linspace(0.0, T_l, N3)
        th3  = th0f3 - n_l * t3
        X3   = X_luna + a_l * np.cos(th3)
        Y3   = Y_luna + a_l * np.sin(th3)
        Z3   = np.zeros(N3)

        # ── F4 — Regreso: elipse de transferencia de retorno ─────────────────
        # Ecuación implementada: elipse calculada dinámicamente desde F3[-1]
        #   dist_llegada = |F3[-1]|  →  radio del apoapsis de la elipse de retorno
        #   r_peri = a1 = 6700 km    →  periapsis objetivo (órbita LEO)
        #   a_R = (dist + r_peri) / 2          →  semieje mayor
        #   e_R = (dist - r_peri) / (dist + r_peri)  →  excentricidad
        #   r(θ) = a_R(1-e_R²) / (1 + e_R·cos(θ))
        #   θ ∈ [π, 2π]  →  mitad inferior (apoapsis → periapsis)
        #   Rotación α = arctan2(Yf3, Xf3) - π  →  conexión exacta con F3[-1]
        Xf3  = float(X3[-1]);  Yf3 = float(Y3[-1])
        d4   = np.sqrt(Xf3**2 + Yf3**2)
        aR   = (d4 + a1) / 2.0
        eR   = (d4 - a1) / (d4 + a1)
        th4  = np.linspace(np.pi, 2.0 * np.pi, N4)
        r4   = aR * (1.0 - eR**2) / (1.0 + eR * np.cos(th4))
        X4b  = r4 * np.cos(th4);  Y4b = r4 * np.sin(th4)
        alp  = np.arctan2(Yf3, Xf3) - np.pi
        X4   = X4b * np.cos(alp) - Y4b * np.sin(alp)
        Y4   = X4b * np.sin(alp) + Y4b * np.cos(alp)
        Z4   = np.zeros(N4)

        # ── F5 — Reentrada: espiral de decaimiento atmosférico ───────────────
        # Ecuación implementada: decaimiento parabólico (simula arrastre aerodinámico)
        #   Ecuación de arrastre de referencia: m·dv/dt = -½·ρ·Cd·A·v²
        #   Aproximación paramétrica:
        #     θ(t) = linspace(θ_llegada, 3π)  →  media vuelta descendente
        #     t_norm ∈ [0,1]
        #     r(t) = r_sup + (r_llegada - r_sup)·(1 - t_norm)²
        #            →  decaimiento parabólico: arrastre crece en atmósfera densa
        #     X5 = r·cos(θ),  Y5 = r·sin(θ)
        #   Punto final: θ=3π → cos(3π)=-1 → X=-6371, Y=0 (mismo que despegue)
        Xf4  = float(X4[-1]);  Yf4 = float(Y4[-1])
        r_ll = np.sqrt(Xf4**2 + Yf4**2)
        theta_llegada = np.arctan2(Yf4, Xf4)
        theta_meta    = 3.0 * np.pi   # geométricamente = π, detrás de la Tierra
        th5  = np.linspace(theta_llegada, theta_meta, N5)
        tn   = np.linspace(0.0, 1.0, N5)
        r5   = r_tierra + (r_ll - r_tierra) * (1.0 - tn)**2
        X5   = r5 * np.cos(th5);  Y5 = r5 * np.sin(th5);  Z5 = np.zeros(N5)

        # ── Diagnóstico de continuidad ────────────────────────────────────────
        gaps = [
            ("F0→F1", X1[0]-X0[-1], Y1[0]-Y0[-1]),
            ("F1→F2", X2[0]-X1[-1], Y2[0]-Y1[-1]),
            ("F2→F3", X3[0]-X2[-1], Y3[0]-Y2[-1]),
            ("F3→F4", X4[0]-X3[-1], Y4[0]-Y3[-1]),
            ("F4→F5", X5[0]-X4[-1], Y5[0]-Y4[-1]),
        ]
        for lbl, gx, gy in gaps:
            g = np.sqrt(gx**2 + gy**2)
            print(f"[MotorOrion] C0 {lbl} gap : {g:.4f} km")
        print(f"[MotorOrion] F5 fin: r={r5[-1]:.0f} km  θ={np.degrees(th5[-1]):.1f}°")

        # ── Unión total ────────────────────────────────────────────────────────
        self.X_total = np.concatenate([X0,X1,X2,X3,X4,X5]).astype(np.float32)
        self.Y_total = np.concatenate([Y0,Y1,Y2,Y3,Y4,Y5]).astype(np.float32)
        self.Z_total = np.concatenate([Z0,Z1,Z2,Z3,Z4,Z5]).astype(np.float32)

        self.total_frames = len(self.X_total)

        # Posición de la Luna (centro de la órbita lunar)
        self.pos_x_luna = X_luna
        self.pos_y_luna = Y_luna
        self.pos_z_luna = Z_luna
        self.pos_luna   = np.array([X_luna, Y_luna, Z_luna])

        # ── Índices de telemetría (días de la misión) ─────────────────────────
        self.idx_dia0  = 0                                          # Día 0: Despegue
        self.idx_dia1  = N0 + N1                                    # Día 1: TLI
        self.idx_dia3  = N0 + N1 + N2                               # Día 3: Órbita Lunar
        self.idx_dia6  = N0 + N1 + N2 + N3                         # Día 6: Regreso
        self.idx_dia9  = N0 + N1 + N2 + N3 + N4                    # Día 9: Reentrada
        self.idx_dia10 = self.total_frames - 1                      # Día 10: Splashdown

        # Alias legacy (compatibilidad con código anterior)
        self.idx_despegue      = self.idx_dia0
        self.idx_leo           = N0
        self.idx_tli           = self.idx_dia1
        self.idx_captura_lunar = self.idx_dia3
        self.idx_regreso       = self.idx_dia6
        self.idx_reentrada     = self.idx_dia9
        self.idx_splashdown    = self.idx_dia10

        print(f"[MotorOrion] Total puntos : {self.total_frames}")
        print(f"[MotorOrion] Luna en      : ({X_luna:.0f}, {Y_luna:.0f}) km")
        print(f"[MotorOrion] Índices      : LEO={self.idx_leo} TLI={self.idx_tli} "
              f"CAP={self.idx_captura_lunar} RET={self.idx_reentrada}")

    # ──────────────────────────────────────────────────────────────────────────
    def generar_esfera(self, cx, cy, cz, radio, resolucion=24):
        u = np.linspace(0.0, 2.0 * np.pi, resolucion)
        v = np.linspace(0.0, np.pi,        resolucion)
        X = cx + radio * np.outer(np.cos(u), np.sin(v))
        Y = cy + radio * np.outer(np.sin(u), np.sin(v))
        Z = cz + radio * np.outer(np.ones_like(u), np.cos(v))
        return X, Y, Z

    def reiniciar(self):
        self.frame_actual = 0
        self.trayectoria  = []

    def procesar_siguiente_frame(self):
        idx = self.frame_actual % self.total_frames
        pos = np.array([float(self.X_total[idx]),
                        float(self.Y_total[idx]),
                        float(self.Z_total[idx])])
        self.trayectoria.append(pos.copy())
        if len(self.trayectoria) > self._max_estela:
            self.trayectoria.pop(0)
        self.frame_actual = (self.frame_actual + int(self.factor_velocidad)) % self.total_frames
        return pos

    def obtener_datos_escena(self, pos_capsula):
        return {
            "capsula":     pos_capsula,
            "trayectoria": list(self.trayectoria),
            "frame":       self.frame_actual,
            "total":       self.total_frames,
        }
