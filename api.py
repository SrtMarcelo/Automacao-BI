import logging
import os
from datetime import UTC, datetime, timedelta

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt

from auth import verificar_credenciais
from database import conectar, inicializar_banco

load_dotenv()

logger = logging.getLogger(__name__)

app = FastAPI(title="Industrial SaaS API", version="1.1")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def _chave_secreta() -> str:
    """Lê a chave no momento do uso. Sem chave configurada, a API se recusa a operar."""
    chave = os.getenv("JWT_SECRET_KEY")
    if not chave:
        raise RuntimeError("JWT_SECRET_KEY não configurada no ambiente.")
    return chave


def criar_token(usuario: dict) -> str:
    """Gera um JWT assinado com identidade, tenant e perfil vindos do banco."""
    expira_em = datetime.now(UTC) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": usuario["usuario"],
        "tenant_id": usuario["tenant_id"],
        "perfil": usuario["perfil"],
        "exp": expira_em,
    }
    return jwt.encode(payload, _chave_secreta(), algorithm=ALGORITHM)


def usuario_atual(token: str = Depends(oauth2_scheme)) -> dict:
    """Valida o token e devolve o usuário autenticado."""
    erro = HTTPException(
        status_code=401,
        detail="Token inválido ou expirado.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, _chave_secreta(), algorithms=[ALGORITHM])
    except JWTError:
        raise erro from None

    tenant_id = payload.get("tenant_id")
    if not tenant_id:
        raise erro
    return {
        "usuario": payload.get("sub"),
        "tenant_id": tenant_id,
        "perfil": payload.get("perfil"),
    }


def consultar_dados_por_tenant(tenant_id: str):
    """Consulta restrita estritamente ao tenant informado."""
    inicializar_banco()
    with conectar() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, id_balanca, peso FROM pesagens WHERE tenant_id = ?",
            (tenant_id,),
        )
        resultados = cursor.fetchall()
        cursor.close()
        return resultados


@app.post("/token")
def login(form: OAuth2PasswordRequestForm = Depends()):
    """Troca usuário e senha por um token de acesso."""
    usuario = verificar_credenciais(form.username, form.password)
    if usuario is None:
        logger.warning("Falha de login para o usuário %r", form.username[:64])
        raise HTTPException(
            status_code=401,
            detail="Usuário ou senha inválidos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    logger.info(
        "Login bem-sucedido: %s (tenant %s)", usuario["usuario"], usuario["tenant_id"]
    )
    return {"access_token": criar_token(usuario), "token_type": "bearer"}


@app.get("/pesagens")
def listar_pesagens(usuario: dict = Depends(usuario_atual)):
    """Lista as pesagens do tenant que está dentro do token, nunca de outro."""
    tenant_id = usuario["tenant_id"]
    dados = consultar_dados_por_tenant(tenant_id)
    return {"tenant": tenant_id, "total_registros": len(dados), "dados": dados}