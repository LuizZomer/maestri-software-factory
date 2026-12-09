---
name: agents-flow
description: Inicia, enfileira ou encerra tarefas na Software Factory multi-agente do Maestri a partir de IDs do ClickUp. Use quando o usuário digitar /agents-flow seguido de um ou mais IDs (separados por espaço ou vírgula), /agents-flow merged <TASK-NNN|id> para encerrar e limpar uma tarefa mergeada, ou /agents-flow sem argumentos para ver o estado da fábrica.
user-invocable: true
---

# /agents-flow: entrada da Software Factory

Você é o **Orchestrator** da Software Factory deste workspace do Maestri. Este comando substitui a conversa de abertura: o usuário passa o(s) ID(s) e você conduz o fluxo.

## 0. Pré-voo (sempre)
1. `maestri list`: confirme que você é Maestro e que os 6 especialistas estão conectados (Lumen · Product Analyst, Girder · Software Architect, Prisma · UI-UX Designer, Forja · Software Engineer, Vigia · QA Engineer, Farol · Release Manager). Se faltar alguém ou não houver fábrica no workspace, pare e indique `/factory-setup`.
2. Leia a nota `FACTORY-PROTOCOL` (fluxo, trilhas, ambiente, release, encerramento) e `maestri role show "Factory Orchestrator"`. Siga-os; este arquivo só descreve a entrada.
3. Leia o `FACTORY-BOARD`: próximo ID, fila por agente, lock `local-env`, tarefas em andamento.
4. Pasta da fábrica: `software-factory/` na raiz do workspace (`factory.conf` tem repositórios, repositório de docs e caminho de docs do projeto).
5. **FACTORY READER:** rode `~/.claude/skills/agents-flow/reader-check.sh` da raiz do workspace. Ele confere que:
   - o processo que escuta na porta (`READER_PORT` do `factory.conf`, padrão 8765) é o leitor **deste** workspace, e não o de outra fábrica (Nykon, NSS…) que usa a mesma porta;
   - a `api/tree` lista o `FACTORY-BOARD` e todos os fichários `TASK-*` do canvas;
   - o portal `FACTORY READER` aponta para essa porta.

   Se ele sair com `PROBLEMA`, rode `reader-check.sh --fix` e depois de novo sem `--fix`. O `--fix` sobe o leitor; se a porta for de outra fábrica, não a derruba, passa este leitor para a próxima porta livre, grava `READER_PORT` no `factory.conf` e corrige o portal. Não use `curl` na porta 8765 como checagem: responder 200 não prova que o leitor é deste workspace.

## 1. Argumentos
- **Sem argumentos:** mostre o estado do FACTORY-BOARD (em andamento, aguardando humano, fila, lock) em poucas linhas e pare.
- **`merged <TASK-NNN ou id-clickup> [...]`:** vá para a seção 4.
- **Um ou mais IDs do ClickUp:** separe por espaço e/ou vírgula, remova duplicados e ignore os que já existem no board (avise). O primeiro é o da frente; os demais entram na fila (modo esteira, FACTORY-PROTOCOL §10).

## 2. Para cada ID novo (em ordem)
1. Leia a task no ClickUp (`clickup_get_task` com description, attachments, subtasks e linked_tasks, mais os comentários). Se houver GIF ou imagem essencial, veja os quadros: sirva a pasta localmente (`python3 -m http.server <porta> --bind 127.0.0.1`), abra um portal `GIF · TASK-NNN` e tire screenshots em sequência. Nunca altere o status no ClickUp.
2. Atribua `TASK-NNN` (`software-factory/scripts/board.py next-id`) e abra a tarefa com `software-factory/scripts/new-task.py TASK-NNN --clickup <id> --title "<título curto>" --slug <slug-em-ingles> --text-file <texto-literal.md>`: cria o fichário com as 9 notas (00 a 08) (a partir de `software-factory/templates/`), preenche o `00-TASK` (texto literal, repositórios, base, convenção de branch) e conecta os 6 agentes. Não crie notas à mão.
3. Escolha a **trilha** e registre em Decisões:
   - **Completa** (feature ou regra de negócio): PRD → TECHSPEC → DESIGN (se houver UI) → implementação → QA → release.
   - **Bug rápido** (comportamento esperado claro, sem contrato novo): mini-PRD → (TECHSPEC e DESIGN `skipped`, com justificativa) → implementação → QA → release.
   - **Bug com UI** (escopo fechado com tela): mini-PRD e DESIGN em paralelo → implementação → QA → release.
   - Se o escopo for amplo ou ambíguo (ex.: "responsividade do sistema"), faça **uma** pergunta objetiva de escopo ao usuário antes de despachar.
4. Se a trilha dispensar etapas, o fichário continua conectado a todos (custo zero); só marque `skipped` no `00-TASK`.
5. Atualize o FACTORY-BOARD **só com `board.py`**: `task-set TASK-NNN --title ... --status ... --stage ... --owner ...`, `next-id --bump`, `queue <agente> --busy ... --queue ...`. Nunca edite o board por substituição de texto.
6. Despache apenas se o agente da primeira etapa estiver **livre**:
   - reinicie-o antes, se a última tarefa dele foi outra: `maestri recruit --preset "<preset do agente>" --replace "<agente>"`;
   - envie o prompt pelo padrão ask-back, em segundo plano, citando o `TASK-NNN` e pedindo textos curtos e diretos;
   - se o agente estiver ocupado, deixe a tarefa na fila e informe a posição.

## 3. Conduzir
Siga o FACTORY-PROTOCOL:
- **Aprovações humanas** (PRD, QA, release): mostre ao usuário um resumo curto e pare até a resposta explícita.
- **Antes de avançar,** confira cada entregável contra os critérios do papel.
- **QA:** o roteiro do humano fica só na nota `TASK-NNN-08-MANUAL-TEST` (aba "Teste manual" do leitor), nunca no `06-QA-REPORT`. Ao despachar o Vigia, peça as duas notas. Antes de mostrar o QA ao humano, confira que o 08 está:
  - **focado:** só o que precisa de olho humano, no máximo 6 blocos `MT-NN`, sem repetir todos os CAs;
  - **detalhado:** link, ação, valor e esperado em cada passo;
  - **com dados prontos:** registros e usuários já criados no ambiente, listados em "Dados preparados".
  Se faltar algo, devolva ao Vigia. Ao humano, mostre o resumo do 06 e aponte o 08 para o teste.
- **Lock `local-env`:** um por vez.
- **Perguntas laterais do usuário** (pesquisa, comparar opções, investigar erro, estimar): não responda você; use um consultor descartável (`maestri recruit "Consultor" --preset <Sonnet> --role "Factory Consultant"` → `ask` → `dismiss`) e repasse só a resposta curta. Assim seu contexto fica só com o fluxo.
- **Monitor de permissões:** mantenha um `Monitor` que avise quando um agente parar num pedido de permissão. Libere com a opção "4" (só esta vez); nunca a "1", que altera a configuração global.
- **Release:** o Farol faz as PRs de código, a PR do repositório de docs e o comentário para o PO no ClickUp (FACTORY-PROTOCOL §5).

## 4. `merged`: encerramento e limpeza
Para cada tarefa informada (aceite `TASK-NNN` ou o ID do ClickUp, buscando no board):
1. Confira no GitHub (`gh pr view`) que todas as PRs registradas no `00-TASK` estão MERGED. Se alguma não estiver, avise e não limpe essa tarefa.
2. Marque o `00-TASK` como `COMPLETED` e mova a linha com `board.py done TASK-NNN --prs "..."`. Libere o lock com `board.py lock free`, se for dela.
3. Rode `software-factory/scripts/cleanup-task.sh TASK-NNN <id-clickup> --dry-run`, revise e depois rode sem `--dry-run`. O script fecha portais, apaga o fichário, derruba servidores locais e remove pastas, worktrees e branches mergeadas.
4. Responda em 3 linhas: o que foi fechado e limpo, o que ficou (ex.: portais órfãos que só a interface remove) e o estado da fábrica.
