# Importar la biblioteca estándar para la interfaz gráfica
import tkinter as tk

# Importar mi clase principal desde el módulo de la vista
from vista_gui import InterfazChromaSys

# Definir la función principal de arranque de mi aplicación
def main():
    
    # Crear la ventana raíz del sistema operativo
    root = tk.Tk()
    
    # Instanciar mi clase constructora pasándole la ventana base
    app = InterfazChromaSys(root)
    
    # Iniciar el bucle infinito para escuchar las acciones del usuario
    root.mainloop()

# Validar que ejecuto este archivo directamente para iniciar el programa
if __name__ == "__main__":
    main()