"""Render the hand-computed scientific oracles through the production map pipeline."""
import json
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.matrix_builders import NetworkGenerator
from scripts.audit_october_visual_data import publish


def generate(destination):
    root = Path(__file__).resolve().parents[1]
    fixtures = [
        ('fracionada_autores', pd.DataFrame({
            'authors': ['A1; A2; A3', 'A1; A3', 'A2; A4'], 'year': [2020, 2022, 2024]}),
         lambda gen: gen.build_coauthorship_network(1, 'fractional')),
        ('fracionada_termos', pd.DataFrame({
            'keywords': ['a; b; c', 'a; b'], 'year': [2020, 2024]}),
         lambda gen: gen.build_keyword_cooccurrence(2, 'fractional', False)),
        ('citacao_identificada', pd.DataFrame({
            'authors': ['Silva, J.', 'Silva, M.', 'Costa, A.'], 'year': [2020, 2020, 2024],
            'doi': ['10.1234/one', '10.1234/two', ''],
            'references': ['', '', 'Silva, 2020; 10.1234/one; doi:10.1234/one']}),
         lambda gen: gen.build_direct_citation_network()),
    ]
    manifest = {}
    for name, frame, builder in fixtures:
        graph = builder(NetworkGenerator(frame))
        result = publish(root, destination / name, graph)
        result['edge_weights'] = sorted(
            [str(a), str(b), data['weight']] for a, b, data in graph.edges(data=True))
        result['citation_matching'] = graph.graph.get('citation_matching', {})
        manifest[name] = result
    (destination / 'manifest.json').write_text(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    generate(Path(sys.argv[1]))
