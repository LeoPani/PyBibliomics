# Atualização do aplicativo do Mac e explicação dos mapas

Diagnóstico anterior às alterações desta rodada, 29/10/2026:

- O Dock aponta para `/Users/leopani/PyBibliomics/dist/Blicsa.app`.
- O executável nesse pacote foi gerado em 28/09/2026. Alterar o código-fonte não
  atualiza automaticamente um pacote PyInstaller já produzido.
- Os 63 arquivos da auditoria anterior continuam com os hashes verificados.
- Não foi encontrado processo do aplicativo em execução na conferência inicial.
- O mapa oferece nós, pesos e contadores no JSON, mas não apresenta explicação
  acessível da regra que produziu uma ligação. Projetos antigos não registram a
  regra de contagem de forma suficiente no próprio grafo; não é correto inferi-la.

Decisões: manter o atalho do Dock, produzir e verificar o novo pacote antes de
substituir o antigo, guardar a cópia anterior e preservar configurações/projetos.
Acrescentar explicação local dos métodos e pesos, com aviso explícito para a
identificação aproximada de citação. Não alegar proveniência documental completa
quando apenas a regra e os pesos estão disponíveis. Conferir números, persistência,
idiomas e pixels do mapa real antes de empacotar.

## Resultado adicional do teste completo de abertura

Antes da correção, `source-smoke.txt` falhou com `KeyError: weight` depois que o
mapa havia sido gerado. O caminho principal publica o Sigma e depois gera um HTML
secundário com PyVis. `Network.from_nx` transforma o grafo recebido no próprio
objeto: retira `weight` das arestas e o converte em largura. Portanto, a exportação
secundária alterava o grafo científico mantido na memória, que poderia ser salvo
em seguida. Gravidade alta; esperado: exportar não muda pesos, nós ou direção.
O defeito já estava na versão anterior. A reprodução será mantida em regressão.

O primeiro teste do pacote compilado também encontrou uma diferença em relação à
execução pelo código: `template.html` do PyVis não estava incluído no pacote. A
compilação passou a incluir os templates e arquivos locais da biblioteca. O teste
do executável exige a criação de um HTML novo, além do mapa Sigma e do projeto.
Todos esses testes usam diretórios temporários e um cofre de chaves em memória.

## Como conferir as ligações

No mapa, abra **Como este mapa foi calculado**, selecione um nó e escolha a ligação.
A explicação apresenta o tipo de rede, documentos usados, contagem, peso bruto e
normalização quando houver. A fórmula reproduz o peso real entregue ao renderer.
Os números seguem o idioma ativo, inclusive a vírgula decimal em português/francês.

Na citação direta, o painel distingue DOI, código OpenAlex e identificação
aproximada por primeiro autor e ano. Títulos são texto; não são executados como HTML.
O painel explica também que a linha do tempo mostra a primeira aparição dos itens,
enquanto os pesos correspondem ao corpus completo usado para construir aquela rede.
Mapas antigos sem método registrado mostram essa ausência; precisam ser gerados
novamente para obter a explicação, sem inventar a regra de um arquivo antigo.

O método e a evidência de identificação sobrevivem ao salvamento e à reabertura do
projeto. O algoritmo de agrupamento registrado corresponde ao realmente usado,
inclusive quando Leiden recorre a Louvain por ausência da dependência opcional.

## Reprodução das verificações

- `python -m pytest tests/ -q` (fontes externas reais continuam opt-in).
- `python scripts/audit_map_explanations.py /pasta/temporaria/casos`, seguido de
  `node scripts/audit_map_explanations.cjs /pasta/temporaria/casos /pasta/evidencias`.
  O runner usa Playwright/Chromium como ferramentas de desenvolvimento.
- `Blicsa --build-info` identifica o código-fonte empacotado sem carregar a interface,
  `.env`, pesquisas ou configurações. `--selfcheck` e `--smoke-test` usam dados temporários.
- O teste do executável constrói um mapa fracionado conhecido, confere o peso 1,5,
  exige a exportação HTML secundária, consulta o JSON servido por HTTP local e
  salva/reabre o projeto mantendo esse peso.

Esta rodada não realizou sessões com pessoas nem demonstra a meta de 60 fps.
O roteiro com 3–5 participantes da entrega anterior continua pronto para uso.

## Arquivo antigo sem tamanho de nó

A inspeção renderizada do caso legado mostrou círculos de 153 pixels quando o
grafo não tinha tamanho registrado. A causa era aplicar o valor bruto padrão 10
a uma escala vazia 0..1. Três reproduções, com tamanho ausente, NaN e infinito,
falharam antes da correção. O fallback agora é um tamanho visual uniforme de
6 pixels, sem inventar uma contagem. Os casos válidos mantêm a escala 3..18.

## Validação final desta rodada

A suíte integral terminou com 1.642 aprovados, um teste opcional pulado, 27 live
desmarcados, uma falha esperada preexistente e 74 avisos. Depois do último ajuste
de tamanho em mapas legados, 103 regressões específicas passaram. As contagens
se sobrepõem e não são somadas. Os nove casos de explicação nos três idiomas
passaram; o renderer dos seis tipos de mapa e do caso de 500 nós também passou
nas interações e exportações. A exportação secundária preservou três setas,
incluindo citações recíprocas, com conexões externas bloqueadas durante o ensaio.

O pacote compilado passou na verificação de módulos/idiomas e no teste real de
abertura, cálculo, HTTP local, exportação HTML e salvamento/reabertura do projeto.
Os recursos empacotados correspondem aos hashes das fontes verificadas. A assinatura
local do pacote passou em codesign --verify --deep --strict; isso não é uma alegação
de notarização pela Apple. Configurações, credenciais e pesquisas reais não foram
usadas como dados de teste. A cópia antiga do aplicativo será preservada na instalação.

Na primeira rodada desta etapa, uma guarda estática de teste procurava o carregador
de .env somente antes do primeiro import json. O novo comando de identificação mudou
essa ordem, sem mudar a precedência do ambiente. A guarda foi substituída pela execução
do bloco real com arquivo sintético, cobrindo precedência e a ausência de leitura em
modo de diagnóstico. A suíte integral seguinte passou.
