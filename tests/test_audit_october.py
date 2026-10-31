"""Reproductions recorded before the October audit fixes; all data are synthetic."""
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlparse

import pandas as pd
import pytest

from core.browse import BrowseSession
from core.matrix_builders import NetworkGenerator
from core.sources.crossref import CrossrefProvider
from core.sources.pubmed import PubMedProvider


def corpus(**kwargs):
    base = dict(title=['Alpha', 'Beta'], keywords=['a; b', 'a; b'],
                authors=['Silva', 'Costa'], year=[2020, 2022], citations=[0, 10],
                references=['r1; r1; r2', 'r1; r2'])
    base.update(kwargs)
    return pd.DataFrame(base)


def test_cocitation_duplicate_reference_is_not_a_self_loop():
    g = NetworkGenerator(corpus()).build_cocitation_network(min_cocitations=1)
    assert not list(__import__('networkx').selfloop_edges(g))
    assert g['r1']['r2']['weight'] == 2


def test_missing_year_does_not_prevent_keyword_map():
    g = NetworkGenerator(corpus(year=[float('nan'), 2022])).build_keyword_cooccurrence(1)
    assert len(g) == 2
    assert g.nodes['a']['year_mean'] == 2022


def test_thesaurus_overlay_uses_exact_source_documents():
    df = corpus(keywords=['old; b', 'new; b'], year=[2000, 2020], citations=[0, 10])
    g = NetworkGenerator(df).build_keyword_cooccurrence(1, thesaurus={'old': 'new'})
    assert g.nodes['new']['year_mean'] == 2010
    assert g.nodes['new']['citations_mean'] == 5


def test_minimal_incomplete_corpus_can_generate_map():
    g = NetworkGenerator(pd.DataFrame({'keywords': ['a; b']})).build_keyword_cooccurrence(1)
    assert len(g) == 2
    assert g.nodes['a']['citations_mean'] is None


def test_top_nodes_tie_is_stable():
    df = corpus(keywords=['z; y', 'b; a'])
    g = NetworkGenerator(df).build_keyword_cooccurrence(1, max_nodes=2)
    assert set(g) == {'a', 'b'}


def test_crossref_article_is_translated_consistently(monkeypatch):
    p = CrossrefProvider()
    calls = []
    def fetch(url, **kw):
        calls.append(parse_qs(urlparse(url).query))
        return json.dumps({'message': {'total-results': 0, 'items': []}})
    monkeypatch.setattr(p, 'fetch_url', fetch)
    p.count('x', {'type': 'article'})
    p.browse('x', {'type': 'article'})
    list(p.search('x', {'type': 'article'}))
    assert all('type:journal-article' in c['filter'][0] for c in calls)


def test_crossref_browse_must_not_silently_ignore_local_filters(monkeypatch):
    p = CrossrefProvider()
    monkeypatch.setattr(p, 'fetch_url', lambda *a, **kw: json.dumps({'message': {
        'items': [{'title': ['Closed English'], 'language': 'en'}], 'total-results': 1}}))
    # Browsing cannot promise exact totals for local filters; require explicit import.
    with pytest.raises(ValueError):
        p.browse('x', {'language': 'pt', 'is_oa': True})


def test_crossref_ascending_date_is_not_reversed(monkeypatch):
    p = CrossrefProvider()
    calls = []
    def fetch(url, **kw):
        calls.append(parse_qs(urlparse(url).query))
        return json.dumps({'message': {'items': [], 'total-results': 0}})
    monkeypatch.setattr(p, 'fetch_url', fetch)
    p.browse('x', {'sort': 'date', 'order': 'asc'})
    assert calls[0]['order'] == ['asc']


def test_pubmed_query_or_is_grouped_before_filters():
    term = PubMedProvider(api_key='')._term('alpha OR beta', {'language': 'pt'})
    assert term.startswith('(alpha OR beta) AND ')


def test_stale_page_does_not_overwrite_session_or_cache():
    entered, release = threading.Event(), threading.Event()
    class Provider:
        def browse(self, query, filters, page, **kwargs):
            if page == 1:
                entered.set()
                assert release.wait(5)
            return [{'title': f'p{page}'}], page * 100
    s = BrowseSession(Provider(), 'x')
    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(s.fetch_page, 1)
        assert entered.wait(5)
        second = s.fetch_page(2)
        release.set()
        old = first.result()
    assert old.page == 1
    assert second.page == 2
    assert s.total == 200
    assert s.is_current(second.token)
    cached = s.fetch_page(1)
    assert cached.page == 1 and cached.records[0]['title'] == 'p1'


def test_sort_change_invalidates_pending_response():
    s = BrowseSession(object(), 'x')
    token = s.next_token()
    s.set_sort('date_asc')
    assert not s.is_current(token)


def test_failed_project_save_preserves_previous_file(tmp_path):
    from core.project import save_blicsa_project
    target = tmp_path / 'previous.blicsa'
    target.write_bytes(b'previous data')
    with pytest.raises(TypeError):
        save_blicsa_project(str(target), corpus(), {'bad': object()}, {}, None, {})
    assert target.read_bytes() == b'previous data'


def test_cancelled_fetch_cannot_return_cached_results():
    from core.sources.base import SearchProvider
    p = SearchProvider(cache={'https://example.test': 'cached'})
    event = threading.Event()
    event.set()
    with pytest.raises(InterruptedError):
        p.fetch_url('https://example.test', cancel_event=event)


def test_binary_count_is_honored_in_map_and_preview():
    df = corpus(keywords=['a; a; a; b', 'b'])
    gen = NetworkGenerator(df)
    g = gen.build_keyword_cooccurrence(2, binary_count=True)
    assert set(g) == {'b'}
    _, counts, _, _ = gen.get_candidate_terms(binary_count=True)
    assert counts['a'] == 1
    assert NetworkGenerator(df).build_keyword_cooccurrence(2, binary_count=False).has_node('a')


def test_selecting_both_oa_facets_means_either():
    from core.browse import build_filters
    assert 'is_oa' not in build_filters({}, {'is_oa': ['true', 'false']})


def test_old_session_callback_cannot_render_in_new_session():
    from types import SimpleNamespace
    from main import BlicsaApp
    old, current = BrowseSession(object()), BrowseSession(object())
    old_token, current_token = old.next_token(), current.next_token()
    assert old_token == current_token  # the collision that defeated token-only guards
    view = SimpleNamespace(winfo_exists=lambda: True)
    app = SimpleNamespace(_browse_session=current, search_feed_view=view)
    # If this does not return before rendering, the deliberately minimal fake raises.
    BlicsaApp._browse_render(app, SimpleNamespace(token=old_token), origin=old)
    BlicsaApp._browse_render_facets(app, {}, origin=old, token=old_token)


def test_map_cancel_does_not_start_processing():
    from core.visualizer import compute_fa2_layout
    import networkx as nx
    event = threading.Event()
    event.set()
    with pytest.raises(InterruptedError):
        NetworkGenerator(corpus(), cancel_event=event).build_keyword_cooccurrence(1)
    with pytest.raises(InterruptedError):
        compute_fa2_layout(nx.path_graph(4), cancel_event=event)


def test_sigma_failed_serialization_keeps_previous_map(tmp_path, monkeypatch):
    import core.sigma_exporter as exporter
    import networkx as nx
    p = tmp_path / 'graph.json'
    p.write_text('previous payload')
    monkeypatch.setattr(exporter.json, 'dump', lambda *a, **kw: (_ for _ in ()).throw(OSError('disk full')))
    with pytest.raises(OSError):
        exporter.export_sigma_json(nx.Graph(), {}, str(p))
    assert p.read_text() == 'previous payload'
    assert [f.name for f in tmp_path.iterdir()] == ['graph.json']


def test_crossref_local_filter_trail_and_cancel_repeat(monkeypatch):
    p = CrossrefProvider()
    pages = iter([
        {'items': [dict(DOI='10.test/a', title=['Português'], language='pt', license=[{'URL': 'https://creativecommons.org/licenses/by/4.0/'}]),
                   dict(DOI='10.test/b', title=['English'], language='en', license=[{'URL': 'https://creativecommons.org/licenses/by/4.0/'}]),
                   dict(DOI='10.test/c', title=['Closed'], language='pt')], 'total-results': 3, 'next-cursor': 'same'},
        {'items': [], 'total-results': 3},
    ])
    monkeypatch.setattr(p, 'fetch_url', lambda *a, **kw: json.dumps({'message': next(pages)}))
    records = list(p.search('x', {'language': 'pt', 'is_oa': True}, max_results=20))
    assert [r['doi'] for r in records] == ['10.test/a']
    assert p.records_scanned == 3
    assert p.language_filtered_count == 1
    assert p.oa_filtered_count == 1
    assert p.records_scanned == len(records) + p.language_filtered_count + p.oa_filtered_count
    assert p.total_available == 3 and not p.stop_error


@pytest.mark.parametrize('provider_name', ['crossref', 'pubmed', 'openalex'])
@pytest.mark.parametrize('years', [{}, {'year_start': 2020}, {'year_end': 2022}, {'year_start': 2020, 'year_end': 2022}])
def test_year_language_type_combination_request_contract(provider_name, years, monkeypatch):
    from core.sources import CrossrefProvider, PubMedProvider, OpenAlexProvider
    cls = dict(crossref=CrossrefProvider, pubmed=PubMedProvider, openalex=OpenAlexProvider)[provider_name]
    p = cls() if provider_name == 'crossref' else cls(api_key='')
    calls = []
    def fetch(url, **kwargs):
        calls.append(parse_qs(urlparse(url).query))
        return json.dumps({'message': {'total-results': 0, 'items': []}, 'meta': {'count': 0}, 'results': [], 'esearchresult': {'count': '0', 'idlist': []}})
    monkeypatch.setattr(p, 'fetch_url', fetch)
    list(p.search('alpha OR beta', years | {'language': 'pt', 'type': 'article', 'is_oa': True}, max_results=5))
    params = calls[0]
    if provider_name == 'pubmed':
        term = params['term'][0]
        assert '(alpha OR beta)' in term and 'por[LA]' in term
        assert 'Journal Article[PT]' in term and 'free full text[SB]' in term
    else:
        f = params['filter'][0]
        assert ('type:journal-article' if provider_name == 'crossref' else 'type:article') in f
        if provider_name == 'openalex':
            assert 'language:pt' in f and 'is_oa:true' in f
    for key, value in years.items():
        # Start/end may be converted to strict OpenAlex comparisons for inclusive bounds.
        expected = value + (-1 if key == 'year_start' else 1) if provider_name == 'openalex' and len(years) == 1 else value
        assert str(expected) in str(params)


def test_crossref_network_failure_preserves_partial_and_marks_error(monkeypatch):
    p = CrossrefProvider()
    calls = 0
    def fetch(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls > 1:
            raise ConnectionError('offline')
        return json.dumps({'message': {'total-results': 20, 'next-cursor': 'next',
              'items': [{'title': ['First'], 'DOI': '10.test/1', 'language': 'pt'}]}})
    monkeypatch.setattr(p, 'fetch_url', fetch)
    records = list(p.search('x', max_results=10))
    assert len(records) == 1 and p.stop_error and p.total_available == 20
    assert p.pages_fetched == 2


def test_crossref_cancellation_is_not_reported_as_network_error(monkeypatch):
    p = CrossrefProvider()
    def fetch(*args, **kwargs):
        raise InterruptedError('cancel')
    monkeypatch.setattr(p, 'fetch_url', fetch)
    with pytest.raises(InterruptedError):
        list(p.search('x'))
    assert p.stop_reason == 'cancelado' and not p.stop_error


def test_direct_citations_preserve_both_directions_and_project(tmp_path):
    from core.project import save_blicsa_project, load_blicsa_project
    from core.sigma_exporter import build_sigma_payload
    from core.visualizer import compute_fa2_layout
    from core.map_controls import prune_network
    df = corpus(doi=['10.1234/a', '10.1234/b'], references=['10.1234/b', '10.1234/a'])
    gen = NetworkGenerator(df)
    g = gen.build_direct_citation_network(1)
    assert g.is_directed() and g.number_of_edges() == 2
    prune_network(g, largest_component=True)
    pos = compute_fa2_layout(g, iterations=2)
    assert build_sigma_payload(g, pos)['options']['type'] == 'directed'
    target = tmp_path / 'directed.blicsa'
    save_blicsa_project(str(target), df, {}, pos, g, {})
    loaded = load_blicsa_project(str(target))['G']
    assert loaded.is_directed() and set(loaded.edges) == set(g.edges)
    from core.map_controls import export_svg
    assert 'marker-end="url(#citation-arrow)"' in export_svg(g, pos, str(tmp_path/'directed.svg'))


def test_svg_overlay_zero_citations_matches_sigma(tmp_path):
    import networkx as nx
    from core.map_controls import export_svg
    from core.map_render import overlay_color
    g = nx.Graph()
    g.add_node('zero', citations_mean=0, size=10)
    g.add_node('ten', citations_mean=10, size=10)
    svg = export_svg(g, {'zero': (0,0), 'ten': (1,1)}, str(tmp_path/'test.svg'), mode='overlay', metric='avg_citations')
    assert f'fill="{overlay_color(0, 0, 10)}"' in svg


def test_relevance_sort_can_replace_initial_citation_sort():
    s = BrowseSession(object(), base_filters={'sort': 'citations'})
    s.set_sort('relevance')
    assert 'sort' not in s.current_filters()
    s.set_sort('date_asc')
    assert s.current_filters()['order'] == 'asc'
    s.set_sort('date_desc')
    assert 'order' not in s.current_filters()


def test_layout_honors_edge_weights():
    import networkx as nx
    from core.visualizer import compute_fa2_layout
    g = nx.path_graph(4)
    nx.set_edge_attributes(g, 1.0, 'weight')
    before = compute_fa2_layout(g, iterations=20)
    g[0][1]['weight'] = 100.0
    after = compute_fa2_layout(g, iterations=20)
    assert any(abs(before[n][0] - after[n][0]) > 1e-6 for n in g)


def test_pubmed_print_and_online_years_are_both_preserved():
    r = PubMedProvider(api_key='')._record_from_medline({'TI':'Example', 'DP':'2024 Jan', 'DEP':'20220824'})
    assert r['year'] == 2024 and r['year_online'] == 2022
    assert r['publication_date'] == '2024 Jan' and r['electronic_publication_date'] == '20220824'


def test_percentage_limit_cannot_override_explicit_node_cap():
    from core.map_controls import combine_node_limits
    assert combine_node_limits(100, 500, 80) == 100
    assert combine_node_limits(100, 500, 10) == 50
    assert combine_node_limits(0, 500, 80) == 400
    assert combine_node_limits(0, 0, 50) == 0
    assert combine_node_limits(100, 0, 50) == 100



def test_online_year_badge_handles_missing_values_after_merging_sources():
    from ui.search_feed import _online_year_label
    assert _online_year_label({'year': 2024, 'year_online': float('nan')}) == ''
    assert _online_year_label({'year': 2024, 'year_online': None}) == ''
    assert _online_year_label({'year': 2024, 'year_online': float('inf')}) == ''
    assert '2022' in _online_year_label({'year': 2024, 'year_online': 2022.0})
    assert _online_year_label({'year': 2022.0, 'year_online': 2022.0}) == ''


def test_gallery_inline_payload_preserves_script_tag_as_data():
    from core.sigma_exporter import inline_graph_data
    raw = json.dumps({'label': 'Autor </script> <b> & ação', 'separator': '\u2028'}, ensure_ascii=False)
    template = 'const response = await fetch("graph.json"); data = await response.json();'
    result = inline_graph_data(template, raw)
    assert '</script>' not in result.lower()
    assert json.loads(result.removeprefix('data = ').removesuffix(';')) == json.loads(raw)
