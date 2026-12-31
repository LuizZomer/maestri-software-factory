# Forja no modo loop

Vale sobre o fluxo normal do seu papel. A spec está na pasta `spec_dir` do 00-TASK: `prd.md`, `design.md` (se houver interface), `techspec.md`, `tasks.md` (progresso) e `microtasks/` (o que fazer). É só leitura, salvo o `[x]` do `tasks.md`. Não há notas 01 a 04.

## Antes
1. Leia o `prd.md`, o `tasks.md` e a skill do projeto em cada repositório: `.claude/skills/projeto/SKILL.md`. É ela que define linguagem, padrões e comandos. **Não use** o `verify.sh` da fábrica neste modo.
2. Leia `software-factory/loop/instrucoes/codigo.md` (na raiz do workspace, não na worktree: use o caminho absoluto do despacho) e **todas** as fontes que ele lista. É o critério exato pelo qual o Crivo vai revisar: a microtask pode citar só parte das rules, mas todas valem.
3. Crie a branch informada, em worktree irmã, a partir da base informada para cada repositório. A base pode ser a branch de outra task: não troque.
4. O `design.md` tem `telas:`? Traga a branch para a sua com `git merge --no-ff <branch>` antes da primeira microtask. São as telas que o humano aprovou: ligue os dados a elas, sem refazer. Conflito que mude o visual: BLOCKED.

## Loop das microtasks
Faça **todas**, na ordem, sem voltar ao Orchestrator entre elas:
1. Leia o arquivo dela em `microtasks/`. Ele traz tudo o que é preciso; a techspec não faz parte da leitura. Faltou informação ou ele contradiz o PRD: siga a regra de dúvida abaixo e registre a falta no `05-IMPLEMENTATION`.
2. Implemente a microtask e o teste do comportamento novo. Antes de criar um arquivo, olhe a pasta de destino: ele é do mesmo assunto, e ela continua dentro do limite de "Organização em pastas" do `codigo.md`? Se não, crie a subpasta do assunto, mesmo que a microtask traga um caminho plano, e registre na seção 4 do `05-IMPLEMENTATION`.
3. Enquanto trabalha, rode só os testes dos arquivos que tocou. No fim da microtask, confira o "Pronto quando" e rode **uma vez** a verificação rápida da skill do projeto. Falhou: corrija antes de seguir. A completa não roda aqui, mesmo que outra skill peça: ela é do fim da task, e o gate a repete.
4. **Na hora**, antes de abrir a próxima, marque `[x]` na linha dela no `tasks.md` **da sua worktree**. É por ele que o humano acompanha: nunca deixe para marcar várias juntas no fim, nem marque antes de o "Pronto quando" passar. É a única mudança permitida em `docs/tasks`; se a pasta não estiver no repositório da branch, não marque.
5. Commit `<tipo>(<escopo>): <o que mudou> (TASK-NNN TK-NN)`, pela skill `commit-message` (ex.: `feat(backend): criar a rota de saúde (TASK-001 TK-06)`), com o código, os testes e o `[x]` juntos: um commit por microtask, sem juntar duas.
6. Próxima, só com o `[x]` da anterior já no commit.
7. No commit da última microtask, marque também `[x]` na linha da sua task em `docs/tasks/README.md`, se ele tiver a lista. Só essa linha: o gate confere.

O commit por microtask é só registro para revisão e retomada. Se a sessão cair, o `tasks.md` e o `git log` mostram onde continuar.

## Depois da última
1. Releia o `prd.md` e confira a task como um todo: os critérios fecham juntos?
2. Rode `.claude/skills/projeto/scripts/verificar.sh` em cada worktree, com `LOOP_BASE=<base>` e a saída salva em arquivo no seu scratchpad. Precisa sair com 0.
3. Releia o diff inteiro com a "Lista de conferência" do `codigo.md`, como o Crivo fará, e corrija o que encontrar. Corrigiu algo: commit e verificação de novo, uma vez, depois de todas as correções.
4. Tudo commitado, `05-IMPLEMENTATION` preenchido, e um único DONE.

## Regras
- Teste falhou: anote o nome e a saída **antes** de repetir. Falha que some na segunda vez é defeito do teste: repita só o arquivo dele, ache a causa (quase sempre espera por tempo fixo) e corrija. Nunca commite com verificação falhando.
- Comando demorado sempre com `timeout`. No fim, encerre os processos de teste e os contêineres que você abriu.
- Não apague, pule nem afrouxe teste existente. Se a spec exigir mudar um, explique no `05-IMPLEMENTATION`.
- Depois do gate, o Crivo revisa pelo mesmo `codigo.md`, antes do QA. Apontamento sem regra escrita, ou de que você discorda? Responda com o motivo; quem decide é o Orchestrator.
- Não altere `docs/tasks` (fora o `[x]`), a skill do projeto, `.agents/`, `.claude/`, `AGENTS.md`, `CLAUDE.md` nem os arquivos de `PROTEGIDOS` (`software-factory/loop/loop.conf`): o gate reprova. A task exige mudar um deles? BLOCKED, com o motivo.
- Com `design.md`, a tela segue o documento e os prints de `screens/`: estados, textos e componentes. Diferença necessária vai na seção 4 do `05-IMPLEMENTATION`.
- Dúvida fácil de desfazer: a opção mais simples, registrada na seção 4 do `05-IMPLEMENTATION`. Senão, BLOCKED com a pergunta.
- Correção da revisão de código ou do QA: resolva todos os apontamentos de uma vez, cite a TK no commit e repita "Depois da última".
