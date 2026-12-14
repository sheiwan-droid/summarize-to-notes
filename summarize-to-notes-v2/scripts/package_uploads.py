#!/usr/bin/env python3
"""Build separate manual-install ZIPs from the canonical Skill source."""
import argparse
import tempfile
import zipfile
from pathlib import Path

from package_plugins import build

ROOT = Path(__file__).resolve().parents[1]
NAME = ROOT.name


def package(output):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    targets = [output / (NAME + '-skill.zip'), output / (NAME + '-plugin.zip')]
    if any(p.exists() for p in targets):
        raise ValueError('output ZIP already exists; use an empty output directory')
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        _, plugin_archive = build(Path(tmp) / 'marketplace')
        skill_archive = Path(tmp) / targets[0].name
        with zipfile.ZipFile(skill_archive, 'w', zipfile.ZIP_DEFLATED) as z:
            for rel in [Path('SKILL.md')] + [p.relative_to(ROOT) for folder in ('references', 'examples')
                                             for p in (ROOT / folder).rglob('*') if p.is_file()]:
                z.write(ROOT / rel, Path(NAME) / rel)
            z.write(ROOT / 'scripts' / 'build_note.py', Path(NAME) / 'scripts' / 'build_note.py')
            z.write(ROOT / 'scripts' / 'build_from_source.py', Path(NAME) / 'scripts' / 'build_from_source.py')
            z.write(ROOT / 'scripts' / 'build_multiple.py', Path(NAME) / 'scripts' / 'build_multiple.py')
            z.write(ROOT / 'scripts' / 'extract_document.py', Path(NAME) / 'scripts' / 'extract_document.py')
            z.write(ROOT / 'scripts' / 'check_youtube_source.py', Path(NAME) / 'scripts' / 'check_youtube_source.py')
            z.write(ROOT / 'scripts' / 'check_podcast_source.py', Path(NAME) / 'scripts' / 'check_podcast_source.py')
            z.write(ROOT / 'scripts' / 'transcribe_podcast.py', Path(NAME) / 'scripts' / 'transcribe_podcast.py')
            z.write(ROOT / 'requirements-podcast-asr.txt', Path(NAME) / 'requirements-podcast-asr.txt')
            z.write(ROOT / 'requirements.txt', Path(NAME) / 'requirements.txt')
        with zipfile.ZipFile(skill_archive) as z:
            if z.testzip() is not None:
                raise ValueError('skill ZIP integrity check failed')
        with zipfile.ZipFile(plugin_archive) as z:
            if z.testzip() is not None:
                raise ValueError('plugin ZIP integrity check failed')
        skill_archive.replace(targets[0])
        plugin_archive.replace(targets[1])
    return targets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_dir')
    args = parser.parse_args()
    try:
        for path in package(args.output_dir):
            print(path)
    except (OSError, ValueError) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
