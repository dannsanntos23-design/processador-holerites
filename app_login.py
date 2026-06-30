import customtkinter as ctk
from PIL import Image
import database
import sys
import os

def get_resource_path(relative_path):
    # Try looking in the directory of the executable first
    if getattr(sys, 'frozen', False):
        exe_dir = os.path.dirname(sys.executable)
        external_path = os.path.join(exe_dir, relative_path)
        if os.path.exists(external_path):
            return external_path
            
    # Then try PyInstaller temp folder or current dir
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class LoginWindow(ctk.CTk):
    def __init__(self, on_success):
        super().__init__()
        
        self.on_success = on_success
        self.title("Login - Aquino Lopes RH")
        self.geometry("500x600")
        self.resizable(False, False)
        
        # Tema de cores da empresa (Baseado no Logo)
        self.cor_primaria = "#0E2A40" # Azul Marinho
        self.cor_secundaria = "#AB9F8F" # Dourado/Bege
        self.cor_hover = "#163E5C"
        self.cor_bg = "#F4F7F9" # Fundo Cinza/Azul muito claro
        
        # Configurar fundo da janela principal
        self.configure(fg_color=self.cor_bg)
        
        try:
            self.iconbitmap(get_resource_path("logo.ico"))
        except:
            pass
        
        # Centralizar na tela
        self.eval('tk::PlaceWindow . center')
        
        # Container Central (O "Cartão")
        self.card = ctk.CTkFrame(self, width=400, height=500, fg_color="#FFFFFF", 
                                 corner_radius=15, border_width=1, border_color="#E2E8F0")
        self.card.place(relx=0.5, rely=0.5, anchor="center")
        self.card.pack_propagate(False) # Forçar tamanho fixo
        
        # Logo
        try:
            logo_path = get_resource_path("logo.png")
            self.logo_image = ctk.CTkImage(Image.open(logo_path), size=(150, 150))
            self.logo_label = ctk.CTkLabel(self.card, image=self.logo_image, text="")
            self.logo_label.pack(pady=(40, 10))
        except Exception:
            self.logo_label = ctk.CTkLabel(self.card, text="AQUINO LOPES", 
                                           font=ctk.CTkFont(size=26, weight="bold"), 
                                           text_color=self.cor_primaria)
            self.logo_label.pack(pady=(60, 20))
            
        # Título
        self.lbl_title = ctk.CTkLabel(self.card, text="Acesso ao Sistema", 
                                      font=ctk.CTkFont(size=16, weight="bold"), 
                                      text_color="#333333")
        self.lbl_title.pack(pady=(0, 20))
        
        # Campos
        self.entry_user = ctk.CTkEntry(self.card, placeholder_text="Usuário", width=280, height=45, 
                                       font=ctk.CTkFont(size=14), fg_color="#F8FAFC", border_color="#E2E8F0")
        self.entry_user.pack(pady=(10, 10))
        
        self.entry_pass = ctk.CTkEntry(self.card, placeholder_text="Senha", show="*", width=280, height=45, 
                                       font=ctk.CTkFont(size=14), fg_color="#F8FAFC", border_color="#E2E8F0")
        self.entry_pass.pack(pady=(10, 20))
        
        # Botão
        self.btn_login = ctk.CTkButton(self.card, text="Entrar", width=280, height=45, 
                                       font=ctk.CTkFont(size=15, weight="bold"), 
                                       fg_color=self.cor_primaria, hover_color=self.cor_hover, 
                                       text_color="#FFFFFF", command=self.do_login)
        self.btn_login.pack(pady=(10, 5))
        
        self.lbl_error = ctk.CTkLabel(self.card, text="", text_color="#E53E3E", font=ctk.CTkFont(size=12))
        self.lbl_error.pack(pady=(5, 0))
        
        # Bind enter key
        self.bind('<Return>', lambda event: self.do_login())
        
    def do_login(self):
        user = self.entry_user.get().strip()
        senha = self.entry_pass.get().strip()
        
        if not user or not senha:
            self.lbl_error.configure(text="Preencha todos os campos")
            return
            
        logged_user = database.authenticate(user, senha)
        if logged_user:
            self.destroy()
            self.on_success(logged_user) # logged_user = (id, usuario, tipo)
        else:
            self.lbl_error.configure(text="Usuário ou senha inválidos")

if __name__ == "__main__":
    database.init_db()
    app = LoginWindow(lambda u: print("Logado:", u))
    app.mainloop()
