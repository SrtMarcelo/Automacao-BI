import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.getenv("INDUSTRIAL_DB_PATH", "industrial_saas.db")

@contextmanager
def conectar():
    """Abre a conexão, faz commit/rollback e SEMPRE fecha, mesmo em caso de erro."""
    # MUDANÇA ARQUITETURAL: check_same_thread=False e timeout=15.0
    # Isso impede o erro 'database is locked' quando FastAPI e Celery baterem juntos (padrão SAP).
    conn = sqlite3.connect(DB_PATH, timeout=15.0, check_same_thread=False)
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
        cursor = conn.cursor()  # MUDANÇA: Uso explícito de cursor elimina o ResourceWarning
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pesagens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tenant_id TEXT NOT NULL,
                id_balanca INTEGER NOT NULL,
                peso REAL NOT NULL
            )
        """)
        cursor.close()

def inserir_pesagem(tenant_id, id_balanca, peso):
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO pesagens (tenant_id, id_balanca, peso) VALUES (?, ?, ?)",
            (tenant_id, id_balanca, peso),
        )
        cursor.close()

def buscar_pesagens_por_tenant(tenant_id):
    """Busca estritamente filtrada: a Empresa A nunca vê os dados da Empresa B."""
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM pesagens WHERE tenant_id = ?", (tenant_id,)
        )
        resultados = cursor.fetchall()
        cursor.close()  # Fechamento cirúrgico para memória impecável
        return resultados

if __name__ == "__main__":
    inicializar_banco()
    inserir_pesagem("empresa_a", id_balanca=101, peso=5000.0)
    inserir_pesagem("empresa_b", id_balanca=202, peso=7500.0)
    print("Dados da Empresa A:", buscar_pesagens_por_tenant("empresa_a"))