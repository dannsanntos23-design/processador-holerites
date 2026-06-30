import database
from app_login import LoginWindow
from app_main import MainWindow
import ctypes

def main():
    try:
        myappid = 'aquinolopes.sistemarh.1.0'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass

    # Inicializa banco de dados
    database.init_db()

    def show_main_window(user_info):
        # Abre a tela principal
        main_app = MainWindow(user_info, on_logout=show_login_window)
        main_app.mainloop()

    def show_login_window():
        login_app = LoginWindow(on_success=show_main_window)
        login_app.mainloop()

    # Começa pela tela de login
    show_login_window()

if __name__ == "__main__":
    main()
