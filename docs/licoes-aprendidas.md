# Lições aprendidas (já incorporadas ao protocolo)

| Problema | Regra |
|---|---|
| `maestri role write` reinicia todos os agentes daquele role e derrubou um QA no meio | Só altere o role de um agente **livre**; instruções pontuais vão por `maestri ask` |
| `--raw "/clear\n"` caiu num prompt de atualização e rodou `npm i -g` | Para reiniciar um agente: `maestri recruit --preset ... --replace`. Nunca simule teclas |
| `pkill -f <padrão>` matou o próprio shell (o padrão estava na linha de comando) | Use pidfile ou `pgrep -f "[x]..."` |
| O Maestri troca "/" por "-" nos nomes de nota | Use `TASK-NNN-01-PRD` |
| `maestri connect A B --note` aplica o tipo aos dois lados | Não passe `--note`/`--fichario` ao ligar nota↔agente |
| Agente trava em pedido de permissão sem ninguém ver | Monitor no Orchestrator + `--add-dir` nos presets + screenshots em `./shots` |
| Agentes liam `.env` e o classificador bloqueava | Banco via `docker exec ... psql` e login via seed, documentados em `protocol/ambiente.md` |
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

## Rodada 3 (QA Flow, e-commerce em produção)
| Problema | Solução |
|---|---|
| Portal aberto no canvas, mas `maestri portal` dizia "No portal named" | O portal precisa estar **conectado** ao terminal que o usa; conferir em `maestri list` antes de testar |
| O QA narrava cada passo e poluía o contexto do Orchestrator | Testes em silêncio pelo agente de QA; acompanhamento por notas no leitor e um único feedback final |
| Plano de teste só existia no chat | `02-PLANO-IA` é escrito **antes** de testar e o status de cada caso é atualizado na nota |
| Teste em produção podia afetar pedidos reais | Registros `QA-<id>` sempre inativos/rascunho; autorização de produção registrada no `qa.conf` |
| Clique no switch "Regra ativa" não pegou e a regra seguiu ativa | Depois de clicar em toggles, **ler o estado** (`aria-checked`) antes de salvar |
| Dois cliques no mesmo seletor abriram e fecharam a lista | Um clique por vez; confirmar o resultado com `snapshot`/screenshot |
| Botão de confirmação de modal não respondia ao `click()` via JavaScript | Clicar pela ref ou por coordenadas |
| Logs de console vinham vazios | `logs-start` zera a cada navegação; reiniciar após cada `navigate` ou tratar CT de console como inconclusivo |
| FACTORY READER parou e as notas novas não apareciam | Conferir `curl localhost:8765/api/tree` e reiniciar com `reader/start.sh` |
| Nome do projeto vazio quando o diretório não era repositório git | Usar o basename do diretório do workspace, não o git root |
| `gh pr edit` falha com o aviso de Projects (classic) | Editar título e descrição pela API: `gh api -X PATCH repos/<org>/<repo>/pulls/<n>` |
