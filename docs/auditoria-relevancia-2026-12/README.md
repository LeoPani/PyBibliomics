# Auditoria de relevância das buscas no OpenAlex (05/12/2026)

Pergunta: as strings de busca devolvem o que o pesquisador pediu? Esta pasta guarda a medição
que levou a mudar o campo de busca padrão do OpenAlex no Blicsa.

## Método

- **Strings:** as quatro dos projetos de qualificação (PatentBERT, DSR e PI, Grace Period,
  IA Prior Art), as mesmas de `run_4_projects.py`.
- **Cinco escopos** no OpenAlex, do mais amplo ao mais estreito:
  1. `default.search` (título, resumo, palavras-chave e texto completo; o que o Blicsa usava)
  2. `title_abstract_keywords.search`
  3. `title_and_abstract.search`
  4. `title_and_abstract.search.exact` (sem stemming)
  5. `title.search`
- **Amostra:** 50 trabalhos por string, todos do escopo 1. São 35 sorteados entre os 1000
  primeiros por relevância (o que o Blicsa baixa com o limite padrão) e 15 sorteados no
  conjunto inteiro (`sample` com `seed=42`). Para cada trabalho, o pertencimento aos escopos
  2 a 5 foi consultado na própria API, com o filtro de IDs.
- **Rótulos:** cada trabalho foi marcado como relevante (`s`), não relevante (`n`) ou
  duvidoso (`?`) pelo título, palavras-chave e resumo, contra o critério de cada string.
  Pré-classificação feita com IA; revisão do autor pendente nos duvidosos.

O script é `medir_relevancia.py` (só biblioteca padrão; roda com
`python3 medir_relevancia.py` e grava em `resultados/`). Os resumos ficaram fora de
`amostra_rotulada.csv` porque são texto das editoras.

## Resultado

Quantos trabalhos cada escopo encontra (`contagens.csv`):

| String | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| PatentBERT | 1421 | 165 | 95 | 84 | 11 |
| DSR e PI | 2645 | 91 | 51 | 51 | 2 |
| Grace Period | 1665 | 78 | 74 | 65 | 4 |
| IA Prior Art | 2968 | 213 | 197 | 157 | 9 |

Precisão e revocação na amostra, contando só os relevantes (`s`):

| Escopo | Precisão | Revocação |
|---|---|---|
| 1 | 12% (24/200) | 100% (24/24) |
| 2 | 57% (13/23) | 54% (13/24) |
| 3 | 57% (12/21) | 50% (12/24) |
| 4 | 56% (10/18) | 42% (10/24) |
| 5 | 1/2 | 4% (1/24) |

## O que se concluiu

1. O texto completo é a principal fonte de resultados fora do tema: tirar só ele multiplica a
   precisão por quase cinco.
2. Do escopo 2 em diante a precisão não sobe e a revocação cai. Por isso o Blicsa oferece
   dois escopos, não cinco: título, resumo e palavras-chave por padrão, e a opção
   "Incluir texto completo".
3. Os relevantes que só aparecem com o texto completo usam outro vocabulário no título e no
   resumo ("LLM", "GPT", "patent analysis"). Uma pontuação por termos literais da string
   recuperou só 2 dos 11. O caminho para eles é ampliar a string com sinônimos, não filtrar.
4. Autopublicações do tipo "Defensive Publication" põem "prior art" no título e passam até
   no escopo 5. Isso pede filtro por tipo ou repositório, não por campo de busca.

## Limites

São 50 trabalhos por string, rotulados por um só avaliador. Os números mostram a direção e
a ordem de grandeza; não servem para fixar um limiar. Em DSR e PI e em Grace Period a
própria string é ampla ("innovation management", "patent" com "novelty"), e o critério de
relevância depende do julgamento do autor.
