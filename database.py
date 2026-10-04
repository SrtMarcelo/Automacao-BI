import os
import threading
from contextlib import contextmanager

from psycopg2 import pool

_lock = threading.Lock()
_pool = None
_pool_pid = None
_schema_ok = False

_DDL = (
    """
    CREATE TABLE IF NOT EXISTS pesagens (
        id SERIAL PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        id_balanca TEXT NOT NULL,
        peso DOUBLE PRECISION NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios_api (
        id SERIAL PRIMARY KEY,
        usuario TEXT NOT NULL UNIQUE,
        tenant_id TEXT NOT NULL,
        perfil TEXT NOT NULL,
        senha_hash BYTEA NOT NULL
    )
    """,
)


def _get_pool():
    """Um pool por processo (cada worker do uvicorn cria o seu)."""
    global _pool, _pool_pid
    pid = os.getpid()
    with _lock:
        if _pool is None or _pool_pid != pid:
            url = os.getenv("APP_DB_URL")
            if not url:
                raise RuntimeError("APP_DB_URL não configurada no ambiente.")
            maximo = int(os.getenv("DB_POOL_MAX", "10"))
            _pool = pool.ThreadedConnectionPool(1, maximo, url)
            _pool_pid = pid
        return _pool


@contextmanager
def conectar():
    p = _get_pool()
    conn = p.getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        p.putconn(conn)


def inicializar_banco():
    """Cria as tabelas uma vez por processo; o advisory lock evita corrida entre workers."""
    global _schema_ok
    if _schema_ok:
        return
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(727001)")
            for ddl in _DDL:
                cur.execute(ddl)
    _schema_ok = True


def fechar_pool():
    global _pool, _schema_ok
    with _lock:
        if _pool is not None:
            _pool.closeall()
        _pool = None
        _schema_ok = False


def inserir_pesagem(tenant_id: str, id_balanca, peso: float):
    inicializar_banco()
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO pesagens (tenant_id, id_balanca, peso) "
                "VALUES (%s, %s, %s) RETURNING id",
                (tenant_id, str(id_balanca), peso),
            )
            return cur.fetchone()[0]


def buscar_pesagens_por_tenant(tenant_id: str):
    inicializar_banco()
    with conectar() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, id_balanca, peso FROM pesagens WHERE tenant_id = %s",
                (tenant_id,),
            )
            return cur.fetchall()
