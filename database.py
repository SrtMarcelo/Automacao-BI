import sqlite3

DB_PATH = "industrial_saas.db"


def conectar():
    # Ativa o modo WAL e o timeout para suportar os 100 usuários simultâneos no Locust
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


def inicializar_banco():
    with conectar():
        pass
def buscar_pesagens_por_tenant(tenant_id: str):
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM pesagens WHERE tenant_id = ?",
            (tenant_id,),
        )
        return cursor.fetchall()
