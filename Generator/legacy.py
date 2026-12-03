"""The names the hand-written import units bound their routines under, kept for the bytecode compiled with them.

Read once from the last commit that has the hand-written units (BASE) into legacy/<unit>.txt, one line per
routine: script name, run time name, parameter types. The generated unit declares the routine under its Delphi
name and gives the overload of those parameter types that run time name: old bytecode still finds it.

    python legacy.py            # writes legacy/<file>.txt for every hand-written compile side
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spaces  # noqa: E402

BASE = '515514a'
FILES = ['uPSC_Math.pas', 'uPSC_SysUtils.pas', 'uPSC_dateutils.pas', 'uPSC_StrUtils.pas', 'uPSC_std.pas',
         'uPSC_classes.pas', 'uPSC_graphics.pas', 'uPSC_menus.pas', 'uPSC_controls.pas', 'uPSC_forms.pas',
         'uPSC_stdctrls.pas', 'uPSC_extctrls.pas', 'uPSC_buttons.pas', 'uPSC_DB.pas', 'uPSC_comobj.pas']
CALL = re.compile(r"AddDelphiFunction\(\s*'(.*)'\s*\)(?:\.ImportName\s*:=\s*'(\w+)')?\s*;", re.I)


def param_types(sig):
    sig = re.sub(r'\{.*?\}', '', sig)
    m = re.match(r'\s*(?:function|procedure)\s+(\w+)\s*(?:\((.*?)\))?', sig, re.S | re.I)
    if not m:
        return None, None
    out = []
    for group in filter(None, (g.strip() for g in (m.group(2) or '').split(';'))):
        if ':' not in group:
            return m.group(1), None              # an untyped parameter
        names, typ = group.rsplit(':', 1)
        typ = typ.split('=')[0]
        names = re.sub(r'^(const|var|out|constref)\s+', '', names.strip(), flags=re.I)
        out += [re.sub(r'\s+', '', typ).lower()] * len(names.split(','))
    return m.group(1), out


def extract(fn):
    text = subprocess.run(['git', 'show', '%s:Source/%s' % (BASE, fn)], cwd=os.path.dirname(spaces.HERE),
                          capture_output=True, check=True).stdout.decode('latin-1')
    text = re.sub(r'\(\*.*?\*\)', '', text, flags=re.S)
    rows = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith('//'):
            continue
        m = CALL.search(s)
        if not m:
            continue
        name, types = param_types(m.group(1))
        if name is None or types is None:
            continue
        rows.append((name, m.group(2) or name, types))
    return rows


def extract_consts(fn):
    text = subprocess.run(['git', 'show', '%s:Source/%s' % (BASE, fn)], cwd=os.path.dirname(spaces.HERE),
                          capture_output=True, check=True).stdout.decode('latin-1')
    text = re.sub(r'\(\*.*?\*\)', '', text, flags=re.S)
    text = '\n'.join(x for x in text.splitlines() if not x.strip().startswith('//'))
    return sorted({m for m in re.findall(r"AddConstant\w*\(\s*'(\w+)'", text, re.I)}, key=str.upper)


def load_consts(fn):
    """the upper-case names of the constants hand-written compile side fn registered"""
    p = os.path.join(spaces.HERE, 'legacy', os.path.splitext(fn)[0] + '.const.txt')
    if not os.path.isfile(p):
        return set()
    return {x.strip().upper() for x in open(p, encoding='utf-8') if x.strip() and not x.startswith('#')}


def load(fn):
    p = os.path.join(spaces.HERE, 'legacy', os.path.splitext(fn)[0] + '.txt')
    out = []
    if os.path.isfile(p):
        for line in open(p, encoding='utf-8'):
            if line.strip() and not line.startswith('#'):
                name, imp, types = line.rstrip('\n').split('\t')
                out.append((name, imp, types.split(',') if types else []))
    return out


if __name__ == '__main__':
    d = os.path.join(spaces.HERE, 'legacy')
    os.makedirs(d, exist_ok=True)
    for fn in FILES:
        rows = extract(fn)
        with open(os.path.join(d, os.path.splitext(fn)[0] + '.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('# script name, run time name, parameter types of %s at %s\n' % (fn, BASE))
            for name, imp, types in rows:
                f.write('%s\t%s\t%s\n' % (name, imp, ','.join(types)))
        cs = extract_consts(fn)
        with open(os.path.join(d, os.path.splitext(fn)[0] + '.const.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('# the constants %s registered at %s\n' % (fn, BASE))
            f.write(''.join(c + '\n' for c in cs))
        print('%-20s %4d routines, %3d constants' % (fn, len(rows), len(cs)))
