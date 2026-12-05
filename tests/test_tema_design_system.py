"""O tema do design system é carregado de verdade, e vale raio zero em toda classe.

Por que existe: `assets/theme/blicsa.json` não existia, e ninguém percebeu. O
`set_appearance_mode("Light")` do `main.py` escolhe claro contra escuro DENTRO do tema
vigente, e sem arquivo o tema vigente era o de fábrica do CustomTkinter — raio 6 e azul
`#3B8ED0` em todo widget que não recebesse `corner_radius=0` e `fg_color=` no construtor,
que eram 205 dos 345. A regra inviolável de raio zero dependia de disciplina linha a linha.
Ver `docs/DIAGNOSTICO-TEMA-E-PALETA.md`.

Estes testes prendem as quatro coisas que falharam: o arquivo existe, carrega, zera o raio
de toda classe, e o `main.py` realmente o carrega.
"""

import ast
import json
from pathlib import Path

import customtkinter as ctk
import pytest

RAIZ = Path(__file__).parent.parent
TEMA = RAIZ / "assets" / "theme" / "blicsa.json"

#: Classes do tema que desenham canto. `CTkLabel` entra porque o tema também lhe dá raio.
CLASSES_COM_RAIO = (
    "CTkFrame", "CTkButton", "CTkLabel", "CTkEntry", "CTkCheckBox", "CTkSwitch",
    "CTkRadioButton", "CTkProgressBar", "CTkSlider", "CTkOptionMenu", "CTkComboBox",
    "CTkScrollbar", "CTkSegmentedButton", "CTkTextbox",
)

#: Cores do tema de fábrica do CustomTkinter. Nenhuma pode chegar a widget nenhum.
CORES_DE_FABRICA = ("#3B8ED0", "#1F6AA5", "#36719F", "#144870", "gray86", "gray17", "gray92")


@pytest.fixture(scope="module")
def tema() -> dict:
    return json.loads(TEMA.read_text(encoding="utf-8"))


def test_o_arquivo_de_tema_existe():
    assert TEMA.is_file(), f"sem {TEMA.relative_to(RAIZ)} vale o tema de fábrica, e a regra de raio zero cai"


def test_todo_valor_de_primeiro_nivel_e_um_dicionario(tema):
    """`ThemeManager.load_theme` faz `theme[chave].keys()` em TUDO que é de primeiro nível.

    Um valor que não seja dicionário (uma lista de comentário, por exemplo) levanta no meio
    do carregamento — e ele já substituiu o tema inteiro antes de levantar, então o app fica
    com o tema pela metade e nem abre.
    """
    erradas = {k: type(v).__name__ for k, v in tema.items() if not isinstance(v, dict)}
    assert not erradas, f"valores de primeiro nível que não são objeto: {erradas}"


def test_raio_zero_em_toda_classe_do_tema(tema):
    fora = {}
    for classe in CLASSES_COM_RAIO:
        assert classe in tema, f"{classe} não está no tema — herdaria o padrão de fábrica"
        for chave in ("corner_radius", "button_corner_radius"):
            if chave in tema[classe] and tema[classe][chave] != 0:
                fora[f"{classe}.{chave}"] = tema[classe][chave]
    assert not fora, f"raio diferente de zero no tema: {fora}"


def test_nenhuma_cor_de_fabrica_no_tema(tema):
    achadas = []
    for classe, valores in tema.items():
        if classe.startswith("_"):          # blocos de nota, não são widget
            continue
        texto = json.dumps(valores)
        for cor in CORES_DE_FABRICA:
            if cor.lower() in texto.lower():
                achadas.append(f"{classe}: {cor}")
    assert not achadas, f"cor do tema de fábrica dentro do tema do Blicsa: {achadas}"


def test_o_tema_carregado_zera_o_raio_dos_widgets():
    """O que importa não é o JSON, é o que o widget reporta depois de carregado."""
    ctk.set_default_color_theme(str(TEMA))
    raiz = ctk.CTk()
    try:
        casos = [
            (ctk.CTkButton, {}), (ctk.CTkFrame, {}), (ctk.CTkEntry, {}),
            (ctk.CTkTextbox, {}), (ctk.CTkCheckBox, {}), (ctk.CTkProgressBar, {}),
            (ctk.CTkSlider, {}), (ctk.CTkSwitch, {}), (ctk.CTkRadioButton, {}),
            (ctk.CTkScrollbar, {}), (ctk.CTkScrollableFrame, {}),
            (ctk.CTkComboBox, {"values": ["a"]}), (ctk.CTkOptionMenu, {"values": ["a"]}),
            (ctk.CTkSegmentedButton, {"values": ["a", "b"]}),
        ]
        fora = {}
        for cls, kwargs in casos:
            widget = cls(raiz, **kwargs)
            raio = widget.cget("corner_radius")
            if raio != 0:
                fora[cls.__name__] = raio
        assert not fora, f"widget desenhando com canto arredondado por padrão: {fora}"
    finally:
        raiz.destroy()


def test_o_main_carrega_o_tema():
    """O arquivo não serve de nada se ninguém chamar `set_default_color_theme`."""
    fonte = (RAIZ / "main.py").read_text(encoding="utf-8")
    assert "set_default_color_theme" in fonte, "o main.py não carrega tema nenhum"
    assert "blicsa.json" in fonte, "o main.py não aponta para assets/theme/blicsa.json"


def test_nenhum_corner_radius_diferente_de_zero_no_codigo():
    """Tema não vence argumento explícito: um `corner_radius=8` numa chamada ainda arredonda."""
    fora = []
    for caminho in [RAIZ / "main.py"] + sorted((RAIZ / "ui").glob("*.py")):
        arvore = ast.parse(caminho.read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            if not isinstance(no, ast.Call):
                continue
            for kw in no.keywords:
                if kw.arg not in ("corner_radius", "button_corner_radius"):
                    continue
                if isinstance(kw.value, ast.Constant) and kw.value.value != 0:
                    fora.append(f"{caminho.relative_to(RAIZ)}:{kw.value.lineno}: {kw.value.value}")
    assert not fora, "raio de canto diferente de zero no código:\n" + "\n".join(fora)
