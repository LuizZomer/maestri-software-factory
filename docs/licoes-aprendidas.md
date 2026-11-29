# Lições aprendidas (já incorporadas ao protocolo)

| Problema | Regra |
|---|---|
| `maestri role write` reinicia todos os agentes daquele role e derrubou um QA no meio | Só altere o role de um agente **livre**; instruções pontuais vão por `maestri ask` |
| `--raw "/clear\n"` caiu num prompt de atualização e rodou `npm i -g` | Para reiniciar um agente: `maestri recruit --preset ... --replace`. Nunca simule teclas |
| `pkill -f <padrão>` matou o próprio shell (o padrão estava na linha de comando) | Use pidfile ou `pgrep -f "[x]..."` |
| O Maestri troca "/" por "-" nos nomes de nota | Use `TASK-NNN-01-PRD`, `TPL-01-PRD` |
| `maestri connect A B --note` aplica o tipo aos dois lados | Não passe `--note`/`--fichario` ao ligar nota↔agente |
| Agente trava em pedido de permissão sem ninguém ver | Monitor no Orchestrator + `--add-dir` nos presets + screenshots em `./shots` |
| Agentes liam `.env` e o classificador bloqueava | Banco via `docker exec ... psql` e login via seed, documentados no §6.1 do protocolo |
| Container/Vite não recarregam ao trocar branch no WSL | Reiniciar a API e o front depois de trocar de branch, e conferir 200/401 |
| Documentação foi para `docs/` no repositório de código | Documentação **só** no repositório de docs; nada de arquivos de trabalho nos repositórios |
| Canvas poluído depois do merge | `/agents-flow merged` + `cleanup-task.sh`; portais sempre com `TASK-NNN` no nome |
| Interpretação errada de um bug ("layout inicial") | Ver os GIFs quadro a quadro antes do PRD; o Orchestrator questiona a interpretação |
| Plano de teste manual existia só no chat | Todo plano manual vira a nota `TASK-NNN-08-MANUAL-TEST` antes de ser enviado |
