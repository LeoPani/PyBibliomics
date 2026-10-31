"""Independent small oracles for the deeper scientific/history review.

The four-author fixture is VOSviewer manual 1.6.20, figures 7 and 8.
Expected numbers are specified by hand, independently of the implementation.
"""
import json

import pandas as pd
import pytest

from core.matrix_builders import NetworkGenerator
from core import project


def test_fractional_coauthorship_matches_published_four_author_example():
    df = pd.DataFrame({'authors': ['A1; A2; A3', 'A1; A3', 'A2; A4']})
    g = NetworkGenerator(df).build_coauthorship_network(1, 'fractional')
    assert dict(((a, b), d['weight']) for a, b, d in g.edges(data=True)) == {
        ('A1', 'A2'): .5, ('A1', 'A3'): 1.5,
        ('A2', 'A3'): .5, ('A2', 'A4'): 1,
    }


@pytest.mark.parametrize('network', ['authors', 'keywords'])
def test_fractional_link_is_independent_of_display_threshold(network):
    df = pd.DataFrame({network: ['a; b; c', 'a; b']})
    gen = NetworkGenerator(df)
    if network == 'authors':
        whole = gen.build_coauthorship_network(1, 'fractional').copy()
        selected = gen.build_coauthorship_network(2, 'fractional')
    else:
        whole = gen.build_keyword_cooccurrence(1, 'fractional', False).copy()
        selected = gen.build_keyword_cooccurrence(2, 'fractional', False)
    assert whole['a']['b']['weight'] == 1.5
    assert selected['a']['b']['weight'] == whole['a']['b']['weight']


def test_manual_term_exclusion_does_not_inflate_fractional_links():
    df = pd.DataFrame({'keywords': ['a; b; c']})
    g = NetworkGenerator(df).build_keyword_cooccurrence(
        1, 'fractional', False, allowed_terms={'a', 'b'})
    assert g['a']['b']['weight'] == .5


def test_full_counting_remains_number_of_shared_documents():
    df = pd.DataFrame({'authors': ['a; b; c', 'a; b'],
                       'keywords': ['a; b; c', 'a; b']})
    assert NetworkGenerator(df).build_coauthorship_network(1)['a']['b']['weight'] == 2
    assert NetworkGenerator(df).build_keyword_cooccurrence(
        1, normalize_strength=False)['a']['b']['weight'] == 2


def test_searches_finishing_in_same_clock_tick_keep_their_own_raw_records(tmp_path, monkeypatch):
    monkeypatch.setattr(project.time, 'time', lambda: 1234)
    monkeypatch.setattr(project.time, 'time_ns', lambda: 1234000000000)
    first = project.save_search_raw('synthetic', [{'title': 'First'}], tmp_path)
    second = project.save_search_raw('synthetic', [{'title': 'Second'}], tmp_path)
    assert first != second
    assert project.load_search_raw('synthetic', first, tmp_path) == [{'title': 'First'}]
    assert project.load_search_raw('synthetic', second, tmp_path) == [{'title': 'Second'}]


def test_failed_search_serialization_leaves_no_partial_history(tmp_path):
    first = project.save_search_raw('synthetic', [{'title': 'Keep'}], tmp_path)
    directory = tmp_path / 'synthetic' / 'searches'
    before = {p.name: p.read_bytes() for p in directory.iterdir()}
    with pytest.raises(TypeError):
        project.save_search_raw('synthetic', [{'invalid': object()}], tmp_path)
    assert {p.name: p.read_bytes() for p in directory.iterdir()} == before
    assert json.loads((tmp_path / 'synthetic' / first).read_text()) == [{'title': 'Keep'}]


def citation_corpus(references, *, duplicate_doi=False):
    return pd.DataFrame({
        'authors': ['Silva, J.', 'Silva, M.', 'Costa, A.'],
        'title': ['Study one', 'Study two', 'Citing study'],
        'year': [2020, 2020, 2024],
        'doi': ['10.1234/one', '10.1234/one' if duplicate_doi else '10.1234/two', ''],
        'references': ['', '', references],
    })


def test_ambiguous_surname_year_does_not_invent_a_direct_citation():
    g = NetworkGenerator(citation_corpus('Silva, 2020')).build_direct_citation_network()
    assert g.number_of_edges() == 0


@pytest.mark.parametrize('reference', [
    '10.1234/one', 'https://doi.org/10.1234/ONE',
    'doi:10.1234/one', 'Silva J, 2020, JOURNAL, DOI 10.1234/one',
])
def test_exact_doi_disambiguates_same_surname_and_year(reference):
    g = NetworkGenerator(citation_corpus(reference)).build_direct_citation_network()
    assert set(g.edges()) == {('costa (2024)', 'silva (2020)')}


def test_unknown_doi_does_not_fall_back_to_unrelated_surname_year():
    df = citation_corpus('Silva, 2020, DOI 10.9999/outside').drop(index=1)
    g = NetworkGenerator(df).build_direct_citation_network()
    assert g.number_of_edges() == 0


def test_duplicate_corpus_identifier_is_not_resolved_arbitrarily():
    g = NetworkGenerator(citation_corpus('10.1234/one', duplicate_doi=True)).build_direct_citation_network()
    assert g.number_of_edges() == 0


def test_doi_aliases_within_one_reference_list_count_as_one_citation():
    g = NetworkGenerator(citation_corpus(
        '10.1234/one; https://doi.org/10.1234/one')).build_direct_citation_network()
    assert set(g.edges()) == {('costa (2024)', 'silva (2020)')}
    assert g['costa (2024)']['silva (2020)']['weight'] == 1


def test_unique_surname_year_legacy_match_is_preserved():
    df = citation_corpus('Silva, 2020').drop(index=1)
    g = NetworkGenerator(df).build_direct_citation_network()
    assert set(g.edges()) == {('costa (2024)', 'silva (2020)')}


def test_pending_search_is_saved_to_its_original_project(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import threading
    import main
    import core.sources
    monkeypatch.setattr(project, 'PROJECTS_DIR', tmp_path)
    origin = project.create_project('Origin')
    destination = project.create_project('Destination')
    callbacks = []
    event = threading.Event()
    app = SimpleNamespace(_active_project=origin, _search_cancel_event=event,
                          after=lambda *args: callbacks.append(args),
                          _set_busy=lambda *a: None, _set_idle=lambda *a: None,
                          _on_feed_import=lambda *a: None)
    app._backlog = lambda action, detail: main.BlicsaApp._backlog(app, action, detail)

    class DelayedProvider:
        def search(self, query, max_results, progress_cb, filters, cancel_event):
            yield dict(title='Collected in origin', language='en')
            app._active_project = destination
            app._project_context = object()
            app._feed_cbs = {'destination': True}

    monkeypatch.setattr(core.sources, 'OpenAlexProvider', DelayedProvider)
    main.BlicsaApp._search_worker(app, 'synthetic query', 'openalex', 10, {}, event)
    assert project.load_backlog(destination) == []
    entries = project.load_backlog(origin)
    assert len(entries) == 1 and entries[0]['action'] == 'search'
    raw = project.load_search_raw(origin, entries[0]['detail']['arquivo'])
    assert raw[0]['title'] == 'Collected in origin'
    for _delay, callback, *args in callbacks:
        callback(*args)
    assert app._feed_cbs == {'destination': True}


def test_citation_diagnostics_survive_project_and_sigma_export(tmp_path):
    from core.sigma_exporter import build_sigma_payload
    df = citation_corpus('Silva, 2020; 10.1234/one; doi:10.1234/one; 10.9999/outside')
    g = NetworkGenerator(df).build_direct_citation_network()
    expected = dict(references=4, matched=1, unmatched=1, ambiguous=1,
                    duplicate_targets=1, self_citations=0)
    assert g.graph['citation_matching'] == expected
    positions = {node: (i, 0) for i, node in enumerate(g)}
    payload = build_sigma_payload(g, positions)
    assert payload['meta']['citation_matching'] == expected
    target = tmp_path / 'diagnostics.blicsa'
    project.save_blicsa_project(str(target), df, {}, positions, g, {})
    loaded = project.load_blicsa_project(str(target))
    assert loaded['G'].graph['citation_matching'] == expected


@pytest.mark.parametrize('reference', ['https://openalex.org/W1', 'W1'])
def test_duplicate_openalex_identifier_is_ambiguous(reference):
    df = citation_corpus(reference)
    df['openalex_id'] = ['W1', 'W1', 'W3']
    g = NetworkGenerator(df).build_direct_citation_network()
    assert g.number_of_edges() == 0
    assert g.graph['citation_matching']['ambiguous'] == 1


def test_sparse_edges_have_visible_width_and_precomposed_paper_color():
    import networkx as nx
    from core.sigma_exporter import build_sigma_payload
    graph = nx.path_graph(['a', 'b', 'c'])
    payload = build_sigma_payload(graph, {'a': (0, 0), 'b': (1, 1), 'c': (2, 0)})
    assert all(edge['attributes']['size'] >= .75 for edge in payload['edges'])
    assert all(edge['attributes']['color'] == '#D4D2CD' for edge in payload['edges'])
