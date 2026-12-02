# Automação-BI: Middleware de Integração Chão de Fábrica ⇄ ERP (simulado)

> **Projeto pessoal de portfólio** que simula a integração entre balanças de chão de fábrica e um ERP (modelo SAP), inspirado em um cenário real de pesagem industrial no setor sucroenergético.
> **Os dados de pesagem e o ERP são simulados.** A API, a segurança, as filas, o banco, a observabilidade, os testes e a esteira de CI/CD são implementações reais.

![CI](https://github.com/SrtMarcelo/Automacao-BI/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)
![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)

<!-- TODO: troque o badge de cobertura por um real (Codecov/Coveralls) ou remova. Não use badge com texto fixo. -->

---

## 1. O problema que o projeto simula

Em uma usina, o dado de pesagem nasce na balança e precisa chegar ao ERP e aos relatórios de gestão. Quando esse caminho é manual, ele gera atraso, retrabalho e risco de erro.

Este projeto recria esse fluxo de ponta a ponta: **recebe os dados de pesagem, valida, persiste, processa em segundo plano e gera relatórios automatizados**, com controle de acesso e monitoramento.

## 2. Arquitetura

```mermaid
flowchart LR
    B[Balança / gerador de pesagens<br/>simulado] -->|POST /token<br/>GET /pesagens, /usuarios| A[API FastAPI<br/>uvicorn, 4 workers]
    P[Prometheus :9090] -->|scrape /metrics a cada 15s| A
    A -->|rate limit db 1| R[(Redis<br/>broker, resultados e rate limit)]
    A -->|leitura e escrita| D[(PostgreSQL<br/>volume pg_data)]
    R -->|consome tarefas db 0| W[Worker Celery]
    W -->|grava| D
    W -->|integração| E[ERP / SAP<br/>simulado]
    W -->|relatórios| X[Excel / PowerPoint / e-mail]
```

<!-- TODO: confirmar no diagrama o que é o "ERP / SAP simulado" (endpoint REST, tabela, arquivo?) e descrever em uma linha na seção 3. -->

Tudo roda em **Docker Compose**, com healthchecks entre os serviços.

## 3. O que é real e o que é simulado

| Componente | Situação |
|---|---|
| Dados de pesagem | **Simulados** (gerados pelo próprio projeto) |
| ERP / SAP | **Simulado** (módulo `integracao_sap.py`) |
| Interface web | **Demonstrativa**, com dados simulados no navegador |
| API, autenticação, perfis, fila, banco, métricas, testes, CI/CD | **Reais** |

Interface demonstrativa: https://srtmarcelo.github.io/Central-controle-industrial/

<!-- TODO: confirmar se a interface chama a API ou é independente. Ajuste a linha acima conforme a resposta. -->

## 4. Funcionalidades

- **API REST** com FastAPI (rotas como `POST /token`, `GET /pesagens`, `GET /usuarios`).
- **Autenticação stateless com JWT**.
- **Autorização por perfil** (admin, operador, analista): rotas sensíveis restritas por papel, e não só por login.
- **Rate limit** com contador no Redis.
- **Processamento assíncrono** com Celery (broker e resultados no Redis).
- **Persistência em PostgreSQL**, com SQLAlchemy, pool de conexões e migrações com Alembic.
- **Relatórios automatizados** (Excel, PowerPoint) e **disparo por e-mail**.
- **Observabilidade**: logs estruturados em JSON e métricas Prometheus em todas as rotas da API.

## 5. Segurança

- Sem credenciais no código: segredos via variáveis de ambiente (`.env`, com `.env.example` como modelo) e **GitHub Secrets** no CI.
- Varredura de segredos com **detect-secrets** no pipeline.
- Verificação automática de **vulnerabilidades conhecidas nas dependências** no CI.

<!-- TODO: confirmar e listar (ou mover para "Próximos passos"): hash de senha (bcrypt/argon2), expiração do JWT, rate limit específico no login. -->

## 6. Qualidade e CI/CD

Pipeline no **GitHub Actions** a cada alteração:

1. Lint e formatação: **Ruff** e **Black**
2. Varredura de segredos: **detect-secrets**
3. Auditoria de dependências
4. Testes: **pytest** + **pytest-cov** (cobertura de **85%**)

## 7. Teste de carga (Grafana k6)

Cenário: pico sustentado de **500 usuários virtuais** por mais de 3 minutos, com autenticação ativa.

| Métrica | Resultado |
|---|---|
| Requisições HTTP | 40.828 (142,67 req/s) |
| Checks de status 200 | 40.827 aprovados, **0 falhas** |
| Latência média | 1.772,55 ms |
| Latência p(95) | 4.284,81 ms |
| Dados recebidos | 7,43 MB |

**Como interpretar:** a API se manteve **estável e sem erros**, mas a latência sobe de forma relevante sob essa carga. É um resultado esperado para uma instância única com 4 workers uvicorn e um banco compartilhado. Os usuários virtuais do k6 não têm pausa entre requisições, o que gera mais pressão do que 500 pessoas reais.

<!-- TODO: informar a máquina usada no teste e qual(is) endpoint(s) foram testados. -->
<!-- TODO: o diagrama cita Locust; se Locust e k6 foram usados, explicar a diferença de papel. -->

## 8. Stack

Python · FastAPI · Uvicorn · Celery · Redis · PostgreSQL · SQLAlchemy · Alembic · Pandas · Docker Compose · Nginx · Prometheus · Grafana k6 · Pytest · Ruff · Black · GitHub Actions

<!-- TODO: se o Flask ainda está no projeto, explicar o papel dele em uma linha; se é legado, remover app.py/wsgi.py e retirar das descrições. -->

## 9. Como rodar localmente

```bash
git clone https://github.com/SrtMarcelo/Automacao-BI.git
cd Automacao-BI
cp .env.example .env      # preencha as variáveis
docker compose up --build
```

<!-- TODO: confirmar os comandos, as portas e o endereço da documentação da API. -->

## 10. Limitações conhecidas

- O Redis concentra três funções (broker, resultados e rate limit), então é um ponto único de falha.
- O teste de carga foi feito em instância única; latência p95 de ~4,3 s sob 500 VUs.
- O ERP, os dados e a interface são simulados.
- Não há integração com balanças ou SAP reais.

## 11. Próximos passos e caminho até produção

- **Entrada de dados reais:** balanças via OPC UA, MQTT ou protocolo serial/TCP.
- **Integração com SAP real:** SAP Gateway/OData ou RFC.
- **Performance:** índices e consultas otimizadas, cache de leituras, mais workers, comparação antes/depois no k6.
- **Resiliência:** retry com backoff e dead-letter queue no Celery, Redis separado por função ou com réplica.
- **Operação:** dashboards no Grafana e alertas sobre as métricas do Prometheus.

---

© Marcelo Ferreira de Jesus · [LinkedIn](https://www.linkedin.com/in/marcelo-ferreira-de-jesus-245b8a3a0/)
