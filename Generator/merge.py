"""Merge the spaces' snapshots of a unit into one model: each declaration with the spaces it is in, as written.

A declaration is identified by its kind, name and, for a routine or method, its signature (modes and types of
the parameters, the result, the calling convention); its variants are its distinct texts (parameter names,
defaults, hints). Every variant carries the set of spaces it is declared in, and guard() turns such a set into
the condition a generated unit tests:

    {$IFDEF FPC}  defined(WIN32) / defined(WIN64) / defined(LINUX)
    {$ELSE}       CompilerVersion ranges, defined(CPUX64)

    python merge.py [Unit ...]          # writes api/merged/<Unit>.api, the union with each variant's spaces
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pasread  # noqa: E402
import snapshot  # noqa: E402
import spaces  # noqa: E402

DELPHI = [s for s in spaces.SPACES if s.family == 'delphi']
FPC = [s for s in spaces.SPACES if s.family == 'fpc']


# ------------------------------------------------------------------ loading


def load(unit):
    """{space name: unit model} of every space that has unit"""
    out = {}
    for sp in spaces.SPACES:
        p = os.path.join(spaces.HERE, 'api', sp.name, unit + '.api')
        if os.path.isfile(p):
            out[sp.name] = pasread.read_text(open(p, encoding='utf-8').read(), None, p, snapshot=True, name=unit)
    return out


# ------------------------------------------------------------------ keys


def norm(t):
    if t is None:
        return ''
    if not isinstance(t, str):
        t = pasread.render_type_inline(t)
    return re.sub(r'\s+', '', t).lower()


def sig(r):
    """what tells an overload from another: its parameters' modes and types, its result, how it is called"""
    ps = tuple((p.mode, p.get('attr') or '', norm(p.type)) for p in r.params)
    cc = tuple(d for d in r.dirs if d in pasread.CALLCONV)
    return (r.rkind, bool(r.get('cls')), 'static' in r.dirs, ps, norm(r.result), cc)


def key(d):
    if d.kind == 'routine':
        return ('R', (d.name or '').upper(), sig(d))
    if d.kind == 'property':
        return ('P', d.name.upper(), tuple(norm(p.type) for p in d.params))
    if d.kind == 'field':
        return ('F', d.name.upper())
    if d.kind == 'const':
        return ('C', d.name.upper())
    if d.kind == 'var':
        return ('V', d.name.upper())
    return ('T', (d.name or '').upper())


KEEP_DIRS = pasread.CALLCONV | {'static', 'varargs'}


def const_class(v):
    """what an untyped constant's value makes of its type: a number, a real, a string ... (its value the
    generated unit takes from the host's own constant)"""
    v = v.strip()
    if re.fullmatch(r"'(?:[^']|'')'|#\$?[0-9A-Fa-f]+", v):
        return 'char'
    if re.fullmatch(r"('(?:[^']|'')*'|#\$?[0-9A-Fa-f]+)+", v):
        return 'string'
    if re.fullmatch(r'-?(\$[0-9A-Fa-f]+|\d+)', v):
        return 'int'
    if re.fullmatch(r'-?\d+(\.\d+)?([eE][+-]?\d+)?', v):
        return 'real'
    if v.lower() in ('true', 'false'):
        return 'bool'
    if v.startswith('['):
        return 'set'
    return 'expr ' + norm(v)


def text(d):
    """what of a declaration a generated unit depends on: two spaces whose texts are equal share a variant.
    Parameter names, hints, a constant's literal and virtual or overload directives make no difference"""
    if d.kind == 'routine':
        ps = '; '.join('%s%s%s%s' % (p.mode + ' ' if p.mode else '', (p.get('attr') or '') + ' ' if p.get('attr')
                                     else '', ': ' + norm(p.type) if p.type is not None else '',
                                     ' = ' + norm(p.default) if p.default is not None else '') for p in d.params)
        return '%s%s %s(%s)%s %s' % ('class ' if d.get('cls') else '', d.rkind, d.name, ps,
                                     ': ' + norm(d.result) if d.result is not None else '',
                                     ' '.join(x for x in d.dirs if x in KEEP_DIRS))
    if d.kind == 'property':
        return '%sproperty %s[%s]: %s %s%s' % ('class ' if d.cls else '', d.name,
                                               '; '.join(norm(p.type) for p in d.params), norm(d.type),
                                               'R' if d.get('read') else '', 'W' if d.get('write') else '')
    if d.kind == 'field':
        return '%sfield %s: %s' % ('class ' if d.get('cls') else '', d.name, norm(d.type))
    if d.kind == 'const':
        return 'const %s: %s' % (d.name, norm(d.type) if d.type is not None else const_class(d.value))
    if d.kind == 'var':
        return 'var %s: %s' % (d.name, norm(d.type))
    if d.kind in ('record', 'object', 'class', 'interface', 'helper'):
        return header(d)
    hints = d.get('hints')
    d.hints = []
    t = pasread.render_typedecl(d, '')
    d.hints = hints
    return t


def show(d):
    """a declaration as the merged file shows it: its own text in its newest space"""
    if d.kind == 'routine':
        return pasread.render_routine(d)
    if d.kind in ('property', 'field', 'const'):
        return ' '.join(x.strip() for x in pasread.render_member(d, ''))
    if d.kind == 'var':
        return 'var %s: %s;' % (d.name, d.type if isinstance(d.type, str) else pasread.render_type_inline(d.type))
    if d.kind in ('record', 'object', 'class', 'interface', 'helper'):
        return pasread.render_typedecl(d, '').split('\n')[0]
    return pasread.render_typedecl(d, '')


def header(d):
    """a structure's own text without its members: kind, parent, interfaces, helper target, packing"""
    return '%s %s(%s) %s %s %s' % (d.kind, d.name, ', '.join(([d.get('parent')] if d.get('parent') else []) +
                                                            (d.get('intfs') or [])),
                                   d.get('helper') or '', 'packed' if d.get('packed') else '',
                                   'abstract' if d.get('abstract') else '')


# ------------------------------------------------------------------ the merged model


class Group:
    """one declaration across the spaces: its variants, each (text, set of space names, a declaration of it)"""

    def __init__(self, k):
        self.key = k
        self.variants = []          # [text, {space}, decl]
        self.members = None         # for a structure: {member key: Group}, member order kept in self.order
        self.order = []

    def add(self, space, d):
        t = text(d)
        for v in self.variants:
            if v[0] == t:
                v[1].add(space)
                if spaces.BY_NAME[space].family == 'delphi':
                    v[2] = d                  # spaces come oldest first: the newest Delphi one stays
                break
        else:
            self.variants.append([t, {space}, d])
        if d.kind in ('record', 'object', 'class', 'interface', 'helper'):
            if self.members is None:
                self.members = {}
            for m in (d.get('fields') or []) + d.members:
                if m.get('vis') in snapshot.SKIP_VIS:
                    continue
                mk = key(m)
                g = self.members.get(mk)
                if g is None:
                    g = self.members[mk] = Group(mk)
                    self.order.append(mk)
                g.add(space, m)
            if d.get('variant') is not None:
                vk = ('VARIANT',)
                g = self.members.get(vk)
                if g is None:
                    g = self.members[vk] = Group(vk)
                    self.order.append(vk)
                t2 = ' '.join(x.strip() for x in pasread.render_variant(d.variant, ''))
                for v in g.variants:
                    if v[0] == t2:
                        v[1].add(space)
                        break
                else:
                    g.variants.append([t2, {space}, d.variant])

    def spaces(self):
        out = set()
        for v in self.variants:
            out |= v[1]
        return out


def merge(unit):
    units = load(unit)
    groups, order = {}, []
    for sn, u in units.items():
        for d in u.decls:
            k = key(d)
            g = groups.get(k)
            if g is None:
                g = groups[k] = Group(k)
                order.append(k)
            g.add(sn, d)
    return units, [groups[k] for k in order]


# ------------------------------------------------------------------ guards


def runs(present, ordered):
    """maximal runs of present within ordered, as (first, last) pairs"""
    out = []
    cur = None
    for x in ordered:
        if x in present:
            cur = [x, x] if cur is None else [cur[0], x]
        else:
            if cur is not None:
                out.append(tuple(cur))
            cur = None
    if cur is not None:
        out.append(tuple(cur))
    return out


def _cv_runs(present, plat, universe):
    """the CompilerVersion condition for the versions of plat in present, against those in universe"""
    vers = [s for s in DELPHI if s.plat == plat and s.name in universe]
    have = {s.name for s in vers if s.name in present}
    if not have:
        return 'False'
    if len(have) == len(vers):
        return 'True'
    parts = []
    for a, b in runs(have, [s.name for s in vers]):
        sa = spaces.BY_NAME[a]
        sb = spaces.BY_NAME[b]
        i = [s.name for s in vers].index(b)
        lo = None if vers[0].name == a else sa.cv
        hi = vers[i + 1].cv if i + 1 < len(vers) else None
        # each comparison in parentheses: in Pascal, and and or bind before >= and <
        c = []
        if lo is not None:
            c.append('(CompilerVersion >= %g)' % lo)
        if hi is not None:
            c.append('(CompilerVersion < %g)' % hi)
        parts.append(' and '.join(c) if c else 'True')
    return ' or '.join('(%s)' % p if ' and ' in p and len(parts) > 1 else p for p in parts)


def delphi_guard(present, universe):
    """None when present holds every Delphi space of universe, else the {$IF} condition"""
    d_all = {s.name for s in DELPHI if s.name in universe}
    d_has = present & d_all
    if d_has == d_all:
        return None
    if not d_has:
        return 'False'
    c32 = _cv_runs(d_has, 'w32', universe)
    c64 = _cv_runs(d_has, 'w64', universe)
    # Win64 begins at XE2: a Win32 condition that holds where Win64 does needs no platform test
    w32_from10 = {s.name.replace('-w32', '-w64') for s in DELPHI if s.plat == 'w32' and s.name in d_has and
                  s.cv >= 30}
    w64_has = {s.name for s in DELPHI if s.plat == 'w64' and s.name in d_has}
    w64_all = {s.name for s in DELPHI if s.plat == 'w64' and s.name in universe}
    if w64_has == (w32_from10 & w64_all):
        return c32
    if c32 == 'False':
        return 'defined(CPUX64)' + ('' if c64 == 'True' else ' and (%s)' % c64)
    if c64 == 'False':
        return 'not defined(CPUX64)' + ('' if c32 == 'True' else ' and (%s)' % c32)
    return '(defined(CPUX64) and (%s)) or (not defined(CPUX64) and (%s))' % (c64, c32)


FPC_PLAT = {'fpc-w32': 'defined(WIN32)', 'fpc-w64': 'defined(WIN64)', 'fpc-lx64': 'defined(LINUX)'}


def fpc_guard(present, universe):
    f_all = {s.name for s in FPC if s.name in universe}
    f_has = present & f_all
    if f_has == f_all:
        return None
    if not f_has:
        return 'False'
    return ' or '.join(FPC_PLAT[n] for n in sorted(f_has))


def guard(present, universe):
    """the {$IF} condition under which a declaration of the spaces present exists, against the spaces of its
    unit (or owner) universe; None where it is everywhere. FPC and Delphi both take a mixed condition: FPC
    does not trip over CompilerVersion behind a false defined(FPC) (measured with FPC 3.2.2 and Delphi 7)"""
    f = fpc_guard(present, universe) if any(s.name in universe for s in FPC) else None
    d = delphi_guard(present, universe) if any(s.name in universe for s in DELPHI) else None
    if f is None and d is None:
        return None
    if f is None:
        return 'defined(FPC)' if d == 'False' else 'defined(FPC) or (%s)' % d
    if d is None:
        return 'not defined(FPC)' if f == 'False' else 'not defined(FPC) or (%s)' % f
    a = None if f == 'False' else ('defined(FPC)' if f is None else 'defined(FPC) and (%s)' % f)
    b = None if d == 'False' else 'not defined(FPC) and (%s)' % d
    return ' or '.join('(%s)' % x for x in (a, b) if x) or 'False'


def directives(present, universe):
    """the lines that open and close a guarded declaration, ('', '') where none is needed"""
    g = guard(present, universe)
    if g is None:
        return '', ''
    if g == 'defined(FPC)':
        return '{$IFDEF FPC}', '{$ENDIF}'
    if g == 'not defined(FPC)':
        return '{$IFNDEF FPC}', '{$ENDIF}'
    return '{$IF %s}' % g, '{$IFEND}'


def holds(cond, space):
    """cond as space's compiler evaluates it, with the symbols predef.py measured"""
    if cond is None:
        return True
    lx = pasread.Lexer('guard', space, text='')
    return lx.eval(cond, 0)


def check_guards(units, groups):
    """every guard holds exactly in the spaces of its variant: in each of them, and in no other space of its
    unit; returns the variants where it does not"""
    universe = set(units)
    bad = []

    def one(g, owner):
        for t, sset, d in g.variants:
            c = guard(sset, owner)
            for sn in owner:
                if holds(c, spaces.BY_NAME[sn]) != (sn in sset):
                    bad.append((t, sn, c))
                    break

    for g in groups:
        one(g, universe)
        if g.members:
            for m in g.members.values():
                one(m, g.spaces())
    return bad


def where(present, universe):
    """a short account of present against universe, for the merged file: d10.2-13.2 w32 w64, fpc w32 ..."""
    if present >= universe:
        return ''
    out = []
    for plat in ('w32', 'w64'):
        vers = [s for s in DELPHI if s.plat == plat and s.name in universe]
        have = [s.name for s in vers if s.name in present]
        if not have:
            continue
        rs = runs(set(have), [s.name for s in vers])
        out.append('%s %s' % (plat, ','.join(a.split('-')[0] if a == b else '%s-%s' % (a.split('-')[0],
                                                                                       b.split('-')[0][1:])
                                             for a, b in rs)))
    f = [n for n in ('fpc-w32', 'fpc-w64', 'fpc-lx64') if n in present]
    if f:
        out.append('fpc ' + ','.join(n[4:] for n in f))
    return '; '.join(out)


# ------------------------------------------------------------------ the merged file


def render(unit, units, groups):
    universe = set(units)
    lines = ['unit %s;' % unit, '{ the union of %d spaces; a { } comment names the spaces of a declaration that '
             'is not in all of them }' % len(universe), 'interface']

    def emit(g, ind, owner_spaces):
        for t, sset, d in g.variants:
            w = where(sset, owner_spaces)
            lines.append('%s%s%s' % (ind, t if g.key == ('VARIANT',) else show(d), ('  { %s }' % w) if w else ''))

    for g in groups:
        emit(g, '  ', universe)
        if g.members:
            os_ = g.spaces()
            for mk in g.order:
                emit(g.members[mk], '      ', os_)
    lines.append('end.')
    return '\n'.join(lines) + '\n'


def stats(unit, units, groups):
    universe = set(units)
    n = len(groups)
    partial = sum(1 for g in groups if g.spaces() != universe)
    multi = sum(1 for g in groups if len(g.variants) > 1)
    mem = sum(len(g.members) for g in groups if g.members)
    mpartial = sum(1 for g in groups if g.members for m in g.members.values() if m.spaces() != g.spaces())
    return '%-10s %2d spaces  %5d decls (%4d not everywhere, %3d with variants)  %5d members (%4d not everywhere)' % (
        unit, len(universe), n, partial, multi, mem, mpartial)


def main(names):
    d = os.path.join(spaces.HERE, 'api', 'merged')
    os.makedirs(d, exist_ok=True)
    bad = 0
    for unit in names or snapshot.TARGETS:
        units, groups = merge(unit)
        with open(os.path.join(d, unit + '.api'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(render(unit, units, groups))
        wrong = check_guards(units, groups)
        bad += len(wrong)
        print(stats(unit, units, groups), ' guards: %s' % ('exact' if not wrong else '%d wrong' % len(wrong)),
              flush=True)
        for t, sn, c in wrong[:5]:
            print('    %s  in %s  {$IF %s}' % (t[:100], sn, c))
    return bad


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1:]) else 0)
