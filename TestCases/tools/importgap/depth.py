#!/usr/bin/env python3
"""depth.py - how deep are the existing importers?

Compares what a Delphi 12.3 unit declares publicly (passcan, from
inventory.py's d12_scan.json) with what psdump.exe found registered in the
compiler.  Also classifies the silently dropped registrations of the
logging build (dump_loss.txt) into 'ordering' vs 'never registered'.

    python depth.py <inv_dir/d12_scan.json> <dump_stock.txt> <dump_loss.txt> <outdir>

Accuracy (see Docs/ImportAnalyse.md): the PS side is exact (read from the
compiler); the Delphi side is a token scan - it counts DISTINCT NAMES, so an
overload set counts once, and conditional compilation uses a fixed Win32
define set.  Members are compared by name only, not by signature.
"""
import sys
import os
import json
from collections import defaultdict, OrderedDict

UNITS = OrderedDict([
    ('System', 'System'), ('Classes', 'System.Classes'), ('SysUtils', 'System.SysUtils'),
    ('DateUtils', 'System.DateUtils'), ('Math', 'System.Math'), ('StrUtils', 'System.StrUtils'),
    ('Graphics', 'Vcl.Graphics'), ('Controls', 'Vcl.Controls'), ('Forms', 'Vcl.Forms'),
    ('StdCtrls', 'Vcl.StdCtrls'), ('ExtCtrls', 'Vcl.ExtCtrls'), ('Buttons', 'Vcl.Buttons'),
    ('Menus', 'Vcl.Menus'), ('Dialogs', 'Vcl.Dialogs'), ('DB', 'Data.DB'),
    ('ComObj', 'System.Win.ComObj'), ('Registry', 'System.Win.Registry'),
    ('IniFiles', 'System.IniFiles'),
])
ROUTINE_KW = {'function', 'procedure', 'constructor', 'destructor', 'operator'}
PUBLIC = {'public', 'published', 'default'}


# ------------------------------------------------------------- PS side

def chain_members(ps, key):
    """Methods and properties registered on a PS class or any ancestor (an
    override in Delphi needs no second registration in PS)."""
    m, p = set(), set()
    seen = set()
    while key and key not in seen and key in ps['classes']:
        seen.add(key)
        c = ps['classes'][key]
        m |= set(c['m'])
        p |= set(c['p'])
        par = c.get('parent', '-')
        key = par.lower() if par and par != '-' else None
    return m, p


def load_dump(path):
    d = {'types': {}, 'classes': {}, 'funcs': defaultdict(list), 'consts': {},
         'step_of': {}, 'steps': [], 'loss': []}
    step = '?'
    with open(path, encoding='utf-8-sig') as f:
        for line in f:
            line = line.rstrip('\r\n')
            if line.startswith('@STEP '):
                step = line[6:]
                d['steps'].append(step)
                continue
            if line.startswith('@LOSS\t'):
                p = line.split('\t')
                d['loss'].append({'kind': p[1], 'cls': p[2], 'name': p[3],
                                  'type': p[4], 'bad': p[5] if len(p) > 5 else '',
                                  'step': step})
                continue
            p = line.split('\t')
            k = p[0]
            if k == 'T':
                d['types'][p[1].lower()] = {'name': p[1], 'kind': p[2], 'step': step,
                                            'n': p[3] if len(p) > 3 else ''}
            elif k == 'L':
                c = d['classes'].setdefault(p[1].lower(), {'name': p[1], 'm': defaultdict(list),
                                                          'p': {}, 'step': step})
                c['parent'] = p[2]
            elif k == 'M':
                c = d['classes'].setdefault(p[1].lower(), {'name': p[1], 'm': defaultdict(list),
                                                          'p': {}, 'step': step})
                c['m'][p[2].lower()].append((step, p[3] if len(p) > 3 else ''))
            elif k == 'P':
                c = d['classes'].setdefault(p[1].lower(), {'name': p[1], 'm': defaultdict(list),
                                                          'p': {}, 'step': step})
                c['p'][p[2].lower()] = (step, p[3])
            elif k == 'F':
                d['funcs'][p[1].lower()].append((step, p[2] if len(p) > 2 else ''))
            elif k == 'C':
                d['consts'][p[1].lower()] = step
    return d


# ---------------------------------------------------------- Delphi side

def flatten_types(ts, out):
    for t in ts:
        out.append(t)
        flatten_types(t.get('nested', []), out)


def delphi_unit(scan):
    """Merge forward declarations; return dict of the unit's public surface."""
    types = []
    flatten_types(scan['types'], types)
    by = {}
    for t in types:
        k = t['name'].lower()
        if k not in by or len(t['members']) > len(by[k]['members']) or by[k]['kind'] == 'forward':
            by[k] = t
    classes = {}
    for k, t in by.items():
        if t['kind'] in ('class', 'interface', 'record', 'object', 'helper'):
            ms = set()
            ps = set()
            for m in t['members']:
                if m['vis'] not in PUBLIC:
                    continue
                if m['k'] in ROUTINE_KW:
                    ms.add(m['name'].lower())
                elif m['k'] == 'property':
                    ps.add(m['name'].lower())
            classes[k] = {'name': t['name'], 'kind': t['kind'], 'm': ms, 'p': ps,
                          'generic': t['generic']}
    routines = {r['name'].lower() for r in scan['routines']}
    consts = {c['name'].lower() for c in scan['consts']}
    tnames = {k: t['kind'] for k, t in by.items() if t['kind'] != 'forward'}
    return {'classes': classes, 'routines': routines, 'consts': consts, 'types': tnames,
            'nroutines_decl': len(scan['routines'])}


def pct(a, b):
    return '-' if b == 0 else '%d%%' % round(100.0 * a / b)


def main(scanpath, stock, lossp, outdir):
    os.makedirs(outdir, exist_ok=True)
    scan = json.load(open(scanpath, encoding='utf-8'))
    ps = load_dump(stock)
    psl = load_dump(lossp)
    ps_types = set(ps['types'])
    ps_funcs = set(ps['funcs'])
    ps_consts = set(ps['consts'])
    out = {}
    rows = []
    gaps = {}
    for key, full in UNITS.items():
        if full not in scan:
            print('missing in scan:', full)
            continue
        du = delphi_unit(scan[full]['scan'])
        # consts: also enum elements are registered as constants, collect them
        enum_items = set()
        r_have = du['routines'] & ps_funcs
        c_have = du['consts'] & ps_consts
        t_have = {t for t in du['types'] if t in ps_types}
        cls_have = [k for k in du['classes'] if k in ps['classes']]
        m_tot = m_have = p_tot = p_have = 0
        for k in cls_have:
            dc = du['classes'][k]
            pm, pp_ = chain_members(ps, k)
            m_tot += len(dc['m'])
            p_tot += len(dc['p'])
            m_have += len(dc['m'] & pm)
            p_have += len(dc['p'] & pp_)
        # members of classes that exist in Delphi but not at all in PS
        miss_cls = [du['classes'][k] for k in du['classes']
                    if k not in ps['classes'] and not du['classes'][k]['generic']
                    and du['classes'][k]['kind'] in ('class', 'interface')]
        miss_m = sum(len(c['m']) for c in miss_cls)
        miss_p = sum(len(c['p']) for c in miss_cls)
        n_cls = sum(1 for c in du['classes'].values() if c['kind'] in ('class', 'interface')
                    and not c['generic'])
        n_cls_have = sum(1 for k in cls_have if du['classes'][k]['kind'] in ('class', 'interface'))
        row = {
            'unit': key,
            'd_consts': len(du['consts']), 'ps_consts': len(c_have),
            'd_types': len(du['types']), 'ps_types': len(t_have),
            'd_routines': len(du['routines']), 'ps_routines': len(r_have),
            'd_classes': n_cls, 'ps_classes': n_cls_have,
            'd_methods': m_tot + miss_m, 'ps_methods': m_have,
            'd_props': p_tot + miss_p, 'ps_props': p_have,
            'm_tot_in_registered': m_tot, 'p_tot_in_registered': p_tot,
        }
        rows.append(row)
        gaps[key] = {
            'missing_routines': sorted(du['routines'] - ps_funcs),
            'missing_consts': sorted(du['consts'] - ps_consts),
            'missing_types': sorted(t for t in du['types'] if t not in ps_types),
            'missing_classes': sorted(c['name'] for c in miss_cls),
            'class_gaps': {},
        }
        for k in cls_have:
            dc = du['classes'][k]
            pm, pp_ = chain_members(ps, k)
            mm = sorted(dc['m'] - pm)
            pp = sorted(dc['p'] - pp_)
            if mm or pp:
                gaps[key]['class_gaps'][dc['name']] = {
                    'methods': len(dc['m']), 'm_missing': mm, 'props': len(dc['p']),
                    'p_missing': pp}
    # --- table
    hdr = ('unit', 'consts D/PS', 'types D/PS', 'routines D/PS', 'classes D/PS',
           'methods D/PS (all)', 'props D/PS (all)', 'methods in regd. classes')
    lines = ['| ' + ' | '.join(hdr) + ' |', '|' + '---|' * len(hdr)]
    for r in rows:
        lines.append('| %s | %d / %d (%s) | %d / %d (%s) | %d / %d (%s) | %d / %d (%s) | %d / %d (%s) | %d / %d (%s) | %d / %d (%s) |' % (
            r['unit'],
            r['d_consts'], r['ps_consts'], pct(r['ps_consts'], r['d_consts']),
            r['d_types'], r['ps_types'], pct(r['ps_types'], r['d_types']),
            r['d_routines'], r['ps_routines'], pct(r['ps_routines'], r['d_routines']),
            r['d_classes'], r['ps_classes'], pct(r['ps_classes'], r['d_classes']),
            r['d_methods'], r['ps_methods'], pct(r['ps_methods'], r['d_methods']),
            r['d_props'], r['ps_props'], pct(r['ps_props'], r['d_props']),
            r['m_tot_in_registered'], r['ps_methods'], pct(r['ps_methods'], r['m_tot_in_registered'])))
    open(os.path.join(outdir, 'depth_table.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    json.dump(gaps, open(os.path.join(outdir, 'depth_gaps.json'), 'w', encoding='utf-8'), indent=1)
    print('\n'.join(lines))

    # --- "hidden" coverage: Delphi units we cover although we have no importer
    hid = []
    ours = set(UNITS.values())
    for full, e in scan.items():
        if full in ours:
            continue
        du = delphi_unit(e['scan'])
        rr = du['routines'] & ps_funcs
        cl = [k for k in du['classes'] if k in ps['classes']
              and du['classes'][k]['kind'] in ('class', 'interface')]
        tt = {t for t in du['types'] if t in ps_types}
        if rr or cl or tt:
            hid.append((full, len(rr), len(du['routines']), len(cl), len(tt), len(du['types'])))
    hid.sort(key=lambda x: -(x[1] + x[3] + x[4]))
    with open(os.path.join(outdir, 'hidden_coverage.tsv'), 'w', encoding='utf-8') as f:
        f.write('unit\troutines_hit\troutines\tclasses_hit\ttypes_hit\ttypes\n')
        for h in hid:
            f.write('\t'.join(str(x) for x in h) + '\n')
    print('\nhidden coverage (top 25 of %d):' % len(hid))
    for h in hid[:25]:
        print('  ', h)

    # --- loss classification
    final_types = set(psl['types'])
    final_classes = psl['classes']
    cls_rows = []
    for l in psl['loss']:
        if l['kind'] == 'PROP':
            cl = final_classes.get(l['cls'].lower())
            healed = bool(cl and l['name'].lower() in cl['p'])
            badt = l['bad'] or l['type']
            tinfo = psl['types'].get(badt.lower())
            if healed:
                c = 'healed later (re-registered by a later unit)'
            elif tinfo is not None:
                c = 'ORDER: type %s is registered later (%s)' % (tinfo['name'], tinfo['step'])
            else:
                c = 'NEVER: type not registered by any stock unit'
            cls_rows.append((l['step'], l['cls'], l['name'], badt, c))
        else:
            cls_rows.append((l['step'], l['cls'], 'METHOD', l['name'], 'method signature does not parse'))
    with open(os.path.join(outdir, 'loss_classified.tsv'), 'w', encoding='utf-8') as f:
        for r in cls_rows:
            f.write('\t'.join(r) + '\n')
    cnt = defaultdict(int)
    for r in cls_rows:
        cnt[r[4].split(':')[0].split(' (')[0]] += 1
    print('\nlosses:', len(cls_rows), dict(cnt))
    for r in cls_rows:
        print('  ', r)


if __name__ == '__main__':
    main(*sys.argv[1:5])
