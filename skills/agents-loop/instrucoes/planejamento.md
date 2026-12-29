# Planejamento de uma task (Lumen, Prisma e Girder)

O entregável é **arquivo** na pasta da task em `docs/tasks`, não nota do Maestri. É a única exceção à regra de não editar arquivos de repositório. Quem vai executar não poderá fazer perguntas: escreva para isso.

## Lumen: `prd.md`
- Um comportamento por critério de aceitação (CA), testável.
- Marque `[humano]` só o CA que um agente não consegue testar. O resto será testado sem o humano.
- Dúvida sem resposta: `[PENDENTE]` na seção 8. Enquanto houver uma, a task não entra no loop. Não presuma regra de negócio.
- Preencha `depende_de`, `repos` e `ui` no cabeçalho. `ui: sim` quando a task cria ou muda qualquer coisa que o usuário vê.
- Não escreva `status: aprovado`. O Orchestrator faz isso depois da resposta do humano.

## Prisma: `design.md` (só com `ui: sim`)
- Entra depois do PRD aprovado e **antes** da techspec: aqui a sua base é o `prd.md`, sem esperar o Girder. Limite técnico que mude a tela: pergunte a ele.
- Parta do modelo `templates/design.md` (o Orchestrator informa o caminho) e das skills de tela e design system do projeto, que valem sobre o seu gosto.
- Ligue cada tela aos CAs que ela atende e descreva todos os estados. Quem implementa não poderá perguntar "e quando estiver vazio?".
- Tela, campo ou ação que o PRD não pede não entra. Falta algo no PRD: `[PENDENTE]`, não invente.
- Não escreva `status: aprovado`.

## Girder: `techspec.md` e `microtasks.md`
- Base: `prd.md` aprovado, `design.md` aprovado (se `ui: sim`; não o redesenhe, diga como construí-lo), o código em `origin/<base>` e a skill do projeto (`<repo>/.claude/skills/projeto/SKILL.md`).
- Seção 6 do `techspec.md`: para cada CA, como o Vigia prova na prática, com o ambiente que existe.
- Microtasks no formato `- [ ] TK-01 (CA-01, CA-02) [repo] <o que fazer>`, na ordem de execução. Cada uma cabe em um commit e deixa o projeto funcionando; todo CA tem ao menos uma. Acima de 10, sugira dividir a task.
