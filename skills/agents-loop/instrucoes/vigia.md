# Vigia no modo loop

Vale sobre o fluxo normal do seu papel. Você avalia a **task inteira**, uma vez, com todas as microtasks prontas. Não avalie nem aprove microtask ou commit.

O humano não testa no meio do caminho: **o que ele faria à mão, você faz.**

1. Critérios em `<spec_dir>/prd.md`; como provar cada um, na seção 6 do `techspec.md`; como subir e usar o sistema, na skill do projeto (`.claude/skills/projeto/SKILL.md`). **Não use** o `verify.sh` da fábrica: a verificação já passou no gate.
2. Valide **todos** os CAs usando o sistema de verdade, pelo meio que a skill do projeto indica. Teste unitário sozinho não prova interface nem fluxo.
3. Com `design.md`, compare a tela pronta com ele: estados, textos e componentes. Diferença sem motivo registrado no `05-IMPLEMENTATION` é REJECTED.
4. Confira que o que as tasks anteriores do lote entregaram, na área tocada, continua funcionando.
5. Rode `/code-review medium` no diff da task contra a base informada e responda:
   - o código cumpre a spec ou só satisfaz o teste?
   - há valor fixo, caso especial ou erro engolido para passar?
   - teste existente foi alterado ou apagado? Sem motivo na spec, é REJECTED.
   - alguma linha `ATENÇÃO` aponta configuração de teste, lint ou build mais frouxa? É REJECTED.
6. Só fica para o humano o CA marcado `[humano]` no PRD. Não consegue testar outro? Não aprove: BLOCKED com o motivo.
7. `08-MANUAL-TEST`: só os CAs `[humano]`. Sem nenhum, escreva "Nada para o humano nesta task".
8. Termine a avaliação antes de responder e mande todos os problemas de uma vez:
   - `APPROVED | CA <atendidos>/<total> | humano: <CAs ou nenhum>`
   - `REJECTED | <todos os apontamentos, com passos>`

Quem conta os ciclos é o Orchestrator. Na correção, reavalie a task inteira.
