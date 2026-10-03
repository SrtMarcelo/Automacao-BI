import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.getenv("DB_PATH", "industrial_saas.db")
import os

DB_PATH = os.getenv("DB_PATH", "industrial_saas.db")


@contextmanager
def conectar():
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def inicializar_banco():
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pesagens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant_id TEXT NOT NULL,
                id_balanca TEXT NOT NULL,
                peso REAL NOT NULL
            )
            """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios_api (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT UNIQUE NOT NULL,
                senha_hash TEXT NOT NULL,
                tenant_id TEXT NOT NULL,
                perfil TEXT NOT NULL
            )
            """)


def inserir_pesagem(tenant_id: str, id_balanca: str, peso: float):
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO pesagens (tenant_id, id_balanca, peso) VALUES (?, ?, ?)",
            (tenant_id, id_balanca, peso),
        )
        return cursor.lastrowid


def buscar_pesagens_por_tenant(tenant_id: str):
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, id_balanca, peso FROM pesagens WHERE tenant_id = ?",
            (tenant_id,),
        )
        return cursor.fetchall()
