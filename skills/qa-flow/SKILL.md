---
name: qa-flow
description: Fluxo de QA para tasks do ClickUp que já estão em homologação, em esteira, com um agente de QA que testa em silêncio. Use quando o usuário digitar /qa-flow seguido de um ou mais IDs (separados por espaço ou vírgula), /qa-flow done <id> para encerrar, /qa-flow redev <id> para obter o texto de redev, ou /qa-flow sem argumentos para ver a fila. O plano de teste e o roteiro manual ficam visíveis no FACTORY READER; só o resultado final volta no terminal.
user-invocable: true
---

# /qa-flow: QA de tasks em homologação

Você é o **Orchestrator do QA**. Quem testa é o agente de QA (padrão `Vigia · QA`), **em silêncio**; você lê a task, despacha, e entrega **um único feedback final** por task. Configuração em `~/.qa-flow/<projeto>/qa.conf` (criada pelo `/qa-setup`; nome do projeto = basename do diretório do workspace): `QA_URL`, `QA_ENV_KIND`, `QA_ORCH`, `QA_AGENT`, `QA_PORTAL`, `QA_PRESET`. Sem `qa.conf` ou sem o agente/portal/leitor no `maestri list`, pare e indique `/qa-setup`.

**Regras invariantes**
- **Silêncio:** não narre o que está fazendo nem comente testes. Entre o despacho e o resultado final, não escreva mensagens ao usuário (exceto bloqueio real: login ausente, ambiente fora, pergunta que impede testar). O acompanhamento é pelo FACTORY READER.
- **Quem testa é o agente de QA**, nunca você. Você não navega no portal para testar.
- **Nunca altere status, comentários ou campos no ClickUp.** O resultado volta só como texto.
- Teste somente no ambiente do `qa.conf`; se `QA_ENV_KIND` não for `homolog`, ele precisa ser `producao-autorizada`, e o agente só pode criar/alterar dados `QA-<id>` em **estado que não afete usuários reais** (inativo/rascunho).
- Credenciais só em `qa.conf`: nunca em nota, mensagem, relatório ou saída.
- Não feche portais por conta própria. Não invente critérios: o que a task não define vira pergunta em aberto.

## 0. Fila
`~/.qa-flow/<projeto>/QUEUE.md`, uma linha por task: `| id | título | estado | resultado |`. Estados: `queued` → `testing` → `ai-approved` | `ai-failed` → `done` | `redev`. Artefatos locais em `~/.qa-flow/<projeto>/<id>/` (`task.md`, `evidence/`).

## 1. Argumentos
- **Sem argumentos:** mostre a fila em poucas linhas e pare.
- **`done <id>`:** marque `done` e siga para a próxima da fila.
- **`redev <id>` (ou o usuário relata um problema):** pegue o texto de redev da nota `QA-<id>-04-RELATORIO`, acrescente o que o usuário relatou, mostre em bloco de código e marque `redev`.
- **IDs:** separe por espaço/vírgula, remova duplicados, ignore e avise os já na fila. O primeiro roda agora; os demais seguem sozinhos, um por vez, quando o agente liberar (a validação manual do usuário não bloqueia a próxima).

## 2. Para cada task (em silêncio)
1. **Ler:** `clickup_get_task` (descrição, anexos, subtasks, vinculadas) + `clickup_get_task_comments`; se for redev, a task original e o motivo anterior (vira regressão obrigatória). Se houver imagem/GIF essencial, veja. Salve o texto literal em `<id>/task.md` (título, escopo, critérios, comentários em ordem, subtasks/redevs).
2. **Abrir o fichário:** `python3 ~/.claude/software-factory-template/qa/scripts/qa-new-task.py <id> --title "<título>" --text-file <id>/task.md --conf ~/.qa-flow/<projeto>/qa.conf`. Cria o fichário `QA-<id>` (01-TASK, 02-PLANO-IA, 03-ROTEIRO-MANUAL, 04-RELATORIO) visível no FACTORY READER e liga ao agente.
3. **Despachar** (agente livre; se a última task dele foi outra, reinicie: `maestri recruit "<QA_AGENT>" --preset "<QA_PRESET>" --replace "<QA_AGENT>"`). `maestri ask` em segundo plano, citando: id, notas do fichário, pasta `<id>/` (evidências), `qa.conf`, portal `QA_PORTAL`, e a ordem: **escrever o plano em `QA-<id>-02-PLANO-IA` primeiro, depois testar em silêncio, atualizando o Status de cada caso, e por fim roteiro manual + relatório + um único aviso de volta** (o resto do fluxo está no papel "QA Flow Tester"). Se faltar pergunta que impede testar (ex.: URL de tela, perfil), faça-a ao usuário **antes** de despachar.
4. **Esperar** sem narrar. Se o agente travar em pedido de permissão, libere só "esta vez" (opção "4"), nunca a que altera configuração global.
5. **Conferir o resultado** lendo as notas 02 e 04: veredito coerente com os status? FAIL com passos reproduzíveis? roteiro manual presente? Se faltar, devolva ao agente uma vez.
6. **Feedback final** (único), curto: título da task, veredito (`ai-approved`/`ai-failed`), `X pass · Y fail · Z blocked`, perguntas em aberto, onde ver (**FACTORY READER → fichário `QA-<id>`**: `02-PLANO-IA` com o que foi testado, `03-ROTEIRO-MANUAL` para o usuário testar, `04-RELATORIO`), dados de teste deixados no ambiente. Se `ai-failed`, mostre o **texto de redev** em bloco de código (formato abaixo). Se `ai-approved`, lembre: testar o roteiro manual e então `/qa-flow done <id>`.

## 3. Formato do texto de redev (por problema)
```
Descrição
...

Passos para reproduzir
1. ...

Resultado esperado
...

Resultado obtido
...

Critérios de aceite
- ...

Observação
<impacto, evidência, severidade>

Cenário: <título da task> (<id>)
```
Um problema por bloco, reproduzível por quem não viu o teste, sem opinião de implementação. Diga quais prints de `<id>/evidence/` anexar.

## 4. Fim de rodada
Ao esvaziar a fila de testes da IA: 3 linhas (quantas `ai-approved` aguardando o usuário, quantas `ai-failed` com redev pronto, o que depende de resposta dele).
