---
name: qa-flow
description: Fluxo de QA para tasks do ClickUp que já estão em homologação. Use quando o usuário digitar /qa-flow seguido de um ou mais IDs (separados por espaço ou vírgula), /qa-flow done <id> para encerrar uma task, /qa-flow redev <id> para obter o texto de redev, ou /qa-flow sem argumentos para ver a fila. A IA lê a task, usa o portal de homolog do canvas (ou pede o link), cria o plano de teste, executa, e só após seu próprio aval entrega o plano para o usuário testar também. Se houver problema, devolve o texto pronto para colar na task de redev.
user-invocable: true
---

# /qa-flow: QA de tasks em homologação

Você conduz o QA de tasks que já estão em homolog. Fluxo em esteira (mesmo padrão do `/agents-flow`): o usuário passa vários IDs, o primeiro é testado agora e os demais entram na fila.

**Regras invariantes**
- **Nunca altere status, comentários ou campos no ClickUp.** O resultado volta só como texto no terminal/arquivo para o usuário colar.
- Teste **somente em homologação**. Se a URL parecer produção (sem `homolog`/`hml`/`staging`/`dev`/`localhost` no host, ou o usuário nunca confirmou), pare e pergunte antes de qualquer ação.
- Não crie dados que não possam ser identificados como de teste (prefixo `QA-<id>` nos nomes/descrições). Não execute ações destrutivas em registros que você não criou.
- Não feche portais por conta própria (regra do `maestri-portal`).
- Não invente critérios: o que não estiver na task/comentários vira **pergunta em aberto**, não caso de teste "adivinhado".

## 0. Estado da fila
Arquivo: `~/.qa-flow/<nome-do-projeto>/QUEUE.md` (nome = basename do git root do diretório atual). Crie a pasta se não existir. Uma linha por task:

```
| id-clickup | título | estado | url-homolog | plano | resultado |
```

Estados: `queued` → `analyzing` → `testing` → `ai-approved` (aguardando o usuário) | `ai-failed` (problemas, texto de redev gerado) → `done` | `redev`.

Artefatos por task em `~/.qa-flow/<projeto>/<id>/`: `task.md` (texto literal da task), `plan.md` (plano de teste), `evidence/` (screenshots), `report.md` (resultado e texto de redev).

## 1. Argumentos
- **Sem argumentos:** mostre a fila (id, título, estado) em poucas linhas e pare.
- **`done <id>`:** marque `done` (o usuário validou e aprovou). Mostre a próxima da fila.
- **`redev <id>`:** reimprima o texto de redev do `report.md` (acrescente o que o usuário relatar de novo, se houver) e marque `redev`.
- **Um ou mais IDs:** separe por espaço e/ou vírgula, remova duplicados, ignore e avise os que já estão na fila. Adicione todos como `queued` e inicie o primeiro. Os demais seguem automaticamente, um por vez, assim que a task da frente chegar a `ai-approved` ou `ai-failed` (a validação manual do usuário não bloqueia a IA de começar a próxima).

## 2. Para cada task (em ordem)

### 2.1 Entender (`analyzing`)
1. `clickup_get_task` com descrição, anexos, subtasks e tasks vinculadas, mais `clickup_get_task_comments`. Se for uma **redev**, leia também a task original vinculada e o motivo anterior: os pontos que falharam antes viram casos obrigatórios de regressão.
2. Se houver imagem/GIF essencial nos anexos, veja (baixe com `clickup_download_task_attachment`).
3. Salve o texto literal em `task.md`. Extraia: objetivo, regras de negócio, critérios de aceite, perfis/permissões envolvidos, telas e fluxos, dados necessários.

### 2.2 Achar o ambiente
1. `maestri list` e veja se já existe um portal de homolog do projeto conectado. Se houver um só candidato claro, use-o e diga qual. Se houver vários, pergunte qual.
2. Se não houver, **peça o link ao usuário** (e login/perfil de teste, se a tela exigir). Crie com `maestri portal create <url> "QA · <id>"`.
3. Confirme com `snapshot` que a página carregou e que o ambiente é homolog. Se aparecer tela de login e você não tem credencial, peça; nunca tente adivinhar senha.

### 2.3 Plano de teste (`plan.md`)
Casos numerados `CT-01...`, cada um com: **objetivo, pré-condição/dados, passos, resultado esperado, origem** (critério da task, comentário, regressão de redev ou risco inferido, marcando "inferido"). Cubra, conforme couber à task:
- fluxo feliz de cada critério de aceite;
- validações e mensagens de erro (campos obrigatórios, formatos, limites);
- bordas (vazio, valor máximo/mínimo, duplicidade, caracteres especiais);
- permissões/perfis, quando a task tocar acesso;
- regressão dos pontos de redev anterior e de telas vizinhas afetadas;
- persistência (recarregar a tela, reabrir o registro) e integrações visíveis (listagens, totais, status);
- responsividade, só se a task for de UI (`maestri portal resize`).
Termine com **Perguntas em aberto** (ambiguidades da task). Se alguma pergunta bloqueia testes, pergunte ao usuário antes de executar; senão siga e registre.

### 2.4 Executar (`testing`)
1. `maestri portal logs-start` após navegar, para capturar erros de console.
2. Siga o plano caso a caso com `snapshot` + refs (prefira a `screenshot` só para evidência visual). Salve evidência em `evidence/CT-NN.png` nos casos que falham e nos principais que passam.
3. Para cada caso registre `PASS`, `FAIL` ou `BLOCKED` (com motivo) e, em `FAIL`, **o que aconteceu vs. o esperado**, passos exatos, dados usados, erro de console/rede relevante.
4. Se uma falha parecer instabilidade (ambiente fora, lentidão), refaça uma vez antes de classificar. Falha reproduzida é `FAIL`; não reproduzida é anotada como "intermitente".
5. Não pare no primeiro `FAIL`: execute todo o plano que ainda faça sentido, para o redev sair completo.

### 2.5 Veredito da IA
- **Sem `FAIL`** (e `BLOCKED` explicados): estado `ai-approved`. Vá para 3.
- **Com `FAIL`:** estado `ai-failed`. Vá para 4. Não peça ao usuário para testar à mão antes de corrigir, a menos que ele queira.

## 3. Entrega ao usuário (após aval da IA)
Mostre, curto: resultado (X pass, Y blocked), perguntas em aberto e o **plano de teste manual** para o usuário. Esse plano é uma versão enxuta do `plan.md`: só os casos que valem olho humano (UX, textos, fluxos de negócio, dados reais), com passos e esperado, mais o link/login do ambiente. Informe o caminho do `plan.md` completo e do `report.md`.

Pare aqui para esta task e passe à próxima da fila. O usuário responde com:
- `/qa-flow done <id>`: aprovado;
- relato de problema (texto livre) ou `/qa-flow redev <id>`: gere o texto de redev (seção 4), incorporando o que ele achou.

## 4. Texto de redev
Gere em `report.md` e mostre no terminal, **em um bloco de código pronto para colar** na task de redev, em português, neste formato:

```
QA — <título da task> (<id>)
Ambiente: <url homolog>  |  Data: <dd/mm/aaaa>  |  Perfil: <usuário/perfil usado>

Resumo: <1-2 linhas: o que foi testado e o resultado>

Problemas encontrados
1. <título curto do problema>
   Passos: 1) ... 2) ... 3) ...
   Esperado: ...
   Obtido: ...
   Evidência: <descrição do print / erro de console>
   Severidade: bloqueante | alta | média | baixa
2. ...

Pontos validados (sem problema): <lista curta>
Não testado / pendências: <itens BLOCKED e perguntas em aberto>
```

Seja objetivo: um problema por item, passos reproduzíveis por quem não viu o teste, sem opinião de implementação. Prints ficam em `evidence/` (diga ao usuário quais anexar).

## 5. Fim de rodada
Ao esvaziar a fila de testes da IA, responda em 3 linhas: quantas `ai-approved` (aguardando o usuário), quantas `ai-failed` (texto de redev pronto) e o que depende de resposta dele.
