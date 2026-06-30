import sqlite3
import hashlib
import os

DB_PATH = "banco.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Criar tabela USUARIOS
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT UNIQUE NOT NULL,
            senha TEXT NOT NULL,
            tipo TEXT NOT NULL
        )
    ''')
    
    # Criar tabela FUNCIONARIOS
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS funcionarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT,
            cpf TEXT,
            banco TEXT,
            agencia TEXT,
            conta TEXT,
            chave_pix TEXT,
            status TEXT DEFAULT 'Ativo'
        )
    ''')
    
    # Criar tabela HISTORICO_ENVIOS
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS historico_envios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            funcionario_id INTEGER,
            mes_ano TEXT NOT NULL,
            arquivo_nome TEXT,
            data_envio TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status_envio TEXT,
            FOREIGN KEY (funcionario_id) REFERENCES funcionarios(id)
        )
    ''')
    
    # Inserir usuário admin padrão se não existir
    cursor.execute("SELECT id FROM usuarios WHERE usuario = 'admin'")
    if not cursor.fetchone():
        senha_hash = hash_password("admin")
        cursor.execute("INSERT INTO usuarios (usuario, senha, tipo) VALUES (?, ?, ?)", 
                       ("admin", senha_hash, "ADMIN"))
        
    conn.commit()
    conn.close()

# CRUD Usuários
def authenticate(usuario, senha):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, usuario, tipo FROM usuarios WHERE usuario = ? AND senha = ?", 
                   (usuario, hash_password(senha)))
    user = cursor.fetchone()
    conn.close()
    return user

def create_user(usuario, senha, tipo):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO usuarios (usuario, senha, tipo) VALUES (?, ?, ?)", 
                       (usuario, hash_password(senha), tipo))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_all_users():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, usuario, tipo FROM usuarios")
    users = cursor.fetchall()
    conn.close()
    return users

def delete_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM usuarios WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()

def change_password(user_id, nova_senha):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE usuarios SET senha = ? WHERE id = ?", (hash_password(nova_senha), user_id))
    conn.commit()
    conn.close()

# CRUD Funcionarios
def create_funcionario(nome, email, cpf, banco, agencia, conta, chave_pix, status):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO funcionarios (nome, email, cpf, banco, agencia, conta, chave_pix, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (nome, email, cpf, banco, agencia, conta, chave_pix, status))
    conn.commit()
    conn.close()

def update_funcionario(f_id, nome, email, cpf, banco, agencia, conta, chave_pix, status):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE funcionarios
        SET nome=?, email=?, cpf=?, banco=?, agencia=?, conta=?, chave_pix=?, status=?
        WHERE id=?
    ''', (nome, email, cpf, banco, agencia, conta, chave_pix, status, f_id))
    conn.commit()
    conn.close()

def delete_funcionario(f_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM funcionarios WHERE id = ?", (f_id,))
    conn.commit()
    conn.close()

def get_all_funcionarios():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, email, cpf, banco, agencia, conta, chave_pix, status FROM funcionarios")
    funcionarios = cursor.fetchall()
    conn.close()
    return funcionarios

def find_funcionario_by_nome(nome_parcial):
    conn = get_connection()
    cursor = conn.cursor()
    # Busca aproximada por nome
    cursor.execute("SELECT id, nome, email, cpf, banco, agencia, conta, chave_pix, status FROM funcionarios WHERE nome LIKE ?", ('%'+nome_parcial+'%',))
    func = cursor.fetchone()
    conn.close()
    return func

# CRUD Histórico Envios
def record_envio(funcionario_id, mes_ano, arquivo_nome, status_envio):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO historico_envios (funcionario_id, mes_ano, arquivo_nome, status_envio)
        VALUES (?, ?, ?, ?)
    ''', (funcionario_id, mes_ano, arquivo_nome, status_envio))
    conn.commit()
    conn.close()

def check_envio_sucesso(funcionario_id, mes_ano):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id FROM historico_envios 
        WHERE funcionario_id = ? AND mes_ano = ? AND status_envio = 'Sucesso'
    ''', (funcionario_id, mes_ano))
    registro = cursor.fetchone()
    conn.close()
    return registro is not None

if __name__ == "__main__":
    init_db()
    print("Banco de dados inicializado.")
