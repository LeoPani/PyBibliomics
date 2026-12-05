# Diagnóstico — tema ausente e paleta de clusters divergente

**Data:** 2026-11-28 · **Origem:** auditoria completa do repositório · **Commit auditado:** `0a09214`

Dois defeitos de conformidade com o design system, achados por varredura e confirmados em
execução. Este documento vem **antes** do patch, como a regra 2 do `CLAUDE.md` exige. O patch
que o segue tem de satisfazer os critérios de aceitação da última seção de cada bug.

---

## BUG 1 — Não existe arquivo de tema, e 59% dos widgets herdam raio 6

### Sintoma

A regra 4 do `CLAUDE.md` e o design system dizem raio de canto zero em tudo, sem exceção, e
cor só de `assets/theme/blicsa.json`. Na prática, a maioria dos widgets da interface desenha
com canto arredondado, e qualquer widget que não receba cor explícita desenha no azul de
fábrica do CustomTkinter.

### Causa raiz

O arquivo `assets/theme/blicsa.json` **não existe no repositório**. A pasta `assets/` tem
`branding`, `fonts`, `icons`, `vendor`, `map.js`, `map_template.html` e os `graph*.json`, e
nenhuma `theme/`. Não há nenhuma chamada a `ctk.set_default_color_theme` nem manipulação de
`ctk.ThemeManager` em todo o código; `main.py:87` chama apenas
`ctk.set_appearance_mode("Light")`, que escolhe claro contra escuro dentro do tema vigente —
e o tema vigente é o padrão de fábrica.

Valores efetivos, lidos do CustomTkinter instalado, configurado exatamente como o `main.py`
o configura:

```
tema ativo: (sem nome)
CTkButton corner_radius = 6 | fg_color = ['#3B8ED0', '#1F6AA5']
CTkFrame  corner_radius = 6 | fg_color = ['gray86', 'gray17']
CTkEntry  corner_radius = 6
```

Ou seja: a conformidade com o design system depende, hoje, de cada chamada passar
`corner_radius=0` e `fg_color=` no próprio construtor. Não é o que acontece.

### Alcance

Varredura por AST de `main.py` e `ui/*.py`, contando instanciações de widgets que têm raio
(`CTkButton`, `CTkFrame`, `CTkEntry`, `CTkTextbox`, `CTkScrollableFrame`, `CTkComboBox`,
`CTkOptionMenu`, `CTkSegmentedButton`, `CTkProgressBar`, `CTkSlider`, `CTkSwitch`,
`CTkCheckBox`, `CTkTabview`):

| Como foi instanciado | Quantidade |
| --- | --- |
| `corner_radius=0` explícito | 139 |
| `corner_radius` diferente de 0 | 1 |
| Sem `corner_radius`, herda 6 | 205 (59%) |
| **Total** | **345** |

Distribuição dos 205: `main.py` 143, `ui/components.py` 25, `ui/search_feed.py` 13,
`ui/query_builder.py` 12, `ui/credentials_tab.py` 6, `ui/ai_marking.py` 3,
`ui/projects_view.py` 2, `ui/research_context_bar.py` 1.

O único caso explícito fora da regra é `main.py:2675`, um `CTkFrame` de card com
`corner_radius=8`.

### Correção proposta

Criar `assets/theme/blicsa.json` no formato de tema do CustomTkinter, com `corner_radius: 0`
em toda classe de widget e as cores dos tokens, e carregá-lo em `main.py` antes de
`set_appearance_mode`. Isso corrige os 205 de uma vez, sem tocar em nenhum call site, e passa
a valer para widget novo escrito a partir de agora — que é o ponto: a regra deixa de depender
de disciplina em cada linha.

O `corner_radius=8` de `main.py:2675` sai junto, porque tema não vence argumento explícito.

Deliberadamente **não** se mexe nos 139 `corner_radius=0` existentes: ficam redundantes, não
errados, e removê-los seria um diff grande sem ganho de comportamento.

### Critério de aceitação

1. `assets/theme/blicsa.json` existe e é JSON válido, com `corner_radius: 0` em toda classe
   de widget que aceita raio.
2. Carregado o tema como o `main.py` o carrega, `CTkButton`, `CTkFrame`, `CTkEntry`,
   `CTkTextbox`, `CTkComboBox`, `CTkCheckBox` e `CTkProgressBar` reportam
   `cget("corner_radius") == 0` sem receber o argumento.
3. Nenhum `corner_radius` diferente de zero em `main.py` nem em `ui/`.
4. Nenhuma cor de fábrica do CustomTkinter (`#3B8ED0`, `#1F6AA5`, `gray86`, `gray17`) chega a
   widget nenhum: o tema define `fg_color` em todas as classes.
5. PNG da tela renderizada antes e depois, conferido: cantos retos onde antes havia
   arredondado.
6. Teste automatizado prendendo os itens 1 a 3, para não voltar.

---

## BUG 2 — Amarelo na paleta de clusters usada pelo app, e o guarda não vê

### Sintoma

O amarelo `#F5BE00` significa, no design system, "conteúdo gerado por IA" — está escrito em
`docs/inventario-ia.md` e em `ui/design_tokens.py`. Mas o terceiro cluster de qualquer mapa
sai amarelo. Um cluster é **dado**, extraído do corpus, então a cor afirma ao usuário algo
falso sobre a origem daquele agrupamento.

### Causa raiz, parte A: três paletas divergentes

| Arquivo | Índice 2 | Índice 7 | Amarelo? |
| --- | --- | --- | --- |
| `ui/design_tokens.py:28` | `#C97B2D` | `#8A6FB0` | não |
| `core/matrix_builders.py:14` | `#F5BE00` | `#C97B2D` | **sim** |
| `core/visualizer.py:82` (local, dentro de função) | `#F5BE00` | `#C97B2D` | **sim** |
| `ui/components.py:776` (local, dentro de função) | `#F5BE00` | `#C97B2D` | **sim** |

A de `ui/design_tokens.py` é a correta e a que o comentário do próprio arquivo justifica. É
também a única que **ninguém usa para desenhar mapa**.

Caminho real da cor até a tela:

1. `main.py:77` — `from core.matrix_builders import NetworkGenerator, CLUSTER_PALETTE`, a
   versão com amarelo.
2. `core/matrix_builders.py:131` — `_color_nodes` grava
   `CLUSTER_PALETTE[grp % len(CLUSTER_PALETTE)]` em `G.nodes[node]["color"]`.
3. `core/sigma_exporter.py:114` — o payload do mapa copia `attr.get("color", ...)`.
4. `main.py:5306` — a mesma paleta pinta os rótulos do filtro de clusters na interface.

Confirmado em execução, importando os dois módulos:

```
paleta usada (matrix_builders): ['#DF3117', '#1E4DA0', '#F5BE00', '#141414', ...]
paleta do design system      : ['#DF3117', '#1E4DA0', '#C97B2D', '#141414', ...]
amarelo na paleta usada? True
```

As duas redefinições locais (`core/visualizer.py:82` e `ui/components.py:776`) sombreiam o
import do topo do próprio módulo, então o import correto não ajuda.

### Causa raiz, parte B: o guarda está cego, e não só aqui

`tests/test_ai_marking.py::test_amarelo_nao_e_usado_fora_do_inventario` existe exatamente
para impedir isso. Ele varre todo `.py` rastreado procurando `YELLOW` ou `#F5BE00` fora de um
inventário de usos legítimos. Deveria estar vermelho. Está verde.

O motivo é uma linha:

```python
codigo = linha.split("#", 1)[0]     # descartar o comentário
```

A linha 14 de `core/matrix_builders.py` começa com `CLUSTER_PALETTE = ['#DF3117',`. O corte
no primeiro `#` acontece dentro da **primeira cor**, não num comentário:

```
linha 14: CLUSTER_PALETTE = ['#DF3117', '#1E4DA0', '#F5BE00', ...]
'codigo' que o teste examina: "CLUSTER_PALETTE = ['"
regex encontra amarelo? False
```

Isso não é um caso de borda desta linha. **Qualquer** `#F5BE00` que não seja o primeiro `#`
da linha é invisível para o guarda — numa lista de cores, num dicionário de tema, numa
chamada com dois argumentos de cor. O guarda dá garantia falsa em todo o repositório, e foi
ele que deixou este bug passar.

O segundo teste, `test_paleta_de_clusters_nao_tem_amarelo`, importa de `ui.design_tokens` e
portanto afirma algo verdadeiro sobre a paleta que não é usada. Também passa sem proteger
nada.

### Correção proposta

1. Uma só definição de `CLUSTER_PALETTE`, sem amarelo, na camada que todo mundo pode
   importar. `core/` não deve importar de `ui/`, então a definição vai para `core/` e
   `ui/design_tokens.py` a re-exporta, preservando `from ui.design_tokens import
   CLUSTER_PALETTE` como a API documentada dos tokens.
2. Apagar as duas redefinições locais de `core/visualizer.py:82` e `ui/components.py:776`.
3. Sincronizar a cópia em RGB de `scripts/verify_evidence.py`, senão o verificador de
   evidência procura por uma cor que não existe mais.
4. Trocar o `split("#", 1)[0]` por remoção real de comentário, via `tokenize`, que sabe a
   diferença entre `#` em literal de string e `#` de comentário.
5. Apontar `test_paleta_de_clusters_nao_tem_amarelo` para a paleta que o app usa de fato.

A ordem das cores muda: o que era amarelo no índice 2 passa a ser `#C97B2D`, e o índice 7
passa a `#8A6FB0`. É mudança visual deliberada, e é o ponto do bug.

### Critério de aceitação

1. `CLUSTER_PALETTE` definida uma única vez no repositório; todos os outros pontos importam.
2. `#F5BE00` não aparece em nenhuma paleta de cluster, em nenhum arquivo, nem em hex nem em
   RGB.
3. `test_amarelo_nao_e_usado_fora_do_inventario` detecta amarelo quando ele **não** é o
   primeiro `#` da linha. Verificado por teste novo, que injeta o caso e exige reprovação.
4. `test_paleta_de_clusters_nao_tem_amarelo` passa a importar a paleta que o mapa usa.
5. PNG de um mapa Sigma com três ou mais clusters, antes e depois, medido por
   `scripts/verify_evidence.py`: fração de pixels amarelos cai a zero nos nós, e os clusters
   continuam distinguíveis entre si.
6. A suíte inteira continua passando, com os 1.668 testes da linha de base.

---

## O que este patch não faz

- Não mexe nos 139 `corner_radius=0` redundantes.
- Não toca em versão, `CHANGELOG`, CI, commit nem release.
- Não resolve as ~118 strings fixas em português, nem as ~244 cores hex espalhadas pelo
  código fora dos tokens. Os dois são achados separados da auditoria, com escopo próprio.
- Não decide a questão pywebview contra navegador do sistema, que é decisão de projeto.
