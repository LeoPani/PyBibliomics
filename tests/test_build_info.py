"""The installed executable must identify its actual sources without reading user state."""
import json
from pathlib import Path
import subprocess
import sys

from core.build_info import make_build_info, load_build_info


def test_build_metadata_reads_utf8_sources_with_windows_default_encoding(tmp_path, monkeypatch):
    source = tmp_path / 'main.py'
    source.write_text('__version__ = "2.1.0-beta.6"\n# Texto e aspas tipográficas ”\n', encoding='utf-8')
    read_text = Path.read_text
    def windows_read(path, *args, **kwargs):
        kwargs.setdefault('encoding', 'cp1252')
        return read_text(path, *args, **kwargs)
    monkeypatch.setattr(Path, 'read_text', windows_read)
    assert make_build_info(tmp_path)['version'] == '2.1.0-beta.6'


def test_source_identity_is_deterministic_and_excludes_personal_data(tmp_path):
    (tmp_path / 'main.py').write_text('__version__ = "2.1.0-beta.4"\nraise RuntimeError("Do not import me")\n')
    (tmp_path / 'assets').mkdir()
    (tmp_path / 'assets/map.js').write_text('runtime')
    first = make_build_info(tmp_path)
    (tmp_path / '.env').write_text('private-sentinel')
    (tmp_path / '.blicsa_settings.json').write_text('private-sentinel')
    (tmp_path / 'assets/graph.json').write_text('private-sentinel')
    second = make_build_info(tmp_path)
    assert first['source_sha256'] == second['source_sha256']
    assert set(second['files']) == {'main.py', 'assets/map.js'}
    assert 'private-sentinel' not in json.dumps(second)
    assert second['version'] == '2.1.0-beta.4'
    (tmp_path / 'assets/map.js').write_text('changed runtime')
    assert make_build_info(tmp_path)['source_sha256'] != first['source_sha256']


def test_packaged_identity_loads_from_the_resource_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, '_MEIPASS', str(tmp_path), raising=False)
    assert load_build_info() == {}
    (tmp_path / 'assets').mkdir()
    (tmp_path / 'assets/build-info.json').write_text('{"version":"2.1.0-beta.4"}')
    assert load_build_info() == {'version': '2.1.0-beta.4'}
    (tmp_path / 'assets/build-info.json').write_text('invalid')
    assert load_build_info() == {}


def test_version_probe_does_not_initialize_the_gui_or_read_dotenv(tmp_path):
    root = Path(__file__).resolve().parents[1]
    (tmp_path / '.env').write_text('UNRELATED_SENTINEL=must-not-be-loaded\n')
    for flag in ('--version', '--build-info'):
        result = subprocess.run([sys.executable, str(root / 'main.py'), flag], cwd=tmp_path,
                                capture_output=True, text=True, timeout=10)
        assert result.returncode == 0, result.stderr
        assert '2.1.0-beta.6' in result.stdout
        assert result.stderr == ''
        assert not (tmp_path / 'reports').exists()


def test_spec_initializes_without_checkout_in_module_search_path(tmp_path):
    """The pyinstaller entry point does not add the checkout, unlike python -m."""
    import ast
    root = Path(__file__).resolve().parents[1]
    prefix = (root / 'Blicsa.spec').read_text().split('build_info =', 1)[0]
    tree = ast.parse(prefix)
    # Building itself needs PyInstaller; initializing the project import does not.
    # Keep the actual spec statements and omit only the unused external hook import.
    tree.body = [node for node in tree.body if not (
        isinstance(node, ast.ImportFrom) and node.module == 'PyInstaller.utils.hooks')]
    source = ast.unparse(tree)
    result = subprocess.run([sys.executable, '-I', '-c',
        f'exec({source!r}, {{"SPECPATH": {str(root)!r}}})'],
        cwd=tmp_path, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
