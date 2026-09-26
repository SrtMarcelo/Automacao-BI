import os
import sqlite3
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

load_dotenv()

app = FastAPI(title="Industrial SaaS API", version="1.0")

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def criar_token(tenant_id: str) -> str:
    """Gera um token JWT assinado, contendo o tenant_id como claim."""
    expira_em = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {"tenant_id": tenant_id, "exp": expira_em}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verificar_token(token: str = Depends(oauth2_scheme)) -> str:
    """Decodifica e valida o token, retornando o tenant_id nele contido."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        tenant_id: str = payload.get("tenant_id")
        if tenant_id is None:
            raise HTTPException(
                status_code=401, detail="Token inválido: tenant_id ausente."
            )
        return tenant_id
    except JWTError:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado.")


def consultar_dados_por_tenant(tenant_id: str):
    """Consulta segura restrita estritamente ao tenant da empresa."""
    conn = sqlite3.connect("industrial_saas.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, id_balanca, peso FROM pesagens WHERE tenant_id = ?", (tenant_id,)
    )
    resultados = cursor.fetchall()
    conn.close()
    return resultados


@app.post("/token")
def login(tenant_id: str):
    """
    Endpoint temporário de emissão de token para testes.
    Em produção, isso deveria validar usuário/senha antes de emitir o token.
    """
    token = criar_token(tenant_id)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/pesagens")
def listar_pesagens(tenant_id: str = Depends(verificar_token)):
    """
    Endpoint protegido por JWT real. O tenant_id vem do token assinado,
    não pode ser forjado pelo cliente via header.
    """
    dados = consultar_dados_por_tenant(tenant_id)
    return {"tenant": tenant_id, "total_registros": len(dados), "dados": dados}