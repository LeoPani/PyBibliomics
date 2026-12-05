"""Tokens que o núcleo e a interface compartilham.

Existe para que a paleta de clusters tenha UMA definição. Antes havia três, e elas
divergiam: `ui/design_tokens.py` sem amarelo (a correta, documentada), e
`core/matrix_builders.py`, `core/visualizer.py` e `ui/components.py` com o amarelo da marca
no índice 2 — a versão que o app de fato usava para pintar os nós do mapa. O terceiro
cluster de todo mapa saía amarelo. Ver `docs/DIAGNOSTICO-TEMA-E-PALETA.md`.

Fica em `core/` e não em `ui/` por causa da camada: `core/matrix_builders.py`,
`core/visualizer.py`, `core/map_controls.py` e `core/artigos_conectados.py` precisam da
paleta, e núcleo não importa interface. `ui/design_tokens.py` re-exporta, então
`from ui.design_tokens import CLUSTER_PALETTE` continua valendo como a API dos tokens.
Este módulo não importa nada de propósito: quem o importa não paga por pandas nem networkx.
"""

#: Cores dos clusters do mapa. **Sem amarelo de propósito**: nó do mapa é DADO, e o amarelo
#: do design system significa "gerado por IA" (ver `docs/inventario-ia.md`). Um
#: cluster amarelo seria lido como "este cluster foi gerado por IA", que é falso.
CLUSTER_PALETTE = [
    "#DF3117",   # vermelho de marca
    "#1E4DA0",   # azul de marca
    "#C97B2D",   # ocre — ocupa o lugar onde estava o amarelo
    "#141414",   # tinta
    "#7A9E7E",   # verde dessaturado
    "#B65CA2",   # magenta dessaturado
    "#5CB0B8",   # ciano dessaturado
    "#8A6FB0",   # violeta dessaturado
]
