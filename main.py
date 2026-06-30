"""
PROCESSADOR DE HOLERITES - v2
"""

import os
import re
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import pytesseract
from PyPDF2 import PdfReader, PdfWriter
import pypdfium2 as pdfium

# -------- TESSERACT --------
_USER_TESS = os.path.expanduser(
    r"~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"
)
_PROG_TESS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

if os.path.exists(_USER_TESS):
    pytesseract.pytesseract.tesseract_cmd = _USER_TESS
elif os.path.exists(_PROG_TESS):
    pytesseract.pytesseract.tesseract_cmd = _PROG_TESS

# -------- CONFIG --------
SUBPASTAS = {
    "1": ("COMPACTADOS JULIANA", "JULIANA"),
    "2": ("COMPACTADOS VLADIMIR", "VLADIMIR"),
}

TIPOS = {
    "1": "HOLERITES",
    "2": "VALE",
    "3": "OUTROS",
}

TIPO_SAIDA = {
    "HOLERITES": "HOLERITE",
    "VALE": "VALE",
}

PALAVRAS_CHAVE = [
    "RECIBO", "PAGAMENTO", "Salário", "SALARIO", "Total",
    "INSS", "FGTS", "Código", "CODIGO", "Nome", "MENSAL",
]


def texto_parece_valido(texto):
    if not texto or len(texto.strip()) < 50:
        return False
    return any(p in texto for p in PALAVRAS_CHAVE)


def extrair_texto_direto(reader, pagina):
    try:
        return reader.pages[pagina].extract_text() or ""
    except Exception:
        return ""


def extrair_texto_ocr(pdf_path, pagina):
    try:
        pdf = pdfium.PdfDocument(pdf_path)
        page = pdf[pagina]
        bitmap = page.render(scale=4)
        image = bitmap.to_pil()
        return pytesseract.image_to_string(image, lang="por")
    except Exception as e:
        print(f"  ❌ Falha OCR: {e}")
        return ""


def extrair_texto(reader, pdf_path, pagina):
    texto = extrair_texto_direto(reader, pagina)
    if texto_parece_valido(texto):
        return texto, "direto"
    texto = extrair_texto_ocr(pdf_path, pagina)
    return texto, "ocr"


_REGEX_CODIGO_NOME = re.compile(
    r'(\d{4,})\s+([A-ZÁÀÂÃÉÊÍÓÔÕÚÜÇ][A-ZÁÀÂÃÉÊÍÓÔÕÚÜÇ\s]{4,})'
)


def extrair_codigo_nome(texto):
    for linha in (l.strip() for l in texto.split("\n") if l.strip()):
        m = _REGEX_CODIGO_NOME.search(linha)
        if not m:
            continue
        codigo = m.group(1)
        nome = m.group(2).strip()
        nome = re.sub(r'\s+\d+\s*$', '', nome).strip()
        for stop in ("CBO", "EMPRESA", "LOCAL", "DEPTO", "SETOR", "SECAO", "FOLHA"):
            idx = nome.find(stop)
            if idx > 0:
                nome = nome[:idx].strip()
        if len(nome) >= 4:
            return codigo, nome
    return None, None


def extrair_cargo(texto, nome):
    if not nome:
        return ""
    linhas = [l.strip() for l in texto.split("\n") if l.strip()]
    for i, linha in enumerate(linhas):
        if nome in linha and i + 1 < len(linhas):
            proxima = linhas[i + 1]
            if re.search(r'\d{2,}', proxima):
                continue
            if len(proxima) > 3:
                return proxima.strip()
    return ""


def extrair_empresa(texto):
    up = texto.upper()
    if "JULIANA CORREIA DE AQUINO LOPES" in up:
        return "JULIANA CORREIA DE AQUINO LOPES ME"
    if "VLADIMIR LOPES" in up:
        return "VLADIMIR LOPES SOCIEDADE INDIVIDUAL DE"
    return None


def encontrar_pdf(pasta_origem, tipo_arquivo, mes_ano):
    if not os.path.isdir(pasta_origem):
        return None
    for arquivo in os.listdir(pasta_origem):
        if not arquivo.lower().endswith(".pdf"):
            continue
        nome_up = arquivo.upper()
        if mes_ano not in nome_up:
            continue
        if tipo_arquivo != "OUTROS" and not nome_up.startswith(tipo_arquivo):
            continue
        return os.path.join(pasta_origem, arquivo)
    return None


def normalizar_tipo_custom(texto):
    return " ".join(texto.strip().upper().split())


def sanitize_nome_arquivo(nome):
    return re.sub(r'[<>:"/\\|?*]', '_', nome)


def processar_pdf(pdf_path, pasta_origem, pasta_raiz, tipo_label,
                  tipo_saida_nome, mes_ano, responsavel):
    reader = PdfReader(pdf_path)
    total = len(reader.pages)
    print(f"\n📄 Total de páginas: {total}\n")

    paginas_info = []
    empresa_nome = None

    for i in range(total):
        print(f"🔍 Página {i + 1}/{total}...", end=" ", flush=True)
        texto, modo = extrair_texto(reader, pdf_path, i)

        if not texto.strip():
            print("⚠️  sem texto")
            paginas_info.append(None)
            continue

        codigo, nome = extrair_codigo_nome(texto)
        cargo = extrair_cargo(texto, nome) if nome else ""

        if not empresa_nome:
            empresa_nome = extrair_empresa(texto)

        if not codigo or not nome:
            print(f"⚠️  não identificado ({modo})")
            paginas_info.append(None)
            continue

        print(f"✓ {nome} ({modo})")
        paginas_info.append({"codigo": codigo, "nome": nome, "cargo": cargo})

    if not empresa_nome:
        empresa_nome = responsavel

    grupos = []
    grupo_atual = None

    for i, info in enumerate(paginas_info):
        if info is None:
            continue
        chave = (info["nome"], info["cargo"])
        if grupo_atual and (grupo_atual["nome"], grupo_atual["cargo"]) == chave:
            grupo_atual["paginas"].append(i)
        else:
            if grupo_atual:
                grupos.append(grupo_atual)
            grupo_atual = {
                "codigo": info["codigo"],
                "nome": info["nome"],
                "cargo": info["cargo"],
                "paginas": [i],
            }
    if grupo_atual:
        grupos.append(grupo_atual)

    documentos_dir = os.path.join(os.path.expanduser('~'), 'Documents')
    pasta_saida = os.path.join(
        documentos_dir,
        f"{tipo_label} - {mes_ano} - {empresa_nome}",
    )
    os.makedirs(pasta_saida, exist_ok=True)

    nomes_para_cargos = {}

    print(f"\n💾 Gerando arquivos em:\n   {pasta_saida}\n")

    for grupo in grupos:
        nome = grupo["nome"]
        cargo = grupo["cargo"]
        cargos_anteriores = nomes_para_cargos.setdefault(nome, [])

        if not cargos_anteriores:
            sufixo = ""
        elif cargo in cargos_anteriores:
            ocorrencia = cargos_anteriores.count(cargo) + 1
            sufixo = f" (parte {ocorrencia})"
        else:
            sufixo = " ²"

        cargos_anteriores.append(cargo)

        nome_arquivo = sanitize_nome_arquivo(
            f"{nome}{sufixo} - {tipo_saida_nome} {mes_ano}.pdf"
        )

        writer = PdfWriter()
        for p in grupo["paginas"]:
            writer.add_page(reader.pages[p])

        with open(os.path.join(pasta_saida, nome_arquivo), "wb") as f:
            writer.write(f)

        print(f"  ✓ {nome_arquivo}")

    print(f"\n✅ {len(grupos)} arquivo(s) gerado(s)")


class AppGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Processador de Holerites")
        self.root.geometry("650x550")
        
        # Configurar pasta raiz padrao
        default_dir = os.environ.get("HOLERITES_ROOT") or r"C:\Users\Aquino Lopes\Desktop\HOLERITES - CONVERSÃO"
        self.pasta_raiz = tk.StringVar(value=default_dir)
        self.subpasta = tk.StringVar(value="1")
        self.tipo_arq = tk.StringVar(value="1")
        self.tipo_custom = tk.StringVar()
        self.mes_ano = tk.StringVar()
        self.arquivo_pdf = tk.StringVar()
        
        self.setup_ui()
        self.redirect_stdout()
        
    def setup_ui(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Pasta Raiz
        frame_pasta = ttk.Frame(main_frame)
        frame_pasta.pack(fill=tk.X, pady=5)
        ttk.Label(frame_pasta, text="Pasta Raiz:").pack(side=tk.LEFT)
        ttk.Entry(frame_pasta, textvariable=self.pasta_raiz).pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        ttk.Button(frame_pasta, text="Procurar...", command=self.procurar_pasta).pack(side=tk.LEFT)
        
        # Subpasta
        frame_sub = ttk.LabelFrame(main_frame, text="Selecione a Subpasta", padding="5")
        frame_sub.pack(fill=tk.X, pady=5)
        for k, (p, r) in SUBPASTAS.items():
            ttk.Radiobutton(frame_sub, text=f"{p} ({r})", value=k, variable=self.subpasta).pack(side=tk.LEFT, padx=10)
            
        # Tipo
        frame_tipo = ttk.LabelFrame(main_frame, text="Selecione o Tipo", padding="5")
        frame_tipo.pack(fill=tk.X, pady=5)
        for k, v in TIPOS.items():
            ttk.Radiobutton(frame_tipo, text=v, value=k, variable=self.tipo_arq, command=self.on_tipo_change).pack(side=tk.LEFT, padx=10)
            
        self.entry_custom = ttk.Entry(frame_tipo, textvariable=self.tipo_custom, state=tk.DISABLED, width=15)
        self.entry_custom.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        
        # Mês/Ano
        frame_mes = ttk.Frame(main_frame)
        frame_mes.pack(fill=tk.X, pady=5)
        ttk.Label(frame_mes, text="Mês/Ano (ex: MAR_26):").pack(side=tk.LEFT)
        ttk.Entry(frame_mes, textvariable=self.mes_ano, width=15).pack(side=tk.LEFT, padx=5)
        
        # Arquivo PDF
        frame_pdf = ttk.Frame(main_frame)
        frame_pdf.pack(fill=tk.X, pady=5)
        ttk.Label(frame_pdf, text="Arquivo PDF").pack(side=tk.LEFT)
        ttk.Entry(frame_pdf, textvariable=self.arquivo_pdf).pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        ttk.Button(frame_pdf, text="Anexar PDF...", command=self.procurar_pdf).pack(side=tk.LEFT)
        
        # Botão
        self.btn_processar = ttk.Button(main_frame, text="🚀 Processar", command=self.iniciar_processamento)
        self.btn_processar.pack(pady=10)
        
        # Log
        frame_log = ttk.LabelFrame(main_frame, text="Log de Execução", padding="5")
        frame_log.pack(fill=tk.BOTH, expand=True, pady=5)
        self.text_log = tk.Text(frame_log, wrap=tk.WORD, state=tk.DISABLED)
        self.text_log.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        
        scrollbar = ttk.Scrollbar(frame_log, command=self.text_log.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_log.config(yscrollcommand=scrollbar.set)
        
    def procurar_pasta(self):
        folder = filedialog.askdirectory(initialdir=self.pasta_raiz.get())
        if folder:
            self.pasta_raiz.set(folder)
            
    def procurar_pdf(self):
        arquivo = filedialog.askopenfilename(filetypes=[("Arquivos PDF", "*.pdf")])
        if arquivo:
            self.arquivo_pdf.set(arquivo)
            
    def on_tipo_change(self):
        if TIPOS.get(self.tipo_arq.get()) == "OUTROS":
            self.entry_custom.config(state=tk.NORMAL)
        else:
            self.entry_custom.config(state=tk.DISABLED)
            
    def redirect_stdout(self):
        class StdoutRedirector:
            def __init__(self, text_widget):
                self.text_widget = text_widget
            def write(self, string):
                self.text_widget.config(state=tk.NORMAL)
                self.text_widget.insert(tk.END, string)
                self.text_widget.see(tk.END)
                self.text_widget.config(state=tk.DISABLED)
            def flush(self):
                pass
        sys.stdout = StdoutRedirector(self.text_log)
        sys.stderr = sys.stdout

    def iniciar_processamento(self):
        pasta_raiz = self.pasta_raiz.get().strip()
        subpasta_nome, responsavel = SUBPASTAS.get(self.subpasta.get(), (None, None))
        
        if not subpasta_nome:
            messagebox.showerror("Erro", "Selecione a subpasta.")
            return
            
        tipo_arquivo = TIPOS[self.tipo_arq.get()]
        if tipo_arquivo == "OUTROS":
            custom = normalizar_tipo_custom(self.tipo_custom.get())
            if not custom:
                messagebox.showerror("Erro", "Para 'OUTROS', você deve especificar o tipo (ex: FERIAS, DECIMO TERCEIRO).")
                return
            tipo_label = custom
            tipo_saida_nome = custom
        else:
            tipo_label = tipo_arquivo
            tipo_saida_nome = TIPO_SAIDA[tipo_arquivo]
            
        mes_ano = self.mes_ano.get().strip().upper()
        if not mes_ano:
            messagebox.showerror("Erro", "O campo Mês/Ano é obrigatório.")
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
                
            pdf = encontrar_pdf(pasta_origem, tipo_arquivo, mes_ano)
            if not pdf:
                messagebox.showerror("Erro", f"Nenhum PDF encontrado em:\n{pasta_origem}\n\nO nome do arquivo precisa conter '{mes_ano}' e começar com '{tipo_arquivo}' se não for do tipo OUTROS.\nOu anexe o arquivo PDF manualmente.")
                return
            
        self.btn_processar.config(state=tk.DISABLED)
        self.text_log.config(state=tk.NORMAL)
        self.text_log.delete("1.0", tk.END)
        self.text_log.config(state=tk.DISABLED)
        
        threading.Thread(
            target=self.rodar_processo, 
            args=(pdf, pasta_origem, pasta_raiz, tipo_label, tipo_saida_nome, mes_ano, responsavel), 
            daemon=True
        ).start()
        
    def rodar_processo(self, pdf, pasta_origem, pasta_raiz, tipo_label, tipo_saida_nome, mes_ano, responsavel):
        print(f"✅ Encontrado: {os.path.basename(pdf)}")
        print("\n🚀 Processando...\n")
        try:
            processar_pdf(pdf, pasta_origem, pasta_raiz, tipo_label, tipo_saida_nome, mes_ano, responsavel)
        except Exception as e:
            print(f"\n❌ Erro: {e}")
        finally:
            print("\n✅ FINALIZADO\n")
            self.root.after(0, lambda: self.btn_processar.config(state=tk.NORMAL))

def main():
    root = tk.Tk()
    app = AppGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
