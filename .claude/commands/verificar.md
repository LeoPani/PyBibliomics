---
description: Verifica o que está no diff agora — testes mais revisão independente — sem implementar nada. Use antes de commitar ou quando quiser uma segunda opinião sobre uma mudança.
argument-hint: "[critérios de aceitação]"
allowed-tools: Read, Grep, Glob, Bash(git *), Agent
---

Critérios de aceitação, se eu tiver passado algum: $ARGUMENTS

Verifique o estado atual do trabalho. Não implemente nada, não corrija nada: só diga o que está certo e o que não está.

1. Rode `git status` e `git diff` (inclua `git diff --staged`) para ver o que mudou.
2. Chame o subagente `testador`.
3. Chame o subagente `revisor`, passando o diff e os critérios de aceitação acima. Se eu não tiver passado critérios, peça a ele que revise contra as regras do projeto.
4. Se o diff tocou mapa, tela, tema, ícone ou asset, chame o `provador-visual`.

No fim, junte tudo em um veredito só: pronto para commit, pronto com ressalvas, ou não pronto, com a lista de achados em ordem de gravidade e o `caminho:linha` de cada um.
