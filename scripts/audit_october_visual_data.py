"""Synthetic fixtures for the October browser audit; no user datasets or settings."""
import json
from pathlib import Path
import sys
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.local_server import prepare_serve_dir
from core.sigma_exporter import export_sigma_json
from core.matrix_builders import NetworkGenerator
from core.visualizer import compute_fa2_layout
from core.i18n import get_map_i18n


def generate(destination: Path):
    root = Path(__file__).resolve().parents[1]
    df = pd.DataFrame([
        dict(title='Inovação & ciência "aberta"', authors='Silva, J.; García, M.', year=2020,
             citations=0, keywords='old; ciência aberta', doi='10.1234/a', references='10.1234/b; r1; r1; r2', ipc='A01B; B02C'),
        dict(title='Ciência e colaboração', authors='García, M.; Müller, A.', year=2022,
             citations=8, keywords='new; ciência aberta', doi='10.1234/b', references='10.1234/a; r1; r2', ipc='A01B; B02C; C03D'),
        dict(title='Outro componente', authors='李; Souza', year=None,
             citations=None, keywords='孤立; formação', doi='', references='r3; r4', ipc='D04E; E05F'),
    ])
    cases = {
        'termos': lambda g: g.build_keyword_cooccurrence(1, thesaurus={'old': 'new'}),
        'coautoria': lambda g: g.build_coauthorship_network(1),
        'cocitacao': lambda g: g.build_cocitation_network(1),
        'acoplamento': lambda g: g.build_bibliographic_coupling(2),
        'citacao_direta': lambda g: g.build_direct_citation_network(1),
        'ipc': lambda g: g.build_ipc_cooccurrence(1),
        'vazio': lambda g: g.build_keyword_cooccurrence(100),
    }
    manifest = {}
    for name, builder in cases.items():
        gen = NetworkGenerator(df)
        graph = builder(gen)
        manifest[name] = publish(root, destination/name, graph)
    big = pd.DataFrame({'keywords': [f'termo{i:03}; termo{(i+1)%500:03}' for i in range(500)]})
    graph = NetworkGenerator(big).build_keyword_cooccurrence(1)
    manifest['500_nos'] = publish(root, destination/'500_nos', graph)
    for name, body in [('erro_arquivo', None), ('erro_json', '{'),
                       ('erro_grafo', json.dumps({'options':{'type':'undirected','allowSelfLoops':False},
                         'nodes':[{'key':'a','attributes':{'x':0,'y':0,'size':3}}],
                         'edges':[{'key':'e','source':'a','target':'a'}]}))]:
        directory = destination/name
        prepare_serve_dir(root, directory)
        target = directory/'assets/graph.json'
        if body is None:
            target.unlink(missing_ok=True)
        else:
            target.write_text(body)
        (directory/'assets/i18n.json').write_text(json.dumps(get_map_i18n(),ensure_ascii=False))
        manifest[name] = {'expected_error':True,'recovery_nodes':manifest['termos']['nodes']}
    (destination/'manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False))


def publish(root, directory, graph):
    prepare_serve_dir(root, directory)
    positions = compute_fa2_layout(graph, iterations=100)
    from core.map_controls import export_svg
    export_svg(graph, positions, str(directory/"assets/map.svg"),
               mode="network" if graph.is_directed() else "overlay", metric="avg_citations")
    result = export_sigma_json(graph, positions, str(directory/'assets/graph.json'))
    (directory/'assets/i18n.json').write_text(json.dumps(get_map_i18n(), ensure_ascii=False))
    return {'nodes': result['meta']['nodes_total'], 'edges': result['meta']['edges_total'],
            'labels': [n['attributes']['label'] for n in result['nodes']]}

if __name__ == '__main__':
    generate(Path(sys.argv[1]))
