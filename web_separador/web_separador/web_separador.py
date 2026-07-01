import reflex as rx 
import asyncio 
import os 
import sys 
import shutil 
import threading 
import queue 
 
# Adiciona o diretório local e o pai ao sys.path para importar o pdf_logic 
current_dir = os.path.dirname(__file__)
parent_dir = os.path.abspath(os.path.join(current_dir, "..", "..")) 
sys.path.append(current_dir)
sys.path.append(parent_dir) 
import pdf_logic 
 
# Cores e Estilos baseados no app desktop 
COR_PRIMARIA = "#0E2A40" 
COR_SECUNDARIA = "#AB9F8F" 
COR_HOVER = "#163E5C" 
COR_BG = "#F4F7F9" 
COR_CARD = "#FFFFFF" 
COR_TEXTO = "#333333" 
COR_BORDA = "#E2E8F0" 
 
class State(rx.State): 
    # Controle de Login 
    logged_in: bool = False 
    login_user: str = "" 
    login_password: str = "" 
    login_error: str = "" 
    current_level: str = "" 
 
    def set_login_user(self, value: str): 
        self.login_user = value 
 
    def set_login_password(self, value: str): 
        self.login_password = value 
 
 
    def do_login(self): 
        users = { 
            "adm": {"senha": "mariajulia", "nivel": "ADMIN"}, 
            "rh": {"senha": "Aquino@2026", "nivel": "RH"} 
        } 
        user_lower = self.login_user.strip().lower() 
        if user_lower in users and users[user_lower]["senha"] == self.login_password: 
            self.logged_in = True 
            self.current_level = users[user_lower]["nivel"] 
            self.login_error = "" 
            return rx.clear_selected_files("upload_pdf")
        else: 
            self.login_error = "Usuário ou senha incorretos." 
            self.login_password = "" 
             
    def do_logout(self): 
        self.logged_in = False 
        self.login_user = "" 
        self.login_password = "" 
        self.current_level = "" 
        self.logs = [] 
        self.is_processing = False 
        return rx.clear_selected_files("upload_pdf")
 
    # Variáveis de Configuração da UI 
    subpasta: str = "JULIANA" 
    tipo_arq: str = "HOLERITES" 
    tipo_custom: str = "" 
    mes_ano: str = "" 
     
    logs: list[str] = [] 
    is_processing: bool = False 
     
    def on_subpasta_change(self, value: str): 
        self.subpasta = value 
 
    def on_tipo_arq_change(self, value: str): 
        self.tipo_arq = value 
         
    def set_tipo_custom(self, value: str): 
        self.tipo_custom = value 
 
    def set_mes_ano(self, value: str): 
        self.mes_ano = value 
 
    async def handle_upload(self, files: list[rx.UploadFile]): 
        if not files: 
            self.logs = ["⚠️ Nenhum arquivo selecionado."] 
            return 
             
        if not self.mes_ano.strip(): 
            self.logs = ["⚠️ O campo Mês/Ano é obrigatório (ex: MAR_26)."] 
            return 
             
        file = files[0] 
        upload_data = await file.read() 
         
        # Cria pasta uploads temporária 
        upload_dir = rx.get_upload_dir() 
        os.makedirs(upload_dir, exist_ok=True) 
         
        pdf_path = os.path.join(upload_dir, file.filename) 
         
        with open(pdf_path, "wb") as f: 
            f.write(upload_data) 
             
        self.logs = [f"✅ Arquivo {file.filename} carregado com sucesso."] 
        yield 
        yield type(self).process_pdf_bg(pdf_path) 
 
    async def process_pdf_bg(self, pdf_path: str): 
        self.is_processing = True 
        self.logs.append("🚀 Iniciando processamento...") 
        yield 
         
        subpasta_val = self.subpasta 
        tipo_arq_val = self.tipo_arq 
        tipo_custom_val = self.tipo_custom 
        mes_ano_val = self.mes_ano 
             
        SUBPASTAS = {"JULIANA": ("COMPACTADOS JULIANA", "JULIANA"), "VLADIMIR": ("COMPACTADOS VLADIMIR", "VLADIMIR")} 
        TIPOS = {"HOLERITES": "HOLERITES", "VALE": "VALE", "OUTROS": "OUTROS"} 
        TIPO_SAIDA = {"HOLERITES": "HOLERITE", "VALE": "VALE"} 
         
        _, responsavel = SUBPASTAS.get(subpasta_val, (None, "JULIANA")) 
        tipo_arquivo = TIPOS.get(tipo_arq_val, "HOLERITES") 
         
        if tipo_arquivo == "OUTROS": 
            custom = tipo_custom_val.strip().upper() 
            if not custom: 
                custom = "OUTROS" 
            tipo_label = tipo_saida_nome = custom 
        else: 
            tipo_label = tipo_arquivo 
            tipo_saida_nome = TIPO_SAIDA.get(tipo_arquivo, "DOCUMENTO") 
             
        pasta_origem = os.path.dirname(pdf_path) 
        pasta_raiz = pasta_origem 
         
        q = queue.Queue() 
        def log_cb(msg, end="\n"): 
            q.put(msg + (end if end == "\n" else "")) 
             
        resultado_pasta = [None] 
        err_msg = [None] 
         
        def run(): 
            try: 
                out = pdf_logic.processar_pdf( 
                    pdf_path, pasta_origem, pasta_raiz,  
                    tipo_label, tipo_saida_nome, mes_ano_val.strip().upper(), responsavel,  
                    log_callback=log_cb 
                ) 
                resultado_pasta[0] = out 
            except Exception as e: 
                err_msg[0] = str(e) 
            finally: 
                q.put("DONE") 
 
        t = threading.Thread(target=run) 
        t.start() 
         
        while True: 
            try: 
                msg = q.get_nowait() 
                if msg == "DONE": 
                    break 
                self.logs.append(msg) 
                yield 
            except queue.Empty: 
                await asyncio.sleep(0.1) 
                 
        self.is_processing = False 
        if err_msg[0]: 
            self.logs.append(f"\n❌ Erro: {err_msg[0]}") 
            yield 
        else: 
            self.logs.append("\n✅ FINALIZADO. Gerando ZIP para download...") 
            yield 
            nome_pasta = os.path.basename(resultado_pasta[0])
            zip_filename = f"{nome_pasta}.zip" 
            zip_path = os.path.join(rx.get_upload_dir(), zip_filename) 
             
            shutil.make_archive(zip_path.replace('.zip', ''), 'zip', resultado_pasta[0]) 
             
            self.logs.append("✅ Download pronto!") 
             
            with open(zip_path, "rb") as f: 
                zip_data = f.read() 
             
            yield rx.download(data=zip_data, filename=zip_filename) 
            yield rx.clear_selected_files("upload_pdf")
 
 
def radio_label(text: str): 
    return rx.text(text, font_weight="bold", color=COR_TEXTO) 
 
def main_app() -> rx.Component: 
    menu_item_style = { 
        "width": "100%", 
        "padding": "12px 20px", 
        "color": "white", 
        "font_weight": "bold", 
        "font_size": "14px", 
        "cursor": "not-allowed", 
        "opacity": "0.7" 
    } 
     
    active_menu_style = { 
        "width": "100%", 
        "padding": "12px 20px", 
        "bg": "#1F4565", 
        "color": "white", 
        "font_weight": "bold", 
        "font_size": "14px", 
        "border_radius": "8px", 
        "cursor": "default" 
    } 
 
    return rx.hstack( 
        # BARRA LATERAL (Sidebar idêntica ao Desktop) 
        rx.vstack( 
            rx.vstack( 
                rx.image(src="/logo.png", width="120px", height="auto", margin_bottom="4"), 
                rx.text(f"Usuário: {State.login_user}", color="#E0E6ED", font_size="12px", margin="0", padding="0", text_transform="uppercase"), 
                rx.text(f"Nível: {State.current_level}", color="#E0E6ED", font_size="12px", margin="0", padding="0"), 
                align_items="center", 
                padding_y="8", 
                width="100%", 
            ), 
            rx.vstack(
                rx.cond(State.current_level == "ADMIN", rx.text("Dashboard", style=menu_item_style)),
                rx.text("Separação de PDFs", style=active_menu_style),
                rx.cond(State.current_level == "ADMIN", rx.text("Funcionários", style=menu_item_style)),
                rx.cond(State.current_level == "ADMIN", rx.text("Envio de Holerites", style=menu_item_style)),
                rx.cond(State.current_level == "ADMIN", rx.text("PIX em Lote", style=menu_item_style)),
                rx.cond(State.current_level == "ADMIN", rx.text("Usuários do Sistema", style=menu_item_style)),
                width="100%",
                padding_x="4",
                spacing="2"
            ), 
            rx.spacer(), 
            rx.button( 
                rx.box("Sair", width="100%", text_align="left", padding_left="2"),
                bg="#8B0000",
                color="#FF8B8B",
                font_weight="bold",  
                font_size="15px",  
                padding_y="6",
                padding_x="4",
                width="90%",
                margin_x="auto",
                border_radius="6px",
                cursor="pointer",  
                _hover={"bg": "#A00000"},  
                on_click=State.do_logout 
            ), 
            rx.box(height="30px", width="100%"),
            bg=COR_PRIMARIA, 
            width="250px", 
            height="100vh", 
            align_items="start", 
            box_shadow="2px 0 5px rgba(0,0,0,0.1)", 
            z_index="10",
            padding_bottom="0"
        ), 
         
        # ÁREA PRINCIPAL 
        rx.box( 
            rx.vstack( 
                rx.heading("Processador de Holerites (Separação)", size="7", color=COR_PRIMARIA, margin_bottom="6", font_weight="bold"), 
                 
                # Card Superior (Formulário idêntico ao desktop) 
                rx.card( 
                    rx.vstack( 
                        # Linha 1 
                        rx.hstack( 
                            rx.text("Subpasta:", font_weight="bold", color=COR_TEXTO, margin_right="2"), 
                            rx.radio( 
                                items=["JULIANA", "VLADIMIR"], 
                                default_value="JULIANA", 
                                on_change=State.on_subpasta_change, 
                                direction="row", 
                                spacing="4", 
                                color_scheme="blue", 
                            ), 
                            rx.box(width="40px"), # Espaçador 
                            rx.text("Tipo:", font_weight="bold", color=COR_TEXTO, margin_right="2"), 
                            rx.radio( 
                                items=["HOLERITES", "VALE", "OUTROS"], 
                                default_value="HOLERITES", 
                                on_change=State.on_tipo_arq_change, 
                                direction="row", 
                                spacing="4", 
                                color_scheme="blue", 
                            ), 
                            rx.cond( 
                                State.tipo_arq == "OUTROS", 
                                rx.input( 
                                    placeholder="",  
                                    on_blur=State.set_tipo_custom,  
                                    width="100px", 
                                    height="30px", 
                                    bg="#F8FAFC", border_color=COR_BORDA 
                                ) 
                            ), 
                            align_items="center", 
                            width="100%", 
                            margin_bottom="4" 
                        ), 
                         
                        # Linha 2 
                        rx.hstack( 
                            rx.text("Mês/Ano (ex: MAR_26):", font_weight="bold", color=COR_TEXTO, margin_right="2"), 
                            rx.input( 
                                placeholder="jun_26",  
                                on_change=State.set_mes_ano,  
                                width="100px", 
                                height="30px", 
                                bg="#F8FAFC", border_color=COR_BORDA 
                            ), 
                            rx.box(width="20px"), # Espaçador 
                            rx.text("Arquivo PDF (A CONVERTER):", font_weight="bold", color=COR_TEXTO, margin_right="2"), 
                             
                            # Botão de anexo com feedback de arquivo selecionado
                            rx.upload( 
                                rx.hstack( 
                                    rx.cond(
                                        rx.selected_files("upload_pdf"),
                                        rx.hstack(
                                            rx.icon("file-text", color="#10B981", size=18),
                                            rx.foreach(
                                                rx.selected_files("upload_pdf"),
                                                lambda file: rx.text(file, color="#10B981", font_size="13px", font_weight="bold", max_width="220px", overflow="hidden", text_overflow="ellipsis", white_space="nowrap")
                                            ),
                                            align_items="center",
                                            spacing="2",
                                            padding_x="2"
                                        ),
                                        rx.text("Selecione ou arraste o PDF...", color="#64748B", font_size="13px", padding_x="2"), 
                                    ),
                                    rx.button("Anexar PDF...", bg=COR_SECUNDARIA, _hover={"bg": "#998C7B"}, color="white", height="30px", border_radius="4px"), 
                                    align_items="center", 
                                    justify="between", 
                                    width="100%", 
                                    height="36px", 
                                ), 
                                id="upload_pdf", 
                                accept={"application/pdf": [".pdf"]}, 
                                max_files=1, 
                                border=f"1px dashed {COR_BORDA}", 
                                bg="white", 
                                border_radius="4px", 
                                width="400px", 
                                padding="2px", 
                            ), 
                            align_items="center", 
                            width="100%", 
                            margin_bottom="6" 
                        ), 
                         
                        # Linha 3 (Botão centralizado) 
                        rx.center( 
                            rx.button( 
                                rx.icon("rocket", size=16), 
                                " Processar Documentos",  
                                bg=COR_PRIMARIA,  
                                _hover={"bg": COR_HOVER}, 
                                color="white", 
                                height="40px", 
                                padding_x="4", 
                                font_weight="bold", 
                                border_radius="6px", 
                                on_click=State.handle_upload(rx.upload_files(upload_id="upload_pdf")), 
                                loading=State.is_processing 
                            ), 
                            width="100%" 
                        ), 
                         
                        width="100%", 
                        align_items="start" 
                    ), 
                    width="100%", 
                    bg=COR_CARD, 
                    padding="6", 
                    border_radius="10px", 
                    border=f"1px solid {COR_BORDA}", 
                    margin_bottom="6" 
                ), 
                 
                # Card Inferior (Log) 
                rx.card( 
                    rx.vstack( 
                        rx.text("Log de Execução", font_weight="bold", color=COR_TEXTO, font_size="14px", padding_bottom="2"), 
                        rx.scroll_area( 
                            rx.vstack( 
                                rx.foreach( 
                                    State.logs, 
                                    lambda log: rx.text(log, font_family="monospace", font_size="12px", color=COR_TEXTO, margin="0", padding="0", white_space="pre-wrap") 
                                ), 
                                align_items="start", 
                                width="100%" 
                            ), 
                            type="always", 
                            scrollbars="vertical", 
                            style={"height": "100%", "width": "100%", "bg": "#F8FAFC", "padding": "4", "border": f"1px solid {COR_BORDA}", "border_radius": "4px"}, 
                            flex="1" 
                        ), 
                        width="100%", 
                        height="100%", 
                        align_items="stretch" 
                    ), 
                    width="100%", 
                    flex="1", 
                    display="flex", 
                    flex_direction="column", 
                    bg=COR_CARD, 
                    padding="6", 
                    border_radius="10px", 
                    border=f"1px solid {COR_BORDA}", 
                ), 
                 
                width="100%", 
                height="100%", 
                margin="0", 
                align_items="stretch" 
            ), 
            width="100%", 
            height="100vh", 
            overflow_y="hidden", 
            padding="40px", 
            bg=COR_BG 
        ), 
         
        width="100vw", 
        height="100vh", 
        spacing="0", 
        margin="0", 
        padding="0",
        overflow="hidden"
    ) 
 
def login_screen() -> rx.Component: 
    return rx.center( 
        rx.card( 
            rx.vstack( 
                rx.image(src="/logo.png", width="150px", margin_bottom="2"), 
                rx.heading("Acesso ao Sistema", size="6", color="#1F2937", font_weight="bold", padding_bottom="4"), 
                 
                rx.cond( 
                    State.login_error != "", 
                    rx.text(State.login_error, color="red", font_size="13px", font_weight="bold"), 
                ), 
                 
                rx.input( 
                    placeholder="Usuário",  
                    on_change=State.set_login_user,  
                    width="100%", 
                    height="45px", 
                    font_size="14px", 
                    bg="white",  
                    border_color=COR_BORDA, 
                    border_radius="8px", 
                    margin_bottom="4" 
                ), 
                 
                rx.input( 
                    placeholder="Senha",  
                    type="password",  
                    on_change=State.set_login_password,  
                    width="100%", 
                    height="45px", 
                    font_size="14px", 
                    bg="white",  
                    border_color=COR_BORDA, 
                    border_radius="8px", 
                    margin_bottom="6" 
                ), 
                 
                rx.button( 
                    "Entrar",  
                    bg=COR_PRIMARIA,  
                    _hover={"bg": COR_HOVER},  
                    color="white",  
                    width="100%",  
                    height="45px", 
                    font_size="16px", 
                    font_weight="bold", 
                    border_radius="8px", 
                    on_click=State.do_login 
                ), 
                 
                align_items="center", 
                width="100%", 
            ), 
            padding_x="30px", 
            padding_y="55px", 
            width="400px", 
            border_radius="16px", 
            border=f"1px solid {COR_BORDA}", 
            box_shadow="0 10px 15px -3px rgba(0, 0, 0, 0.1)", 
            bg="white" 
        ), 
        width="100vw", 
        height="100vh", 
        bg="#F0F4F8" 
    ) 
 
def index() -> rx.Component: 
    return rx.cond( 
        State.logged_in, 
        main_app(), 
        login_screen() 
    ) 
 
app = rx.App( 
    theme=rx.theme( 
        appearance="light", 
        has_background=True, 
        radius="large", 
        accent_color="blue", 
    ) 
) 
app.add_page(index, title="Separador de Holerites") 
