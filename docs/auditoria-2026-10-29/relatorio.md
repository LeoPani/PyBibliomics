# Auditoria crítica do Blicsa/PyBibliomics

Data: 29/10/2026. Base auditada: 367486c. A árvore original estava limpa. As correções foram preparadas e verificadas em cópia isolada; os arquivos de pesquisa e as credenciais não foram usados como dados de teste. O diagnóstico anterior às mudanças está em diagnostico.md e nos logs de reprodução da entrega.

## O que foi corrigido

Mapas: cocitação sem referências repetidas nem autoarestas; anos e colunas ausentes sem impedir a geração; métricas de tesauro ligadas aos documentos realmente usados; contagem binária respeitada na prévia e na rede; desempate estável no limite de nós; interseção entre limite absoluto e porcentagem; pesos usados pelo ForceAtlas2; citação direta com direção preservada no grafo, JSON, projeto e setas; zero citações tratado corretamente no SVG. O acoplamento usa um índice invertido de referências para evitar comparar documentos sem qualquer referência comum.

Renderização: a busca usa as coordenadas normalizadas do Sigma; tamanhos por força usam a escala real; densidade e rótulos respeitam o ano da linha do tempo; área do grafo reservada fora dos controles; rótulos de destaque sem sombras. Os testes verificam dados e interações, além de capturar imagens e baixar os PNGs. Falha de carregamento tem estado distinto de rede vazia e permite nova tentativa; os três casos de erro testados recuperam um mapa válido.

Busca: article traduzido para journal-article no Crossref; filtros locais não podem ser ignorados na navegação; idioma e licença CC usam a colheita, com contadores de examinados, excluídos e mantidos. Ordenação crescente respeitada onde existe; relevar novamente substitui a ordenação inicial; seleção de OA verdadeiro e falso representa OR. Consultas PubMed são agrupadas antes de combinar filtros. Tipos ou ordenações indisponíveis produzem mensagem explícita, sem repetir a busca sem filtros.

Confiabilidade: respostas antigas não substituem páginas, totais, facetas ou outra sessão; trocar de busca cancela a colheita anterior e invalida callbacks. Cancelamento vale antes do cache e durante esperas de repetição. Falhas depois de resultados parciais preservam o recebido. Projeto e JSON do mapa são escritos em arquivo temporário e substituídos somente depois de concluir a escrita. O cancelamento de mapas preserva o grafo anterior e impede publicar o cálculo cancelado.

## Arquitetura confirmada no código

O aplicativo atual usa CustomTkinter, main.py como coordenador, urllib nos três provedores e core/browse.py para navegação. A importação passa por parsers, revisão e corpus; NetworkGenerator prepara seis redes, Louvain ou Leiden calcula grupos, ForceAtlas2 calcula posições, sigma_exporter escreve JSON e o servidor HTTP local entrega os arquivos ao Sigma v3/Graphology. No caminho atual, main.py abre o navegador local. pywebview continua disponível como componente auxiliar; não foi imposta migração de interface. Plotly e PyVis são saídas secundárias.

OpenAlex, Crossref e PubMed são as fontes de busca oferecidas. DataCite auxilia consulta exata por DOI; Zotero possui provedor de biblioteca, mas não é uma quarta fonte no seletor de busca auditado. Scopus e Web of Science entram por arquivos. Nenhum backend, login ou serviço pago foi acrescentado.

## Alcance dos filtros

| Controle | OpenAlex | Crossref | PubMed |
|---|---|---|---|
| Texto | Busca da fonte e campos avançados | Busca bibliográfica ampla por relevância; sem booleanos | Sintaxe Entrez; expressão agrupada antes dos filtros |
| Ano inicial/final | publication_year, limites inclusivos | from/until-pub-date, inclusivos | DP inclui datas de publicação impressa e eletrônica |
| Tipo article | article | journal-article | Journal Article |
| Tipo review | review | Indisponível: aviso explícito | Review |
| book-chapter / dataset | Vocabulário da fonte | Vocabulário da fonte | Indisponível neste fluxo: aviso explícito |
| Idioma | Filtro da fonte | Local; metadado quando presente, detecção como apoio; idioma não determinado é mantido e alcance informado | Código LA traduzido para ISO 639-2 |
| Apenas acesso aberto | Metadado is_oa | Aproximação por licença Creative Commons; não é cobertura completa de OA | free full text; não equivale a uma licença aberta |
| Relevância / data / citações | Fonte, com sentido da ordenação | Fonte, crescente/decrescente quando solicitado | Data decrescente; citações e data crescente recusadas explicitamente |
| Facetas tipo/idioma/ano/OA/fonte/autor | OR dentro da categoria, AND entre categorias | Não oferecidas como facetas da fonte | Não oferecidas como facetas da fonte |
| Campos avançados | Oferecidos para OpenAlex | Não oferecidos como aplicados | Não oferecidos como aplicados |

Na consulta pública real de bibliometric analysis, 2020–2022, inglês, article, as três APIs responderam. O PubMed trouxe artigos com DP=2024 e DEP=2022: não eram necessariamente resultados fora da consulta, mas duas datas de publicação. O aplicativo mantém o ano impresso, preserva a data eletrônica e exibe o ano online no cartão. A explicação fica junto aos filtros e aos resultados. Não se alterou o ano para fazê-lo parecer artificialmente compatível com a seleção.

O Crossref pode retornar títulos que não contenham todos os termos, porque ordena uma busca ampla por relevância. Essa semântica passou a ser informada; não foi aplicado um descarte oculto por palavras do título. A contagem encontrada no Crossref é anterior aos filtros locais. Os logs da entrega guardam a consulta, contagens, exclusões e tempos das amostras públicas.

A semântica foi conferida nas fontes oficiais: [filtros do Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-filters/), [filtros do OpenAlex](https://help.openalex.org/api/filtering/) e [ajuda do PubMed](https://pubmed.ncbi.nlm.nih.gov/help/). A página Bookshelf de E-utilities apresentou proteção de navegador; a consulta real e a documentação oficial indexada permitiram verificar os pontos usados.

## Evidência e método de verificação

Os casos sintéticos incluem dados incompletos, duplicatas dentro de referências, acentos, caracteres chineses, tesauro, zero citações, componentes desconectados, rede vazia e 500 nós. O navegador carrega os arquivos locais reais do aplicativo; requisições externas são bloqueadas. Os testes conferem nós, relações, rótulos, troca dos três modos, seleção por clique, busca, zoom, ocultação de grupo, linha do tempo, tamanho por força, enquadramento e exportação PNG.

Os PNGs exportados contêm o canvas da vista corrente, sem os controles. SVG é uma saída vetorial do grafo e das posições; não reproduz a câmera ou toda a interface do navegador. Os formatos GEXF/JSON preservam direção; formatos externos devem ser interpretados conforme as capacidades do programa que os abre. Projetos antigos que já perderam direção não permitem recuperá-la por adivinhação: regenerar a rede a partir do corpus.

A inspeção desktop usa armazenamento temporário e fonte de dados simulada identificada como exemplo. A prova dos mapas usa construção, layout e renderer reais. A consulta às APIs públicas é outra verificação, separada dessa simulação. Nenhuma sessão com participantes foi realizada.

## Decisões e limites

O cálculo nativo de ForceAtlas2 não foi dividido em múltiplas chamadas: isso alteraria a trajetória do algoritmo. O cancelamento é cooperativo, entre etapas e antes da publicação; se o layout já começou, aguarda essa chamada terminar. A interface informa essa espera. A troca de arquivos é atômica contra falhas de serialização ou escrita, sem afirmar proteção absoluta contra queda de energia.

O agrupamento e o layout de citação direta usam projeção não dirigida; o grafo científico e a exportação mantêm as direções. Referências citadas sem metadados próprios não recebem médias inventadas a partir dos artigos que as citaram. As alterações de contagem, peso e direção podem mudar mapas antigos que estavam incorretos; isso é correção do resultado, não tentativa de manter uma figura errada.

Todos os defeitos registrados existem na base inicial. Não foi executado bisect para atribuir cada um a uma versão histórica específica; por isso não são apresentados como regressões recentes comprovadas. Os testes novos são regressões preventivas das causas identificadas.

Há limites de cobertura: macOS ARM foi exercitado; Windows, Linux e o caminho auxiliar WKWebView não foram ensaiados nesta máquina. A paginação e falhas extensas usam fixtures e respostas simuladas; a sondagem ao vivo foi pequena para evitar consumo desnecessário de API. Não foi feita uma importação de 5.000 registros pela rede.

## Próxima rodada

Executar as sessões com 3 a 5 pessoas, incluindo iniciantes; repetir a medição do renderer com aceleração gráfica real e no aplicativo usado pelas pessoas; validar o mesmo corpus nas três plataformas; ampliar a inspeção dos demais gráficos secundários e da recuperação quando a janela fecha durante tarefas assíncronas. Avisos não fatais observados na suíte devem ser mantidos visíveis no relatório de testes, sem serem confundidos com falhas dos resultados científicos.

O roteiro e cinco fichas vazias acompanham esta entrega, com uma base sintética de 12 registros, uma base inválida e gabarito separado. Não existem participantes, depoimentos ou resultados de usabilidade inventados.


## Testes executados e resultados finais

A primeira execução integral terminou com **1.599 aprovados, 1 pulado, 27 testes live desmarcados e 1 falha esperada**, em 463,21 s. Os ajustes adicionais posteriores foram revalidados nos blocos específicos: **104 aprovados** na última verificação de mapas, controles, persistência, i18n e desktop; **97 aprovados** no bloco de exportação/regressões. Os 41 casos de regressão do arquivo test_audit_october.py e dois casos desktop cobrem as causas novas. As contagens dos blocos se sobrepõem e não devem ser somadas.

O teste pulado precisa do extra opcional de IA para LDA, ausente nesta instalação. A falha esperada já existente registra que o ranking amplo do Crossref não garante um DOI canônico entre os três primeiros. Os 74 avisos da suíte incluem limitações do exportador Pajek para atributos não textuais, avisos de dependências e um aviso intermitente de worker de revisão de termos ao encerrar a janela de teste. Eles não foram ocultados.

Os catálogos pt_BR, en e fr estão em paridade; a verificação de segredos não encontrou credenciais reais. A auditoria de privacidade das imagens passou. O OCR não estava instalado; a inspeção visual das imagens desta rodada foi feita além das verificações geométricas e de cores.

## Desempenho antes e depois

Método: mesmo computador, corpus sintético com seed 42 e PYTHONHASHSEED=0, três repetições por tamanho, mediana, relógio perf_counter, 100 iterações de layout. As bibliotecas já estão importadas: o ensaio não mede abertura fria do aplicativo. Há extração de título/resumo/palavras-chave seguida da construção da rede de palavras-chave. Os hashes do corpus e do conjunto de nós/arestas/pesos são iguais entre as versões. O layout depois passa a usar os pesos reais; as coordenadas podem mudar por essa correção científica. Tracemalloc mede alocações Python adicionais ao corpus já criado; não mede toda a memória residente, bibliotecas nativas ou GPU.

| Registros | Etapa | Antes (s) | Depois (s) |
|---|---|---|---|
| 1,000 | Extração | 0.629 | 0.623 |
| 1,000 | Rede + grupos + métricas | 0.751 | 0.175 |
| 1,000 | Layout | 0.507 | 0.392 |
| 1,000 | Payload | 0.550 | 0.500 |
| 1,000 | Total | 2.435 | 1.694 |

Pico adicional em 1,000 registros: 2.86 MB antes e 2.88 MB depois.

| Registros | Etapa | Antes (s) | Depois (s) |
|---|---|---|---|
| 5,000 | Extração | 3.039 | 3.051 |
| 5,000 | Rede + grupos + métricas | 3.908 | 0.633 |
| 5,000 | Layout | 0.616 | 0.517 |
| 5,000 | Payload | 0.658 | 0.620 |
| 5,000 | Total | 8.227 | 4.832 |

Pico adicional em 5,000 registros: 13.64 MB antes e 13.65 MB depois.


A rede de 5.000 registros tem 125 nós e 2.680 arestas neste limiar; o ensaio separado do renderer tem exatamente 500 nós. O total é da sequência Python medida; não é o tempo até ver o mapa na tela. Não inclui rede HTTP, abertura da interface, escrita em disco ou rolagem. As sondagens reais de API estão em live-results.json e não simulam um download de 5.000 itens.

| Rolagem com 5.000 registros | Antes | Depois |
|---|---|---|
| Carga da lista | 1.47 s | 1.49 s |
| p95 do custo da ação de rolagem | 48.64 ms | 48.49 ms |
| p95 do intervalo de eventos | 64.95 ms | 65.24 ms |

A lista conserva os 5.000 registros e desenha 25 cartões por página. Foram 120 ações por repetição, três repetições, com redesenho da janela. Intervalos de eventos e custo das ações não equivalem a FPS apresentados no monitor. Os aproximadamente 49 ms por ação não demonstram rolagem fluida; essa meta continua aberta e não houve melhora relevante de rolagem nesta rodada.

O mapa de 500 nós foi ensaiado com a mesma carga JSON, viewport 1200×800 e pan/rotação por requestAnimationFrame durante cerca de três segundos: **48.4 fps antes e 54.2 fps depois**, p95 de 33.3 ms depois. É uma amostra curta, não um estudo estatístico. O renderer reportou SwiftShader (software), não aceleração gráfica nativa. A área reservada ao grafo mudou para evitar sobreposição com controles. Portanto, não atribuir a diferença apenas a uma otimização de desenho. **A meta de 60 fps não foi atingida neste ensaio.**

Equipamento reportado: Mac17,3, ARM64, 10 núcleos físicos e 16 GiB de memória. Ambiente: macOS-26.6.2-arm64-arm-64bit-Mach-O, Python 3.14.7, Chromium 149.0.7827.55.

## Limite específico da prova visual desktop

As capturas dos mapas e de suas interações foram geradas, salvas e inspecionadas. A captura nativa final do CustomTkinter não pôde ser concluída: o Quartz deixou de listar a janela de teste e a tentativa pelo controle de computador expirou. Uma captura inicial ou um arquivo antigo não foi apresentado como prova final. O cancelamento pelo botão durante layout e a apresentação dos anos impresso/online foram confirmados por testes reais dos widgets, mas a inspeção de pixels dessas alterações do desktop permanece parcial. Esse limite está documentado conforme a instrução de continuar nas outras frentes quando um recurso estiver indisponível.

## Reprodução

Executar pytest tests/ -q, os três scripts check_i18n_parity.py, check_evidence_privacy.py e check_secrets.py. Os testes de busca normais usam fixtures; live é opt-in. Para os mapas, rodar scripts/audit_october_visual_data.py com um diretório temporário, depois scripts/audit_october_browser.cjs com esse diretório e uma pasta de evidências. O teste web exige Playwright/Chromium como ferramenta de desenvolvimento; não acrescenta dependência ao aplicativo. Regenerar os dados antes de repetir, pois os testes de recuperação restauram o arquivo que começou inválido. Os runners audit_october_pipeline.py e audit_october_scroll.py aceitam a pasta do checkout e o arquivo JSON de saída para comparar versões.


## Aprofundamento posterior

A revisão adicional corrigiu contagem fracionada, ambiguidades de citação direta, sobrescrita do histórico, troca de projeto durante tarefas e legibilidade das arestas. O diagnóstico, as decisões de método e os limites estão em aprofundamento.md.

Nova execução integral: `1625 passed, 1 skipped, 27 deselected, 1 xfailed, 74 warnings in 471.61s (0:07:51)`. Verificação posterior do último ajuste visual: **87 aprovados**. Amostra final isolada com 500 nós: **53.6 fps**, p95 33.4 ms, com SwiftShader. Os resultados e as metas de rolagem continuam com os limites já apresentados. As sessões com pessoas ainda não ocorreram.

## Atualização local do aplicativo do Mac

O atalho do Dock foi identificado: ele usava um pacote compilado anterior às correções. A atualização do aplicativo, as novas explicações de método, a preservação dos pesos na exportação secundária e os testes do executável estão documentados em aplicativo-mac.md. Nesta etapa, a suíte integral teve 1.642 aprovados; depois do último ajuste em mapas legados, 103 regressões específicas passaram.

## Arquivos alterados ou adicionados

- Blicsa.spec
- assets/map.js
- assets/map_template.html
- conftest.py
- core/atomic_file.py
- core/browse.py
- core/build_info.py
- core/i18n.py
- core/map_controls.py
- core/matrix_builders.py
- core/project.py
- core/runtime_probe.py
- core/sigma_exporter.py
- core/sources/base.py
- core/sources/crossref.py
- core/sources/pubmed.py
- core/visualizer.py
- docs/auditoria-2026-10-29/aplicativo-mac.md
- docs/auditoria-2026-10-29/aprofundamento-antes.txt
- docs/auditoria-2026-10-29/aprofundamento-final.txt
- docs/auditoria-2026-10-29/aprofundamento-suite.txt
- docs/auditoria-2026-10-29/aprofundamento.md
- docs/auditoria-2026-10-29/contraste-arestas.json
- docs/auditoria-2026-10-29/diagnostico.md
- docs/auditoria-2026-10-29/gabarito-usabilidade.json
- docs/auditoria-2026-10-29/mapas-cientificos.json
- docs/auditoria-2026-10-29/mapas-navegador.json
- docs/auditoria-2026-10-29/pipeline-antes.json
- docs/auditoria-2026-10-29/pipeline-depois.json
- docs/auditoria-2026-10-29/projeto-antes.txt
- docs/auditoria-2026-10-29/regressoes-finais-mac.txt
- docs/auditoria-2026-10-29/relatorio.md
- docs/auditoria-2026-10-29/rolagem-antes.json
- docs/auditoria-2026-10-29/rolagem-depois.json
- docs/auditoria-2026-10-29/sondagem-apis.json
- docs/auditoria-2026-10-29/testes-atualizacao-mac.txt
- docs/auditoria-2026-10-29/testes-completos.txt
- docs/auditoria-2026-10-29/usabilidade.md
- docs/auditoria-2026-10-29/verificacao-final.txt
- docs/evidence/auditoria_outubro_500_nos-network.png
- docs/evidence/auditoria_outubro_citacao_direta-svg.png
- docs/evidence/auditoria_outubro_coautoria-search.png
- docs/evidence/auditoria_outubro_cocitacao-density.png
- docs/evidence/auditoria_outubro_erro_arquivo-error.png
- docs/evidence/auditoria_outubro_fracionada_antes.png
- docs/evidence/auditoria_outubro_fracionada_depois.png
- docs/evidence/auditoria_outubro_mac_citacao-aproximada.png
- docs/evidence/auditoria_outubro_mac_explicacao-peso.png
- docs/evidence/auditoria_outubro_mac_exportacao-direcional.png
- docs/evidence/auditoria_outubro_mac_legado-tamanho-antes.png
- docs/evidence/auditoria_outubro_mac_metodo-legado.png
- docs/evidence/auditoria_outubro_termos-overlay.png
- docs/evidence/auditoria_outubro_vazio.png
- locales/en.json
- locales/fr.json
- locales/pt_BR.json
- main.py
- scripts/audit_map_explanations.cjs
- scripts/audit_map_explanations.py
- scripts/audit_october_browser.cjs
- scripts/audit_october_desktop.py
- scripts/audit_october_pipeline.py
- scripts/audit_october_scroll.py
- scripts/audit_october_visual_data.py
- scripts/audit_scientific_visual_data.py
- scripts/audit_secondary_export.cjs
- scripts/auditar_bases.py
- tests/fixtures/auditoria_base_invalida.csv
- tests/fixtures/auditoria_usabilidade.csv
- tests/test_ai_onboarding.py
- tests/test_audit_desktop.py
- tests/test_audit_october.py
- tests/test_audit_scientific.py
- tests/test_build_info.py
- tests/test_map_explanations.py
- tests/test_map_filter_limit.py
- tests/test_pdf_download.py
- tests/test_pubmed_limits.py
- tests/test_search_correctness.py
- ui/search_feed.py
