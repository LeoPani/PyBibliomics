"""Identify the source used to package an app, without loading user configuration."""
from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def make_build_info(root: Path) -> dict:
    """Hash runtime sources only; never read settings, credentials or research data."""
    root = Path(root)
    version = next(ast.literal_eval(node.value) for node in ast.parse((root / 'main.py').read_text(encoding='utf-8')).body
                   if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == '__version__' for target in node.targets))
    files = [root / 'main.py']
    for folder in ('core', 'ui', 'ai'):
        files.extend((root / folder).rglob('*.py'))
    for folder in ('assets', 'locales'):
        files.extend(path for path in (root / folder).rglob('*') if path.is_file()
                     and path.name not in ('graph.json', 'build-info.json')
                     and '__pycache__' not in path.parts)
    hashes = {}
    for path in sorted(set(files)):
        hashes[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    revision = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, capture_output=True, text=True)
    return {
        'version': version,
        'built_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'source_revision': revision.stdout.strip() if revision.returncode == 0 else None,
        'source_sha256': hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(),
        'files': hashes,
    }


def load_build_info() -> dict:
    """Missing metadata means an older/unpackaged app, never an inferred build date."""
    root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
    try:
        data = json.loads((root / 'assets/build-info.json').read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}
