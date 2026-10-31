"""Local gallery server with synthetic maps, used by the browser regression runner."""
from pathlib import Path
import json
import signal
import sys
import threading

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import settings
root = Path(sys.argv[1]).resolve()
root.mkdir(parents=True, exist_ok=True)
settings._OVERRIDE_PATH = root / 'settings.json'
settings.LEGACY_PATH = root / 'no-legacy-settings.json'

from core.gallery import MapGallery
from core.i18n import load_locales, get_map_i18n
from core.local_server import prepare_serve_dir, start_server
from core.matrix_builders import NetworkGenerator
from core.sigma_exporter import build_sigma_payload, write_sigma_payload
from core.visualizer import compute_fa2_layout
import pandas as pd

repo = Path(__file__).resolve().parents[1]
gallery = MapGallery(repo, root / 'reports', max_maps=1)
frame = pd.DataFrame({'title': ['Study one', 'Study two', 'Study three', 'Study four'],
                      'authors': ['A1; A2; A3', 'A1; A3', 'A2; A4', 'C1; C2'],
                      'year': [2020, 2022, 2024, 2021], 'citations': [0, 10, 5, 2]})
generator = NetworkGenerator(frame)
graph = generator.build_coauthorship_network(1, 'fractional')
positions = compute_fa2_layout(graph, iterations=100)
manifest = {}
for language in ['pt_BR', 'en', 'fr']:
    load_locales(language)
    directory = prepare_serve_dir(repo, root / language)
    data = gallery.register(build_sigma_payload(graph, positions), get_map_i18n(),
                            'Coautoria · synthetic project', project=None)
    write_sigma_payload(data, str(directory / 'assets/graph.json'))
    (directory / 'assets/i18n.json').write_text(json.dumps(get_map_i18n(), ensure_ascii=False))
    manifest[language] = {'nodes': len(graph), 'edges': graph.number_of_edges()}
port, server = start_server(root, gallery=gallery)
(root / 'server.json').write_text(json.dumps({'origin': f'http://127.0.0.1:{port}',
                                            'root': str(root), 'reports': str(root / 'reports'),
                                            'cases': manifest}))
stopped = threading.Event()
signal.signal(signal.SIGTERM, lambda *_: stopped.set())
signal.signal(signal.SIGINT, lambda *_: stopped.set())
stopped.wait(600)
server.shutdown()
server.server_close()
gallery.close()
