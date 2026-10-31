from pathlib import Path
import json
import sys
import networkx as nx
import pandas as pd

repo = Path(__file__).resolve().parents[1]
base = Path(sys.argv[1]).resolve().parent
sys.path.insert(0, str(repo))
from core import settings
settings._OVERRIDE_PATH = base / 'explanation-fixtures-settings.json'
settings.LEGACY_PATH = base / 'nonexistent-settings.json'
from core.i18n import load_locales
from core.matrix_builders import NetworkGenerator
from scripts.audit_october_visual_data import publish

destination = Path(sys.argv[1]).resolve()
manifest = {}
terms = pd.DataFrame({'keywords': ['a; b; c', 'a; b'], 'year': [2020, 2024]})
citations = pd.DataFrame({
    'title': ['Study <img src=x onerror="window.__injected=1">', 'Second study', 'Third study'],
    'authors': ['Silva, J.', 'Costa, A.', 'Souza, C.'], 'year': [2020, 2022, 2024],
    'doi': ['10.1234/one', '10.1234/two', '10.1234/three'],
    'references': ['10.1234/two', '', 'Silva, 2020'],
})
for language in ['pt_BR', 'en', 'fr']:
    load_locales(language)
    for kind in ['terms', 'citation', 'legacy']:
        if kind == 'terms':
            graph = NetworkGenerator(terms).build_keyword_cooccurrence(1, 'fractional', True)
        elif kind == 'citation':
            graph = NetworkGenerator(citations).build_direct_citation_network()
        else:
            graph = nx.path_graph(['legacy-a', 'legacy-b'])
        name = f'{language}-{kind}'
        manifest[name] = publish(repo, destination / name, graph)
(destination / 'manifest.json').write_text(json.dumps(manifest, indent=2))
