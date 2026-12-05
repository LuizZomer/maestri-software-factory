# FACTORY-PROTOCOL — Software Factory Multi-Agent

Regras compartilhadas por todos os agentes. Leia antes de qualquer etapa.

## 1. Equipe e áreas

| Área | Agente (nome no canvas) | CLI / modelo (preset) | Entregável |
|---|---|---|---|
| MANAGEMENT | Regente · Orchestrator | Claude Code · Sonnet recomendado | 00-TASK.md |
| DISCOVERY | Lumen · Product Analyst | Claude Code · Sonnet (`Claude Sonnet`) | 01-PRD.md |
| ARCHITECTURE | Girder · Software Architect | Claude Code · Opus (`Claude Opus`) | 02-TECHSPEC.md |
| DESIGN | Prisma · UI-UX Designer | Claude Code · Sonnet (`Claude Sonnet`) | 03-DESIGN.md (+ protótipo) |
| DEVELOPMENT | Forja · Software Engineer | Claude Code · Sonnet (`Claude Sonnet`) | código + testes + 04-TEST-PLAN.md + 05-IMPLEMENTATION.md |
| QUALITY | Vigia · QA Engineer | Claude Code · Sonnet (`Claude Sonnet`) | 06-QA-REPORT.md |
| RELEASE | Farol · Release Manager | Claude Code · Haiku (`Claude Haiku`) | 07-RELEASE.md + PR |

Política de modelos (só Claude Pro): Opus só onde o erro custa caro e o volume é baixo (arquitetura, 1x por tarefa). Sonnet no trabalho pesado e no julgamento (PRD, design, código, QA). Haiku no trabalho mecânico (release). Se a cota de Opus acabar, o preset `Claude Opus` cai para Sonnet automaticamente quando houver sobrecarga; no caso de limite de uso, o Orchestrator pode trocar Girder para `Claude Sonnet`.

## 2. Fluxo

```
Lumen (PRD) ─[aprovação humana]─▶ Girder (TECHSPEC) ─▶ Prisma (DESIGN) ─▶ Forja (código)
   ─▶ Vigia (QA) ─[APPROVED + aprovação humana]─▶ Farol (PR) ─[aprovação humana]─▶ COMPLETED
                 └─[REJECTED]─▶ Forja (correção, máx. 3 ciclos) ─▶ Vigia
```

- **Toda transição de etapa passa pelo Orchestrator.** O agente conclui → reporta ao Orchestrator → o Orchestrator confere critérios, atualiza `00-TASK.md` e despacha a próxima etapa.
- As conexões entre agentes vizinhos servem para **perguntas de esclarecimento** sobre o entregável anterior (ex.: Girder pergunta a Lumen sobre o PRD). Não são para pular etapas.
- QA → Engineer: pedido de correção, **somente após** o Orchestrator registrar `CORRECTION_REQUIRED` e autorizar o ciclo.
- Etapa sem UI: o Orchestrator pode marcar `design: skipped` (com justificativa no 00-TASK).

## 3. Estados (campo `status` do 00-TASK)

CREATED → CLARIFICATION → PRD_IN_PROGRESS → WAITING_PRD_APPROVAL → TECHSPEC_IN_PROGRESS → DESIGN_IN_PROGRESS → IMPLEMENTATION_IN_PROGRESS → QA_IN_PROGRESS → (CORRECTION_REQUIRED ↺ IMPLEMENTATION_IN_PROGRESS) → WAITING_QA_APPROVAL → RELEASE_IN_PROGRESS → WAITING_RELEASE_APPROVAL → COMPLETED

`BLOCKED` pode ocorrer em qualquer ponto (falta de informação, falha de ambiente, 3 ciclos de QA esgotados, autorização negada).

Valores de `stages.*`: `pending | in_progress | done | rejected | skipped | blocked`.

## 4. Aprovações humanas obrigatórias

| Ponto | Quem pede | Não avançar sem |
|---|---|---|
| PRD | Orchestrator | "PRD aprovado" explícito do humano |
| QA | Orchestrator | relatório APPROVED **e** confirmação humana |
| Release | Farol, via Orchestrator | autorização para push + abertura da PR |

Aprovação implícita, silêncio ou "parece bom" de outro agente **não contam**.

## 5. Documentos de uma tarefa

Cada tarefa tem um **fichário `TASK-XXX`** no canvas com as notas:
`TASK-XXX-00-TASK`, `TASK-XXX-01-PRD`, `TASK-XXX-02-TECHSPEC`, `TASK-XXX-03-DESIGN`, `TASK-XXX-04-TEST-PLAN`, `TASK-XXX-05-IMPLEMENTATION`, `TASK-XXX-06-QA-REPORT`, `TASK-XXX-07-RELEASE`, `TASK-XXX-08-MANUAL-TEST`.
Elas nascem dos arquivos em `software-factory/templates/` (`00-TASK.md` … `08-MANUAL-TEST.md`).

### Leitura humana
Portal **FACTORY READER** no canvas (`http://localhost:8765`): lê as notas ao vivo, com índice, status por documento e IDs clicáveis. Somente leitura. Se cair: `software-factory/reader/start.sh`, rodado pelo Orchestrator.

### Dono de cada documento (só o dono escreve)

| Documento | Dono | Leitores |
|---|---|---|
| 00-TASK | Orchestrator | todos |
| 01-PRD | Product Analyst | todos |
| 02-TECHSPEC | Software Architect | Designer, Engineer, QA, Release |
| 03-DESIGN | UI-UX Designer | Engineer, QA, Release |
| 04-TEST-PLAN / 05-IMPLEMENTATION | Software Engineer | QA, Release |
| 06-QA-REPORT | QA Engineer | Engineer, Release |
| 07-RELEASE | Release Manager | Orchestrator |
| 08-MANUAL-TEST | QA Engineer | humano, Orchestrator |

Para alterar o documento de outro agente: pedir ao dono, ou ao Orchestrator, que registra a decisão no 00-TASK.

### Padrão de release (Release Manager, sempre)
Toda tarefa aprovada termina com, nesta ordem e pelo Release Manager:
1. a(s) PR(s) de código;
2. a PR no repositório de documentação (abaixo);
3. um **comentário na task do ClickUp para o PO**: curto e direto, em linguagem de negócio, sem detalhe técnico. Contém: o que mudou, onde, regras e fórmulas, o que não entra e pontos para o PO confirmar, com os links das PRs no final. Sem menções @ e **sem alterar o status da task**.
Nenhuma PR é aberta sem autorização humana; o comentário é publicado junto com as PRs autorizadas.

### Documentação persistida: InnSpire Docs (NÃO no repositório de código)
- Os documentos da tarefa NÃO vão para os repositórios de código (nada de `docs/factory/`). Decisão humana, 2026-11-29.
- O destino oficial é o InnSpire Docs: `{{DOCS_REPO}}` (repo `{{DOCS_REPO_SLUG}}`), pasta `{{DOCS_PROJECT_PATH}}/`, no formato da skill innspire-ia (`.claude/skills/innspire-ia/references/innspire-docs-adapter.md`):
  - `Planos/<Status>/CU-<id>-<slug>.md` (plano canônico com frontmatter);
  - `Dev Flow/<id>/spec.md`, `verification.md`, `manual-test-script.md`;
  - `Testes/<id>/result.json`, `evidencias-<id>.html/.pdf` (render da skill) e `screenshots/`;
  - nota `00 E-commerce.md` atualizada.
- Fluxo: branch `docs/<id>-<slug>` a partir de `origin/main` atualizada; `node scripts/sync-plan-tables.mjs --write`, revertendo tudo fora de `{{DOCS_PROJECT_ROOT}}` (`git checkout origin/main -- <arquivo>`); `node scripts/validate-innspire-docs.mjs`; commit, push e PR para main, SEM merge.
- Quem faz: o Release Manager, junto com a PR de código.

## 6. Repositórios

{{REPOS_SECTION}}
<!-- Liste: raiz do workspace, cada repositório (papel: backend/front/docs), branch base, convenção de branch (ex.: feat/CU-<id>-<slug>), worktrees antigas a ignorar. -->

## 6.1 Ambiente local ({{PROJECT_NAME}})

{{LOCAL_ENV_SECTION}}
<!-- Como subir/reiniciar API, front e banco; portas; login local (fonte, sem senha inventada); acesso ao banco sem ler segredos; comandos de typecheck/build que funcionam; quirks conhecidos. -->

## 7. Branch e isolamento

- Uma branch por tarefa: `feat/TASK-XXX-<slug>` ou `fix/TASK-XXX-<slug>`, criada **pelo Software Engineer** a partir da branch base indicada no 00-TASK.
- Recomendado: worktree irmã (`<repo>--feat-TASK-XXX-<slug>`) ou um Floor do Maestri criado pelo Orchestrator (`maestri floor create "TASK-XXX" --from <repo> --branch feat/TASK-XXX-<slug>`).

## 7.1 Testes de UI (QA)
- **Teste manual obrigatório, em nota própria:** o roteiro para o humano fica na nota `TASK-XXX-08-MANUAL-TEST` (aba "Teste manual" do FACTORY READER), nunca no `06-QA-REPORT`, que só aponta para ela. É focado (só o que precisa de olho humano, no máximo 6 blocos `MT-NN`), detalhado (link, ação, valor e esperado por passo) e vem com os **dados já preparados** pelo QA no ambiente, listados com link, para o humano só testar (decisões humanas, 2026-12-01 e 2026-12-05). O Orchestrator não apresenta o QA ao humano sem essa nota nesse padrão.
- Testes de interface/E2E usam um **portal do Maestri** criado pelo próprio QA (`maestri portal create "http://localhost:5173" "QA Portal · TASK-XXX"`), dirigido por `maestri portal …`, com screenshots como evidência. Não usar o plugin Playwright MCP, que abre navegador fora do canvas (decisão humana, 2026-11-29). O portal fica no canvas ao fim, para revisão humana.

## 7.2 Manutenção da fábrica
- `maestri role write/edit` **reinicia** os agentes que usam o role. Só altere o role de um agente que está **livre** no FACTORY-BOARD; se estiver ocupado, enfileire a alteração para depois da entrega.

## 8. Comunicação

- Rode `maestri list` antes de falar com alguém. Use os nomes exatos.
- Reporte ao Orchestrator **sempre** que: concluir, bloquear ou precisar de decisão humana.
  `maestri ask "Regente · Orchestrator" "TASK-XXX | <etapa> | <DONE|BLOCKED|QUESTION> | <resumo + nota do entregável>"`
- Não converse com agentes que não estão conectados a você. Não faça broadcast.

## 8.1 Perguntas laterais e ferramentas
- O Orchestrator não pesquisa por conta própria: perguntas fora do fluxo vão para um **consultor descartável** (`recruit` com o role "Factory Consultant" → `ask` → `dismiss`), para não poluir o contexto dele.
- Estado do board só por `software-factory/scripts/board.py`; abertura de tarefa por `new-task.py`.
- Ambiente, testes e branch base dos repositórios são sempre verificados em `origin/<branch base>` (após `git fetch`), nunca no checkout local, que pode estar em outra branch.

## 9. Regras invioláveis

1. Nenhum agente conclui sem produzir seu entregável.
2. Não inventar requisitos, resultados de testes, evidências ou links.
3. Não ignorar falhas; falha não resolvida = BLOCKED ou REJECTED.
4. Software Engineer não faz merge. Release Manager não altera implementação. QA não altera implementação e não aprova o que não executou.
5. Ninguém faz push em `main`/`develop`, merge de PR ou operação externa não autorizada.
6. Decisões importantes ficam registradas (seção "Decisões" do próprio documento + log do 00-TASK).
7. Histórico: notas e fichários de tarefas concluídas não são apagados. O Orchestrator move a tarefa para "Concluídas" no FACTORY-BOARD.

## 10. Múltiplas tarefas (modo esteira)

Várias tarefas podem correr ao mesmo tempo **em etapas diferentes** (ex.: Lumen no PRD da TASK-002 enquanto Forja implementa a TASK-001). Regras:

1. **Um agente, uma tarefa por vez.** O Orchestrator só despacha para um agente livre. Se o agente está ocupado, a tarefa entra na fila do FACTORY-BOARD.
2. **Sessão limpa a cada troca de tarefa.** Antes de despachar uma tarefa diferente da última que o agente trabalhou, o Orchestrator reinicia o processo do agente com o mesmo preset (`maestri recruit --preset "<preset>" --replace "<agente>"`). Isso mantém conexões e role, zera a memória e recarrega o arquivo de papel. Presets: Girder = `Claude Opus`; Lumen/Prisma/Forja/Vigia = `Claude Sonnet`; Farol = `Claude Haiku`. Nunca simular `/clear`/`/new` com `--raw`, porque o TUI pode interpretar a tecla em outro prompt.
3. **Todo pedido cita o TASK-XXX.** O agente considera só o fichário daquela tarefa e ignora o que lembra de outras.
4. **Ambiente local é exclusivo (lock).** API, banco, containers e portas atendem uma branch por vez. Só uma tarefa pode ter o lock `local-env` (campo no FACTORY-BOARD) durante implementação/testes do Forja e validação do Vigia. Quem não tem o lock trabalha só em código e testes unitários que não dependem do ambiente, ou espera. Ao trocar de dono do lock: trocar a branch e reiniciar o container da API.
5. **Worktree por tarefa.** Cada tarefa tem a sua worktree (`<repo>--feat-TASK-XXX-<slug>`). Nunca troque de branch dentro da worktree de outra tarefa.
6. **Sobreposição de arquivos.** Se o TECHSPEC de duas tarefas ativas tocar os mesmos arquivos, o Orchestrator avisa o humano e sugere serializar.
7. **Correção tem prioridade.** Um ciclo de correção de QA de uma tarefa já em andamento passa na frente de tarefas novas para o mesmo agente.

## 11. Encerramento pós-merge (limpeza do Maestri)

Quando o humano **confirmar o merge** de todas as PRs de uma tarefa (ou rodar `/agents-flow merged <TASK|id>`), o Orchestrator:
1. Confere no GitHub que as PRs estão MERGED e registra no 00-TASK e no FACTORY-BOARD (linha vai para "Concluídas", com PRs e data). O board é o histórico; a documentação fica no repositório de docs.
2. Roda `software-factory/scripts/cleanup-task.sh TASK-NNN <clickup-id>`, que:
   - fecha os portais da tarefa;
   - apaga o fichário `TASK-NNN` e as notas dele;
   - derruba os servidores locais da tarefa;
   - apaga `evidence/TASK-NNN` e `prototypes/TASK-NNN`;
   - remove worktrees e branches locais já mergeadas, voltando os checkouts para `main`.
3. Não altera status no ClickUp (é do humano).

**Convenção de nomes de portal:** todo portal criado para uma tarefa leva `TASK-NNN` no nome (ex.: `QA Portal · TASK-005`, `Forja · TASK-005`, `Protótipo · TASK-005`). Portais sem o ID não são limpos automaticamente. O agente que cria um portal temporário o fecha quando termina; só o QA mantém o seu até a aprovação humana.
**Arquivos:** nunca crie arquivos de trabalho (screenshots, logs) dentro dos repositórios de código.
