# Importo las bibliotecas estándar y herramientas de interfaz de usuario
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import random
import math
import numpy as np

# Importo Matplotlib para el renderizado profesional de matrices en R3
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib import cm as mpl_cm
from PIL import Image

# Importo mis motores matemáticos desarrollados previamente
from logica_color import MotorColor
from logica_imagen import ProcesadorImagen
from logica_r2 import MotorGeometria
from logica_r3 import MotorGeometria3D 
from logica_curvas import MotorCurvas
from logica_animacion import MotorAnimacion2D
from logica_orion import MotorOrion
from logica_crokis import MotorCrokis

# Defino la clase controladora principal de la interfaz gráfica
class InterfazChromaSys:
    def __init__(self, root):
        self.root = root
        self.root.title("ChromaSys - Suite Gráfica Integral")
        self.root.geometry("1150x800")
        self.root.configure(bg="#F4F6F7") 
        
        # Inicializo variables de estado global
        self.actualizando_color = False
        self.color_actual_rgb = (52, 152, 219) 
        self.zoom_r2 = 1.0 
        self.zoom_r3 = 1.0 
        
        self.modo_fractal = False
        self.fractal_cx = -0.5
        self.fractal_cy = 0.0
        self.fractal_zoom = 1.0
        self.puntos_curva = []
        self.pan_start_x = 0
        self.pan_start_y = 0
        self.animando = False
        self.job_animacion = None
        # Posiciones X de las marcas del suelo (scrolling background)
        self._suelo_marcas = []

        # Estado de la animación Orion 3D
        self.orion_animando   = False
        self.job_orion        = None
        self.orion_zoom       = 2.5   # rango inicial de la caja espacial (2.5 = vista completa)
        self.orion_velocidad  = 1.0   # factor de velocidad: 1x = normal, 2x = rápido
        
        # Instancio mis clases lógicas (los cerebros matemáticos)
        self.motor_color = MotorColor()
        self.procesador_img = ProcesadorImagen()
        self.motor_r2 = MotorGeometria()
        self.motor_r3 = MotorGeometria3D() 
        self.motor_curvas = MotorCurvas()
        # Instancio el cerebro lógico encargado del movimiento
        self.motor_animacion = MotorAnimacion2D()
        # Instancio el motor de la Misión Orion
        self.motor_orion = MotorOrion()
        # Instancio el motor del Crokis interactivo
        self.motor_crokis = MotorCrokis()
        
        # Construyo la base de la interfaz y las pestañas
        self.configurar_estilos()
        
        self.main_container = ttk.Frame(self.root, style="Main.TFrame")
        self.main_container.pack(expand=True, fill='both', padx=15, pady=10)
        
        self.notebook = ttk.Notebook(self.main_container)
        self.notebook.pack(expand=True, fill='both')
        
        self.frame_color = ttk.Frame(self.notebook, style="Tab.TFrame")
        self.frame_imagen = ttk.Frame(self.notebook, style="Tab.TFrame")
        self.frame_r2 = ttk.Frame(self.notebook, style="Tab.TFrame")
        self.frame_r3 = ttk.Frame(self.notebook, style="Tab.TFrame") 
        self.frame_curvas = ttk.Frame(self.notebook, style="Tab.TFrame")
        self.frame_animacion = ttk.Frame(self.notebook, style="Tab.TFrame")
        self.frame_orion = ttk.Frame(self.notebook, style="Tab.TFrame")
        self.frame_crokis = ttk.Frame(self.notebook, style="Tab.TFrame")

        self.notebook.add(self.frame_color, text='   1. Colores   ')
        self.notebook.add(self.frame_imagen, text='   2. Imágenes   ')
        self.notebook.add(self.frame_r2, text='   3. Geometría 2D   ')
        self.notebook.add(self.frame_r3, text='   4. Geometría 3D   ') 
        self.notebook.add(self.frame_curvas, text='   5. Curvas   ')
        self.notebook.add(self.frame_animacion, text='   6. Animación   ')
        self.notebook.add(self.frame_orion, text='   7. Misión Orion 3D   ')
        self.notebook.add(self.frame_crokis, text='   8. Crokis   ')
        
        # Disparo los métodos constructores de cada sección
        self.construir_menu_color()
        self.construir_menu_imagen()
        self.construir_menu_r2()
        self.construir_menu_r3()
        self.construir_menu_curvas()
        self.construir_menu_animacion()
        self.construir_menu_orion()
        self.construir_menu_crokis()

    # Configuro la identidad visual de los controles — Dark Mode espacial
    def configurar_estilos(self):
        style = ttk.Style()
        if 'clam' in style.theme_names():
            style.theme_use('clam')

        # ── Paleta de colores ─────────────────────────────────────────────────
        BG_DARK      = "#1A1D23"   # fondo principal (casi negro)
        BG_PANEL     = "#22262F"   # fondo de paneles y pestañas
        BG_CARD      = "#2A2F3B"   # fondo de tarjetas / LabelFrames
        BG_INPUT     = "#1E2229"   # fondo de entradas de texto
        ACCENT_BLUE  = "#00AEEF"   # azul neón (acento primario)
        ACCENT_GOLD  = "#F0C040"   # dorado (acento secundario)
        ACCENT_RED   = "#E05252"   # rojo de peligro
        ACCENT_DARK  = "#0077A8"   # azul oscuro para hover
        TEXT_PRIMARY = "#E8EAF0"   # texto principal (casi blanco)
        TEXT_MUTED   = "#7A8499"   # texto secundario / hints
        BORDER       = "#3A3F4C"   # bordes sutiles

        # Actualiza el fondo de la ventana raíz
        self.root.configure(bg=BG_DARK)

        # ── Frames ────────────────────────────────────────────────────────────
        style.configure("Main.TFrame",    background=BG_DARK)
        style.configure("Tab.TFrame",     background=BG_PANEL)
        style.configure("Control.TFrame", background=BG_PANEL)

        # ── Labels ────────────────────────────────────────────────────────────
        style.configure("TLabel",
            background=BG_PANEL, foreground=TEXT_PRIMARY,
            font=('Segoe UI', 10))
        style.configure("Header.TLabel",
            font=('Segoe UI', 16, 'bold'),
            foreground=ACCENT_BLUE, background=BG_PANEL)
        style.configure("SubHeader.TLabel",
            font=('Segoe UI', 11, 'bold'),
            foreground=ACCENT_GOLD, background=BG_PANEL)

        # ── Botones ───────────────────────────────────────────────────────────
        style.configure("TButton",
            font=('Segoe UI', 9, 'bold'),
            foreground=BG_DARK, background=ACCENT_BLUE,
            borderwidth=0, relief="flat", padding=(8, 5))
        style.map("TButton",
            background=[('active', ACCENT_DARK), ('pressed', ACCENT_DARK)],
            foreground=[('active', "#FFFFFF")])

        style.configure("Danger.TButton",
            background=ACCENT_RED, foreground="#FFFFFF",
            font=('Segoe UI', 9, 'bold'), borderwidth=0, padding=(8, 5))
        style.map("Danger.TButton",
            background=[('active', "#B03030"), ('pressed', "#B03030")])

        style.configure("Gold.TButton",
            background=ACCENT_GOLD, foreground=BG_DARK,
            font=('Segoe UI', 9, 'bold'), borderwidth=0, padding=(8, 5))
        style.map("Gold.TButton",
            background=[('active', "#C8A020"), ('pressed', "#C8A020")])

        style.configure("Menu.TButton",
            background=BG_CARD, foreground=TEXT_PRIMARY,
            font=('Segoe UI', 10, 'bold'), borderwidth=0, padding=(8, 5))
        style.map("Menu.TButton",
            background=[('active', BORDER), ('pressed', BORDER)])

        # ── Notebook (pestañas) ───────────────────────────────────────────────
        style.configure("TNotebook",
            background=BG_DARK, borderwidth=0, tabmargins=[2, 4, 0, 0])
        style.configure("TNotebook.Tab",
            font=('Segoe UI', 9, 'bold'), padding=[14, 6],
            background=BG_CARD, foreground=TEXT_MUTED,
            borderwidth=0)
        style.map("TNotebook.Tab",
            background=[('selected', ACCENT_BLUE)],
            foreground=[('selected', BG_DARK)])

        # ── Entradas de texto ─────────────────────────────────────────────────
        style.configure("TEntry",
            fieldbackground=BG_INPUT, foreground=TEXT_PRIMARY,
            insertcolor=ACCENT_BLUE, borderwidth=1,
            relief="flat")

        # ── LabelFrames (tarjetas de grupo) ───────────────────────────────────
        style.configure("Grupo.TLabelframe",
            background=BG_CARD, bordercolor=BORDER,
            relief="flat", borderwidth=1)
        style.configure("Grupo.TLabelframe.Label",
            font=('Segoe UI', 9, 'bold'),
            foreground=ACCENT_BLUE, background=BG_CARD)

        # ── Radiobuttons ──────────────────────────────────────────────────────
        style.configure("Radio.TRadiobutton",
            background=BG_PANEL, foreground=TEXT_PRIMARY,
            font=('Segoe UI', 9, 'bold'))
        style.map("Radio.TRadiobutton",
            background=[('active', BG_CARD)])

        # ── Scrollbar ─────────────────────────────────────────────────────────
        style.configure("TScrollbar",
            background=BG_CARD, troughcolor=BG_DARK,
            borderwidth=0, arrowcolor=TEXT_MUTED)

        # ── Scale (sliders) ───────────────────────────────────────────────────
        style.configure("TScale",
            background=BG_PANEL, troughcolor=BG_CARD,
            sliderlength=16)

    # Valido que los datos ingresados en pantalla sean números enteros correctos
    def validar_entrada_numerica(self, valor_str, min_val, max_val, nombre_campo):
        if valor_str.strip() == "": return 0 
        try:
            val = int(valor_str)
            if val < min_val or val > max_val:
                messagebox.showwarning("Rango", f"{nombre_campo} debe estar entre {min_val} y {max_val}.")
                return None
            return val
        except ValueError:
            messagebox.showwarning("Inválida", f"{nombre_campo} solo acepta números enteros.")
            return None

    # Valido que los datos ingresados sean decimales flotantes correctos
    def validar_entrada_float(self, valor_str, min_val, max_val, nombre_campo):
        if valor_str.strip() == "": return 0.0 
        try:
            val = float(valor_str)
            if val < min_val or val > max_val:
                messagebox.showwarning("Rango", f"{nombre_campo} debe estar entre {min_val} y {max_val}.")
                return None
            return val
        except ValueError:
            messagebox.showwarning("Inválida", f"{nombre_campo} solo acepta números decimales.")
            return None

    # Restauro el panel al último estado válido si detecto un error del usuario
    def restaurar_ultimo_valido(self):
        self.sincronizar_interfaz(*self.color_actual_rgb)

    # ==================== MENÚ 1: COLORES ====================

    # Construyo el panel interactivo para conversiones entre modelos de color
    def construir_menu_color(self):
        ttk.Label(self.frame_color, text="Conversor de Modelos de Color", style="Header.TLabel").pack(pady=(10, 5))
        frame_principal = ttk.Frame(self.frame_color, style="Control.TFrame")
        frame_principal.pack(fill='both', expand=True, padx=20, pady=5)

        frame_izq = ttk.Frame(frame_principal, style="Control.TFrame")
        frame_izq.pack(side='left', fill='y', padx=30, pady=10)
        ttk.Label(frame_izq, text="Vista Previa", style="SubHeader.TLabel").pack(pady=(0, 10))
        marco_canvas = tk.Frame(frame_izq, bg="#BDC3C7", bd=2, relief="flat")
        marco_canvas.pack()
        self.canvas_color = tk.Canvas(marco_canvas, width=220, height=220, relief="flat", highlightthickness=0)
        self.canvas_color.pack(padx=3, pady=3)
        ttk.Label(frame_izq, text="HEX", font=('Segoe UI', 14, 'bold')).pack(pady=(20, 2))
        self.entry_hex = ttk.Entry(frame_izq, width=10, font=('Consolas', 14, 'bold'), justify='center')
        self.entry_hex.pack(pady=2)
        self.entry_hex.bind('<KeyRelease>', self.actualizar_desde_hex)
        ttk.Label(frame_izq, text="Hexadecimal", font=('Segoe UI', 10, 'bold'), foreground="#2980B9").pack()
        ttk.Label(frame_izq, text="(#000000 - #FFFFFF)", font=('Segoe UI', 8, 'italic'), foreground="#7F8C8D").pack()

        frame_der = ttk.Frame(frame_principal, style="Control.TFrame")
        frame_der.pack(side='left', fill='both', expand=True, padx=20)

        lf_rgb = ttk.LabelFrame(frame_der, text=" Modelo RGB (Color Aditivo) ", style="Grupo.TLabelframe")
        lf_rgb.pack(fill='x', pady=(0, 10), ipadx=5, ipady=8)
        self.entry_r, self.slider_r = self.crear_columna_modelo(lf_rgb, 0, "R", "Rojo", "0 - 255", self.actualizar_desde_rgb, con_slider=True, max_val=255)
        self.entry_g, self.slider_g = self.crear_columna_modelo(lf_rgb, 1, "G", "Verde", "0 - 255", self.actualizar_desde_rgb, con_slider=True, max_val=255)
        self.entry_b, self.slider_b = self.crear_columna_modelo(lf_rgb, 2, "B", "Azul", "0 - 255", self.actualizar_desde_rgb, con_slider=True, max_val=255)

        lf_hsl = ttk.LabelFrame(frame_der, text=" Modelo HSL (Cilíndrico) ", style="Grupo.TLabelframe")
        lf_hsl.pack(fill='x', pady=10, ipadx=5, ipady=8)
        self.entry_hsl_h, _ = self.crear_columna_modelo(lf_hsl, 0, "H°", "Matiz", "0 - 360", self.actualizar_desde_hsl)
        self.entry_hsl_s, _ = self.crear_columna_modelo(lf_hsl, 1, "S%", "Saturación", "0 - 100", self.actualizar_desde_hsl)
        self.entry_hsl_l, _ = self.crear_columna_modelo(lf_hsl, 2, "L%", "Luminosidad", "0 - 100", self.actualizar_desde_hsl)

        lf_hsv = ttk.LabelFrame(frame_der, text=" Modelo HSV (Cilíndrico) ", style="Grupo.TLabelframe")
        lf_hsv.pack(fill='x', pady=10, ipadx=5, ipady=8)
        self.entry_hsv_h, _ = self.crear_columna_modelo(lf_hsv, 0, "H°", "Matiz", "0 - 360", self.actualizar_desde_hsv)
        self.entry_hsv_s, _ = self.crear_columna_modelo(lf_hsv, 1, "S%", "Saturación", "0 - 100", self.actualizar_desde_hsv)
        self.entry_hsv_v, _ = self.crear_columna_modelo(lf_hsv, 2, "V%", "Valor", "0 - 100", self.actualizar_desde_hsv)

        self.sincronizar_interfaz(*self.color_actual_rgb)

    # Automatizo la creación repetitiva de entradas numéricas y sliders visuales
    def crear_columna_modelo(self, padre, col, letra, nombre, rango, funcion_callback, con_slider=False, max_val=255):
        padre.columnconfigure(col, weight=1)
        frame_col = ttk.Frame(padre, style="Control.TFrame")
        frame_col.grid(row=0, column=col, pady=2)
        ttk.Label(frame_col, text=letra, font=('Segoe UI', 13, 'bold')).pack(pady=(0, 2))
        frame_input = ttk.Frame(frame_col, style="Control.TFrame")
        frame_input.pack()
        entry = ttk.Entry(frame_input, width=6, font=('Consolas', 12), justify='center')
        entry.pack(side='left', padx=(0, 5))
        entry.bind('<KeyRelease>', funcion_callback)
        slider = None
        if con_slider:
            slider = ttk.Scale(frame_input, from_=max_val, to=0, orient="vertical", length=40, command=self.actualizar_desde_sliders_rgb)
            slider.pack(side='left')
        ttk.Label(frame_col, text=nombre, font=('Segoe UI', 10, 'bold'), foreground="#2980B9").pack(pady=(2, 0))
        ttk.Label(frame_col, text=f"({rango})", font=('Segoe UI', 8, 'italic'), foreground="#7F8C8D").pack()
        return entry, slider

    # Inserto valores directamente en la interfaz borrando el contenido previo
    def set_entry(self, entry, valor):
        entry.delete(0, tk.END)
        entry.insert(0, str(valor))

    # Mantengo en sintonía todos los campos numéricos sin importar cuál modifique el usuario
    def sincronizar_interfaz(self, r, g, b, origen="sistema"):
        self.actualizando_color = True
        self.color_actual_rgb = (r, g, b)
        try:
            hex_val = self.motor_color.rgb_a_hex(r, g, b)
            hsl_h, hsl_s, hsl_l = self.motor_color.rgb_a_hsl(r, g, b)
            hsv_h, hsv_s, hsv_v = self.motor_color.rgb_a_hsv(r, g, b)

            if origen != "rgb":
                self.set_entry(self.entry_r, r); self.set_entry(self.entry_g, g); self.set_entry(self.entry_b, b)
            if origen != "sliders_rgb":
                self.slider_r.set(r); self.slider_g.set(g); self.slider_b.set(b)
            if origen != "hex":
                self.set_entry(self.entry_hex, hex_val)
            if origen != "hsl":
                self.set_entry(self.entry_hsl_h, hsl_h); self.set_entry(self.entry_hsl_s, hsl_s); self.set_entry(self.entry_hsl_l, hsl_l)
            if origen != "hsv":
                self.set_entry(self.entry_hsv_h, hsv_h); self.set_entry(self.entry_hsv_s, hsv_s); self.set_entry(self.entry_hsv_v, hsv_v)
            self.canvas_color.config(bg=hex_val)
        except Exception: pass 
        finally: 
            self.actualizando_color = False

    def actualizar_desde_sliders_rgb(self, event=None):
        if self.actualizando_color: return
        try:
            r, g, b = int(float(self.slider_r.get())), int(float(self.slider_g.get())), int(float(self.slider_b.get()))
            self.sincronizar_interfaz(r, g, b, origen="sliders_rgb")
        except ValueError: pass

    def actualizar_desde_rgb(self, event=None):
        if self.actualizando_color: return
        r = self.validar_entrada_numerica(self.entry_r.get(), 0, 255, "Rojo (R)")
        g = self.validar_entrada_numerica(self.entry_g.get(), 0, 255, "Verde (G)")
        b = self.validar_entrada_numerica(self.entry_b.get(), 0, 255, "Azul (B)")
        if None in (r,g,b): return self.restaurar_ultimo_valido()
        self.sincronizar_interfaz(r, g, b, origen="rgb")

    def actualizar_desde_hex(self, event=None):
        if self.actualizando_color: return
        hex_val = self.entry_hex.get().strip()
        if len(hex_val) == 0: return 
        if len(hex_val) >= 6:
            if not hex_val.startswith('#'): hex_val = '#' + hex_val
            try:
                r, g, b = self.motor_color.hex_a_rgb(hex_val)
                self.sincronizar_interfaz(r, g, b, origen="hex")
            except ValueError:
                messagebox.showwarning("HEX Inválido", "El código hexadecimal está corrupto.")
                self.restaurar_ultimo_valido()

    def actualizar_desde_hsl(self, event=None):
        if self.actualizando_color: return
        h = self.validar_entrada_numerica(self.entry_hsl_h.get(), 0, 360, "Matiz HSL")
        s = self.validar_entrada_numerica(self.entry_hsl_s.get(), 0, 100, "Saturación HSL")
        l = self.validar_entrada_numerica(self.entry_hsl_l.get(), 0, 100, "Luminosidad HSL")
        if None in (h,s,l): return self.restaurar_ultimo_valido()
        r, g, b = self.motor_color.hsl_a_rgb(h, s, l)
        self.sincronizar_interfaz(r, g, b, origen="hsl")

    def actualizar_desde_hsv(self, event=None):
        if self.actualizando_color: return
        h = self.validar_entrada_numerica(self.entry_hsv_h.get(), 0, 360, "Matiz HSV")
        s = self.validar_entrada_numerica(self.entry_hsv_s.get(), 0, 100, "Saturación HSV")
        v = self.validar_entrada_numerica(self.entry_hsv_v.get(), 0, 100, "Valor HSV")
        if None in (h,s,v): return self.restaurar_ultimo_valido()
        r, g, b = self.motor_color.hsv_a_rgb(h, s, v)
        self.sincronizar_interfaz(r, g, b, origen="hsv")


    # ==================== MENÚ 2: TRATAMIENTO DE IMÁGENES ====================

    # Construyo el panel de control para transformaciones de píxel y tensores
    def construir_menu_imagen(self):
        ttk.Label(self.frame_imagen, text="Estudio de Tratamiento de Imagen 2D", style="Header.TLabel").pack(pady=10)
        
        frame_top = ttk.Frame(self.frame_imagen, style="Control.TFrame")
        frame_top.pack(fill='x', padx=20, pady=5)
        
        ttk.Button(frame_top, text="📁 Cargar Imagen", command=self.cargar_archivo_imagen).pack(side='left', padx=5)
        ttk.Button(frame_top, text="↩ Deshacer", command=self.deshacer_img, style="Danger.TButton").pack(side='left', padx=5)
        
        self.panel_img_visible = False
        ttk.Button(frame_top, text="☰ Parámetros Matemáticos", command=self.toggle_panel_img, style="Menu.TButton").pack(side='right', padx=5)
        
        self.frame_cuerpo_img = ttk.Frame(self.frame_imagen, style="Control.TFrame")
        self.frame_cuerpo_img.pack(fill='both', expand=True, padx=20, pady=5)

        self.frame_panel_contenedor_img = ttk.Frame(self.frame_cuerpo_img, style="Control.TFrame", width=320)
        self.canvas_panel_img = tk.Canvas(self.frame_panel_contenedor_img, bg="white", highlightthickness=0, width=320)
        self.scrollbar_panel_img = ttk.Scrollbar(self.frame_panel_contenedor_img, orient="vertical", command=self.canvas_panel_img.yview)
        self.frame_panel_lateral_img = ttk.Frame(self.canvas_panel_img, style="Control.TFrame")

        self.canvas_panel_img.create_window((0, 0), window=self.frame_panel_lateral_img, anchor="nw")
        self.canvas_panel_img.configure(yscrollcommand=self.scrollbar_panel_img.set)
        self.canvas_panel_img.pack(side="left", fill="both", expand=True)
        self.scrollbar_panel_img.pack(side="right", fill="y")
        self.frame_panel_lateral_img.bind("<Configure>", lambda e: self.canvas_panel_img.configure(scrollregion=self.canvas_panel_img.bbox("all")))

        ttk.Label(self.frame_panel_lateral_img, text="Transformaciones de Píxel", font=('Segoe UI', 11, 'bold')).pack(pady=(0, 10))
        
        lf_alfa = ttk.LabelFrame(self.frame_panel_lateral_img, text=" Opacidad Escalar ", style="Grupo.TLabelframe")
        lf_alfa.pack(fill='x', pady=5, ipadx=5, ipady=5)
        ttk.Label(lf_alfa, text="Alfa (0.0-1.0):").grid(row=0, column=0, padx=5, pady=2)
        self.entry_alfa = ttk.Entry(lf_alfa, justify='center', width=6)
        self.entry_alfa.insert(0, "0.5")
        self.entry_alfa.grid(row=0, column=1, padx=5, pady=2)
        ttk.Button(lf_alfa, text="Aplicar", command=self.cmd_transparencia).grid(row=0, column=2, padx=5, pady=2)

        lf_escala = ttk.LabelFrame(self.frame_panel_lateral_img, text=" Escalamiento Afín ", style="Grupo.TLabelframe")
        lf_escala.pack(fill='x', pady=5, ipadx=5, ipady=5)
        ttk.Label(lf_escala, text="Factor (ej. 2.0):").grid(row=0, column=0, padx=5, pady=2)
        self.entry_escala = ttk.Entry(lf_escala, justify='center', width=6)
        self.entry_escala.insert(0, "0.5")
        self.entry_escala.grid(row=0, column=1, padx=5, pady=2)
        ttk.Button(lf_escala, text="Aplicar", command=self.cmd_escala).grid(row=0, column=2, padx=5, pady=2)

        lf_rotar = ttk.LabelFrame(self.frame_panel_lateral_img, text=" Rotación Trigonométrica ", style="Grupo.TLabelframe")
        lf_rotar.pack(fill='x', pady=5, ipadx=5, ipady=5)
        ttk.Label(lf_rotar, text="Grados (°):").grid(row=0, column=0, padx=5, pady=2)
        self.entry_rotacion = ttk.Entry(lf_rotar, justify='center', width=6)
        self.entry_rotacion.insert(0, "45")
        self.entry_rotacion.grid(row=0, column=1, padx=5, pady=2)
        ttk.Button(lf_rotar, text="Aplicar", command=self.cmd_rotar).grid(row=0, column=2, padx=5, pady=2)

        lf_luz = ttk.LabelFrame(self.frame_panel_lateral_img, text=" Operaciones Lineales ", style="Grupo.TLabelframe")
        lf_luz.pack(fill='x', pady=5, ipadx=5, ipady=5)
        ttk.Label(lf_luz, text="Contraste:").grid(row=0, column=0, padx=5, pady=2)
        self.entry_contraste = ttk.Entry(lf_luz, justify='center', width=5)
        self.entry_contraste.insert(0, "1.3")
        self.entry_contraste.grid(row=0, column=1, padx=5, pady=2)
        ttk.Label(lf_luz, text="Brillo:").grid(row=1, column=0, padx=5, pady=2)
        self.entry_brillo = ttk.Entry(lf_luz, justify='center', width=5)
        self.entry_brillo.insert(0, "40")
        self.entry_brillo.grid(row=1, column=1, padx=5, pady=2)
        ttk.Button(lf_luz, text="Aplicar", command=self.cmd_luces).grid(row=0, column=2, rowspan=2, padx=10, pady=2)

        lf_efectos = ttk.LabelFrame(self.frame_panel_lateral_img, text=" Efectos y Fractal ", style="Grupo.TLabelframe")
        lf_efectos.pack(fill='x', pady=5, ipadx=5, ipady=5)
        frame_grid_efectos = ttk.Frame(lf_efectos, style="Control.TFrame")
        frame_grid_efectos.pack(fill='x', padx=5, pady=2)
        ttk.Button(frame_grid_efectos, text="Recortar", command=lambda: self.ejecutar_img_y_actualizar(self.procesador_img.recortar_centro)).grid(row=0, column=0, padx=2, pady=2, sticky='ew')
        ttk.Button(frame_grid_efectos, text="Espejo ↔", command=lambda: self.ejecutar_img_y_actualizar(self.procesador_img.voltear_horizontal)).grid(row=0, column=1, padx=2, pady=2, sticky='ew')
        ttk.Button(frame_grid_efectos, text="Grises", command=lambda: self.ejecutar_img_y_actualizar(self.procesador_img.aplicar_escala_grises)).grid(row=1, column=0, columnspan=2, padx=2, pady=2, sticky='ew')
        frame_grid_efectos.columnconfigure(0, weight=1); frame_grid_efectos.columnconfigure(1, weight=1)
        ttk.Separator(lf_efectos, orient='horizontal').pack(fill='x', pady=8, padx=10)

        ttk.Label(lf_efectos, text="Motor Fractal Interactivo", font=('Segoe UI', 9, 'bold'), foreground="#154360").pack()
        ttk.Button(lf_efectos, text="🌌 Generar Fractal Base", command=self.iniciar_modo_fractal).pack(fill='x', padx=10, pady=5)
        
        self.var_modo_zoom = tk.StringVar(value="in")
        frame_radios = ttk.Frame(lf_efectos, style="Control.TFrame")
        frame_radios.pack(fill='x', padx=10, pady=2)
        ttk.Radiobutton(frame_radios, text="Zoom (+)", variable=self.var_modo_zoom, value="in", style="Radio.TRadiobutton").pack(side='left', expand=True)
        ttk.Radiobutton(frame_radios, text="Zoom (-)", variable=self.var_modo_zoom, value="out", style="Radio.TRadiobutton").pack(side='left', expand=True)
        ttk.Label(
            lf_efectos,
            text="Clic izq: zoom in  |  Clic der: zoom out  |  Rueda: zoom suave",
            justify="center", font=('Segoe UI', 8, 'italic'), foreground="#7F8C8D"
        ).pack(pady=(2, 5))

        # ── Lienzo fractal: Figure de Matplotlib embebida en Tkinter ─────────
        # Usamos FigureCanvasTkAgg para poder conectar button_press_event y
        # scroll_event de Matplotlib, que nos dan coordenadas del plano complejo
        # directamente — sin necesidad de convertir píxeles manualmente.
        frame_lienzo = tk.Frame(self.frame_cuerpo_img, bg="#1A1D23", bd=2, relief="groove")
        frame_lienzo.pack(side='left', expand=True, fill='both', padx=(10, 0))

        self.fig_fractal = Figure(figsize=(6, 5), dpi=100, facecolor="#1A1D23")
        self.ax_fractal  = self.fig_fractal.add_subplot(111)
        self.ax_fractal.set_axis_off()
        self.fig_fractal.subplots_adjust(left=0, right=1, top=1, bottom=0)

        self.canvas_fractal_widget = FigureCanvasTkAgg(self.fig_fractal, master=frame_lienzo)
        self.canvas_fractal_widget.get_tk_widget().pack(expand=True, fill='both')

        # Conecta los eventos del mouse al canvas de Matplotlib
        self.canvas_fractal_widget.mpl_connect("button_press_event",  self._fractal_on_click)
        self.canvas_fractal_widget.mpl_connect("scroll_event",        self._fractal_on_scroll)

        # Mantiene compatibilidad con el resto del código que usa lbl_imagen_render
        # para imágenes normales (no fractal). Lo creamos oculto.
        self.lbl_imagen_render = tk.Label(frame_lienzo, bg="#1A1D23")
        # No se hace pack aquí — se muestra/oculta según el modo activo

    def iniciar_modo_fractal(self):
        """Resetea el estado y genera el fractal base en el canvas de Matplotlib."""
        self.modo_fractal  = True
        self.fractal_cx    = -0.5
        self.fractal_cy    = 0.0
        self.fractal_zoom  = 1.0
        self.var_modo_zoom.set("in")
        # Oculta la imagen normal si estaba visible
        self.lbl_imagen_render.pack_forget()
        # Muestra el canvas de Matplotlib
        self.canvas_fractal_widget.get_tk_widget().pack(expand=True, fill='both')
        self._recalcular_y_dibujar_fractal()

    def _recalcular_y_dibujar_fractal(self):
        """
        Nucleo matematico: llama al motor, obtiene la imagen BGR de OpenCV,
        la convierte a RGB y la muestra con imshow en el eje de Matplotlib.
        Los limites del plano complejo se guardan en self._fractal_extent para
        que los eventos del mouse puedan convertir coordenadas de pantalla a
        coordenadas complejas sin calculos adicionales.
        """
        limites = self.procesador_img.generar_fractal(
            self.fractal_cx, self.fractal_cy, self.fractal_zoom
        )
        # generar_fractal devuelve (x_min, x_max, y_min, y_max)
        self._fractal_extent = limites   # (x_min, x_max, y_min, y_max)

        # Convierte BGR (OpenCV) → RGB (Matplotlib)
        import cv2
        img_rgb = cv2.cvtColor(self.procesador_img.imagen_cv, cv2.COLOR_BGR2RGB)

        self.ax_fractal.clear()
        self.ax_fractal.set_axis_off()
        # extent=[x_min, x_max, y_min, y_max] hace que Matplotlib mapee cada
        # pixel a su coordenada compleja real — los eventos del mouse devuelven
        # directamente xdata/ydata en el plano complejo.
        x_min, x_max, y_min, y_max = limites
        self.ax_fractal.imshow(
            img_rgb,
            origin='lower',
            extent=[x_min, x_max, y_min, y_max],
            aspect='auto',
            interpolation='bilinear'
        )
        self.fig_fractal.subplots_adjust(left=0, right=1, top=1, bottom=0)
        self.canvas_fractal_widget.draw()

    def _fractal_on_click(self, event):
        """
        button_press_event de Matplotlib.
        Boton 1 (izquierdo) → zoom in centrado en el clic.
        Boton 3 (derecho)   → zoom out centrado en el clic.
        event.xdata / event.ydata ya estan en coordenadas del plano complejo
        gracias al extent que configuramos en imshow.
        """
        if not self.modo_fractal: return
        if event.xdata is None or event.ydata is None: return  # clic fuera del eje

        # El nuevo centro es exactamente donde hizo clic el usuario
        self.fractal_cx = event.xdata
        self.fractal_cy = event.ydata

        if event.button == 1:   # izquierdo — acercar
            if self.fractal_zoom < 1e12:
                self.fractal_zoom *= 2.5
        elif event.button == 3: # derecho — alejar
            if self.fractal_zoom > 0.5:
                self.fractal_zoom /= 2.5

        self._recalcular_y_dibujar_fractal()

    def _fractal_on_scroll(self, event):
        """
        scroll_event de Matplotlib — zoom suave con la rueda del raton.
        Rueda arriba (step > 0) → zoom in.
        Rueda abajo  (step < 0) → zoom out.
        El centro del zoom sigue al cursor para una navegacion natural.
        """
        if not self.modo_fractal: return
        if event.xdata is None or event.ydata is None: return

        # Centra el zoom en la posicion del cursor
        self.fractal_cx = event.xdata
        self.fractal_cy = event.ydata

        if event.step > 0:
            if self.fractal_zoom < 1e12:
                self.fractal_zoom *= 1.5
        else:
            if self.fractal_zoom > 0.5:
                self.fractal_zoom /= 1.5

        self._recalcular_y_dibujar_fractal()

    # Los metodos click_izquierdo_zoom, inicio_paneo y fin_paneo se mantienen
    # para el modo imagen normal (no fractal). Solo actuan si modo_fractal=False.

    def click_izquierdo_zoom(self, event):
        if self.modo_fractal: return   # el fractal usa _fractal_on_click
        try:
            w = self.lbl_imagen_render.image.width()
            h = self.lbl_imagen_render.image.height()
            nx = event.x / w
            ny = event.y / h
            rango_x = 3.0 / self.fractal_zoom
            rango_y = 3.0 / self.fractal_zoom
            x_min = self.fractal_cx - rango_x / 2
            y_min = self.fractal_cy - rango_y / 2
            self.fractal_cx = x_min + nx * rango_x
            self.fractal_cy = y_min + ny * rango_y
            zoom_in = (self.var_modo_zoom.get() == "in")
            if zoom_in:
                if self.fractal_zoom < 50000.0: self.fractal_zoom *= 2.0
            else:
                if self.fractal_zoom > 0.5:     self.fractal_zoom /= 2.0
            self.ejecutar_img_y_actualizar(
                lambda: self.procesador_img.generar_fractal(self.fractal_cx, self.fractal_cy, self.fractal_zoom)
            )
        except Exception: pass

    def inicio_paneo(self, event):
        if self.modo_fractal: return
        self.pan_start_x = event.x
        self.pan_start_y = event.y

    def fin_paneo(self, event):
        if self.modo_fractal: return
        delta_x_fisico = event.x - self.pan_start_x
        delta_y_fisico = event.y - self.pan_start_y
        if abs(delta_x_fisico) < 5 and abs(delta_y_fisico) < 5: return
        try:
            w = self.lbl_imagen_render.image.width()
            h = self.lbl_imagen_render.image.height()
            rango_x = 3.0 / self.fractal_zoom
            rango_y = 3.0 / self.fractal_zoom
            self.fractal_cx -= (delta_x_fisico / w) * rango_x
            self.fractal_cy -= (delta_y_fisico / h) * rango_y
            self.ejecutar_img_y_actualizar(
                lambda: self.procesador_img.generar_fractal(self.fractal_cx, self.fractal_cy, self.fractal_zoom)
            )
        except Exception: pass

    def cmd_transparencia(self):
        val = self.validar_entrada_float(self.entry_alfa.get(), 0.0, 1.0, "Alfa (Transparencia)")
        if val is not None: self.ejecutar_img_y_actualizar(lambda: self.procesador_img.aplicar_transparencia(val))

    def cmd_escala(self):
        val = self.validar_entrada_float(self.entry_escala.get(), 0.1, 5.0, "Factor de Escala")
        if val is not None: self.ejecutar_img_y_actualizar(lambda: self.procesador_img.redimensionar_imagen(val))

    def cmd_rotar(self):
        val = self.validar_entrada_numerica(self.entry_rotacion.get(), -360, 360, "Grados de Rotación")
        if val is not None: self.ejecutar_img_y_actualizar(lambda: self.procesador_img.rotar_imagen(val))

    def cmd_luces(self):
        contraste = self.validar_entrada_float(self.entry_contraste.get(), 0.1, 5.0, "Contraste (Alfa)")
        brillo = self.validar_entrada_numerica(self.entry_brillo.get(), -255, 255, "Brillo (Beta)")
        if contraste is not None and brillo is not None:
            self.ejecutar_img_y_actualizar(lambda: self.procesador_img.ajustar_brillo_contraste(contraste, brillo))

    def toggle_panel_img(self):
        if self.panel_img_visible:
            self.frame_panel_contenedor_img.pack_forget() 
            self.panel_img_visible = False
        else:
            self.frame_panel_contenedor_img.pack(side='left', fill='y', padx=(0, 10))
            self.panel_img_visible = True

    def cargar_archivo_imagen(self):
        ruta = filedialog.askopenfilename(filetypes=[("Imágenes", "*.jpg *.jpeg *.png *.bmp")])
        if ruta:
            self.modo_fractal = False
            if self.procesador_img.cargar_imagen(ruta):
                self.actualizar_vista_imagen()

    def ejecutar_img_y_actualizar(self, funcion_procesador):
        funcion_procesador()
        self.actualizar_vista_imagen()

    def deshacer_img(self):
        if self.procesador_img.deshacer():
            self.actualizar_vista_imagen()
        else:
            messagebox.showinfo("ChromaSys", "No hay más acciones para deshacer.")

    def actualizar_vista_imagen(self):
        """
        Muestra la imagen normal (no fractal) en lbl_imagen_render.
        Oculta el canvas de Matplotlib del fractal para que no se superponga.
        """
        # Cuando se carga una imagen normal, el canvas del fractal se oculta
        self.canvas_fractal_widget.get_tk_widget().pack_forget()
        img_tk = self.procesador_img.obtener_imagen_tk(max_width=800, max_height=500)
        if img_tk:
            self.lbl_imagen_render.config(image=img_tk)
            self.lbl_imagen_render.image = img_tk
            self.lbl_imagen_render.pack(expand=True)

    # ==================== MENÚ 3: GEOMETRÍA 2D ====================

    # Construyo el panel para transformaciones con matrices de 3x3
    def construir_menu_r2(self):
        ttk.Label(self.frame_r2, text="Simulador de Álgebra Lineal Espacial (2D)", style="Header.TLabel").pack(pady=10)
        
        frame_top = ttk.Frame(self.frame_r2, style="Control.TFrame")
        frame_top.pack(fill='x', padx=20, pady=5)
        
        ttk.Button(frame_top, text="↩ Deshacer Matemático", command=self.deshacer_r2, style="Danger.TButton").pack(side='left', padx=5)
        
        self.panel_r2_visible = True 
        ttk.Button(frame_top, text="☰ Controles Algebraicos", command=self.toggle_panel_r2, style="Menu.TButton").pack(side='right', padx=5)
        
        self.frame_cuerpo_r2 = ttk.Frame(self.frame_r2, style="Control.TFrame")
        self.frame_cuerpo_r2.pack(fill='both', expand=True, padx=20, pady=5)

        self.frame_panel_contenedor_r2 = ttk.Frame(self.frame_cuerpo_r2, style="Control.TFrame", width=340)
        self.canvas_panel_r2 = tk.Canvas(self.frame_panel_contenedor_r2, bg="white", highlightthickness=0, width=340)
        self.scrollbar_panel_r2 = ttk.Scrollbar(self.frame_panel_contenedor_r2, orient="vertical", command=self.canvas_panel_r2.yview)
        self.frame_panel_lateral_r2 = ttk.Frame(self.canvas_panel_r2, style="Control.TFrame")

        self.canvas_panel_r2.create_window((0, 0), window=self.frame_panel_lateral_r2, anchor="nw")
        self.canvas_panel_r2.configure(yscrollcommand=self.scrollbar_panel_r2.set)

        self.canvas_panel_r2.pack(side="left", fill="both", expand=True)
        self.scrollbar_panel_r2.pack(side="right", fill="y")
        self.frame_panel_lateral_r2.bind("<Configure>", lambda e: self.canvas_panel_r2.configure(scrollregion=self.canvas_panel_r2.bbox("all")))
        self.frame_panel_contenedor_r2.pack(side='left', fill='y', padx=(0, 10))

        ttk.Label(self.frame_panel_lateral_r2, text="Transformaciones Afines", font=('Segoe UI', 11, 'bold')).pack(pady=(0, 5))

        lf_gen = ttk.LabelFrame(self.frame_panel_lateral_r2, text=" 1. Generación Base ", style="Grupo.TLabelframe")
        lf_gen.pack(fill='x', pady=5, ipadx=5, ipady=5)
        ttk.Label(lf_gen, text="N° Lados:").grid(row=0, column=0, padx=5, pady=2)
        self.entry_n_lados = ttk.Entry(lf_gen, justify='center', width=5)
        self.entry_n_lados.insert(0, "4")
        self.entry_n_lados.grid(row=0, column=1, padx=5, pady=2)
        ttk.Button(lf_gen, text="Dibujar", command=self.cmd_dibujar_poligono).grid(row=0, column=2, padx=5, pady=2)
        ttk.Button(lf_gen, text="Fractal Koch", command=self.cmd_fractal_r2).grid(row=1, column=0, columnspan=3, pady=5, sticky='ew', padx=5)

        lf_trans = ttk.LabelFrame(self.frame_panel_lateral_r2, text=" 2. Traslación Matricial ", style="Grupo.TLabelframe")
        lf_trans.pack(fill='x', pady=5, ipadx=5, ipady=5)
        ttk.Label(lf_trans, text="Tx:").grid(row=0, column=0, padx=5)
        self.entry_tx = ttk.Entry(lf_trans, justify='center', width=5)
        self.entry_tx.insert(0, "50")
        self.entry_tx.grid(row=0, column=1, padx=5)
        ttk.Label(lf_trans, text="Ty:").grid(row=0, column=2, padx=5)
        self.entry_ty = ttk.Entry(lf_trans, justify='center', width=5)
        self.entry_ty.insert(0, "30")
        self.entry_ty.grid(row=0, column=3, padx=5)
        ttk.Button(lf_trans, text="Trasladar", command=self.cmd_trasladar_r2).grid(row=1, column=0, columnspan=4, pady=5, sticky='ew', padx=5)

        lf_esc = ttk.LabelFrame(self.frame_panel_lateral_r2, text=" 3. Escalamiento Afín ", style="Grupo.TLabelframe")
        lf_esc.pack(fill='x', pady=5, ipadx=5, ipady=5)
        ttk.Label(lf_esc, text="Sx:").grid(row=0, column=0, padx=5)
        self.entry_sx = ttk.Entry(lf_esc, justify='center', width=5)
        self.entry_sx.insert(0, "1.5")
        self.entry_sx.grid(row=0, column=1, padx=5)
        ttk.Label(lf_esc, text="Sy:").grid(row=0, column=2, padx=5)
        self.entry_sy = ttk.Entry(lf_esc, justify='center', width=5)
        self.entry_sy.insert(0, "1.5")
        self.entry_sy.grid(row=0, column=3, padx=5)
        ttk.Button(lf_esc, text="Escalar", command=self.cmd_escalar_r2).grid(row=1, column=0, columnspan=4, pady=5, sticky='ew', padx=5)

        lf_rot = ttk.LabelFrame(self.frame_panel_lateral_r2, text=" 4. Rotación Trigonométrica ", style="Grupo.TLabelframe")
        lf_rot.pack(fill='x', pady=5, ipadx=5, ipady=5)
        ttk.Label(lf_rot, text="Grados (°):").grid(row=0, column=0, padx=5)
        self.entry_rot_r2 = ttk.Entry(lf_rot, justify='center', width=6)
        self.entry_rot_r2.insert(0, "45")
        self.entry_rot_r2.grid(row=0, column=1, padx=5)
        ttk.Button(lf_rot, text="Rotar", command=self.cmd_rotar_r2).grid(row=0, column=2, padx=5)

        lf_sesgo = ttk.LabelFrame(self.frame_panel_lateral_r2, text=" 5. Sesgo (Shear) ", style="Grupo.TLabelframe")
        lf_sesgo.pack(fill='x', pady=5, ipadx=5, ipady=5)
        ttk.Label(lf_sesgo, text="Factor X:").grid(row=0, column=0, padx=5)
        self.entry_sesgo_x = ttk.Entry(lf_sesgo, justify='center', width=6)
        self.entry_sesgo_x.insert(0, "0.5")
        self.entry_sesgo_x.grid(row=0, column=1, padx=5)
        ttk.Button(lf_sesgo, text="Sesgar X", command=self.cmd_sesgar_x).grid(row=0, column=2, padx=5, pady=2)
        ttk.Label(lf_sesgo, text="Factor Y:").grid(row=1, column=0, padx=5)
        self.entry_sesgo_y = ttk.Entry(lf_sesgo, justify='center', width=6)
        self.entry_sesgo_y.insert(0, "0.5")
        self.entry_sesgo_y.grid(row=1, column=1, padx=5)
        ttk.Button(lf_sesgo, text="Sesgar Y", command=self.cmd_sesgar_y).grid(row=1, column=2, padx=5, pady=2)

        lf_casos = ttk.LabelFrame(self.frame_panel_lateral_r2, text=" 6. Casos de Estudio ", style="Grupo.TLabelframe")
        lf_casos.pack(fill='x', pady=10, ipadx=5, ipady=5)
        
        ttk.Label(lf_casos, text="Grafo Dinámico 1 (Bicicleta)", font=('Segoe UI', 9, 'bold')).pack(pady=(5,2))
        frame_c1 = ttk.Frame(lf_casos, style="Control.TFrame")
        frame_c1.pack(fill='x')
        ttk.Button(frame_c1, text="Cargar Grafo", command=lambda: self.ejecutar_r2_y_actualizar(self.motor_r2.cargar_demostracion_bicicleta)).pack(side='left', padx=5, expand=True, fill='x')
        ttk.Button(frame_c1, text="Aplicar Sesgo X", command=lambda: self.ejecutar_r2_y_actualizar(lambda: self.motor_r2.sesgar_x(0.5)), style="Gold.TButton").pack(side='left', padx=5, expand=True, fill='x')
        
        ttk.Label(lf_casos, text="Transformación Compuesta T", font=('Segoe UI', 9, 'bold')).pack(pady=(10,2))
        frame_c2 = ttk.Frame(lf_casos, style="Control.TFrame")
        frame_c2.pack(fill='x')
        ttk.Button(frame_c2, text="Cargar Base", command=lambda: self.ejecutar_r2_y_actualizar(self.motor_r2.cargar_octagono_profesor)).pack(side='left', padx=5, expand=True, fill='x')
        ttk.Button(frame_c2, text="Resolver Matriz T", command=lambda: self.ejecutar_r2_y_actualizar(self.motor_r2.resolver_transformacion_t), style="Gold.TButton").pack(side='left', padx=5, expand=True, fill='x')

        lf_ref = ttk.LabelFrame(self.frame_panel_lateral_r2, text=" Extras ", style="Grupo.TLabelframe")
        lf_ref.pack(fill='x', pady=5, ipadx=5, ipady=5)
        ttk.Button(lf_ref, text="Reflejar X", command=lambda: self.ejecutar_r2_y_actualizar(self.motor_r2.reflejar_x)).grid(row=0, column=0, padx=2, pady=2, sticky='ew')
        ttk.Button(lf_ref, text="Reflejar Y", command=lambda: self.ejecutar_r2_y_actualizar(self.motor_r2.reflejar_y)).grid(row=0, column=1, padx=2, pady=2, sticky='ew')
        ttk.Button(lf_ref, text="Clipping", command=lambda: self.ejecutar_r2_y_actualizar(self.motor_r2.recortar_limites)).grid(row=1, column=0, columnspan=2, padx=2, pady=2, sticky='ew')
        lf_ref.columnconfigure(0, weight=1); lf_ref.columnconfigure(1, weight=1)

        lf_zoom = ttk.LabelFrame(self.frame_panel_lateral_r2, text=" Vista de Cámara (Zoom) ", style="Grupo.TLabelframe")
        lf_zoom.pack(fill='x', pady=10, ipadx=5, ipady=5)
        self.var_zoom_r2 = tk.DoubleVar(value=1.0)
        self.slider_zoom_r2 = ttk.Scale(lf_zoom, from_=0.1, to=5.0, variable=self.var_zoom_r2, orient="horizontal", command=self.actualizar_zoom_r2)
        self.slider_zoom_r2.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(self.frame_panel_lateral_r2, text="Línea punteada gris: Estado anterior\nLínea a color: Estado actual", justify="center", font=('Segoe UI', 8, 'italic'), foreground="#7F8C8D").pack(pady=5)

        frame_lienzo_r2 = tk.Frame(self.frame_cuerpo_r2, bg="#34495E", bd=3, relief="sunken")
        frame_lienzo_r2.pack(side='left', expand=True, fill='both', padx=(10, 0))
        
        self.canvas_w = 900
        self.canvas_h = 450
        self.canvas_r2 = tk.Canvas(frame_lienzo_r2, width=self.canvas_w, height=self.canvas_h, bg="#FFFFFF", highlightthickness=0)
        self.canvas_r2.pack(expand=True, fill='both')
        
        self.canvas_r2.bind("<Configure>", self.al_redimensionar_canvas)
        
        self.motor_r2.generar_poligono_regular(4)
        self.dibujar_plano()

    def toggle_panel_r2(self):
        if self.panel_r2_visible:
            self.frame_panel_contenedor_r2.pack_forget() 
            self.panel_r2_visible = False
        else:
            self.frame_panel_contenedor_r2.pack(side='left', fill='y', padx=(0, 10))
            self.panel_r2_visible = True

    def cmd_dibujar_poligono(self):
        n = self.validar_entrada_numerica(self.entry_n_lados.get(), 3, 20, "Número de Lados")
        if n is not None: 
            self.motor_r2.generar_poligono_regular(n, radio=100.0)
            self.dibujar_plano()

    def cmd_fractal_r2(self):
        iteraciones_dinamicas = min(7, int(3 + self.zoom_r2))
        self.motor_r2.generar_fractal_koch(iteraciones_dinamicas, tamaño=200.0)
        self.dibujar_plano()

    def cmd_trasladar_r2(self):
        tx = self.validar_entrada_float(self.entry_tx.get(), -500.0, 500.0, "Traslación X")
        ty = self.validar_entrada_float(self.entry_ty.get(), -500.0, 500.0, "Traslación Y")
        if tx is not None and ty is not None:
            self.ejecutar_r2_y_actualizar(lambda: self.motor_r2.trasladar(tx, ty))

    def cmd_escalar_r2(self):
        sx = self.validar_entrada_float(self.entry_sx.get(), 0.1, 5.0, "Escala X")
        sy = self.validar_entrada_float(self.entry_sy.get(), 0.1, 5.0, "Escala Y")
        if sx is not None and sy is not None:
            self.ejecutar_r2_y_actualizar(lambda: self.motor_r2.escalar(sx, sy))

    def cmd_rotar_r2(self):
        ang = self.validar_entrada_numerica(self.entry_rot_r2.get(), -360, 360, "Grados")
        if ang is not None:
            self.ejecutar_r2_y_actualizar(lambda: self.motor_r2.rotar(ang))

    def cmd_sesgar_x(self):
        sx = self.validar_entrada_float(self.entry_sesgo_x.get(), -5.0, 5.0, "Factor Sesgo X")
        if sx is not None:
            self.ejecutar_r2_y_actualizar(lambda: self.motor_r2.sesgar_x(sx))
            
    def cmd_sesgar_y(self):
        sy = self.validar_entrada_float(self.entry_sesgo_y.get(), -5.0, 5.0, "Factor Sesgo Y")
        if sy is not None:
            self.ejecutar_r2_y_actualizar(lambda: self.motor_r2.sesgar_y(sy))

    def ejecutar_r2_y_actualizar(self, funcion_matematica):
        if self.motor_r2.vertices is None: 
            return messagebox.showinfo("Aviso", "Genera una figura primero.")
        funcion_matematica()
        self.dibujar_plano()

    def actualizar_zoom_r2(self, event=None):
        self.zoom_r2 = float(self.var_zoom_r2.get())
        if getattr(self.motor_r2, 'es_fractal', False):
            self.cmd_fractal_r2()
        else:
            self.dibujar_plano()

    def al_redimensionar_canvas(self, event):
        self.canvas_w = event.width
        self.canvas_h = event.height
        self.dibujar_plano()

    def deshacer_r2(self):
        if self.motor_r2.deshacer(): self.dibujar_plano()
        else: messagebox.showinfo("ChromaSys", "No hay operaciones en el historial.")

    # Extraigo la matriz matemática de R2 y la renderizo interpretando grafos, círculos y coordenadas
    def dibujar_plano(self):
        self.canvas_r2.delete("all")
        cx, cy = self.canvas_w / 2, self.canvas_h / 2
        
        paso_grid = int(50 * self.zoom_r2)
        if paso_grid > 5: 
            for x in range(int(cx), self.canvas_w, paso_grid): self.canvas_r2.create_line(x, 0, x, self.canvas_h, fill="#EBF5FB")
            for x in range(int(cx), 0, -paso_grid): self.canvas_r2.create_line(x, 0, x, self.canvas_h, fill="#EBF5FB")
            for y in range(int(cy), self.canvas_h, paso_grid): self.canvas_r2.create_line(0, y, self.canvas_w, y, fill="#EBF5FB")
            for y in range(int(cy), 0, -paso_grid): self.canvas_r2.create_line(0, y, self.canvas_w, y, fill="#EBF5FB")

        self.canvas_r2.create_line(0, cy, self.canvas_w, cy, fill="#BDC3C7", width=2)
        self.canvas_r2.create_line(cx, 0, cx, self.canvas_h, fill="#BDC3C7", width=2)
        self.canvas_r2.create_text(self.canvas_w - 20, cy - 15, text="+X", font=('Segoe UI', 10, 'bold'), fill="#7F8C8D")
        self.canvas_r2.create_text(cx + 15, 20, text="+Y", font=('Segoe UI', 10, 'bold'), fill="#7F8C8D")

        # 1. Recupero la matriz de coordenadas anterior para el efecto sombra (Ghosting)
        coords_prev, aristas_prev, _ = self.motor_r2.obtener_datos_anteriores_dibujo()
        if coords_prev:
            for i, j in aristas_prev:
                # Verifico que la topología del grafo coincida para evitar un IndexError
                if i < len(coords_prev) and j < len(coords_prev):
                    px1, py1 = coords_prev[i]
                    px2, py2 = coords_prev[j]
                    cpx1, cpy1 = cx + (px1 * self.zoom_r2), cy - (py1 * self.zoom_r2)
                    cpx2, cpy2 = cx + (px2 * self.zoom_r2), cy - (py2 * self.zoom_r2)
                    self.canvas_r2.create_line(cpx1, cpy1, cpx2, cpy2, fill="#BDC3C7", width=2.0, dash=(4, 4))
                
        # 2. Extraigo la matriz actual con sus aristas y círculos
        coordenadas, aristas, circulos = self.motor_r2.obtener_datos_dibujo()
        if not coordenadas: return

        color_linea = "#{:06x}".format(random.randint(0x222222, 0xAAAAAA)) 
        
        # Trazo las líneas de conexión basándome en el modelo de grafos de la matriz
        for i, j in aristas:
            x1, y1 = coordenadas[i]
            x2, y2 = coordenadas[j]
            cx1, cy1 = cx + (x1 * self.zoom_r2), cy - (y1 * self.zoom_r2)
            cx2, cy2 = cx + (x2 * self.zoom_r2), cy - (y2 * self.zoom_r2)
            self.canvas_r2.create_line(cx1, cy1, cx2, cy2, fill=color_linea, width=2.5)

        # Proyecto los círculos nativos evaluando la matriz de coordenadas
        for idx_centro, radio_escalar in circulos:
            x_centro, y_centro = coordenadas[idx_centro]
            cx_centro = cx + (x_centro * self.zoom_r2)
            cy_centro = cy - (y_centro * self.zoom_r2)
            r_pantalla = radio_escalar * 50.0 * self.zoom_r2 
            self.canvas_r2.create_oval(cx_centro - r_pantalla, cy_centro - r_pantalla, 
                                       cx_centro + r_pantalla, cy_centro + r_pantalla, 
                                       outline=color_linea, width=2.5)

        # Renderizo los nodos de la matriz en pantalla junto con su etiqueta de coordenadas reales
        for x, y in coordenadas:
            cx1, cy1 = cx + (x * self.zoom_r2), cy - (y * self.zoom_r2)
            self.canvas_r2.create_oval(cx1 - 4, cy1 - 4, cx1 + 4, cy1 + 4, fill="#154360", outline="")
            
            # Normalizo los valores dividiendo entre el factor de escala global
            val_x = x / 50.0 
            val_y = y / 50.0
            texto_coord = f"({val_x:.2g}, {val_y:.2g})"
            self.canvas_r2.create_text(cx1 + 25, cy1 - 12, text=texto_coord, font=('Consolas', 8, 'bold'), fill="#2C3E50")

    # ==================== MENÚ 4: TRANSFORMACIONES R3 (3D) ====================

    def construir_menu_r3(self):
        ttk.Label(self.frame_r3, text="Simulador de Álgebra Lineal Espacial (3D) con Matplotlib", style="Header.TLabel").pack(pady=10)
        
        frame_top = ttk.Frame(self.frame_r3, style="Control.TFrame")
        frame_top.pack(fill='x', padx=20, pady=5)
        
        ttk.Button(frame_top, text="↩ Deshacer 3D", command=self.deshacer_r3, style="Danger.TButton").pack(side='left', padx=5)
        
        # NUEVO: Botón global para limpiar el entorno espacial
        ttk.Button(frame_top, text="🗑 Limpiar Espacio", command=self.cmd_limpiar_espacio_3d, style="Danger.TButton").pack(side='left', padx=5)
        
        self.panel_r3_visible = True 
        ttk.Button(frame_top, text="☰ Controles 3D", command=self.toggle_panel_r3, style="Menu.TButton").pack(side='right', padx=5)
        
        self.frame_cuerpo_r3 = ttk.Frame(self.frame_r3, style="Control.TFrame")
        self.frame_cuerpo_r3.pack(fill='both', expand=True, padx=20, pady=5)

        self.frame_panel_contenedor_r3 = ttk.Frame(self.frame_cuerpo_r3, style="Control.TFrame", width=340)
        self.canvas_panel_r3 = tk.Canvas(self.frame_panel_contenedor_r3, bg="white", highlightthickness=0, width=340)
        self.scrollbar_panel_r3 = ttk.Scrollbar(self.frame_panel_contenedor_r3, orient="vertical", command=self.canvas_panel_r3.yview)
        self.frame_panel_lateral_r3 = ttk.Frame(self.canvas_panel_r3, style="Control.TFrame")

        self.canvas_panel_r3.create_window((0, 0), window=self.frame_panel_lateral_r3, anchor="nw")
        self.canvas_panel_r3.configure(yscrollcommand=self.scrollbar_panel_r3.set)

        self.canvas_panel_r3.pack(side="left", fill="both", expand=True)
        self.scrollbar_panel_r3.pack(side="right", fill="y")
        self.frame_panel_lateral_r3.bind("<Configure>", lambda e: self.canvas_panel_r3.configure(scrollregion=self.canvas_panel_r3.bbox("all")))
        self.frame_panel_contenedor_r3.pack(side='left', fill='y', padx=(0, 10))

        ttk.Label(self.frame_panel_lateral_r3, text="Transformaciones en R3", font=('Segoe UI', 11, 'bold')).pack(pady=(0, 5))

        # --- NUEVO: MODO LIBRE ---
        lf_libre = ttk.LabelFrame(self.frame_panel_lateral_r3, text=" 0. Modo Libre (Trazo Manual) ", style="Grupo.TLabelframe")
        lf_libre.pack(fill='x', pady=5, ipadx=5, ipady=5)
        frame_in_libre = ttk.Frame(lf_libre, style="Control.TFrame")
        frame_in_libre.pack(fill='x', pady=2)
        ttk.Label(frame_in_libre, text="X:").pack(side='left', padx=2)
        self.entry_libre_x = ttk.Entry(frame_in_libre, justify='center', width=4); self.entry_libre_x.insert(0, "0"); self.entry_libre_x.pack(side='left')
        ttk.Label(frame_in_libre, text="Y:").pack(side='left', padx=2)
        self.entry_libre_y = ttk.Entry(frame_in_libre, justify='center', width=4); self.entry_libre_y.insert(0, "0"); self.entry_libre_y.pack(side='left')
        ttk.Label(frame_in_libre, text="Z:").pack(side='left', padx=2)
        self.entry_libre_z = ttk.Entry(frame_in_libre, justify='center', width=4); self.entry_libre_z.insert(0, "0"); self.entry_libre_z.pack(side='left')
        
        # Vinculo la captura de coordenadas manuales con mi motor lógico
        ttk.Button(lf_libre, text="Agregar Punto y Unir", command=self.cmd_agregar_punto_libre, style="Gold.TButton").pack(fill='x', padx=5, pady=5)

        lf_gen3d = ttk.LabelFrame(self.frame_panel_lateral_r3, text=" 1. Sólidos 3D ", style="Grupo.TLabelframe")
        lf_gen3d.pack(fill='x', pady=5, ipadx=5, ipady=5)
        
        frame_cubo = ttk.Frame(lf_gen3d, style="Control.TFrame")
        frame_cubo.pack(fill='x', pady=2)
        ttk.Label(frame_cubo, text="Lado:").pack(side='left', padx=5)
        self.entry_cubo_lado = ttk.Entry(frame_cubo, justify='center', width=5)
        self.entry_cubo_lado.insert(0, "100")
        self.entry_cubo_lado.pack(side='left', padx=5)
        ttk.Button(frame_cubo, text="Dibujar Cubo", command=self.cmd_dibujar_cubo).pack(side='left', padx=5, expand=True, fill='x')
        
        frame_piramide = ttk.Frame(lf_gen3d, style="Control.TFrame")
        frame_piramide.pack(fill='x', pady=2)
        ttk.Label(frame_piramide, text="Base:").pack(side='left', padx=5)
        self.entry_pira_base = ttk.Entry(frame_piramide, justify='center', width=4)
        self.entry_pira_base.insert(0, "100")
        self.entry_pira_base.pack(side='left', padx=2)
        ttk.Label(frame_piramide, text="Alt:").pack(side='left', padx=2)
        self.entry_pira_alt = ttk.Entry(frame_piramide, justify='center', width=4)
        self.entry_pira_alt.insert(0, "120")
        self.entry_pira_alt.pack(side='left', padx=2)
        ttk.Button(frame_piramide, text="Dibujar Pirámide", command=self.cmd_dibujar_piramide).pack(side='left', padx=5, expand=True, fill='x')

        lf_trans3d = ttk.LabelFrame(self.frame_panel_lateral_r3, text=" 2. Traslación (Tx, Ty, Tz) ", style="Grupo.TLabelframe")
        lf_trans3d.pack(fill='x', pady=5, ipadx=5, ipady=5)
        frame_t3d = ttk.Frame(lf_trans3d, style="Control.TFrame")
        frame_t3d.pack(fill='x', pady=2)
        ttk.Label(frame_t3d, text="X:").pack(side='left', padx=2)
        self.entry_tx_3d = ttk.Entry(frame_t3d, justify='center', width=4); self.entry_tx_3d.insert(0, "20"); self.entry_tx_3d.pack(side='left')
        ttk.Label(frame_t3d, text="Y:").pack(side='left', padx=2)
        self.entry_ty_3d = ttk.Entry(frame_t3d, justify='center', width=4); self.entry_ty_3d.insert(0, "20"); self.entry_ty_3d.pack(side='left')
        ttk.Label(frame_t3d, text="Z:").pack(side='left', padx=2)
        self.entry_tz_3d = ttk.Entry(frame_t3d, justify='center', width=4); self.entry_tz_3d.insert(0, "20"); self.entry_tz_3d.pack(side='left')
        ttk.Button(lf_trans3d, text="Trasladar 3D", command=self.cmd_trasladar_r3).pack(fill='x', padx=5, pady=2)

        lf_esc3d = ttk.LabelFrame(self.frame_panel_lateral_r3, text=" 3. Escalamiento (Sx, Sy, Sz) ", style="Grupo.TLabelframe")
        lf_esc3d.pack(fill='x', pady=5, ipadx=5, ipady=5)
        frame_s3d = ttk.Frame(lf_esc3d, style="Control.TFrame")
        frame_s3d.pack(fill='x', pady=2)
        ttk.Label(frame_s3d, text="X:").pack(side='left', padx=2)
        self.entry_sx_3d = ttk.Entry(frame_s3d, justify='center', width=4); self.entry_sx_3d.insert(0, "1.5"); self.entry_sx_3d.pack(side='left')
        ttk.Label(frame_s3d, text="Y:").pack(side='left', padx=2)
        self.entry_sy_3d = ttk.Entry(frame_s3d, justify='center', width=4); self.entry_sy_3d.insert(0, "1.5"); self.entry_sy_3d.pack(side='left')
        ttk.Label(frame_s3d, text="Z:").pack(side='left', padx=2)
        self.entry_sz_3d = ttk.Entry(frame_s3d, justify='center', width=4); self.entry_sz_3d.insert(0, "1.5"); self.entry_sz_3d.pack(side='left')
        ttk.Button(lf_esc3d, text="Escalar 3D", command=self.cmd_escalar_r3).pack(fill='x', padx=5, pady=2)

        lf_rot3d = ttk.LabelFrame(self.frame_panel_lateral_r3, text=" 4. Rotación (Pitch, Yaw, Roll) ", style="Grupo.TLabelframe")
        lf_rot3d.pack(fill='x', pady=5, ipadx=5, ipady=5)
        
        frame_rx = ttk.Frame(lf_rot3d, style="Control.TFrame")
        frame_rx.pack(fill='x', pady=2)
        ttk.Label(frame_rx, text="Eje X (°):").pack(side='left', padx=5)
        self.entry_rx_3d = ttk.Entry(frame_rx, justify='center', width=5); self.entry_rx_3d.insert(0, "45"); self.entry_rx_3d.pack(side='left', padx=5)
        ttk.Button(frame_rx, text="Rotar X", command=self.cmd_rotar_x).pack(side='right', expand=True, fill='x', padx=5)
        
        frame_ry = ttk.Frame(lf_rot3d, style="Control.TFrame")
        frame_ry.pack(fill='x', pady=2)
        ttk.Label(frame_ry, text="Eje Y (°):").pack(side='left', padx=5)
        self.entry_ry_3d = ttk.Entry(frame_ry, justify='center', width=5); self.entry_ry_3d.insert(0, "45"); self.entry_ry_3d.pack(side='left', padx=5)
        ttk.Button(frame_ry, text="Rotar Y", command=self.cmd_rotar_y).pack(side='right', expand=True, fill='x', padx=5)
        
        frame_rz = ttk.Frame(lf_rot3d, style="Control.TFrame")
        frame_rz.pack(fill='x', pady=2)
        ttk.Label(frame_rz, text="Eje Z (°):").pack(side='left', padx=5)
        self.entry_rz_3d = ttk.Entry(frame_rz, justify='center', width=5); self.entry_rz_3d.insert(0, "45"); self.entry_rz_3d.pack(side='left', padx=5)
        ttk.Button(frame_rz, text="Rotar Z", command=self.cmd_rotar_z).pack(side='right', expand=True, fill='x', padx=5)

        lf_ref3d = ttk.LabelFrame(self.frame_panel_lateral_r3, text=" 5. Reflexiones en Planos ", style="Grupo.TLabelframe")
        lf_ref3d.pack(fill='x', pady=5, ipadx=5, ipady=5)
        ttk.Button(lf_ref3d, text="Reflejar XY", command=lambda: self.ejecutar_r3_y_actualizar(self.motor_r3.reflejar_plano_xy)).grid(row=0, column=0, padx=2, pady=2, sticky='ew')
        ttk.Button(lf_ref3d, text="Reflejar XZ", command=lambda: self.ejecutar_r3_y_actualizar(self.motor_r3.reflejar_plano_xz)).grid(row=0, column=1, padx=2, pady=2, sticky='ew')
        ttk.Button(lf_ref3d, text="Reflejar YZ", command=lambda: self.ejecutar_r3_y_actualizar(self.motor_r3.reflejar_plano_yz)).grid(row=1, column=0, columnspan=2, padx=2, pady=2, sticky='ew')
        lf_ref3d.columnconfigure(0, weight=1); lf_ref3d.columnconfigure(1, weight=1)

        lf_zoom3d = ttk.LabelFrame(self.frame_panel_lateral_r3, text=" Zoom Global de Entorno ", style="Grupo.TLabelframe")
        lf_zoom3d.pack(fill='x', pady=10, ipadx=5, ipady=5)
        self.var_zoom_r3 = tk.DoubleVar(value=1.0)
        self.slider_zoom_r3 = ttk.Scale(lf_zoom3d, from_=0.1, to=5.0, variable=self.var_zoom_r3, orient="horizontal", command=self.actualizar_zoom_r3)
        self.slider_zoom_r3.pack(fill='x', padx=10, pady=5)
        ttk.Label(self.frame_panel_lateral_r3, text="¡Usa el Mouse para rotar el objeto 3D!", justify="center", font=('Segoe UI', 8, 'italic'), foreground="#E74C3C").pack(pady=5)

        frame_lienzo_r3 = tk.Frame(self.frame_cuerpo_r3, bg="#2C3E50", bd=3, relief="sunken")
        frame_lienzo_r3.pack(side='left', expand=True, fill='both', padx=(10, 0))
        
        self.fig_r3 = Figure(figsize=(6, 4), dpi=100)
        self.ax_r3 = self.fig_r3.add_subplot(111, projection='3d')
        
        self.canvas_r3_widget = FigureCanvasTkAgg(self.fig_r3, master=frame_lienzo_r3)
        self.canvas_r3_widget.get_tk_widget().pack(expand=True, fill='both')
        
        self.motor_r3.generar_cubo(100)
        self.dibujar_plano_r3()

    def toggle_panel_r3(self):
        if self.panel_r3_visible:
            self.frame_panel_contenedor_r3.pack_forget() 
            self.panel_r3_visible = False
        else:
            self.frame_panel_contenedor_r3.pack(side='left', fill='y', padx=(0, 10))
            self.panel_r3_visible = True

    # --- MÉTODOS DEL MODO LIBRE ---
    def cmd_limpiar_espacio_3d(self):
        self.motor_r3.limpiar_espacio()
        self.dibujar_plano_r3()

    def cmd_agregar_punto_libre(self):
        # Valido la entrada e inyecto un nuevo vector en la matriz R3
        x = self.validar_entrada_float(self.entry_libre_x.get(), -1000.0, 1000.0, "X")
        y = self.validar_entrada_float(self.entry_libre_y.get(), -1000.0, 1000.0, "Y")
        z = self.validar_entrada_float(self.entry_libre_z.get(), -1000.0, 1000.0, "Z")
        if None not in (x, y, z):
            # Aquí fuerzo el renderizado para que la línea se dibuje automáticamente conectando los vectores
            self.ejecutar_r3_y_actualizar(lambda: self.motor_r3.agregar_punto_libre(x, y, z))
    # ------------------------------

    def cmd_dibujar_cubo(self):
        lado = self.validar_entrada_float(self.entry_cubo_lado.get(), 10.0, 500.0, "Lado")
        if lado is not None:
            self.motor_r3.generar_cubo(lado)
            self.dibujar_plano_r3()

    def cmd_dibujar_piramide(self):
        base = self.validar_entrada_float(self.entry_pira_base.get(), 10.0, 500.0, "Base")
        alt = self.validar_entrada_float(self.entry_pira_alt.get(), 10.0, 500.0, "Altura")
        if base is not None and alt is not None:
            self.motor_r3.generar_piramide(base, alt)
            self.dibujar_plano_r3()

    def cmd_trasladar_r3(self):
        tx = self.validar_entrada_float(self.entry_tx_3d.get(), -500.0, 500.0, "Tx")
        ty = self.validar_entrada_float(self.entry_ty_3d.get(), -500.0, 500.0, "Ty")
        tz = self.validar_entrada_float(self.entry_tz_3d.get(), -500.0, 500.0, "Tz")
        if None not in (tx, ty, tz): self.ejecutar_r3_y_actualizar(lambda: self.motor_r3.trasladar_3d(tx, ty, tz))

    def cmd_escalar_r3(self):
        sx = self.validar_entrada_float(self.entry_sx_3d.get(), 0.1, 5.0, "Sx")
        sy = self.validar_entrada_float(self.entry_sy_3d.get(), 0.1, 5.0, "Sy")
        sz = self.validar_entrada_float(self.entry_sz_3d.get(), 0.1, 5.0, "Sz")
        if None not in (sx, sy, sz): self.ejecutar_r3_y_actualizar(lambda: self.motor_r3.escalar_3d(sx, sy, sz))

    def cmd_rotar_x(self):
        ang = self.validar_entrada_numerica(self.entry_rx_3d.get(), -360, 360, "Grados X")
        if ang is not None: self.ejecutar_r3_y_actualizar(lambda: self.motor_r3.rotar_x(ang))

    def cmd_rotar_y(self):
        ang = self.validar_entrada_numerica(self.entry_ry_3d.get(), -360, 360, "Grados Y")
        if ang is not None: self.ejecutar_r3_y_actualizar(lambda: self.motor_r3.rotar_y(ang))

    def cmd_rotar_z(self):
        ang = self.validar_entrada_numerica(self.entry_rz_3d.get(), -360, 360, "Grados Z")
        if ang is not None: self.ejecutar_r3_y_actualizar(lambda: self.motor_r3.rotar_z(ang))

    def ejecutar_r3_y_actualizar(self, funcion_matematica):
        # NOTA: Quité la validación de "Sólido primero" para que el modo libre pueda arrancar desde el vacío.
        funcion_matematica()
        self.dibujar_plano_r3()

    def actualizar_zoom_r3(self, event=None):
        self.zoom_r3 = float(self.var_zoom_r3.get())
        self.dibujar_plano_r3()

    def deshacer_r3(self):
        if self.motor_r3.deshacer(): self.dibujar_plano_r3()
        else: messagebox.showinfo("ChromaSys", "No hay operaciones en el historial 3D.")

    def dibujar_plano_r3(self):
        self.ax_r3.clear()
        
        rango = 300 / self.zoom_r3
        self.ax_r3.set_xlim([-rango, rango])
        self.ax_r3.set_ylim([-rango, rango])
        self.ax_r3.set_zlim([-rango, rango])
        
        self.ax_r3.set_xlabel('Eje X')
        self.ax_r3.set_ylabel('Eje Y')
        self.ax_r3.set_zlabel('Eje Z')
        self.ax_r3.set_title('Entorno Virtual 3D', fontsize=10, color="#2980B9")

        # 1. Recupero la matriz 4xN matemática del estado previo para generar el efecto de sombra (Ghosting)
        datos_prev, aristas_prev = self.motor_r3.obtener_datos_anteriores_3d()
        if datos_prev is not None:
            X_p, Y_p, Z_p = datos_prev
            for i, j in aristas_prev:
                if i < len(X_p) and j < len(X_p): # Validación de seguridad por si hay cambios topológicos
                    self.ax_r3.plot([X_p[i], X_p[j]], [Y_p[i], Y_p[j]], [Z_p[i], Z_p[j]], color='gray', linestyle='dashed', alpha=0.5)

        # 2. Extraigo los vectores fila actualizados tras el producto punto matricial (estado principal actual)
        datos, aristas = self.motor_r3.obtener_datos_3d()
        if datos is not None:
            X, Y, Z = datos
            color_solido = "#{:06x}".format(random.randint(0x154360, 0x2980B9))
            
            # Trazo líneas tridimensionales iterando sobre el modelo de grafos
            for i, j in aristas:
                if i < len(X) and j < len(X): 
                    self.ax_r3.plot([X[i], X[j]], [Y[i], Y[j]], [Z[i], Z[j]], color=color_solido, linewidth=2)
            
            # Empleo un diagrama de dispersión (scatter) sobre los vectores de la matriz para resaltar los vértices
            self.ax_r3.scatter(X, Y, Z, color='#E74C3C', s=25, zorder=5) 

            # NUEVO: Renderizado de las coordenadas tridimensionales numéricas flotantes
            for i in range(len(X)):
                texto_coord = f"({X[i]:.1f}, {Y[i]:.1f}, {Z[i]:.1f})"
                # Inserto el texto usando la API de Matplotlib referenciando las componentes de la matriz
                self.ax_r3.text(X[i], Y[i], Z[i], texto_coord, size=7, color="#2C3E50", zorder=10)

        # Empujo los tensores dibujados al flujo del motor de interfaz de Tkinter
        self.canvas_r3_widget.draw()

    # ==================== MENÚ 5: INTERPOLACIÓN DE CURVAS ====================

    def construir_menu_curvas(self):
        ttk.Label(self.frame_curvas, text="Generador de Trayectorias y Líneas Curvas", style="Header.TLabel").pack(pady=10)
        
        frame_top = ttk.Frame(self.frame_curvas, style="Control.TFrame")
        frame_top.pack(fill='x', padx=20, pady=5)
        
        ttk.Button(frame_top, text="🗑 Limpiar Puntos", command=self.limpiar_curvas, style="Danger.TButton").pack(side='left', padx=5)
        ttk.Label(frame_top, text="Instrucción: Haz clic en el lienzo blanco para colocar puntos de control.", font=('Segoe UI', 9, 'italic')).pack(side='right', padx=10)

        self.frame_cuerpo_curvas = ttk.Frame(self.frame_curvas, style="Control.TFrame")
        self.frame_cuerpo_curvas.pack(fill='both', expand=True, padx=20, pady=5)

        lf_controles = ttk.LabelFrame(self.frame_cuerpo_curvas, text=" Métodos de Interpolación ", style="Grupo.TLabelframe")
        lf_controles.pack(side='left', fill='y', padx=(0, 10), ipadx=10, ipady=10)

        ttk.Label(lf_controles, text="Modelos Polinomiales", font=('Segoe UI', 9, 'bold')).pack(pady=(5,5))
        ttk.Button(lf_controles, text="Interpolación Newton", command=lambda: self.ejecutar_curva("newton")).pack(fill='x', pady=2)
        ttk.Button(lf_controles, text="Interpolación Lagrange", command=lambda: self.ejecutar_curva("lagrange")).pack(fill='x', pady=2)

        ttk.Separator(lf_controles, orient='horizontal').pack(fill='x', pady=15)
        
        ttk.Label(lf_controles, text="Interpolación Segmentaria", font=('Segoe UI', 9, 'bold')).pack(pady=(0,5))
        ttk.Button(lf_controles, text="Spline Lineal", command=lambda: self.ejecutar_curva("s_lineal")).pack(fill='x', pady=2)
        ttk.Button(lf_controles, text="Spline Cuadrática", command=lambda: self.ejecutar_curva("s_cuadratica")).pack(fill='x', pady=2)
        ttk.Button(lf_controles, text="Spline Cúbica", command=lambda: self.ejecutar_curva("s_cubica")).pack(fill='x', pady=2)

        self.canvas_curvas = tk.Canvas(self.frame_cuerpo_curvas, bg="white", highlightthickness=1, highlightbackground="#BDC3C7")
        self.canvas_curvas.pack(side='left', expand=True, fill='both')
        self.canvas_curvas.bind("<Button-1>", self.agregar_punto_curva)

    def agregar_punto_curva(self, event):
        x, y = event.x, event.y
        self.puntos_curva.append((x, y))
        
        self.canvas_curvas.create_oval(x-4, y-4, x+4, y+4, fill="#E74C3C", outline="")
        self.canvas_curvas.create_text(x+10, y-10, text=f"P{len(self.puntos_curva)-1}", font=('Segoe UI', 8))

    def ejecutar_curva(self, metodo):
        if len(self.puntos_curva) < 2:
            return messagebox.showinfo("Aviso", "Se requieren al menos 2 puntos para interpolar.")
        
        self.motor_curvas.establecer_puntos(self.puntos_curva)
        
        if metodo == "newton": self.motor_curvas.interpolacion_newton()
        elif metodo == "lagrange": self.motor_curvas.interpolacion_lagrange()
        elif metodo == "s_lineal": self.motor_curvas.interpolacion_spline('lineal')
        elif metodo == "s_cuadratica": self.motor_curvas.interpolacion_spline('cuadratica')
        elif metodo == "s_cubica": self.motor_curvas.interpolacion_spline('cubica')
        
        self.dibujar_curva_resultante()

    def dibujar_curva_resultante(self):
        curva = self.motor_curvas.obtener_curva()
        if not curva: return
        
        self.canvas_curvas.delete("trayectoria")
        
        for i in range(len(curva) - 1):
            p1 = curva[i]
            p2 = curva[i+1]
            self.canvas_curvas.create_line(p1[0], p1[1], p2[0], p2[1], fill="#2980B9", width=2, tags="trayectoria")

    def limpiar_curvas(self):
        self.puntos_curva = []
        self.canvas_curvas.delete("all")

# ==================== MENÚ 6: ANIMACIÓN 2D ====================

    # Construyo el panel para controlar el flujo de tiempo (Reproductor)
    def construir_menu_animacion(self):
        ttk.Label(self.frame_animacion, text="Motor de Renderizado y Animacion (60 FPS)", style="Header.TLabel").pack(pady=10)

        frame_top = ttk.Frame(self.frame_animacion, style="Control.TFrame")
        frame_top.pack(fill='x', padx=20, pady=5)

        ttk.Button(frame_top, text="Iniciar Animacion", command=self.iniciar_animacion, style="Gold.TButton").pack(side='left', padx=5)
        ttk.Button(frame_top, text="Pausar", command=self.detener_animacion, style="Danger.TButton").pack(side='left', padx=5)
        ttk.Button(frame_top, text="Reiniciar Posicion", command=self.reiniciar_escena_animacion).pack(side='left', padx=5)

        # Preparo un lienzo panorámico exclusivo para ver el movimiento
        frame_lienzo_anim = tk.Frame(self.frame_animacion, bg="#34495E", bd=3, relief="sunken")
        frame_lienzo_anim.pack(fill='both', expand=True, padx=20, pady=10)

        self.canvas_anim = tk.Canvas(frame_lienzo_anim, bg="#FFFFFF", highlightthickness=0)
        self.canvas_anim.pack(expand=True, fill='both')

        # Variable para el offset de la camara de seguimiento
        self._camara_offset_x = 0.0
        self._umbral_camara = 0.7  # 70% del ancho de la vista

        # Obligo al sistema a actualizar su tamaño antes de dibujar el primer frame estático
        self.root.update_idletasks()
        self.reiniciar_escena_animacion()

    # Restauro el tiempo a cero y pido la matriz base original
    def reiniciar_escena_animacion(self):
        self.detener_animacion()
        self._suelo_marcas = []   # resetea el fondo scrolling
        self._camara_offset_x = 0.0  # resetea la camara
        self.motor_animacion.cargar_escena_bicicleta()
        self.dibujar_frame_animacion()

    # Cambio mi bandera de estado e invoco el Bucle de Juego
    def iniciar_animacion(self):
        if not self.animando:
            self.animando = True
            self.loop_animacion()

    # Cancelo la tarea asíncrona de Tkinter para detener el movimiento
    def detener_animacion(self):
        self.animando = False
        if self.job_animacion is not None:
            self.root.after_cancel(self.job_animacion)
            self.job_animacion = None

    # ESTE ES EL CORAZÓN DE LA ANIMACIÓN (El Bucle Principal)
    def loop_animacion(self):
        if self.animando:
            # 1. Ejecuto la matemática para aplicar la matriz de traslación diferencial
            if self.motor_animacion.procesar_siguiente_frame():
                # 2. Renderizo la nueva matriz resultante en pantalla
                self.dibujar_frame_animacion()
                
                # 3. Uso la recursividad temporal: "Llama a esta misma función dentro de 16 ms"
                self.job_animacion = self.root.after(16, self.loop_animacion)
            else:
                self.detener_animacion()

    # Extraigo e interpreto la matriz R2, Aristas y Círculos para este cuadro específico
    def dibujar_frame_animacion(self):
        self.canvas_anim.delete("all")
        w = self.canvas_anim.winfo_width()
        h = self.canvas_anim.winfo_height()

        if w <= 1: w = 900
        if h <= 1: h = 450

        # Origen matemático: esquina inferior izquierda del lienzo
        cx, cy = 100, h - 100

        # ── Obtener datos del motor ──────────────────────────────────────────
        datos = self.motor_animacion.obtener_datos_frame()
        if datos is None:
            return

        color_cielo = datos['color_cielo']
        posicion_x = datos['posicion_x']

        # ── CAMARA DE SEGUIMIENTO ─────────────────────────────────────────────
        # Calcular la posicion relativa de la bicicleta en pantalla
        pos_pantalla = posicion_x - self._camara_offset_x
        umbral = w * self._umbral_camara

        # Si la bicicleta supera el umbral, mover la camara
        if pos_pantalla > umbral:
            delta = pos_pantalla - umbral
            self._camara_offset_x += delta

        # Ajustar el origen de dibujo con el offset de la camara
        cx_visual = cx - self._camara_offset_x

        # ── Fondo: cielo dinamico (ciclo dia/noche) ────────────────────────────
        self.canvas_anim.create_rectangle(0, 0, w, cy, fill=color_cielo, outline="")

        # ── Suelo scrolling (con paralaje relativo a la camara) ────────────────
        if not self._suelo_marcas:
            separacion = 60
            self._suelo_marcas = list(range(0, w + separacion * 2, separacion))

        # Las marcas se mueven con el offset de la camara
        vel = self.motor_animacion.velocidad_x
        separacion = 60
        
        # Calcular posicion de las marcas relativas a la camara
        marcas_visuales = []
        for mx in self._suelo_marcas:
            mx_visual = mx - (self._camara_offset_x % separacion)
            # Agregar marcas adicionales para llenar la pantalla
            marcas_visuales.append(mx_visual)
            marcas_visuales.append(mx_visual + separacion)

        # Dibuja el asfalto
        self.canvas_anim.create_rectangle(0, cy, w, h, fill="#2C2C2C", outline="")
        self.canvas_anim.create_line(0, cy, w, cy, fill="#00AEEF", width=2)

        for mx in marcas_visuales:
            if 0 <= mx <= w:
                self.canvas_anim.create_line(
                    mx, cy + 12, mx + 20, cy + 12,
                    fill="#4A4A4A", width=2
                )
                self.canvas_anim.create_line(
                    mx + 30, cy + 22, mx + 50, cy + 22,
                    fill="#3A3A3A", width=1
                )

        # ── Colores del ciclista ──────────────────────────────────────────────
        COLOR_CHASIS    = "#00AEEF"
        COLOR_CUERPO    = "#F0C040"
        COLOR_CUERPO_OC = "#C8A020"
        COLOR_RUEDA     = "#F0C040"
        COLOR_RADIO     = "#C8A020"
        COLOR_TORSO     = "#00AEEF"
        COLOR_TORSO_OC  = "#0077A8"

        # ── Extraer datos ─────────────────────────────────────────────────────
        coords_chasis, aristas = datos['chasis']
        ruedas = datos['ruedas']
        cabeza = datos['cabeza']
        verts_torso = datos['torso']
        muslo_izq, muslo_der = datos['muslos']
        pant_izq, pant_der = datos['pantorrillas']
        brazos = datos['brazos']

        # ── Chasis de la bicicleta ────────────────────────────────────────────
        for i, j in aristas:
            x1, y1 = coords_chasis[i]
            x2, y2 = coords_chasis[j]
            self.canvas_anim.create_line(
                cx_visual + x1, cy - y1,
                cx_visual + x2, cy - y2,
                fill=COLOR_CHASIS, width=3
            )

        # ── Ruedas con circulos concentricos y textura simulada ──────────────
        for rueda in ruedas:
            rx_c, ry_c = rueda['centro'][0], rueda['centro'][1]
            r = rueda['radio']

            # Neumatico exterior con textura (rayas para simular goma)
            for i in range(12):
                ang = rueda['angulo'] + i * math.pi / 6
                x1_tex = rx_c + r * 0.9 * math.cos(ang)
                y1_tex = ry_c + r * 0.9 * math.sin(ang)
                x2_tex = rx_c + r * 1.0 * math.cos(ang)
                y2_tex = ry_c + r * 1.0 * math.sin(ang)
                self.canvas_anim.create_line(
                    cx_visual + x1_tex, cy - y1_tex,
                    cx_visual + x2_tex, cy - y2_tex,
                    fill="#8B4513", width=2
                )

            # Neumatico exterior
            self.canvas_anim.create_oval(
                cx_visual + rx_c - r, cy - ry_c - r,
                cx_visual + rx_c + r, cy - ry_c + r,
                outline=COLOR_RUEDA, width=4
            )

            # Aro interior (circulo concentrico)
            r_aro = r * 0.7
            self.canvas_anim.create_oval(
                cx_visual + rx_c - r_aro, cy - ry_c - r_aro,
                cx_visual + rx_c + r_aro, cy - ry_c + r_aro,
                outline=COLOR_RADIO, width=2
            )

            # Circulo interior del rin
            r_rin = r * 0.4
            self.canvas_anim.create_oval(
                cx_visual + rx_c - r_rin, cy - ry_c - r_rin,
                cx_visual + rx_c + r_rin, cy - ry_c + r_rin,
                outline=COLOR_RADIO, width=1
            )

            # Radios (spokes)
            rv = rueda['radios_v']
            n_cols = rv.shape[1]
            for k in range(0, n_cols, 2):
                ax_ = rx_c + rv[0, k]
                ay_ = ry_c + rv[1, k]
                bx_ = rx_c + rv[0, k + 1]
                by_ = ry_c + rv[1, k + 1]
                self.canvas_anim.create_line(
                    cx_visual + ax_, cy - ay_,
                    cx_visual + bx_, cy - by_,
                    fill=COLOR_RADIO, width=1.5
                )

            # Buje central
            self.canvas_anim.create_oval(
                cx_visual + rx_c - 5, cy - ry_c - 5,
                cx_visual + rx_c + 5, cy - ry_c + 5,
                fill=COLOR_RUEDA, outline=""
            )

        # ── Torso del ciclista (poligono relleno) ─────────────────────────────
        torso_puntos = []
        for i in range(verts_torso.shape[1]):
            tx = cx_visual + verts_torso[0, i]
            ty = cy - verts_torso[1, i]
            torso_puntos.extend([tx, ty])

        self.canvas_anim.create_polygon(
            torso_puntos,
            fill=COLOR_TORSO,
            outline=COLOR_TORSO_OC,
            width=2
        )

        # ── Muslos (poligonos rellenos) ───────────────────────────────────────
        for verts_muslo in [muslo_izq, muslo_der]:
            muslo_puntos = []
            for i in range(verts_muslo.shape[1]):
                mx = cx_visual + verts_muslo[0, i]
                my = cy - verts_muslo[1, i]
                muslo_puntos.extend([mx, my])

            self.canvas_anim.create_polygon(
                muslo_puntos,
                fill=COLOR_CUERPO,
                outline=COLOR_CUERPO_OC,
                width=2
            )

        # ── Pantorrillas (poligonos rellenos) ─────────────────────────────────
        for verts_pant in [pant_izq, pant_der]:
            pant_puntos = []
            for i in range(verts_pant.shape[1]):
                px = cx_visual + verts_pant[0, i]
                py = cy - verts_pant[1, i]
                pant_puntos.extend([px, py])

            self.canvas_anim.create_polygon(
                pant_puntos,
                fill=COLOR_CUERPO,
                outline=COLOR_CUERPO_OC,
                width=2
            )

        # ── Brazos (lineas con grosor) ────────────────────────────────────────
        for origen, destino, ancho in brazos:
            ox, oy = origen[0], origen[1]
            dx, dy = destino[0], destino[1]
            self.canvas_anim.create_line(
                cx_visual + ox, cy - oy,
                cx_visual + dx, cy - dy,
                fill=COLOR_CUERPO,
                width=int(ancho * 2)
            )

        # ── Cabeza del ciclista ───────────────────────────────────────────────
        if cabeza:
            hx, hy = cabeza['centro'][0], cabeza['centro'][1]
            hr = cabeza['radio']
            # Cabeza rellena
            self.canvas_anim.create_oval(
                cx_visual + hx - hr, cy - hy - hr,
                cx_visual + hx + hr, cy - hy + hr,
                fill=COLOR_CUERPO,
                outline=COLOR_CUERPO_OC,
                width=2
            )
            # Casco o detalle
            hr_casco = hr * 0.6
            self.canvas_anim.create_arc(
                cx_visual + hx - hr_casco, cy - hy - hr_casco - hr * 0.3,
                cx_visual + hx + hr_casco, cy - hy + hr_casco - hr * 0.3,
                start=0, extent=180,
                fill=COLOR_TORSO,
                outline=COLOR_TORSO_OC
            )

            self.canvas_anim.create_polygon(
                pant_puntos,
                fill=COLOR_CUERPO,
                outline=COLOR_CUERPO_OC,
                width=2
            )

        # ── Brazos (lineas con grosor) ────────────────────────────────────────
        for origen, destino, ancho in brazos:
            ox, oy = origen[0], origen[1]
            dx, dy = destino[0], destino[1]
            self.canvas_anim.create_line(
                cx + ox, cy - oy,
                cx + dx, cy - dy,
                fill=COLOR_CUERPO,
                width=int(ancho * 2)
            )

        # ── Cabeza del ciclista ───────────────────────────────────────────────
        if cabeza:
            hx, hy = cabeza['centro'][0], cabeza['centro'][1]
            hr = cabeza['radio']
            # Cabeza rellena
            self.canvas_anim.create_oval(
                cx + hx - hr, cy - hy - hr,
                cx + hx + hr, cy - hy + hr,
                fill=COLOR_CUERPO,
                outline=COLOR_CUERPO_OC,
                width=2
            )
            # Casco o detalle
            hr_casco = hr * 0.6
            self.canvas_anim.create_arc(
                cx + hx - hr_casco, cy - hy - hr_casco - hr * 0.3,
                cx + hx + hr_casco, cy - hy + hr_casco - hr * 0.3,
                start=0, extent=180,
                fill=COLOR_TORSO,
                outline=COLOR_TORSO_OC
            )


    # ==================== MENÚ 7: MISIÓN ORION 3D ====================

    def construir_menu_orion(self):
        """Construye la pestaña de la simulación 3D de la Misión Orion."""
        # ── Encabezado ────────────────────────────────────────────────────────
        ttk.Label(
            self.frame_orion,
            text="Simulacion 3D  -  Mision Orion",
            style="Header.TLabel"
        ).pack(pady=(10, 4))

        ttk.Label(
            self.frame_orion,
            text="Trayectoria de transferencia Tierra -> Luna y orbita lunar",
            style="TLabel"
        ).pack(pady=(0, 6))

        # ── Barra de controles ────────────────────────────────────────────────
        frame_top = ttk.Frame(self.frame_orion, style="Control.TFrame")
        frame_top.pack(fill='x', padx=20, pady=4)

        ttk.Button(
            frame_top, text="Iniciar",
            command=self.iniciar_orion, style="Gold.TButton"
        ).pack(side='left', padx=5)

        ttk.Button(
            frame_top, text="Pausar",
            command=self.detener_orion, style="Danger.TButton"
        ).pack(side='left', padx=5)

        ttk.Button(
            frame_top, text="Reiniciar",
            command=self.reiniciar_orion
        ).pack(side='left', padx=5)

        # ── Controles de velocidad ─────────────────────────────────────────────
        ttk.Label(frame_top, text="|", style="TLabel").pack(side='left', padx=8)
        ttk.Button(
            frame_top, text="1x",
            command=lambda: self._set_velocidad_orion(1.0)
        ).pack(side='left', padx=2)
        ttk.Button(
            frame_top, text="2x",
            command=lambda: self._set_velocidad_orion(2.0)
        ).pack(side='left', padx=2)
        ttk.Button(
            frame_top, text="4x",
            command=lambda: self._set_velocidad_orion(4.0)
        ).pack(side='left', padx=2)
        self.lbl_velocidad_orion = ttk.Label(frame_top, text="(1x)", style="TLabel")
        self.lbl_velocidad_orion.pack(side='left', padx=4)

        # Etiqueta de estado (frame actual / total)
        self.lbl_orion_estado = ttk.Label(
            frame_top, text="Frame: 0 / 0", style="TLabel"
        )
        self.lbl_orion_estado.pack(side='right', padx=10)

        # ── Barra de zoom ─────────────────────────────────────────────────────
        frame_zoom = ttk.Frame(self.frame_orion, style="Control.TFrame")
        frame_zoom.pack(fill='x', padx=20, pady=(0, 4))

        ttk.Label(frame_zoom, text="Zoom:", style="TLabel").pack(side='left', padx=(0, 6))

        self.var_zoom_orion = tk.DoubleVar(value=2.5)
        # from_=0.4 (muy cerca) → to=4.0 (vista completa alejada)
        self.slider_zoom_orion = ttk.Scale(
            frame_zoom,
            from_=0.4, to=4.0,
            variable=self.var_zoom_orion,
            orient="horizontal",
            length=260,
            command=self._on_zoom_orion
        )
        self.slider_zoom_orion.pack(side='left', padx=4)

        self.lbl_zoom_orion = ttk.Label(frame_zoom, text="2.50x", style="TLabel", width=6)
        self.lbl_zoom_orion.pack(side='left', padx=4)

        ttk.Button(
            frame_zoom, text="Reset zoom",
            command=self._reset_zoom_orion
        ).pack(side='left', padx=8)

        # ── Lienzo Matplotlib 3D ──────────────────────────────────────────────
        frame_lienzo = tk.Frame(self.frame_orion, bg="#000000", bd=2, relief="flat")
        frame_lienzo.pack(fill='both', expand=True, padx=20, pady=(4, 12))

        # Figura con fondo negro absoluto — espacio exterior
        self.fig_orion = Figure(figsize=(8, 5), dpi=100, facecolor="#000000")
        self.ax_orion  = self.fig_orion.add_subplot(111, projection='3d')

        self.canvas_orion_widget = FigureCanvasTkAgg(self.fig_orion, master=frame_lienzo)
        self.canvas_orion_widget.get_tk_widget().pack(expand=True, fill='both')

        # Conecta el scroll del raton como segundo canal de zoom
        self.canvas_orion_widget.mpl_connect(
            "scroll_event", self._on_scroll_orion
        )

        # Dibuja el primer frame estático
        self.reiniciar_orion()

    # ── Zoom interactivo ──────────────────────────────────────────────────────

    def _aplicar_zoom_orion(self, nuevo_rango):
        """
        Actualiza self.orion_zoom, sincroniza el slider y la etiqueta.
        Rango clampado entre 0.4 (muy cerca) y 4.0 (vista completa).
        Si la animacion esta pausada fuerza un redibujado inmediato.
        """
        self.orion_zoom = max(0.4, min(4.0, nuevo_rango))
        self.var_zoom_orion.set(self.orion_zoom)
        self.lbl_zoom_orion.config(text=f"{self.orion_zoom:.2f}x")
        if not self.orion_animando:
            pos = self.motor_orion.trayectoria[-1] if self.motor_orion.trayectoria \
                  else self.motor_orion.pos_tierra.copy()
            datos = self.motor_orion.obtener_datos_escena(pos)
            self._renderizar_orion(datos)

    def _on_zoom_orion(self, valor_str):
        """Callback del ttk.Scale — actualiza zoom y refresca los ejes 3D."""
        self.orion_zoom = max(0.4, min(4.0, float(valor_str)))
        self.lbl_zoom_orion.config(text=f"{self.orion_zoom:.2f}x")
        
        # Recalcula los límites de la caja 3D de forma simétrica
        RANGO = self.orion_zoom
        CX = 1.5  # Centro X entre Tierra (0) y Luna (3)
        
        ax = self.ax_orion
        ax.set_xlim([CX - RANGO, CX + RANGO])
        ax.set_ylim([-RANGO, RANGO])
        ax.set_zlim([-RANGO, RANGO])
        ax.set_box_aspect([1, 1, 1])
        
        # Fuerza el refresco del canvas
        self.canvas_orion_widget.draw_idle()

    def _on_scroll_orion(self, event):
        """
        Evento scroll_event de Matplotlib.
        Rueda arriba (step > 0) -> zoom in  (reduce el rango).
        Rueda abajo  (step < 0) -> zoom out (aumenta el rango).
        Factor 0.15 por tick: suave pero perceptible.
        """
        if event.step > 0:
            self._aplicar_zoom_orion(self.orion_zoom * 0.85)
        else:
            self._aplicar_zoom_orion(self.orion_zoom * 1.15)

    def _reset_zoom_orion(self):
        """Restaura el zoom al valor inicial (vista completa)."""
        self._aplicar_zoom_orion(2.5)

    def _set_velocidad_orion(self, factor):
        """Cambia el factor de velocidad de la simulación Orion."""
        self.orion_velocidad = factor
        self.motor_orion.factor_velocidad = factor
        self.lbl_velocidad_orion.config(text=f"({factor}x)")

    # ── Control del game loop ─────────────────────────────────────────────────

    def iniciar_orion(self):
        """Arranca el bucle de animacion Orion si no esta corriendo."""
        if not self.orion_animando:
            self.orion_animando = True
            self.loop_orion()

    def detener_orion(self):
        """Pausa el bucle de animacion Orion."""
        self.orion_animando = False
        if self.job_orion is not None:
            self.root.after_cancel(self.job_orion)
            self.job_orion = None

    def reiniciar_orion(self):
        """Detiene, reinicia el motor y dibuja el frame inicial."""
        self.detener_orion()
        self.motor_orion.reiniciar()
        pos_inicial = self.motor_orion.pos_tierra.copy()
        datos = self.motor_orion.obtener_datos_escena(pos_inicial)
        self._renderizar_orion(datos)

    def loop_orion(self):
        """
        Bucle principal de la animacion Orion.
        Mismo patron .after(16, loop) que el motor 2D — aprox. 60 FPS.
        """
        if self.orion_animando:
            pos_capsula = self.motor_orion.procesar_siguiente_frame()
            datos       = self.motor_orion.obtener_datos_escena(pos_capsula)
            self._renderizar_orion(datos)
            self.job_orion = self.root.after(16, self.loop_orion)

    # ── Renderizado espacial ──────────────────────────────────────────────────

    def _renderizar_orion(self, datos):
        """
        Renderiza un frame de la simulacion Orion con estetica espacial.

        Texture mapping:
          - Si tierra.jpg / luna.jpg existen en la raiz del proyecto,
            se envuelven sobre la malla esferica via facecolors.
          - Si no existen, se usa el fallback de cmap como antes.

        El resto del entorno (fondo negro, estrellas, estela cyan, capsula)
        permanece intacto.
        """
        ax = self.ax_orion
        ax.clear()

        # ── Fondo espacial negro ──────────────────────────────────────────────
        ax.set_facecolor("#000000")
        self.fig_orion.patch.set_facecolor("#000000")

        # ── Limites del espacio de visualizacion — rango simetrico igual en los 3 ejes ──
        # Rango identico en X/Y/Z es OBLIGATORIO para que set_box_aspect produzca esferas
        RANGO = 2.5
        # Centramos la escena en el punto medio entre Tierra (0) y Luna (3)
        CX = 1.5
        ax.set_xlim([CX - RANGO, CX + RANGO])
        ax.set_ylim([     -RANGO,      RANGO])
        ax.set_zlim([     -RANGO,      RANGO])
        # Proporcion cubica 1:1:1 — elimina el estiramiento oval
        ax.set_box_aspect([1, 1, 1])

        # ── Ejes: color gris tenue ────────────────────────────────────────────
        COLOR_EJE = "#2A2F3B"
        ax.set_xlabel("X", color=COLOR_EJE, labelpad=4)
        ax.set_ylabel("Y", color=COLOR_EJE, labelpad=4)
        ax.set_zlabel("Z", color=COLOR_EJE, labelpad=4)
        ax.tick_params(colors=COLOR_EJE, labelsize=6)

        for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
            pane.fill = False
            pane.set_edgecolor("#111318")

        ax.grid(False)

        # ── Estrellas de fondo (seed fija — no parpadean entre frames) ────────
        rng = np.random.default_rng(seed=42)
        sx = rng.uniform(-0.8, 4.0, 120)
        sy = rng.uniform(-1.2, 1.2, 120)
        sz = rng.uniform(-1.0, 1.0, 120)
        ax.scatter(sx, sy, sz, color="white", s=0.4, alpha=0.6, depthshade=False)

        # ── Helper: carga textura y la mapea sobre la malla esferica ──────────
        def _textura_esfera(ruta_img, X, Y, Z):
            """
            Abre ruta_img con PIL, la redimensiona exactamente a (filas, cols)
            de la malla, convierte a float32 [0,1] y devuelve el array RGBA
            listo para facecolors.  Devuelve None si el archivo no existe.
            """
            import os
            if not os.path.isfile(ruta_img):
                return None

            filas, cols = X.shape          # shape de la malla esferica
            img = Image.open(ruta_img).convert("RGB")
            # resize espera (ancho, alto) = (cols, filas)
            img = img.resize((cols, filas), Image.LANCZOS)
            arr = np.array(img, dtype=np.float32) / 255.0   # shape (filas, cols, 3)

            # plot_surface con facecolors necesita shape (filas, cols, 4) — RGBA
            rgba = np.ones((filas, cols, 4), dtype=np.float32)
            rgba[:, :, :3] = arr
            return rgba

        # ── Tierra ────────────────────────────────────────────────────────────
        X_t, Y_t, Z_t = datos["tierra"]
        tex_tierra = _textura_esfera("tierra.jpg", X_t, Y_t, Z_t)

        if tex_tierra is not None:
            # Texture mapping real: la imagen envuelve la esfera
            ax.plot_surface(
                X_t, Y_t, Z_t,
                facecolors=tex_tierra,
                rstride=1, cstride=1,
                linewidth=0, antialiased=False, shade=False
            )
        else:
            # Fallback: gradiente Blues si no hay imagen
            norm_t = (Z_t - Z_t.min()) / (Z_t.max() - Z_t.min() + 1e-9)
            ax.plot_surface(
                X_t, Y_t, Z_t,
                facecolors=mpl_cm.Blues(norm_t),
                rstride=1, cstride=1,
                alpha=0.92, linewidth=0, antialiased=False, shade=True
            )

        ax.text(0.0, 0.0, 0.58, "Tierra", color="#00AEEF",
                fontsize=8, ha='center', fontweight='bold')

        # ── Luna ──────────────────────────────────────────────────────────────
        X_l, Y_l, Z_l = datos["luna"]
        tex_luna = _textura_esfera("luna.jpg", X_l, Y_l, Z_l)

        if tex_luna is not None:
            ax.plot_surface(
                X_l, Y_l, Z_l,
                facecolors=tex_luna,
                rstride=1, cstride=1,
                linewidth=0, antialiased=False, shade=False
            )
        else:
            # Fallback: gradiente gris si no hay imagen
            norm_l = (Z_l - Z_l.min()) / (Z_l.max() - Z_l.min() + 1e-9)
            ax.plot_surface(
                X_l, Y_l, Z_l,
                facecolors=mpl_cm.gray(0.55 + 0.3 * norm_l),
                rstride=1, cstride=1,
                alpha=0.88, linewidth=0, antialiased=False, shade=True
            )

        ax.text(
            self.motor_orion.pos_luna[0],
            self.motor_orion.pos_luna[1],
            0.30, "Luna", color="#C8C8C8",
            fontsize=8, ha='center', fontweight='bold'
        )

        # ── Trayectoria — estela cyan neon con degradado de opacidad ─────────
        tray = datos["trayectoria"]
        if len(tray) >= 2:
            tray_arr = np.array(tray)
            n = len(tray_arr)
            for i in range(n - 1):
                alpha_seg = 0.25 + 0.75 * (i / max(n - 1, 1))
                ax.plot(
                    tray_arr[i:i+2, 0],
                    tray_arr[i:i+2, 1],
                    tray_arr[i:i+2, 2],
                    color="#00FFFF", linewidth=1.4,
                    alpha=alpha_seg
                )

        # ── Capsula Orion ─────────────────────────────────────────────────────
        cap = datos["capsula"]
        if datos["en_orbita"]:
            color_cap = "#FF6B35"
            label_cap = "Orion [orbita]"
        else:
            color_cap = "#FFD700"
            label_cap = "Orion"

        ax.scatter([cap[0]], [cap[1]], [cap[2]],
                   color=color_cap, s=55, zorder=10, depthshade=False)
        ax.scatter([cap[0]], [cap[1]], [cap[2]],
                   color=color_cap, s=160, alpha=0.18, zorder=9, depthshade=False)
        ax.text(cap[0], cap[1], cap[2] + 0.14,
                label_cap, color=color_cap, fontsize=7,
                ha='center', fontweight='bold')

        # ── Titulo ────────────────────────────────────────────────────────────
        fase = "Orbita Lunar" if datos["en_orbita"] else "Transferencia Tierra -> Luna"
        ax.set_title(
            f"Mision Orion  |  {fase}",
            color="#00AEEF", fontsize=10, pad=8, fontweight='bold'
        )

        # ── Empuja el frame al canvas de Tkinter ──────────────────────────────
        self.canvas_orion_widget.draw()

        # ── Actualiza la etiqueta de estado ───────────────────────────────────
        self.lbl_orion_estado.config(
            text=f"Frame: {datos['frame']} / {datos['total']}"
        )


    # ==================== MENÚ 8: CROKIS INTERACTIVO ====================

    def construir_menu_crokis(self):
        """Construye la pestaña del mapa interactivo tipo Crokis."""
        ttk.Label(
            self.frame_crokis,
            text="Mapa Interactivo (Crokis)",
            style="Header.TLabel"
        ).pack(pady=10)

        ttk.Label(
            self.frame_crokis,
            text="Usa las flechas del teclado para mover el avatar sobre el mapa",
            style="TLabel"
        ).pack(pady=(0, 10))

        # Frame de controles
        frame_controles = ttk.Frame(self.frame_crokis, style="Control.TFrame")
        frame_controles.pack(fill='x', padx=20, pady=5)

        ttk.Button(
            frame_controles, text="Reiniciar Posicion",
            command=self.reiniciar_crokis
        ).pack(side='left', padx=5)

        # Etiqueta de coordenadas
        self.lbl_coords_crokis = ttk.Label(
            frame_controles,
            text="Posicion: (400, 300)",
            style="TLabel"
        )
        self.lbl_coords_crokis.pack(side='right', padx=10)

        # Frame del lienzo del mapa
        frame_lienzo_crokis = tk.Frame(self.frame_crokis, bg="#34495E", bd=3, relief="sunken")
        frame_lienzo_crokis.pack(fill='both', expand=True, padx=20, pady=10)

        # Canvas de Matplotlib para el mapa
        self.fig_crokis = Figure(figsize=(8, 6), dpi=100, facecolor="#1A1D23")
        self.ax_crokis = self.fig_crokis.add_subplot(111)
        self.fig_crokis.subplots_adjust(left=0, right=1, top=1, bottom=0)

        self.canvas_crokis_widget = FigureCanvasTkAgg(self.fig_crokis, master=frame_lienzo_crokis)
        self.canvas_crokis_widget.get_tk_widget().pack(expand=True, fill='both')

        # Vincular eventos del teclado al canvas
        self.canvas_crokis_widget.mpl_connect("key_press_event", self._on_key_crokis)

        # Hacer que el canvas tenga el foco para capturar teclas
        self.canvas_crokis_widget.get_tk_widget().focus_set()

        # Cargar el mapa inicial
        self._cargar_mapa_crokis()

    def _cargar_mapa_crokis(self):
        """Carga la imagen del mapa como fondo y dibuja el avatar."""
        import os
        
        ax = self.ax_crokis
        ax.clear()
        ax.set_facecolor("#1A1D23")
        self.fig_crokis.patch.set_facecolor("#1A1D23")

        # Intentar cargar la imagen del mapa
        ruta_mapa = "crokis.png"
        img_mapa = None
        
        if os.path.isfile(ruta_mapa):
            try:
                img_mapa = Image.open(ruta_mapa)
                self.motor_crokis.establecer_limites_mapa(img_mapa.width, img_mapa.height)
                ax.imshow(img_mapa, extent=[0, img_mapa.width, 0, img_mapa.height])
            except Exception:
                pass

        # Si no hay imagen, crear un mapa de fondo vacio con cuadricula
        if img_mapa is None:
            self.motor_crokis.establecer_limites_mapa(800, 600)
            ax.set_xlim(0, 800)
            ax.set_ylim(0, 600)
            ax.grid(True, color="#3A3F4C", linewidth=0.5, alpha=0.3)

        # Desactivar ejes
        ax.set_axis_off()

        # Dibujar el avatar
        x, y = self.motor_crokis.obtener_posicion_avatar()
        
        # Avatar: triangulo que indica direccion (rojo brillante)
        triangulo = [[x, y + 15], [x - 10, y - 10], [x + 10, y - 10]]
        triangulo_x = [p[0] for p in triangulo] + [triangulo[0][0]]
        triangulo_y = [p[1] for p in triangulo] + [triangulo[0][1]]
        
        ax.fill(triangulo_x, triangulo_y, color="#FF3333", edgecolor="#FF0000", linewidth=2)
        
        # Aura brillante alrededor del avatar
        ax.scatter([x], [y], s=400, color="#FF3333", alpha=0.2, zorder=1)

        # Actualizar etiqueta de coordenadas
        self.lbl_coords_crokis.config(text=f"Posicion: ({int(x)}, {int(y)})")

        # Refrescar el canvas
        self.canvas_crokis_widget.draw()

    def _on_key_crokis(self, event):
        """Manejador de eventos de teclado para mover el avatar."""
        if event.key == 'up':
            self.motor_crokis.mover_arriba()
        elif event.key == 'down':
            self.motor_crokis.mover_abajo()
        elif event.key == 'right':
            self.motor_crokis.mover_derecha()
        elif event.key == 'left':
            self.motor_crokis.mover_izquierda()
        else:
            return  # Tecla no reconocida

        # Redibujar el mapa con la nueva posicion
        self._cargar_mapa_crokis()

    def reiniciar_crokis(self):
        """Reinicia la posicion del avatar al centro del mapa."""
        self.motor_crokis.reiniciar_posicion()
        self._cargar_mapa_crokis()
