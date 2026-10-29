import sys
import os

def main():
    print("¡Hola desde el sistema central del PiCar-X!")
    print("El código se ha desplegado y ejecutado correctamente.")
    print(f"Versión de Python: {sys.version.split()[0]}")
    print(f"Directorio de ejecución: {os.getcwd()}")
    
    # Comprobar si estamos corriendo dentro del entorno virtual seguro
    if sys.prefix != sys.base_prefix:
        print("🔒 Entorno virtual (venv): ACTIVO")
    else:
        print("⚠️ Advertencia: El entorno virtual está INACTIVO")

if __name__ == "__main__":
    main()