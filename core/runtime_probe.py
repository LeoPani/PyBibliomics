"""Temporary state for the explicitly requested packaged-app self checks."""
from pathlib import Path
import os


def isolate_probe(root: Path) -> Path:
    """Redirect a diagnostic run before any settings read or Keychain access."""
    from core import settings, project, local_server
    root = Path(root)
    settings._OVERRIDE_PATH = root / 'settings.json'
    settings.LEGACY_PATH = root / 'missing-legacy.json'
    class MemoryKeys:
        def __init__(self):
            self.values = {}
        def get_password(self, service, username):
            return self.values.get((service, username))
        def set_password(self, service, username, value):
            self.values[(service, username)] = value
        def delete_password(self, service, username):
            self.values.pop((service, username), None)
    keys = MemoryKeys()
    settings._keyring = lambda: keys
    project.PROJECTS_DIR = root / 'projects'
    local_server.DEFAULT_SERVE_DIR = root / 'serve'
    for name in {'OPENALEX_API_KEY', 'NCBI_API_KEY', 'PUBMED_API_KEY'} | {
            name for names in settings.ENVS_IA.values() for name in names}:
        os.environ.pop(name, None)
    os.environ['MPLCONFIGDIR'] = str(root / 'matplotlib')
    original = os.path.expanduser
    def expanduser(path):
        if isinstance(path, str) and (path == '~/Blicsa' or path.startswith('~/Blicsa/')):
            return str(root / 'Blicsa') + path[len('~/Blicsa'):]
        return original(path)
    os.path.expanduser = expanduser
    return root
