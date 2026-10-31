"""Save immutable, locally published maps as self-contained gallery documents."""
from collections import OrderedDict
from dataclasses import dataclass
import hashlib
import hmac
import html
import json
import math
from pathlib import Path
import queue
import re
import secrets
import threading
import tempfile
from uuid import uuid4

from core.atomic_file import atomic_path


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def _script_json(value) -> str:
    return _json(value).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')


def _title(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError('Invalid title')
    return re.sub(r'[\x00-\x1f\x7f]+', ' ', value).strip()[:200]


def validate_view(value: dict, payload: dict) -> dict:
    """Accept display settings only. Scientific data never comes from the browser."""
    if not isinstance(value, dict):
        raise ValueError('Invalid view')
    result = {}
    for key, choices, default in [
        ('mode', {'network', 'overlay', 'density'}, 'network'),
        ('metric', {'avg_year', 'avg_citations', 'occurrences'}, 'avg_year'),
        ('sizeBy', {'occurrences', 'strength'}, 'occurrences')]:
        result[key] = value.get(key, default)
        if result[key] not in choices:
            raise ValueError('Invalid view option')
    radius = value.get('densityRadius', .05)
    if type(radius) not in (int, float) or not math.isfinite(radius) or not .01 <= radius <= .2:
        raise ValueError('Invalid density radius')
    result['densityRadius'] = radius
    clusters = {n.get('attributes', {}).get('cluster', 0) for n in payload['nodes']}
    hidden = value.get('hiddenClusters', [])
    if not isinstance(hidden, list) or len(hidden) > len(clusters) or any(type(c) is not int or c not in clusters for c in hidden):
        raise ValueError('Invalid hidden clusters')
    result['hiddenClusters'] = list(dict.fromkeys(hidden))
    isolated = value.get('isolatedCluster')
    if isolated is not None and (type(isolated) is not int or isolated not in clusters):
        raise ValueError('Invalid isolated cluster')
    result['isolatedCluster'] = isolated
    node = value.get('selectedNode')
    if node is not None and node not in {n['key'] for n in payload['nodes']}:
        raise ValueError('Invalid selected node')
    result['selectedNode'] = node
    search = value.get('searchQuery', '')
    if not isinstance(search, str) or len(search) > 500:
        raise ValueError('Invalid search')
    result['searchQuery'] = search
    year = value.get('year')
    years = set()
    for n in payload['nodes']:
        attributes = n.get('attributes', {})
        y = attributes.get('first_year') or attributes.get('avg_year')
        if isinstance(y, (int, float)) and math.isfinite(y) and y > 0:
            years.add(math.floor(y + .5))
    if year is not None and (type(year) is not int or year not in years):
        raise ValueError('Invalid timeline year')
    result['year'] = year
    camera = value.get('camera')
    if camera is not None:
        if not isinstance(camera, dict) or set(camera) != {'x', 'y', 'ratio', 'angle'}:
            raise ValueError('Invalid camera')
        if any(type(v) not in (int, float) or not math.isfinite(v) or abs(v) > 1e6 for v in camera.values()):
            raise ValueError('Invalid camera values')
        if not .05 <= camera['ratio'] <= 20:
            raise ValueError('Invalid zoom')
        camera = dict(camera)
    result['camera'] = camera
    return result


def gallery_html(app_root: Path, payload: dict, translations: dict, title: str, view: dict) -> str:
    """Embed vendors, data, language and view; omit live-server capabilities."""
    root = Path(app_root) / 'assets'
    clean = json.loads(_json(payload))
    clean.setdefault('meta', {}).pop('gallery', None)
    template = (root / 'map_template.html').read_text(encoding='utf-8')
    vendor = (root / 'vendor/blicsa-vendor.min.js').read_text(encoding='utf-8')
    script = (root / 'map.js').read_text(encoding='utf-8')
    template = template.replace('<head>', '<head>\n<meta name="blicsa-titulo" content="' + html.escape(title, quote=True) + '">', 1)
    template = template.replace('<script src="vendor/blicsa-vendor.min.js"></script>', '<script>\n' + vendor + '\n</script>')
    data = '<script id="blicsa-map-data" type="application/json">' + _script_json(clean) + '</script>'
    setup = ('window.BLICSA_GRAPH = JSON.parse(document.getElementById("blicsa-map-data").textContent);\n'
             'window.BLICSA_I18N = ' + _script_json(translations) + ';\n'
             'window.BLICSA_VIEW = ' + _script_json(view) + ';\n')
    return template.replace('<script src="map.js"></script>', data + '\n<script>\n' + setup + script + '\n</script>')


@dataclass(frozen=True)
class GallerySave:
    path: Path
    title: str
    project: str | None
    view: dict


class MapGallery:
    def __init__(self, app_root: Path, reports_dir: Path, max_maps: int = 8):
        self.app_root = Path(app_root)
        self.reports_dir = Path(reports_dir)
        self.max_maps = max_maps
        self._maps = OrderedDict()
        self._lock = threading.RLock()
        self._events = queue.SimpleQueue()
        self._temporary = tempfile.TemporaryDirectory(prefix='blicsa-map-snapshots-')

    def register(self, payload: dict, translations: dict, title: str, project: str | None = None) -> dict:
        frozen = json.loads(_json(payload))
        frozen.setdefault('meta', {}).pop('gallery', None)
        title = _title(title) or str(translations.get('map_title', 'Map'))
        map_id, token = uuid4().hex, secrets.token_urlsafe(32)
        with self._lock:
            self._maps[map_id] = dict(payload=frozen, translations=dict(translations),
                                     title=title, project=project, token=token, requests={})
            resident = [item for item in self._maps.values() if isinstance(item['payload'], dict)]
            for old_id, old in self._maps.items():
                if len(resident) <= max(1, self.max_maps):
                    break
                if not isinstance(old['payload'], dict):
                    continue
                path = Path(self._temporary.name) / f'{old_id}.json'
                with atomic_path(path) as temporary:
                    temporary.write_text(_json(old['payload']), encoding='utf-8')
                resident.remove(old)
                old['payload'] = path
        published = json.loads(_json(frozen))
        published['meta']['gallery'] = dict(map_id=map_id, token=token, title=title)
        return published

    def save(self, map_id: str, token: str, title: str, view: dict, request_id: str) -> GallerySave:
        if not isinstance(request_id, str) or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', request_id):
            raise ValueError('Invalid request identity')
        with self._lock:
            snapshot = self._maps[map_id]
            if not isinstance(token, str) or not token.isascii() or not hmac.compare_digest(snapshot['token'], token):
                raise PermissionError('Invalid map capability')
            payload = snapshot['payload']
            if isinstance(payload, Path):
                payload = json.loads(payload.read_text(encoding='utf-8'))
            saved_view = validate_view(view, payload)
            title = _title(title) or snapshot['title']
            fingerprint = hashlib.sha256(_json([title, saved_view]).encode()).hexdigest()
            previous = snapshot['requests'].get(request_id)
            if previous:
                old_fingerprint, result = previous
                if fingerprint != old_fingerprint:
                    raise ValueError('Request identity reused with a different view')
                if result.path.exists():
                    return result
            document = gallery_html(self.app_root, payload, snapshot['translations'], title, saved_view)
            self.reports_dir.mkdir(parents=True, exist_ok=True)
            path = self.reports_dir / f'blicsa_mapa_{uuid4().hex}.html'
            with atomic_path(path) as temporary:
                temporary.write_text(document, encoding='utf-8')
            result = GallerySave(path, title, snapshot['project'], saved_view)
            snapshot['requests'][request_id] = fingerprint, result
            self._maps.move_to_end(map_id)
            self._events.put(result)
            return result

    def drain_events(self) -> list[GallerySave]:
        results = []
        while True:
            try:
                results.append(self._events.get_nowait())
            except queue.Empty:
                return results

    def close(self) -> None:
        self._temporary.cleanup()
