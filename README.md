# Sistema de BI e Automação de Relatórios

Pipeline de dados e API corporativa para ambiente industrial (simulação de integração com SAP), 
construído seguindo boas práticas de engenharia de software: segurança testada, observabilidade 
e infraestrutura containerizada.

## Destaques e Métricas

- **Segurança testada**: autenticação JWT validada contra 9 cenários de ataque (token adulterado, 
  expirado, chave errada), rate limiting contra força bruta, e autorização por perfil (admin/operador/analista).
- **Teste de Carga Real (Grafana K6)**: 500 usuários virtuais simultâneos, mais de 40 mil requisições, 
  0% de falha.
- **Cobertura de Testes de 87%**, incluindo os módulos críticos de autenticação e banco de dados.
- **CI/CD Robusto**: GitHub Actions com linting (Ruff, Black), varredura de segredos (detect-secrets) 
  e suíte de testes completa a cada commit.
- **Infraestrutura containerizada**: Docker Compose orquestrando API, worker Celery, PostgreSQL, 
  Redis e Prometheus, com healthchecks reais.
- **Observabilidade**: logs estruturados em JSON e métricas via Prometheus.
- **Limitações documentadas**: veja [LIMITACOES.md](./LIMITACOES.md) para o que ainda falta 
  rumo a um cenário de produção real.

## 🛠️ Pilha Tecnológica

`Python` | `FastAPI` | `Flask` | `Celery` | `PostgreSQL` | `Redis` | `Docker` | `Grafana K6` | 
`GitHub Actions` | `Prometheus`

---
## Arquitetura

## Arquitetura

```mermaid
flowchart LR
    cliente([Cliente / Locust]) -->|"POST /token<br/>GET /pesagens, /usuarios"| api

    subgraph compose [Docker Compose]
        api["api<br/>FastAPI + uvicorn (4 workers)"]
        worker["worker<br/>Celery"]
        redis[("redis<br/>broker, resultados<br/>e rate limit")]
        prom["prometheus<br/>:9090"]
        db[("SQLite<br/>volume app_data")]
    end

    api -->|"contador do rate limit (db 1)"| redis
    api -->|"leitura e escrita"| db
    redis -->|"consome tarefas (db 0)"| worker
    worker -->|"grava"| db
    worker -->|"POST OData"| sap[("SAP S/4HANA<br/>hoje simulado")]
    worker -->|"SMTP"| email([E-mail])
    prom -->|"scrape /metrics a cada 15s"| api
```

Desenvolvido por Marcelo Ferreira De Jesus.
