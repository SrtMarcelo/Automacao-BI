import logging
import os
import time
from datetime import UTC, datetime, timedelta

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    generate_latest,
    multiprocess,
)
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from auth import listar_usuarios, verificar_credenciais
from database import conectar, inicializar_banco
from logging_config import configurar_logging
from observabilidade_prometheus import HTTP_LATENCY, HTTP_REQUESTS

load_dotenv()
configurar_logging()

logger = logging.getLogger(__name__)

app = FastAPI(title="Industrial SaaS API", version="1.1")

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=os.getenv("REDIS_URL", "memory://"),
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.middleware("http")
async def medir_requisicoes(request: Request, call_next):
    """Conta requisições e mede latência por rota, incluindo 401, 403 e 429."""
    inicio = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        rota = request.scope.get("route")
        caminho = rota.path if rota else "nao_mapeada"
        if caminho != "/metrics":
            HTTP_REQUESTS.labels(request.method, caminho, str(status)).inc()
            HTTP_LATENCY.labels(request.method, caminho).observe(
                time.perf_counter() - inicio
            )


ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")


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


def requer_perfil(*perfis_permitidos):
    """Dependency que restringe uma rota a perfis específicos."""

    def validador(usuario: dict = Depends(usuario_atual)) -> dict:
        if usuario["perfil"] not in perfis_permitidos:
            raise HTTPException(
                status_code=403,
                detail="Acesso negado: perfil insuficiente para esta operação.",
            )
        return usuario

    return validador


def consultar_dados_por_tenant(tenant_id: str):
    """Consulta restrita estritamente ao tenant informado."""
    inicializar_banco()
    with conectar() as conn:
        return conn.execute(
            "SELECT id, id_balanca, peso FROM pesagens WHERE tenant_id = ?",
            (tenant_id,),
        ).fetchall()


@app.post("/token")
@limiter.limit("5/minute")
def login(request: Request, form: OAuth2PasswordRequestForm = Depends()):
    """Troca usuário e senha por um token de acesso. Limitado a 5 tentativas/minuto por IP."""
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


@app.get("/usuarios")
def listar_usuarios_do_tenant(usuario: dict = Depends(requer_perfil("admin"))):
    """Lista os usuários do tenant. Restrito a administradores."""
    return {"usuarios": listar_usuarios(usuario["tenant_id"])}


@app.get("/metrics", include_in_schema=False)
def metricas():
    """Expõe as métricas no formato Prometheus (agregadas entre os workers)."""
    if os.getenv("PROMETHEUS_MULTIPROC_DIR"):
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)
        dados = generate_latest(registry)
    else:
        dados = generate_latest()
    return Response(dados, media_type=CONTENT_TYPE_LATEST)
