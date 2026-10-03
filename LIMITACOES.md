# Limitações Conhecidas e Próximos Passos

Este documento lista, com transparência, o que o projeto Automacao-BI cobre hoje e o que ainda falta para um cenário de produção real. Mantê-lo atualizado é parte do processo de engenharia deste projeto.

## O que já está implementado e testado

- **Autenticação JWT**: login via `/token`, token assinado e validado em todas as rotas protegidas. Cobertura de testes: 9 cenários (login válido, senha errada, token adulterado, expirado, assinado com outra chave, isolamento entre tenants, recusa sem chave configurada).
- **Rate limiting**: 5 tentativas de login por minuto por IP, via `slowapi`.
- **Autorização por perfil**: rotas administrativas (`/usuarios`) restritas a usuários com perfil `admin`.
- **CI/CD com segurança ativa**: GitHub Actions executando lint (Ruff/Black), varredura de segredos (`detect-secrets-hook`, que reprova o build de verdade) e suíte de testes a cada commit.
- **Testes de falha deliberada**: simulação de erros do SAP (500, 400, 429, timeout), rollback de transação no banco, atomicidade de carga em staging, falha interna da API refletida em métricas.
- **Teste de carga real**: validado com Grafana K6, sustentando 500 usuários virtuais simultâneos por mais de 3 minutos, 100% de sucesso em ~40.800 requisições.
- **Cobertura de testes**: 87%, incluindo os arquivos críticos de autenticação (`api.py`: 96%) e banco de dados (`database.py`: 100%).

## Limitações conhecidas

- **Sem integração real com SAP**: toda a comunicação com SAP é simulada (mock). A integração real exigiria acesso a um ambiente SAP de verdade (ex: SAP Business Accelerator Hub como sandbox) e ajustes de autenticação específicos do SAP.
- **Banco de dados em SQLite**: adequado para desenvolvimento e demonstração, mas single-writer. Sob carga sustentada de 500 usuários simultâneos, a latência média de resposta sobe para ~1,8s (p95 de ~4,3s). Recomenda-se migração para PostgreSQL antes de qualquer uso em produção.
- **Processo único do servidor**: a API roda com um único processo Uvicorn. Múltiplos workers (`--workers N`) reduziriam a latência sob carga.
- **Sem containerização**: o projeto ainda não possui Dockerfile/docker-compose, o que dificulta a reprodução do ambiente fora da máquina de desenvolvimento.
- **Logs não estruturados**: os logs atuais são texto livre, não JSON — dificultando integração com ferramentas de observabilidade como Datadog ou ELK.
- **Sem auditoria de dependências**: não há verificação automatizada de vulnerabilidades conhecidas nas bibliotecas usadas (ex: `pip-audit`).
- **Cobertura de testes parcial em módulos auxiliares**: `criar_usuario_api.py` (0%, script interativo de CLI) e `locustfile.py` (0%, script de teste de carga, não código de produção).

## Próximos passos priorizados

1. Migrar de SQLite para PostgreSQL e revalidar o teste de carga.
2. Containerizar com Docker (Dockerfile + docker-compose).
3. Estruturar logs em JSON.
4. Adicionar `pip-audit` ao pipeline de CI.
5. Avaliar integração real com SAP via ambiente de sandbox.

---
*Última atualização: outubro de 2026.*
