#!/usr/bin/env python3
"""feasibility.py - per candidate unit: size, dependencies, platform,
first compiler, PascalScript-hostile constructs, generator outcome.

    python feasibility.py <d12_scan.json> <inventory.tsv> <outdir> label=gen_result.tsv ...

Writes <outdir>/feasibility.tsv (all candidates) and prints aggregates.
Judgement columns (wave, value) live in WAVES below, not in the data.
"""
import sys
import os
import csv
import json
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402

CANDIDATE_CATS = {'rtl', 'rtl-win', 'rtl-net', 'vcl', 'db-core', 'db-other', 'winapi', 'other'}

# units we already import (short keys, lower case)
OURS = {'system', 'classes', 'sysutils', 'dateutils', 'math', 'strutils', 'graphics',
        'controls', 'forms', 'stdctrls', 'extctrls', 'buttons', 'menus', 'dialogs', 'db',
        'comobj', 'registry', 'inifiles'}


def load_gen(path):
    d = {}
    if path and os.path.exists(path):
        for r in csv.DictReader(open(path, encoding='utf-8'), delimiter='\t'):
            d[r['unit'].lower()] = r
    return d


def main(scanp, invp, outdir, *gens):
    os.makedirs(outdir, exist_ok=True)
    scan = json.load(open(scanp, encoding='utf-8'))
    inv = {r['unit'].lower(): r for r in csv.DictReader(open(invp, encoding='utf-8'), delimiter='\t')}
    gen = {}
    for g in gens:
        lab, pth = g.split('=', 1)
        gen[lab] = load_gen(pth)
    rows = []
    for full, e in scan.items():
        cat = inventory.category(full)
        if cat not in CANDIDATE_CATS:
            continue
        k = inventory.short_key(full)
        s = e['summary']
        u = e['scan']
        uses = [inventory.short_key(x).lower() for x in u['uses']]
        win = any(x.lower() in ('winapi.windows', 'windows') for x in u['uses']) or \
            cat in ('winapi', 'rtl-win') or e['group'] == 'rtl-win'
        miss = sorted({x for x in uses if x not in OURS and x != 'system'})
        decls = s['consts'] + s['types'] + s['routines'] + s['members_pub']
        hostile = {
            'gen': s['generic_types'] + s['generic_routines'],
            'anon': s['anonmethod_types'] + s['anon_params'],
            'recm': s['record_methods'],
            'cref': s['classref'],
            'aoc': s['aoc'],
            'defp': s['default_params'],
            'ovl': s['overload_routines'] + s['overload_methods'],
            'ptr': s['ptr_params'],
            'inl': s['inline'],
        }
        r = inv.get(k.lower(), {})
        first = next((c for c in ('D7', 'D2009', 'D10', 'D10.1', 'D10.2', 'D10.3', 'D10.4',
                                  'D11.3', 'D12.3', 'D13.2') if r.get(c) == 'Y'), '-')
        rows.append({
            'unit': k, 'full': full, 'cat': cat, 'win': 'Y' if win else '',
            'tms': len(r.get('tms_versions', '').split(',')) if r.get('tms_versions') else 0,
            'first': first, 'decls': decls, 'classes': s['kinds'].get('class', 0),
            'routines': s['routines'], 'consts': s['consts'], 'types': s['types'],
            'members': s['members_pub'], 'deps_missing': ','.join(miss),
            **hostile,
            'ours': 'Y' if k.lower() in OURS else '',
        })
        for lab, d in gen.items():
            a = d.get(k.lower(), {})
            rows[-1][lab] = (a.get('parse', '') + '/' + a.get('compile', '')) if a else ''
    rows.sort(key=lambda x: (x['cat'], x['unit'].lower()))
    cols = list(rows[0].keys())
    with open(os.path.join(outdir, 'feasibility.tsv'), 'w', encoding='utf-8') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows:
            f.write('\t'.join(str(r[c]) for c in cols) + '\n')
    print('candidates:', len(rows))
    print('by cat:', Counter(r['cat'] for r in rows))
    print('already ours:', sum(1 for r in rows if r['ours']))
    print('total decls of non-ours candidates:', sum(r['decls'] for r in rows if not r['ours']))


if __name__ == '__main__':
    main(*sys.argv[1:])
