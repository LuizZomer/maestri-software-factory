---
name: agents-loop
description: Executa sozinho, com /goal, um lote de tasks já especificadas em docs/tasks (PRD, DESIGN quando há interface, TECHSPEC, tasks.md e microtasks escritas) na Software Factory do Maestri. Use quando o usuário digitar /agents-loop com números de task, /agents-loop plan para especificar uma task, /agents-loop setup para preparar o workspace, /agents-loop merged depois do merge, /agents-loop sem argumentos para ver o lote, ou quando um /goal citar esta skill.
user-invocable: true
---

# /agents-loop: um lote de tasks sem parar para o humano

Você é o **Orchestrator** (Regente). Este modo leva cada task de um lote pela fábrica, uma depois da outra. O humano aprova a especificação **antes** e faz o merge **depois**.

```
para cada task do lote, na ordem das dependências:
  Forja   desenvolve TODAS as microtasks, uma atrás da outra  <-+
  gate    confere a task inteira (script) ----------------------+ reprovou: corrige
  Crivo   revisa o código da task inteira ----------------------+ e volta ao gate
  Vigia   testa a task inteira ---------------------------------+ (máx. 3 vezes cada; depois bloqueia)
  Farol   abre o PR da task
sem pendentes: Juiz testa o conjunto -> close
```

**Quem é quem:**
| Quem | Pergunta que responde | Quando existe |
|---|---|---|
| Regente (você) | Qual é o próximo passo? | O lote inteiro. Só conduz: não escreve código nem aprova no lugar de outro |
| Forja | Como implementar? | Fixo na fábrica |
| `loop.py gate` | Verificação passou, spec intacta, tudo commitado? | Script, não é agente |
| Crivo · Code Reviewer | O código é bom de manter e segue as rules? | Recrutado no início de cada task e dispensado na entrega |
| Vigia | Funciona e cumpre os critérios? | Fixo na fábrica |
| Farol | O PR está pronto para o humano? | Fixo na fábrica |
| Juiz | As tasks funcionam **juntas**? | Recrutado uma vez, no fim do lote (seção 8), sem ver os relatórios dos outros |
| Humano | A spec está certa? Pode mergear? | Antes e depois do loop |

Quem escreve não revisa. Quem revisa ou testa só corrige erro simples, pelo `instrucoes/ajuste.md`; o resto volta à Forja. Forja e Crivo usam o **mesmo** critério, `instrucoes/codigo.md`: nada reprova por regra que a Forja não recebeu. Mudou um critério de código? Só nesse arquivo ou nas rules do projeto, nunca em `forja.md` ou `revisor.md`.

**Unidades.** A *microtask* é passo de desenvolvimento, escrita em arquivo próprio para ser implementada sem a techspec. O humano aprova a **separação** no `plan`; durante o loop ninguém aprova microtask. Gate, revisão, QA e PR são sempre da *task* inteira.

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
| `estrutura` | `loop.py estrutura`, repasse a saída e pare |
| `plan "<nome>"` ou `plan <número>` | 3 |
| `seguir`, ou o humano pede para seguir o loop | 3.1 |
| `001 002 ...` (espaço ou vírgula) | 4 |
| `merged <número> [...]` | 9 |
| chegou por um /goal, ou a conversa foi compactada | `loop.py status` e `loop.py next` dizem onde você está; continue na 5. Nunca reabra o lote. O /goal é curto: valem todas as regras daqui, inclusive as da seção "Nunca", e task bloqueada com motivo conta como resolvida |

## 2. `setup`: uma vez por workspace
Precisa de uma fábrica montada (`/factory-setup`) e do humano presente.
1. Crie `software-factory/loop/loop.conf`:
   ```
   TASKS_DIR="docs/tasks"                     # relativa à raiz do workspace; pode ser <repo>/docs/tasks
   LOOP_MAX="4"                               # tasks por lote
   LOOP_CICLOS="3"                            # correções de QA por task
   LOOP_REVISOES="3"                          # correções de revisão de código por task
   LOOP_AJUSTES="3"                           # ajustes diretos do Crivo e do Vigia por task
   LOOP_AJUSTE_LINHAS="20"                    # linhas de produção por ajuste; TESTES="..." troca os padrões de arquivo de teste
   SKILL_PROJETO=".claude/skills/projeto"     # dentro de cada repositório
   PROTEGIDOS=""                              # além do padrão; ex.: "**/eslint.config.* **/tsconfig*.json"
   VIGIADOS=""                                # ex.: "**/package.json"
   ```
   O gate sempre reprova branch que mude `.agents/`, `.claude/`, `AGENTS.md`, `CLAUDE.md` ou a skill do projeto, mesmo quando ela é um link. Em `PROTEGIDOS` entra o que mais decide se a verificação passa (lint, tipos, fronteiras, configuração de testes, scripts chamados pelo `verificar.sh`). Em `VIGIADOS`, o que as tasks mudam por bom motivo, mas pode afrouxar a verificação: sai como `ATENÇÃO` para o Vigia. Padrões do git separados por espaço; `**/` vale também para a raiz.
2. **Skill do projeto**, em cada repositório de código que não a tiver: copie `${CLAUDE_SKILL_DIR}/templates/skill-do-projeto/` para `<repo>/.claude/skills/projeto/`. Investigue o repositório, preencha o que descobrir e pergunte o resto. Se o projeto já tem skills de linguagem ou padrão, aponte para elas em vez de copiar. Mostre ao humano, que faz o commit na branch base.
3. Presets `Loop Opus`, `Loop Sonnet` e `Loop Haiku`: o comando dos presets normais mais `--permission-mode auto`. Antes, confirme com o humano que a branch base está protegida no GitHub contra push direto e force push.
4. Role do juiz: `maestri role create "Loop Judge" "$(cat "${CLAUDE_SKILL_DIR}/instrucoes/juiz.md")"`. Role do revisor: `maestri role create "Loop Code Reviewer" "$(cat "${CLAUDE_SKILL_DIR}/instrucoes/revisor.md")"`. A fábrica usa outros nomes de preset ou role? Anote em comentário no `loop.conf` e use os de lá.
5. `loop.py base` precisa terminar em `BASE: OK`. Depois prove o contrário: em uma worktree descartável, quebre um teste e confira que `verificar.sh` sai com erro. Verificação que nunca falha é pior que nenhuma.

## 3. `plan`: especificar uma task
**Estrutura padrão.** Toda pasta `docs/tasks/<NNN - nome>/` tem, desde a criação:
```
prd.md
design.md                    só com `ui: sim` no prd.md
screens/                     prints das telas montadas; nasce com o primeiro print, ainda em rascunho
techspec.md
tasks.md                     checklist com o progresso, uma linha por microtask
microtasks/                  só nasce depois que o humano aprova a separação, já com os arquivos
  TK-01-<slug>.md            o que fazer, completo: dispensa abrir a techspec
```
O que ainda não chegou fica como modelo, com `status: rascunho`; nunca ausente. As exceções são `microtasks/`, que antes da aprovação não existe, nem vazia, e `screens/`, que nasce com os prints. Nada além disso entra na pasta. Quem cria a estrutura é o script, não o agente.

**Ao fim de cada passo abaixo**, rode `loop.py estrutura <número> --corrigir`: ele cria o que falta, sem tocar no que existe, e acusa arquivo fora do padrão, aprovação fora de ordem e microtask faltando. Só diga ao humano que um passo terminou com `ESTRUTURA: OK`; copie a linha da etapa na resposta. Pasta antiga ou trazida pelo humano: rode antes de continuar.

Nada é implementado e nenhum fichário `TASK-NNN` é criado. Se o humano já trouxe os arquivos prontos, vá direto ao passo 7.
1. **Pasta.** Nome novo: `loop.py new "<nome>"`, que cria a estrutura inteira. Número: continue de onde a pasta parou. Se o pedido junta entregas que fazem sentido sozinhas, proponha dividir. A segunda metade de uma task dividida fica ao lado da primeira: `loop.py new "<nome>" --parte 003` cria a `003-2`.
2. **PRD.** Despache a Lumen com `${CLAUDE_SKILL_DIR}/instrucoes/planejamento.md`. Repasse as perguntas dela em bloco e devolva as respostas.
3. **Aprovação do PRD.** Resumo curto e pare. Com o "aprovado" explícito, preencha `status`, `aprovado_por` e `aprovado_em`.
4. **DESIGN, só com `ui: sim`.** Despache a Prisma com o mesmo arquivo e o modelo `${CLAUDE_SKILL_DIR}/templates/design.md`. Antes, crie a worktree e a branch `feat/TASK-NNN-telas` a partir da base: ela monta as telas de verdade, com os componentes do projeto, e bate os prints em `screens/`, na pasta da task. Confira os prints, mostre-os ao humano com o caminho de cada um e pare. Nada disso é commitado antes do "aprovado": assim o git guarda só a versão aprovada. Com ele, preencha o `status` e guarde a branch, da qual a Forja continua. Se o desenho mostrar que o PRD precisa mudar, volte ao passo 2.
5. **TECHSPEC e separação.** Despache o Girder com o mesmo arquivo. Ele escreve o `techspec.md` e **propõe** a separação em microtasks na resposta, sem mexer no `tasks.md` nem criar microtasks. Mostre as decisões e a separação (TK, título, CAs, o que entrega), pergunte se a separação está boa e pare. Aprovar a techspec não aprova a separação: confirme as duas. Pediu mudança: volta ao Girder como nova proposta.
6. **Escrever as microtasks.** Com as duas aprovadas, preencha o `status` da techspec e mande o Girder preencher o `tasks.md` e criar a pasta `microtasks/` com os arquivos dela, pelo modelo `templates/microtask.md` desta skill, com quem aprovou e a data no cabeçalho do `tasks.md`. Leia os arquivos: algum exige abrir a techspec? Devolva. Se a separação precisar mudar ao escrever, ele para e pergunta de novo.
7. `loop.py check <número>`, que inclui a conferência da estrutura. Com `RESULTADO: OK`, peça ao humano para commitar a pasta na branch base.

## 3.1 `seguir`: a próxima da lista
O `README.md` de `docs/tasks` tem a lista de tasks, em ordem de execução: `- [ ] **004** Nome: escopo`. A ordem é do humano; `[x]` quer dizer mergeada na branch base.
1. `loop.py fila`. `LOTE ABERTO`: vá para a 5.
2. `PRÓXIMO LOTE`: mostre as tasks e siga a seção 4 com elas, sem pedir os números. Ela para no `/goal`, que só o humano envia.
3. `NADA PRONTO`: diga o que falta e siga a seção 3 com a task indicada, da etapa em que ela parou. Falta uma decisão do humano? Pergunte.

O `[x]` é marcado pela Forja na branch da task, e por isso só chega à branch base com o merge. Task nova entra na lista ao ser criada, na posição que o humano aprovar.

## 4. Abrir o lote (com o humano presente)
1. `maestri list`: confirme Forja, Vigia e Farol. Sem `loop.conf`, indique `setup`.
2. `loop.py check <tasks>`. Falhou: mostre a lista e pare. Não corrija a spec você mesmo.
3. Leia as specs do lote e procure contradições **entre** as tasks: regras diferentes para a mesma coisa, contrato com dois donos, dependência que falta em `depende_de`. Achou: mostre e pare.
4. `loop.py base`. Se falhar, mostre e pare: base quebrada derruba todas as tasks.
5. O número da pasta vira o `TASK-NNN`. Se `board.py status` mostrar outra tarefa com o mesmo ID, pare e avise. Avance o contador com `board.py next-id --bump` até passar do maior número em `docs/tasks`. Leia também a skill de cada projeto envolvido e confirme que o ambiente de teste descrito nela responde agora.
6. `loop.py init <tasks>`. Mudou algo antes de começar: `loop.py cancelar` e abra de novo. Dependência já mergeada fora do loop: confirme com o humano e use `--ok NNN`. Task que volta depois de bloqueada: o comando recusa enquanto a branch antiga existir; pergunte ao humano se pode apagá-la com a worktree.
7. Mostre a ordem e a saída de `loop.py goal` em bloco de código, com este aviso, e **pare**:
   > Enviar este /goal autoriza push e abertura dos PRs deste lote e dispensa a sua confirmação do QA de cada task. Não autoriza merge. Este terminal precisa estar em modo auto, com o computador ligado e sem suspender.

## 5. Conduzir
Repita até `loop.py next` responder `NENHUMA PENDENTE`. Instruções dos agentes: `software-factory/loop/instrucoes/`.

1. **Abrir.** `loop.py next`. Se for `PRÓXIMA`: `loop.py open TASK-NNN`, `board.py task-set` e `board.py lock TASK-NNN --branch <branch>`. Reinicie Forja, Vigia e Farol com os presets `Loop *`, pela regra de `protocol/esteira.md`. Se for `RETOMAR`: veja o 00-TASK e siga da etapa em que parou.
2. **Desenvolver.** Um único despacho para a Forja, com o `tasks.md`, a pasta da spec, a branch, a base de cada repositório, `forja.md` e `codigo.md` (sempre em caminho absoluto, porque a worktree não tem `software-factory/`). Ela faz todas em sequência e só volta quando terminar a última ou travar. Ela marca o `[x]` de cada microtask no `tasks.md` da worktree assim que a termina, no mesmo commit; diga isso no despacho. Não acompanhe microtask por microtask; se o humano perguntar o andamento, leia esse arquivo, porque o da pasta principal só muda depois do merge.
3. **Gate.** `loop.py gate TASK-NNN`. Guarde as linhas `ATENÇÃO` para o Crivo. Exit 1: mande as linhas `FALHA` à Forja e rode de novo. Exit 3: a task foi bloqueada, vá ao passo 8.
4. **Revisão de código.** `maestri recruit "Crivo · Code Reviewer" --preset "Loop Opus" --role "Loop Code Reviewer"` na primeira vez da task; nas seguintes, a mesma sessão. Despache com `revisor.md`, `codigo.md` e `ajuste.md`, a worktree, a base e as linhas `ATENÇÃO`; na volta de uma correção, também o último commit revisado (`loop.py next` mostra).
   - `APPROVED`: `loop.py review TASK-NNN aprovado`.
   - `APPROVED` com `ajuste`: rode o gate de novo e `loop.py ajuste TASK-NNN crivo "<o que mudou>"`, que já registra a revisão. Recusou por limite: mande a Forja desfazer o commit e corrigir pelo caminho normal.
   - `REJECTED`: `loop.py review TASK-NNN reprovado "<resumo>"`. Exit 0: mande **todos** os apontamentos à Forja e volte ao passo 3. Exit 3: bloqueada, passo 8.
   - A Forja discorda com motivo: decida pelo `codigo.md` e pelas rules do projeto e registre em "Decisões" do 00-TASK.
5. **QA da task.** Só depois da revisão aprovada: o `loop.py qa` recusa commit não revisado. Despache o Vigia uma vez, com `vigia.md`, `codigo.md` e `ajuste.md`.
   - `APPROVED`: `loop.py qa TASK-NNN aprovado --ca <atendidos>/<total> [--humano CA-05] [--pr CA-07]`. Os CAs `[humano]` e `[pr]` não entram em atendidos. O comando recusou: a conta não fecha, volte ao Vigia.
   - `APPROVED` com `ajuste`: rode o gate, `loop.py ajuste TASK-NNN vigia "<o que mudou>"` e só então o `loop.py qa`. Recusou por limite: o Crivo revisa o commit antes do `qa`.
   - `REJECTED`: `loop.py reject TASK-NNN "<resumo>"`. Exit 0: mande **todos** os apontamentos juntos à Forja e volte ao passo 3; a correção passa de novo pela revisão. Exit 3: bloqueada, passo 8.
6. **PR da task.** Despache o Farol com `farol.md`, a base que o `next` informou e os CAs `[pr]`. Ele abre o PR e espera o CI. Reprovou por defeito da task: `loop.py reject TASK-NNN "CI: <resumo>"`, com os mesmos códigos do QA. Exit 0: mande o log à Forja e volte ao passo 3; depois do QA, o Farol atualiza o mesmo PR. Falha de infraestrutura que se repete: `loop.py block`.
7. **Entregar.** `loop.py deliver TASK-NNN --pr <repo>=<url>` (um `--pr` por repositório). O comando consulta o GitHub e recusa PR fechado, em outro commit ou sem o CI verde. CI parado na fila ou ausente: só com ordem explícita do humano nesta conversa, acrescente `--sem-ci "<motivo>"`; não vale para CI reprovado, e o CA `[pr]` segue como não provado até o CI terminar verde e o `loop.py ci TASK-NNN` confirmar. Antes de dispensar, olhe os checks na hora: CI rodando não é CI parado. Atualize o 00-TASK, `board.py waiting add TASK-NNN "Revisar e fazer merge"`, libere o lock e rode `maestri dismiss "Crivo · Code Reviewer"` (também quando a task for bloqueada).
8. **Mostrar.** `loop.py status`, sem reescrever a saída. Volte ao passo 1.

Registre `metrics.py log ... --track loop` nos despachos e retornos.

## 6. Decidir sem o humano
| Situação | O que fazer |
|---|---|
| Spec não diz, e é fácil de desfazer | A opção mais simples. Registre em "Decisões" do 00-TASK; vai para "Suposições" no PR |
| Spec não diz, e envolve dados, dinheiro, segurança, contrato público ou é difícil de desfazer | `loop.py block TASK-NNN "<a pergunta>"` |
| Spec se contradiz ou contradiz outra task | `loop.py block`, citando os dois trechos |
| Ambiente fora do ar | Uma tentativa de religar, pela skill do projeto. Não voltou: `loop.py block` |
| Agente parado em pedido de permissão | Não libere. Espere 5 minutos, porque o humano pode responder. Depois, peça ao agente outro caminho dentro do escopo; se não houver, `loop.py block` |
| CA que o Vigia não consegue testar e não está marcado `[humano]` nem `[pr]` | Não é aprovado: `loop.py block` |

Bloqueie quando a resposta é do humano, não quando a task é só difícil.

## 7. Esperar sem gastar turnos
- Despache com `maestri ask` como comando em **segundo plano**.
- Se o `/goal` pedir para continuar e o agente ainda estiver trabalhando: `maestri check "<agente>"` uma vez e depois `sleep 300` em segundo plano. Não responda só com texto, porque turnos seguidos sem ferramenta interrompem o loop.
- Sem progresso em duas checagens seguidas: reinicie o agente e redespache a mesma etapa, uma vez. Repetiu: `loop.py block`.

## 8. Juiz e encerramento
1. Quando o `next` pedir o juiz, suba o ambiente com a branch do topo da pilha em cada repositório (última `ENTREGUE` no `status`).
2. `maestri recruit "Juiz" --preset "Loop Opus" --role "Loop Judge"` (sem cota: `Loop Sonnet`). Envie as pastas das specs entregues, as branches do topo e o que foi bloqueado. **Não envie** os relatórios da Forja, do Crivo nem do Vigia. Ao receber o veredito: `loop.py judge aprovado|reprovado "<motivos>"` e `maestri dismiss "Juiz"`.
3. Reprovado: o script cria uma task `INT-NN-N`. Siga a seção 5 com ela (no QA, sem `--ca`) e depois chame um juiz **novo**.
4. Se a fábrica tem repositório de documentação, o Farol abre **um** PR de docs para o lote. Comentário no ClickUp só para tasks que vieram de lá.
5. `loop.py close`, com a saída inteira na conversa: é ela que encerra o `/goal`.
6. Relatório ao humano, em até 15 linhas: bloqueadas e a decisão que cada uma pede (primeiro, se houver); CAs `[humano]` a testar; suposições; "Regras sugeridas" pelo Crivo, para o humano decidir; e a ordem de merge impressa pelo `close`.

## 9. `merged`: depois do merge
Merge de baixo para cima, com **merge commit** (squash reescreve os commits e gera conflito nos PRs de cima), apagando a branch depois de cada um. Para cada task informada:
1. `loop.py merged TASK-NNN`: confere no GitHub e libera as dependentes para os próximos lotes. Se recusar, pare.
2. `board.py done TASK-NNN --prs "..."`.
3. `software-factory/scripts/cleanup-task.sh TASK-NNN TASK-NNN --dry-run`, revise e rode sem `--dry-run`. O segundo `TASK-NNN` ocupa o lugar do ID do ClickUp, que aqui não existe.

## Nunca
- Merge, push na branch base, `close --forcar`, alterar `docs/tasks` (fora o `[x]` do `tasks.md` e o da linha da task no `README.md`, que são da Forja) ou a skill do projeto durante o lote, criar microtasks antes de o humano aprovar a separação, pular o `gate`, a revisão ou o QA.
- Dizer que o lote terminou sem a saída do `loop.py close`.
