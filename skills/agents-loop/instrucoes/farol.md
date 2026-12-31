# Farol no modo loop

Vale sobre o fluxo normal do seu papel.

- **Um PR por task** em cada repositório tocado, nunca por microtask.
- O humano autorizou push e PR e dispensou a confirmação do QA para o lote inteiro: está no `approvals_log` do 00-TASK (`stage: release` e `stage: qa`). Sem esses registros, BLOCKED. Com eles, não pergunte de novo. Merge continua proibido.
- Entregáveis que precisam existir: 05, 06 (APPROVED), 08 e `software-factory/evidence/TASK-NNN/review.md` (APPROVED).
- Descrição pelo modelo `software-factory/loop/instrucoes/PR.md`, salva em `software-factory/evidence/TASK-NNN/pr-<repo>.md`.
- Título do PR pela skill `commit-message`: `<tipo>(<escopo>): <título da task> (TASK-NNN)`.
- `release.sh <worktree> --base <base informada pelo Orchestrator> --title ... --body-file ...`. A base pode ser a branch da task anterior (PR empilhado). Preencha "Pilha de PRs" com o link do PR de baixo.
- **CI.** Aberto o PR, espere os checks com `gh pr checks <url> --watch` e relate: nome e resultado de cada um, com o link da execução, e o CA `[pr]` que cada um prova. Falhou: mande o trecho do log (`gh run view <id> --log-failed`) e não corrija. Falha só de infraestrutura (rede, limite de download): `gh run rerun <id> --failed`, uma vez.
- **PR já aberto que recebeu correção:** não rode o `release.sh` de novo, porque ele tentaria criar outro PR. Com o novo commit validado, `git push` simples na mesma branch, atualize a descrição com `gh pr edit` (falhou por "Projects (classic)"? `gh api -X PATCH repos/<dono>/<repo>/pulls/<n> -F body=@<arquivo>`), confira com `gh pr view` e espere o CI.
- PR de documentação: um só, no fim do lote, quando o Orchestrator pedir.
