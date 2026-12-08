---
name: qa-flow
description: Fluxo de QA para tasks do ClickUp que já estão em homologação, em esteira, com um agente de QA que testa em silêncio. Use quando o usuário digitar /qa-flow seguido de um ou mais IDs (separados por espaço ou vírgula), /qa-flow done <id> para encerrar (comenta um resumo do QA na task do ClickUp), /qa-flow redev <id> para obter o texto de redev, ou /qa-flow sem argumentos para ver a fila. O plano de teste e o roteiro manual ficam visíveis no FACTORY READER; só o resultado final volta no terminal.
user-invocable: true
---

# /qa-flow: QA de tasks em homologação

Você é o **Orchestrator do QA**. Quem testa é o agente de QA (padrão `Vigia · QA`), **em silêncio**; você lê a task, despacha, e entrega **um único feedback final** por task. Configuração em `~/.qa-flow/<projeto>/qa.conf` (criada pelo `/qa-setup`; nome do projeto = basename do diretório do workspace): `QA_URL`, `QA_ENV_KIND`, `QA_ORCH`, `QA_AGENT`, `QA_PORTAL`, `QA_PRESET`. Sem `qa.conf` ou sem o agente/portal/leitor no `maestri list`, pare e indique `/qa-setup`.

**Regras invariantes**
- **Silêncio:** não narre o que está fazendo nem comente testes. Entre o despacho e o resultado final, não escreva mensagens ao usuário (exceto bloqueio real: login ausente, ambiente fora, pergunta que impede testar). O acompanhamento é pelo FACTORY READER.
- **Quem testa é o agente de QA**, nunca você. Você não navega no portal para testar.
- **Nunca altere status ou campos no ClickUp, e não comente na task em nenhum momento, exceto o único comentário de resumo do `done <id>` (seção 1 e 5).** Fora disso o resultado volta só como texto.
- Teste somente no ambiente do `qa.conf`; se `QA_ENV_KIND` não for `homolog`, ele precisa ser `producao-autorizada`, e o agente só pode criar/alterar dados `QA-<id>` em **estado que não afete usuários reais** (inativo/rascunho).
- Credenciais só em `qa.conf`: nunca em nota, mensagem, relatório ou saída.
- Não feche portais por conta própria. Não invente critérios: o que a task não define vira pergunta em aberto.
- **Perguntas do usuário não são pesquisadas por você.** Se o usuário perguntar algo que exija pesquisa (código, regra de negócio, ClickUp, documentação, telas), não leia arquivos nem busque nada no seu contexto. Delegue a um subagente pela ferramenta Agent: `Explore` para código, `general-purpose` para ClickUp, docs ou o que misturar fontes. Rode em segundo plano para não travar a esteira. O brief deve trazer a pergunta literal, o print se houver (caminho do arquivo), os repositórios do workspace e a ordem de responder em até 10 linhas, citando `arquivo:linha` ou a fonte. Repasse ao usuário só a resposta, curta. Nunca use o `QA_AGENT` para isso, porque ele está testando. Exceções que você mesmo responde: estado da fila, do agente ou do fichário (`maestri check`, `maestri note read`) e decisões que o usuário toma (repasse ao agente de QA com `maestri ask`).

## 0. Fila
`~/.qa-flow/<projeto>/QUEUE.md`, uma linha por task: `| id | título | agente/portal | estado | resultado |` (ex.: `Vigia · QA / Portal Nykon`; com um segundo agente, `Vigia 2 · QA / Portal Nykon 2`). Não ponha o agente no título. Estados: `queued` → `testing` → `ai-approved` | `ai-failed` → `done` | `redev`. Artefatos locais em `~/.qa-flow/<projeto>/<id>/` (`task.md`, `evidence/`).

## 1. Argumentos
- **Sem argumentos:** mostre a fila em poucas linhas e pare.
- **`done <id>`:** monte o comentário de resumo (template na seção 5) a partir das notas `QA-<id>-02-PLANO-IA` e `04-RELATORIO`, **publique-o na task do ClickUp** com `clickup_create_task_comment` (carregue o schema com ToolSearch se preciso), marque `done` e siga para a próxima da fila. Sem pedir confirmação extra: o `done` já é a autorização. Se o comentário falhar, avise o usuário, mostre o texto em bloco de código para ele colar e marque `done` mesmo assim. Nunca coloque credenciais, URLs internas de evidência ou dados pessoais no comentário.
- **`redev <id>` (ou o usuário relata um problema):** pegue o texto de redev da nota `QA-<id>-04-RELATORIO`, acrescente o que o usuário relatou, mostre em bloco de código e marque `redev`.
- **IDs:** separe por espaço/vírgula, remova duplicados, ignore e avise os já na fila. O primeiro roda agora; os demais seguem sozinhos, um por vez, quando o agente liberar (a validação manual do usuário não bloqueia a próxima).

## 2. Para cada task (em silêncio)
1. **Ler:** `clickup_get_task` (descrição, anexos, subtasks, vinculadas) + `clickup_get_task_comments`; se for redev, a task original e o motivo anterior (vira regressão obrigatória). Se houver imagem/GIF essencial, veja. Salve o texto literal em `<id>/task.md` (título, escopo, critérios, comentários em ordem, subtasks/redevs).
2. **Abrir o fichário:** `python3 ~/.claude/software-factory-template/qa/scripts/qa-new-task.py <id> --title "<título>" --text-file <id>/task.md --conf ~/.qa-flow/<projeto>/qa.conf`. Cria o fichário `QA-<id>` (01-TASK, 02-PLANO-IA, 03-ROTEIRO-MANUAL, 04-RELATORIO) visível no FACTORY READER e liga ao agente. Para um **segundo agente** (ex.: `Vigia 2 · QA`), acrescente `--agent "<nome exato do agente>"` (sobrepõe `QA_AGENT` do conf). Registre agente/portal na coluna da fila.
3. **Despachar.** Antes de cada despacho, cheque o leitor: `curl -s localhost:8765/api/tree`; se falhar, rode `~/.qa-flow/<projeto>/reader/start.sh`. Agente livre; se a última task dele foi outra, reinicie: `maestri recruit "<QA_AGENT>" --preset "<QA_PRESET>" --replace "<QA_AGENT>"`). `maestri ask` em segundo plano ao agente da linha da fila, citando: id, notas do fichário, pasta `<id>/` (evidências), `qa.conf`, **qual portal usar** (o da coluna agente/portal; `QA_PORTAL` por padrão), e a ordem: **escrever o plano em `QA-<id>-02-PLANO-IA` primeiro, depois testar em silêncio, atualizando o Status de cada caso, e por fim roteiro manual + relatório + um único aviso de volta** (o resto do fluxo está no papel "QA Flow Tester"). Se faltar pergunta que impede testar (ex.: URL de tela, perfil), faça-a ao usuário **antes** de despachar. **Sempre pergunte também, antes de despachar, se o agente pode criar dados no ambiente para o roteiro manual** (ex.: "Posso criar dados de teste `QA-<id>` em <ambiente> para o roteiro manual?"), porque às vezes o ambiente não permite ou a criação poluiria uma homologação. Passe a resposta no despacho: `dados do roteiro: autorizado` ou `dados do roteiro: NÃO autorizado`.
4. **Esperar** sem narrar. Se o agente travar em pedido de permissão, libere só "esta vez" (opção "4"), nunca a que altera configuração global.
5. **Conferir o resultado** lendo as notas 02, 03 e 04: veredito coerente com os status? FAIL com passos reproduzíveis? roteiro manual presente? **Títulos do template exatos**: no 04 `## Veredito`, `## Resultado`, `## Problemas / Redev`, `## Dados de teste deixados`, `## Perguntas em aberto` e `## Rodada N` (reteste acrescenta rodada, não sobrescreve); no 03 `## Ambiente e pré-condições`, `## Dados preparados`, `## MT-NN — …`, `## Limpeza`. O roteiro do 03 também precisa estar **focado** (só o que vale olho humano, no máximo 6 blocos `MT-NN`), **detalhado** (link, ação, valor e esperado por passo) e com os **dados já preparados** no ambiente e listados. O 04 não traz roteiro. Se divergirem ou faltar algo, devolva ao agente (o leitor depende desses títulos).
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

## 5. Comentário de resumo no ClickUp (só no `done`)
Resumo curto, sem passo a passo (o detalhe fica no FACTORY READER). Texto em português, exatamente neste template, sem seções vazias (omita a linha se não houver conteúdo, ou escreva "Nenhum."):

```
✅ QA concluído: <título da task>

Resultado: <APROVADO | APROVADO COM RESSALVAS> · <X> pass · <Y> fail · <Z> blocked
Ambiente: <host de QA_URL> (<QA_ENV_KIND>) · Data: <AAAA-MM-DD>

O que foi testado
- <área/regra 1, em uma linha>
- <área/regra 2, em uma linha>
(máx. 8 itens, agrupando casos parecidos; sem IDs de CT)

Validado manualmente pelo responsável
- <resumo do roteiro manual executado, em 1 a 3 linhas>

Fora do escopo / não coberto
- <casos BLOCKED ou não testáveis e o motivo, em uma linha cada; "Nenhum.">

Observações
- <perguntas em aberto, achados sem severidade, dados de teste QA-<id> deixados no ambiente; "Nenhuma.">
```
Regras: `APROVADO COM RESSALVAS` quando houve `blocked` ou observação relevante; se foram feitos redevs antes, acrescente "Rodadas: N". O comentário é pós-validação humana (o `done` é do usuário), então não repita o veredito da IA como se fosse só dela.
