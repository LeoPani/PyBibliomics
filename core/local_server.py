"""Servidor HTTP local do Blicsa.

SEGURANÇA: serve APENAS um diretório dedicado (~/Blicsa/.serve), para onde o
app copia só o que o navegador/webview precisa (map_template.html, map.js,
graph.json e mapas da galeria). Nunca a raiz do repositório — settings com
API key, código e projetos ficam fora do alcance de outros processos locais
e de DNS rebinding via navegador.
"""
import http.server
import json
import logging
import shutil
import socketserver
import threading
from pathlib import Path

DEFAULT_SERVE_DIR = Path.home() / "Blicsa" / ".serve"

# Únicos arquivos estáticos copiados do repo para o diretório servido.
STATIC_ASSETS = ("map_template.html", "map_template_empty.html", "map.js", "graph_empty.json")


def _copy_writable(src: Path, dest: Path) -> None:
    """Copia src→dest garantindo destino gravável.

    Num app instalado o código é somente-leitura: shutil.copy2 copiaria esse bit
    read-only para o destino e a próxima cópia falharia. Usamos copyfile (não
    copia permissões) e forçamos 0o644 no destino.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.chmod(0o644)
    shutil.copyfile(src, dest)
    dest.chmod(0o644)


def prepare_serve_dir(app_root, serve_dir=None) -> Path:
    """Cria o diretório dedicado e copia só os estáticos do webview."""
    serve_dir = Path(serve_dir or DEFAULT_SERVE_DIR)
    (serve_dir / "assets").mkdir(parents=True, exist_ok=True)
    (serve_dir / "gallery").mkdir(parents=True, exist_ok=True)
    for name in STATIC_ASSETS:
        src = Path(app_root) / "assets" / name
        if src.exists():
            _copy_writable(src, serve_dir / "assets" / name)

    # Vendors locais (graphology + sigma). Sem eles o mapa Sigma não renderiza
    # offline — são a espinha do local-first deste passo.
    vendor_src = Path(app_root) / "assets" / "vendor"
    if vendor_src.is_dir():
        for src in sorted(vendor_src.iterdir()):
            if src.is_file():
                _copy_writable(src, serve_dir / "assets" / "vendor" / src.name)

    return serve_dir


def start_server(serve_dir, gallery=None) -> tuple[int, socketserver.TCPServer]:
    """Sobe o server numa porta efêmera de 127.0.0.1 servindo APENAS serve_dir.
    Retorna (porta, httpd); o loop roda em thread daemon."""
    directory = str(serve_dir)

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=directory, **kwargs)

        def log_message(self, *args):
            pass  # sem ruído por request

        def end_headers(self):
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            super().end_headers()

        def _local_host(self):
            return self.headers.get('Host', '').lower() in {
                f'127.0.0.1:{self.server.server_address[1]}',
                f'localhost:{self.server.server_address[1]}'}

        def _json_response(self, status, body):
            encoded = json.dumps(body, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def do_GET(self):
            if not self._local_host():
                self._json_response(403, {'error': 'forbidden'})
                return
            super().do_GET()

        def do_HEAD(self):
            if not self._local_host():
                self._json_response(403, {'error': 'forbidden'})
                return
            super().do_HEAD()

        def do_POST(self):
            if not self._local_host() or self.headers.get('Origin') != 'http://' + self.headers.get('Host', ''):
                self._json_response(403, {'error': 'forbidden'})
                return
            controller = getattr(self.server, 'gallery', None)
            if self.path != '/api/gallery' or controller is None:
                self._json_response(404, {'error': 'unavailable'})
                return
            if self.headers.get_content_type() != 'application/json':
                self._json_response(415, {'error': 'invalid_request'})
                return
            try:
                length = int(self.headers.get('Content-Length', '0'))
            except ValueError:
                length = 0
            if not 0 < length <= 65536:
                self._json_response(413 if length > 65536 else 400, {'error': 'invalid_request'})
                return
            authorization = self.headers.get('Authorization', '')
            if not authorization.startswith('Bearer '):
                self._json_response(403, {'error': 'forbidden'})
                return
            self.connection.settimeout(5)
            try:
                document = json.loads(self.rfile.read(length))
                if not isinstance(document, dict):
                    raise ValueError('Invalid request')
                result = controller.save(document.get('map_id'), authorization[7:],
                                         document.get('title', ''), document.get('view', {}),
                                         document.get('request_id', ''))
            except KeyError:
                self._json_response(404, {'error': 'expired'})
            except PermissionError:
                self._json_response(403, {'error': 'forbidden'})
            except (ValueError, TypeError, RecursionError, UnicodeError):
                self._json_response(400, {'error': 'invalid_request'})
            except OSError:
                logging.getLogger('blicsa.gallery').exception('Could not save gallery map')
                self._json_response(500, {'error': 'save_failed'})
            else:
                self._json_response(200, {'ok': True, 'title': result.title, 'filename': result.path.name})

    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), Handler)
    httpd.gallery = gallery
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return port, httpd
