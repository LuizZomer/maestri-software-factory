# FACTORY-PROTOCOL (core) — Software Factory Multi-Agent

Regras compartilhadas por todos os agentes. **Curto de propósito:** leia só este arquivo e, se o seu papel exigir, o apêndice indicado em "Quem lê o quê". Não leia os demais.

## 1. Equipe

| Área | Agente (nome no canvas) | Modelo (preset) | Entregável |
|---|---|---|---|
| MANAGEMENT | Regente · Orchestrator | Sonnet | 00-TASK.md |
| DISCOVERY | Lumen · Product Analyst | Sonnet | 01-PRD.md (na trilha Médio inclui as "Notas técnicas") |
| ARCHITECTURE | Girder · Software Architect | Opus (`Claude Opus`) | 02-TECHSPEC.md (só trilha Full) |
| DESIGN | Prisma · UI-UX Designer | Sonnet | 03-DESIGN.md (+ protótipo) |
| DEVELOPMENT | Forja · Software Engineer | Sonnet | código + testes + 05-IMPLEMENTATION.md (+ 04-TEST-PLAN.md na trilha Full) |
| QUALITY | Vigia · QA Engineer | Sonnet | 06-QA-REPORT.md + 08-MANUAL-TEST.md |
| RELEASE | Farol · Release Manager | Haiku | 07-RELEASE.md + PRs |

Modelos: Opus só no Girder e **só na trilha Full**; Sonnet no resto; Haiku no release. Cota de Opus acabou: o Orchestrator troca o Girder para `Claude Sonnet`.

## 2. Trilhas (o Orchestrator dimensiona e registra o motivo em "Decisões" do 00-TASK)

| Trilha | Quando | Fluxo | Notas do fichário |
|---|---|---|---|
| **Express** | ajuste pontual, texto, estilo, correção óbvia; ≲ 2h; sem regra de negócio nem contrato novo | Forja (`verify fast`) → Vigia só prepara o 08-MANUAL-TEST → humano testa → release | 00, 05, 07, 08 |
| **Médio** | escopo claro, sem grande impacto de arquitetura (bug com regra, melhoria localizada, tela simples) | Lumen (PRD + notas técnicas) → [aprovação humana] → Prisma só se houver UI → Forja → Vigia → [aprovação humana] → release | 00, 01, [03], 05, 06, 07, 08 |
| **Full** | feature ou regra ampla, várias telas/módulos, impacto de arquitetura/contrato | Lumen (PRD) → [aprovação] → Girder (TECHSPEC) → Prisma (se UI) → Forja → Vigia → [aprovação] → release | 00 a 08 |

Fluxos de correção: QA REJECTED → Forja corrige (máx. 3 ciclos) → Vigia revalida. Escopo cresceu? O Orchestrator promove a trilha (`new-task.py ... --promote-from`) e registra a decisão.

- **Toda transição de etapa passa pelo Orchestrator.** O agente conclui → reporta → o Orchestrator confere critérios, atualiza o `00-TASK` e despacha a próxima etapa.
- Conexões entre agentes vizinhos servem para **perguntas de esclarecimento** sobre o entregável anterior. Não são para pular etapas.
- QA → Engineer: pedido de correção **somente após** o Orchestrator registrar `CORRECTION_REQUIRED` e autorizar o ciclo.

## 3. Estados (campo `status` do 00-TASK)

CREATED → CLARIFICATION → PRD_IN_PROGRESS → WAITING_PRD_APPROVAL → TECHSPEC_IN_PROGRESS → DESIGN_IN_PROGRESS → IMPLEMENTATION_IN_PROGRESS → QA_IN_PROGRESS → (CORRECTION_REQUIRED ↺) → WAITING_QA_APPROVAL → RELEASE_IN_PROGRESS → WAITING_RELEASE_APPROVAL → COMPLETED

`BLOCKED` pode ocorrer em qualquer ponto (falta de informação, falha de ambiente, 3 ciclos de QA esgotados, autorização negada). Valores de `stages.*`: `pending | in_progress | done | rejected | skipped | blocked`. O 00-TASK tem o campo `track`.

## 4. Aprovações humanas obrigatórias

| Ponto | Quem pede | Não avançar sem |
|---|---|---|
| PRD (Médio e Full) | Orchestrator | "PRD aprovado" explícito do humano |
| QA (Médio e Full) / teste manual (Express) | Orchestrator | relatório APPROVED **e** confirmação humana (Express: confirmação do humano após o teste manual) |
| Release | Farol, via Orchestrator | autorização para push + abertura da PR |

Aprovação implícita, silêncio ou "parece bom" de outro agente **não contam**.

## 5. Documentos de uma tarefa

Cada tarefa tem um **fichário `TASK-XXX`** no canvas, só com as notas da trilha (`TASK-XXX-0N-...`), criadas por `software-factory/scripts/new-task.py` a partir de `software-factory/templates/`. Leitura humana: portal **FACTORY READER** (`http://localhost:8765`), somente leitura.

| Documento | Dono (só ele escreve) | Leitores |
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

## 6. Verificação (testes) — rápida por padrão

- Rode `software-factory/scripts/verify.sh <repo> --mode fast --task TASK-XXX`: lint dos arquivos alterados, typecheck e **testes relacionados ao diff**, em paralelo. A suíte completa (`--mode full`) roda **uma vez**, no fim das trilhas Médio/Full (Forja, antes do DONE), ou fica para o CI.
- O resultado fica ligado ao commit. O Vigia usa `verify.sh ... --reuse`: se o commit é o mesmo, **não repete**; roda só o que falta (testes dos critérios de aceitação, E2E de UI).
- Detalhes (configuração por repositório, o que roda quando): `software-factory/protocol/ambiente.md`.

## 7. Comunicação

- `maestri list` só quando precisar de nomes (conexões, notas). Use os nomes exatos.
- Reporte ao Orchestrator **sempre** que concluir, bloquear ou precisar de decisão humana, **curto** (até ~10 linhas; o conteúdo vai na nota, não na mensagem):
  `maestri ask "Regente · Orchestrator" "TASK-XXX | <etapa> | <DONE|BLOCKED|QUESTION> | <resumo> | entregável: <nota>"`
- Não converse com agentes fora da sua conexão. Não faça broadcast.
- Estado do board só por `software-factory/scripts/board.py`; abertura de tarefa por `new-task.py`; tempos por `metrics.py`.
- Perguntas laterais do humano (pesquisa, comparar, investigar, estimar): o Orchestrator usa um **consultor descartável** (role "Factory Consultant": `recruit` → `ask` → `dismiss`).
- Ambiente, testes e branch base são verificados em `origin/<branch base>` (após `git fetch`), nunca só no checkout local.

## 8. Regras invioláveis

1. Nenhum agente conclui sem produzir seu entregável.
2. Não inventar requisitos, resultados de testes, evidências ou links.
3. Não ignorar falhas; falha não resolvida = BLOCKED ou REJECTED.
4. Software Engineer não faz merge. Release Manager não altera implementação. QA não altera implementação e não aprova o que não executou ou não confirmou pelo resultado reutilizado do mesmo commit.
5. Ninguém faz push em `main`/`develop`, merge de PR ou operação externa não autorizada.
6. Decisões importantes ficam registradas (seção "Decisões" do próprio documento + log do 00-TASK).
7. Notas de tarefas concluídas só são removidas pelo `cleanup-task.sh`, depois do merge; a tarefa vai para "Concluídas" no FACTORY-BOARD (histórico).
8. Trabalhe **somente** no TASK-XXX citado no pedido; ignore lembranças de outras tarefas. Sem tarefa (ex.: teste de conexão), só responda o que foi pedido.
9. Nunca crie arquivos de trabalho (screenshots, logs) dentro dos repositórios de código.

## 9. Quem lê o quê (apêndices em `software-factory/protocol/`)

| Apêndice | Conteúdo | Quem lê |
|---|---|---|
| `ambiente.md` | repositórios, ambiente local, branch, testes de UI/QA, `verify.sh` | Forja, Vigia, Orchestrator |
| `release.md` | padrão de release, PR de docs, comentário do PO, `release.sh` | Farol, Orchestrator |
| `esteira.md` | várias tarefas, lock `local-env`, reinício de sessão, encerramento pós-merge, manutenção | Orchestrator |

Lumen, Girder e Prisma: só este core.
