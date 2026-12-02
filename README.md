# Automação-BI: Middleware de Integração Chão de Fábrica ⇄ ERP (simulado)

Projeto de portfólio que simula a integração entre balanças de chão de fábrica e um ERP (modelo SAP), inspirado em um cenário real de pesagem industrial no setor sucroenergético.

**Escopo:** os dados de pesagem, o ERP e a interface são simulados. A API, a segurança, as filas, o banco, a observabilidade, os testes e o CI/CD são implementações reais.

Interface demonstrativa: https://srtmarcelo.github.io/Central-controle-industrial/

---

## Visão geral

O sistema recebe dados de pesagem, valida, persiste, processa em segundo plano e gera relatórios automatizados, com autenticação, controle de acesso por perfil e monitoramento.

## Arquitetura

1. A balança (simulada) envia requisições à **API FastAPI** (uvicorn, 4 workers): `POST /token`, `GET /pesagens`, `GET /usuarios`.
2. A API aplica o **rate limit** (contador no Redis, db 1) e lê e escreve no **PostgreSQL**.
3. Tarefas pesadas vão para o **Redis** (broker e resultados, db 0) e são consumidas pelo **worker Celery**.
4. O worker grava no PostgreSQL, aciona a integração com o **ERP/SAP simulado** e gera relatórios (Excel, PowerPoint e e-mail).
5. O **Prometheus** coleta as métricas da API em `/metrics` a cada 15 s.

Todos os serviços rodam em **Docker Compose**, com healthchecks entre eles.

## Funcionalidades

- API REST com FastAPI
- Autenticação stateless com JWT
- Autorização por perfil (admin, operador e analista)
- Rate limit com Redis
- Processamento assíncrono com Celery
- Persistência em PostgreSQL (SQLAlchemy, pool de conexões e migrações com Alembic)
- Relatórios automatizados em Excel e PowerPoint, com disparo por e-mail
- Logs estruturados em JSON e métricas Prometheus em todas as rotas

## Segurança

- Sem credenciais no código: variáveis de ambiente (`.env`) e GitHub Secrets no CI
- Varredura de segredos com detect-secrets
- Auditoria de vulnerabilidades em dependências com pip-audit

## Qualidade e CI/CD

Pipeline no GitHub Actions a cada alteração:

1. Lint e formatação: Ruff e Black
2. Varredura de segredos: detect-secrets
3. Auditoria de dependências: pip-audit
4. Testes: pytest e pytest-cov (cobertura de 85%)

## Teste de carga (Grafana k6)

Cenário: 500 usuários virtuais simultâneos por mais de 3 minutos, com autenticação ativa.

- Requisições HTTP: 40.828 (142,67 req/s)
- Checks de status 200: 40.827 aprovados, 0 falhas
- Latência média: 1.772,55 ms
- Latência p(95): 4.284,81 ms
- Dados recebidos: 7,43 MB

A API permaneceu estável e sem erros, com aumento relevante de latência sob carga. O resultado é esperado para uma instância única com 4 workers e um banco compartilhado. Os usuários virtuais do k6 não têm pausa entre requisições, o que gera mais pressão do que 500 usuários reais.

## Stack

Python · FastAPI · Uvicorn · Celery · Redis · PostgreSQL · SQLAlchemy · Alembic · Pandas · Docker Compose · Nginx · Prometheus · Grafana k6 · Pytest · Ruff · Black · GitHub Actions

## Como executar

```bash
git clone https://github.com/SrtMarcelo/Automacao-BI.git
cd Automacao-BI
cp .env.example .env
docker compose up --build
```

Preencha as variáveis no arquivo `.env` antes de subir os serviços. As métricas ficam em `/metrics` e o Prometheus na porta 9090.

## Limitações conhecidas

- O Redis concentra broker, resultados e rate limit, sendo um ponto único de falha.
- O teste de carga foi feito em instância única (p95 de ~4,3 s com 500 usuários virtuais).
- A vulnerabilidade PYSEC-2026-1325 (dependência indireta `ecdsa`) é ignorada de forma explícita no pipeline e deve ser reavaliada quando houver correção.
- Não há integração com balanças ou SAP reais.

## Próximos passos

- **Dados reais:** balanças via OPC UA, MQTT ou protocolo serial/TCP
- **ERP real:** SAP Gateway/OData ou RFC
- **Desempenho:** índices, cache de leituras, mais workers e comparação antes/depois no k6
- **Resiliência:** retry com backoff e dead-letter queue no Celery; Redis separado por função ou com réplica
- **Segurança:** política de expiração e renovação de tokens, rate limit dedicado ao login e rotação de segredos
- **Operação:** dashboards no Grafana e alertas sobre as métricas do Prometheus

---

Autor: Marcelo Ferreira de Jesus · LinkedIn: https://www.linkedin.com/in/marcelo-ferreira-de-jesus-245b8a3a0/
