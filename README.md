

README sem imagens · MD
Automação-BI: Middleware de Integração Chão de Fábrica ⇄ ERP (simulado)
Projeto pessoal de portfólio que simula a integração entre balanças de chão de fábrica e um ERP (modelo SAP), inspirado em um cenário real de pesagem industrial no setor sucroenergético. Os dados de pesagem, o ERP e a interface são simulados. A API, a segurança, as filas, o banco, a observabilidade, os testes e a esteira de CI/CD são implementações reais.

1. O problema que o projeto simula
Em uma usina, o dado de pesagem nasce na balança e precisa chegar ao ERP e aos relatórios de gestão. Quando esse caminho é manual, ele gera atraso, retrabalho e risco de erro.

Este projeto recria esse fluxo de ponta a ponta: recebe os dados de pesagem, valida, persiste, processa em segundo plano e gera relatórios automatizados, com controle de acesso e monitoramento.

2. Arquitetura
Fluxo principal:

Balança / gerador de pesagens (simulado) envia requisições à API (POST /token, GET /pesagens, GET /usuarios).
API FastAPI (uvicorn, 4 workers) autentica, valida e aplica o rate limit, cujo contador fica no Redis (db 1).
A API lê e escreve diretamente no PostgreSQL (volume pg_data) e envia tarefas pesadas para o Redis, que atua como broker e armazena resultados (db 0).
O worker Celery consome as tarefas, grava no PostgreSQL, aciona a integração com o ERP/SAP (simulado) e gera os relatórios (Excel, PowerPoint e e-mail).
O Prometheus (porta 9090) coleta as métricas da API em /metrics a cada 15 segundos.
Todos os serviços rodam em Docker Compose, com healthchecks entre eles.

3. O que é real e o que é simulado
Dados de pesagem: simulados.
ERP / SAP: simulado (módulo integracao_sap.py).
Interface web: demonstrativa, com dados simulados.
API, autenticação, perfis, fila, banco, métricas, testes e CI/CD: reais.
Interface demonstrativa: https://srtmarcelo.github.io/Central-controle-industrial/

4. Funcionalidades
API REST com FastAPI (rotas como POST /token, GET /pesagens e GET /usuarios).
Autenticação stateless com JWT.
Autorização por perfil (admin, operador e analista): rotas sensíveis restritas por papel, e não só por login.
Rate limit com contador no Redis.
Processamento assíncrono com Celery (broker e resultados no Redis).
Persistência em PostgreSQL, com SQLAlchemy, pool de conexões e migrações com Alembic.
Relatórios automatizados (Excel e PowerPoint) e disparo por e-mail.
Observabilidade: logs estruturados em JSON e métricas Prometheus em todas as rotas da API.
5. Segurança
Sem credenciais no código: segredos via variáveis de ambiente (.env, com .env.example como modelo) e GitHub Secrets no CI.
Varredura de segredos com detect-secrets no pipeline.
Verificação automática de vulnerabilidades conhecidas nas dependências (pip-audit) no CI.
6. Qualidade e CI/CD
Pipeline no GitHub Actions a cada alteração:

Lint e formatação: Ruff e Black
Varredura de segredos: detect-secrets
Auditoria de dependências: pip-audit
Testes: pytest + pytest-cov (cobertura de 85%)
7. Teste de carga (Grafana k6)
Cenário: pico sustentado de 500 usuários virtuais por mais de 3 minutos, com autenticação ativa.

Requisições HTTP: 40.828 (142,67 req/s)
Checks de status 200: 40.827 aprovados, 0 falhas
Latência média: 1.772,55 ms
Latência p(95): 4.284,81 ms
Dados recebidos: 7,43 MB
Como interpretar: a API se manteve estável e sem erros, mas a latência sobe de forma relevante sob essa carga. É um resultado esperado para uma instância única com 4 workers uvicorn e um banco compartilhado. Os usuários virtuais do k6 não têm pausa entre requisições, o que gera mais pressão do que 500 pessoas reais.

8. Stack
Python · FastAPI · Uvicorn · Celery · Redis · PostgreSQL · SQLAlchemy · Alembic · Pandas · Docker Compose · Nginx · Prometheus · Grafana k6 · Pytest · Ruff · Black · GitHub Actions

9. Como rodar localmente
bash
git clone https://github.com/SrtMarcelo/Automacao-BI.git
cd Automacao-BI
cp .env.example .env      # preencha as variáveis
docker compose up --build
Com os serviços no ar, a API expõe as métricas em /metrics e o Prometheus fica disponível na porta 9090.

10. Limitações conhecidas
O Redis concentra três funções (broker, resultados e rate limit), então é um ponto único de falha.
O teste de carga foi feito em instância única, com latência p95 de ~4,3 s sob 500 usuários virtuais.
Uma vulnerabilidade em dependência indireta (ecdsa, PYSEC-2026-1325) é ignorada de forma explícita no pipeline e deve ser reavaliada quando houver correção.
O ERP, os dados de pesagem e a interface são simulados. Não há integração com balanças ou SAP reais.
11. Próximos passos e caminho até produção
Entrada de dados reais: balanças via OPC UA, MQTT ou protocolo serial/TCP.
Integração com SAP real: SAP Gateway/OData ou RFC.
Desempenho: índices e consultas otimizadas, cache de leituras, mais workers, comparação antes/depois no k6.
Resiliência: retry com backoff e dead-letter queue no Celery, Redis separado por função ou com réplica.
Segurança: revisão da política de expiração e renovação de tokens, rate limit dedicado ao login e rotação periódica de segredos.
Operação: dashboards no Grafana e alertas sobre as métricas do Prometheus.
© Marcelo Ferreira de Jesus · LinkedIn: https://www.linkedin.com/in/marcelo-ferreira-de-jesus-245b8a3a0/


O Claude terminou a resposta
