#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Powered by VirgoStars — https://www.virgostars.it/
# Adapted from tools/collect_rust_dependency_notices.py for the Node graph.
"""Collect exact upstream license bytes for the Windows Node dependency graph."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
DEST = ROOT / 'THIRD_PARTY_RUST.txt'
TARGET = 'x86_64-pc-windows-msvc'
# These published crates omit their repository-level LICENSE. Pin both crate
# version and its Cargo-recorded upstream revision before using that file.
NAPI_REVISIONS = {
    ('napi', '2.16.17'): 'f2178312d0e3e07beecc19836b91716a229107d3',
    ('napi-build', '2.6.0'): 'a94cef33f62e74682963dd085e283f52dcec2600',
    ('napi-derive', '2.16.13'): 'a312b7eb4e12d3e0a3e9770429ee05c333947a39',
    ('napi-derive-backend', '1.0.75'): 'a312b7eb4e12d3e0a3e9770429ee05c333947a39',
    ('napi-sys', '2.4.0'): 'f1b8ab5e645e674df33c796ef75aa278cd1b4a31',
}
NAPI_LICENSE_SHA256 = '3f1ce66533302df3a32edbfdfc0b78f0dd34659e4c1f5817162e5ea3c2297215'


def collect():
    result = subprocess.run(['cargo', 'metadata', '--locked', '--offline', '--filter-platform', TARGET,
                             '--format-version', '1'], cwd=ROOT, check=True, text=True, capture_output=True)
    packages, texts = {}, {}
    for package in json.loads(result.stdout)['packages']:
        if not package.get('source'):
            continue
        key = (package['name'], package['version'])
        root = Path(package['manifest_path']).parent
        paths = sorted(p for p in root.iterdir() if p.is_file() and p.name.upper().startswith(('LICENSE', 'COPYING', 'NOTICE')))
        if not paths and key in NAPI_REVISIONS:
            vcs = json.loads((root / '.cargo_vcs_info.json').read_text(encoding='utf-8'))
            if vcs['git']['sha1'] != NAPI_REVISIONS[key] or package.get('repository') != 'https://github.com/napi-rs/napi-rs':
                raise RuntimeError(f'Unexpected napi-rs provenance for {key}')
            upstream = ROOT / 'third_party/napi-rs-LICENSE.txt'
            if hashlib.sha256(upstream.read_bytes()).hexdigest() != NAPI_LICENSE_SHA256:
                raise RuntimeError('Pinned napi-rs license bytes changed')
            paths = [upstream]
        if not paths:
            raise RuntimeError(f'Missing upstream license notice for {key}')
        references = []
        for path in paths:
            content = path.read_bytes()
            digest = hashlib.sha256(content).hexdigest()
            texts[digest] = content
            references.append((path.name, digest))
        value = (package.get('license') or 'unspecified', references)
        if key in packages and packages[key] != value:
            raise RuntimeError(f'Conflicting license metadata for {key}')
        packages[key] = value
    lines = [b'Third-party Rust dependency license notices\n',
             f'Generated from the locked Cargo graph for {TARGET}.\n'.encode(),
             b'Each SHA-256 identifies the exact upstream license file bytes below.\n\n']
    for (name, version), (expression, refs) in sorted(packages.items()):
        lines.append(f'{name} {version} [{expression}]\n'.encode())
        for filename, digest in refs:
            lines.append(f'  {filename}: sha256 {digest}\n'.encode())
    for digest, content in sorted(texts.items()):
        lines.extend((f'\n--- BEGIN sha256 {digest} ---\n'.encode(), content,
                      f'\n--- END sha256 {digest} ---\n'.encode()))
    return b''.join(lines)


if __name__ == '__main__':
    data = collect()
    if sys.argv[1:] == ['--check']:
        if not DEST.is_file() or DEST.read_bytes() != data:
            raise SystemExit('Node Rust dependency notices are missing or stale')
        print('Node Rust dependency notices match the locked Windows graph')
    elif not sys.argv[1:]:
        DEST.write_bytes(data)
        print(f'Wrote {DEST.name} ({len(data)} bytes)')
    else:
        raise SystemExit('Usage: python collect-notices.py [--check]')
