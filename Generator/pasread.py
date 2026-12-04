"""pasread - read the interface section of a Delphi or FPC unit into a model of its declarations.

The lexer evaluates conditional compilation as the space's compiler does (predef.py measured its symbols),
follows {$I} includes and keeps the switches that shape a declaration (alignment, enum size, scoped enums,
long strings). The parser reads every public declaration completely: constants with their values, types with
their structure, routines with each parameter's mode, type and default, classes, records and interfaces with
their members by visibility, properties with index, access and default.

    import pasread, spaces
    u = pasread.read_unit('SysUtils', spaces.BY_NAME['d13.2-w32'])
    print(pasread.render_unit(u))

A rendered unit (a snapshot) is itself read back by read_text(..., snapshot=True).
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spaces as _spaces  # noqa: E402

# ------------------------------------------------------------------ tokens


class Tok:
    __slots__ = ('k', 'v', 'line', 'file', 'st')

    def __init__(self, k, v, line, file, st):
        self.k = k        # id num str sym eof
        self.v = v        # text as written (an id without its &)
        self.line = line
        self.file = file
        self.st = st      # the switches in force: a State

    @property
    def low(self):
        return self.v.lower() if self.k == 'id' else self.v

    def __repr__(self):
        return '%s:%r@%d' % (self.k, self.v, self.line)


class State:
    """switches a declaration takes along; a new object each time one changes"""
    __slots__ = ('align', 'minenum', 'scoped', 'longstr', 'mode')

    def __init__(self, align=8, minenum=1, scoped=False, longstr=True, mode='delphi'):
        self.align, self.minenum, self.scoped, self.longstr, self.mode = align, minenum, scoped, longstr, mode

    def but(self, **kw):
        s = State(self.align, self.minenum, self.scoped, self.longstr, self.mode)
        for k, v in kw.items():
            setattr(s, k, v)
        return s


class ReadError(Exception):
    pass


SYMS3 = ('(*)',)
SYMS2 = (':=', '<>', '<=', '>=', '..', '(.', '.)', '**', '<<', '>>', '><', '+=', '-=', '*=', '/=')


def read_source(path):
    raw = open(path, 'rb').read()
    for enc in ('utf-8-sig', 'cp1252'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode('latin-1')


class Lexer:
    """tokens of the active text of a unit; directives evaluated on the way"""

    def __init__(self, path, space, text=None, snapshot=False):
        self.space = space
        self.snapshot = snapshot
        self.log = []                      # (file, line, message): every guess the lexer had to make
        if space is not None and not snapshot:
            self.defs, self.sysdecl, self.sizes, self.opts = space.predefined()
            self.defs = set(self.defs)
            self.opts = dict(self.opts)
            fpc = space.family == 'fpc'
        else:
            self.defs, self.sysdecl, self.sizes, self.opts = set(), set(), {}, {}
            fpc = False
        self.fpc = fpc
        self.state = State(mode='fpc' if fpc else 'delphi', longstr=not fpc)
        if fpc:
            self.defs.add('FPC_FPC')
        self.macros = {}                   # FPC: upper-case name -> replacement text ({$define X:=Y})
        self.consts = {}                   # upper-case name -> value, filled by the parser
        self.declared = set()              # upper-case names, filled by the parser
        self.stack = []                    # conditional stack: [parent_active, taken, active]
        self.srcs = []                     # include stack: [text, pos, line, file]
        self.push(path, text)

    # --- sources
    def push(self, path, text=None):
        if text is None:
            text = read_source(path)
        self.srcs.append([text, 0, 1, path])

    def active(self):
        return not self.stack or self.stack[-1][2]

    def note(self, line, msg):
        self.log.append((self.srcs[-1][3] if self.srcs else '?', line, msg))

    # --- the scanner
    def tokens(self):
        while self.srcs:
            src = self.srcs[-1]
            text, i, line, path = src
            n = len(text)
            out = None
            while i < n:
                c = text[i]
                if c == '\n':
                    line += 1
                    i += 1
                    continue
                if c in ' \t\r\f\x1a':
                    i += 1
                    continue
                # comments and directives
                if c == '{' or (c == '(' and i + 1 < n and text[i + 1] == '*'):
                    if c == '{':
                        j, body = self._brace(text, i)
                    else:
                        j = text.find('*)', i + 2)
                        j = n if j < 0 else j + 2
                        body = text[i + 2:j - 2]
                    line += text.count('\n', i, j)
                    i = j
                    if body.startswith('$'):
                        src[1], src[2] = i, line
                        self._directive(body[1:], line)
                        if self.srcs[-1] is not src:     # an include was pushed
                            break
                    continue
                if c == '/' and i + 1 < n and text[i + 1] == '/':
                    j = text.find('\n', i)
                    i = n if j < 0 else j
                    continue
                if not self.active():
                    # skipped text: only strings matter, so that a quote's brace is no comment
                    if c == "'":
                        j = text.find("'", i + 1)
                        i = n if j < 0 else j + 1
                    else:
                        i += 1
                    continue
                # strings: 'a'#13'b' is one token
                if c == "'" or (c == '#' and i + 1 < n and (text[i + 1].isdigit() or text[i + 1] == '$')):
                    j = i
                    parts = []
                    while j < n and (text[j] == "'" or text[j] == '#'):
                        if text[j] == "'":
                            k = j + 1
                            while True:
                                e = text.find("'", k)
                                if e < 0:
                                    e = n
                                    break
                                if e + 1 < n and text[e + 1] == "'":
                                    k = e + 2
                                    continue
                                break
                            parts.append(text[j:e + 1])
                            j = e + 1
                        else:
                            m = re.match(r'#(\$[0-9A-Fa-f]+|\d+)', text[j:])
                            if not m:
                                break
                            parts.append(m.group(0))
                            j += len(m.group(0))
                    out = Tok('str', ''.join(parts), line, path, self.state)
                    i = j
                    break
                if c.isalpha() or c == '_' or (c == '&' and i + 1 < n and (text[i + 1].isalpha() or text[i + 1] == '_')):
                    j = i + 1
                    while j < n and (text[j].isalnum() or text[j] == '_'):
                        j += 1
                    # &var keeps its &: an escaped keyword is a name, here and in what is written from it
                    out = Tok('id', text[i:j], line, path, self.state)
                    i = j
                    break
                if c.isdigit() or (c == '$' and i + 1 < n and text[i + 1] in '0123456789abcdefABCDEF') or \
                        (c == '%' and i + 1 < n and text[i + 1] in '01') or \
                        (c == '&' and i + 1 < n and text[i + 1].isdigit()):
                    m = re.match(r'\$[0-9A-Fa-f]+|%[01]+|&[0-7]+|\d+(\.\d+(?![.])([eE][+-]?\d+)?|[eE][+-]?\d+)?',
                                 text[i:])
                    out = Tok('num', m.group(0), line, path, self.state)
                    i += len(m.group(0))
                    break
                two = text[i:i + 2]
                if two in SYMS2:
                    v = {'(.': '[', '.)': ']'}.get(two, two)
                    out = Tok('sym', v, line, path, self.state)
                    i += 2
                    break
                out = Tok('sym', c, line, path, self.state)
                i += 1
                break
            if out is not None:
                src[1], src[2] = i, line
                if out.k == 'id' and self.macros and out.v.upper() in self.macros:
                    for x in self._expand(out, 0):
                        yield x
                    continue
                yield out
                continue
            if self.srcs and self.srcs[-1] is src and i >= n:
                if len(self.srcs) == 1 and self.stack:
                    self.note(line, 'unterminated conditional')
                self.srcs.pop()
        while True:
            yield Tok('eof', '', 0, '', self.state)

    def _expand(self, tok, depth):
        """an FPC macro's replacement, its own macros expanded too"""
        if depth > 16:
            self.note(tok.line, 'macro %s nests too deep' % tok.v)
            yield tok
            return
        sub = Lexer(tok.file, None, text=self.macros[tok.v.upper()], snapshot=True)
        for x in sub.tokens():
            if x.k == 'eof':
                return
            x.line, x.file, x.st = tok.line, tok.file, self.state
            if x.k == 'id' and x.v.upper() in self.macros:
                for y in self._expand(x, depth + 1):
                    yield y
            else:
                yield x

    def _brace(self, text, i):
        """end of the {...} at i, and its body; FPC's own modes nest braces"""
        n = len(text)
        # a directive nests too: {$define helper_declarations := ... {$ifopt r+} ... {$endif} }
        nest = self.fpc and self.state.mode in ('fpc', 'objfpc')
        if not nest:
            j = text.find('}', i + 1)
            j = n if j < 0 else j + 1
            return j, text[i + 1:j - 1]
        d = 0
        j = i
        while j < n:
            if text[j] == '{':
                d += 1
            elif text[j] == '}':
                d -= 1
                if d == 0:
                    break
            j += 1
        return j + 1, text[i + 1:j]

    # --- directives
    def _directive(self, body, line):
        if re.match(r'[A-Za-z][+-]', body):              # {$R+} {$I-,Q-,H-}
            if not self.active():
                return
            for part in body.split(','):
                part = part.strip()
                if re.match(r'[A-Za-z][+-]', part):
                    self.opts[part[0].upper()] = part[1] == '+'
                    if part[0].upper() == 'H':
                        self.state = self.state.but(longstr=part[1] == '+')
            return
        m = re.match(r'([A-Za-z_]\w*)\s*(.*)', body, re.S)
        if not m:
            return
        name, arg = m.group(1).upper(), m.group(2).strip()
        if name in ('IFDEF', 'IFNDEF', 'IF', 'IFOPT'):
            parent = self.active()
            c = False
            if parent:
                if name == 'IFDEF':
                    c = self._word(arg) in self.defs
                elif name == 'IFNDEF':
                    c = self._word(arg) not in self.defs
                elif name == 'IFOPT':
                    mo = re.match(r'([A-Za-z])([+-])', arg)
                    c = bool(mo) and self.opts.get(mo.group(1).upper(), False) == (mo.group(2) == '+')
                else:
                    c = self.eval(arg, line)
            self.stack.append([parent, c, c and parent])
            return
        if name == 'ELSEIF':
            if self.stack:
                p, taken, _ = self.stack[-1]
                c = p and not taken and self.eval(arg, line)
                self.stack[-1] = [p, taken or c, c]
            return
        if name == 'ELSE':
            if self.stack:
                p, taken, _ = self.stack[-1]
                self.stack[-1] = [p, True, p and not taken]
            return
        if name in ('ENDIF', 'IFEND'):
            if self.stack:
                self.stack.pop()
            return
        if not self.active():
            return
        if name == 'DEFINE':
            w = self._word(arg)
            if ':=' in arg:
                self.macros[w] = arg.split(':=', 1)[1].strip()
            self.defs.add(w)
        elif name == 'UNDEF':
            w = self._word(arg)
            self.defs.discard(w)
            self.macros.pop(w, None)
        elif name in ('I', 'INCLUDE'):
            fn = arg.strip().strip("'")
            if fn.startswith('%'):
                return
            src = self.srcs[-1]
            p = self.space.find_include(fn, os.path.dirname(src[3])) if self.space else None
            if p is None:
                self.note(line, 'include %s not found' % fn)
                return
            self.push(p)
        elif name == 'MODE' and self.fpc:
            mode = self._word(arg).lower()
            for d in list(self.defs):
                if d.startswith('FPC_') and d[4:].lower() in ('fpc', 'delphi', 'objfpc', 'tp', 'macpas', 'iso',
                                                              'delphiunicode', 'extendedpascal', 'gpc'):
                    self.defs.discard(d)
            self.defs.add('FPC_' + mode.upper())
            self.state = self.state.but(mode=mode, longstr=self.state.longstr or mode in ('delphi', 'delphiunicode'))
        elif name in ('H+', 'H-') or name == 'LONGSTRINGS':
            on = name == 'H+' or (name == 'LONGSTRINGS' and arg.upper().startswith('ON'))
            self.opts['H'] = on
            self.state = self.state.but(longstr=on)
        elif name == 'SCOPEDENUMS':
            self.state = self.state.but(scoped=arg.upper().startswith('ON'))
        elif name in ('MINENUMSIZE', 'Z1', 'Z2', 'Z4', 'Z+', 'Z-') or re.match(r'Z\d', name):
            v = arg if name == 'MINENUMSIZE' else name[1:]
            v = {'+': '4', '-': '1'}.get(v, v)
            try:
                self.state = self.state.but(minenum=int(v))
            except ValueError:
                pass
        elif name in ('ALIGN', 'A', 'A+', 'A-', 'A1', 'A2', 'A4', 'A8', 'A16') or re.match(r'A\d+$', name):
            v = arg.upper() if name in ('ALIGN', 'A') else name[1:]
            v = {'+': 8, 'ON': 8, '-': 1, 'OFF': 1}.get(v, v)
            try:
                self.state = self.state.but(align=int(v))
            except ValueError:
                self.note(line, 'alignment %s not understood' % body)
        elif len(name) == 2 and name[1] in '+-':
            self.opts[name[0]] = name[1] == '+'
        if ',' in body and re.match(r'[A-Za-z][+-],', body):
            for part in body.split(','):
                part = part.strip()
                if re.match(r'[A-Za-z][+-]$', part):
                    self.opts[part[0].upper()] = part[1] == '+'

    @staticmethod
    def _word(arg):
        m = re.match(r'[A-Za-z_][\w]*', arg)
        return m.group(0).upper() if m else ''

    # --- {$IF} expressions
    def eval(self, expr, line):
        try:
            v = _Expr(self, expr, line).run()
        except Exception as e:     # noqa: BLE001 - a guess is logged, never silent
            self.note(line, 'cannot evaluate {$IF %s}: %s; taken as False' % (expr, e))
            return False
        return bool(v)


class _Unknown:
    def __repr__(self):
        return 'UNKNOWN'


UNKNOWN = _Unknown()


class _Expr:
    TOK = re.compile(r"\s*(?:(\$[0-9A-Fa-f]+|\d+\.\d+(?:[eE][+-]?\d+)?|\d+)|([A-Za-z_][\w.]*)|('(?:[^']|'')*')|"
                     r"(<>|<=|>=|[-+*/=<>()]))")

    def __init__(self, lx, text, line):
        self.lx = lx
        self.line = line
        self.t = []
        pos = 0
        text = text.strip()
        while pos < len(text):
            m = self.TOK.match(text, pos)
            if not m or m.end() == pos:
                if text[pos:].strip() == '':
                    break
                raise ValueError('bad token at %r' % text[pos:])
            pos = m.end()
            if m.group(1):
                g = m.group(1)
                self.t.append(('n', int(g[1:], 16) if g[0] == '$' else (float(g) if '.' in g else int(g))))
            elif m.group(2):
                self.t.append(('i', m.group(2)))
            elif m.group(3):
                self.t.append(('s', m.group(3)[1:-1].replace("''", "'")))
            else:
                self.t.append(('o', m.group(4)))
        self.p = 0

    def peek(self):
        return self.t[self.p] if self.p < len(self.t) else ('e', None)

    def take(self):
        x = self.peek()
        self.p += 1
        return x

    def run(self):
        self.unknown = None
        v = self.or_()
        while self.p < len(self.t) and self.t[self.p] == ('o', ')'):
            self.lx.note(self.line, 'a ) too many in {$IF}, ignored as the compiler does')
            self.p += 1
        if self.p != len(self.t):
            raise ValueError('trailing %r' % (self.t[self.p:],))
        if v is UNKNOWN:
            raise ValueError('unknown name %s' % self.unknown)
        return v

    def kw(self, w):
        k, v = self.peek()
        return k == 'i' and v.lower() == w

    # Pascal's precedence: not and the signs first, then * / div mod and shl shr, then + - or xor, then the
    # comparisons: CompilerVersion >= 20 and CompilerVersion < 30 is no valid condition, as in the compilers.
    # A name the compiler would not know is UNKNOWN: or and and decide without it where the other side does,
    # as the compilers do (FPC: defined(FPC) or (CompilerVersion >= 30)); anything else of it is an error
    def or_(self):
        v = self.add()
        k, o = self.peek()
        if k == 'o' and o in ('=', '<>', '<', '>', '<=', '>='):
            self.take()
            r = self.add()
            if UNKNOWN in (v, r):
                return UNKNOWN
            if isinstance(v, bool) != isinstance(r, bool) and not (isinstance(v, bool) and isinstance(r, bool)):
                raise ValueError('comparison of a Boolean with a number')
            return {'=': v == r, '<>': v != r, '<': v < r, '>': v > r, '<=': v <= r, '>=': v >= r}[o]
        return v

    @staticmethod
    def _or(v, r):
        if isinstance(v, bool) or isinstance(r, bool) or UNKNOWN in (v, r):
            if (v is not UNKNOWN and v is True) or (r is not UNKNOWN and r is True):
                return True
            return UNKNOWN if UNKNOWN in (v, r) else False
        return v | r

    @staticmethod
    def _and(v, r):
        if isinstance(v, bool) or isinstance(r, bool) or UNKNOWN in (v, r):
            if (v is not UNKNOWN and v is False) or (r is not UNKNOWN and r is False):
                return False
            return UNKNOWN if UNKNOWN in (v, r) else True
        return v & r

    def add(self):
        v = self.mul()
        while self.peek() in (('o', '+'), ('o', '-')) or self.kw('or') or self.kw('xor'):
            o = self.take()[1].lower()
            r = self.mul()
            if o == 'or':
                v = self._or(v, r)
            elif UNKNOWN in (v, r):
                v = UNKNOWN
            elif o == 'xor':
                v = (v != r) if isinstance(v, bool) else v ^ r
            else:
                v = v + r if o == '+' else v - r
        return v

    def mul(self):
        v = self.unary()
        while self.peek() in (('o', '*'), ('o', '/')) or self.kw('div') or self.kw('mod') or self.kw('shl') or \
                self.kw('shr') or self.kw('and'):
            o = self.take()[1].lower()
            r = self.unary()
            if o == 'and':
                v = self._and(v, r)
                continue
            if UNKNOWN in (v, r):
                v = UNKNOWN
                continue
            v = {'*': lambda: v * r, '/': lambda: v / r, 'div': lambda: v // r, 'mod': lambda: v % r,
                 'shl': lambda: v << r, 'shr': lambda: v >> r}[o]()
        return v

    def unary(self):
        if self.kw('not'):
            self.take()
            x = self.unary()
            return UNKNOWN if x is UNKNOWN else not x
        if self.peek() == ('o', '-'):
            self.take()
            return -self.unary()
        if self.peek() == ('o', '+'):
            self.take()
            return self.unary()
        return self.atom()

    def arg(self):
        if self.take() != ('o', '('):
            raise ValueError('( expected')
        k, v = self.take()
        if k != 'i':
            raise ValueError('name expected')
        if self.take() != ('o', ')'):
            raise ValueError(') expected')
        return v

    def atom(self):
        k, v = self.take()
        if k == 'n' or k == 's':
            return v
        if k == 'o' and v == '(':
            r = self.or_()
            if self.take() != ('o', ')'):
                raise ValueError(') expected')
            return r
        if k != 'i':
            raise ValueError('operand expected, got %r' % (v,))
        lx = self.lx
        w = v.lower()
        if w == 'defined':
            return self.arg().upper() in lx.defs
        if w == 'declared':
            a = self.arg().upper()
            r = a in lx.declared or a in lx.sysdecl or a.split('.')[-1] in lx.declared
            lx.note(self.line, 'Declared(%s) = %s' % (a, r))
            return r
        if w == 'sizeof':
            a = self.arg().upper()
            return self.size(a)
        if w in ('true', 'false'):
            return w == 'true'
        if w == 'compilerversion' and lx.space is not None and lx.space.cv is not None:
            return lx.space.cv
        if w == 'rtlversion' and lx.space is not None and lx.space.cv is not None:
            return lx.space.cv
        if lx.fpc:
            fv = {'fpc_fullversion': 30202, 'fpc_version': 3, 'fpc_release': 2, 'fpc_patch': 2}
            if w in fv:
                return fv[w]
        u = v.upper()
        if u in lx.consts:
            return lx.consts[u]
        self.unknown = v
        return UNKNOWN

    def size(self, a):
        lx = self.lx
        a = a.split('.')[-1]
        if lx.fpc and a in ('INTEGER',) and lx.state.mode in ('objfpc', 'delphi', 'delphiunicode'):
            return 4
        if a in lx.sizes:
            return lx.sizes[a]
        plat64 = lx.space is not None and lx.space.plat in ('w64', 'lx64')
        fixed = {'BYTE': 1, 'SHORTINT': 1, 'WORD': 2, 'SMALLINT': 2, 'LONGINT': 4, 'LONGWORD': 4, 'CARDINAL': 4,
                 'INTEGER': 4, 'INT64': 8, 'UINT64': 8, 'DOUBLE': 8, 'SINGLE': 4, 'CURRENCY': 8, 'COMP': 8,
                 'POINTER': 8 if plat64 else 4, 'NATIVEINT': 8 if plat64 else 4, 'NATIVEUINT': 8 if plat64 else 4,
                 'ANSICHAR': 1, 'WIDECHAR': 2, 'BOOLEAN': 1}
        if a in fixed:
            return fixed[a]
        raise ValueError('SizeOf(%s) unknown' % a)


# ------------------------------------------------------------------ model


class Node:
    """a declaration; kind says which fields it has (see the parser), line where it is"""

    def __init__(self, kind, name=None, **kw):
        self.kind = kind
        self.name = name
        self.line = 0
        self.__dict__.update(kw)

    def get(self, k, d=None):
        return self.__dict__.get(k, d)

    def __repr__(self):
        return '<%s %s>' % (self.kind, self.name)


VIS = {'private', 'protected', 'public', 'published', 'automated'}
ROUTINE = {'function', 'procedure', 'constructor', 'destructor', 'operator'}
CALLCONV = {'register', 'pascal', 'cdecl', 'stdcall', 'safecall', 'winapi', 'mwpascal', 'oldfpccall', 'ms_abi_default',
            'sysv_abi_default', 'vectorcall', 'interrupt', 'hardfloat', 'softfloat', 'syscall', 'far16', 'saveregisters'}
DIRECTIVES = CALLCONV | {
    'virtual', 'dynamic', 'abstract', 'override', 'overload', 'reintroduce', 'static', 'inline', 'final', 'assembler',
    'varargs', 'external', 'forward', 'export', 'far', 'near', 'local', 'deprecated', 'platform', 'experimental',
    'library', 'message', 'dispid', 'unsafe', 'delayed', 'noreturn', 'compilerproc', 'iocheck', 'rtlproc',
    'nostackframe', 'enumerator', 'cppdecl', 'cblock', 'weakexternal', 'public', 'alias', 'internproc',
    'internconst', 'is_noreturn', 'winapi', 'mwpascal', 'noinline', 'nodefault', 'optional', 'unimplemented'}
HINTS = {'deprecated', 'platform', 'experimental', 'library', 'unimplemented'}


class Parser:
    def __init__(self, lexer, name='?'):
        self.lx = lexer
        self.it = lexer.tokens()
        self.buf = []
        self.name = name
        self.errors = []                   # (file, line, message): declarations it could not read

    # --- token access
    def peek(self, k=0):
        while len(self.buf) <= k:
            self.buf.append(next(self.it))
        return self.buf[k]

    def next(self):
        t = self.peek()
        self.buf.pop(0)
        return t

    def is_(self, *words, k=0):
        t = self.peek(k)
        return (t.k == 'id' and t.low in words) or (t.k == 'sym' and t.v in words)

    def accept(self, *words):
        if self.is_(*words):
            return self.next()
        return None

    def expect(self, *words):
        t = self.next()
        if not ((t.k == 'id' and t.low in words) or (t.k == 'sym' and t.v in words)):
            raise ReadError('%s expected, %r found' % ('/'.join(words), t.v))
        return t

    def ident(self):
        t = self.next()
        if t.k != 'id':
            raise ReadError('identifier expected, %r found' % t.v)
        return t.v

    def qualified(self):
        """A.B.C, and generic arguments: TList<Integer>, TDictionary<string, TArray<Byte>>"""
        if self.lx.fpc and self.is_('specialize') and self.peek(1).k == 'id':
            self.next()          # objfpc's class(specialize TFPGList<Byte>) is Delphi mode's class(TFPGList<Byte>)
        s = self.ident()
        while self.is_('.') and self.peek(1).k == 'id':
            self.next()
            s += '.' + self.ident()
        if self.is_('<') and self._generic_ahead():
            s += self.generic_args()
            while self.is_('.') and self.peek(1).k == 'id':
                self.next()
                s += '.' + self.ident()
        return s

    def _generic_ahead(self):
        """< after a name opens type arguments when a matching > follows before ; = or ( at depth 0"""
        d = 0
        k = 0
        while True:
            t = self.peek(k)
            if t.k == 'eof':
                return False
            if t.k == 'sym':
                if t.v == '<':
                    d += 1
                elif t.v == '>':
                    d -= 1
                    if d == 0:
                        return True
                elif t.v == '>>':
                    d -= 2
                    if d <= 0:
                        return True
                elif t.v in (';', '=', ':=', '(', ')', '[', ']', '..', '+', '-', '*', '/'):
                    return False
            k += 1

    def generic_args(self):
        """<...> of a reference (TArray<Byte>) or a declaration (TFoo<T: class, constructor>), as text"""
        self.expect('<')
        parts = []
        cur = []
        d = 0
        while True:
            t = self.next()
            if t.k == 'eof':
                raise ReadError('> expected')
            if t.k == 'sym' and t.v == '>>':      # TArray<TArray<Byte>>: two closing brackets
                if d == 0:
                    self.buf.insert(0, Tok('sym', '>', t.line, t.file, t.st))
                    break
                d -= 1
                cur.append(Tok('sym', '>', t.line, t.file, t.st))
                if d == 0:
                    break
                d -= 1
                cur.append(Tok('sym', '>', t.line, t.file, t.st))
                continue
            if t.k == 'sym' and t.v in ('<', '(', '['):
                d += 1
            elif t.k == 'sym' and t.v in (')', ']'):
                d -= 1
            elif t.k == 'sym' and t.v == '>':
                if d == 0:
                    break
                d -= 1
            elif t.k == 'sym' and t.v in (',', ';') and d == 0:
                parts.append(join(cur))
                cur = []
                continue
            cur.append(t)
        parts.append(join(cur))
        return '<' + ', '.join(parts) + '>'

    def skip_to(self, *ends):
        """skip balanced to one of ends at depth 0 (not consumed)"""
        d = 0
        while True:
            t = self.peek()
            if t.k == 'eof':
                return
            if d == 0 and ((t.k == 'sym' and t.v in ends) or (t.k == 'id' and t.low in ends)):
                return
            if t.k == 'sym' and t.v in ('(', '['):
                d += 1
            elif t.k == 'sym' and t.v in (')', ']'):
                d -= 1
            elif t.k == 'id' and t.low in ('record', 'object', 'class', 'interface', 'dispinterface') and \
                    self._opens_end(t):
                self.next()
                self._skip_block()
                continue
            self.next()

    def _opens_end(self, t):
        w = t.low
        nx = self.peek(1)
        if w == 'class':
            return not (nx.k == 'id' and nx.low in ('of', 'function', 'procedure', 'property', 'var', 'constructor',
                                                    'destructor', 'operator', 'const', 'type', 'threadvar')) and \
                not (nx.k == 'sym' and nx.v == ';')
        if w in ('interface', 'dispinterface'):
            return not (nx.k == 'sym' and nx.v == ';')
        return True

    def _skip_block(self):
        d = 1
        while d:
            t = self.next()
            if t.k == 'eof':
                return
            if t.k == 'id' and t.low in ('record', 'object', 'class', 'interface', 'dispinterface', 'case') and \
                    (t.low == 'case' or self._opens_end(t)):
                if t.low != 'case':
                    d += 1
            elif t.k == 'id' and t.low == 'end':
                d -= 1

    def text_until(self, *ends):
        """the tokens up to one of ends at depth 0, joined as source text"""
        toks = []
        d = 0
        while True:
            t = self.peek()
            if t.k == 'eof':
                break
            if d == 0 and ((t.k == 'sym' and t.v in ends) or (t.k == 'id' and t.low in ends)):
                break
            if t.k == 'sym' and t.v in ('(', '['):
                d += 1
            elif t.k == 'sym' and t.v in (')', ']'):
                d -= 1
                if d < 0:
                    break
            toks.append(self.next())
        return join(toks)

    # --- the unit
    def unit(self):
        u = Node('unit', self.name, uses=[], decls=[], errors=self.errors, log=self.lx.log)
        while not self.is_('unit', 'library', 'program') and self.peek().k != 'eof':
            self.next()
        if self.accept('unit'):
            u.name = self.qualified()
            self.skip_hints()
            self.expect(';')
        while not self.is_('interface') and self.peek().k != 'eof':
            self.next()
        self.accept('interface')
        section = None
        while True:
            t = self.peek()
            if t.k == 'eof' or (t.k == 'id' and t.low in ('implementation', 'initialization', 'end')):
                break
            try:
                if t.k == 'id' and t.low == 'uses':
                    self.next()
                    u.uses += self.uses_list()
                    continue
                if t.k == 'id' and t.low in ('const', 'resourcestring', 'type', 'var', 'threadvar'):
                    section = t.low
                    self.next()
                    continue
                if t.k == 'sym' and t.v == '[':          # an attribute
                    self.next()
                    self.skip_to(']')
                    self.next()
                    continue
                if t.k == 'sym' and t.v == ';':
                    self.next()
                    continue
                if t.k == 'id' and (t.low in ('function', 'procedure') or
                                    (t.low == 'operator' and self.lx.fpc)):
                    r = self.routine()
                    if r is not None:
                        self.declare(r)
                        u.decls.append(r)
                    section = None
                    continue
                if t.k == 'id' and t.low == 'property' and (self.lx.fpc or self.lx.snapshot):  # FPC: property X: T read Y;
                    u.decls.append(self.property(False))
                    # a section of them: PROPERTY NullBCD: tBCD read ...; ZeroBCD: tBCD read ...;
                    while self.peek().k == 'id' and self.is_(':', k=1):
                        self.buf.insert(0, Tok('id', 'property', t.line, t.file, t.st))
                        u.decls.append(self.property(False))
                    continue
                if t.k == 'id' and t.low == 'generic' and self.lx.fpc and self.is_('function', 'procedure', k=1):
                    self.next()
                    r = self.routine()
                    r.generic = r.generic or '<>'
                    u.decls.append(r)
                    continue
                if section in ('const', 'resourcestring'):
                    c = self.const(section == 'resourcestring')
                    self.declare(c)
                    u.decls.append(c)
                elif section in ('var', 'threadvar'):
                    for v in self.vars():
                        self.declare(v)
                        u.decls.append(v)
                elif section == 'type':
                    ty = self.typedecl()
                    if ty is not None:
                        self.declare(ty)
                        u.decls.append(ty)
                else:
                    raise ReadError('declaration expected, %r found' % t.v)
            except ReadError as e:
                self.fail(t, e)
        return u

    def fail(self, t, e):
        self.errors.append((t.file, t.line, str(e)))
        self.skip_to(';')
        self.accept(';')

    def declare(self, d):
        if d.name:
            self.lx.declared.add(d.name.upper())

    def uses_list(self):
        names = []
        while True:
            names.append(self.qualified())
            if self.accept('in'):
                self.next()
            if not self.accept(','):
                break
        self.expect(';')
        return names

    def skip_hints(self):
        h = []
        while self.is_(*HINTS):
            h.append(self.next().low)
            if self.peek().k == 'str':
                h[-1] += ' ' + self.next().v
        return h

    # --- constants and variables
    def const(self, resource=False):
        t = self.peek()
        name = self.ident()
        c = Node('const', name, type=None, value=None, resource=resource)
        c.line = t.line
        if self.accept(':'):
            c.type = self.type_ref(('=',))
        self.expect('=')
        c.value = self.text_until(';', 'deprecated', 'platform', 'experimental', 'library')
        c.hints = self.skip_hints()
        self.expect(';')
        v = const_value(c.value, self.lx.consts)
        if v is not None:
            self.lx.consts[name.upper()] = v
        return c

    def vars(self):
        t = self.peek()
        names = [self.ident()]
        while self.accept(','):
            names.append(self.ident())
        self.expect(':')
        ty = self.type_ref((';', '=', 'absolute', 'deprecated', 'platform', 'experimental', 'library', 'external',
                            'public', 'cvar', 'export'))
        value = None
        if self.accept('='):
            value = self.text_until(';')
        while not self.is_(';') and self.peek().k != 'eof':
            self.next()            # absolute X, external ..., hints
        self.expect(';')
        if self.lx.fpc and self.is_('public', 'external', 'cvar', 'export'):
            self.skip_to(';')       # ExitCode: Longint; public name 'operatingsystem_result';
            self.next()
        out = []
        for n in names:
            v = Node('var', n, type=ty, value=value)
            v.line = t.line
            out.append(v)
        return out

    # --- routines
    def routine(self, member=False, cls=False):
        t = self.next()
        kind = t.low
        r = Node('routine', None, rkind=kind, params=[], result=None, cls=cls, dirs=[], hints=[], generic=None)
        r.line = t.line
        if kind == 'operator' and self.lx.fpc and not member:
            # FPC's global operator: operator + (a, b: T) r: T; not imported
            self.skip_to(';')
            self.next()
            self.routine_tail(r, member)
            return None
        if kind == 'operator' and self.peek().k == 'sym':     # FPC: class operator = (a, b: T): Boolean;
            name = self.next().v
        else:
            name = self.ident()
            while self.accept('.'):
                name += '.' + self.ident()
        r.name = name
        if self.is_('<') and self._generic_ahead():
            r.generic = self.generic_args()
        if self.is_('='):                     # method resolution: function IFoo.Bar = Baz;
            self.next()
            self.qualified()
            self.expect(';')
            r.resolution = True
            return r
        if self.accept('('):
            r.params = self.params(')')
            self.expect(')')
        if self.accept(':'):
            # D7's Math: function IntPower(...): Extended register; a calling convention needs no ; before it
            r.result = self.type_ref((';', '=', 'deprecated') + tuple(CALLCONV))
        self.routine_tail(r, member)
        return r

    def routine_tail(self, r, member=False):
        """; and the directives after a header; in a class, public is the next section, no directive"""
        self.accept(';')
        while True:
            if self.is_('[') and self.lx.fpc:        # FPC: [public, alias: 'x'], [internproc:fpc_in_lo]
                self.next()
                inner = self.text_until(']').lower()
                self.next()
                for w in ('internproc', 'internconst', 'compilerproc'):
                    if w in inner:
                        r.dirs.append(w)
                self.accept(';')
                continue
            t = self.peek()
            if not (t.k == 'id' and t.low in DIRECTIVES) or (member and t.low in VIS):
                break
            # a directive name that is the next member's name (a field called 'message' ...) is not one
            if self.peek(1).k == 'sym' and self.peek(1).v in (':', ',') and                     t.low not in ('compilerproc', 'internproc', 'internconst'):
                break
            d = self.next().low
            if d in HINTS:
                if self.peek().k == 'str':
                    d += ' ' + self.next().v
                r.hints.append(d)
            elif d in ('message', 'dispid'):
                r.dirs.append(d + ' ' + self.text_until(';'))
            elif d in ('external', 'public', 'alias', 'export', 'cvar'):
                r.dirs.append((d + ' ' + self.text_until(';')).strip())
            else:
                if self.accept(':'):                  # FPC: compilerproc:fpc_in_copy_x
                    d += ':' + self.ident()
                r.dirs.append(d)
            self.accept(';')

    def params(self, close):
        out = []
        if self.is_(close):
            return out
        while True:
            mode = ''
            if self.is_('const', 'var', 'out', 'constref'):
                mode = self.next().low
            attrs = []
            if self.is_('['):                        # [Ref] const X
                self.next()
                attrs.append(self.text_until(']'))
                self.expect(']')
                if self.is_('const', 'var', 'out', 'constref'):
                    mode = self.next().low
            names = [self.ident()]
            while self.accept(','):
                names.append(self.ident())
            ty = None
            if self.accept(':'):
                ty = self.type_ref((';', '=', close))
            default = None
            if self.accept('='):
                default = self.text_until(';', close)
            # const [ref] X: an attribute that changes how the parameter is passed, so part of the signature
            attr = ('[' + ', '.join(attrs) + ']') if attrs else None
            for n in names:
                out.append(Node('param', n, mode=mode, type=ty, default=default, attr=attr))
            if not self.accept(';'):
                break
        return out

    # --- types
    def typedecl(self):
        t = self.peek()
        if self.lx.fpc and self.is_('generic'):
            self.next()
        name = self.ident()
        gen = None
        if self.is_('<'):
            gen = self.generic_args()
        if not self.accept('='):
            raise ReadError('= expected after type %s' % name)
        ty = self.type_def(name, top=True)
        ty.name = name
        ty.line = t.line
        if gen:
            ty.generic = gen
        if not getattr(ty, 'noend', False):
            ty.hints = (ty.get('hints') or []) + self.skip_hints()
            self.accept(';')
        return ty

    def type_def(self, name=None, top=False):
        """a type after =, or inline: a Node of kind alias, strong, enum, set, subrange, array, pointer, proc,
        record, class, classref, forward, interface, object, helper, file, string"""
        packed = bool(self.accept('packed') or self.accept('bitpacked'))
        t = self.peek()
        if self.accept('type'):
            if self.is_('helper'):             # FPC: TStringHelper = type helper for AnsiString
                self.next()
                h = Node('helper', name, packed=False, align=t.st.align, fields=[], variant=None, members=[],
                         helper=None, parent=None, typehelper=True)
                if self.accept('('):
                    h.parent = self.qualified()
                    self.expect(')')
                self.expect('for')
                h.helper = self.qualified()
                self.members(h, 'record')
                self.expect('end')
                return h
            if self.accept('of'):              # FPC/Delphi: type of X (rare)
                return Node('alias', name, target=self.type_text())
            return Node('strong', name, target=self.type_text())
        w = t.low if t.k == 'id' else t.v
        if w == 'class':
            return self.class_def(name, packed)
        if w in ('record', 'object'):
            self.next()
            return self.record_def(name, packed, w, t.st)
        if w in ('interface', 'dispinterface'):
            self.next()
            return self.intf_def(name, w == 'dispinterface')
        if w == '(':
            return self.enum_def(name, t.st)
        if w == 'set':
            self.next()
            self.expect('of')
            return Node('set', name, of=self.type_text(), packed=packed)
        if w == 'array':
            return self.array_def(name, packed)
        if w == '^':
            self.next()
            return Node('pointer', name, to=self.type_text())
        if w in ('procedure', 'function') or w == 'reference':
            return self.proc_def(name)
        if w == 'file':
            self.next()
            of = self.type_text() if self.accept('of') else None
            return Node('file', name, of=of)
        if self.lx.fpc and w == 'specialize':
            self.next()
            return Node('alias', name, target='specialize ' + self.type_text())
        # an alias, a string[n] or a subrange
        txt = self.text_until(';', 'deprecated', 'platform', 'experimental', 'library', ')', '=', 'end')
        if '..' in _depth0_syms(txt):
            lo, hi = _split_range(txt)
            return Node('subrange', name, low=lo, high=hi)
        return Node('alias', name, target=txt, packed=packed)

    def type_text(self):
        """an inline type as text (array of X, set of Y, a name, string[20], ^T ...)"""
        nd = self.type_def(None)
        return render_type_inline(nd)

    def type_ref(self, ends):
        """a field's, parameter's or result's type: a name as text, an inline structure as a Node"""
        t = self.peek()
        if t.k == 'id' and t.low in ('record', 'packed', 'set', 'array', 'procedure', 'function', 'reference', 'class',
                                     'file', 'type', 'bitpacked') or (t.k == 'sym' and t.v in ('(', '^')):
            nd = self.type_def(None)
            if nd.kind in ('record', 'class', 'object'):
                return nd
            return render_type_inline(nd)
        txt = self.text_until(*ends)
        return txt

    def enum_def(self, name, st):
        self.expect('(')
        items = []
        while not self.is_(')'):
            t = self.peek()
            n = self.ident()
            val = None
            if self.accept('=', ':='):
                val = self.text_until(',', ')')
            items.append((n, val))
            self.declare(Node('x', n))
            if not self.accept(','):
                break
        self.expect(')')
        return Node('enum', name, items=items, scoped=st.scoped, minenum=st.minenum)

    def array_def(self, name, packed):
        self.expect('array')
        dims = []
        if self.accept('['):
            while True:
                dims.append(self.text_until(',', ']'))
                if not self.accept(','):
                    break
            self.expect(']')
        self.expect('of')
        if self.is_('const'):
            self.next()
            of = 'const'
        else:
            of = self.type_text()
        return Node('array', name, dims=dims, of=of, packed=packed)

    def proc_def(self, name):
        ref = False
        if self.accept('reference'):
            self.expect('to')
            ref = True
        w = self.next().low
        p = Node('proc', name, rkind=w, params=[], result=None, ofobject=False, reference=ref, dirs=[], hints=[])
        if self.accept('('):
            p.params = self.params(')')
            self.expect(')')
        if w == 'function' and self.accept(':'):
            p.result = self.type_ref((';', 'of', ')', '=', 'stdcall', 'cdecl', 'register', 'pascal', 'safecall'))
        if self.is_('of') and self.is_('object', k=1):
            self.next()
            self.next()
            p.ofobject = True
        # calling conventions may follow, with or without ;
        while True:
            if self.is_(';') and self.peek(1).k == 'id' and self.peek(1).low in CALLCONV:
                self.next()
            if self.peek().k == 'id' and self.peek().low in CALLCONV:
                p.dirs.append(self.next().low)
                continue
            if self.is_('is') and self.is_('nested', k=1):
                self.next()
                self.next()
                p.dirs.append('is nested')
                continue
            break
        return p

    def class_def(self, name, packed):
        st = self.peek().st
        self.expect('class')
        if self.accept('of'):
            return Node('classref', name, of=self.qualified())
        c = Node('class', name, parent=None, intfs=[], members=[], abstract=False, sealed=False, helper=None,
                 align=st.align)
        if self.accept('abstract'):
            c.abstract = True
        elif self.accept('sealed'):
            c.sealed = True
        if self.accept('helper'):
            c.kind = 'helper'
        if self.is_('external') and self.lx.fpc:
            self.next()
            self.skip_to('(', ';')
        if self.accept('('):
            bases = [self.qualified()]
            while self.accept(','):
                bases.append(self.qualified())
            self.expect(')')
            c.parent, c.intfs = bases[0], bases[1:]
        if c.kind == 'helper':
            self.expect('for')
            c.helper = self.qualified()
        if self.is_(';'):
            if c.parent is None and c.kind == 'class':
                return Node('forward', name, of='class')
            c.noend = False                       # class(Parent); a class without members of its own
            return c
        self.members(c, 'class')
        self.expect('end')
        return c

    def intf_def(self, name, disp):
        it = Node('interface', name, parent=None, guid=None, members=[], disp=disp)
        if self.accept('('):
            it.parent = self.qualified()
            self.expect(')')
        if self.is_(';'):
            return Node('forward', name, of='dispinterface' if disp else 'interface')
        if self.is_('['):
            self.next()
            it.guid = self.text_until(']')
            self.expect(']')
        self.members(it, 'interface')
        self.expect('end')
        return it

    def record_def(self, name, packed, w, st):
        r = Node('record' if w == 'record' else 'object', name, packed=packed, align=st.align, fields=[],
                 variant=None, members=[], helper=None, parent=None)
        if self.accept('helper'):
            r.kind = 'helper'
            if self.accept('('):
                r.parent = self.qualified()
                self.expect(')')
            self.expect('for')
            r.helper = self.qualified()
        elif w == 'object' and self.accept('('):
            r.parent = self.qualified()
            self.expect(')')
        self.members(r, 'record' if w == 'record' else 'object')
        self.expect('end')
        if self.accept('align'):                  # end align (16);
            r.alignclause = self.text_until(';')
        return r

    def members(self, owner, kind):
        """members until end; a record's fields and variant part, a class's sections"""
        vis = 'public' if kind in ('record', 'interface', 'object') else 'published'   # an object's are public
        if kind == 'class':
            vis = 'default'
        mode = 'field'
        while True:
            t = self.peek()
            if t.k == 'eof':
                raise ReadError('end of %s %s missing' % (kind, owner.name))
            if t.k == 'id' and t.low == 'end':
                return
            try:
                if t.k == 'id' and t.low == 'strict':
                    self.next()
                    vis = 'strict ' + self.next().low
                    mode = 'field'
                    continue
                if t.k == 'id' and t.low in VIS and not (self.peek(1).k == 'sym' and self.peek(1).v in (':', ',')):
                    vis = self.next().low
                    mode = 'field'
                    continue
                if t.k == 'sym' and t.v == '[':
                    self.next()
                    self.skip_to(']')
                    self.next()
                    continue
                if t.k == 'sym' and t.v == ';':
                    self.next()
                    continue
                if t.k == 'id' and t.low == 'case' and kind in ('record', 'object'):
                    self.next()
                    owner.variant = self.variant_part()
                    owner.variant.vis = vis
                    continue
                if self.lx.fpc and t.k == 'id' and t.low == 'generic' and self.peek(1).k == 'id' and                         self.peek(1).low in ROUTINE | {'class'}:
                    self.next()                    # generic class procedure From<T>(...)
                    t = self.peek()
                cls = False
                if t.k == 'id' and t.low == 'class' and self.peek(1).k == 'id' and \
                        self.peek(1).low in ROUTINE | {'property', 'var', 'threadvar'}:
                    self.next()
                    cls = True
                    t = self.peek()
                if t.k == 'id' and t.low in ROUTINE and not (self.peek(1).k == 'sym' and self.peek(1).v in (':', ',')):
                    r = self.routine(member=True, cls=cls)
                    if r is not None and not r.get('resolution'):
                        r.vis = vis
                        owner.members.append(r)
                    mode = 'field'
                    continue
                if t.k == 'id' and t.low == 'property' and not (self.peek(1).k == 'sym' and self.peek(1).v in (':', ',')):
                    p = self.property(cls)
                    p.vis = vis
                    owner.members.append(p)
                    mode = 'field'
                    continue
                if t.k == 'id' and t.low in ('var', 'threadvar') and not (self.peek(1).k == 'sym' and
                                                                         self.peek(1).v in (':', ',')):
                    self.next()
                    mode = 'classvar' if cls else 'field'
                    continue
                if t.k == 'id' and t.low == 'const' and not (self.peek(1).k == 'sym' and self.peek(1).v in (':', ',')):
                    self.next()
                    mode = 'const'
                    continue
                if t.k == 'id' and t.low == 'type' and not (self.peek(1).k == 'sym' and self.peek(1).v in (':', ',')):
                    self.next()
                    mode = 'type'
                    continue
                if mode == 'const':
                    c = self.const()
                    c.vis = vis
                    owner.members.append(c)
                    continue
                if mode == 'type':
                    ty = self.typedecl()
                    if ty is not None:
                        ty.vis = vis
                        owner.members.append(ty)
                    continue
                for f in self.field_decl(('end',)):
                    f.vis = vis
                    f.cls = mode == 'classvar'
                    # a record's fields keep their own list: their order is its layout
                    if mode == 'field' and owner.get('fields') is not None:
                        owner.fields.append(f)
                    else:
                        owner.members.append(f)
            except ReadError as e:
                self.errors.append((t.file, t.line, str(e)))
                self.skip_to(';', 'end')
                self.accept(';')

    def field_decl(self, ends):
        t = self.peek()
        names = [self.ident()]
        while self.accept(','):
            names.append(self.ident())
        self.expect(':')
        ty = self.type_ref((';', 'end', ')') + tuple(HINTS) + ends)
        hints = self.skip_hints()
        self.accept(';')
        static = False
        if self.lx.fpc and self.is_('static') and self.is_(';', k=1):   # FPC: F: T; static; is a class var
            self.next()
            self.next()
            static = True
        out = []
        for n in names:
            f = Node('field', n, type=ty, hints=hints, static=static)
            f.line = t.line
            out.append(f)
        return out

    def variant_part(self):
        """case [Tag:] T of Label, Label: (fields [case ...]); ..."""
        tag = None
        first = self.qualified()
        if self.accept(':'):
            tag = first
            ttype = self.qualified()
        else:
            ttype = first
        self.expect('of')
        arms = []
        while not self.is_('end', ')'):
            labels = self.text_until(':')
            self.expect(':')
            self.expect('(')
            fields = []
            sub = None
            while not self.is_(')'):
                if self.is_('case'):
                    self.next()
                    sub = self.variant_part()
                    continue
                fields += self.field_decl((')',))
            self.expect(')')
            self.accept(';')
            arms.append(Node('arm', None, labels=labels, fields=fields, variant=sub))
        return Node('variant', tag, type=ttype, arms=arms)

    def property(self, cls):
        t = self.next()
        p = Node('property', self.ident(), params=[], type=None, index=None, read=None, write=None, stored=None,
                 default=None, nodefault=False, implements=None, isdefault=False, cls=cls, dirs=[])
        p.line = t.line
        if self.accept('['):
            p.params = self.params(']')
            self.expect(']')
        if self.accept(':'):
            p.type = self.qualified() if self.peek().k == 'id' and self.peek().low not in ('string',) or \
                self.is_('string') else self.text_until(';', 'read', 'write')
            if self.is_('['):                       # string[20]
                self.next()
                p.type += '[' + self.text_until(']') + ']'
                self.expect(']')
        while True:
            w = self.peek()
            if w.k != 'id':
                break
            x = w.low
            if x in ('read', 'write', 'stored', 'implements', 'index', 'default', 'dispid'):
                self.next()
                val = self.text_until(';', 'read', 'write', 'stored', 'default', 'nodefault', 'implements', 'index',
                                      'dispid', 'readonly', 'writeonly')
                if x == 'dispid':
                    p.dirs.append('dispid ' + val)
                else:
                    setattr(p, x, val)
                continue
            if x == 'nodefault':
                self.next()
                p.nodefault = True
                continue
            if x in ('readonly', 'writeonly'):
                self.next()
                p.dirs.append(x)
                continue
            break
        self.expect(';')
        if self.is_('default') and self.is_(';', k=1):
            self.next()
            self.next()
            p.isdefault = True
        p.hints = self.skip_hints()
        if p.hints:
            self.accept(';')
        p.redecl = p.type is None
        return p


def _depth0_syms(txt):
    out = []
    d = 0
    for m in re.finditer(r"'(?:[^']|'')*'|\.\.|[()\[\]]", txt):
        g = m.group(0)
        if g in '([':
            d += 1
        elif g in ')]':
            d -= 1
        elif g == '..' and d == 0:
            out.append(g)
    return out


def _split_range(txt):
    d = 0
    for m in re.finditer(r"'(?:[^']|'')*'|\.\.|[()\[\]]", txt):
        g = m.group(0)
        if g in '([':
            d += 1
        elif g in ')]':
            d -= 1
        elif g == '..' and d == 0:
            return txt[:m.start()].strip(), txt[m.end():].strip()
    return txt, ''


# ------------------------------------------------------------------ text


_TIGHT_BEFORE = {',', ';', ')', ']', '.', ':', '^', '..', '>'}
_TIGHT_AFTER = {'(', '[', '.', '@', '..', '<'}


def join(toks):
    """tokens as normalized source text: keywords lower case, one space between words"""
    out = []
    prev = None
    for t in toks:
        v = t.v
        if t.k == 'id' and v.lower() in _KEYWORDS:
            v = v.lower()
        # FPC: what string and Integer are depends on the unit's switches; the snapshot names them plainly
        if t.k == 'id' and t.st is not None:
            if v == 'string' and not t.st.longstr:
                v = 'ShortString'
            elif v.lower() == 'integer' and t.st.mode in ('fpc', 'tp'):
                v = 'SmallInt'
        if prev is not None:
            sp = True
            if t.k == 'sym' and t.v in _TIGHT_BEFORE:
                sp = False
            if prev.k == 'sym' and prev.v in _TIGHT_AFTER:
                sp = False
            if t.k == 'sym' and t.v == '^' and (prev.k == 'sym' and prev.v in ('(', ',', '=', ':')):
                sp = prev.v in ('=', ':')
            if t.k == 'sym' and t.v in ('(', '[') and prev.k == 'id' and (prev.v.lower() not in _KEYWORDS or
                                                                         prev.v.lower() == 'string'):
                sp = False
            if t.k == 'sym' and t.v == '<' and prev.k == 'id':
                sp = False
            if prev.k == 'sym' and prev.v == '-' and len(out) >= 2 and out[-2] in ('(', ',', '=', ':=', '..', '[') \
                    or prev.k == 'sym' and prev.v == '-' and len(out) == 1:
                sp = False
            if prev.k == 'sym' and prev.v == '^' and t.k == 'id':
                sp = False
            if sp:
                out.append(' ')
        out.append(v)
        prev = t
    # a short string of a length is string[n], whatever the long-string switch
    return re.sub(r'\bShortString \[', 'string[', ''.join(out))


_KEYWORDS = {'and', 'array', 'as', 'begin', 'case', 'class', 'const', 'constructor', 'destructor', 'div', 'do',
             'downto', 'else', 'end', 'except', 'file', 'finally', 'for', 'function', 'goto', 'if', 'in', 'inherited',
             'interface', 'is', 'mod', 'nil', 'not', 'object', 'of', 'or', 'packed', 'procedure', 'program', 'property',
             'raise', 'record', 'repeat', 'set', 'shl', 'shr', 'string', 'then', 'to', 'try', 'type', 'unit', 'until',
             'uses', 'var', 'while', 'with', 'xor', 'reference', 'out', 'constref'}


def const_value(text, consts):
    """the value of a simple constant (a number, True/False, a sum of known ones), for {$IF}; None otherwise"""
    t = text.strip()
    try:
        if re.fullmatch(r'-?\d+', t):
            return int(t)
        if re.fullmatch(r'-?\d+\.\d+([eE][+-]?\d+)?', t):
            return float(t)
        if re.fullmatch(r'\$[0-9A-Fa-f]+', t):
            return int(t[1:], 16)
        if t.lower() in ('true', 'false'):
            return t.lower() == 'true'
        if t.upper() in consts:
            return consts[t.upper()]
    except ValueError:
        pass
    return None


# ------------------------------------------------------------------ rendering (the snapshot format)


def render_params(ps):
    out = []
    for p in ps:
        s = (p.mode + ' ' if p.mode else '') + (p.get('attr') + ' ' if p.get('attr') else '') + p.name
        if p.type is not None:
            s += ': ' + (p.type if isinstance(p.type, str) else render_type_inline(p.type))
        if p.default is not None:
            s += ' = ' + p.default
        out.append(s)
    return '; '.join(out)


def render_routine(r, head=''):
    s = head
    if r.get('cls') and r.rkind != 'operator':
        s += 'class '
    elif r.get('cls'):
        s += 'class '
    s += r.rkind + ' ' + r.name + (r.generic or '')
    if r.params:
        s += '(' + render_params(r.params) + ')'
    if r.result is not None:
        s += ': ' + (r.result if isinstance(r.result, str) else render_type_inline(r.result))
    s += ';'
    for d in r.dirs + r.hints:
        s += ' ' + d + ';'
    return s


def render_type_inline(nd):
    k = nd.kind
    if k == 'alias':
        return nd.target
    if k == 'strong':
        return 'type ' + nd.target
    if k == 'set':
        return ('packed ' if nd.get('packed') else '') + 'set of ' + nd.of
    if k == 'subrange':
        return nd.low + '..' + nd.high
    if k == 'array':
        s = ('packed ' if nd.get('packed') else '') + 'array'
        if nd.dims:
            s += '[' + ', '.join(nd.dims) + ']'
        return s + ' of ' + nd.of
    if k == 'pointer':
        return '^' + nd.to
    if k == 'file':
        return 'file' + (' of ' + nd.of if nd.of else '')
    if k == 'enum':
        return '(' + ', '.join(n + (' = ' + v if v is not None else '') for n, v in nd.items) + ')'
    if k == 'proc':
        s = ('reference to ' if nd.reference else '') + nd.rkind
        if nd.params:
            s += '(' + render_params(nd.params) + ')'
        if nd.result is not None:
            s += ': ' + (nd.result if isinstance(nd.result, str) else render_type_inline(nd.result))
        if nd.ofobject:
            s += ' of object'
        for d in nd.dirs:
            s += '; ' + d
        return s
    if k == 'classref':
        return 'class of ' + nd.of
    if k in ('record', 'object', 'class', 'interface', 'helper'):
        return ' '.join(l.strip() for l in render_struct(nd, '').splitlines())
    return '?' + k


def render_fields(fields, ind):
    out = []
    for f in fields:
        ty = f.type if isinstance(f.type, str) else render_type_inline(f.type)
        out.append('%s%s%s: %s%s;' % (ind, 'class var ' if f.get('cls') else '', f.name, ty,
                                     ''.join(' ' + h for h in f.get('hints') or [])))
    return out


def render_variant(v, ind):
    out = ['%scase %s%s of' % (ind, (v.name + ': ') if v.name else '', v.type)]
    for a in v.arms:
        inner = render_fields(a.fields, '')
        s = ' '.join(inner)
        if a.variant is not None:
            s += ' ' + ' '.join(x.strip() for x in render_variant(a.variant, ''))
        out.append('%s  %s: (%s);' % (ind, a.labels, s.strip()))
    return out


def render_member(m, ind):
    k = m.kind
    if k == 'routine':
        return [ind + render_routine(m)]
    if k == 'property':
        s = ind + ('class ' if m.cls else '') + 'property ' + m.name
        if m.params:
            s += '[' + render_params(m.params) + ']'
        if m.type is not None:
            s += ': ' + m.type
        for a in ('index', 'read', 'write', 'stored', 'default', 'implements'):
            if m.get(a) is not None:
                s += ' %s %s' % (a, m.get(a))
        if m.nodefault:
            s += ' nodefault'
        for d in m.dirs:
            s += ' ' + d
        s += ';'
        if m.isdefault:
            s += ' default;'
        for h in m.get('hints') or []:
            s += ' ' + h + ';'
        return [s]
    if k == 'field':
        return render_fields([m], ind)
    if k == 'const':
        return [ind + 'const ' + render_const(m)]
    return [ind + 'type ' + l if i == 0 else l for i, l in enumerate(render_typedecl(m, ind).splitlines())]


def render_struct(nd, ind):
    k = nd.kind
    lines = []
    if k == 'class' or (k == 'helper' and nd.get('helper') and nd.get('fields') is None):
        h = 'class'
        if nd.abstract:
            h += ' abstract'
        if nd.sealed:
            h += ' sealed'
        if k == 'helper':
            h += ' helper'
        bases = ([nd.parent] if nd.parent else []) + nd.intfs
        if bases:
            h += '(' + ', '.join(bases) + ')'
        if k == 'helper':
            h += ' for ' + nd.helper
        if nd.get('noend') is False:
            return h
    elif k == 'interface':
        h = 'dispinterface' if nd.disp else 'interface'
        if nd.parent:
            h += '(' + nd.parent + ')'
        if nd.guid:
            h += ' [' + nd.guid + ']'
    else:
        h = ('packed ' if nd.get('packed') else '') + ('record' if k in ('record',) or
                                                       (k == 'helper' and nd.get('fields') is not None) else 'object')
        if k == 'helper':
            h = 'record helper' + ('(' + nd.parent + ')' if nd.parent else '') + ' for ' + nd.helper
        elif nd.get('parent'):
            h += '(' + nd.parent + ')'
    lines.append(h)
    sub = ind + '  '
    # a section header where the visibility changes; a var before a field that follows a type or a const;
    # a record's fields first, its members after, its variant part last, as Pascal has them
    first = 'public' if k in ('record', 'object', 'interface') or nd.get('fields') is not None else 'default'
    st = {'vis': first, 'mode': 'field'}

    def section(v):
        if v is not None and v != st['vis']:
            lines.append(ind + ' ' + v)
            st['vis'] = v
            st['mode'] = 'field'

    for f in nd.get('fields') or []:
        section(f.get('vis'))
        lines += render_fields([f], sub)
    for m in nd.members:
        section(m.get('vis'))
        if m.kind == 'field' and st['mode'] != 'field' and not m.get('cls'):
            lines.append(sub + 'var')
        if m.kind == 'field':
            st['mode'] = 'classvar' if m.get('cls') else 'field'
        elif m.kind in ('routine', 'property'):
            st['mode'] = 'field'
        else:
            st['mode'] = 'const' if m.kind == 'const' else 'type'
        lines += render_member(m, sub)
    if nd.get('variant') is not None:
        section(nd.variant.get('vis'))
        lines += render_variant(nd.variant, sub)
    lines.append(ind + 'end' + (' align ' + nd.alignclause if nd.get('alignclause') else ''))
    return '\n'.join(lines)


def render_const(c):
    s = c.name
    if c.type is not None:
        s += ': ' + (c.type if isinstance(c.type, str) else render_type_inline(c.type))
    s += ' = ' + c.value
    for h in c.get('hints') or []:
        s += ' ' + h
    return s + ';'


def render_typedecl(t, ind='  '):
    head = t.name + (t.get('generic') or '') + ' = '
    k = t.kind
    if k == 'forward':
        s = head + t.of
    elif k in ('record', 'object', 'class', 'interface', 'helper'):
        s = head + render_struct(t, ind)
    else:
        s = head + render_type_inline(t)
    for h in t.get('hints') or []:
        s += ' ' + h
    return s + ';'


def render_unit(u, comment=None):
    out = ['unit %s;' % u.name]
    if comment:
        out.append('{ %s }' % comment)
    out.append('interface')
    if u.uses:
        out.append('uses ' + ', '.join(u.uses) + ';')
    sect = None
    # the switches a type was declared under, as directives where they change: the snapshot reader sets them
    cur = {'scoped': False, 'minenum': 1, 'align': 8}
    for d in u.decls:
        want_sw = {}
        if d.kind == 'enum':
            want_sw = {'scoped': d.scoped, 'minenum': d.minenum}
        elif d.kind in ('record', 'object', 'class') and d.get('align') is not None:
            want_sw = {'align': d.align}
        for k, v in want_sw.items():
            if cur[k] != v:
                cur[k] = v
                out.append({'scoped': '{$SCOPEDENUMS %s}' % ('ON' if v else 'OFF'),
                            'minenum': '{$MINENUMSIZE %d}' % v, 'align': '{$ALIGN %d}' % v}[k])
        want = {'const': 'resourcestring' if d.get('resource') else 'const', 'var': 'var'}.get(d.kind)
        if d.kind not in ('const', 'var', 'routine'):
            want = 'type'
        if d.kind == 'routine':
            out.append(render_routine(d))
            sect = None
            continue
        if d.kind == 'property':
            out.extend(render_member(d, ''))
            sect = None
            continue
        if want != sect:
            out.append(want)
            sect = want
        if d.kind == 'const':
            out.append('  ' + render_const(d))
        elif d.kind == 'var':
            ty = d.type if isinstance(d.type, str) else render_type_inline(d.type)
            out.append('  %s: %s%s;' % (d.name, ty, (' = ' + d.value) if d.value else ''))
        else:
            out.append('  ' + render_typedecl(d, '  '))
    out.append('implementation')
    out.append('end.')
    return '\n'.join(out) + '\n'


# ------------------------------------------------------------------ entry points


def read_text(text, space=None, path='?', snapshot=False, name='?'):
    lx = Lexer(path, space, text=text, snapshot=snapshot)
    p = Parser(lx, name)
    return p.unit()


def read_file(path, space):
    return read_text(read_source(path), space, path)


def read_unit(name, space):
    path = space.find_unit(name)
    if path is None:
        raise FileNotFoundError('%s: no unit %s' % (space, name))
    return read_file(path, space)


if __name__ == '__main__':
    sp = _spaces.BY_NAME[sys.argv[1]]
    for n in sys.argv[2:]:
        u = read_unit(n, sp)
        sys.stdout.write(render_unit(u, '%s: %s' % (sp, sp.find_unit(n))))
        for e in u.errors:
            sys.stderr.write('ERROR %s:%d: %s\n' % e)
        for e in u.log:
            sys.stderr.write('note %s:%d: %s\n' % e)
