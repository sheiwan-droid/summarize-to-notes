#!/usr/bin/env python3
"""Build a local dual-host marketplace from the canonical skill source."""
import argparse
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = 'summarize-to-notes-v2'
MARKET = 'summarize-to-notes-local'
VERSION = '0.1.0'


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def build(output):
    output = Path(output).resolve()
    if output.exists() and any(output.iterdir()):
        raise ValueError('output directory must be empty')
    plugin = output / 'plugins' / NAME
    skill = plugin / 'skills' / NAME
    skill.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / 'SKILL.md', skill / 'SKILL.md')
    shutil.copy2(ROOT / 'requirements.txt', skill / 'requirements.txt')
    shutil.copy2(ROOT / 'requirements-podcast-asr.txt', skill / 'requirements-podcast-asr.txt')
    (plugin / 'README.md').write_text(
        '# Summarize to Notes V2 Plugin\n\n'
        '此 Plugin 以單一 Skill 產生可離線閱讀的互動式 HTML 筆記，包含分層閱讀、圖表、單字、測驗、原文查閱與列印。'
        '使用時依來源權限決定是否附加完整原文，並以 Python 3 執行內附產生器。\n\n'
        'Skill 的說明與執行資源位於 `skills/summarize-to-notes-v2/`。\n', encoding='utf-8')
    for directory in ('references', 'scripts', 'examples'):
        shutil.copytree(ROOT / directory, skill / directory,
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'package_plugins.py', 'package_release.py', 'package_uploads.py'))
    description = 'Create layered interactive HTML study notes.'
    common = {'name': NAME, 'version': VERSION, 'description': description}
    write_json(plugin / 'plugin.json', {
        '$schema': 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json', **common,
        'extensions': {'com.openai': {'interface': {'displayName': 'Summarize to Notes V2',
            'shortDescription': description, 'developerName': 'sheiwan-droid', 'category': 'Productivity'}}}})
    write_json(plugin / '.codex-plugin' / 'plugin.json', {**common, 'skills': './skills/'})
    write_json(plugin / '.claude-plugin' / 'plugin.json', {**common, 'author': {'name': 'sheiwan-droid'}})
    write_json(output / '.claude-plugin' / 'marketplace.json', {'name': MARKET, 'description': description,
        'owner': {'name': 'sheiwan-droid'}, 'plugins': [{'name': NAME, 'source': './plugins/' + NAME}]})
    write_json(output / '.agents' / 'plugins' / 'marketplace.json', {'name': MARKET,
        'interface': {'displayName': 'Summarize to Notes'}, 'plugins': [{'name': NAME,
        'source': {'source': 'local', 'path': './plugins/' + NAME},
        'policy': {'installation': 'AVAILABLE', 'authentication': 'ON_INSTALL'}, 'category': 'Productivity'}]})
    archive = output / 'summarize-to-notes-v2-plugin.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for path in sorted(plugin.rglob('*')):
            if path.is_file(): z.write(path, path.relative_to(output / 'plugins'))
    return plugin, archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_dir', help='empty directory for generated plugin and marketplace')
    args = parser.parse_args()
    try:
        plugin, archive = build(args.output_dir)
    except (OSError, ValueError) as exc:
        parser.exit(2, f'error: {exc}\n')
    print(f'plugin: {plugin}\narchive: {archive}')


if __name__ == '__main__':
    main()
