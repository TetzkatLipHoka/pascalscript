#!/usr/bin/env python3
"""limitsfreq.py - how often does each PascalScript limit occur in the Delphi units?

    python limitsfreq.py <d12_scan.json> [md]

Per feature: occurrences by unit group (RTL = System.*, VCL = Vcl.*, DB = Data.*/Datasnap.*,
WinAPI = Winapi.*), the number of units with at least one occurrence, and the units
that are (nearly) unusable without it: >= 50 % of their declarations are affected
(and at least 20 declarations).
"""
import sys
import json
from collections import defaultdict

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import inventory  # noqa: E402

GROUPS = ['RTL', 'VCL', 'DB', 'WinAPI']
CAT2GROUP = {'rtl': 'RTL', 'rtl-win': 'RTL', 'rtl-net': 'RTL', 'other': 'RTL',
             'vcl': 'VCL', 'db-core': 'DB', 'db-other': 'DB', 'winapi': 'WinAPI'}

# feature -> (label, numerator function, denominator function)
def calls(s):
    return s['routines'] + s['methods_pub']


FEATURES = [
    ('Überladene Routinen/Methoden', lambda s: s['overload_routines'] + s['overload_methods'], calls),
    ('Default-Parameter', lambda s: s['default_params'], calls),
    ('Generics (Typen + Routinen)', lambda s: s['generic_types'] + s['generic_routines'],
     lambda s: s['types'] + s['routines']),
    ('Anonyme Methoden (Typen + Parameter)', lambda s: s['anonmethod_types'] + s['anon_params'], calls),
    ('Records mit Methoden/Operatoren', lambda s: s['record_methods'], lambda s: max(1, s['records'])),
    ('Klassenreferenzen (class of)', lambda s: s['classref'], lambda s: s['types']),
    ('Zeigerparameter', lambda s: s['ptr_params'], calls),
    ('Typisierte Zeigertypen (^T)', lambda s: s['pointer_types'], lambda s: s['types']),
    ('class-Methoden (statisch)', lambda s: s['static_methods'], calls),
    ('class-Properties / class var', lambda s: s['static_props'] + s['class_fields'], lambda s: max(1, s['props_pub'] + s['fields_pub'])),
    ('Interfaces', lambda s: s['interfaces'], lambda s: max(1, s['interfaces'] + s['classes'])),
    ('Class/Record-Helper', lambda s: s['helpers'], lambda s: s['types']),
    ('Ereignistypen (of object)', lambda s: s['events'], lambda s: s['types']),
    ('Aufzählungen mit Werten', lambda s: s['enum_explicit'], lambda s: max(1, s['enums'])),
    ('Variantenrecords', lambda s: s['variant_records'], lambda s: max(1, s['records'])),
    ('Teilbereichstypen', lambda s: s['subrange'], lambda s: s['types']),
    ('Verschachtelte Typen', lambda s: s['nested_types'], lambda s: s['types']),
    ('array of const', lambda s: s['aoc'], calls),
    ('Ausnahmeklassen (E...)', lambda s: s['exception_classes'], lambda s: max(1, s['classes'])),
]


def main(scanp):
    scan = json.load(open(scanp, encoding='utf-8'))
    units = []
    for full, e in scan.items():
        cat = inventory.category(full)
        g = CAT2GROUP.get(cat)
        if not g:
            continue
        units.append((full, g, e['summary']))
    print('units per group:', {g: sum(1 for u in units if u[1] == g) for g in GROUPS})
    print('declarations per group:', {g: sum(u[2]['consts'] + u[2]['types'] + u[2]['routines'] + u[2]['members_pub']
                                          for u in units if u[1] == g) for g in GROUPS})
    for label, num, den in FEATURES:
        occ = defaultdict(int)
        nu = defaultdict(int)
        heavy = []
        for full, g, s in units:
            n = num(s)
            occ[g] += n
            if n > 0:
                nu[g] += 1
            d = den(s)
            decls = s['consts'] + s['types'] + s['routines'] + s['members_pub']
            if n > 0 and d > 0 and decls >= 20 and n / d >= 0.5:
                heavy.append((full.split('.')[-1], min(100, round(100.0 * n / d))))
        heavy.sort(key=lambda x: -x[1])
        print('%-40s occ %s | units>=1 %s | >=50%% affected: %d %s' % (
            label, '/'.join(str(occ[g]) for g in GROUPS), '/'.join(str(nu[g]) for g in GROUPS),
            len(heavy), ', '.join('%s %d%%' % h for h in heavy[:7])))


if __name__ == '__main__':
    main(sys.argv[1])
