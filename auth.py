"""Autenticação de usuários da API: login com senha vinculado a um tenant."""

import sqlite3

import bcrypt

from database import conectar

PERFIS_VALIDOS = {"operador", "analista", "admin"}
TAMANHO_MIN_SENHA = 8
TAMANHO_MAX_SENHA_BYTES = 72  # limite do bcrypt

_HASH_DESCARTAVEL = bcrypt.hashpw(b"x" * 16, bcrypt.gensalt())


def inicializar_usuarios():
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios_api (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT NOT NULL UNIQUE,
                tenant_id TEXT NOT NULL,
                perfil TEXT NOT NULL,
                senha_hash BLOB NOT NULL
            )
            """)
        cursor.close()


def _validar_senha(senha):
    if not senha or len(senha) < TAMANHO_MIN_SENHA:
        raise ValueError(f"A senha deve ter ao menos {TAMANHO_MIN_SENHA} caracteres.")
    if len(senha.encode("utf-8")) > TAMANHO_MAX_SENHA_BYTES:
        raise ValueError(f"A senha excede {TAMANHO_MAX_SENHA_BYTES} bytes.")


def criar_usuario(usuario, senha, tenant_id, perfil="operador"):
    usuario = (usuario or "").strip().lower()
    tenant_id = (tenant_id or "").strip()
    if not usuario or not tenant_id:
        raise ValueError("Usuário e tenant são obrigatórios.")
    if perfil not in PERFIS_VALIDOS:
        raise ValueError(f"Perfil inválido. Use um destes: {sorted(PERFIS_VALIDOS)}")
    _validar_senha(senha)

    senha_hash = bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt())
    inicializar_usuarios()
    try:
        with conectar() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO usuarios_api (usuario, tenant_id, perfil, senha_hash) "
                "VALUES (?, ?, ?, ?)",
                (usuario, tenant_id, perfil, senha_hash),
            )
            cursor.close()
    except sqlite3.IntegrityError as exc:
        raise ValueError("Usuário já cadastrado.") from exc


def verificar_credenciais(usuario, senha):
    """Retorna os dados do usuário se as credenciais forem válidas, senão None."""
    usuario = (usuario or "").strip().lower()

    if not usuario or not senha:
        return None

    inicializar_usuarios()

    # Executa a query e o fetch dentro do mesmo bloco gerenciado
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT usuario, tenant_id, perfil, senha_hash "
            "FROM usuarios_api WHERE usuario = ?",
            (usuario,),
        )
        row = cursor.fetchone()
        cursor.close()

    if not row:
        bcrypt.checkpw(
            (senha or "").encode("utf-8")[:TAMANHO_MAX_SENHA_BYTES],
            _HASH_DESCARTAVEL,
        )
        return None

    usr, tenant_id, perfil, senha_hash = row
    try:
        senha_ok = bcrypt.checkpw(
            (senha or "").encode("utf-8")[:TAMANHO_MAX_SENHA_BYTES], senha_hash
        )
    except (ValueError, TypeError):
        senha_ok = False

    if not senha_ok:
        return None

    return {"usuario": usr, "tenant_id": tenant_id, "perfil": perfil}


def listar_usuarios(tenant_id):
    """Lista usuário e perfil de todos os usuários de um tenant. Nunca expõe o hash da senha."""
    inicializar_usuarios()
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT usuario, perfil FROM usuarios_api WHERE tenant_id = ?",
            (tenant_id,),
        )
        rows = cursor.fetchall()
        cursor.close()
    return [{"usuario": usr, "perfil": perfil} for usr, perfil in rows]
