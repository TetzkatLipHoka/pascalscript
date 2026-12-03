"""Check a space's snapshots against its compiler: what the snapshot says must be exactly what the compiler sees.

For each target unit a program is generated from the snapshot (read back, so the round trip is checked too):
  - every routine bound to a typed procedural constant: only an exact signature compiles, an overload's too;
  - every method bound to a method pointer of its exact type, a static one to a procedural constant;
  - every enum member's ordinal and every simple constant's value asserted at compile time;
  - every record field's type through a typed pointer ({$T+}), every property read, and written where it has
    a write, through a variable of its type; every type named once.
The program is compiled; a check the compiler refuses is reported with its declaration and dropped, and the
rest compiled again until it builds.

    python probe.py [space ...] [-u Unit,Unit]
"""
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(errors='replace')
import pasread  # noqa: E402
import snapshot  # noqa: E402
import spaces  # noqa: E402

PUBLIC = (None, 'public', 'published', 'default', 'automated')
NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win;Vcl.Shell'


def load(sp, unit):
    p = os.path.join(spaces.HERE, 'api', sp.name, unit + '.api')
    return pasread.read_text(open(p, encoding='utf-8').read(), None, p, snapshot=True, name=unit)


def proc_type(r, ofobject=False):
    s = r.rkind if r.rkind in ('function', 'procedure') else 'function'
    ps = []
    for p in r.params:
        ty = p.type if isinstance(p.type, str) or p.type is None else pasread.render_type_inline(p.type)
        ps.append((p.mode + ' ' if p.mode else '') + p.name + (': ' + ty if ty else ''))
    if ps:
        s += '(' + '; '.join(ps) + ')'
    if r.result is not None:
        s += ': ' + (r.result if isinstance(r.result, str) else pasread.render_type_inline(r.result))
    if ofobject:
        s += ' of object'
    for d in r.dirs:
        if d in pasread.CALLCONV or d == 'varargs':
            s += '; ' + d
    return s


class Probe:
    def __init__(self, sp, u):
        self.sp, self.u = sp, u
        self.q = u.name                  # qualifier for the unit's own names
        self.checks = []                 # (what, [lines of the type section], [lines of the code section])
        self.n = 0
        self.system = u.name.lower() == 'system'
        self.kinds = {d.name.upper(): d.kind for d in u.decls if d.name}
        self.hidden = []                 # names a program cannot reach: System's _X, a non-public nested type

    def unusable(self, *texts):
        for t in texts:
            if not isinstance(t, str):
                continue
            if self.system and re.search(r'(?<![\w.])_\w', t):
                return True
            if any(re.search(r'(?<![\w.])%s\b' % re.escape(h), t) for h in self.hidden):
                return True
        return False

    def add(self, what, decl=None, code=None):
        self.n += 1
        self.checks.append((what, decl or [], code or []))
        return self.n

    def build(self):
        u = self.u
        overload_idx = {}
        for d in u.decls:
            if d.get('generic') or (self.system and (d.name or '').startswith('_')):
                continue
            k = d.kind
            if k == 'routine' and d.rkind in ('function', 'procedure'):
                if self.unusable(proc_type(d)) or self.no_address(d) or \
                        (self.system and self.sp.family == 'fpc'):
                    continue
                i = self.n + 1
                self.add('%s %s' % (d.rkind, pasread.render_routine(d)),
                         ['  __T%d = %s;' % (i, proc_type(d)), '  __C%d = record end;' % i],
                         ['const __P%d: __T%d = %s.%s;' % (i, i, self.q, d.name)])
            elif k == 'const':
                self.const(d)
            elif k == 'enum':
                self.enum(d)
            elif k in ('record', 'object', 'class', 'helper', 'interface'):
                self.struct(d)
            if k == 'helper' and self.sp.family == 'fpc':
                continue
            if k not in ('routine', 'const', 'var', 'forward', 'property') and d.name and not d.get('generic'):
                i = self.n + 1
                self.add('type %s' % d.name, ['  __N%d = %s.%s;' % (i, self.q, d.name)])
        del overload_idx

    @staticmethod
    def no_address(r):
        """an intrinsic, or a [ref] parameter a procedural type does not carry: no typed constant binds it"""
        return any(x in r.dirs for x in ('internproc', 'internconst', 'compilerproc')) or \
            any(p.get('attr') for p in r.params)

    def const(self, d):
        if d.get('resource'):
            return
        if d.type is not None:
            if isinstance(d.type, str) and not re.search(r'[\[(]|array|record|set of', d.type, re.I):
                i = self.n + 1
                self.add('const %s: %s' % (d.name, d.type), code=[
                    'procedure __Q%d; var P: ^%s; begin P := @%s.%s; end;' % (i, d.type, self.q, d.name)])
            return
        v = d.value.strip()
        # an ordinal, a real or a string literal: asserted equal at compile time
        if re.fullmatch(r"-?\$?[0-9A-Fa-f]+|-?\d+(\.\d+)?([eE][+-]?\d+)?|'(?:[^']|'')*'|#\$?[0-9A-Fa-f]+", v) and \
                not re.fullmatch(r'-?\d+\.\d+([eE][+-]?\d+)?', v) or v.lower() in ('true', 'false'):
            i = self.n + 1
            self.add('const %s = %s' % (d.name, v), ['  __A%d = array[0..Ord(%s.%s = %s) - 1] of Byte;' %
                                                      (i, self.q, d.name, v)])

    def enum(self, d):
        o = -1
        for n, v in d.items:
            if v is None:
                o += 1
                val = str(o)
            else:
                val = v
                c = pasread.const_value(v, {})
                o = c if isinstance(c, int) else o
                if not isinstance(c, int):
                    continue
            name = (d.name + '.' + n) if d.scoped else n
            i = self.n + 1
            self.add('enum %s.%s = %s' % (d.name, n, val),
                     ['  __A%d = array[0..Ord(Ord(%s.%s) = %s) - 1] of Byte;' % (i, self.q, name, val)])

    def struct(self, d):
        tn = '%s.%s' % (self.q, d.name)
        isrec = d.kind in ('record', 'object') or (d.kind == 'helper' and d.get('fields') is not None)
        if d.kind == 'helper':
            return
        # a nested type is named through its owner outside of it
        nested = {m.name for m in d.members if m.kind not in ('routine', 'property', 'field', 'const') and m.name}
        if nested:
            pat = re.compile(r'(?<![\w.])(%s)\b' % '|'.join(re.escape(x) for x in nested))

            def q(text):
                return pat.sub(lambda mo: d.name + '.' + mo.group(1), text) if isinstance(text, str) else text
            d = self._requalify(d, q)
        self.hidden = [d.name + '.' + m.name for m in d.members
                       if m.kind not in ('routine', 'property', 'field', 'const') and m.name and
                       m.get('vis') not in PUBLIC]
        for f in d.get('fields') or []:
            # an inline type (procedure, ^T, array) has no name a typed pointer could be declared with
            if f.get('vis') not in PUBLIC or not isinstance(f.type, str) or \
                    re.search(r'[\[(^]|\b(array|procedure|function|set)\b', f.type, re.I) or self.system or \
                    self.kinds.get(f.type.split('.')[-1].upper()) == 'proc':
                continue
            i = self.n + 1
            self.add('field %s.%s: %s' % (d.name, f.name, f.type), code=[
                'procedure __F%d(var R: %s); var P: ^%s; begin P := @R.%s; end;' % (i, tn, f.type, f.name)])
        for m in d.members:
            if m.get('vis') not in PUBLIC:
                continue
            if self.unusable(m.get('type'), proc_type(m) if m.kind == 'routine' else None):
                continue
            if m.kind == 'routine' and m.rkind in ('function', 'procedure') and not m.get('generic'):
                i = self.n + 1
                static = 'static' in m.dirs
                if isrec and not static:
                    continue                  # no method pointer to a record's method
                if (m.cls or static) and 'overload' in m.dirs and self.sp.ver in ('7', '2009'):
                    continue                  # D7 and 2009 pick no overloaded class method in an assignment
                if static:
                    self.add('%s.%s' % (d.name, pasread.render_routine(m)),
                             ['  __T%d = %s;' % (i, proc_type(m))],
                             ['procedure __M%d; var P: __T%d; begin P := %s.%s; end;' % (i, i, tn, m.name)])
                elif m.cls:
                    self.add('%s.%s' % (d.name, pasread.render_routine(m)),
                             ['  __T%d = %s;' % (i, proc_type(m, True))],
                             ['procedure __M%d; var P: __T%d; begin P := %s.%s; end;' % (i, i, tn, m.name)])
                elif d.kind == 'interface':
                    continue
                else:
                    self.add('%s.%s' % (d.name, pasread.render_routine(m)),
                             ['  __T%d = %s;' % (i, proc_type(m, True))],
                             ['procedure __M%d(O: %s); var P: __T%d; begin P := O.%s; end;' % (i, tn, i, m.name)])
            elif m.kind == 'property' and m.type is not None and m.get('read') and not m.params and not m.cls \
                    and d.kind != 'interface':
                i = self.n + 1
                body = 'V := O.%s;' % m.name
                if m.get('write'):
                    body += ' O.%s := V;' % m.name
                self.add('property %s.%s: %s' % (d.name, m.name, m.type), code=[
                    'procedure __R%d(%sO: %s); var V: %s; begin %s end;' % (i, 'var ' if isrec else '', tn, m.type,
                                                                          body)])

    @staticmethod
    def _requalify(d, q):
        """a copy of struct d whose members' types name its nested types through it"""
        import copy
        d = copy.copy(d)
        ms = []
        for m in d.members:
            m = copy.copy(m)
            if m.kind == 'property' and m.type:
                m.type = q(m.type)
            if m.kind == 'routine':
                m.params = [copy.copy(p) for p in m.params]
                for p in m.params:
                    p.type = q(p.type)
                m.result = q(m.result)
            ms.append(m)
        d.members = ms
        fs = []
        for f in d.get('fields') or []:
            f = copy.copy(f)
            f.type = q(f.type)
            fs.append(f)
        if d.get('fields') is not None:
            d.fields = fs
        return d

    def source(self, skip):
        u = self.u
        lines = ['program probe;', '{$APPTYPE CONSOLE}', '{$T+}']
        if self.sp.family == 'fpc':
            lines = ['program probe;', '{$mode delphi}', '{$T+}']
        uses = [x for x in u.uses] + [u.name]
        if self.sp.family == 'fpc' and u.name.lower() == 'system':
            uses = []
        if u.name.lower() == 'system':
            uses = [x for x in uses if x.lower() != 'system']
        if uses:
            lines.append('uses ' + ', '.join(uses) + ';')
        marks = {}
        tdecl = []
        code = []
        for n, (what, decl, cd) in enumerate(self.checks, 1):
            if n in skip:
                continue
            for x in decl:
                marks[len(lines) + 1 + len(tdecl) + 1] = n
                tdecl.append(x)
            for x in cd:
                code.append((n, x))
        if tdecl:
            lines.append('type')
            lines += tdecl
        for n, x in code:
            marks[len(lines) + 1] = n
            lines.append(x)
        lines += ['begin', 'end.']
        return '\n'.join(lines) + '\n', marks


ERR_RE = re.compile(r'probe\.dpr\((\d+)(?:,\d+)?\)\s+(?:Error|Fehler|Fatal)\s*:\s*(.*)', re.I)


def compile_(sp, d, src):
    open(os.path.join(d, 'probe.dpr'), 'w', encoding='utf-8').write(src)
    if sp.family == 'delphi':
        dc = 'dcc32' if sp.plat == 'w32' else 'dcc64'
        if sp.ver in ('7', '2009'):
            lib = '%s/%s/lib' % (spaces.DELPHI, sp.ver)
            cmd = ['%s/%s/bin/dcc32.exe' % (spaces.DELPHI, sp.ver), '-Q', '-U' + lib, '-I' + lib, '-R' + lib,
                   'probe.dpr']
        else:
            lib = '%s/%s/lib/%s/release' % (spaces.DELPHI, sp.ver, 'win32' if dc == 'dcc32' else 'win64')
            cmd = ['%s/%s/bin/%s.exe' % (spaces.DELPHI, sp.ver, dc), '-Q', NS, '-U' + lib, '-I' + lib, '-R' + lib,
                   'probe.dpr']
        p = subprocess.run(cmd, cwd=d, capture_output=True, timeout=600)
        out = (p.stdout + p.stderr).decode('latin-1')
    elif sp.plat == 'lx64':
        wd = '/mnt/' + d[0].lower() + d[2:].replace('\\', '/')
        p = subprocess.run(['wsl', '-e', 'bash', '-lc', "cd '%s' && ~/fpc/bin/fpc -Se200 -n -Fu\"$HOME/fpc/lib/fpc/"
                            "3.2.2/units/x86_64-linux/*\" probe.dpr" % wd], cwd=d, capture_output=True, timeout=600)
        out = (p.stdout + p.stderr).decode('latin-1')
    else:
        extra = ['-Twin64', '-Px86_64'] if sp.plat == 'w64' else []
        p = subprocess.run([spaces.FPC_BIN, '-Se200'] + extra + ['probe.dpr'], cwd=d, capture_output=True, timeout=600)
        out = (p.stdout + p.stderr).decode('latin-1')
    errs = []
    for line in out.splitlines():
        m = ERR_RE.search(line)
        if m and not re.search(r'There were \d+ errors compiling', line):
            errs.append((int(m.group(1)), m.group(2).strip()))
    return p.returncode, errs, out


def run(sp, unit, verbose=True):
    u = load(sp, unit)
    pr = Probe(sp, u)
    pr.build()
    d = tempfile.mkdtemp(prefix='probe_%s_%s_' % (sp.name.replace('.', '_'), unit))
    skip = {}
    for rnd in range(40):
        src, marks = pr.source(skip)
        rc, errs, out = compile_(sp, d, src)
        if rc == 0 and not errs:
            break
        hit = False
        for line, msg in errs:
            n = marks.get(line)
            if n is None:
                # an error outside any check: try the nearest check above it
                cands = [ln for ln in marks if ln <= line]
                n = marks[max(cands)] if cands else None
            if n is not None and n not in skip:
                skip[n] = msg
                hit = True
        if not hit:
            print('   %s %s: build fails outside the checks:\n%s' % (sp, unit, out[-1500:]))
            return None
    if verbose:
        print('%-12s %-10s %5d checks, %3d refused' % (sp, unit, len(pr.checks), len(skip)), flush=True)
        for n, msg in sorted(skip.items()):
            print('      %s  <- %s' % (pr.checks[n - 1][0][:150], msg[:120]))
    return pr, skip


def main(argv):
    units = None
    names = []
    i = 0
    while i < len(argv):
        if argv[i] == '-u':
            units = argv[i + 1].split(',')
            i += 2
            continue
        names.append(argv[i])
        i += 1
    bad = 0
    for s in names or [x.name for x in spaces.SPACES]:
        sp = spaces.BY_NAME[s]
        for t in units or snapshot.targets(sp):
            r = run(sp, t)
            bad += 1 if r is None else len(r[1])
    return bad


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1:]) else 0)
