"""Scientific map explanations must describe the values that were actually built."""
import json

import networkx as nx
import pandas as pd
import pytest

from core.matrix_builders import NetworkGenerator
from core.sigma_exporter import build_sigma_payload


@pytest.fixture
def frame():
    return pd.DataFrame({
        'title': ['First paper', 'Second paper', 'Third paper'],
        'authors': ['Silva, J.; Costa, A.', 'Costa, A.; Lima, B.', 'Souza, C.'],
        'year': [2020, 2022, 2024],
        'keywords': ['a; b; c', 'a; b', 'c'],
        'doi': ['10.1234/one', '10.1234/two', '10.1234/three'],
        'references': ['10.1234/two; shared1; shared2', 'shared1; shared2', 'Silva, 2020'],
        'ipc': ['A01B; B02C', 'A01B; B02C', 'C03D'],
    })


@pytest.mark.parametrize('builder,kind', [
    ('build_keyword_cooccurrence', 'terms'), ('build_coauthorship_network', 'authors'),
    ('build_cocitation_network', 'cocitation'), ('build_bibliographic_coupling', 'coupling'),
    ('build_direct_citation_network', 'citation'), ('build_ipc_cooccurrence', 'ipc'),
])
def test_each_network_identifies_its_actual_method(frame, builder, kind):
    generator = NetworkGenerator(frame)
    graph = getattr(generator, builder)(1)
    assert graph.graph['analysis']['kind'] == kind
    assert graph.graph['analysis']['source_documents'] == 3
    assert graph.graph['analysis']['clustering'] == 'louvain'


def test_normalized_fractional_explanation_can_reproduce_the_shown_weight(frame):
    graph = NetworkGenerator(frame.iloc[:2]).build_keyword_cooccurrence(1, 'fractional', True)
    payload = build_sigma_payload(graph, {n: (i, i) for i, n in enumerate(graph)})
    method = payload['meta']['analysis']
    assert method['counting'] == 'fractional'
    assert method['normalization'] == 'association_strength_scaled'
    assert method['normalization_total'] == 5
    nodes = {n['key']: n['attributes'] for n in payload['nodes']}
    edge = next(e['attributes'] for e in payload['edges'] if {e['source'], e['target']} == {'a', 'b'})
    expected = edge['weight_raw'] * 5 / (nodes['a']['occurrences'] * nodes['b']['occurrences'])
    assert edge['weight_raw'] == 1.5
    assert edge['weight'] == pytest.approx(expected)


def test_direct_citation_distinguishes_exact_and_approximate_identification(frame):
    graph = NetworkGenerator(frame).build_direct_citation_network()
    exact = graph['silva (2020)']['costa (2022)']
    approximate = graph['souza (2024)']['silva (2020)']
    assert exact['match_method'] == 'doi'
    assert approximate['match_method'] == 'author_year'
    assert graph.nodes['costa (2022)']['paper_title'] == 'Second paper'
    payload = build_sigma_payload(graph, {n: (i, i) for i, n in enumerate(graph)})
    assert {e['attributes']['match_method'] for e in payload['edges']} == {'doi', 'author_year'}
    assert next(n['attributes']['paper_title'] for n in payload['nodes'] if n['key'] == 'costa (2022)') == 'Second paper'


def test_legacy_graph_does_not_claim_an_unknown_scientific_method():
    graph = nx.path_graph(['a', 'b'])
    payload = build_sigma_payload(graph, {'a': (0, 0), 'b': (1, 1)})
    assert payload['meta']['analysis'] == {}
    assert payload['edges'][0]['attributes']['match_method'] is None


@pytest.mark.parametrize('attributes', [{}, {'size': float('nan')}, {'size': float('inf')}])
def test_missing_legacy_size_cannot_create_oversized_nodes(attributes):
    graph = nx.path_graph(['a', 'b'])
    nx.set_node_attributes(graph, {node: dict(attributes) for node in graph})
    payload = build_sigma_payload(graph, {'a': (0, 0), 'b': (1, 1)})
    assert all(3 <= node['attributes']['size'] <= 18 for node in payload['nodes'])


def test_method_and_identity_evidence_survive_project_round_trip(frame, tmp_path):
    from core.project import save_blicsa_project, load_blicsa_project
    graph = NetworkGenerator(frame).build_direct_citation_network()
    positions = {n: (i, i) for i, n in enumerate(graph)}
    path = tmp_path / 'explain.blicsa'
    save_blicsa_project(str(path), frame, {}, positions, graph, {})
    loaded = load_blicsa_project(str(path))['G']
    assert loaded.graph['analysis'] == graph.graph['analysis']
    assert loaded['silva (2020)']['costa (2022)']['match_method'] == 'doi'
    json.dumps(build_sigma_payload(loaded, positions), allow_nan=False)


def test_secondary_html_export_cannot_mutate_the_scientific_graph(frame, tmp_path):
    import copy
    generator = NetworkGenerator(frame.iloc[:2])
    graph = generator.build_keyword_cooccurrence(1, 'fractional', False)
    before = copy.deepcopy(nx.node_link_data(graph))
    generator.export_to_html(str(tmp_path / 'map.html'))
    generator.export_to_html(str(tmp_path / 'map-again.html'))
    assert nx.node_link_data(graph) == before
    assert graph['a']['b']['weight'] == 1.5


def test_secondary_html_preserves_reciprocal_citation_arrows(frame, tmp_path, monkeypatch):
    import core.matrix_builders as module
    from pyvis.network import Network
    captured = []
    original = Network.write_html
    def write(network, path, **kwargs):
        captured.append((network.directed, len(network.edges)))
        return original(network, path, **kwargs)
    monkeypatch.setattr(Network, 'write_html', write)
    frame.loc[1, 'references'] = '10.1234/one'
    generator = module.NetworkGenerator(frame)
    generator.build_direct_citation_network()
    generator.export_to_html(str(tmp_path / 'directed.html'))
    assert captured == [(True, 3)]


def test_recorded_clustering_identifies_actual_fallback(frame, monkeypatch):
    import builtins
    original = builtins.__import__
    def import_without_leiden(name, *args, **kwargs):
        if name in {'igraph', 'leidenalg'}:
            raise ImportError('optional Leiden dependency absent')
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', import_without_leiden)
    generator = NetworkGenerator(frame)
    generator.clustering_algorithm = 'leiden'
    graph = generator.build_keyword_cooccurrence(1)
    assert graph.graph['analysis']['clustering'] == 'louvain'
    assert graph.graph['clustering']['algorithm'] == 'louvain'
