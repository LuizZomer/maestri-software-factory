# Lições aprendidas (já incorporadas ao protocolo)

| Problema | Regra |
|---|---|
| `maestri role write` reinicia todos os agentes daquele role e derrubou um QA no meio | Só altere o role de um agente **livre**; instruções pontuais vão por `maestri ask` |
| `--raw "/clear\n"` caiu num prompt de atualização e rodou `npm i -g` | Para reiniciar um agente: `maestri recruit --preset ... --replace`. Nunca simule teclas |
| `pkill -f <padrão>` matou o próprio shell (o padrão estava na linha de comando) | Use pidfile ou `pgrep -f "[x]..."` |
| O Maestri troca "/" por "-" nos nomes de nota | Use `TASK-NNN-01-PRD` |
| `maestri connect A B --note` aplica o tipo aos dois lados | Não passe `--note`/`--fichario` ao ligar nota↔agente |
| Agente trava em pedido de permissão sem ninguém ver | Monitor no Orchestrator + `--add-dir` nos presets + screenshots em `./shots` |
| Agentes liam `.env` e o classificador bloqueava | Banco via `docker exec ... psql` e login via seed, documentados no §6.1 do protocolo |
| Container/Vite não recarregam ao trocar branch no WSL | Reiniciar a API e o front depois de trocar de branch, e conferir 200/401 |
| Documentação foi para `docs/` no repositório de código | Documentação **só** no repositório de docs; nada de arquivos de trabalho nos repositórios |
| Canvas poluído depois do merge | `/agents-flow merged` + `cleanup-task.sh`; portais sempre com `TASK-NNN` no nome |
| Interpretação errada de um bug ("layout inicial") | Ver os GIFs quadro a quadro antes do PRD; o Orchestrator questiona a interpretação |
| Plano de teste manual existia só no chat | Todo plano manual vira a nota `TASK-NNN-08-MANUAL-TEST` antes de ser enviado |

## Rodada 2 (Movair Portal)
| Problema | Solução |
|---|---|
| Diálogo de confiança do `--add-dir` do repo de docs travava Lumen, Prisma e Forja a cada reinício | `--add-dir` do repo de docs só no preset do Farol |
| Agentes pediam permissão para ler screenshots do Temp do sistema | `shot.sh` copia para `./shots` e imprime o caminho |
| Cores de nota inválidas (`gray`, `red`) quebravam a criação do fichário | `new-task.py` usa só cores válidas |
| Edição do board por substituição de texto caiu na tabela errada | `board.py` edita por seção/tabela |
| Protocolo afirmava "sem testes/sem auditoria" porque o checkout local estava em `main` | Setup e agentes verificam em `origin/<base>` |
| Orchestrator respondendo pesquisas laterais inflava o contexto dele | Consultor descartável (`recruit` → `ask` → `dismiss`) |
| Fichários por área só guardavam templates que já existem em disco | Removidos: templates só em `software-factory/templates/` |
| Layout do canvas desorganizado a cada fábrica nova | Partitura global `Software Factory` com zonas |
