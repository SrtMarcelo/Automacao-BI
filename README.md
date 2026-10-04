# Sistema de BI e Automação de Relatórios

Pipeline de dados e API corporativa para ambiente industrial (simulação SAP), projetado com foco em alta performance, resiliência e engenharia de software de nível de produção.

##  Destaques e Métricas de Performance
* **Teste de Carga Real (Grafana K6)**: Validação de resiliência sob stress com **500 usuários virtuais simultâneos**, processando mais de **40 mil requisições com 0% de falha** (taxa de sucesso de 100%).
* **Cobertura de Testes de 85%**: Garantia de qualidade rigorosa validada por suíte automatizada com `pytest` e `pytest-cov`.
* **CI/CD Robusto**: Pipeline automatizado no GitHub Actions executando linting rigoroso (`Ruff`, `Black`), varredura de segurança (`detect-secrets`) e build contínuo.
* **Arquitetura Assíncrona**: Processamento em segundo plano escalável com Celery, persistência segura via SQLAlchemy e observabilidade operacional via Prometheus.

## 🛠️ Stack Tecnológica
`Python` | `Flask` | `FastAPI` | `Celery` | `Pandas` | `SQLAlchemy` | `Grafana K6` | `GitHub Actions` | `Prometheus`

---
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
    api -.->|"enfileira tarefas"| redis
    redis -->|"consome tarefas (db 0)"| worker
    worker -->|"grava"| db
    worker -->|"POST OData"| sap[("SAP S/4HANA<br/>hoje simulado")]
    worker -->|"SMTP"| email([E-mail])
    prom -->|"scrape /metrics a cada 15s"| api
```
Desenvolvido por Marcelo Ferreira De Jesus.
