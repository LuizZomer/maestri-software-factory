# Velocidade e tokens

Por que tarefas pequenas demoravam e consumiam muito, e o que mudou.

## Diagnóstico (antes)
- O Forja rodava testes, lint, typecheck e build completos; o Vigia repetia tudo no mesmo commit.
- TDD e `04-TEST-PLAN` em toda tarefa, inclusive ajuste pontual.
- Cada agente lia o protocolo inteiro (13 KB) a cada pedido, e o bloco "Contexto compartilhado" estava copiado em cada role.
- Todo fichário nascia com 9 notas e 6 agentes conectados, mesmo em tarefa pequena.
- Reinício de sessão a cada troca de tarefa (zera o cache de prompt).
- Pré-voo completo do Orchestrator em toda invocação; Farol como agente completo para um trabalho em boa parte mecânico.

## O que mudou
| Área | Mudança |
|---|---|
| Testes | `verify.sh`: `fast` (lint dos arquivos alterados, typecheck, testes relacionados ao diff, em paralelo; build só se o diff tocou config) e `full` (1x no fim de Médio/Full). Resultado ligado ao commit: o Vigia usa `--reuse` e não repete. |
| TDD | Só com regra de negócio. `04-TEST-PLAN` só na trilha Full. |
| Trilhas | Express (Forja → teste manual → release), Médio (Lumen faz PRD + notas técnicas; sem Girder/Opus), Full. `new-task.py --track` cria só as notas e conexões da trilha; `--promote-from` promove. |
| Protocolo | Core de ~8 KB + apêndices (`ambiente.md`, `release.md`, `esteira.md`) lidos só por quem precisa; Lumen, Girder e Prisma leem só o core. Contexto compartilhado dos roles reduzido a 5 linhas. |
| Sessões | Reinício condicional: Express após Express reaproveita a sessão (máx. 1 reutilização); Médio/Full reinicia. |
| Orchestrator | Pré-voo leve depois da primeira invocação (`board.py status`). |
| Release | `release.sh` faz a checagem, o push e a PR de código; PR de docs e comentário do PO continuam com o Farol. |
| Qualidade de código | Forja roda `/simplify` no próprio diff (Médio/Full); Vigia usa `/code-review medium` em vez de reler o diff. |
| Métricas | `metrics.py log/report` e `/factory-metrics`: tempo de IA × espera humana, por etapa e por trilha. |
| Skills novas | `/fast-verify` (qualquer repositório) e `/factory-metrics`. |

## Como medir o ganho
Rode as próximas tarefas normalmente e depois `/factory-metrics`. Compare a média de `impl` e `qa` por trilha com as tarefas antigas (sem dados: a primeira tarefa só serve de linha de base).

## Atualizar uma fábrica já montada
`/factory-setup` → "atualizar" (seção 5 da skill). Só com todos os agentes livres.
