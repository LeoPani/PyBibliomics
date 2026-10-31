# Diagnóstico registrado antes das correções — 29/10/2026

Base: commit 367486c. Árvore original sem alterações ou arquivos novos no status Git. Cópia de trabalho sem arquivos ignorados, bases pessoais ou credenciais. Reproduções sintéticas em tests/test_audit_october.py: **11 falhas em 3,24 s** antes de modificar produção; log preservado em reproductions-before.txt da entrega.

| ID | Gravidade | Cenário / esperado | Observado / causa / evidência |
|---|---|---|---|
| M1 | Alta | Um artigo lista r1 duas vezes e r2; contar cada referência uma vez por documento | Autoaresta r1-r1 e peso r1-r2 inflado; combinations sobre lista com duplicatas. Teste cocitation_duplicate_reference. Sigma declara allowSelfLoops=false. |
| M2 | Alta | Registro sem ano deve continuar no mapa, com métrica ausente | int(NaN) levanta ValueError antes do layout. Teste missing_year. |
| M3 | Alta, científica | Tesauro old→new deve combinar anos/citações das duas formas | Ano 2020 em vez de 2010; compute_overlay_scores refaz casamento no texto bruto e sobrescreve o cálculo harmonizado. Teste thesaurus_overlay. |
| M4 | Alta | Corpus só com keywords deve gerar rede e marcar ano/citações ausentes | KeyError title/year/citations na segunda passagem do overlay. Teste minimal_incomplete. |
| M5 | Média, reprodutibilidade | Empate no limite de nós deve ter desempate estável | Corte de um set ordenado só por relevância; termos selecionados variam com hash. Teste top_nodes_tie. |
| F1 | Alta | Tipo article oferecido pela UI deve virar vocabulário Crossref | type:article enviado em count/browse/search; Crossref usa journal-article. Teste crossref_article. |
| F2 | Alta, científica | Navegação Crossref com idioma/OA deve aplicar ou informar alcance | browse ignora ambos e exibe registros incompatíveis. Teste crossref_browse. |
| F3 | Média | Ordem cronológica crescente deve ser preservada | browse força desc. Teste crossref_ascending_date. |
| F4 | Alta, científica | (alpha OR beta) combinado com idioma deve restringir ambos | Consulta sem parênteses pode restringir só o segundo ramo pela precedência booleana. Teste pubmed_query_or. |
| C1 | Alta | Página lenta 1 não deve alterar página 2 atual | Após resposta, fetch_page lê self.page mutável e sobrescreve self.total; pode guardar p1 como p2. Teste stale_page. |
| C2 | Alta | Alteração de ordem deve invalidar resposta pendente imediatamente | set_sort não incrementa token. Teste sort_change. |

Também identificado por inspeção: duas BrowseSession começam token em 1, e callbacks da UI consultam a sessão atual, não a que originou a resposta. Será coberto por regressão de identidade de sessão. Facetas também precisam de instantâneo e proteção contra respostas antigas.

Origem temporal: todos os problemas acima existem na base inicial, não foram introduzidos nesta auditoria. A classificação como regressão de uma versão anterior exigiria bissetar cada um; não foi presumida. A suíte integral inicial abortou sob restrição ao sistema de janelas; repetida com acesso ao desktop, com configurações isoladas pelos fixtures existentes.

Arquitetura confirmada: main.py coordena CustomTkinter; core/sources usa urllib, não pyalex no caminho atual; core/browse implementa páginas/facetas; import_job acompanha volumes; NetworkGenerator constrói seis redes (termos, autores, cocitação, acoplamento, citação direta, IPC), Louvain/Leiden; core/visualizer.compute_fa2_layout calcula ForceAtlas2; sigma_exporter cria JSON; local_server serve estáticos locais; assets/map.js renderiza Sigma v3/Graphology. O fluxo principal abre o navegador local; pywebview continua disponível em core/webview_viewer.py. Plotly e PyVis permanecem como saídas legadas/secundárias. Não trocar o renderizador.

## Descobertas adicionais antes de cada correção

- C3, alta: `save_blicsa_project` abre o destino com `w` antes de serializar a configuração. Uma configuração não serializável substitui o projeto anterior por um ZIP incompleto. Reproduzido com arquivo sintético e TypeError; teste failed_project_save falhou antes do uso de substituição atômica.
- C4, média: `fetch_url` devolve cache antes de consultar o cancelamento. Evento previamente cancelado ainda devolve registros; teste cancelled_fetch falhou.
- M6, alta: na renderização real dos seis tipos e de 500 nós, preencher a busca seleciona o nó, mas o desloca para fora da janela em todos os sete casos. A câmera recebe coordenadas originais do ForceAtlas2, embora espere coordenadas normalizadas do Sigma. Evidência: visual-before/browser-results.json, searchInView=false e capturas *-search.png.
- M7, alta, científica: a contagem binária oferecida pela UI só chega à revisão de termos e não ao construtor nem à prévia. Termo repetido três vezes em um artigo passa limiar 2 apesar da opção uma vez por documento. Teste binary_count falhou antes da correção.
- F5, média: selecionar true e false na faceta OA aplica só o primeiro, em vez de OR. Teste selecting_both_oa falhou.
- M8, média: seletor de tamanho por força usa meta.strength_max, ausente no payload; todos os nós recebem tamanho 10,5. Reproduzido no navegador, tamanhos invariantes apesar de forças distintas.
- M9, alta, científica: a linha do tempo oculta nós futuros, mas a densidade e a seleção dos rótulos ainda os incluem. Reproduzido por grade idêntica entre anos com números diferentes de nós elegíveis; causa: computeDensityGrid e visibleLabelSet não consultam nodeVisibleAtCurrentYear.

- M10, alta, científica: duas citações recíprocas A→B e B→A viram uma só ligação, sem direção, e o projeto não armazena o tipo de grafo. Reproduzido com dois documentos sintéticos (reproduction-direction.txt). Layout e agrupamento exigem projeção não dirigida, mas isso não justifica perder direção no dado, no JSON e na persistência.
- M11, média: SVG de overlay trata zero citações como dado ausente, ao contrário do Sigma. Inspeção mostra filtros `float(v) != 0` e sentinela zero para todas as métricas; será coberto por comparação da cor exportada com overlay_color.

- F6, média: voltar à relevância mantém a ordenação inicial por citações guardada em base_filters. Teste relevance_sort falhou antes da remoção de sort/order do filtro-base na montagem da requisição.
- C5, alta: callbacks da colheita também não têm identidade de operação. Uma nova busca agora cancela a anterior e invalida seus callbacks; a troca para navegação também invalida a colheita.
- M12, alta: aumentar um peso de 1 para 100 não muda nenhuma coordenada do ForceAtlas2 (mesma semente, 20 iterações). A biblioteca exige weight_attr='weight'; o chamador não passava e calculava uma matriz binária. Teste layout_honors_edge_weights falhou antes da correção.
- V1, baixa: o destaque de rótulos do Sigma desenha sombras, visíveis nas capturas da busca. Substituído por halo sólido e retângulo de papel para seguir o design system, sem mudar os dados.
- T1, teste instável: a suíte integral intermediária aprovou 1.569 testes e falhou em cinco. Quatro comparavam a consulta PubMed com o script de auditoria antigo (parênteses corrigidos também no script). O quinto espera conclusão de download em 800 ms fixos e falhou sob carga concorrente; alterado para aguardar a condição de conclusão, com limite de 10 s. Nenhuma mudança na lógica de download.

- V2, média, reprodução visual: as capturas reais de citação direta mostraram um nó sob o painel e rótulo cortado na borda; o canvas ocupava toda a janela sem reservar espaço para os controles. Agora a área do grafo reserva espaço para painel, abas e rodapé, com margem interna. As setas dirigidas também recebem espessura mínima legível. O teste do navegador verifica nós dentro do canvas e fora do painel, além das interações.

- M13, alta, detectada por inspeção do fluxo de controles: combinar “Máx. nós = 100” e “Top 80%” com 500 candidatos substituía o máximo explícito por 400. A porcentagem passa a ser intersectada com o máximo, com regressão cobrindo os dois limites e o caso sem candidatos.

- V3, média, reprodução visual: a densidade lavava os rótulos e os pontos porque seu canvas tinha z-index explícito acima das camadas transparentes do Sigma. O calor agora fica atrás do grafo, como previsto pelo renderer; o teste no navegador verifica a ordem real das camadas e as imagens renderizadas permitem conferir o contraste.

- M14, alta: a galeria embutia JSON com `</script>` literal no HTML. O delimitador encerrava o script em vez de preservar o rótulo. Reproduzido antes da correção; o inlining escapa delimitadores HTML mantendo o mesmo JSON decodificado.
- M15, alta: falha ao buscar/ler graph.json aparecia como “Nenhum dado”, e erro ao importar um grafo podia deixar a página em branco. O ensaio anterior com arquivo ausente confirmou a mensagem errada e a inexistência de recuperação. Falha agora tem explicação traduzida e botão para repetir; arquivo ausente, JSON malformado e grafo inválido são recuperados nos testes do navegador depois de restaurar um payload válido.
