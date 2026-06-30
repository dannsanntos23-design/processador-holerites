import openpyxl
import os

def generate_pix_excel(data_list, output_path):
    """
    data_list é uma lista de dicionários com:
    Nome, CPF, Valor, Banco, Agencia, Conta, Chave PIX, Status (se achou ou nao)
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pagamentos PIX"
    
    headers = ["Nome", "CPF", "Valor (Líquido)", "Banco", "Agência", "Conta", "Chave PIX", "Status Cadastro"]
    ws.append(headers)
    
    for row in data_list:
        ws.append([
            row.get("Nome", ""),
            row.get("CPF", ""),
            row.get("Valor", ""),
            row.get("Banco", ""),
            row.get("Agência", ""),
            row.get("Conta", ""),
            row.get("Chave PIX", ""),
            row.get("Status Cadastro", "")
        ])
        
    wb.save(output_path)
    return output_path
