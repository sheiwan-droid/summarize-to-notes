#!/usr/bin/env python3
"""Package the current skill and a plugin built from that same source."""
import argparse
import tempfile
import zipfile
from pathlib import Path

from package_plugins import build
from package_uploads import package as package_uploads

ROOT = Path(__file__).resolve().parents[1]


def package(destination):
    destination = Path(destination).resolve()
    if destination.exists():
        raise ValueError('output ZIP already exists; choose a new path')
    if ROOT == destination or ROOT in destination.parents:
        raise ValueError('archive destination must be outside the skill directory')
    with tempfile.TemporaryDirectory() as tmp:
        _, plugin_zip = build(Path(tmp) / 'marketplace')
        skill_zip, _ = package_uploads(Path(tmp) / 'uploads')
        with tempfile.NamedTemporaryFile(dir=destination.parent, suffix='.zip', delete=False) as temp:
            temp_path = Path(temp.name)
        try:
            with zipfile.ZipFile(temp_path, 'w', zipfile.ZIP_DEFLATED) as archive:
                for path in sorted(ROOT.rglob('*')):
                    relative = path.relative_to(ROOT)
                    if (not path.is_file() or '__pycache__' in relative.parts
                            or path.suffix in {'.pyc', '.pdf'} or relative.parts[0] == 'dist'):
                        continue
                    archive.write(path, Path(ROOT.name) / relative)
                archive.write(plugin_zip, Path(ROOT.name) / 'dist' / plugin_zip.name)
                archive.write(skill_zip, Path(ROOT.name) / 'dist' / skill_zip.name)
                for path in sorted(plugin_zip.parent.rglob('*')):
                    if path.is_file() and path != plugin_zip:
                        archive.write(path, Path(ROOT.name) / 'dist' / 'marketplace' /
                                      path.relative_to(plugin_zip.parent))
            temp_path.replace(destination)
        finally:
            temp_path.unlink(missing_ok=True)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_zip')
    args = parser.parse_args()
    try:
        print(f'archive: {package(args.output_zip)}')
    except (OSError, ValueError) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
