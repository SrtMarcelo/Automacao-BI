"""Autenticação de usuários da API: login com senha vinculado a um tenant."""

import bcrypt
from psycopg2 import errors

from database import conectar, inicializar_banco

PERFIS_VALIDOS = {"operador", "analista", "admin"}
TAMANHO_MIN_SENHA = 8
TAMANHO_MAX_SENHA_BYTES = 72  # limite do bcrypt

_HASH_DESCARTAVEL = bcrypt.hashpw(b"x" * 16, bcrypt.gensalt())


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
    inicializar_banco()
    try:
        with conectar() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO usuarios_api (usuario, tenant_id, perfil, senha_hash) "
                    "VALUES (%s, %s, %s, %s)",
                    (usuario, tenant_id, perfil, senha_hash),
                )
    except errors.UniqueViolation as exc:
        raise ValueError("Usuário já cadastrado.") from exc


def verificar_credenciais(usuario, senha):
    """Retorna os dados do usuário se as credenciais forem válidas, senão None."""
    usuario = (usuario or "").strip().lower()
    if not usuario or not senha:
        return None

    inicializar_banco()
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT usuario, tenant_id, perfil, senha_hash "
                "FROM usuarios_api WHERE usuario = %s",
                (usuario,),
            )
            row = cur.fetchone()

    if not row:
        # Gasta o mesmo tempo do caso "senha errada" (evita enumerar usuários)
        bcrypt.checkpw(
            senha.encode("utf-8")[:TAMANHO_MAX_SENHA_BYTES], _HASH_DESCARTAVEL
        )
        return None

    usr, tenant_id, perfil, senha_hash = row
    if isinstance(senha_hash, memoryview):  # psycopg2 devolve BYTEA assim
        senha_hash = bytes(senha_hash)

    try:
        senha_ok = bcrypt.checkpw(
            senha.encode("utf-8")[:TAMANHO_MAX_SENHA_BYTES], senha_hash
        )
    except (ValueError, TypeError):
        senha_ok = False

    if not senha_ok:
        return None
    return {"usuario": usr, "tenant_id": tenant_id, "perfil": perfil}


def listar_usuarios(tenant_id):
    """Lista usuário e perfil de um tenant. Nunca expõe o hash da senha."""
    inicializar_banco()
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT usuario, perfil FROM usuarios_api WHERE tenant_id = %s",
                (tenant_id,),
            )
            rows = cur.fetchall()
    return [{"usuario": usr, "perfil": perfil} for usr, perfil in rows]
