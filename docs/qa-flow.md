# QA Flow: QA de tasks já em homologação

Para quando a task **já foi desenvolvida** e só falta validar. Não há PRD, arquitetura, design, código ou release: só o Orchestrator, um agente de QA, o leitor e um portal apontando para o sistema.

```
 ClickUp ──/qa-flow id──▶ Regente · QA ──ask──▶ Vigia · QA ──▶ Portal <Projeto>
   (lê a task)              │ abre o fichário       │ plano → testes → roteiro → relatório
                            │ QA-<id>               ▼
                            ▼                 notas no FACTORY READER (ao vivo)
                  feedback final (1 por task)
```

## Peças
| Peça | Função |
|---|---|
| **Regente · QA** (você) | Lê a task, abre o fichário, despacha o Vigia e entrega **um único feedback** por task. Não testa e não narra. |
| **Vigia · QA** (role `QA Flow Tester`) | Escreve o plano, testa no portal **em silêncio**, atualiza o status de cada caso, escreve roteiro manual e relatório. Reiniciado ao trocar de task. |
| **FACTORY READER** | Onde você acompanha: plano com status ao vivo, roteiro manual e relatório. |
| **Portal `<Projeto>`** | O sistema sob teste, conectado ao Vigia. |
| `~/.qa-flow/<projeto>/` | `qa.conf` (URL, tipo de ambiente, credenciais; `chmod 600`), `QUEUE.md` e, por task, `task.md` e `evidence/`. |

## Primeiro uso: `/qa-setup`
Roda num terminal Maestro do workspace do projeto e pergunta, uma vez:
1. nome do projeto e **URL** do sistema;
2. tipo de ambiente: `homolog` ou `producao-autorizada` (se a URL não parecer homologação, exige autorização explícita);
3. **login e senha** de um usuário de teste, ou "vou logar manualmente";
4. (opcional) lista do ClickUp.

Cria `qa.conf`, o role, o `Vigia · QA`, o FACTORY READER e o portal do sistema (ligado ao Vigia), faz o login e valida com um teste curto. Credenciais ficam só no `qa.conf`: nunca em nota, chat, relatório ou screenshot.

## Dia a dia
| Comando | O que faz |
|---|---|
| `/qa-flow 17tqamfa9yw` | Testa a task. |
| `/qa-flow id1, id2, id3` | A primeira roda agora; as demais seguem em fila, uma por vez. A sua validação manual não trava a próxima. |
| `/qa-flow` | Mostra a fila. |
| `/qa-flow done <id>` | Você validou e aprovou. |
| `/qa-flow redev <id>` | Devolve o texto de redev (acrescentando o que você relatar). |

## O que acontece por task
1. O Orchestrator lê o ClickUp (descrição, comentários, anexos, subtasks; se for redev, também a task original) e abre o fichário `QA-<id>`.
2. O Vigia **escreve o plano antes de testar** (`02-PLANO-IA`): casos `CT-NN` com passos, esperado, origem (critério, comentário, redev ou `inferido`) e status `⏳`.
3. Testa em silêncio e atualiza a coluna Status: `✅ PASS`, `❌ FAIL`, `⛔ BLOCKED`, `⚠ INTERMITENTE`. Você acompanha no leitor.
4. Escreve o **roteiro manual** (`03-ROTEIRO-MANUAL`, com `☐` por passo) e o **relatório** (`04-RELATORIO`).
5. O Orchestrator confere e manda o feedback final: veredito (`ai-approved` ou `ai-failed`), contagem pass/fail/blocked, perguntas em aberto, onde ver e dados de teste deixados no ambiente. Se `ai-failed`, já vem o texto de redev.
6. Você testa o roteiro manual e roda `/qa-flow done <id>`, ou relata o problema e recebe o redev.

## Notas do fichário `QA-<id>`
| Nota | Conteúdo |
|---|---|
| `01-TASK` | Texto literal da task, comentários e subtasks |
| `02-PLANO-IA` | Plano de teste com status por caso (ao vivo) |
| `03-ROTEIRO-MANUAL` | Passo a passo para o humano |
| `04-RELATORIO` | Veredito, resultados, observações, dados criados e texto de redev |

## Texto de redev
```
Descrição
Passos para reproduzir
Resultado esperado
Resultado obtido
Critérios de aceite
Observação
Cenário: <título da task> (<id>)
```
Um problema por bloco, reproduzível por quem não viu o teste, sem opinião de implementação.

## Regras
- **Nunca** altera status, comentários ou campos no ClickUp.
- Testa só no ambiente do `qa.conf`. Em produção, só cria ou altera dados `QA-<id>` em estado que **não afete usuários reais** (regra inativa, rascunho) e não mexe em registros que não criou.
- Não inventa critério: o que a task não define vira pergunta em aberto.
- O Orchestrator não testa; só o Vigia.

## Já tem a fábrica completa?
Funciona também: aponte `QA_AGENT` e `QA_PORTAL` do `qa.conf` para o Vigia e o portal existentes. O `/qa-setup` avisa quando detecta a fábrica.
