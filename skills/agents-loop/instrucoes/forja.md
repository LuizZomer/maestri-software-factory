# Forja no modo loop

Vale sobre o fluxo normal do seu papel. A spec está na pasta `spec_dir` do 00-TASK: `prd.md`, `design.md` (se houver interface), `techspec.md` e `microtasks.md`, só leitura. Não há notas 01 a 04.

## Antes
1. Leia a spec inteira e a skill do projeto em cada repositório: `.claude/skills/projeto/SKILL.md`. É ela que define linguagem, padrões e comandos. **Não use** o `verify.sh` da fábrica neste modo.
2. Crie a branch informada, em worktree irmã, a partir da base informada para cada repositório. A base pode ser a branch de outra task: não troque.

## Loop das microtasks
Faça **todas**, na ordem, sem voltar ao Orchestrator entre elas:
1. Implemente a microtask e o teste do comportamento novo.
2. Rode a verificação rápida descrita na skill do projeto. Falhou: corrija antes de seguir.
3. Commit `TASK-NNN TK-NN: <o que mudou>`.
4. Próxima.

O commit por microtask é só registro para revisão e retomada. Se a sessão cair, `git log` mostra onde continuar.

## Depois da última
1. Releia o `prd.md` e confira a task como um todo: os critérios fecham juntos?
2. Rode `.claude/skills/projeto/scripts/verificar.sh` em cada worktree, com `LOOP_BASE=<base>`. Precisa sair com 0.
3. Tudo commitado, `05-IMPLEMENTATION` preenchido, e um único DONE.

## Regras
- Não apague, pule nem afrouxe teste existente. Se a spec exigir mudar um, explique no `05-IMPLEMENTATION`.
- Não altere `docs/tasks`, a skill do projeto, `.agents/`, `.claude/`, `AGENTS.md`, `CLAUDE.md` nem os arquivos de `PROTEGIDOS` (`software-factory/loop/loop.conf`): o gate reprova. A task exige mudar um deles? BLOCKED, com o motivo.
- Com `design.md`, a tela segue o documento: estados, textos e componentes. Diferença necessária vai na seção 4 do `05-IMPLEMENTATION`.
- Dúvida fácil de desfazer: a opção mais simples, registrada na seção 4 do `05-IMPLEMENTATION`. Senão, BLOCKED com a pergunta.
- Correção de QA: resolva todos os apontamentos de uma vez, cite a TK no commit e repita "Depois da última".
