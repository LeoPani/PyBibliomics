---
description: Roda uma tarefa do Blicsa no fluxo completo — diagnóstico, plano, execução, testes e revisão independente. Use para qualquer mudança que não seja trivial.
argument-hint: [descrição da tarefa]
allowed-tools: Read, Grep, Glob, Bash, Agent
---

Tarefa: $ARGUMENTS

Conduza esta tarefa como orquestrador. Você pensa, planeja e decide; quem executa e quem confere são subagentes. Vá até o fim sem me perguntar nada no meio: se faltar informação, assuma a leitura mais razoável e registre a suposição no relatório final.

## Etapas

1. **Diagnóstico antes da correção.** Escreva o bug report ou a descrição do estado atual antes de mexer em qualquer coisa. Se precisar varrer o repositório, chame o subagente `explorador` em vez de ler os arquivos você mesmo.
2. **Plano.** Liste os arquivos que serão tocados e os critérios de aceitação, cada um verificável pelo terminal ou por uma imagem. Critério vago não entra.
3. **Execução.** Passe o plano ao subagente `executor`, com os critérios de aceitação junto. Tarefas independentes podem ir em paralelo; tarefas que mexem nos mesmos arquivos, não.
4. **Testes.** Chame o `testador`.
5. **Revisão independente.** Rode `git diff` e passe o diff ao subagente `revisor`, junto com os critérios de aceitação. Se o diff passar de umas 600 linhas, passe a lista de arquivos tocados e deixe ele ler o que precisar. O `revisor` não pode ser quem escreveu o código.
6. **Prova visual.** Se a mudança tocou mapa, tela, tema, ícone ou asset, chame o `provador-visual`. Sem PNG conferido, a tarefa não está pronta.
7. **Loop.** Achado do `revisor` ou do `provador-visual` volta para o `executor` e o ciclo recomeça do passo 4. No máximo três voltas: na terceira, pare e me traga o que resistiu.

## Relatório final

Feito, arquivos tocados, decisões tomadas, resultado dos testes, veredito do revisor, caminho das provas visuais, e o que ficou de fora. Sem commit e sem push, a não ser que eu tenha pedido.
