"""Write the API snapshot of every space: the target units and, for their types, the units they use.

    python snapshot.py [space ...]      # all spaces when none named

Writes api/<space>/<Unit>.api (a unit's interface as the reader understood it, normalized) and prints, per
space, the units read and the declarations the reader could not read (errors) or had to guess at (notes).
api/<space>/first.txt names, for each declaration kept of a unit that is no target, the first target in TARGETS
order that needs it (emit.py: a library takes none that only a late library after it needs).
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pasread  # noqa: E402
import spaces  # noqa: E402

TARGETS = ['System', 'Types', 'SysUtils', 'Classes', 'Math', 'StrUtils', 'DateUtils', 'Graphics', 'Controls',
           'StdCtrls', 'ExtCtrls', 'Buttons', 'Forms', 'Menus', 'Grids', 'DB', 'ComObj',
           # SynEdit: its core, alike in name in its three lines (spaces.synedit_dirs)
           'SynEdit', 'SynEditTypes', 'SynEditKeyCmds', 'SynEditMiscClasses', 'SynEditHighlighter', 'SynEditTextBuffer',
           # Lazarus' only: its gutter and marks have units of their own
           'SynGutterBase', 'SynGutter', 'SynEditMarks',
           # the classic line's own TUnicodeStrings, its Lines in Delphi 7 (its types only: emit.py)
           'SynUnicode',
           # what the hand-written uPSI_ plugins had: Free Pascal's IniFiles is fcl-base's, its Registry fcl-registry's
           'IniFiles', 'Registry',
           # Delphi's Mask and MaskUtils, the LCL's MaskEdit
           'Mask', 'MaskUtils', 'MaskEdit',
           # Delphi's and the LCL's Dialogs
           'Dialogs']
# Free Pascal's Graphics, Controls ... Grids are the LCL's (spaces.LAZARUS)
# what a library takes of a unit that is no target (emit.EXTRA_CONSTS): the root keys of Delphi's Windows, which the
# hand-written uPSI_Registry registered (Free Pascal's registry declares its own)
KEEP = {'HKEY_CLASSES_ROOT', 'HKEY_CURRENT_USER', 'HKEY_LOCAL_MACHINE', 'HKEY_USERS', 'HKEY_PERFORMANCE_DATA',
        'HKEY_CURRENT_CONFIG', 'HKEY_DYN_DATA'}


def targets(sp):
    out = []
    for t in TARGETS:
        if sp.plat == 'lx64' and t == 'ComObj':
            continue
        out.append(t)
    return out


def closure(sp, names):
    """read names and every unit their interfaces use that the space has sources of"""
    seen = {}
    todo = list(names)
    while todo:
        n = todo.pop(0)
        key = spaces.short(n).lower()
        if key in seen:
            continue
        path = sp.find_unit(n)
        if path is None:
            seen[key] = None
            continue
        u = pasread.read_file(path, sp)
        u.path = path
        seen[key] = u
        todo += u.uses
    return {k: v for k, v in seen.items() if v is not None}


NAME_RE = re.compile(r"'(?:[^']|'')*'|[A-Za-z_&][\w]*")
SKIP_VIS = {'private', 'strict private'}


def refs(node, out):
    """the names a declaration's public face refers to (types, constants, enum members), upper case"""
    if isinstance(node, str):
        for m in NAME_RE.finditer(node):
            w = m.group(0)
            if w[0] != "'" and w.lower() not in pasread._KEYWORDS:
                out.add(w.upper().lstrip('&'))
        return
    if isinstance(node, (list, tuple)):
        for x in node:
            refs(x, out)
        return
    if not isinstance(node, pasread.Node):
        return
    # a private field is part of its record's layout: its type is kept, a private method is not
    if node.get('vis') in SKIP_VIS and node.kind != 'field':
        return
    for k, v in node.__dict__.items():
        if k in ('name', 'line', 'kind', 'vis', 'rkind', 'hints', 'dirs', 'errors', 'log', 'read', 'write', 'stored'):
            continue
        refs(v, out)


def prune(units, keep, order=()):
    """the declarations of the units outside keep that those in keep need, transitively; order, the targets' keys in
    TARGETS order, attributes each kept declaration to the first of them that needs it: units[...].first"""
    # a name keeps every unit's declaration of it: Unix' TMode = UnixType.TMode needs UnixType's own
    index = {}
    for key, u in units.items():
        if key in keep:
            continue
        for d in u.decls:
            if d.name:
                index.setdefault(d.name.upper(), []).append(d)
            if d.kind == 'enum':
                for n, _ in d.items:
                    index.setdefault(n.upper(), []).append(d)
    todo = set(KEEP)
    kept = {}                    # id(declaration) -> the first target that needs it
    for key in list(order) + sorted(keep - set(order)):
        if key in units:
            refs(units[key].decls, todo)
        while todo:
            n = todo.pop()
            for d in index.get(n, []):
                if id(d) not in kept:
                    kept[id(d)] = key
                    refs(d, todo)
    for key, u in units.items():
        if key not in keep:
            u.decls = [d for d in u.decls if id(d) in kept]
            u.pruned = True
            u.first = [(d.name, kept[id(d)]) for d in u.decls if d.name]
    return {k: u for k, u in units.items() if k in keep or u.decls}


def write(sp, units):
    d = os.path.join(spaces.HERE, 'api', sp.name)
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f.endswith('.api'):
            os.remove(os.path.join(d, f))
    for key, u in sorted(units.items()):
        lcl = os.path.normcase(u.path).startswith(os.path.normcase(os.path.normpath(spaces.LAZARUS)))
        src = ('lazarus/' + os.path.relpath(u.path, spaces.LAZARUS) if lcl else
               os.path.relpath(u.path, spaces.FPC_SRC if sp.family == 'fpc' else os.path.join(spaces.DELPHI, sp.ver)))
        note = '%s %s%s' % (sp.name, src.replace('\\', '/'),
                            '; only what the imported units use' if u.get('pruned') else '')
        text = pasread.render_unit(u, note)
        with open(os.path.join(d, spaces.short(u.name) + '.api'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    with open(os.path.join(d, 'first.txt'), 'w', encoding='utf-8', newline='\n') as f:
        for key, u in sorted(units.items()):
            for n, t in u.get('first') or []:
                f.write('%s\t%s\t%s\n' % (spaces.short(u.name), n, t))


def main(names):
    total = 0
    for s in names:
        sp = spaces.BY_NAME[s]
        units = closure(sp, targets(sp))
        errs = [(u.name, e) for u in units.values() for e in u.errors]
        notes = [(u.name, e) for u in units.values() for e in u.log if not e[2].startswith('Declared(')]
        units = prune(units, {t.lower() for t in targets(sp)}, [t.lower() for t in targets(sp)])
        write(sp, units)
        total += len(errs)
        print('%-12s %3d units, %4d errors, %3d notes' % (sp, len(units), len(errs), len(notes)), flush=True)
        for un, (f, line, msg) in errs[:12]:
            print('   E %s:%d %s' % (os.path.basename(f), line, msg))
        for un, (f, line, msg) in notes[:6]:
            print('   n %s:%d %s' % (os.path.basename(f), line, msg))
    return total


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1:] or [x.name for x in spaces.SPACES]) else 0)
