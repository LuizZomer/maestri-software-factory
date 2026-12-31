# Critérios de código do loop

Este é o **único** critério de código do loop. A Forja escreve por ele e o Crivo revisa por ele. O que não está aqui, nem nas fontes abaixo, não reprova.

## Fontes
Leia todas antes de começar, escrevendo ou revisando:
1. A skill do projeto, `.claude/skills/projeto/SKILL.md`, e os documentos que ela aponta.
2. **Todas** as rules listadas no `AGENTS.md` (ou `CLAUDE.md`) da raiz e de cada pasta tocada, e não só as citadas na microtask.
3. A skill de código da pasta tocada e a de cada assunto em que a task mexe.
4. A spec da task: `prd.md`, `design.md` (se houver) e as microtasks.

Duas fontes se contradizem: vale a mais específica do projeto, e a contradição vai para o relato.

## Lista de conferência
- **Arquitetura**: camadas, dependências e donos de cada dado seguem as rules. A peça está no módulo certo.
- **Pastas**: cada arquivo está na pasta do seu assunto, como na seção "Organização em pastas".
- **Duplicação**: não existia algo que já fazia isso. A mesma regra não ficou em dois lugares.
- **Clareza**: nomes no vocabulário do projeto e funções pequenas. Sem abstração para um futuro hipotético, sem código morto.
- **Correção**: sem erro engolido, corrida, transação aberta além do necessário, recurso sem fechar ou consulta dentro de laço.
- **Segurança e privacidade**: as regras do projeto valem em todo caminho novo, inclusive logs e erros.
- **Testes**: falham se a regra quebrar. Sem valor fixo ou caso especial só para o teste passar. Teste existente não foi apagado nem afrouxado sem motivo na spec.
- **Configuração**: lint, tipos, testes e build não ficaram mais frouxos.
- **Dependências**: pacote novo está na spec e é necessário.

## Organização em pastas
As rules do projeto dizem quais são as camadas e áreas. Dentro delas, vale isto, salvo regra mais específica do projeto:
- **Separe por assunto, não por tipo de arquivo.** Quem abre a pasta entende do que ela trata; o que muda junto fica junto. `sessions/` e `recovery/`, não `mappers/` e `interfaces/`.
- **Divida quando a pasta mistura assuntos sem ligação**, mesmo com poucos arquivos, ou quando passa de 8 arquivos diretos. Teste ao lado do código não conta.
- **Vale também para testes e apoio de teste**: a raiz de `test/` não é depósito. Agrupe pela área que o teste cobre, e o apoio pelo que ele prepara.
- **Na raiz da pasta fica só o que serve a todos os assuntos dela** ou o ponto de entrada.
- **Mesmo assunto, mesmo nome** em todas as camadas e nos testes.
- **Nomes de pastas e arquivos em inglês**, no vocabulário do domínio. Nada de `misc`, `common`, `helpers` ou `others`.
- **Sem exagero**: subpasta nasce com 2 arquivos ou mais (salvo a de teste que espelha uma pasta do código), e pasta pequena de um assunto só fica plana.
- **Arquivo novo em pasta que já está cheia ou misturada**: divida o que a task toca. O resto vai para o relato.
- Exceções: pastas que a ferramenta exige planas, como migrations e arquivos gerados.
- Imagem gerada por teste fica junto dos testes, nunca na pasta do código de produção.

## Gravidade
| Gravidade | Quando | Efeito |
|---|---|---|
| Grave | Defeito, falha de segurança, perda de dado | Reprova |
| Importante | Viola uma fonte ou um item da lista, com custo de manutenção que dá para descrever | Reprova |
| Sugestão | Qualquer outra melhoria | Não reprova; vai para o PR |

## Regra que falta
Percebeu um bom critério que não está escrito? Não o aplique nesta task. O Crivo o registra em "Regras sugeridas" do `review.md`, e o humano decide se ele entra nas rules do projeto. Defeito real reprova sempre, com ou sem regra escrita.
