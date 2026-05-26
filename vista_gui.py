# Importo las bibliotecas estándar y herramientas de interfaz de usuario
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import random
import math
import numpy as np
import subprocess
import sys
import os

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
from logica_crokis import MotorCrokis, MAPA, MAPA_IMAGEN, EDIFICIOS, FILAS, COLS, buscar_ruta_astar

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
        self.orion_zoom       = 2.5   # rango inicial de la caja espacial
        self.orion_velocidad  = 1.0   # factor de velocidad

        # ── Estado de la cámara Orion (asíncrono respecto al loop) ────────────
        # El slider escribe aquí; el loop solo lee — nunca hay conflicto.
        # Zoom inicial para ver F1 (LEO) + F2 (TLI) juntas.
        self.limites_camara_orion = {
            'rango': 2.5,
            'cx':    0.0,   # centrado en la Tierra
        }
        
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

        # ── IDs de los temporizadores del Crokis ──────────────────────────────
        self._after_tick_id = None   # ID del after de _tick_juego
        self._after_ruta_id = None   # ID del after de _paso_ruta_automatica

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
        # frame_crokis: contenedor interno del juego (no se agrega al notebook)
        self.frame_crokis = ttk.Frame(self.notebook, style="Tab.TFrame")
        # Nueva pestaña unificada — reemplaza "8. Crokis" y "9. Simulador F1"
        self.frame_arcade = ttk.Frame(self.notebook, style="Tab.TFrame")

        self.notebook.add(self.frame_color,    text='   1. Colores   ')
        self.notebook.add(self.frame_imagen,   text='   2. Imágenes   ')
        self.notebook.add(self.frame_r2,       text='   3. Geometría 2D   ')
        self.notebook.add(self.frame_r3,       text='   4. Geometría 3D   ')
        self.notebook.add(self.frame_curvas,   text='   5. Curvas   ')
        self.notebook.add(self.frame_animacion,text='   6. Animación   ')
        self.notebook.add(self.frame_orion,    text='   7. Misión Orion 3D   ')
        self.notebook.add(self.frame_arcade,   text='   8. Arcade   ')

        # Disparo los métodos constructores de cada sección
        self.construir_menu_color()
        self.construir_menu_imagen()
        self.construir_menu_r2()
        self.construir_menu_r3()
        self.construir_menu_curvas()
        self.construir_menu_animacion()
        self.construir_menu_orion()
        self.construir_menu_arcade()

    # Configuro la identidad visual de los controles — Dark Mode espacial
    def configurar_estilos(self):
        style = ttk.Style()
        if 'clam' in style.theme_names():
            style.theme_use('clam')

        # ── Paleta de colores ─────────────────────────────────────────────────
        BG_DARK      = "#121212"   # fondo principal — negro puro cyberpunk
        BG_PANEL     = "#1E1E1E"   # fondo de paneles y pestañas
        BG_CARD      = "#252525"   # fondo de tarjetas / LabelFrames
        BG_INPUT     = "#1A1A1A"   # fondo de entradas de texto
        ACCENT_BLUE  = "#00FFFF"   # cian neón (acento primario)
        ACCENT_GOLD  = "#FFD700"   # dorado (acento secundario)
        ACCENT_RED   = "#FF4444"   # rojo de peligro
        ACCENT_DARK  = "#009999"   # cian oscuro para hover
        TEXT_PRIMARY = "#E8EAF0"   # texto principal (casi blanco)
        TEXT_MUTED   = "#6B7280"   # texto secundario / hints
        BORDER       = "#333333"   # bordes sutiles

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
            foreground="#000000", background=ACCENT_BLUE,
            borderwidth=0, relief="flat", padding=(10, 6))
        style.map("TButton",
            background=[('active', "#33FFFF"), ('pressed', ACCENT_DARK)],
            foreground=[('active', "#000000")])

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



    # ==================== MENÚ 7: MISIÓN ORION 3D ====================

    def construir_menu_orion(self):
        """Pestaña Misión Orion — panel lateral + lienzo 3D en blanco."""

        # ── PANEL LATERAL DE CONTROLES (izquierda) ────────────────────────────
        frame_ctrl = ttk.Frame(self.frame_orion, style="Control.TFrame")
        frame_ctrl.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        ttk.Label(frame_ctrl, text="Mision Orion",
                  style="Header.TLabel").pack(pady=(0, 12))

        ttk.Button(frame_ctrl, text="Iniciar",
                   command=self.iniciar_orion,
                   style="Gold.TButton").pack(fill='x', pady=3)
        ttk.Button(frame_ctrl, text="Pausar",
                   command=self.detener_orion,
                   style="Danger.TButton").pack(fill='x', pady=3)
        ttk.Button(frame_ctrl, text="Reiniciar",
                   command=self.reiniciar_orion).pack(fill='x', pady=3)

        ttk.Separator(frame_ctrl, orient='horizontal').pack(fill='x', pady=10)

        # Velocidad
        ttk.Label(frame_ctrl, text="Velocidad",
                  style="SubHeader.TLabel").pack()
        frame_vel = ttk.Frame(frame_ctrl, style="Control.TFrame")
        frame_vel.pack(pady=4)
        for etq, fac in [("1x", 2.0), ("2x", 4.0), ("4x", 8.0), ("8x", 16.0)]:
            ttk.Button(frame_vel, text=etq,
                       command=lambda f=fac: self._set_velocidad_orion(f)
                       ).pack(side='left', padx=2)
        self.lbl_velocidad_orion = ttk.Label(
            frame_ctrl, text="(Actual: x1.0)", style="TLabel")
        self.lbl_velocidad_orion.pack(pady=(0, 6))

        ttk.Separator(frame_ctrl, orient='horizontal').pack(fill='x', pady=10)

        # Zoom
        ttk.Label(frame_ctrl, text="Zoom",
                  style="SubHeader.TLabel").pack()
        self.var_zoom_orion = tk.DoubleVar(value=1.0)
        self.slider_zoom_orion = ttk.Scale(
            frame_ctrl, from_=0.2, to=3.0,
            variable=self.var_zoom_orion,
            orient="vertical", length=160,
            command=self._on_zoom_orion)
        self.slider_zoom_orion.pack(pady=4)
        self.lbl_zoom_orion = ttk.Label(
            frame_ctrl, text="1.00x", style="TLabel", width=6)
        self.lbl_zoom_orion.pack()
        ttk.Button(frame_ctrl, text="Reset zoom",
                   command=self._reset_zoom_orion).pack(fill='x', pady=6)

        ttk.Separator(frame_ctrl, orient='horizontal').pack(fill='x', pady=10)

        self.lbl_orion_estado = ttk.Label(
            frame_ctrl, text="Frame: 0 / 0",
            style="TLabel", wraplength=120, justify='center')
        self.lbl_orion_estado.pack(pady=4)

        # ── LIENZO 3D EN BLANCO (derecha) ─────────────────────────────────────
        frame_grafica = tk.Frame(self.frame_orion, bg="#000000")
        frame_grafica.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.fig_orion = Figure(facecolor="#000000")
        self.ax_orion  = self.fig_orion.add_subplot(111, projection='3d')
        self.fig_orion.subplots_adjust(left=0, right=1, bottom=0, top=1,
                                       wspace=0, hspace=0)
        self.ax_orion.dist = 7

        # Fondo negro y ejes ocultos — lienzo listo para recibir datos
        self.ax_orion.set_facecolor("#000000")
        self.ax_orion.set_axis_off()
        for pane in (self.ax_orion.xaxis.pane,
                     self.ax_orion.yaxis.pane,
                     self.ax_orion.zaxis.pane):
            pane.fill = False
            pane.set_edgecolor("#000000")
        self.ax_orion.grid(False)

        self.canvas_orion_widget = FigureCanvasTkAgg(
            self.fig_orion, master=frame_grafica)
        self.canvas_orion_widget.get_tk_widget().pack(
            fill=tk.BOTH, expand=True)
        self.canvas_orion_widget.mpl_connect(
            "scroll_event", self._on_scroll_orion)
        self.canvas_orion_widget.draw()

    # ── Zoom interactivo ──────────────────────────────────────────────────────

    def _on_zoom_orion(self, valor_str):
        """Callback del slider — zoom dinamico operativo en pausa y reproduccion."""
        factor = max(0.2, min(3.0, float(valor_str)))
        self.orion_zoom = factor
        self.lbl_zoom_orion.config(text=f"{factor:.2f}x")
        self._callback_zoom(factor)

    def _callback_zoom(self, factor):
        """
        Aplica zoom dinamico multiplicando los limites base por 1/factor.
        factor > 1 = zoom in (limites mas chicos).
        factor < 1 = zoom out (limites mas grandes).
        Funciona tanto en pausa como en reproduccion.
        """
        if not hasattr(self, 'limite_x_base'):
            return   # limites base aun no calculados
        ax = self.ax_orion
        inv = 1.0 / factor
        ax.set_xlim([self.limite_x_base[0] * inv, self.limite_x_base[1] * inv])
        ax.set_ylim([self.limite_y_base[0] * inv, self.limite_y_base[1] * inv])
        ax.set_zlim([self.limite_z_base[0] * inv, self.limite_z_base[1] * inv])
        ax.set_box_aspect([1, 1, 1])
        ax.autoscale(enable=False, axis='both')
        # Refresca inmediatamente, incluso si la animacion esta en pausa
        self.canvas_orion_widget.draw_idle()
        self.fig_orion.canvas.flush_events()

    def _aplicar_limites_camara(self):
        """Delega al callback de zoom con el factor actual."""
        self._callback_zoom(self.orion_zoom)

    def _on_scroll_orion(self, event):
        """Rueda del raton: zoom suave."""
        nuevo = self.orion_zoom * (0.85 if event.step > 0 else 1.15)
        nuevo = max(0.2, min(3.0, nuevo))
        self.var_zoom_orion.set(nuevo)
        self._on_zoom_orion(str(nuevo))

    def _reset_zoom_orion(self):
        self.var_zoom_orion.set(1.0)
        self._on_zoom_orion("1.0")

    def _set_velocidad_orion(self, factor):
        self.orion_velocidad = factor
        self.motor_orion.factor_velocidad = factor
        etq = {2.0: "x1.0", 4.0: "x2.0", 8.0: "x4.0", 16.0: "x8.0"}.get(
            factor, f"x{factor}")
        self.lbl_velocidad_orion.config(text=f"(Actual: {etq})")

    # Control del game loop

    def iniciar_orion(self):
        if not self.orion_animando:
            self.orion_animando = True
            self.loop_orion()

    def detener_orion(self):
        self.orion_animando = False
        if self.job_orion is not None:
            self.root.after_cancel(self.job_orion)
            self.job_orion = None

    def reiniciar_orion(self):
        self.detener_orion()
        self.motor_orion.reiniciar()
        if hasattr(self, '_orion_camara_inicializada'):
            del self._orion_camara_inicializada
        pos_inicial = np.array([
            float(self.motor_orion.X_total[0]),
            float(self.motor_orion.Y_total[0]),
            float(self.motor_orion.Z_total[0]),
        ])
        datos = self.motor_orion.obtener_datos_escena(pos_inicial)
        self._renderizar_orion(datos)

    def loop_orion(self):
        if self.orion_animando:
            pos_capsula = self.motor_orion.procesar_siguiente_frame()
            datos       = self.motor_orion.obtener_datos_escena(pos_capsula)
            self._renderizar_orion(datos)
            self.job_orion = self.root.after(16, self.loop_orion)

    # Renderizado espacial

    def _renderizar_orion(self, datos):
        """
        Escalado visual agresivo: R_tierra=16%, R_luna=6% de dist_base.
        Limites base guardados en self.limite_*_base para zoom dinamico.
        Margenes cero, autoscaling bloqueado.
        logica_orion.py no fue tocado.
        """
        ax = self.ax_orion
        ax.clear()

        self.fig_orion.patch.set_facecolor("#000000")
        ax.set_facecolor("#000000")

        if not hasattr(self, '_orion_camara_inicializada'):
            ax.view_init(elev=90, azim=-90)
            self._orion_camara_inicializada = True

        # Arreglos de la trayectoria
        X_total = self.motor_orion.X_total
        Y_total = self.motor_orion.Y_total
        Z_total = self.motor_orion.Z_total

        # Proporcion dinamica
        distancia_viaje = float(np.sqrt(
            float(X_total[-1])**2 +
            float(Y_total[-1])**2 +
            float(Z_total[-1])**2
        ))
        dist_base = max(distancia_viaje, 50000)

        # 1. ESCALADO VISUAL AGRESIVO
        R_tierra = dist_base * 0.05   # 5% — destaca sin estorbar
        R_luna   = dist_base * 0.015  # 1.5%

        # Auto-encuadre máximo: usa los valores reales del arreglo + 5%
        lim_x = float(np.max(np.abs(X_total))) * 1.05
        lim_y = float(np.max(np.abs(Y_total))) * 1.05
        max_lim = max(lim_x, lim_y)

        # Registro de limites base para zoom dinamico
        self.limite_x_base = (-max_lim, max_lim)
        self.limite_y_base = (-max_lim, max_lim)
        self.limite_z_base = (-max_lim, max_lim)   # mismo rango → cubo perfecto

        # Aplicar limites escalados por el zoom actual
        inv = 1.0 / self.orion_zoom
        ax.set_xlim([self.limite_x_base[0] * inv, self.limite_x_base[1] * inv])
        ax.set_ylim([self.limite_y_base[0] * inv, self.limite_y_base[1] * inv])
        ax.set_zlim([self.limite_z_base[0] * inv, self.limite_z_base[1] * inv])

        # Proporcion inquebrantable y bloqueo
        ax.set_box_aspect([1, 1, 1])
        ax.autoscale(enable=False, axis='both')

        # 3. MARGENES CERO
        self.fig_orion.subplots_adjust(left=0, right=1, bottom=0, top=1)
        ax.set_axis_off()
        for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
            pane.fill = False
            pane.set_edgecolor("#000000")
        ax.grid(False)

        # Estrellas de fondo (semilla fija)
        rng = np.random.default_rng(seed=42)
        x0, x1 = self.limite_x_base
        y0, y1 = self.limite_y_base
        sx = rng.uniform(x0, x1, 300)
        sy = rng.uniform(y0, y1, 300)
        sz = rng.uniform(y0 * 0.1, y1 * 0.1, 300)
        ax.scatter(sx, sy, sz, color="white", s=0.8, alpha=0.6,
                   depthshade=False)

        # Malla base para esferas (50x50)
        u = np.linspace(0, 2 * np.pi, 50)
        v = np.linspace(0, np.pi, 50)

        # Tierra — centro (0,0,0), radio R_tierra
        x_t = R_tierra * np.outer(np.cos(u), np.sin(v))
        y_t = R_tierra * np.outer(np.sin(u), np.sin(v))
        z_t = R_tierra * np.outer(np.ones(np.size(u)), np.cos(v))

        import os
        from PIL import Image as _PIL
        if os.path.isfile("tierra.jpg"):
            img = _PIL.open("tierra.jpg").convert("RGB").resize((50, 50), _PIL.LANCZOS)
            arr = np.array(img, dtype=np.float32) / 255.0
            rgba = np.ones((50, 50, 4), dtype=np.float32)
            rgba[:, :, :3] = arr
            ax.plot_surface(x_t, y_t, z_t, facecolors=rgba,
                            rstride=1, cstride=1, linewidth=0,
                            antialiased=False, shade=False)
        else:
            ax.plot_surface(x_t, y_t, z_t, color='royalblue', alpha=0.9,
                            linewidth=0, antialiased=False)
        ax.text(0, 0, R_tierra * 1.2, "Tierra",
                color="#00AEEF", fontsize=8, ha='center', fontweight='bold')

        # Luna — centro en pos_x_luna/pos_y_luna (NO el último punto de X_total)
        lx = self.motor_orion.pos_x_luna
        ly = self.motor_orion.pos_y_luna
        lz = self.motor_orion.pos_z_luna
        x_l = lx + R_luna * np.outer(np.cos(u), np.sin(v))
        y_l = ly + R_luna * np.outer(np.sin(u), np.sin(v))
        z_l = lz + R_luna * np.outer(np.ones(np.size(u)), np.cos(v))

        if os.path.isfile("luna.jpg"):
            img_l = _PIL.open("luna.jpg").convert("RGB").resize((50, 50), _PIL.LANCZOS)
            arr_l = np.array(img_l, dtype=np.float32) / 255.0
            rgba_l = np.ones((50, 50, 4), dtype=np.float32)
            rgba_l[:, :, :3] = arr_l
            ax.plot_surface(x_l, y_l, z_l, facecolors=rgba_l,
                            rstride=1, cstride=1, linewidth=0,
                            antialiased=False, shade=False)
        else:
            ax.plot_surface(x_l, y_l, z_l, color='silver', alpha=0.9,
                            linewidth=0, antialiased=False)
        ax.text(lx, ly, lz + R_luna * 1.3, "Luna",
                color="#C8C8C8", fontsize=8, ha='center', fontweight='bold')

        # Ruta completa en cyan de alto contraste (F1 + F2 de fondo)
        ax.plot(X_total, Y_total, Z_total,
                color='cyan', alpha=0.5, linewidth=2.5)

        # Etiquetas de telemetría — días de la misión
        motor = self.motor_orion
        eventos = [
            (motor.idx_dia0,  "Día 0: Despegue",      "#00FFCC"),
            (motor.idx_dia1,  "Día 1: TLI",            "#00FFCC"),
            (motor.idx_dia3,  "Día 3: Órbita Lunar",   "#00FFCC"),
            (motor.idx_dia6,  "Día 6: Regreso",         "#00FFCC"),
            (motor.idx_dia9,  "Día 9: Reentrada",       "#FF6B35"),
            (motor.idx_dia10, "Día 10: Splashdown",     "#FF6B35"),
        ]
        offset = max_lim * 0.06
        for idx, etq, col in eventos:
            ix = min(int(idx), len(X_total) - 1)
            ax.scatter([X_total[ix]], [Y_total[ix]], [Z_total[ix]],
                       color=col, s=18, zorder=7, depthshade=False)
            ax.text(float(X_total[ix]), float(Y_total[ix]),
                    float(Z_total[ix]) + offset,
                    etq, color=col, fontsize=8,
                    ha='center', va='bottom', fontweight='bold')

        # Estela activa — cyan con degradado
        tray = datos["trayectoria"]
        if len(tray) >= 2:
            tray_arr = np.array(tray)
            n = len(tray_arr)
            for i in range(n - 1):
                a = 0.20 + 0.80 * (i / max(n - 1, 1))
                ax.plot(tray_arr[i:i+2, 0],
                        tray_arr[i:i+2, 1],
                        tray_arr[i:i+2, 2],
                        color="#00FFFF", linewidth=2.0, alpha=a)

        # Marcador de Orion
        cap = datos["capsula"]
        ax.scatter([cap[0]], [cap[1]], [cap[2]],
                   color="#FFD700", s=80, zorder=10, depthshade=False)
        ax.scatter([cap[0]], [cap[1]], [cap[2]],
                   color="#FFD700", s=300, alpha=0.15, zorder=9,
                   depthshade=False)
        ax.text(cap[0], cap[1], cap[2] + dist_base * 0.04,
                "Orion", color="#FFD700", fontsize=8,
                ha='center', fontweight='bold')

        ax.set_title("Mision Orion  |  F0-F5: Despegue → LEO → TLI → LOR → Regreso → Reentrada",
                     color="#00AEEF", fontsize=8, pad=2, fontweight='bold')

        self.canvas_orion_widget.draw()
        self.lbl_orion_estado.config(
            text=f"Frame: {datos['frame']} / {datos['total']}")

    def construir_menu_crokis(self):
        """Pestaña PAC-TESE — minijuego de cuadrícula estilo Pac-Man."""
        # ── Barra superior ────────────────────────────────────────────────────
        frame_top = ttk.Frame(self.frame_crokis, style="Control.TFrame")
        frame_top.pack(fill='x', padx=10, pady=6)

        ttk.Label(frame_top, text="PAC-TESE",
                  style="Header.TLabel").pack(side='left', padx=8)

        self.lbl_puntaje_crokis = ttk.Label(
            frame_top, text="Puntaje: 0", style="SubHeader.TLabel")
        self.lbl_puntaje_crokis.pack(side='left', padx=20)

        self.lbl_puntos_crokis = ttk.Label(
            frame_top, text="Puntos: 0", style="TLabel")
        self.lbl_puntos_crokis.pack(side='left', padx=10)

        self.lbl_modo_crokis = ttk.Label(
            frame_top, text="", style="TLabel")
        self.lbl_modo_crokis.pack(side='left', padx=10)

        ttk.Button(frame_top, text="Reiniciar",
                   command=self.reiniciar_crokis,
                   style="Danger.TButton").pack(side='right', padx=8)

        ttk.Label(frame_top,
                  text="← ↑ ↓ →  mover  |  Doble clic → navegar automático",
                  style="TLabel").pack(side='right', padx=10)

        # ── Lienzo del mapa ───────────────────────────────────────────────────
        frame_lienzo = tk.Frame(self.frame_crokis, bg="#0A0A0A", bd=2,
                                relief="sunken")
        frame_lienzo.pack(fill='both', expand=True, padx=10, pady=6)

        self.fig_crokis = Figure(facecolor="#0A0A0A")
        self.ax_crokis  = self.fig_crokis.add_subplot(111)
        self.fig_crokis.subplots_adjust(left=0, right=1, top=1, bottom=0)

        self.canvas_crokis_widget = FigureCanvasTkAgg(
            self.fig_crokis, master=frame_lienzo)
        self.canvas_crokis_widget.get_tk_widget().pack(
            expand=True, fill='both')

        # Conectar eventos de teclado y doble clic
        self.canvas_crokis_widget.mpl_connect(
            "key_press_event", self._on_key_crokis)
        self.canvas_crokis_widget.mpl_connect(
            "button_press_event", self._on_click_crokis)
        self.canvas_crokis_widget.get_tk_widget().focus_set()

        self._dibujar_crokis()

        # Iniciar el bucle de juego (fantasmas + fruta)
        self._after_tick_id = self.root.after(200, self._tick_juego)

    # ── Bucle de juego ────────────────────────────────────────────────────────

    def _tick_juego(self):
        """Actualiza fantasmas y fruta cada 200 ms. No bloquea la UI."""
        motor = self.motor_crokis
        if motor.game_over or motor.juego_terminado():
            self._dibujar_crokis()
            return   # detener el bucle

        motor.tick_fantasmas(dt=0.2)
        self._dibujar_crokis()
        self._after_tick_id = self.root.after(200, self._tick_juego)

    # ── Navegación automática A* ──────────────────────────────────────────────

    def _on_click_crokis(self, event):
        """Maneja el doble clic en el canvas para navegación automática A*."""
        if not event.dblclick:
            return
        if event.inaxes != self.ax_crokis:
            return
        if event.xdata is None or event.ydata is None:
            return

        col  = int(round(event.xdata))
        fila = int(round(event.ydata))

        if not (0 <= fila < FILAS and 0 <= col < COLS):
            return
        if MAPA[fila, col] == 1:
            return   # destino es pared

        motor = self.motor_crokis
        if motor.game_over:
            return

        # Cancelar ruta anterior si existe
        if self._after_ruta_id is not None:
            self.root.after_cancel(self._after_ruta_id)
            self._after_ruta_id = None

        inicio  = (motor.py, motor.px)
        destino = (fila, col)
        ruta = buscar_ruta_astar(MAPA, inicio, destino)

        if not ruta:
            return   # sin ruta disponible

        # Excluir la celda actual (ya estamos ahí)
        motor.ruta_activa = ruta[1:]
        self._dibujar_crokis()   # mostrar la ruta verde antes de moverse
        self._after_ruta_id = self.root.after(150, self._paso_ruta_automatica)

    def _paso_ruta_automatica(self):
        """Avanza un paso en la ruta A* cada 150 ms."""
        motor = self.motor_crokis

        if motor.game_over or not motor.ruta_activa:
            motor.ruta_activa = []
            self._after_ruta_id = None
            self._dibujar_crokis()
            return

        fila, col = motor.ruta_activa.pop(0)
        dx = col  - motor.px
        dy = fila - motor.py

        if   dx == 1:  motor.mover_derecha()
        elif dx == -1: motor.mover_izquierda()
        elif dy == 1:  motor.mover_abajo()
        elif dy == -1: motor.mover_arriba()

        self._dibujar_crokis()

        if motor.ruta_activa and not motor.game_over:
            self._after_ruta_id = self.root.after(150, self._paso_ruta_automatica)
        else:
            motor.ruta_activa = []
            self._after_ruta_id = None

    # ── Renderizado ───────────────────────────────────────────────────────────

    def _dibujar_crokis(self):
        """Renderiza el mapa completo: estructura, puntos, ítems, fantasmas y jugador."""
        ax = self.ax_crokis
        ax.clear()
        ax.set_facecolor("#0A0A0A")
        self.fig_crokis.patch.set_facecolor("#0A0A0A")

        estado = self.motor_crokis.obtener_estado()
        puntos = estado["puntos"]

        # Límites del eje (Y invertido: fila 0 arriba)
        ax.set_xlim(-0.5, COLS - 0.5)
        ax.set_ylim(FILAS - 0.5, -0.5)
        ax.set_aspect('equal')
        ax.set_axis_off()

        # ── 1. Estructura del mapa con imshow (una sola llamada) ──────────────
        ax.imshow(MAPA_IMAGEN,
                  extent=[-0.5, COLS - 0.5, FILAS - 0.5, -0.5],
                  origin='upper',
                  interpolation='nearest',
                  zorder=1,
                  aspect='auto')

        # ── 2. Etiquetas de edificios ─────────────────────────────────────────
        for col_c, fila_c, nombre in EDIFICIOS:
            ax.text(col_c, fila_c, nombre,
                    color="#00AEEF", fontsize=5.5,
                    ha='center', va='center',
                    fontweight='bold',
                    multialignment='center',
                    zorder=2)

        # ── 3. Puntos recolectables (amarillos) ───────────────────────────────
        pts_x = [c for f in range(FILAS) for c in range(COLS)
                 if puntos[f, c] == 0]
        pts_y = [f for f in range(FILAS) for c in range(COLS)
                 if puntos[f, c] == 0]
        if pts_x:
            ax.scatter(pts_x, pts_y, s=18, color="#FFD700",
                       zorder=3, linewidths=0)

        # ── 4. Pastillas de poder (blanco, tamaño grande) ─────────────────────
        for pc, pf in estado["pastillas_poder"]:
            ax.scatter([pc], [pf], s=140, color="#FFFFFF",
                       zorder=4, linewidths=0)

        # ── 5. Fruta TESE (estrella naranja) ──────────────────────────────────
        if estado["fruta_activa"] is not None:
            fc, ff = estado["fruta_activa"]
            ax.scatter([fc], [ff], s=120, color="#FF6600",
                       marker='*', zorder=4, linewidths=0)

        # ── 6. Ruta A* activa (línea verde neón) ──────────────────────────────
        ruta = estado["ruta_activa"]
        if ruta:
            # Incluir posición actual del jugador como primer punto de la línea
            rx = [estado["px"]] + [c for (f, c) in ruta]
            ry = [estado["py"]] + [f for (f, c) in ruta]
            ax.plot(rx, ry, color="#00FF00", linewidth=1.5,
                    alpha=0.6, zorder=3)

        # ── 7. Fantasmas ──────────────────────────────────────────────────────
        for gh in estado["fantasmas"]:
            color = gh["color"]
            # Aura del fantasma
            ax.scatter([gh["fx"]], [gh["fy"]], s=280,
                       color=color, alpha=0.25, zorder=6, linewidths=0)
            # Cuerpo del fantasma (marcador cuadrado)
            ax.scatter([gh["fx"]], [gh["fy"]], s=160,
                       color=color, marker='s', zorder=7, linewidths=0)

        # ── 8. Jugador (flecha roja) ───────────────────────────────────────────
        px, py = estado["px"], estado["py"]
        marcadores = {'right': '>', 'left': '<', 'up': '^', 'down': 'v'}
        marker = marcadores.get(estado["direccion"], '>')
        ax.scatter([px], [py], s=320, color="#FF3333",
                   alpha=0.25, zorder=8, linewidths=0)
        ax.scatter([px], [py], s=120, color="#FF3333",
                   marker=marker, zorder=9, linewidths=0)

        # ── 9. Mensajes de estado ─────────────────────────────────────────────
        if estado["game_over"]:
            ax.text(COLS / 2, FILAS / 2,
                    "GAME OVER",
                    color="#FF0000", fontsize=18, fontweight='bold',
                    ha='center', va='center', zorder=10,
                    bbox=dict(boxstyle='round,pad=0.6',
                              facecolor='#0A0A0A', edgecolor='#FF0000',
                              linewidth=2))

        elif estado["terminado"]:
            ax.text(COLS / 2, FILAS / 2,
                    "¡CAMPUS CONQUISTADO!\n¡Todos los puntos recolectados!",
                    color="#FFD700", fontsize=14, fontweight='bold',
                    ha='center', va='center', zorder=10,
                    bbox=dict(boxstyle='round,pad=0.5',
                              facecolor='#0A0A0A', edgecolor='#FFD700',
                              linewidth=2))

        # ── 10. Actualizar etiquetas Tkinter ──────────────────────────────────
        self.lbl_puntaje_crokis.config(
            text=f"Puntaje: {estado['puntaje']}")
        self.lbl_puntos_crokis.config(
            text=f"Puntos: {self.motor_crokis.puntos_restantes()}")

        # Indicador de modo vulnerable
        timer = estado.get("modo_vulnerable_timer", 0)
        if timer > 0:
            self.lbl_modo_crokis.config(
                text=f"⚡ PODER {timer:.1f}s", foreground="#0000FF")
        else:
            self.lbl_modo_crokis.config(text="", foreground="#E8EAF0")

        self.canvas_crokis_widget.draw_idle()

    # ── Teclado ───────────────────────────────────────────────────────────────

    def _on_key_crokis(self, event):
        """Maneja las teclas de dirección. Cancela la ruta automática si estaba activa."""
        motor = self.motor_crokis
        if motor.game_over:
            return

        # Cancelar ruta automática al presionar tecla
        if self._after_ruta_id is not None:
            self.root.after_cancel(self._after_ruta_id)
            self._after_ruta_id = None
            motor.ruta_activa = []

        teclas = {
            'up':    motor.mover_arriba,
            'down':  motor.mover_abajo,
            'right': motor.mover_derecha,
            'left':  motor.mover_izquierda,
        }
        if event.key in teclas:
            teclas[event.key]()
            self._dibujar_crokis()

    # ── Reinicio ──────────────────────────────────────────────────────────────

    def reiniciar_crokis(self):
        """Reinicia el juego al estado inicial y reactiva el bucle de juego."""
        # Cancelar temporizadores pendientes
        if self._after_tick_id is not None:
            self.root.after_cancel(self._after_tick_id)
            self._after_tick_id = None
        if self._after_ruta_id is not None:
            self.root.after_cancel(self._after_ruta_id)
            self._after_ruta_id = None

        self.motor_crokis.reiniciar()
        self._dibujar_crokis()

        # Reiniciar el bucle de juego
        self._after_tick_id = self.root.after(200, self._tick_juego)


    # ==================== MENÚ 9: SIMULADOR F1 ====================

    # ==================== MENÚ 8: ARCADE DASHBOARD ====================

    def construir_menu_arcade(self):
        """
        Dashboard unificado con 3 tarjetas de juego:
          1. PAC-TESE (Crokis interactivo)
          2. Simulador F1 (COTA)
          3. Ronin Waves (juego_barcos.py)
        """
        BG_DARK   = "#121212"
        BG_CARD   = "#1E1E1E"
        BG_INNER  = "#252525"
        ACCENT    = "#00FFFF"
        GOLD      = "#FFD700"
        CYAN      = "#00FFFF"
        MUTED     = "#6B7280"
        WHITE     = "#E8EAF0"
        BORDER    = "#333333"

        frame = self.frame_arcade
        frame.configure(style="Tab.TFrame")

        # ── Encabezado ────────────────────────────────────────────────────────
        hdr = ttk.Frame(frame, style="Tab.TFrame")
        hdr.pack(fill='x', padx=24, pady=(18, 6))
        ttk.Label(hdr, text="🕹  Arcade Dashboard",
                  style="Header.TLabel").pack(side='left')
        ttk.Label(hdr,
                  text="Selecciona un juego para iniciarlo",
                  style="TLabel", foreground=MUTED).pack(side='left', padx=16)

        ttk.Separator(frame, orient='horizontal').pack(fill='x', padx=24, pady=(0, 14))

        # ── Contenedor de las 3 columnas ──────────────────────────────────────
        cols_frame = ttk.Frame(frame, style="Tab.TFrame")
        cols_frame.pack(fill='both', expand=True, padx=24, pady=4)
        cols_frame.columnconfigure(0, weight=1, uniform="card")
        cols_frame.columnconfigure(1, weight=1, uniform="card")
        cols_frame.columnconfigure(2, weight=1, uniform="card")
        cols_frame.columnconfigure(3, weight=1, uniform="card")
        cols_frame.rowconfigure(0, weight=1)

        # ── Helper: construir una tarjeta ─────────────────────────────────────
        def make_card(parent, col, emoji, titulo, subtitulo, descripcion,
                      controles, btn_texto, btn_style, btn_cmd, lbl_var_name):
            outer = tk.Frame(parent, bg=BORDER, bd=1, relief="flat")
            outer.grid(row=0, column=col, sticky='nsew', padx=10, pady=4)

            inner = tk.Frame(outer, bg=BG_INNER)
            inner.pack(fill='both', expand=True, padx=1, pady=1)

            # Emoji grande
            tk.Label(inner, text=emoji, font=('Segoe UI', 36),
                     bg=BG_INNER, fg=WHITE).pack(pady=(20, 4))

            # Título
            tk.Label(inner, text=titulo,
                     font=('Segoe UI', 14, 'bold'),
                     bg=BG_INNER, fg=ACCENT).pack(pady=(0, 2))

            # Subtítulo
            tk.Label(inner, text=subtitulo,
                     font=('Segoe UI', 9, 'italic'),
                     bg=BG_INNER, fg=MUTED,
                     wraplength=220, justify='center').pack(pady=(0, 10))

            # Separador
            tk.Frame(inner, bg=BORDER, height=1).pack(fill='x', padx=16, pady=4)

            # Descripción
            tk.Label(inner, text=descripcion,
                     font=('Segoe UI', 9),
                     bg=BG_INNER, fg=WHITE,
                     wraplength=220, justify='center').pack(padx=14, pady=(4, 10))

            # Controles
            ctrl_frame = tk.Frame(inner, bg=BG_CARD,
                                  highlightbackground=BORDER,
                                  highlightthickness=1)
            ctrl_frame.pack(fill='x', padx=14, pady=(0, 12))
            tk.Label(ctrl_frame, text="Controles",
                     font=('Segoe UI', 8, 'bold'),
                     bg=BG_CARD, fg=GOLD).pack(anchor='w', padx=8, pady=(6, 2))
            for tecla, accion in controles:
                row = tk.Frame(ctrl_frame, bg=BG_CARD)
                row.pack(fill='x', padx=8, pady=1)
                tk.Label(row, text=tecla,
                         font=('Consolas', 8, 'bold'),
                         bg=BG_CARD, fg=CYAN,
                         width=14, anchor='w').pack(side='left')
                tk.Label(row, text=accion,
                         font=('Segoe UI', 8),
                         bg=BG_CARD, fg=WHITE,
                         anchor='w').pack(side='left')
            tk.Frame(ctrl_frame, bg=BG_CARD, height=6).pack()

            # Botón de acción
            btn = ttk.Button(inner, text=btn_texto,
                             style=btn_style, command=btn_cmd,
                             width=24)
            btn.pack(pady=(6, 8), ipadx=10, ipady=8)

            # Label de estado
            lbl = tk.Label(inner, text="",
                           font=('Consolas', 8),
                           bg=BG_INNER, fg=MUTED)
            lbl.pack(pady=(0, 16))
            setattr(self, lbl_var_name, lbl)

        # ── Tarjeta 1: PAC-TESE ───────────────────────────────────────────────
        make_card(
            cols_frame, col=0,
            emoji="👻",
            titulo="PAC-TESE",
            subtitulo="Campus Interactivo",
            descripcion=(
                "Recorre el mapa del TESE, esquiva fantasmas y recolecta "
                "puntos usando el algoritmo A* para navegación automática."
            ),
            controles=[
                ("← ↑ ↓ →",    "Mover al jugador"),
                ("Doble clic",  "Navegar automático"),
                ("Reiniciar",   "Botón en la vista"),
            ],
            btn_texto="🎮  Jugar PAC-TESE",
            btn_style="TButton",
            btn_cmd=self._abrir_pactese,
            lbl_var_name="lbl_estado_pactese",
        )

        # ── Tarjeta 2: Simulador F1 ───────────────────────────────────────────
        self._f1_proceso = None
        make_card(
            cols_frame, col=1,
            emoji="🏎",
            titulo="Simulador F1",
            subtitulo="Circuito de las Américas (COTA)",
            descripcion=(
                "Motor de físicas 2D independiente con cámara dinámica, "
                "detección pixel-perfect de pista y telemetría en tiempo real."
            ),
            controles=[
                ("↑  Arriba",   "Acelerar"),
                ("↓  Abajo",    "Frenar / Reversa"),
                ("← →",         "Girar"),
                ("ESC",         "Cerrar"),
            ],
            btn_texto="🚦  Iniciar F1",
            btn_style="Gold.TButton",
            btn_cmd=self._lanzar_simulador_f1,
            lbl_var_name="lbl_estado_f1",
        )

        # ── Tarjeta 3: Ronin Waves ────────────────────────────────────────────
        self._barcos_proceso = None
        make_card(
            cols_frame, col=2,
            emoji="⚓",
            titulo="Ronin Waves",
            subtitulo="Combate Naval Top-Down",
            descripcion=(
                "Sobrevive 60 segundos recolectando suministros mientras "
                "te defiendes de flotas enemigas en alta mar."
            ),
            controles=[
                ("← ↑ ↓ →",   "Mover la lancha"),
                ("ESPACIO",    "Disparar"),
                ("R",          "Reiniciar"),
                ("ESC",        "Cerrar"),
            ],
            btn_texto="🌊  Iniciar Ronin Waves",
            btn_style="TButton",
            btn_cmd=self._lanzar_barcos,
            lbl_var_name="lbl_estado_barcos",
        )

        # ── Tarjeta 4: Buscaminas Cyber-Grid ─────────────────────────────────
        self._buscaminas_proceso = None
        make_card(
            cols_frame, col=3,
            emoji="💣",
            titulo="Buscaminas Cyber-Grid",
            subtitulo="Despeja el tablero sin activar los pulsos",
            descripcion=(
                "Pon a prueba tu lógica. Despeja el tablero sin activar "
                "los pulsos electromagnéticos. Implementa lógica recursiva avanzada."
            ),
            controles=[
                ("Clic Izq",   "Revelar celda"),
                ("Clic Der",   "Colocar bandera"),
                ("R",          "Reiniciar"),
                ("ESC",        "Cerrar"),
            ],
            btn_texto="💣  Iniciar Buscaminas",
            btn_style="Danger.TButton",
            btn_cmd=self._lanzar_buscaminas,
            lbl_var_name="lbl_estado_buscaminas",
        )

        # ── Nota al pie ───────────────────────────────────────────────────────
        ttk.Separator(frame, orient='horizontal').pack(fill='x', padx=24, pady=(10, 4))
        ttk.Label(frame,
                  text="Los juegos se abren en ventanas independientes y no bloquean ChromaSys.",
                  style="TLabel", foreground=MUTED).pack(pady=(2, 10))

    # ── Launchers ─────────────────────────────────────────────────────────────

    def _abrir_pactese(self):
        """Abre una ventana Toplevel con el juego PAC-TESE embebido."""
        win = tk.Toplevel(self.root)
        win.title("PAC-TESE — ChromaSys")
        win.configure(bg="#0A0A0A")
        win.geometry("900x700")

        # Reutiliza frame_crokis como contenedor dentro del Toplevel
        self.frame_crokis = ttk.Frame(win, style="Tab.TFrame")
        self.frame_crokis.pack(fill='both', expand=True)

        # Cancela timers previos si los hubiera
        if self._after_tick_id:
            self.root.after_cancel(self._after_tick_id)
            self._after_tick_id = None
        if self._after_ruta_id:
            self.root.after_cancel(self._after_ruta_id)
            self._after_ruta_id = None

        self.construir_menu_crokis()
        self.lbl_estado_pactese.config(text="✔  PAC-TESE abierto en ventana nueva.")

        def on_close():
            if self._after_tick_id:
                self.root.after_cancel(self._after_tick_id)
            if self._after_ruta_id:
                self.root.after_cancel(self._after_ruta_id)
            win.destroy()

        win.protocol("WM_DELETE_WINDOW", on_close)

    def _lanzar_simulador_f1(self):
        """Lanza juego_f1.py como proceso independiente sin bloquear la GUI."""
        if self._f1_proceso is not None and self._f1_proceso.poll() is None:
            self.lbl_estado_f1.config(text="⚠  El simulador ya está en ejecución.")
            return

        ruta_juego = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "juego_f1.py")

        if not os.path.isfile(ruta_juego):
            self.lbl_estado_f1.config(
                text="✗  No se encontró juego_f1.py.")
            return

        try:
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            self._f1_proceso = subprocess.Popen(
                [sys.executable, ruta_juego], creationflags=flags)
            self.lbl_estado_f1.config(text="✔  Simulador iniciado correctamente.")
        except Exception as e:
            self.lbl_estado_f1.config(text=f"✗  Error al lanzar: {e}")

    def _lanzar_barcos(self):
        """Lanza juego_barcos.py como proceso independiente sin bloquear la GUI."""
        if self._barcos_proceso is not None and self._barcos_proceso.poll() is None:
            self.lbl_estado_barcos.config(text="⚠  Ronin Waves ya está en ejecución.")
            return

        ruta_juego = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "juego_barcos.py")

        if not os.path.isfile(ruta_juego):
            self.lbl_estado_barcos.config(
                text="✗  No se encontró juego_barcos.py.")
            return

        try:
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            self._barcos_proceso = subprocess.Popen(
                [sys.executable, ruta_juego], creationflags=flags)
            self.lbl_estado_barcos.config(text="✔  Ronin Waves iniciado correctamente.")
        except Exception as e:
            self.lbl_estado_barcos.config(text=f"✗  Error al lanzar: {e}")

    def _lanzar_buscaminas(self):
        """Lanza juego_buscaminas.py como proceso independiente sin bloquear la GUI."""
        if self._buscaminas_proceso is not None and self._buscaminas_proceso.poll() is None:
            self.lbl_estado_buscaminas.config(text="⚠  Buscaminas ya está en ejecución.")
            return

        ruta_juego = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "juego_buscaminas.py")

        if not os.path.isfile(ruta_juego):
            self.lbl_estado_buscaminas.config(
                text="✗  No se encontró juego_buscaminas.py.")
            return

        try:
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            self._buscaminas_proceso = subprocess.Popen(
                [sys.executable, ruta_juego], creationflags=flags)
            self.lbl_estado_buscaminas.config(text="✔  Buscaminas iniciado correctamente.")
        except Exception as e:
            self.lbl_estado_buscaminas.config(text=f"✗  Error al lanzar: {e}")
