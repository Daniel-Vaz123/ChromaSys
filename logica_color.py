# Importo la biblioteca estándar para utilizar sus fórmulas de conversión de color
import colorsys

# Defino mi clase principal para gestionar las conversiones entre modelos espaciales
class MotorColor:
    
    # Lo declaro como método estático para usar la función sin instanciar la clase
    @staticmethod
    def rgb_a_hex(r, g, b):
        # Aseguro matemáticamente que los valores RGB no se salgan del rango 0-255
        r, g, b = max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b))
        
        # Formateo los enteros a texto hexadecimal base-16 en mayúsculas rellenando con ceros
        return f"#{r:02X}{g:02X}{b:02X}"

    # Creo un método para convertir un string hexadecimal a una tupla RGB
    @staticmethod
    def hex_a_rgb(hex_val):
        # Limpio el string quitándole el símbolo '#' si el usuario lo incluyó
        hex_val = hex_val.lstrip('#')
        
        # Valido que la longitud del hexadecimal sea exactamente de 6 caracteres
        if len(hex_val) != 6:
            raise ValueError("Hexadecimal inválido")
            
        # Recorto el texto en pares y convierto cada pedazo base-16 a un entero base-10
        return tuple(int(hex_val[i:i+2], 16) for i in (0, 2, 4))

    # Defino el método para pasar del modelo RGB al modelo HSL
    @staticmethod
    def rgb_a_hsl(r, g, b):
        # Normalizo los valores a escala 0.0 - 1.0 para que colorsys los pueda procesar
        h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
        
        # Des-normalizo multiplicando por grados (360) y porcentajes (100)
        return round(h * 360), round(s * 100), round(l * 100)

    # Defino el método para regresar del modelo HSL al modelo RGB
    @staticmethod
    def hsl_a_rgb(h, s, l):
        # Normalizo mis grados y porcentajes llevándolos al espacio unitario 0.0 - 1.0
        r, g, b = colorsys.hls_to_rgb(h / 360.0, l / 100.0, s / 100.0)
        
        # Escalo el resultado multiplicando por 255 para recuperar los enteros RGB
        return round(r * 255), round(g * 255), round(b * 255)

    # Creo un método para convertir valores RGB al modelo cilíndrico HSV
    @staticmethod
    def rgb_a_hsv(r, g, b):
        # Normalizo la entrada RGB a decimales
        h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        
        # Retorno los resultados formateados a grados y porcentajes enteros
        return round(h * 360), round(s * 100), round(v * 100)

    # Defino la función final para regresar de HSV a RGB
    @staticmethod
    def hsv_a_rgb(h, s, v):
        # Convierto mis parámetros a flotantes entre 0.0 y 1.0
        r, g, b = colorsys.hsv_to_rgb(h / 360.0, s / 100.0, v / 100.0)
        
        # Retorno los valores mapeados nuevamente al formato de monitor 0-255
        return round(r * 255), round(g * 255), round(b * 255)