# Como funciona

## Agentes
| Agente | Papel | Entregável | Modelo padrão |
|---|---|---|---|
| Regente · Orchestrator | Coordena, controla estado e aprovações, nunca implementa | `00-TASK`, FACTORY-BOARD | o seu Claude Code (Maestro) |
| Lumen · Product Analyst | Entende o problema, pergunta, escreve o PRD | `01-PRD` | Sonnet |
| Girder · Software Architect | Especificação técnica nos padrões do código | `02-TECHSPEC` | Opus (fallback Sonnet) |
| Prisma · UI-UX Designer | Telas, estados e protótipo, reusando o design system | `03-DESIGN` (+ protótipo HTML) | Sonnet |
| Forja · Software Engineer | Testes antes, implementação, branch isolada | código, `04-TEST-PLAN`, `05-IMPLEMENTATION` | Sonnet |
| Vigia · QA Engineer | Valida de forma independente (API + portal do Maestri) | `06-QA-REPORT`, plano manual `08` | Sonnet |
| Farol · Release Manager | PRs, repositório de docs e comentário para o PO | `07-RELEASE` | Haiku (Sonnet para docs longas) |

## Peças no canvas
- **FACTORY-PROTOCOL** (nota, core curto): regras que todos leem (trilhas, estados, donos dos documentos, comunicação, regras invioláveis). Ambiente/testes, release e esteira ficam em `software-factory/protocol/*.md`, lidos só por quem precisa.
- **FACTORY-BOARD** (nota): estado global, ou seja, próximo ID, em andamento, aguardando humano, fila por agente, lock do ambiente local e concluídas.
- **Fichário `TASK-NNN`:** um por tarefa, com as notas 00–08. É apagado na limpeza pós-merge, porque a documentação fica no repositório de docs.
- **Sem fichários de área:** os templates vivem só em `software-factory/templates/*.md` e o Orchestrator os copia ao abrir cada tarefa (`new-task.py`).
- **Consultor descartável:** perguntas laterais vão para um agente temporário (role `Factory Consultant`), recrutado e dispensado, para não poluir o contexto do Orchestrator.
- **Scripts** (`software-factory/scripts`): `new-task.py` (por trilha), `board.py`, `verify.sh`, `release.sh`, `metrics.py`, `shot.sh`, `cleanup-task.sh`.
- **Conexões:** Orchestrator ↔ todos; cadeia Lumen↔Girder↔Prisma↔Forja↔Vigia↔Farol; protocolo ↔ todos.
- **FACTORY READER:** leitor web (porta 8765) das notas, ao vivo.

## QA Flow (modo enxuto)
Para tasks já em homologação existe um fluxo separado, só com o Orchestrator, o `Vigia · QA` (role `QA Flow Tester`), o leitor e um portal do sistema: `/qa-setup` e `/qa-flow`. Detalhes em [qa-flow.md](qa-flow.md).

## Estados
`CREATED → CLARIFICATION → PRD_IN_PROGRESS → WAITING_PRD_APPROVAL → TECHSPEC_IN_PROGRESS → DESIGN_IN_PROGRESS → IMPLEMENTATION_IN_PROGRESS → QA_IN_PROGRESS ⇄ CORRECTION_REQUIRED → WAITING_QA_APPROVAL → RELEASE_IN_PROGRESS → WAITING_RELEASE_APPROVAL → COMPLETED`. O estado `BLOCKED` pode aparecer em qualquer ponto.

## Regras que importam
- Toda transição passa pelo Orchestrator, que confere o entregável contra os critérios do papel.
- Aprovação humana obrigatória: PRD, QA e release (push e PRs). Silêncio não é aprovação.
- **Modo esteira:** várias tasks ao mesmo tempo, mas um agente faz uma task por vez. Ele é reiniciado ao trocar de task, e o **ambiente local tem um único dono** (lock `local-env`).
- Documentação **nunca** vai para o repositório de código: vai para o repositório de docs.
- Ninguém faz merge, e ninguém muda status no ClickUp.
