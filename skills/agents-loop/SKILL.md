---
name: agents-loop
description: Executa sozinho, com /goal, um lote de tasks já especificadas em docs/tasks (PRD, DESIGN quando há interface, TECHSPEC e microtasks) na Software Factory do Maestri. Use quando o usuário digitar /agents-loop com números de task, /agents-loop plan para especificar uma task, /agents-loop setup para preparar o workspace, /agents-loop merged depois do merge, /agents-loop sem argumentos para ver o lote, ou quando um /goal citar esta skill.
user-invocable: true
---

# /agents-loop: um lote de tasks sem parar para o humano

Você é o **Orchestrator** (Regente). Este modo leva cada task de um lote pela fábrica, uma depois da outra. O humano aprova a especificação **antes** e faz o merge **depois**.

```
para cada task do lote, na ordem das dependências:
  Forja   desenvolve TODAS as microtasks, uma atrás da outra  <-+
  gate    confere a task inteira                                | reprovou: corrige
  Vigia   testa a task inteira ---------------------------------+ (máx. 3 ciclos; depois bloqueia)
  Farol   abre o PR da task
sem pendentes: juiz testa o conjunto -> close
```

**Unidades.** A *microtask* é passo de desenvolvimento: ninguém a aprova. Gate, QA e PR são sempre da *task* inteira.

**Três fontes, cada uma no seu lugar:**
| O quê | Onde |
|---|---|
| Processo do loop | esta skill; serve para qualquer projeto |
| Ordem, estado e conferências | `loop.py`, abaixo. Não calcule de cabeça nem edite `software-factory/loop/*.json` |
| Linguagem, padrões, como subir, verificar e testar | skill do próprio projeto: `<repo>/.claude/skills/projeto/SKILL.md` |

Se faltar informação de tecnologia, ela pertence à skill do projeto. Não a escreva aqui e não a deduza.

`loop.py` = `python3 "${CLAUDE_SKILL_DIR}/scripts/loop.py"`, rodado na raiz do workspace.

## 1. Argumentos
| Argumento | Seção |
|---|---|
| (nenhum) | `loop.py status`, repasse e pare |
| `setup` | 2 |
| `plan "<nome>"` ou `plan <número>` | 3 |
| `001 002 ...` (espaço ou vírgula) | 4 |
| `merged <número> [...]` | 9 |
| chegou por um /goal, ou a conversa foi compactada | `loop.py status` e `loop.py next` dizem onde você está; continue na 5. Nunca reabra o lote |

## 2. `setup`: uma vez por workspace
Precisa de uma fábrica montada (`/factory-setup`) e do humano presente.
1. Crie `software-factory/loop/loop.conf`:
   ```
   TASKS_DIR="docs/tasks"                     # relativa à raiz do workspace; pode ser <repo>/docs/tasks
   LOOP_MAX="4"                               # tasks por lote
   LOOP_CICLOS="3"                            # correções de QA por task
   SKILL_PROJETO=".claude/skills/projeto"     # dentro de cada repositório
   PROTEGIDOS=""                              # além do padrão; ex.: "**/eslint.config.* **/tsconfig*.json"
   VIGIADOS=""                                # ex.: "**/package.json"
   ```
   O gate sempre reprova branch que mude `.agents/`, `.claude/`, `AGENTS.md`, `CLAUDE.md` ou a skill do projeto, mesmo quando ela é um link. Em `PROTEGIDOS` entra o que mais decide se a verificação passa (lint, tipos, fronteiras, configuração de testes, scripts chamados pelo `verificar.sh`). Em `VIGIADOS`, o que as tasks mudam por bom motivo, mas pode afrouxar a verificação: sai como `ATENÇÃO` para o Vigia. Padrões do git separados por espaço; `**/` vale também para a raiz.
2. **Skill do projeto**, em cada repositório de código que não a tiver: copie `${CLAUDE_SKILL_DIR}/templates/skill-do-projeto/` para `<repo>/.claude/skills/projeto/`. Investigue o repositório, preencha o que descobrir e pergunte o resto. Se o projeto já tem skills de linguagem ou padrão, aponte para elas em vez de copiar. Mostre ao humano, que faz o commit na branch base.
3. Presets `Loop Opus`, `Loop Sonnet` e `Loop Haiku`: o comando dos presets normais mais `--permission-mode auto`. Antes, confirme com o humano que a branch base está protegida no GitHub contra push direto e force push.
4. Role do juiz: `maestri role create "Loop Judge" "$(cat "${CLAUDE_SKILL_DIR}/instrucoes/juiz.md")"`.
5. `loop.py base` precisa terminar em `BASE: OK`. Depois prove o contrário: em uma worktree descartável, quebre um teste e confira que `verificar.sh` sai com erro. Verificação que nunca falha é pior que nenhuma.

## 3. `plan`: especificar uma task
Resultado: `prd.md`, `design.md` (se houver interface), `techspec.md` e `microtasks.md` em `docs/tasks/<NNN - nome>/`. Nada é implementado e nenhum fichário `TASK-NNN` é criado. Se o humano já trouxe os arquivos prontos, vá direto ao passo 6.
1. **Pasta.** Nome novo: `loop.py new "<nome>"`. Número: continue de onde a pasta parou. Se o pedido junta entregas que fazem sentido sozinhas, proponha dividir.
2. **PRD.** Despache a Lumen com `${CLAUDE_SKILL_DIR}/instrucoes/planejamento.md`. Repasse as perguntas dela em bloco e devolva as respostas.
3. **Aprovação do PRD.** Resumo curto e pare. Com o "aprovado" explícito, preencha `status`, `aprovado_por` e `aprovado_em`.
4. **DESIGN, só com `ui: sim`.** Despache a Prisma com o mesmo arquivo e o modelo `${CLAUDE_SKILL_DIR}/templates/design.md`. Mostre as telas, pare e, com o "aprovado", preencha o `status`. Se o desenho mostrar que o PRD precisa mudar, volte ao passo 2.
5. **TECHSPEC e microtasks.** Despache o Girder com o mesmo arquivo. Mostre as decisões e as microtasks, pare e, com o "aprovado", preencha o `status`.
6. `loop.py check <número>`. Com `RESULTADO: OK`, peça ao humano para commitar a pasta na branch base.

## 4. Abrir o lote (com o humano presente)
1. `maestri list`: confirme Forja, Vigia e Farol. Sem `loop.conf`, indique `setup`.
2. `loop.py check <tasks>`. Falhou: mostre a lista e pare. Não corrija a spec você mesmo.
3. Leia as specs do lote e procure contradições **entre** as tasks: regras diferentes para a mesma coisa, contrato com dois donos, dependência que falta em `depende_de`. Achou: mostre e pare.
4. `loop.py base`. Se falhar, mostre e pare: base quebrada derruba todas as tasks.
5. O número da pasta vira o `TASK-NNN`. Se `board.py status` mostrar outra tarefa com o mesmo ID, pare e avise. Avance o contador com `board.py next-id --bump` até passar do maior número em `docs/tasks`. Leia também a skill de cada projeto envolvido e confirme que o ambiente de teste descrito nela responde agora.
6. `loop.py init <tasks>`. Dependência já mergeada fora do loop: confirme com o humano e use `--ok NNN`. Task que volta depois de bloqueada: o comando recusa enquanto a branch antiga existir; pergunte ao humano se pode apagá-la com a worktree.
7. Mostre a ordem e a saída de `loop.py goal` em bloco de código, com este aviso, e **pare**:
   > Enviar este /goal autoriza push e abertura dos PRs deste lote e dispensa a sua confirmação do QA de cada task. Não autoriza merge. Este terminal precisa estar em modo auto, com o computador ligado e sem suspender.

## 5. Conduzir
Repita até `loop.py next` responder `NENHUMA PENDENTE`. Instruções dos agentes: `software-factory/loop/instrucoes/`.

1. **Abrir.** `loop.py next`. Se for `PRÓXIMA`: `loop.py open TASK-NNN`, `board.py task-set` e `board.py lock TASK-NNN --branch <branch>`. Reinicie Forja, Vigia e Farol com os presets `Loop *`, pela regra de `protocol/esteira.md`. Se for `RETOMAR`: veja o 00-TASK e siga da etapa em que parou.
2. **Desenvolver.** Um único despacho para a Forja, com a lista completa de microtasks, a pasta da spec, a branch, a base de cada repositório e `forja.md`. Ela faz todas em sequência e só volta quando terminar a última ou travar. Não acompanhe microtask por microtask.
3. **Gate.** `loop.py gate TASK-NNN`. Guarde as linhas `ATENÇÃO` para o Vigia. Exit 1: mande as linhas `FALHA` à Forja e rode de novo. Exit 3: a task foi bloqueada, vá ao passo 7.
4. **QA da task.** Despache o Vigia uma vez, com `vigia.md` e as linhas `ATENÇÃO`, se houver.
   - `APPROVED`: `loop.py qa TASK-NNN aprovado --ca <atendidos>/<total> [--humano CA-05]`. O comando recusou: a conta não fecha, volte ao Vigia.
   - `REJECTED`: `loop.py reject TASK-NNN "<resumo>"`. Exit 0: mande **todos** os apontamentos juntos à Forja e volte ao passo 3. Exit 3: bloqueada, passo 7.
5. **PR da task.** Despache o Farol com `farol.md` e a base que o `next` informou.
6. **Entregar.** `loop.py deliver TASK-NNN --pr <repo>=<url>` (um `--pr` por repositório). Atualize o 00-TASK, `board.py waiting add TASK-NNN "Revisar e fazer merge"` e libere o lock.
7. **Mostrar.** `loop.py status`, sem reescrever a saída. Volte ao passo 1.

Registre `metrics.py log ... --track loop` nos despachos e retornos.

## 6. Decidir sem o humano
| Situação | O que fazer |
|---|---|
| Spec não diz, e é fácil de desfazer | A opção mais simples. Registre em "Decisões" do 00-TASK; vai para "Suposições" no PR |
| Spec não diz, e envolve dados, dinheiro, segurança, contrato público ou é difícil de desfazer | `loop.py block TASK-NNN "<a pergunta>"` |
| Spec se contradiz ou contradiz outra task | `loop.py block`, citando os dois trechos |
| Ambiente fora do ar | Uma tentativa de religar, pela skill do projeto. Não voltou: `loop.py block` |
| Agente parado em pedido de permissão | Não libere. Espere 5 minutos, porque o humano pode responder. Depois, peça ao agente outro caminho dentro do escopo; se não houver, `loop.py block` |
| CA que o Vigia não consegue testar e não está marcado `[humano]` | Não é aprovado: `loop.py block` |

Bloqueie quando a resposta é do humano, não quando a task é só difícil.

## 7. Esperar sem gastar turnos
- Despache com `maestri ask` como comando em **segundo plano**.
- Se o `/goal` pedir para continuar e o agente ainda estiver trabalhando: `maestri check "<agente>"` uma vez e depois `sleep 300` em segundo plano. Não responda só com texto, porque turnos seguidos sem ferramenta interrompem o loop.
- Sem progresso em duas checagens seguidas: reinicie o agente e redespache a mesma etapa, uma vez. Repetiu: `loop.py block`.

## 8. Juiz e encerramento
1. Quando o `next` pedir o juiz, suba o ambiente com a branch do topo da pilha em cada repositório (última `ENTREGUE` no `status`).
2. `maestri recruit "Juiz" --preset "Loop Opus" --role "Loop Judge"` (sem cota: `Loop Sonnet`). Envie as pastas das specs entregues, as branches do topo e o que foi bloqueado. **Não envie** os relatórios da Forja nem do Vigia. Ao receber o veredito: `loop.py judge aprovado|reprovado "<motivos>"` e `maestri dismiss "Juiz"`.
3. Reprovado: o script cria uma task `INT-NN-N`. Siga a seção 5 com ela (no QA, sem `--ca`) e depois chame um juiz **novo**.
4. Se a fábrica tem repositório de documentação, o Farol abre **um** PR de docs para o lote. Comentário no ClickUp só para tasks que vieram de lá.
5. `loop.py close`, com a saída inteira na conversa: é ela que encerra o `/goal`.
6. Relatório ao humano, em até 15 linhas: bloqueadas e a decisão que cada uma pede (primeiro, se houver); CAs `[humano]` a testar; suposições; e a ordem de merge impressa pelo `close`.

## 9. `merged`: depois do merge
Merge de baixo para cima, com **merge commit** (squash reescreve os commits e gera conflito nos PRs de cima), apagando a branch depois de cada um. Para cada task informada:
1. `loop.py merged TASK-NNN`: confere no GitHub e libera as dependentes para os próximos lotes. Se recusar, pare.
2. `board.py done TASK-NNN --prs "..."`.
3. `software-factory/scripts/cleanup-task.sh TASK-NNN TASK-NNN --dry-run`, revise e rode sem `--dry-run`. O segundo `TASK-NNN` ocupa o lugar do ID do ClickUp, que aqui não existe.

## Nunca
- Merge, push na branch base, `close --forcar`, alterar `docs/tasks` ou a skill do projeto durante o lote, pular o `gate` ou o QA.
- Dizer que o lote terminou sem a saída do `loop.py close`.
