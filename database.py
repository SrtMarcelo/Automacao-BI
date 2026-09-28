import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.getenv("INDUSTRIAL_DB_PATH", "industrial_saas.db")


@contextmanager
def conectar():
    """Abre a conexão, faz commit/rollback e SEMPRE fecha, mesmo em caso de erro."""
    conn = sqlite3.connect(DB_PATH)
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
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pesagens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant_id TEXT NOT NULL,
                id_balanca INTEGER NOT NULL,
                peso REAL NOT NULL
            )
        """)


def inserir_pesagem(tenant_id, id_balanca, peso):
    with conectar() as conn:
        conn.execute(
            "INSERT INTO pesagens (tenant_id, id_balanca, peso) VALUES (?, ?, ?)",
            (tenant_id, id_balanca, peso),
        )


def buscar_pesagens_por_tenant(tenant_id):
    """Busca estritamente filtrada: a Empresa A nunca vê os dados da Empresa B."""
    with conectar() as conn:
        return conn.execute(
            "SELECT * FROM pesagens WHERE tenant_id = ?", (tenant_id,)
        ).fetchall()


if __name__ == "__main__":
    inicializar_banco()
    inserir_pesagem("empresa_a", id_balanca=101, peso=5000.0)
    inserir_pesagem("empresa_b", id_balanca=202, peso=7500.0)
    print("Dados da Empresa A:", buscar_pesagens_por_tenant("empresa_a"))
