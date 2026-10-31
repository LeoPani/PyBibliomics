# Salvar o mapa depois da criação

Diagnóstico: o botão antigo existia somente no painel desktop. A janela Sigma
oferecia exportação PNG, sem acesso à galeria. O HTML antigo não registrava a
vista escolhida. Uma aba antiga também precisava conservar o próprio grafo e
o projeto de origem depois de novos mapas serem gerados.

A janela do mapa agora oferece um nome editável e Salvar na galeria. O arquivo
guarda grafo, pesos, posições, idioma, modo, zoom, posição da câmera, ano da linha
do tempo, métrica, tamanho dos nós, raio da densidade, busca e seleção de clusters.
A reprodução pausa no instante do salvamento. Na Galeria do aplicativo, o cartão
aparece automaticamente; a cópia pode ser reaberta e usada sem internet.

Cada aba recebe um snapshot imutável e uma autorização restrita àquela aba e à
sessão local. O servidor valida origem, autorização e parâmetros de exibição;
os dados científicos vêm do snapshot Python, nunca do corpo enviado pelo browser.
A gravação é atômica, usa nomes únicos e reaproveita o resultado de tentativas
repetidas. Snapshots antigos são mantidos em arquivos temporários quando saem
do limite de memória. Ao fechar o aplicativo, as autorizações deixam de valer.
O HTML salvo não contém autorização ativa e mantém seu controle de salvar oculto.

O botão desktop também salva um mapa carregado sem recalcular a rede. Esse botão
usa a vista inicial; para guardar a vista ajustada, usa-se o botão na janela do mapa.
Quando há projeto de origem ainda existente, uma cópia fica em exports/ e a ação
entra no histórico desse projeto. Um projeto apagado não é recriado. Falha nessa
cópia complementar não apaga o arquivo já salvo na galeria.

Validação: 72 testes direcionados; nove fluxos reais no navegador (três modos por
três idiomas), incluindo arquivo reaberto offline, comparação exata de vista,
pesos e posições, busca, seleção, isolamento de cluster e nova tentativa após
resposta perdida. As imagens renderizadas foram inspecionadas. Os testes desktop
usam projetos e relatórios temporários. O executável compilado passou no diagnóstico,
na assinatura local e no ensaio de abertura, cálculo, HTTP, galeria e projeto.
As fontes são identificadas por hashes no pacote. A assinatura local não é
notarização Apple. Pesquisas e credenciais reais não foram usadas nos ensaios.

## Suíte completa e regressão final

A execução integral teve 1664 testes aprovados, um teste opcional pulado, 27 live desmarcados, uma falha esperada e uma falha na preparação de um cenário antigo de reclustering: o aplicativo sintético não inicializava o novo serviço de galeria. O cenário passou a inicializar o serviço real e a conferir sua autorização, sem remover as asserções anteriores. A reexecução com esse teste e as regressões relacionadas teve 72 aprovados. As contagens se sobrepõem. A suíte integral não foi repetida depois dessa alteração restrita ao cenário de teste; não houve nova alteração no código de execução do aplicativo. Não restam falhas conhecidas.
