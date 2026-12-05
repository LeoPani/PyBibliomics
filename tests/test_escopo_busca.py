"""Escopo da string no OpenAlex: título, resumo e palavras-chave por padrão.

Origem: auditoria de relevância de 05/12/2026 (`docs/auditoria-relevancia-2026-12/`). Com as
quatro strings dos projetos, `default.search` (que inclui o texto completo) trazia de
1.421 a 2.968 trabalhos e 12% de relevantes numa amostra rotulada de 200; em título,
resumo e palavras-chave vinham de 78 a 213, com 57% de relevantes.

O que estes testes seguram:

* o campo padrão da string e da linha "Tudo" é `title_abstract_keywords.search`;
* `texto_completo=True` volta ao `default.search`, para quem quer abrangência;
* `TITLE-ABS-KEY(...)` vira o campo que o nome diz;
* busca, contagem, navegação e facetas usam o MESMO campo (senão "Encontrados" e a lista
  falam de conjuntos diferentes);
* a contagem do outro escopo troca só o escopo;
* a tela grava o escopo explícito, e uma busca antiga sem a chave é refeita com texto
  completo, como foi feita.
"""
import json
import urllib.parse

import pytest

from core.sources.openalex import OpenAlexProvider
from tests.conftest import serve

FOCO = "title_abstract_keywords.search"
COMPLETO = "default.search"
VAZIA = json.dumps({"meta": {"count": 0}, "results": []})


def _filtro(url: str) -> str:
    return urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("filter", [""])[0]


@pytest.fixture
def prov():
    return OpenAlexProvider(api_key="")


# ── montagem do filtro ───────────────────────────────────────────────────────

def test_string_vai_para_titulo_resumo_e_palavras_chave_por_padrao(prov):
    assert prov._oa_filter('"patent" AND "grace period"', {}) == \
        f'{FOCO}:"patent" AND "grace period"'


def test_texto_completo_volta_ao_default_search(prov):
    assert prov._oa_filter("bibliometric", {"texto_completo": True}) == f"{COMPLETO}:bibliometric"


def test_texto_completo_falso_explicito_e_o_mesmo_que_ausente(prov):
    assert prov._oa_filter("x", {"texto_completo": False}) == prov._oa_filter("x", {})


def test_linha_tudo_segue_o_escopo_e_as_outras_nao(prov):
    campos = [("all", "bert"), ("title", "patent"), ("abstract", "novelty")]
    foco = prov._oa_filter("", {"fields": campos}).split(",")
    assert foco == [f"{FOCO}:bert", "title.search:patent", "title_and_abstract.search:novelty"]
    completo = prov._oa_filter("", {"fields": campos, "texto_completo": True}).split(",")
    assert completo[0] == f"{COMPLETO}:bert"
    assert completo[1:] == foco[1:]


def test_filtros_de_ano_e_tipo_continuam_antes_da_string(prov):
    flt = prov._oa_filter("ml", {"year_start": "2019", "year_end": "2021", "type": "article"})
    assert flt == f"publication_year:2019-2021,type:article,{FOCO}:ml"


# ── os quatro caminhos de requisição usam o mesmo campo ──────────────────────

def test_importacao_usa_o_escopo(prov):
    with serve([VAZIA]) as rec:
        list(prov.search("bibliometric", {}, max_results=10))
    assert _filtro(rec.calls[0]) == f"{FOCO}:bibliometric"


def test_importacao_com_texto_completo(prov):
    with serve([VAZIA]) as rec:
        list(prov.search("bibliometric", {"texto_completo": True}, max_results=10))
    assert _filtro(rec.calls[0]) == f"{COMPLETO}:bibliometric"


def test_title_abs_key_vira_o_campo_que_o_nome_diz(prov):
    with serve([VAZIA]) as rec:
        list(prov.search('TITLE-ABS-KEY("design science")', {}, max_results=10))
    assert _filtro(rec.calls[0]) == f'{FOCO}:design science'


def test_contagem_e_navegacao_e_faceta_usam_o_mesmo_campo(prov):
    corpo_lista = json.dumps({"meta": {"count": 7}, "results": []})
    corpo_faceta = json.dumps({"group_by": []})
    with serve([corpo_lista, corpo_lista, corpo_faceta]) as rec:
        prov.count("x", {})
        prov.browse("x", {}, page=1)
        prov.facet("type", "x", {})
    assert [_filtro(u) for u in rec.calls] == [f"{FOCO}:x"] * 3


# ── contagem comparativa ─────────────────────────────────────────────────────

def test_contagem_do_outro_escopo_troca_so_o_escopo(prov):
    corpo = json.dumps({"meta": {"count": 1421}, "results": []})
    with serve([corpo, corpo]) as rec:
        assert prov.contagem_do_outro_escopo("q", {"year_start": "2020", "year_end": "2020"}) == 1421
        prov.contagem_do_outro_escopo("q", {"texto_completo": True})
    assert _filtro(rec.calls[0]) == f"publication_year:2020-2020,{COMPLETO}:q"
    assert _filtro(rec.calls[1]) == f"{FOCO}:q"


def test_contagem_do_outro_escopo_nao_altera_os_filtros_de_quem_chamou(prov):
    filtros = {"texto_completo": False}
    with serve([json.dumps({"meta": {"count": 1}, "results": []})]):
        prov.contagem_do_outro_escopo("q", filtros)
    assert filtros == {"texto_completo": False}


def test_crossref_e_pubmed_nao_oferecem_escopo():
    from core.sources import CrossrefProvider, PubMedProvider
    assert not hasattr(CrossrefProvider, "contagem_do_outro_escopo")
    assert not hasattr(PubMedProvider, "contagem_do_outro_escopo")


# ── frases (sem janela) ──────────────────────────────────────────────────────

def test_frases_do_escopo_nas_tres_linguas():
    """Toda chave nova existe nos três catálogos e aceita o `{n}`."""
    catalogos = {}
    for lang in ("pt_BR", "en", "fr"):
        with open(f"locales/{lang}.json", encoding="utf-8") as f:
            catalogos[lang] = json.load(f)
    chaves = ["search.fulltext", "search.fulltext_hint", "search.scope_note.focus", "search.scope_note.focus_cmp",
              "search.scope_note.fulltext", "search.scope_note.fulltext_cmp",
              "search.trail_scope_focus", "search.trail_scope_fulltext"]
    for lang, cat in catalogos.items():
        for k in chaves:
            assert k in cat, f"{k} faltando em {lang}"
            if k.endswith("_cmp") or k.startswith("search.trail_scope"):
                assert "{n}" in cat[k], f"{k} em {lang} sem o número"


def test_nota_do_escopo_monta_a_frase_certa():
    import main as M
    from core.i18n import t
    nota = M._nota_do_escopo
    assert nota({}, None) == t("search.scope_note.focus")
    assert nota({"texto_completo": True}, None) == t("search.scope_note.fulltext")
    assert "1.421" in nota({}, 1421)
    assert nota({}, 1421) == t("search.scope_note.focus_cmp", n="1.421")
    assert nota({}, 165, trilha=True) == t("search.trail_scope_focus", n="165")
    assert nota({"texto_completo": True}, 165, trilha=True) == \
        t("search.trail_scope_fulltext", n="165")
    # Sem a contagem, a trilha não ganha elo nenhum (nada de "None").
    assert nota({}, None, trilha=True) == ""


def test_dica_do_escopo_so_aparece_no_openalex_da_coletar():
    import main as M
    from core.i18n import t
    texto = M.BlicsaApp._texto_escopo_coletar
    assert texto("openalex") == t("search.scope.openalex") + " " + t("search.fulltext_hint")
    assert texto("crossref") == t("search.scope.crossref")
    # O cabeçalho dos resultados usa só a explicação da fonte, sem a dica repetida.
    assert t("search.fulltext_hint") not in t("search.scope.openalex")


# ── tela ─────────────────────────────────────────────────────────────────────

@pytest.fixture
def app(monkeypatch):
    import main as blicsa_main
    for nome in ("showinfo", "showwarning", "showerror"):
        monkeypatch.setattr(blicsa_main.messagebox, nome, lambda *a, **k: None)
    monkeypatch.setattr(blicsa_main.webbrowser, "open", lambda *a, **k: True)
    try:
        a = blicsa_main.BlicsaApp()
    except Exception as exc:  # sem display
        pytest.skip(f"Tk indisponível: {exc}")
    a._demo_no_browser = True
    a.withdraw()
    yield a
    try:
        a._on_app_close()
    except Exception:
        pass


def test_opcao_desmarcada_por_padrao_e_gravada_explicita(app):
    assert app._search_fulltext_var.get() is False
    assert app._aplicar_escopo({}, "openalex") == {"texto_completo": False}
    app._search_fulltext_var.set(True)
    assert app._aplicar_escopo({}, "openalex") == {"texto_completo": True}


def test_outras_bases_nao_recebem_a_chave(app):
    app._search_fulltext_var.set(True)
    assert app._aplicar_escopo({}, "crossref") == {}
    assert app._aplicar_escopo({}, "pubmed") == {}


def test_opcao_desabilitada_fora_do_openalex(app):
    app._search_provider_var.set("crossref")
    app.update_idletasks()
    assert app._search_fulltext_chk.cget("state") == "disabled"
    app._search_provider_var.set("openalex")
    app.update_idletasks()
    assert app._search_fulltext_chk.cget("state") == "normal"


def test_refazer_busca_antiga_sem_a_chave_usa_texto_completo(app):
    """Antes desta opção o OpenAlex procurava sempre no texto completo."""
    app._rerun_search_entry({"detail": {"provider": "openalex", "query": "x", "filters": {}}})
    assert app._search_fulltext_var.get() is True


def test_refazer_busca_nova_respeita_o_que_foi_gravado(app):
    app._search_fulltext_var.set(True)
    app._rerun_search_entry({"detail": {"provider": "openalex", "query": "x",
                                        "filters": {"texto_completo": False}}})
    assert app._search_fulltext_var.get() is False


def test_busca_pela_tela_leva_o_escopo_ate_a_navegacao(app, monkeypatch):
    capturado = {}
    monkeypatch.setattr(type(app), "_open_browse",
                        lambda self, q, p, f, m=0: capturado.update(q=q, p=p, f=f))
    app._search_provider_var.set("openalex")
    app._search_query_entry.delete(0, "end")
    app._search_query_entry.insert(0, '"patent" AND "grace period"')
    app._on_gui_search()
    assert capturado["f"]["texto_completo"] is False
    app._search_fulltext_var.set(True)
    app._on_gui_search()
    assert capturado["f"]["texto_completo"] is True


def test_trilha_ganha_o_elo_do_outro_escopo():
    import threading
    import main as M
    from core.i18n import t

    class Prov:
        def contagem_do_outro_escopo(self, q, f, cancel_event=None):
            return 1421

    class Quebrado:
        def contagem_do_outro_escopo(self, q, f, cancel_event=None):
            raise OSError("sem rede")

    ev = threading.Event()
    assert M._contar_outro_escopo([Prov()], "q", {"texto_completo": False}, ev) == 1421
    assert M._nota_do_escopo({}, 1421, trilha=True) == t("search.trail_scope_focus", n="1.421")
    # Falha de rede na contagem extra não derruba a busca: vira None e o elo some.
    assert M._contar_outro_escopo([Quebrado()], "q", {}, ev) is None
    # Base sem escopo (Crossref, PubMed) ou lista vazia: nada.
    assert M._contar_outro_escopo([object()], "q", {}, ev) is None
    assert M._contar_outro_escopo([], "q", {}, ev) is None
    ev.set()
    assert M._contar_outro_escopo([Prov()], "q", {}, ev) is None


def test_busca_grava_a_contagem_do_outro_escopo_no_backlog(tmp_path, monkeypatch):
    """A busca do OpenAlex termina, a contagem extra roda e a linha `search` do backlog
    leva a trilha com o elo do escopo e os filtros com `texto_completo`."""
    from types import SimpleNamespace
    import threading
    import main
    import core.sources
    from core import project
    from core.i18n import t
    monkeypatch.setattr(project, "PROJECTS_DIR", tmp_path)
    slug = project.create_project("Escopo")
    ev = threading.Event()
    app = SimpleNamespace(_active_project=slug, _search_cancel_event=ev,
                          after=lambda *a: None, _set_busy=lambda *a: None,
                          _set_idle=lambda *a: None, _on_feed_import=lambda *a: None)
    app._backlog = lambda action, detail: main.BlicsaApp._backlog(app, action, detail)

    class Prov:
        total_available = 165
        stop_reason = "fim dos resultados"

        def search(self, query, max_results, progress_cb, filters, cancel_event):
            yield dict(title="Um artigo", language="en")

        def contagem_do_outro_escopo(self, q, f, cancel_event=None):
            return 1421

    monkeypatch.setattr(core.sources, "OpenAlexProvider", Prov)
    main.BlicsaApp._search_worker(app, "q", "openalex", 10, {"texto_completo": False}, ev)
    entradas = project.load_backlog(slug)
    assert len(entradas) == 1 and entradas[0]["action"] == "search"
    detalhe = entradas[0]["detail"]
    assert detalhe["filters"]["texto_completo"] is False
    assert detalhe["encontrados_outro_escopo"] == 1421


def test_busca_sem_escopo_nao_grava_o_campo(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import threading
    import main
    import core.sources
    from core import project
    monkeypatch.setattr(project, "PROJECTS_DIR", tmp_path)
    slug = project.create_project("SemEscopo")
    ev = threading.Event()
    app = SimpleNamespace(_active_project=slug, _search_cancel_event=ev,
                          after=lambda *a: None, _set_busy=lambda *a: None,
                          _set_idle=lambda *a: None, _on_feed_import=lambda *a: None)
    app._backlog = lambda action, detail: main.BlicsaApp._backlog(app, action, detail)

    class Prov:
        def search(self, query, max_results, progress_cb, filters, cancel_event):
            yield dict(title="Um artigo", language="en")

    monkeypatch.setattr(core.sources, "PubMedProvider", Prov)
    main.BlicsaApp._search_worker(app, "q", "pubmed", 10, {}, ev)
    detalhe = project.load_backlog(slug)[0]["detail"]
    assert "encontrados_outro_escopo" not in detalhe
