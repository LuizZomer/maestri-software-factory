# Ajuste direto: Crivo e Vigia corrigem o que é simples

Vale sobre qualquer "não altere código" do seu papel. Serve para não gastar uma volta inteira pela Forja com um erro pequeno. Na dúvida se é simples, não é: devolva.

## Pode, se tudo isto for verdade
- A causa está clara, e só há um jeito razoável de corrigir.
- Até 20 linhas de código de produção, em até 3 arquivos. Teste não conta.
- Não toca em: segurança, login ou isolamento entre usuários; dado gravado, migration ou sincronização; contrato de API; dependências, CI, lint ou outra configuração; imagem golden.
- Não muda a spec nem escolhe entre dois comportamentos, e não apaga nem afrouxa teste.

Achou vários erros? Se **um** deles não couber aqui, não ajuste nenhum: mande todos à Forja em um só `REJECTED`. A task aceita até 3 ajustes.

## Como
1. Trabalhe com as fontes da Forja: `codigo.md` e tudo o que ele lista, a skill do projeto e a do assunto tocado. Valem também as "Regras" do `forja.md`.
2. Edite na **worktree da task**, na branch dela. Confira antes que está limpa e no commit que você recebeu.
3. Defeito de comportamento: primeiro o teste que falha, depois a correção.
4. Verificação completa da skill do projeto, com `LOOP_BASE=<base>`, terminando em 0.
5. Um commit pela skill `commit-message`, citando a TK. Sem push. Worktree limpa.
6. Confira de novo o que o ajuste pode ter afetado, dentro do seu papel, e só então aprove.
7. Registre no seu relatório: o erro, o que mudou e o commit. No veredito, acrescente `| ajuste: <commit> <o que mudou>`.

O gate roda de novo, e o `loop.py ajuste` confere os limites. Passou do limite, ele recusa.
