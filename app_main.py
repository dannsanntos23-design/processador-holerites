import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import webbrowser
import database
import pdf_logic
import email_logic
import pix_logic
from PIL import Image
import sys

def get_resource_path(relative_path):
    if getattr(sys, 'frozen', False):
        exe_dir = os.path.dirname(sys.executable)
        external_path = os.path.join(exe_dir, relative_path)
        if os.path.exists(external_path):
            return external_path
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class MainWindow(ctk.CTk):
    def __init__(self, user_info, on_logout):
        super().__init__()
        
        self.user_id, self.usuario, self.user_type = user_info
        self.on_logout = on_logout
        
        self.title("Sistema de RH - Aquino Lopes")
        self.geometry("1150x750")
        self.minsize(1050, 700)
        
        # Tema e Cores
        self.cor_primaria = "#0E2A40" 
        self.cor_secundaria = "#AB9F8F" 
        self.cor_hover = "#163E5C"
        self.cor_bg = "#F4F7F9"
        self.cor_card = "#FFFFFF"
        self.cor_texto = "#333333"
        self.cor_borda = "#E2E8F0"
        
        self.configure(fg_color=self.cor_bg)
        
        try:
            self.iconbitmap(get_resource_path("logo.ico"))
        except:
            pass
            
        self.setup_treeview_style()
        
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color=self.cor_primaria)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(7, weight=1)
        
        try:
            logo_path = get_resource_path("logo.png")
            self.logo_image = ctk.CTkImage(Image.open(logo_path), size=(140, 140))
            self.logo_label = ctk.CTkLabel(self.sidebar_frame, image=self.logo_image, text="")
            self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 10))
        except:
            self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="AQUINO LOPES", font=ctk.CTkFont(size=22, weight="bold"), text_color="#FFFFFF")
            self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 10))
            
        self.lbl_user = ctk.CTkLabel(self.sidebar_frame, text=f"Usuário: {self.usuario}\nNível: {self.user_type}", text_color="#E0E6ED", font=ctk.CTkFont(size=12))
        self.lbl_user.grid(row=1, column=0, padx=20, pady=(0, 30))
        
        self.botoes = {}
        btn_kwargs = {
            "fg_color": "transparent", "text_color": "#FFFFFF", "hover_color": self.cor_hover,
            "anchor": "w", "height": 45, "font": ctk.CTkFont(size=14, weight="bold")
        }
        
        self.btn_dashboard = ctk.CTkButton(self.sidebar_frame, text=" Dashboard", command=lambda: self.select_frame("dashboard"), **btn_kwargs)
        self.btn_dashboard.grid(row=2, column=0, padx=15, pady=5, sticky="ew")
        self.botoes["dashboard"] = self.btn_dashboard
        
        self.btn_holerites = ctk.CTkButton(self.sidebar_frame, text=" Separação de PDFs", command=lambda: self.select_frame("holerites"), **btn_kwargs)
        self.btn_holerites.grid(row=3, column=0, padx=15, pady=5, sticky="ew")
        self.botoes["holerites"] = self.btn_holerites
        
        self.btn_funcionarios = ctk.CTkButton(self.sidebar_frame, text=" Funcionários", command=lambda: self.select_frame("funcionarios"), **btn_kwargs)
        self.btn_funcionarios.grid(row=4, column=0, padx=15, pady=5, sticky="ew")
        self.botoes["funcionarios"] = self.btn_funcionarios
        
        self.btn_envio = ctk.CTkButton(self.sidebar_frame, text=" Envio de Holerites", command=lambda: self.select_frame("envio"), **btn_kwargs)
        self.btn_envio.grid(row=5, column=0, padx=15, pady=5, sticky="ew")
        self.botoes["envio"] = self.btn_envio
        
        self.btn_pix = ctk.CTkButton(self.sidebar_frame, text=" PIX em Lote", command=lambda: self.select_frame("pix"), **btn_kwargs)
        self.btn_pix.grid(row=6, column=0, padx=15, pady=5, sticky="ew")
        self.botoes["pix"] = self.btn_pix
        
        if self.user_type == "ADMIN":
            self.btn_usuarios = ctk.CTkButton(self.sidebar_frame, text=" Usuários do Sistema", command=lambda: self.select_frame("usuarios"), **btn_kwargs)
            self.btn_usuarios.grid(row=7, column=0, padx=15, pady=(5, 20), sticky="sw")
            self.botoes["usuarios"] = self.btn_usuarios
            
        self.btn_logout = ctk.CTkButton(self.sidebar_frame, text=" Sair", fg_color="transparent", text_color="#FF6B6B", hover_color="#8B0000", anchor="w", height=45, font=ctk.CTkFont(size=14, weight="bold"), command=self.logout)
        self.btn_logout.grid(row=8, column=0, padx=15, pady=20, sticky="ew")
        
        self.frames = {}
        self.frames["dashboard"] = FrameDashboard(self, self)
        self.frames["holerites"] = FrameSeparacao(self, self)
        self.frames["funcionarios"] = FrameFuncionarios(self, self)
        self.frames["envio"] = FrameEnvio(self, self)
        self.frames["pix"] = FramePix(self, self)
        if self.user_type == "ADMIN":
            self.frames["usuarios"] = FrameUsuarios(self, self)
            
        self.select_frame("dashboard")

    def setup_treeview_style(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#FFFFFF", foreground="#333333", rowheight=35,
                        fieldbackground="#FFFFFF", bordercolor="#E2E8F0", borderwidth=0, font=("Roboto", 11))
        style.map('Treeview', background=[('selected', self.cor_hover)], foreground=[('selected', '#FFFFFF')])
        style.configure("Treeview.Heading", background=self.cor_primaria, foreground="#FFFFFF",
                        relief="flat", padding=(5, 8), font=('Roboto', 11, 'bold'))
        style.map("Treeview.Heading", background=[('active', self.cor_hover)])

    def select_frame(self, name):
        for frame in self.frames.values():
            frame.grid_forget()
        for b_name, b_widget in self.botoes.items():
            b_widget.configure(fg_color="transparent", text_color="#FFFFFF")
        if name in self.botoes:
            self.botoes[name].configure(fg_color=self.cor_hover, text_color=self.cor_secundaria)
        self.frames[name].grid(row=0, column=1, sticky="nsew", padx=30, pady=30)
        if hasattr(self.frames[name], "refresh_data"):
            self.frames[name].refresh_data()
            
    def logout(self):
        self.destroy()
        self.on_logout()


# =========================================================
# CLASSES DOS FRAMES
# =========================================================

class FramePadrao(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)

class FrameDashboard(FramePadrao):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_rowconfigure(2, weight=1)
        
        lbl_titulo = ctk.CTkLabel(self, text="Dashboard Geral", font=ctk.CTkFont(size=26, weight="bold"), text_color=self.app.cor_primaria)
        lbl_titulo.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        # Cards de Resumo
        cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        cards_frame.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        cards_frame.grid_columnconfigure((0, 1, 2), weight=1)
        
        self.val_funcs = tk.StringVar(value="0")
        self.val_users = tk.StringVar(value="0")
        
        self.criar_card_resumo(cards_frame, "Funcionários Cadastrados", self.val_funcs, "#3B82F6", 0)
        self.criar_card_resumo(cards_frame, "Usuários do Sistema", self.val_users, "#10B981", 1)
        self.criar_card_resumo(cards_frame, "Status do Sistema", "Online", "#F59E0B", 2)
        
        # Área Principal com botão do WhatsApp
        main_card = ctk.CTkFrame(self, fg_color=self.app.cor_card, corner_radius=15, border_width=1, border_color=self.app.cor_borda)
        main_card.grid(row=2, column=0, sticky="nsew")
        main_card.pack_propagate(False)
        
        lbl_welcome = ctk.CTkLabel(main_card, text=f"Bem-vindo(a), {self.app.usuario}!", font=ctk.CTkFont(size=24, weight="bold"), text_color=self.app.cor_primaria)
        lbl_welcome.pack(pady=(60, 15))
        
        lbl_desc = ctk.CTkLabel(main_card, text="Utilize o menu lateral para acessar as funcionalidades do sistema.\nPara suporte técnico, clique no botão abaixo para chamar no WhatsApp.", font=ctk.CTkFont(size=15), text_color="#64748B", justify="center")
        lbl_desc.pack(pady=(0, 40))
        
        btn_zap = ctk.CTkButton(main_card, text="📲 Falar com o Suporte", font=ctk.CTkFont(size=16, weight="bold"), fg_color="#25D366", hover_color="#128C7E", text_color="#FFFFFF", height=50, width=280, command=self.chamar_zap)
        btn_zap.pack(pady=10)
        
        self.refresh_data()
        
    def criar_card_resumo(self, parent, titulo, variavel, cor, col):
        card = ctk.CTkFrame(parent, fg_color=self.app.cor_card, corner_radius=10, border_width=1, border_color=self.app.cor_borda)
        card.grid(row=0, column=col, sticky="ew", padx=10)
        
        ctk.CTkLabel(card, text=titulo, font=ctk.CTkFont(size=14), text_color="#64748B").pack(pady=(15, 5))
        if isinstance(variavel, str):
            ctk.CTkLabel(card, text=variavel, font=ctk.CTkFont(size=24, weight="bold"), text_color=cor).pack(pady=(0, 15))
        else:
            ctk.CTkLabel(card, textvariable=variavel, font=ctk.CTkFont(size=24, weight="bold"), text_color=cor).pack(pady=(0, 15))
            
    def chamar_zap(self):
        # Altere o número abaixo para o número do suporte desejado (ex: 5511999999999)
        webbrowser.open("https://wa.me/5511999999999")
        
    def refresh_data(self):
        try:
            funcs = database.get_all_funcionarios()
            self.val_funcs.set(str(len(funcs)))
            users = database.get_all_users()
            self.val_users.set(str(len(users)))
        except:
            pass

class FrameSeparacao(FramePadrao):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_rowconfigure(2, weight=1)
        
        lbl_titulo = ctk.CTkLabel(self, text="Processador de Holerites (Separação)", font=ctk.CTkFont(size=26, weight="bold"), text_color=self.app.cor_primaria)
        lbl_titulo.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        card = ctk.CTkFrame(self, fg_color=self.app.cor_card, corner_radius=15, border_width=1, border_color=self.app.cor_borda)
        card.grid(row=1, column=0, sticky="ew")
        
        default_dir = os.path.join(os.path.expanduser("~"), "Documents")
        self.pasta_raiz = tk.StringVar(value=default_dir)
        self.subpasta = tk.StringVar(value="1")
        self.tipo_arq = tk.StringVar(value="1")
        self.tipo_custom = tk.StringVar()
        self.mes_ano = tk.StringVar()
        self.arquivo_pdf = tk.StringVar()
        
        entry_kwargs = {"fg_color": "#F8FAFC", "border_color": self.app.cor_borda, "text_color": "#333333", "height": 35}
        label_kwargs = {"text_color": "#333333", "font": ctk.CTkFont(weight="bold")}
        
        # f1 oculto para o usuário não alterar o local padrão
        # f1 = ctk.CTkFrame(card, fg_color="transparent")
        # f1.pack(fill="x", padx=20, pady=(20, 0))
        # ctk.CTkLabel(f1, text="Pasta Raiz:", width=100, anchor="w", **label_kwargs).pack(side="left")
        # ctk.CTkEntry(f1, textvariable=self.pasta_raiz, **entry_kwargs).pack(side="left", fill="x", expand=True, padx=10)
        # ctk.CTkButton(f1, text="Procurar...", command=self.procurar_pasta, width=100, fg_color=self.app.cor_primaria, hover_color=self.app.cor_hover).pack(side="left")
        
        f2 = ctk.CTkFrame(card, fg_color="transparent")
        f2.pack(fill="x", padx=20, pady=(20, 10))
        
        ctk.CTkLabel(f2, text="Subpasta:", **label_kwargs).pack(side="left", padx=(0, 10))
        ctk.CTkRadioButton(f2, text="JULIANA", variable=self.subpasta, value="1", text_color="#333333", fg_color=self.app.cor_primaria).pack(side="left", padx=5)
        ctk.CTkRadioButton(f2, text="VLADIMIR", variable=self.subpasta, value="2", text_color="#333333", fg_color=self.app.cor_primaria).pack(side="left", padx=5)
        
        ctk.CTkLabel(f2, text="Tipo:", **label_kwargs).pack(side="left", padx=(30,10))
        ctk.CTkRadioButton(f2, text="HOLERITES", variable=self.tipo_arq, value="1", text_color="#333333", fg_color=self.app.cor_primaria).pack(side="left", padx=5)
        ctk.CTkRadioButton(f2, text="VALE", variable=self.tipo_arq, value="2", text_color="#333333", fg_color=self.app.cor_primaria).pack(side="left", padx=5)
        ctk.CTkRadioButton(f2, text="OUTROS", variable=self.tipo_arq, value="3", text_color="#333333", fg_color=self.app.cor_primaria).pack(side="left", padx=5)
        self.entry_custom = ctk.CTkEntry(f2, textvariable=self.tipo_custom, width=120, **entry_kwargs)
        self.entry_custom.pack(side="left", padx=10)
        
        f3 = ctk.CTkFrame(card, fg_color="transparent")
        f3.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(f3, text="Mês/Ano (ex: MAR_26):", width=150, anchor="w", **label_kwargs).pack(side="left")
        ctk.CTkEntry(f3, textvariable=self.mes_ano, width=120, **entry_kwargs).pack(side="left", padx=10)
        
        ctk.CTkLabel(f3, text="Arquivo PDF (A CONVERTER):", **label_kwargs).pack(side="left", padx=(30,10))
        ctk.CTkEntry(f3, textvariable=self.arquivo_pdf, **entry_kwargs).pack(side="left", fill="x", expand=True, padx=10)
        ctk.CTkButton(f3, text="Anexar PDF...", command=self.procurar_pdf, width=100, fg_color=self.app.cor_secundaria, hover_color="#998C7B", text_color="#FFFFFF").pack(side="left")
        
        self.btn_processar = ctk.CTkButton(card, text="🚀 Processar Documentos", font=ctk.CTkFont(size=14, weight="bold"), command=self.iniciar_processamento, height=45, fg_color=self.app.cor_primaria, hover_color=self.app.cor_hover)
        self.btn_processar.pack(pady=(20, 20))
        
        log_card = ctk.CTkFrame(self, fg_color=self.app.cor_card, corner_radius=15, border_width=1, border_color=self.app.cor_borda)
        log_card.grid(row=2, column=0, pady=(20, 0), sticky="nsew")
        log_card.pack_propagate(False)
        ctk.CTkLabel(log_card, text="Log de Execução", font=ctk.CTkFont(weight="bold"), text_color=self.app.cor_primaria).pack(anchor="w", padx=20, pady=(15, 5))
        self.text_log = ctk.CTkTextbox(log_card, state="disabled", fg_color="#F8FAFC", border_color=self.app.cor_borda, border_width=1, text_color="#333333")
        self.text_log.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def procurar_pasta(self):
        folder = filedialog.askdirectory(initialdir=self.pasta_raiz.get())
        if folder: self.pasta_raiz.set(folder)
    def procurar_pdf(self):
        arquivo = filedialog.askopenfilename(filetypes=[("Arquivos PDF", "*.pdf")])
        if arquivo: self.arquivo_pdf.set(arquivo)
    def log_msg(self, string, end="\n"):
        self.text_log.configure(state="normal")
        self.text_log.insert("end", string + (end if end == "\n" else ""))
        self.text_log.see("end")
        self.text_log.configure(state="disabled")

    def iniciar_processamento(self):
        pasta_raiz = self.pasta_raiz.get().strip()
        SUBPASTAS = {"1": ("COMPACTADOS JULIANA", "JULIANA"), "2": ("COMPACTADOS VLADIMIR", "VLADIMIR")}
        TIPOS = {"1": "HOLERITES", "2": "VALE", "3": "OUTROS"}
        TIPO_SAIDA = {"HOLERITES": "HOLERITE", "VALE": "VALE"}
        
        subpasta_nome, responsavel = SUBPASTAS.get(self.subpasta.get(), (None, None))
        tipo_arquivo = TIPOS[self.tipo_arq.get()]
        if tipo_arquivo == "OUTROS":
            custom = self.tipo_custom.get().strip().upper()
            if not custom:
                messagebox.showerror("Erro", "Especifique o tipo.")
                return
            tipo_label = tipo_saida_nome = custom
        else:
            tipo_label = tipo_arquivo
            tipo_saida_nome = TIPO_SAIDA[tipo_arquivo]
            
        mes_ano = self.mes_ano.get().strip().upper()
        if not mes_ano:
            messagebox.showerror("Erro", "Mês/Ano obrigatório.")
            return
            
        pdf_selecionado = self.arquivo_pdf.get().strip()
        if pdf_selecionado and os.path.isfile(pdf_selecionado):
            pdf = pdf_selecionado
            pasta_origem = os.path.dirname(pdf)
        else:
            pasta_origem = os.path.join(pasta_raiz, subpasta_nome)
            if not os.path.isdir(pasta_origem):
                messagebox.showerror("Erro", f"Pasta não encontrada:\n{pasta_origem}")
                return
            pdf = None
            for arq in os.listdir(pasta_origem):
                if arq.lower().endswith(".pdf") and mes_ano in arq.upper():
                    if tipo_arquivo == "OUTROS" or arq.upper().startswith(tipo_arquivo):
                        pdf = os.path.join(pasta_origem, arq)
                        break
            if not pdf:
                messagebox.showerror("Erro", "Nenhum PDF encontrado.")
                return

        self.btn_processar.configure(state="disabled")
        self.text_log.configure(state="normal")
        self.text_log.delete("1.0", "end")
        self.text_log.configure(state="disabled")
        
        threading.Thread(target=self.rodar_processo, args=(pdf, pasta_origem, pasta_raiz, tipo_label, tipo_saida_nome, mes_ano, responsavel), daemon=True).start()

    def rodar_processo(self, pdf, pasta_origem, pasta_raiz, tipo_label, tipo_saida_nome, mes_ano, responsavel):
        self.log_msg(f"✅ Encontrado: {os.path.basename(pdf)}")
        self.log_msg("🚀 Processando...\n")
        try:
            pdf_logic.processar_pdf(pdf, pasta_origem, pasta_raiz, tipo_label, tipo_saida_nome, mes_ano, responsavel, log_callback=self.log_msg)
        except Exception as e:
            self.log_msg(f"\n❌ Erro: {e}")
        finally:
            self.log_msg("\n✅ FINALIZADO")
            self.after(0, lambda: self.btn_processar.configure(state="normal"))

class FrameFuncionarios(FramePadrao):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_rowconfigure(2, weight=1)
        
        lbl_titulo = ctk.CTkLabel(self, text="Cadastro de Funcionários", font=ctk.CTkFont(size=26, weight="bold"), text_color=self.app.cor_primaria)
        lbl_titulo.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        card = ctk.CTkFrame(self, fg_color=self.app.cor_card, corner_radius=15, border_width=1, border_color=self.app.cor_borda)
        card.grid(row=1, column=0, sticky="ew")
        
        self.v_id = tk.StringVar()
        self.v_nome = tk.StringVar()
        self.v_email = tk.StringVar()
        self.v_cpf = tk.StringVar()
        self.v_banco = tk.StringVar()
        self.v_agencia = tk.StringVar()
        self.v_conta = tk.StringVar()
        self.v_pix = tk.StringVar()
        self.v_status = tk.StringVar(value="Ativo")
        
        entry_kwargs = {"fg_color": "#F8FAFC", "border_color": self.app.cor_borda, "text_color": "#333333", "height": 35}
        label_kwargs = {"text_color": "#333333", "font": ctk.CTkFont(weight="bold")}
        
        f_top = ctk.CTkFrame(card, fg_color="transparent")
        f_top.pack(fill="x", padx=20, pady=20)
        
        r = 0
        ctk.CTkLabel(f_top, text="Nome:", anchor="e", width=80, **label_kwargs).grid(row=r, column=0, padx=5, pady=10, sticky="e")
        ctk.CTkEntry(f_top, textvariable=self.v_nome, width=300, **entry_kwargs).grid(row=r, column=1, padx=5, pady=10, sticky="w")
        ctk.CTkLabel(f_top, text="E-mail:", anchor="e", width=80, **label_kwargs).grid(row=r, column=2, padx=5, pady=10, sticky="e")
        ctk.CTkEntry(f_top, textvariable=self.v_email, width=250, **entry_kwargs).grid(row=r, column=3, padx=5, pady=10, sticky="w")
        r += 1
        ctk.CTkLabel(f_top, text="CPF:", anchor="e", width=80, **label_kwargs).grid(row=r, column=0, padx=5, pady=10, sticky="e")
        ctk.CTkEntry(f_top, textvariable=self.v_cpf, width=150, **entry_kwargs).grid(row=r, column=1, padx=5, pady=10, sticky="w")
        ctk.CTkLabel(f_top, text="Banco:", anchor="e", width=80, **label_kwargs).grid(row=r, column=2, padx=5, pady=10, sticky="e")
        ctk.CTkEntry(f_top, textvariable=self.v_banco, width=150, **entry_kwargs).grid(row=r, column=3, padx=5, pady=10, sticky="w")
        r += 1
        ctk.CTkLabel(f_top, text="Agência:", anchor="e", width=80, **label_kwargs).grid(row=r, column=0, padx=5, pady=10, sticky="e")
        ctk.CTkEntry(f_top, textvariable=self.v_agencia, width=150, **entry_kwargs).grid(row=r, column=1, padx=5, pady=10, sticky="w")
        ctk.CTkLabel(f_top, text="Conta:", anchor="e", width=80, **label_kwargs).grid(row=r, column=2, padx=5, pady=10, sticky="e")
        ctk.CTkEntry(f_top, textvariable=self.v_conta, width=150, **entry_kwargs).grid(row=r, column=3, padx=5, pady=10, sticky="w")
        r += 1
        ctk.CTkLabel(f_top, text="Chave PIX:", anchor="e", width=80, **label_kwargs).grid(row=r, column=0, padx=5, pady=10, sticky="e")
        ctk.CTkEntry(f_top, textvariable=self.v_pix, width=300, **entry_kwargs).grid(row=r, column=1, padx=5, pady=10, sticky="w")
        ctk.CTkLabel(f_top, text="Status:", anchor="e", width=80, **label_kwargs).grid(row=r, column=2, padx=5, pady=10, sticky="e")
        ctk.CTkOptionMenu(f_top, variable=self.v_status, values=["Ativo", "Inativo"], fg_color=self.app.cor_primaria, button_color=self.app.cor_hover, text_color="#FFFFFF").grid(row=r, column=3, padx=5, pady=10, sticky="w")
        
        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        ctk.CTkButton(btn_frame, text="Salvar", command=self.salvar, fg_color=self.app.cor_primaria, hover_color=self.app.cor_hover, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Limpar", fg_color="#64748B", hover_color="#475569", command=self.limpar, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Excluir", fg_color="#EF4444", hover_color="#DC2626", command=self.excluir, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        
        table_card = ctk.CTkFrame(self, fg_color=self.app.cor_card, corner_radius=15, border_width=1, border_color=self.app.cor_borda)
        table_card.grid(row=2, column=0, pady=(20, 0), sticky="nsew")
        table_card.pack_propagate(False)
        
        columns = ("id", "nome", "email", "cpf", "banco", "status")
        self.tree = ttk.Treeview(table_card, columns=columns, show="headings")
        self.tree.heading("id", text="ID")
        self.tree.column("id", width=50, anchor="center")
        self.tree.heading("nome", text="Nome")
        self.tree.column("nome", width=250)
        self.tree.heading("email", text="E-mail")
        self.tree.column("email", width=200)
        self.tree.heading("cpf", text="CPF")
        self.tree.column("cpf", width=120, anchor="center")
        self.tree.heading("banco", text="Banco")
        self.tree.column("banco", width=100, anchor="center")
        self.tree.heading("status", text="Status")
        self.tree.column("status", width=80, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        self.tree.bind("<Double-1>", self.on_double_click)
        self.refresh_data()

    def refresh_data(self):
        for row in self.tree.get_children(): self.tree.delete(row)
        for f in database.get_all_funcionarios():
            self.tree.insert("", "end", values=(f[0], f[1], f[2], f[3], f[4], f[8]))

    def salvar(self):
        if not self.v_nome.get(): return messagebox.showerror("Erro", "Nome é obrigatório")
        if self.v_id.get(): database.update_funcionario(self.v_id.get(), self.v_nome.get(), self.v_email.get(), self.v_cpf.get(), self.v_banco.get(), self.v_agencia.get(), self.v_conta.get(), self.v_pix.get(), self.v_status.get())
        else: database.create_funcionario(self.v_nome.get(), self.v_email.get(), self.v_cpf.get(), self.v_banco.get(), self.v_agencia.get(), self.v_conta.get(), self.v_pix.get(), self.v_status.get())
        self.limpar(); self.refresh_data(); messagebox.showinfo("Sucesso", "Salvo com sucesso!")
    def limpar(self):
        self.v_id.set(""); self.v_nome.set(""); self.v_email.set(""); self.v_cpf.set(""); self.v_banco.set(""); self.v_agencia.set(""); self.v_conta.set(""); self.v_pix.set(""); self.v_status.set("Ativo")
    def excluir(self):
        if not self.v_id.get(): return
        if messagebox.askyesno("Confirmar", "Deseja excluir?"): database.delete_funcionario(self.v_id.get()); self.limpar(); self.refresh_data()
    def on_double_click(self, event):
        item = self.tree.selection()
        if not item: return
        f_id = self.tree.item(item[0], "values")[0]
        for f in database.get_all_funcionarios():
            if str(f[0]) == str(f_id):
                self.v_id.set(f[0]); self.v_nome.set(f[1]); self.v_email.set(f[2]); self.v_cpf.set(f[3]); self.v_banco.set(f[4]); self.v_agencia.set(f[5]); self.v_conta.set(f[6]); self.v_pix.set(f[7]); self.v_status.set(f[8])
                break

class FrameEnvio(FramePadrao):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_rowconfigure(2, weight=1)
        
        lbl_titulo = ctk.CTkLabel(self, text="Envio de Holerites por E-mail", font=ctk.CTkFont(size=26, weight="bold"), text_color=self.app.cor_primaria)
        lbl_titulo.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        card = ctk.CTkFrame(self, fg_color=self.app.cor_card, corner_radius=15, border_width=1, border_color=self.app.cor_borda)
        card.grid(row=1, column=0, sticky="ew")
        
        entry_kwargs = {"fg_color": "#F8FAFC", "border_color": self.app.cor_borda, "text_color": "#333333", "height": 35}
        label_kwargs = {"text_color": "#333333", "font": ctk.CTkFont(weight="bold")}
        
        top_frame = ctk.CTkFrame(card, fg_color="transparent")
        top_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(top_frame, text="E-mail RH (UOL):", **label_kwargs).pack(side="left", padx=5)
        self.v_email_rh = tk.StringVar(value="daniel.souza@aquinolopes.com.br")
        ctk.CTkEntry(top_frame, textvariable=self.v_email_rh, width=250, **entry_kwargs).pack(side="left", padx=10)
        
        ctk.CTkLabel(top_frame, text="Senha:", **label_kwargs).pack(side="left", padx=5)
        self.v_senha_rh = tk.StringVar(value="Mudar@2026")
        ctk.CTkEntry(top_frame, textvariable=self.v_senha_rh, show="*", width=150, **entry_kwargs).pack(side="left", padx=10)
        
        ctk.CTkButton(top_frame, text="Carregar PDFs Separados", command=self.carregar_pdfs, fg_color=self.app.cor_primaria, hover_color=self.app.cor_hover, font=ctk.CTkFont(weight="bold")).pack(side="right", padx=5)
        
        table_card = ctk.CTkFrame(self, fg_color=self.app.cor_card, corner_radius=15, border_width=1, border_color=self.app.cor_borda)
        table_card.grid(row=2, column=0, pady=(20, 0), sticky="nsew")
        table_card.pack_propagate(False)
        
        columns = ("nome", "email", "arquivo", "status")
        self.tree = ttk.Treeview(table_card, columns=columns, show="headings")
        self.tree.heading("nome", text="Nome do Funcionário")
        self.tree.column("nome", width=250)
        self.tree.heading("email", text="E-mail Destino")
        self.tree.column("email", width=200)
        self.tree.heading("arquivo", text="Arquivo Anexo")
        self.tree.column("arquivo", width=250)
        self.tree.heading("status", text="Status do Envio")
        self.tree.column("status", width=150, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        bot_frame = ctk.CTkFrame(self, fg_color="transparent")
        bot_frame.grid(row=3, column=0, pady=20, sticky="ew")
        ctk.CTkButton(bot_frame, text="Enviar Selecionado", command=self.enviar_selecionado, fg_color=self.app.cor_secundaria, hover_color="#998C7B", text_color="#FFFFFF", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10)
        ctk.CTkButton(bot_frame, text="Enviar Todos Pendentes", command=self.enviar_todos, fg_color=self.app.cor_primaria, hover_color=self.app.cor_hover, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10)
        
        self.lista_envio = []

    def carregar_pdfs(self):
        import re
        arquivos = filedialog.askopenfilenames(title="Selecione os PDFs separados", filetypes=[("Arquivos PDF", "*.pdf")])
        if not arquivos: return
        for item in self.tree.get_children(): self.tree.delete(item)
        self.lista_envio.clear()
        
        for arq in arquivos:
            nome_base = os.path.basename(arq)
            partes = nome_base.split(" - ")
            nome_arq = partes[1].strip() if len(partes) > 1 and partes[0].strip().isdigit() else partes[0].strip()
            
            # Limpar sufixos como ² ou (parte 1) para encontrar o usuário no DB
            nome_limpo = re.sub(r' \xb2| \(parte \d+\)', '', nome_arq).strip()
            func = database.find_funcionario_by_nome(nome_limpo)
            
            email_dest = func[2] if func and func[2] else ""
            
            mes_ano = ""
            match = re.search(r'\b([A-Z]{3}_\d{2})\b', nome_base)
            if match:
                mes_ano = match.group(1)
                
            status = "Sem E-mail"
            if email_dest:
                if func and mes_ano and database.check_envio_sucesso(func[0], mes_ano):
                    status = "Já Enviado"
                else:
                    status = "Pendente"
            
            item = {"nome": nome_arq, "email": email_dest, "arquivo": arq, "status": status, "tree_id": None, "func_id": func[0] if func else None, "mes_ano": mes_ano}
            self.lista_envio.append(item)
            item["tree_id"] = self.tree.insert("", "end", values=(item["nome"], item["email"], nome_base, item["status"]))

    def update_status(self, item, status):
        item["status"] = status
        self.tree.item(item["tree_id"], values=(item["nome"], item["email"], os.path.basename(item["arquivo"]), status))
        self.update()

    def enviar_email_thread(self, item):
        self.update_status(item, "Enviando...")
        assunto = "Seu Holerite - Aquino Lopes"
        corpo = f"Olá {item['nome']},\n\nSegue em anexo o seu demonstrativo de pagamento.\n\nAtenciosamente,\nRH - Aquino Lopes"
        sucesso, msg = email_logic.send_email(item["email"], assunto, corpo, item["arquivo"], self.v_email_rh.get(), self.v_senha_rh.get())
        if sucesso:
            self.update_status(item, "Enviado")
            if item["func_id"] and item["mes_ano"]:
                database.record_envio(item["func_id"], item["mes_ano"], os.path.basename(item["arquivo"]), "Sucesso")
        else:
            self.update_status(item, f"Erro: {msg}")

    def enviar_selecionado(self):
        selecionado = self.tree.selection()
        if not selecionado: return
        tid = selecionado[0]
        item = next((i for i in self.lista_envio if i["tree_id"] == tid), None)
        if item and item["email"]: threading.Thread(target=self.enviar_email_thread, args=(item,), daemon=True).start()

    def enviar_todos(self):
        pendentes = [i for i in self.lista_envio if i["status"] == "Pendente" and i["email"]]
        for item in pendentes: threading.Thread(target=self.enviar_email_thread, args=(item,), daemon=True).start()

class FramePix(FramePadrao):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_rowconfigure(2, weight=1)
        
        lbl_titulo = ctk.CTkLabel(self, text="Gerador de Pagamento PIX em Lote", font=ctk.CTkFont(size=26, weight="bold"), text_color=self.app.cor_primaria)
        lbl_titulo.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        card = ctk.CTkFrame(self, fg_color=self.app.cor_card, corner_radius=15, border_width=1, border_color=self.app.cor_borda)
        card.grid(row=1, column=0, sticky="ew")
        
        top_frame = ctk.CTkFrame(card, fg_color="transparent")
        top_frame.pack(fill="x", padx=20, pady=20)
        ctk.CTkLabel(top_frame, text="Atenção: Selecione os PDFs individuais já separados. O sistema irá extrair o salário líquido.", text_color="#64748B", font=ctk.CTkFont(weight="bold")).pack(side="left")
        ctk.CTkButton(top_frame, text="Gerar Planilha Excel", command=self.gerar_excel, fg_color="#10B981", hover_color="#059669", font=ctk.CTkFont(weight="bold")).pack(side="right", padx=5)
        ctk.CTkButton(top_frame, text="Carregar PDFs", command=self.carregar_pdfs, fg_color=self.app.cor_primaria, hover_color=self.app.cor_hover, font=ctk.CTkFont(weight="bold")).pack(side="right", padx=10)
        
        table_card = ctk.CTkFrame(self, fg_color=self.app.cor_card, corner_radius=15, border_width=1, border_color=self.app.cor_borda)
        table_card.grid(row=2, column=0, pady=(20, 0), sticky="nsew")
        table_card.pack_propagate(False)
        
        columns = ("nome", "valor", "cpf", "banco", "pix", "status")
        self.tree = ttk.Treeview(table_card, columns=columns, show="headings")
        self.tree.heading("nome", text="Nome")
        self.tree.column("nome", width=200)
        self.tree.heading("valor", text="Valor Líquido")
        self.tree.column("valor", width=120, anchor="center")
        self.tree.heading("cpf", text="CPF")
        self.tree.column("cpf", width=120, anchor="center")
        self.tree.heading("banco", text="Banco")
        self.tree.column("banco", width=100, anchor="center")
        self.tree.heading("pix", text="Chave PIX")
        self.tree.column("pix", width=180)
        self.tree.heading("status", text="Status DB")
        self.tree.column("status", width=120, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        self.dados_pix = []

    def carregar_pdfs(self):
        arquivos = filedialog.askopenfilenames(title="Selecione os PDFs", filetypes=[("Arquivos PDF", "*.pdf")])
        if not arquivos: return
        for item in self.tree.get_children(): self.tree.delete(item)
        self.dados_pix.clear()
        
        for arq in arquivos:
            nome_base = os.path.basename(arq)
            partes = nome_base.split(" - ")
            nome_arq = partes[1].strip() if len(partes) > 1 and partes[0].strip().isdigit() else partes[0].strip()
                
            texto = ""
            try:
                reader = pdf_logic.PdfReader(arq)
                texto, _ = pdf_logic.extrair_texto(reader, arq, 0)
            except: pass
            
            valor_liq = pdf_logic.extract_liquido(texto)
            func = database.find_funcionario_by_nome(nome_arq)
            
            if func:
                item = {"Nome": nome_arq, "Valor": valor_liq, "CPF": func[3], "Banco": func[4], "Agência": func[5], "Conta": func[6], "Chave PIX": func[7], "Status Cadastro": "OK"}
            else:
                item = {"Nome": nome_arq, "Valor": valor_liq, "CPF": "", "Banco": "", "Agência": "", "Conta": "", "Chave PIX": "", "Status Cadastro": "Não Encontrado"}
                
            self.dados_pix.append(item)
            self.tree.insert("", "end", values=(item["Nome"], item["Valor"], item["CPF"], item["Banco"], item["Chave PIX"], item["Status Cadastro"]))

    def gerar_excel(self):
        if not self.dados_pix: return messagebox.showinfo("Aviso", "Nenhum dado para gerar.")
        file = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")], title="Salvar Planilha PIX")
        if file:
            pix_logic.generate_pix_excel(self.dados_pix, file)
            messagebox.showinfo("Sucesso", "Planilha gerada com sucesso!")

class FrameUsuarios(FramePadrao):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_rowconfigure(2, weight=1)
        
        lbl_titulo = ctk.CTkLabel(self, text="Gerenciamento de Usuários", font=ctk.CTkFont(size=26, weight="bold"), text_color=self.app.cor_primaria)
        lbl_titulo.grid(row=0, column=0, pady=(0, 20), sticky="w")
        
        card = ctk.CTkFrame(self, fg_color=self.app.cor_card, corner_radius=15, border_width=1, border_color=self.app.cor_borda)
        card.grid(row=1, column=0, sticky="ew")
        
        self.v_user = tk.StringVar()
        self.v_pass = tk.StringVar()
        self.v_tipo = tk.StringVar(value="USER")
        
        entry_kwargs = {"fg_color": "#F8FAFC", "border_color": self.app.cor_borda, "text_color": "#333333", "height": 35}
        label_kwargs = {"text_color": "#333333", "font": ctk.CTkFont(weight="bold")}
        
        form_frame = ctk.CTkFrame(card, fg_color="transparent")
        form_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(form_frame, text="Usuário:", **label_kwargs).pack(side="left", padx=5)
        ctk.CTkEntry(form_frame, textvariable=self.v_user, width=180, **entry_kwargs).pack(side="left", padx=10)
        
        ctk.CTkLabel(form_frame, text="Senha:", **label_kwargs).pack(side="left", padx=(15, 5))
        ctk.CTkEntry(form_frame, textvariable=self.v_pass, show="*", width=150, **entry_kwargs).pack(side="left", padx=10)
        
        ctk.CTkLabel(form_frame, text="Tipo:", **label_kwargs).pack(side="left", padx=(15, 5))
        ctk.CTkOptionMenu(form_frame, variable=self.v_tipo, values=["ADMIN", "USER"], fg_color=self.app.cor_primaria, button_color=self.app.cor_hover, text_color="#FFFFFF").pack(side="left", padx=10)
        
        ctk.CTkButton(form_frame, text="Criar Usuário", command=self.criar, fg_color=self.app.cor_primaria, hover_color=self.app.cor_hover, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=20)
        ctk.CTkButton(form_frame, text="Excluir", fg_color="#EF4444", hover_color="#DC2626", command=self.excluir, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        
        table_card = ctk.CTkFrame(self, fg_color=self.app.cor_card, corner_radius=15, border_width=1, border_color=self.app.cor_borda)
        table_card.grid(row=2, column=0, pady=(20, 0), sticky="nsew")
        table_card.pack_propagate(False)
        
        self.tree = ttk.Treeview(table_card, columns=("id", "usuario", "tipo"), show="headings")
        self.tree.heading("id", text="ID")
        self.tree.column("id", width=80, anchor="center")
        self.tree.heading("usuario", text="Usuário")
        self.tree.column("usuario", width=250)
        self.tree.heading("tipo", text="Tipo Acesso")
        self.tree.column("tipo", width=150, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=20, pady=20)

    def refresh_data(self):
        for row in self.tree.get_children(): self.tree.delete(row)
        for u in database.get_all_users(): self.tree.insert("", "end", values=(u[0], u[1], u[2]))
    def criar(self):
        if database.create_user(self.v_user.get(), self.v_pass.get(), self.v_tipo.get()):
            messagebox.showinfo("Sucesso", "Usuário criado!"); self.v_user.set(""); self.v_pass.set(""); self.refresh_data()
        else: messagebox.showerror("Erro", "Nome de usuário já existe.")
    def excluir(self):
        sel = self.tree.selection()
        if not sel: return
        uid = self.tree.item(sel[0], "values")[0]
        if messagebox.askyesno("Confirmar", "Excluir usuário?"): database.delete_user(uid); self.refresh_data()
