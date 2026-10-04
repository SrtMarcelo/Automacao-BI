# Limitações Conhecidas e Próximos Passos

Este documento lista, com transparência, o que o projeto Automacao-BI cobre hoje e o que ainda falta para um cenário de produção real. Mantê-lo atualizado é parte do processo de engenharia deste projeto.

## O que já está implementado e testado

- **Autenticação JWT**: login via `/token`, token assinado e validado em todas as rotas protegidas. Cobertura de testes: 9 cenários (login válido, senha errada, token adulterado, expirado, assinado com outra chave, isolamento entre tenants, recusa sem chave configurada).
- **Rate limiting compartilhado**: 5 tentativas de login por minuto por IP, via `slowapi` com armazenamento no Redis, o que mantém o limite correto mesmo com 4 workers.
- **Autorização por perfil**: rotas administrativas (`/usuarios`) restritas a usuários com perfil `admin`.
- **CI/CD com segurança ativa**: GitHub Actions executando lint (Ruff/Black), varredura de segredos (`detect-secrets-hook`, que reprova o build de verdade) e suíte de testes a cada commit.
- **Containerização**: Dockerfile (usuário sem privilégios) e `docker-compose.yml` com `api`, `worker` (Celery), `redis` e `prometheus`, banco em volume persistente.
- **Múltiplos workers**: uvicorn com `--workers 4`.
- **Métricas**: `/metrics` na API (requisições e latência por rota, agregadas entre os workers) coletadas pelo Prometheus.
- **Logs estruturados**: JSON na API e no worker Celery.
- **Testes de falha deliberada**: simulação de erros do SAP (500, 400, 429, timeout), rollback de transação no banco, atomicidade de carga em staging, falha interna da API refletida em métricas.
- **Teste de carga real**: validado com Grafana K6, sustentando 500 usuários virtuais simultâneos por mais de 3 minutos, 100% de sucesso em ~40.800 requisições (medido antes do uso de múltiplos workers e do Docker; vale repetir).
- **Cobertura de testes**: acima de 85%, com gate no CI, incluindo os arquivos críticos de autenticação e banco de dados.

## Limitações conhecidas

### Integração e resiliência
- **Sem integração real com SAP**: toda a comunicação com SAP é simulada (mock). A integração real exigiria acesso a um ambiente SAP de verdade (ex: SAP Business Accelerator Hub como sandbox) e ajustes de autenticação específicos.
- **Erros 5xx do SAP não incrementam `ERROS_CRITICOS`**, nem após esgotar as tentativas de retry.
- **Falha definitiva sem registro**: quando os retries se esgotam, nenhum estado de falha é gravado; só existe o log do Celery.
- **Worker Celery sem produtor**: o worker está implantado e conectado ao Redis, mas nenhuma rota da API nem script enfileira tarefas (`.delay()` / `apply_async`). As tasks só são exercitadas por chamada direta nos testes.

### Banco de dados
- **SQLite**: adequado para desenvolvimento e demonstração, mas single-writer. Está compartilhado entre 4 workers da API e o Celery; WAL e `busy_timeout` mitigam, mas não eliminam o risco de `database is locked` sob carga. Recomenda-se migrar para PostgreSQL antes de qualquer uso em produção.

### Segurança
- **`/metrics` (porta 8000) e Prometheus (porta 9090) sem autenticação**: em produção devem ficar atrás de proxy ou restritos à rede interna do Docker.
- **Rate limit por IP**: atrás de proxy ou NAT, todos os usuários compartilham o mesmo contador.
- **Sem auditoria de dependências**: não há verificação automatizada de vulnerabilidades (ex: `pip-audit`).

### Desempenho
- **Custo do login**: o `/token` leva cerca de 0,4 s (verificação bcrypt) e ocupa um worker nesse tempo; sob muitos logins simultâneos, isso limita a vazão.

### Observabilidade e operação
- **Logs fora do JSON**: o `agendador.py` e scripts avulsos ainda logam em texto, e o banner de inicialização do Celery fica fora do JSON.
- **Fora do Docker Compose**: o Flask (`app.py`) e o agendador (`agendador.py`, APScheduler) não rodam em container.
- **Cobertura parcial em módulos auxiliares**: `criar_usuario_api.py` (script interativo de CLI) e `locustfile.py` (teste de carga, não é código de produção).

## Próximos passos priorizados

1. Migrar de SQLite para PostgreSQL e revalidar o teste de carga com Docker e 4 workers.
2. Conectar a API ao worker (ex.: rota que enfileira `enviar_pesagem_sap_async`) e registrar falhas definitivas.
3. Contar erros 5xx esgotados em `ERROS_CRITICOS`.
4. Adicionar `pip-audit` ao pipeline de CI.
5. Proteger `/metrics` e o Prometheus.
6. Avaliar integração real com SAP via ambiente de sandbox.

---
*Última atualização: outubro de 2026.*