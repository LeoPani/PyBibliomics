PAPER = "#F6F4EE"
INK = "#141414"
RED = "#DF3117"
RED_HOVER = "#B82812"
BLUE = "#1E4DA0"
YELLOW = "#F5BE00"
MUTED = "#8A877F"
WHITE_CARD = "#FFFFFF"

CONTENT_BG = PAPER
SIDEBAR_BG = WHITE_CARD
CARD_BG = WHITE_CARD
CARD2_BG = "#F9F9F9"
ACCENT = RED
ACCENT_HOV = RED_HOVER
TEXT_MAIN = INK
TEXT_MUTED = MUTED
INK_HOV = "#333333"
BLUE_HOV = "#163a78"
YELLOW_HOV = "#c99a00"
RED_HOV = RED_HOVER

CORNER_RADIUS = 0
SPACING_GRID = 8
#: Cores dos clusters do mapa. **Sem amarelo de propósito**: nó do mapa é DADO, e o amarelo
#: do design system significa "gerado por IA" (ver docs/inventario-ia.md). Um cluster amarelo
#: seria lido como "este cluster foi gerado por IA", que é falso.
#: A lista mora em `core/design_tokens.py` porque o núcleo também precisa dela e núcleo não
#: importa interface; aqui fica a re-exportação, que é a API documentada dos tokens.
from core.design_tokens import CLUSTER_PALETTE   # noqa: E402,F401
FONT_FAMILY = ("Archivo", "Segoe UI", "Helvetica")
