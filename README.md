# 📦 Estoque Fácil

[![CI](https://github.com/valentinabsoares-debug/estoque-facil/actions/workflows/ci.yml/badge.svg)](https://github.com/valentinabsoares-debug/estoque-facil/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Licença](https://img.shields.io/badge/licença-MIT-lightgrey)

API REST de controle de estoque para microempreendedores (Flask + PostgreSQL via Supabase), com pipeline completo de **CI/CD + DevSecOps** e **observabilidade** (Prometheus + Grafana).

**Integrante:** Valentina B. Soares — Matrícula 22507363

---

## O problema e a solução

Vendedores autônomos, artesãos e donos de pequenos comércios perdem o controle do estoque por falta de uma ferramenta simples e gratuita: planilhas são trabalhosas e sistemas pagos são caros. O **Estoque Fácil** expõe uma API para cadastrar produtos, atualizar quantidades, receber alertas de estoque baixo e calcular o valor total do estoque.

## Arquitetura

```mermaid
flowchart LR
    Cliente[Cliente HTTP] --> API[API Flask<br/>gunicorn :5000]
    API --> DB[(Supabase<br/>PostgreSQL)]
    API -- /metrics --> PROM[Prometheus :9090]
    PROM --> GRAF[Grafana :3000<br/>Dashboard]
    API -- logs JSON stdout --> LOGS[docker logs]
```

| Componente | Função |
|---|---|
| `app/` | API Flask (factory `create_app`), modelos de acesso ao Supabase e instrumentação |
| `app/observability.py` | Métricas Prometheus (`/metrics`) e logs estruturados em JSON |
| `Dockerfile` | Imagem multi-stage, usuário não-root, healthcheck |
| `docker-compose.yml` | Sobe a API (config via variáveis/Secrets, sem senhas no código) |
| `docker-compose.monitoring.yml` | Adiciona Prometheus e Grafana com dashboard provisionado |
| `.github/workflows/ci.yml` | Lint, testes, SAST e scans de vulnerabilidade |
| `.github/workflows/cd.yml` | Publicação no GHCR, deploy em homologação e rollback |

### Endpoints

| Método | Rota | Descrição |
|---|---|---|
| GET | `/health` | Saúde e versão da aplicação |
| GET/POST | `/produtos` | Lista / cria produtos |
| GET/PUT/DELETE | `/produtos/<id>` | Busca / atualiza quantidade / remove |
| GET | `/alertas/estoque-baixo` | Produtos com quantidade ≤ estoque mínimo |
| GET | `/relatorio/valor-total` | Valor total do estoque |
| GET | `/metrics` | Métricas no formato Prometheus |

## Pipeline

```mermaid
flowchart LR
    C[Commit / PR] --> L[Ruff + Pytest]
    C --> S[SAST: Bandit]
    C --> D[Trivy: dependências e segredos]
    L --> I[Build + Trivy na imagem]
    I --> M[Merge na main]
    M --> T[Tag vX.Y.Z]
    T --> B[Build + push GHCR<br/>tags semânticas]
    B --> H[Deploy homologação]
    H --> K{Health check OK?}
    K -- sim --> G[Grafana mostra<br/>tráfego e latência]
    K -- não --> R[Rollback automático<br/>versão anterior]
```

**CI** (`ci.yml`, a cada push/PR): lint (Ruff), testes (Pytest), SAST (Bandit), scan de dependências/segredos (Trivy `fs`) e scan da imagem Docker (Trivy). Falhas HIGH/CRITICAL com correção disponível quebram o pipeline.

**CD** (`cd.yml`, ao publicar a tag `vX.Y.Z`): build e push da imagem no GHCR com versionamento semântico (`1.2.3`, `1.2`, `latest`), deploy em ambiente de homologação simulado (runner do GitHub Actions com `docker compose`), smoke test em `/health` e **rollback automático** para a versão anterior se falhar. Também é possível fazer **rollback manual** em *Actions → CD → Run workflow* informando `rollback_version`.

### Segredos

Nada sensível fica no código. `SUPABASE_URL` e `SUPABASE_KEY` ficam em *Settings → Secrets and variables → Actions* (ambiente `homologacao`); localmente vêm do `.env` (ignorado pelo Git). O `.env.example` mostra só os nomes das variáveis. O Trivy também procura segredos vazados no código a cada execução.

## Como executar localmente

Pré-requisitos: Docker e Docker Compose, e um projeto no Supabase com a tabela `produtos` (`id`, `nome`, `quantidade`, `preco`, `estoque_minimo`).

```bash
git clone https://github.com/valentinabsoares-debug/estoque-facil.git
cd estoque-facil
cp .env.example .env        # preencha SUPABASE_URL, SUPABASE_KEY e GRAFANA_PASSWORD

# API + Prometheus + Grafana
docker compose -f docker-compose.yml -f docker-compose.monitoring.yml up -d --build
```

- API: http://localhost:5000/health
- Grafana: http://localhost:3000 (dashboard **Estoque Fácil - Observabilidade** já provisionado)
- Prometheus: http://localhost:9090

Gerar tráfego para ver o dashboard reagir:

```bash
for i in $(seq 1 200); do curl -s localhost:5000/produtos > /dev/null; curl -s localhost:5000/rota-inexistente > /dev/null; done
```

O dashboard exibe **latência** (p95 e média por rota), **tráfego** (req/s), **taxa de erros** (5xx) e **consumo de recursos** (CPU e memória).

### Desenvolvimento e testes

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
ruff check .
pytest -v
bandit -r app src -ll
```

## Versionamento e rollback

Usamos [Versionamento Semântico](https://semver.org/lang/pt-BR/). Para lançar: atualize o `CHANGELOG.md` e publique a tag.

```bash
git tag v1.1.0 && git push origin v1.1.0
```

## Relatório simplificado de riscos / post-mortem

**Incidente:** após a Fase 2 o repositório ficou com a API quebrada: `app/__init__.py` e `app/routes.py` estavam ausentes (renomeados com erro de digitação, `_init_` e `routs`), o que impedia a importação do app, a execução dos testes de rotas e a subida do container. Havia também arquivos de outro exercício (Pokédex), dependências duplicadas e anotações de comandos git versionadas como se fossem código.

**Causa raiz:** ausência de uma etapa que validasse a aplicação *completa* (importação da API + testes de rotas) como requisito para merge, e trabalho direto em arquivos de rascunho dentro do repositório.

**Correção:** arquivos restaurados/recriados, lixo removido, dependências separadas em `requirements.txt` (dev) e `requirements-prod.txt` (produção), testes de rotas ampliados (36 testes).

**Prevenção:** o CI agora bloqueia o merge se lint, testes, SAST ou scans falharem; recomenda-se ativar a proteção da branch `main` exigindo esses checks e revisão por Pull Request.

| Risco | Impacto | Mitigação |
|---|---|---|
| Vazamento de credenciais do Supabase | Alto | GitHub Secrets, `.env` no `.gitignore`, Trivy `secret` no CI |
| Dependência ou imagem base vulnerável | Alto | Trivy em dependências e imagem; `slim` + usuário não-root |
| Deploy com defeito | Médio | Health check, rollback automático e manual, versões imutáveis no GHCR |
| Indisponibilidade do Supabase | Médio | Health check/alertas no Grafana; logs JSON para diagnóstico |
| Cardinalidade excessiva de métricas | Baixo | Métricas rotuladas pelo padrão da rota, não pela URL |

## Estrutura do projeto

```
estoque-facil/
├── app/                      # API Flask (rotas, modelos, observabilidade)
├── src/ + main.py            # CLI original (v1.0.0, persistência em JSON)
├── tests/                    # Testes unitários e de rotas
├── observability/            # Prometheus e Grafana (dashboard provisionado)
├── .github/workflows/        # ci.yml e cd.yml
├── Dockerfile
├── docker-compose.yml
├── docker-compose.monitoring.yml
├── run.py
├── CHANGELOG.md
└── README.md
```

## Licença

MIT. Veja [LICENSE](LICENSE).
