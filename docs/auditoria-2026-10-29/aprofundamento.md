# Aprofundamento científico e de preservação — 29/10/2026

Esta rodada complementa a auditoria inicial. A reprodução foi registrada em
`deep-before-tests.txt` antes das mudanças: 11 falhas e 5 controles aprovados.
São defeitos preexistentes na base auditada, não regressões introduzidas na rodada inicial.

## Diagnóstico registrado

| Gravidade | Cenário e esperado | Observado antes | Causa |
|---|---|---|---|
| Alta, resultado científico | Coautoria fracionada do exemplo das figuras 7–8 do manual VOSviewer 1.6.20: A1–A3 = 1,5 e A2–A4 = 1 | 0,8333 e 0,5 | Divisão pelo total de autores, em vez do total de outros autores |
| Alta, resultado científico | Excluir do mapa um terceiro autor/termo não altera a relação entre os dois restantes | O peso muda conforme o limiar de seleção | Denominador calculado depois da seleção de nós |
| Alta, preservação | Duas buscas concluídas no mesmo segundo mantêm seus próprios registros | Mesmo caminho, primeiro conteúdo sobrescrito | Nome baseado em segundos; escrita direta também deixa JSON parcial em falha |
| Alta, resultado científico | Referência Silva, 2020 com dois candidatos é ambígua | Vínculo para o último Silva do corpus | Dicionário sobrescreve candidatos com a mesma chave |
| Alta, resultado científico | DOI embutido resolve a obra correta; DOI de outra obra permanece sem casamento | DOI embutido ignorado e sobrenome/ano usado como substituto | Identificação forte não tem prioridade consistente |
| Média, resultado científico | DOI e URL do mesmo DOI em uma lista representam uma citação | Peso 2 para uma relação documental única | Deduplicação do texto bruto, sem deduplicar a obra resolvida |

Referências de método: [manual oficial do VOSviewer](https://www.vosviewer.com/documentation/manual_vosviewer_1.6.20.pdf),
pp. 34–35; [Perianes-Rodriguez, Waltman e Van Eck (2016)](https://arxiv.org/abs/1607.02452).
No método fracionado adotado, cada item distribui uma unidade entre os demais itens
distintos do documento. A seleção do mapa ocorre depois desse denominador. Isso
não equivale a garantir uma soma de pesos igual a um para o documento inteiro.

## Verificação adicional de contexto

A inspeção mostrou que o worker de busca usava o projeto ativo no momento de
terminar para gravar resultados, e que o worker de mapa publicava o grafo após o
layout sem verificar se o corpus/projeto ainda era o mesmo. A reprodução abaixo
será executada antes de alterar esse caminho. Trocar de projeto durante uma tarefa
não deve gravar resultados no projeto recém-aberto nem substituir seu mapa.

A reprodução de troca de projeto falhou antes da correção: o backlog de Destination
recebeu a busca iniciada em Origin (`deep-project-before.txt`).

## Contraste das relações, registrado antes da correção visual

Gravidade média: na imagem real de uma rede de quatro autores, as ligações pareciam
brancas sobre o papel. Os seis segmentos centrais das três redes de prova foram
medidos na captura: cinco não tinham qualquer pixel mais escuro que o papel na
vizinhança de 5 × 5; o sexto tinha diferença máxima de apenas 6/255. Os pesos e
as relações estavam no JSON, mas isso não tornava as relações legíveis.

Evidência anterior: `deep-visual-before-contrast`, incluindo coordenadas dos
segmentos e capturas. O payload usava RGBA com alpha 0,05/0,12 e espessura mínima
0,15 em redes não dirigidas. O bundle local usa composição WebGL premultiplicada.
A hipótese de causa é a combinação de alpha baixo, composição e linhas finas;
não é uma afirmação sobre todas as versões do Sigma. A correção será validada por
pixels e imagens no mesmo renderer, além da presença das arestas nos dados.




## Correções e decisões desta rodada

Foram corrigidos o denominador da contagem fracionada e sua dependência da seleção
de nós; nomes de buscas passaram a ser únicos e sua escrita, atômica. Citação direta
agora preserva os candidatos de identificadores duplicados, resolve DOI embutido e
variações de URL, recusa identificadores fortes incompatíveis e conta cada obra citada
uma única vez por documento. Um vínculo ambíguo não escolhe arbitrariamente o último
artigo. A correspondência por sobrenome e ano continua aproximada, mesmo quando
única no corpus; ela não oferece a precisão de um identificador persistente.

Contadores de referências resolvidas, não resolvidas, ambíguas, duplicadas e para o
próprio artigo ficam no grafo, no projeto salvo, nos metadados JSON do Sigma e no
histórico da análise. A interface ainda precisa de uma explicação por ligação para
que essa conferência seja fácil para uma pessoa sem conhecimento técnico.

A busca grava no projeto em que foi iniciada. Carregar um projeto invalida callbacks
de outro contexto e cancela tarefas pendentes; um layout concluído depois de trocar
de projeto ou substituir o corpus não pode substituir seu novo mapa. O teste do
worker de busca e o teste real da janela confirmam esses limites de publicação.
Isso não constitui uma auditoria de todos os workers secundários do aplicativo.

As cores das arestas foram pré-compostas com os tokens ink e paper, equivalentes a
15% nas redes esparsas e 5% nas densas. Isso evita o artefato de alpha no bundle local.
A espessura mínima de rede esparsa passou a 0,75 pixel. Pesos e topologia são os
mesmos; só a apresentação mudou. Os seis segmentos antes reprovados passaram na
medição de pixels, com diferença de 23,3 a 33,7/255 em relação ao papel. Este ensaio
local de legibilidade não é certificação de acessibilidade.

O exemplo publicado de quatro autores coincide em todos os pesos esperados. Três
novos mapas foram construídos, receberam layout real e passaram por rede, overlay,
densidade, busca, clique, zoom e exportação no navegador local. Os pesos do JSON
também foram conferidos no grafo que o navegador realmente renderizou.

Uma fixture da auditoria anterior usava 10.test/a como DOI sintético, fora do formato.
Ela passou a usar 10.1234/a e manteve as mesmas asserções de direção e persistência.
Nenhum dado de pesquisa foi modificado para satisfazer um teste.

## Prioridades decorrentes da revisão

1. Consolidar pequenos conjuntos com respostas científicas calculadas à mão e
comparações independentes. Igualdade de nós, relações e pesos vem antes de semelhança
visual com outro programa; layouts diferentes podem representar a mesma rede.
2. Concluir o fluxo buscar/importar, revisar qualidade, gerar mapa, conferir método,
salvar e exportar. Proposta de meta para teste: uma pessoa iniciante conseguir sua
primeira análise verificável em até 15 minutos. Ainda não é um resultado medido.
3. Realizar as sessões já preparadas com 3–5 pessoas e observar onde precisam de ajuda.
4. Separar gradualmente operações de busca, análise e persistência do estado da janela,
com contexto fixo de projeto/corpus/parâmetros. Evitar uma reescrita ampla sem teste.

O potencial de adoção é uma hipótese fundamentada nas capacidades verificadas, ainda
sem validação com pessoas. VOSviewer já importa dados por APIs e Biblioshiny oferece
interface para não programadores: integração e ausência de código, isoladamente, não
são exclusividades. A oportunidade sugerida é um percurso acessível em português,
gratuito, local e com decisões que o pesquisador consiga conferir e justificar.

Fontes primárias consultadas: [manual do VOSviewer](https://www.vosviewer.com/documentation/manual_vosviewer_1.6.20.pdf)
e [descrição oficial de Bibliometrix/Biblioshiny](https://www.bibliometrix.org/software/).

## Validação consolidada

Nova suíte integral: `1625 passed, 1 skipped, 27 deselected, 1 xfailed, 74 warnings in 471.61s (0:07:51)`. Foi iniciada antes do último ajuste de contraste. Depois desse ajuste, 87 casos de mapas, exportação, persistência, contexto e janela passaram na versão final. Os blocos se sobrepõem; suas contagens não devem ser somadas. As advertências de dependências e do encerramento de workers de teste permanecem documentadas no log integral.

Amostra final isolada de 500 nós: 53.6 fps, p95 33.4 ms. SwiftShader, 1200 × 800, cerca de três segundos; não demonstra a meta de 60 fps. O ensaio funcional dos demais mapas ocorreu durante a suíte; seu FPS não foi usado como comparação de desempenho.

## Conferência das exportações

A geometria de nós, rótulos e regiões fortes do mapa de calor passou nos 30 PNGs, com tolerância de um pixel e cobertura mínima de 98%. Controles vazios e deslocados em 20 pixels foram reprovados. As seis ligações claras das três redes científicas foram verificadas separadamente nas coordenadas corretas da imagem exportada, além da medição na tela.

A máscara antiga de contraste 20 fragmentou linhas cinzas antialiasadas depois da correção de cor, embora a inspeção lado a lado mostrasse a mesma ligação. A sensibilidade aos limiares foi preservada no JSON; a geometria final usa contraste 50 para elementos fortes e a prova específica de segmentos para linhas claras. Não foi afirmada igualdade exata de pixels ou de antialiasing.
