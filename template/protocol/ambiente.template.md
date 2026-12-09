# Apêndice: ambiente, branch e testes — {{PROJECT_NAME}}
> Lido por Forja, Vigia e Orchestrator. Referenciado pelo FACTORY-PROTOCOL (core).

## Repositórios

{{REPOS_SECTION}}
<!-- Liste: raiz do workspace, cada repositório (papel: backend/front/docs), branch base, convenção de branch (ex.: feat/CU-<id>-<slug>), worktrees antigas a ignorar. -->

## Ambiente local ({{PROJECT_NAME}})

{{LOCAL_ENV_SECTION}}
<!-- Como subir/reiniciar API, front e banco; portas; login local (fonte, sem senha inventada); acesso ao banco sem ler segredos; comandos de typecheck/build que funcionam; quirks conhecidos. -->

## Branch e isolamento
- Uma branch por tarefa: `feat/TASK-XXX-<slug>` ou `fix/...`, criada **pelo Software Engineer** a partir da `base_branch` do 00-TASK.
- Recomendado: worktree irmã (`<repo>--feat-TASK-XXX-<slug>`) ou um Floor do Maestri criado pelo Orchestrator (`maestri floor create "TASK-XXX" --from <repo> --branch feat/TASK-XXX-<slug>`).

## Testes: o que roda e quando
`software-factory/scripts/verify.sh <repo> [--mode fast|full] [--task TASK-XXX] [--reuse]`. Sem configuração, detecta o stack pelo `package.json`; para ajustar, crie `software-factory/verify/<nome-do-repo>.conf` (modelo em `software-factory/verify/exemplo.conf.example`).

| Quem / quando | O que roda |
|---|---|
| Forja, durante a implementação | testes específicos do que mexeu (`fast`) |
| Forja, antes do DONE | **Express:** `verify fast`. **Médio/Full:** `verify fast` e, no fim, `verify full` 1x |
| Vigia | `verify --reuse` (mesmo commit = não repete). Roda por conta própria **só** os testes dos CAs e o E2E de UI quando a interface mudou |
| Build | só quando o diff tocou config/tipos públicos (o `fast` decide) ou no `full` |

- **TDD só quando há regra de negócio** (Médio/Full). Em Express e em bug óbvio: um teste de regressão que falha antes e passa depois, e pronto.
- Cole no `05-IMPLEMENTATION` só o **resumo** do `verify` (linhas OK/FALHA e as últimas linhas de cada falha), não o log inteiro; o log fica em `software-factory/evidence/TASK-XXX/verify/`.
- `.skip`, `--passWithNoTests` e testes comentados continuam proibidos.

## Testes de UI e teste manual (QA)
- **Teste manual obrigatório, em nota própria:** o roteiro do humano fica na nota `TASK-XXX-08-MANUAL-TEST` (aba "Teste manual" do FACTORY READER), nunca no `06-QA-REPORT`, que só aponta para ela. Focado (no máximo 6 blocos `MT-NN`), detalhado (link, ação, valor e esperado por passo) e com os **dados já preparados** no ambiente, listados com link. O Orchestrator não apresenta o QA ao humano sem essa nota nesse padrão.
- E2E de interface usa um **portal do Maestri** criado pelo QA (`maestri portal create "http://localhost:5173" "QA Portal · TASK-XXX"`), dirigido por `maestri portal …`, com screenshots (`software-factory/scripts/shot.sh "<portal>"` copia para `./shots`; leia só esse caminho). Não usar o plugin Playwright MCP. Portal só quando a interface mudou. O portal fica no canvas até a aprovação humana.
- Portais temporários levam `TASK-NNN` no nome e quem os cria os fecha ao terminar.
