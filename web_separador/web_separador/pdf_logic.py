import os
import re
import pytesseract
from PyPDF2 import PdfReader, PdfWriter
import pypdfium2 as pdfium

_USER_TESS = os.path.expanduser(r"~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe")
_PROG_TESS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

if os.path.exists(_USER_TESS):
    pytesseract.pytesseract.tesseract_cmd = _USER_TESS
elif os.path.exists(_PROG_TESS):
    pytesseract.pytesseract.tesseract_cmd = _PROG_TESS

PALAVRAS_CHAVE = ["RECIBO", "PAGAMENTO", "Salário", "SALARIO", "Total", "INSS", "FGTS", "Código", "CODIGO", "Nome", "MENSAL"]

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
        return ""

def extrair_texto(reader, pdf_path, pagina):
    texto = extrair_texto_direto(reader, pagina)
    if texto_parece_valido(texto):
        return texto, "direto"
    texto = extrair_texto_ocr(pdf_path, pagina)
    return texto, "ocr"

_REGEX_CODIGO_NOME = re.compile(r'(\d+)\s+([A-ZÁÀÂÃÉÊÍÓÔÕÚÜÇ][A-ZÁÀÂÃÉÊÍÓÔÕÚÜÇ\s]{4,})')

def extrair_codigo_nome(texto):
    linhas = [l.strip() for l in texto.split("\n") if l.strip()]
    
    # 1. Padrão de linhas consecutivas (ex: Maju/Aquino Lopes layout)
    for i, linha in enumerate(linhas):
        if any(w in linha for w in ("Código", "CODIGO", "Codigo")):
            m_cod = re.search(r'^(\d+)\s*(?:C[ÓO]D)', linha, re.IGNORECASE)
            if m_cod:
                codigo = m_cod.group(1)
                if i + 1 < len(linhas):
                    prox_linha = linhas[i + 1]
                    
                    # Caso A: A linha do nome contém "Nome do Funcionário"
                    m_nome = re.search(r'Nome\s+do\s+Funcion[áa]rio', prox_linha, re.IGNORECASE)
                    if m_nome:
                        idx = m_nome.start()
                        nome = prox_linha[:idx].strip()
                        nome = re.sub(r'[^A-ZÁÀÂÃÉÊÍÓÔÕÚÜÇ\s]', '', nome).strip()
                        if len(nome) >= 4:
                            return codigo, nome
                            
                    # Caso B: A linha do nome é puramente o nome em maiúsculas (com pelo menos 4 caracteres)
                    nome_limpo = re.sub(r'[^A-ZÁÀÂÃÉÊÍÓÔÕÚÜÇ\s]', '', prox_linha).strip()
                    if len(nome_limpo) >= 4 and len(nome_limpo) == len(prox_linha.strip()):
                        return codigo, nome_limpo

    # 2. Padrão na mesma linha (Fallback)
    for linha in linhas:
        # Ignorar linhas de admissão/datas para evitar confundir o ano com o código do funcionário
        if any(w in linha.upper() for w in ("ADMISSÃO", "ADMISSAO", "DATA", "CNPJ", "CPF", "NASCIMENTO")):
            continue
            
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

def sanitize_nome_arquivo(nome):
    return re.sub(r'[<>:"/\\|?*]', '_', nome)

def processar_pdf(pdf_path, pasta_origem, pasta_raiz, tipo_label, tipo_saida_nome, mes_ano, responsavel, log_callback=print):
    reader = PdfReader(pdf_path)
    total = len(reader.pages)
    log_callback(f"\n📄 Total de páginas: {total}\n")

    paginas_info = []
    empresa_nome = None

    for i in range(total):
        log_callback(f"🔍 Página {i + 1}/{total}...", end=" ")
        texto, modo = extrair_texto(reader, pdf_path, i)

        if not texto.strip():
            log_callback("⚠️ sem texto\n")
            paginas_info.append(None)
            continue

        codigo, nome = extrair_codigo_nome(texto)
        cargo = extrair_cargo(texto, nome) if nome else ""

        if not empresa_nome:
            empresa_nome = extrair_empresa(texto)

        if not codigo or not nome:
            log_callback(f"⚠️ não identificado ({modo})\n")
            paginas_info.append(None)
            continue

        log_callback(f"✓ {nome} ({modo})\n")
        paginas_info.append({"codigo": codigo, "nome": nome, "cargo": cargo, "texto": texto})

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

    import shutil
    
    subpasta_nome = "Juliana" if responsavel == "JULIANA" else "Vladimir"
    documentos_dir = os.path.join(os.path.expanduser('~'), 'Documents', subpasta_nome)
    pasta_saida = os.path.join(documentos_dir, f"{tipo_label} - {mes_ano} - {empresa_nome}")
    os.makedirs(pasta_saida, exist_ok=True)
    
    # Removido a cópia do PDF original conforme solicitado pelo usuário.

    nomes_para_cargos = {}

    log_callback(f"\n💾 Gerando arquivos em:\n   {pasta_saida}\n")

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
        if tipo_label == "VALE":
            prefixo = "RECIBO_VALE"
        else:
            prefixo = tipo_label
            
        nome_arquivo = sanitize_nome_arquivo(f"{prefixo} - {nome}{sufixo} - {mes_ano}.pdf")

        writer = PdfWriter()
        for p in grupo["paginas"]:
            writer.add_page(reader.pages[p])

        with open(os.path.join(pasta_saida, nome_arquivo), "wb") as f:
            writer.write(f)

        log_callback(f"  ✓ {nome_arquivo}\n")

    log_callback(f"\n✅ {len(grupos)} arquivo(s) gerado(s)\n")
    return pasta_saida

def extract_liquido(texto):
    # Procura "Total Liquido --> 1.413,99" ou variações
    m = re.search(r'Total Liquido\s*[-=]*>\s*([\d\.,]+)', texto, re.IGNORECASE)
    if m:
        return m.group(1)
    
    # Busca alternativa se a primeira falhar
    m2 = re.search(r'Liquido a Receber[\s:]*([\d\.,]+)', texto, re.IGNORECASE)
    if m2:
        return m2.group(1)
        
    return "0,00"
