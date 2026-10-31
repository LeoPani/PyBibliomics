**Blicsa 2.1.0-beta.6** reúne as correções de busca e de cálculo dos mapas e permite
salvar na galeria diretamente na janela de visualização.

## Windows: baixar e abrir

Baixe **Blicsa.exe** nos arquivos desta versão. É um executável portátil: não precisa
instalar Python. Feche a versão anterior antes de substituir o arquivo. Os projetos
salvos na pasta Blicsa do seu usuário permanecem disponíveis.

O executável ainda não tem assinatura de código. Se o Windows SmartScreen mostrar
“publicador desconhecido”, use **Mais informações → Executar assim mesmo** após
conferir que o download veio deste repositório.

A beta.5 não chegou a publicar executáveis por uma falha no empacotamento. Esta versão
corrige a localização dos módulos durante a compilação e preserva as melhorias verificadas.

## O que mudou

- **Salvar o mapa depois da criação:** dê um nome e clique em **Salvar na galeria** na
  própria janela do mapa. A cópia mantém modo, câmera, zoom, linha do tempo, métrica,
  busca e filtros de clusters. O cartão aparece na Galeria e reabre sem internet.
- **Busca mais fiel aos filtros:** correções de tipos de documento, ordenação crescente,
  filtros locais, contagens e consultas PubMed. Um erro não refaz a busca sem filtros,
  e uma resposta antiga não substitui a pesquisa atual.
- **Entenda os resultados:** datas online e impressa do PubMed aparecem separadas quando
  diferem. Filtros e ordenações indisponíveis são informados.
- **Mapas e pesos:** contagem fracionada e pesos do layout corrigidos; exportação HTML
  preserva os pesos e a direção das citações. Cada ligação pode mostrar como foi calculada.
- **Preservação do trabalho:** gravação atômica de projetos e mapas, arquivos únicos de
  busca, cancelamento sem apagar o mapa anterior e histórico no projeto de origem.
- **Pacotes corrigidos:** recursos de exportação HTML incluídos e diagnóstico com dados
  temporários, sem usar pesquisas ou credenciais pessoais como dados de teste.

## Antes de atualizar

Salve seu projeto e feche o aplicativo. Projetos antigos continuam abrindo; **recalcular
redes antigas com contagem fracionada pode produzir pesos corrigidos**. Preserve a figura
exportada se precisar comparar com um resultado publicado anteriormente.

A relevância ainda depende da fonte e da consulta. O Crossref faz busca bibliográfica
ampla, sem a mesma semântica booleana do OpenAlex; a atualização não promete eliminar
resultados fora do tema. O PubMed mantém o limite de 9.999 registros por consulta.

## Outras plataformas e verificação

- macOS: baixe **Blicsa-macos.zip**, descompacte e, na primeira abertura, use botão direito
  em Blicsa.app → **Abrir**. O pacote não é notarizado pela Apple.
- Linux: baixe **Blicsa-linux**, dê permissão com `chmod +x Blicsa-linux` e execute.
- **SHA256SUMS.txt** permite conferir a integridade dos downloads.

[Instalação](https://github.com/LeoPani/blicsa/blob/v2.1.0-beta.6/docs/instalacao.md) ·
[Changelog](https://github.com/LeoPani/blicsa/blob/v2.1.0-beta.6/CHANGELOG.md) ·
[Limitações](https://github.com/LeoPani/blicsa/blob/v2.1.0-beta.6/docs/limitacoes.md)
