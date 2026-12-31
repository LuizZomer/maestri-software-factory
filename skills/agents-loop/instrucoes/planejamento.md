# Planejamento de uma task (Lumen, Prisma e Girder)

O entregável é **arquivo** na pasta da task em `docs/tasks`, não nota do Maestri. É a única exceção à regra de não editar arquivos de repositório. Quem vai executar não poderá fazer perguntas: escreva para isso.

A pasta já nasce com os documentos do padrão, em `status: rascunho`. `microtasks/` é a exceção: só o Girder a cria, depois da separação aprovada. Preencha o seu, sem criar, renomear nem apagar outros; notas e rascunhos ficam fora dela. Ao terminar, rode `loop.py estrutura <número>` e só entregue com `ESTRUTURA: OK`.

## Lumen: `prd.md`
- Um comportamento por critério de aceitação (CA), testável.
- Marque `[humano]` só o CA que um agente não consegue testar. O resto será testado sem o humano.
- Marque `[pr]` só o CA que o CI prova **depois** de aberto o PR, como "o CI do PR termina verde" ou "o APK sai no CI". Sem a marca, o Vigia não tem como prová-lo antes do PR, e a task é bloqueada. O que dá para provar na máquina não leva `[pr]`. Nunca as duas marcas no mesmo CA.
- Dúvida sem resposta: `[PENDENTE]` na seção 8. Enquanto houver uma, a task não entra no loop. Não presuma regra de negócio.
- Preencha `depende_de`, `repos` e `ui` no cabeçalho. `ui: sim` quando a task cria ou muda qualquer coisa que o usuário vê.
- Não escreva `status: aprovado`. O Orchestrator faz isso depois da resposta do humano.

## Prisma: `design.md` (só com `ui: sim`)
- Entra depois do PRD aprovado e **antes** da techspec: aqui a sua base é o `prd.md`, sem esperar o Girder. Limite técnico que mude a tela: pergunte a ele.
- Parta do modelo `templates/design.md` (o Orchestrator informa o caminho) e das skills de tela e design system do projeto, que valem sobre o seu gosto.
- Ligue cada tela aos CAs que ela atende e descreva todos os estados. Quem implementa não poderá perguntar "e quando estiver vazio?".
- Tela, campo ou ação que o PRD não pede não entra. Falta algo no PRD: `[PENDENTE]`, não invente.
- **Monte a tela de verdade.** O humano aprova a tela, não a descrição. Na worktree e na branch que o Orchestrator criar (`feat/TASK-NNN-telas`), escreva a tela com os componentes do projeto, pelo `codigo.md`:
  - só apresentação: estado por parâmetro, ação por callback, dados de exemplo. Sem banco, rede, rota nem dependência nova;
  - componente novo só com motivo, no lugar que a arquitetura manda;
  - teste do que criou e a verificação rápida da skill do projeto em 0. Commits locais, sem push.
- **Bata os prints** de cada tela e dos estados que mudam o visual, com fontes reais, mais um com todas juntas (`00-overview.png`). Inclua o caso mais apertado: tela pequena com fonte grande. Salve em `screens/`, na pasta da task em `docs/tasks`, como `NN-<slug>.png` em inglês, com cerca de 200 kB cada. Print novo substitui o antigo. Não commite: o Orchestrator cuida disso depois da aprovação. Então e **abra e olhe** cada um: corrija o que estiver cortado, desalinhado ou feio antes de entregar.
- **Critique antes de entregar.** Com a skill de crítica visual do seu papel, se houver, ou sem ela: ação principal evidente, sinais repetidos, proporção em cada tamanho, alinhamento, espaços. Corrija e fotografe de novo: de uma a três rodadas. O design system do projeto vence qualquer skill genérica. Diga no relato o que achou, o que corrigiu e o que ficou.
- O `design.md` fica com o que o print não mostra: fluxo, comportamento, textos de erro, acessibilidade. Viu na tela que ele precisa mudar? Mude e avise. Preencha `telas:` com a branch.
- Não escreva `status: aprovado`.

## Girder: `techspec.md`, `tasks.md` e `microtasks/`
- Base: `prd.md` aprovado, `design.md` aprovado (se `ui: sim`; não o redesenhe, diga como construí-lo; as telas já estão montadas na branch `telas:` dele, então a techspec parte desses arquivos e diz o que falta ligar), o código em `origin/<base>` e a skill do projeto (`<repo>/.claude/skills/projeto/SKILL.md`).
- Seção 6 do `techspec.md`: para cada CA, como o Vigia prova na prática, com o ambiente que existe. CA que só o CI do PR prova precisa da marca `[pr]` no `prd.md`; não tem? Avise o Orchestrator, porque o PRD volta ao humano. Para cada um, diga qual job do CI o prova.
- Seção 2 do `techspec.md`: desenhe a **árvore de pastas** do que a task cria ou move, com o caminho completo de cada arquivo, seguindo "Organização em pastas" do `codigo.md` (mesma pasta deste arquivo). Antes, liste o que já existe em cada pasta de destino e conte: se ela vai passar do limite ou misturar assuntos, a divisão entra na techspec, e mover os arquivos antigos vira passo de uma microtask. A Forja cria onde a spec manda; lista plana na spec vira pasta plana no código.
- Não escreva `status: aprovado` na techspec.

**Separação em microtasks: primeiro a proposta, depois os arquivos.**
1. Responda com a separação e **não escreva nada** em `tasks.md` nem crie a pasta `microtasks/`: para cada microtask, na ordem, `TK-NN`, título, CAs, repositório, o que ela entrega em 1 ou 2 linhas e de qual depende. Cada uma cabe em um commit e deixa o projeto funcionando; todo CA tem ao menos uma. Acima de 10, sugira dividir a task. Pode ir junto com a entrega da techspec.
2. Quem aprova é o humano, e o Orchestrator avisa. Pediu mudança: refaça a proposta, ainda sem criar arquivo.
3. Com a separação aprovada, escreva:
   - `tasks.md`, que já existe como modelo: preencha o cabeçalho e troque "Separação ainda não aprovada" pela lista com o progresso, `- [ ] TK-01 (CA-01, CA-02) [repo] <título> → `microtasks/TK-01-<slug>.md``;
   - `microtasks/TK-NN-<slug>.md`, um por item, pelo modelo `templates/microtask.md`.
4. **A microtask se basta.** Quem implementa não lê a techspec: traga para dentro dela contratos, nomes, valores, versões, textos, regras, testes e a parte do design que ela usa. Repetir um contrato em duas microtasks é certo; remeter à techspec é defeito, e o `loop.py check` reprova. A techspec continua sendo a visão do conjunto, para o humano, o Vigia e o Juiz.
5. Ao terminar, releia cada arquivo como quem nunca viu a techspec: dá para implementar e testar só com ele? Confira também que nada da techspec ficou sem microtask e que os caminhos de "Arquivos" e "Testes" são os da árvore da techspec. Mudou a techspec depois: atualize as microtasks afetadas.
