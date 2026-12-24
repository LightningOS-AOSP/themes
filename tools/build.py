#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 LightningOS
# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'
PREFIX = 'org.lightning.theme.'
CATEGORY = 'android.theme.customization.ui_style'
TARGETS = {'android': 'android', 'systemui': 'com.android.systemui',
           'settings': 'com.android.settings'}
MIN_SDK = MAX_SDK = 37
LIFETIME = 400 * 24 * 3600
FOLDERS = re.compile(r'(values|drawable|color)(-[a-z0-9]+)*')
CONFIG_NAMES = {'config_dialogCornerRadius', 'config_bottomDialogCornerRadius',
                'config_buttonCornerRadius', 'config_progressBarCornerRadius',
                'config_headlineFontFamily', 'config_headlineFontFamilyMedium'}
STRING_NAMES = {'config_headlineFontFamily', 'config_headlineFontFamilyMedium',
                'lt_headline_font_family'}


def lint(res):
    for path in sorted(res.rglob('*')):
        if path.is_dir():
            continue
        if path.is_symlink() or path.suffix != '.xml' or not FOLDERS.fullmatch(path.parent.name):
            raise ValueError(f'{path}: not an allowed resource file')
        if not path.parent.name.startswith('values'):
            continue
        for item in ET.parse(path).getroot():
            kind = item.get('type') if item.tag == 'item' else item.tag
            name = item.get('name', '')
            if kind not in ('color', 'dimen', 'string'):
                raise ValueError(f'{path}: {kind} resources are not allowed')
            if name.startswith('config_') and name not in CONFIG_NAMES:
                raise ValueError(f'{path}: {name} is not allowed')
            if kind == 'string' and name not in STRING_NAMES:
                raise ValueError(f'{path}: {name} is not allowed')


def values(folder, name):
    found = {}
    for path in (folder / name).glob('*.xml'):
        for item in ET.parse(path).getroot():
            found[item.get('name')] = (item.text or '').strip()
    return found


def look(theme):
    light = values(theme / 'android' / 'res', 'values')
    dark = dict(light, **values(theme / 'android' / 'res', 'values-night'))
    radius = values(theme / 'systemui' / 'res', 'values')['qs_corner_radius']
    out = {'radius': int(float(radius[:-2]))}
    for mode, colors in (('light', light), ('dark', dark)):
        suffix = '_' + mode
        out[mode] = {key: colors[name + suffix] for key, name in (
            ('background', 'system_surface'), ('card', 'system_surface_container'),
            ('off', 'system_surface_container_high'), ('text', 'system_on_surface'),
            ('accent', 'system_primary'), ('onAccent', 'system_on_primary'))}
    return out


def run(*command):
    subprocess.run([str(part) for part in command], check=True, stdout=subprocess.DEVNULL)


def publish(source, stem, suffix):
    data = source.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    name = f'{stem}-{digest[:12]}{suffix}'
    (DIST / name).write_bytes(data)
    return {'name': name, 'sha256': digest, 'size': len(data)}


def build_apk(theme, target, meta, work, keys):
    res = theme / target / 'res'
    lint(res)
    package = f'{PREFIX}{theme.name}.{target}'
    manifest = work / 'AndroidManifest.xml'
    manifest.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android"\n'
        f'    package="{package}"\n'
        f'    android:versionCode="{meta["version"]}"\n'
        f'    android:versionName="{meta["version"]}">\n'
        f'    <overlay android:targetPackage="{TARGETS[target]}"\n'
        f'        android:category="{CATEGORY}"\n'
        '        android:priority="1" />\n'
        f'    <application android:label="{meta["name"]}" android:hasCode="false" />\n'
        '</manifest>\n')
    compiled, linked, aligned, signed = (work / n for n in
                                         ('res.zip', 'linked.apk', 'aligned.apk', 'signed.apk'))
    run(os.environ['AAPT2'], 'compile', '--dir', res, '-o', compiled)
    run(os.environ['AAPT2'], 'link', '-o', linked, '-I', os.environ['ANDROID_JAR'],
        '--manifest', manifest, '--min-sdk-version', '33', '--target-sdk-version', '36',
        compiled)
    run(os.environ['ZIPALIGN'], '-f', '4', linked, aligned)
    run(os.environ['JAVA'], '-jar', os.environ['APKSIGNER'], 'sign',
        '--key', keys / 'theme-apk.pk8', '--cert', keys / 'theme-apk.x509.pem',
        '--v4-signing-enabled', 'false', '--out', signed, aligned)
    return dict(publish(signed, f'{theme.name}-{target}', '.apk'), package=package)


def main():
    keys = pathlib.Path(os.environ.get('KEYS', '~/.lightning-keys')).expanduser()
    shutil.rmtree(DIST, ignore_errors=True)
    DIST.mkdir()
    themes = []
    for theme in sorted((ROOT / 'themes').iterdir()):
        meta = json.loads((theme / 'theme.json').read_text())
        if not re.fullmatch(r'[a-z][a-z0-9-]*', theme.name):
            raise ValueError(f'bad theme id {theme.name}')
        entry = dict(id=theme.name, author='LightningOS', **meta)
        if meta['type'] == 'style':
            if not theme.name.isalnum():
                raise ValueError(f'style id {theme.name} must be a package segment')
            entry.update(minSdk=MIN_SDK, maxSdk=MAX_SDK, look=look(theme))
            entry['files'] = []
            for target in TARGETS:
                with tempfile.TemporaryDirectory() as work:
                    entry['files'].append(
                        build_apk(theme, target, meta, pathlib.Path(work), keys))
        elif meta['type'] == 'wallpaper':
            entry['files'] = [publish(theme / 'wallpaper.jpg', theme.name, '.jpg')]
            entry['preview'] = publish(theme / 'preview.jpg', theme.name + '-preview', '.jpg')
        else:
            raise ValueError(f'unknown type {meta["type"]}')
        themes.append(entry)

    looks = json.loads((ROOT / 'looks.json').read_text())
    known = {theme['id'] for theme in themes}
    for item in looks:
        if not set(item['items']) <= known:
            raise ValueError(f'look {item["id"]} names a missing theme')

    now = int(time.time())
    index = DIST / 'index.json'
    index.write_text(json.dumps({'format': 1, 'serial': now, 'expires': now + LIFETIME,
                                 'themes': themes, 'looks': looks},
                                separators=(',', ':')))
    signature = DIST / 'index.sig'
    run('openssl', 'dgst', '-sha256', '-sign', keys / 'theme-index.key', '-out', signature, index)
    run('openssl', 'dgst', '-sha256', '-verify', keys / 'theme-index.pub',
        '-signature', signature, index)
    for path in DIST.glob('*.apk'):
        run(os.environ['JAVA'], '-jar', os.environ['APKSIGNER'], 'verify', path)
    print(f'{len(themes)} themes, {len(list(DIST.iterdir()))} release files in {DIST}')


if __name__ == '__main__':
    sys.exit(main())
