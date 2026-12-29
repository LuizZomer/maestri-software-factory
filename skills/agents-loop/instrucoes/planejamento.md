# Planejamento de uma task (Lumen e Girder)

O entregável é **arquivo** na pasta da task em `docs/tasks`, não nota do Maestri. É a única exceção à regra de não editar arquivos de repositório. Quem vai executar não poderá fazer perguntas: escreva para isso.

## Lumen: `prd.md`
- Um comportamento por critério de aceitação (CA), testável.
- Marque `[humano]` só o CA que um agente não consegue testar. O resto será testado sem o humano.
- Dúvida sem resposta: `[PENDENTE]` na seção 8. Enquanto houver uma, a task não entra no loop. Não presuma regra de negócio.
- Preencha `depende_de` e `repos` no cabeçalho.
- Não escreva `status: aprovado`. O Orchestrator faz isso depois da resposta do humano.

## Girder: `techspec.md` e `microtasks.md`
- Base: `prd.md` aprovado, o código em `origin/<base>` e a skill do projeto (`<repo>/.claude/skills/projeto/SKILL.md`).
- Seção 6 do `techspec.md`: para cada CA, como o Vigia prova na prática, com o ambiente que existe.
- Microtasks no formato `- [ ] TK-01 (CA-01, CA-02) [repo] <o que fazer>`, na ordem de execução. Cada uma cabe em um commit e deixa o projeto funcionando; todo CA tem ao menos uma. Acima de 10, sugira dividir a task.
