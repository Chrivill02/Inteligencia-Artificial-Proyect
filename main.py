from ui.app import DriverGuardApp

def main():
    """
    Punto de entrada principal para la aplicación AI Driver Guard.
    """
    try:
        app = DriverGuardApp()
        app.mainloop()
    except Exception as e:
        print(f"Error al iniciar la aplicación: {e}")

if __name__ == "__main__":
    main()
