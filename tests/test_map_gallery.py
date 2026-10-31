"""Gallery saves preserve the published map and the selected view, not later state."""
import json
import re

import pytest

from core.gallery import MapGallery

ROOT = __import__('pathlib').Path(__file__).resolve().parents[1]


def payload(label='Original', weight=1.5):
    return {'options': {'type': 'directed', 'multi': False, 'allowSelfLoops': False},
            'nodes': [{'key': 'a', 'attributes': {'label': label, 'cluster': 0, 'first_year': 2020}},
                      {'key': 'b', 'attributes': {'label': 'Other', 'cluster': 1, 'first_year': 2024}}],
            'edges': [{'key': 'e0', 'source': 'a', 'target': 'b', 'attributes': {'weight': weight}}],
            'meta': {'analysis': {'kind': 'citation'}}}


def embedded(path):
    text = path.read_text()
    return json.loads(re.search(r'<script id="blicsa-map-data" type="application/json">(.*?)</script>', text, re.S).group(1))


def test_save_earlier_tab_uses_its_snapshot_and_project(tmp_path):
    gallery = MapGallery(ROOT, tmp_path)
    original = payload()
    published = gallery.register(original, {}, 'First map', project='project-a')
    original['edges'][0]['attributes']['weight'] = 99
    gallery.register(payload('Replacement', 7), {}, 'Second map', project='project-b')
    cap = published['meta']['gallery']
    result = gallery.save(cap['map_id'], cap['token'], 'Chosen title', {}, 'request-1')
    assert embedded(result.path)['edges'][0]['attributes']['weight'] == 1.5
    assert embedded(result.path)['nodes'][0]['attributes']['label'] == 'Original'
    assert result.project == 'project-a'
    assert result.title == 'Chosen title'
    assert 'gallery' not in embedded(result.path)['meta']


def test_view_and_offline_assets_are_embedded_without_capability(tmp_path):
    gallery = MapGallery(ROOT, tmp_path)
    cap = gallery.register(payload(), {'map_title': 'Map'}, 'Map')['meta']['gallery']
    view = dict(mode='density', metric='avg_citations', sizeBy='strength', densityRadius=.12,
                year=2020, hiddenClusters=[1], isolatedCluster=None, selectedNode='a', searchQuery='orig',
                camera=dict(x=.3, y=.6, ratio=.7, angle=.2))
    result = gallery.save(cap['map_id'], cap['token'], 'Map </script> " & á', view, 'request-1')
    text = result.path.read_text()
    assert result.view == view
    assert 'window.BLICSA_VIEW' in text
    assert 'src="map.js"' not in text and 'src="vendor/' not in text
    assert cap['token'] not in text
    assert 'Map </script>' not in text
    assert embedded(result.path)['options']['type'] == 'directed'


def test_retry_is_idempotent_and_new_save_never_overwrites(tmp_path):
    gallery = MapGallery(ROOT, tmp_path)
    cap = gallery.register(payload(), {}, 'Map')['meta']['gallery']
    first = gallery.save(cap['map_id'], cap['token'], 'Map', {}, 'request-1')
    retry = gallery.save(cap['map_id'], cap['token'], 'Map', {}, 'request-1')
    second = gallery.save(cap['map_id'], cap['token'], 'Map', {}, 'request-2')
    assert first.path == retry.path != second.path
    assert len(list(tmp_path.glob('*.html'))) == 2
    with pytest.raises(ValueError):
        gallery.save(cap['map_id'], cap['token'], 'Different', {}, 'request-1')


def test_failed_write_leaves_no_partial_map_or_success_event(tmp_path, monkeypatch):
    gallery = MapGallery(ROOT, tmp_path)
    cap = gallery.register(payload(), {}, 'Map')['meta']['gallery']
    from pathlib import Path
    original = Path.write_text
    def fail(path, *args, **kwargs):
        if path.suffix == '.tmp':
            original(path, 'partial')
            raise OSError('disk full')
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'write_text', fail)
    with pytest.raises(OSError):
        gallery.save(cap['map_id'], cap['token'], 'Map', {}, 'request-1')
    assert list(tmp_path.iterdir()) == []
    assert gallery.drain_events() == []


def test_name_is_text_and_cannot_select_a_filesystem_path(tmp_path):
    gallery = MapGallery(ROOT, tmp_path)
    cap = gallery.register(payload(), {}, 'Map')['meta']['gallery']
    result = gallery.save(cap['map_id'], cap['token'], '../../outside', {}, 'request-1')
    assert result.path.parent == tmp_path
    assert result.path.name.startswith('blicsa_mapa_')


@pytest.mark.parametrize('view', [{'camera': {'ratio': float('nan')}}, {'mode': 'invalid'},
                                  {'densityRadius': 50}, {'hiddenClusters': [999]}])
def test_invalid_view_is_rejected_without_writing(tmp_path, view):
    gallery = MapGallery(ROOT, tmp_path)
    cap = gallery.register(payload(), {}, 'Map')['meta']['gallery']
    with pytest.raises(ValueError):
        gallery.save(cap['map_id'], cap['token'], 'Map', view, 'request-1')
    assert not list(tmp_path.glob('*.html'))


def test_unknown_map_or_wrong_token_cannot_save(tmp_path):
    gallery = MapGallery(ROOT, tmp_path)
    cap = gallery.register(payload(), {}, 'Map')['meta']['gallery']
    with pytest.raises(PermissionError):
        gallery.save(cap['map_id'], 'wrong', 'Map', {}, 'request-1')
    with pytest.raises(KeyError):
        gallery.save('missing', cap['token'], 'Map', {}, 'request-1')


def test_old_tab_remains_savable_after_many_new_maps(tmp_path):
    gallery = MapGallery(ROOT, tmp_path, max_maps=1)
    cap = gallery.register(payload(), {}, 'Original')['meta']['gallery']
    for index in range(12):
        gallery.register(payload(str(index), index), {}, str(index))
    result = gallery.save(cap['map_id'], cap['token'], 'Original', {}, 'request-1')
    assert embedded(result.path)['nodes'][0]['attributes']['label'] == 'Original'
    assert embedded(result.path)['edges'][0]['attributes']['weight'] == 1.5
    gallery.close()


@pytest.fixture
def http_gallery(tmp_path):
    from core.local_server import start_server
    gallery = MapGallery(ROOT, tmp_path / 'reports')
    cap = gallery.register(payload(), {}, 'Map')['meta']['gallery']
    port, server = start_server(tmp_path / 'serve', gallery=gallery)
    yield f'http://127.0.0.1:{port}', gallery, cap
    server.shutdown()
    server.server_close()
    gallery.close()


def post(base, cap, *, origin=None, token=None, headers=None, body=None):
    import urllib.request
    import urllib.error
    data = json.dumps(dict(map_id=cap['map_id'], title='Saved through HTTP', view={}, request_id='request-1')).encode() if body is None else body
    headers = {'Content-Type': 'application/json', 'Origin': base if origin is None else origin,
               'Authorization': 'Bearer ' + (cap['token'] if token is None else token), **(headers or {})}
    request = urllib.request.Request(base + '/api/gallery', data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def test_http_saves_only_authorized_local_requests(http_gallery):
    base, gallery, cap = http_gallery
    assert post(base, cap, origin='https://unrelated.invalid')[0] == 403
    assert post(base, cap, token='wrong')[0] == 403
    assert not gallery.reports_dir.exists()
    status, result = post(base, cap)
    assert status == 200 and result['ok']
    assert (gallery.reports_dir / result['filename']).exists()
    assert post(base, cap)[1]['filename'] == result['filename']


@pytest.mark.parametrize('body,headers,status', [
    (b'not JSON', {}, 400), (b'[]', {}, 400),
    (b'{}', {'Content-Length': 'invalid'}, 400),
    (b'{}', {'Content-Length': '9999999'}, 413),
    (b'{}', {'Content-Type': 'text/plain'}, 415),
])
def test_http_rejects_invalid_requests_and_stays_available(http_gallery, body, headers, status):
    base, gallery, cap = http_gallery
    assert post(base, cap, body=body, headers=headers)[0] == status
    assert post(base, cap)[0] == 200


def test_rebinding_host_cannot_read_a_map_capability(http_gallery):
    import urllib.request
    import urllib.error
    base, _, _ = http_gallery
    request = urllib.request.Request(base + '/assets/graph.json', headers={'Host': 'unrelated.invalid'})
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request, timeout=5)
    assert error.value.code == 403
