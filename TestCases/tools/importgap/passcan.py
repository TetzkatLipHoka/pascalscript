#!/usr/bin/env python3
"""passcan - approximate scanner for the INTERFACE section of Delphi units.

Measures what a Delphi unit declares publicly (consts, types, classes with
members, routines) and which of those constructs PascalScript cannot express
(generics, record methods, class references, anonymous methods, default
parameters, array of const, overloads, pointer parameters ...).

It is a token scanner, not a compiler.  Conditional compilation is evaluated
for a fixed 'Win32 desktop' define set; unknown {$IF ...} expressions count as
true (first branch wins).  Accuracy is documented in Docs/ImportAnalysis.

    python passcan.py <file.pas> [more files]      # prints a summary per unit
    import passcan; u = passcan.scan_file(path)    # dict, see scan_text()
"""
import re
import sys
import json

# ---------------------------------------------------------------- defines

DEFINES_D12 = {
    'MSWINDOWS', 'WIN32', 'CPU386', 'CPUX86', 'CPU32BITS', 'UNICODE',
    'CONDITIONALEXPRESSIONS', 'VER360', 'ASSEMBLER', 'NATIVECODE',
    'EXTERNALLINKER', 'LITTLE_ENDIAN', 'UNICODE', 'DELPHI', 'WIN32API',
    'AUTOREFCOUNT_OFF', 'DEBUG_OFF',
}
DEFINES_D7 = {
    'MSWINDOWS', 'WIN32', 'CPU386', 'CONDITIONALEXPRESSIONS', 'VER150',
    'DELPHI', 'LITTLE_ENDIAN',
}

_COMMENT_RE = re.compile(
    r"//[^\n]*|\(\*.*?\*\)|\{.*?\}|'(?:[^'\n]|'')*'", re.S)
_DIR_RE = re.compile(r'^[{(*]+\$\s*([A-Za-z]+)\s*(.*?)\s*[*)}]*$', re.S)


def _eval_if(expr, defines, cv):
    e = expr.strip()
    e = re.sub(r'(?i)\bdefined\s*\(\s*([A-Za-z_]\w*)\s*\)',
               lambda m: str(m.group(1).upper() in defines), e)
    e = re.sub(r'(?i)\bdeclared\s*\([^)]*\)', 'True', e)
    e = re.sub(r'(?i)\bsizeof\s*\([^)]*\)', '4', e)
    e = re.sub(r'(?i)\b(compilerversion|rtlversion)\b', str(cv), e)
    e = re.sub(r'(?i)\bnot\b', ' not ', e)
    e = re.sub(r'(?i)\band\b', ' and ', e)
    e = re.sub(r'(?i)\bor\b', ' or ', e)
    e = e.replace('<>', '!=')
    e = re.sub(r'(?<![<>!=])=(?!=)', '==', e)
    if re.search(r'[A-Za-z_]\w*', re.sub(r'\b(True|False|not|and|or)\b', '', e)):
        return True          # unknown identifier -> take the branch
    try:
        return bool(eval(e, {'__builtins__': {}}, {}))
    except Exception:
        return True


def strip_source(text, defines, cv, keep=False):
    """Remove comments, replace strings by STR, evaluate conditionals.
    keep=True: only evaluate conditionals (drop inactive blocks and the
    directive comments), leave comments and strings untouched."""
    out = []
    pos = 0
    local_def = set(defines)
    # stack of [parent_active, taken, active]
    stack = []

    def active():
        return not stack or stack[-1][2]

    for m in _COMMENT_RE.finditer(text):
        if active():
            out.append(text[pos:m.start()])
        pos = m.end()
        tok = m.group(0)
        if tok[0] == "'":
            if active():
                out.append(tok if keep else ' STR ')
            continue
        if tok[0] == '/':
            if active():
                out.append(tok if keep else ' ')
            continue
        d = _DIR_RE.match(tok)
        if not d:
            if active():
                out.append(tok if keep else ' ')
            continue
        name, arg = d.group(1).upper(), d.group(2)
        if name in ('IFDEF', 'IFNDEF', 'IF', 'IFOPT'):
            parent = active()
            if name == 'IFDEF':
                c = arg.strip().upper().split()[0] in local_def if arg.strip() else True
            elif name == 'IFNDEF':
                c = arg.strip().upper().split()[0] not in local_def if arg.strip() else True
            elif name == 'IFOPT':
                c = False
            else:
                c = _eval_if(arg, local_def, cv)
            c = bool(c) and parent
            stack.append([parent, c, c])
        elif name == 'ELSEIF':
            if stack:
                p, taken, _ = stack[-1]
                c = (not taken) and p and _eval_if(arg, local_def, cv)
                stack[-1] = [p, taken or c, c]
        elif name == 'ELSE':
            if stack:
                p, taken, _ = stack[-1]
                c = p and not taken
                stack[-1] = [p, True, c]
        elif name in ('ENDIF', 'IFEND'):
            if stack:
                stack.pop()
        elif name == 'DEFINE' and active():
            local_def.add(arg.strip().upper())
        elif name == 'UNDEF' and active():
            local_def.discard(arg.strip().upper())
        if active():
            out.append(' ')
    if active():
        out.append(text[pos:])
    return ''.join(out)


def cond_filter(text, defines=DEFINES_D12, cv=36.0):
    """Preprocess for tools that ignore {$IFDEF}: keep only the active branch."""
    return strip_source(text, defines, cv, keep=True)


# ---------------------------------------------------------------- tokens

_TOK_RE = re.compile(
    r"&?[A-Za-z_][A-Za-z0-9_]*|\d+\.\d+(?:[eE][+-]?\d+)?|\d+|\$[0-9A-Fa-f]+|"
    r"#\$?[0-9A-Fa-f]+|:=|<>|<=|>=|\.\.|\S")

DIRECTIVES = {
    'virtual', 'override', 'abstract', 'overload', 'reintroduce', 'static',
    'inline', 'dynamic', 'message', 'stdcall', 'cdecl', 'register', 'pascal',
    'safecall', 'deprecated', 'platform', 'experimental', 'library', 'final',
    'unsafe', 'varargs', 'external', 'delayed', 'forward', 'export', 'local',
    'assembler', 'noreturn', 'winapi'
}
VIS = {'private', 'protected', 'public', 'published', 'automated'}
ROUTINE_KW = {'function', 'procedure', 'constructor', 'destructor', 'operator'}


def tokenize(src):
    return [(t.lower().lstrip('&'), t.lstrip('&')) for t in _TOK_RE.findall(src)]


class Scanner:
    def __init__(self, toks):
        self.t = toks
        self.n = len(toks)
        self.unit = {'consts': [], 'types': [], 'routines': [], 'vars': 0,
                     'uses': []}

    # --- helpers
    def tk(self, i):
        return self.t[i][0] if i < self.n else ''

    def skip_balanced(self, i, open_, close):
        """i points at open_; return index after the matching close."""
        d = 0
        while i < self.n:
            x = self.tk(i)
            if x == open_:
                d += 1
            elif x == close:
                d -= 1
                if d == 0:
                    return i + 1
            i += 1
        return i

    def opens_end(self, i, prev):
        x = self.tk(i)
        if x == 'object':
            return prev != 'of'          # 'of object' is a method pointer
        if x in ('record', 'dispinterface'):
            return True
        if x == 'class':
            nx = self.tk(i + 1)
            if nx in ('of', 'function', 'procedure', 'property', 'var',
                      'constructor', 'destructor', 'operator', 'const', 'type',
                      ';'):
                return False
            return True
        if x == 'interface':
            return prev == '='
        return False

    def skip_stmt(self, i):
        """Advance to the token after the ';' that ends the statement."""
        d = 0
        prev = ''
        while i < self.n:
            x = self.tk(i)
            if x in ('(', '['):
                d += 1
            elif x in (')', ']'):
                d -= 1
            elif self.opens_end(i, prev):
                # class(Parent); is a forward declaration without end
                if x == 'class' and self.tk(i + 1) == '(':
                    j = self.skip_balanced(i + 1, '(', ')')
                    if self.tk(j) == ';':
                        i = j
                        continue
                if x == 'interface' and self.tk(i + 1) == ';':
                    pass
                else:
                    i = self.skip_block(i)
                    prev = 'end'
                    continue
            elif x == ';' and d <= 0:
                return i + 1
            elif x in ('implementation',) and d <= 0:
                return i
            prev = x
            i += 1
        return i

    def skip_block(self, i):
        """i at record/class/object/interface: skip to after matching end."""
        d = 0
        prev = ''
        while i < self.n:
            x = self.tk(i)
            if self.opens_end(i, prev):
                d += 1
            elif x == 'end':
                d -= 1
                if d == 0:
                    return i + 1
            prev = x
            i += 1
        return i

    # --- top level
    def run(self):
        i = 0
        while i < self.n and self.tk(i) != 'interface':
            i += 1
        i += 1
        section = None
        while i < self.n:
            x = self.tk(i)
            if x == 'implementation':
                break
            if x == 'uses':
                j = i + 1
                names = []
                cur = ''
                while j < self.n and self.tk(j) != ';':
                    x = self.tk(j)
                    if x == ',':
                        if cur:
                            names.append(cur)
                        cur = ''
                    elif x == '.':
                        cur += '.'
                    elif x in ('in', 'str'):
                        pass
                    else:
                        cur += self.t[j][1]
                    j += 1
                if cur:
                    names.append(cur)
                self.unit['uses'].extend(names)
                i = j + 1
                continue
            if x in ('const', 'resourcestring'):
                section = 'const'
                i += 1
                continue
            if x == 'type':
                section = 'type'
                i += 1
                continue
            if x in ('var', 'threadvar'):
                section = 'var'
                i += 1
                continue
            if x == 'exports':
                i = self.skip_stmt(i)
                continue
            if x == '[':
                i = self.skip_balanced(i, '[', ']')
                continue
            if x in ('function', 'procedure') or (
                    x == 'class' and self.tk(i + 1) in ROUTINE_KW):
                i, _ = self.parse_routine(i, None, 'public', top=True)
                section = None
                continue
            if section == 'const':
                i = self.const_entry(i, self.unit['consts'])
            elif section == 'var':
                j = self.skip_stmt(i)
                # count names before ':'
                k = i
                cnt = 1
                while k < j and self.tk(k) != ':':
                    if self.tk(k) == ',':
                        cnt += 1
                    k += 1
                self.unit['vars'] += cnt
                i = j
            elif section == 'type':
                i = self.type_entry(i, self.unit['types'], None)
            else:
                i += 1
        return self.unit

    def const_entry(self, i, sink):
        name = self.t[i][1] if i < self.n else ''
        j = self.skip_stmt(i)
        # typed or untyped: look for ':' before '=' at depth 0 (cheap)
        typed = False
        k = i + 1
        while k < j:
            if self.tk(k) == ':':
                typed = True
                break
            if self.tk(k) == '=':
                break
            k += 1
        sink.append({'name': name, 'typed': typed})
        return j

    # --- types
    def type_entry(self, i, sink, parent):
        name = self.t[i][1]
        i += 1
        generic = False
        gparams = 0
        if self.tk(i) == '<':
            generic = True
            d = 0
            gparams = 1
            while i < self.n:
                if self.tk(i) == '<':
                    d += 1
                elif self.tk(i) == '>':
                    d -= 1
                    if d == 0:
                        i += 1
                        break
                elif self.tk(i) == ',' and d == 1:
                    gparams += 1
                i += 1
        if self.tk(i) != '=':
            return self.skip_stmt(i)
        i += 1
        ent = {'name': name, 'kind': 'alias', 'generic': generic,
               'gparams': gparams, 'parent': parent, 'bases': [],
               'members': [], 'nested': []}
        while self.tk(i) in ('packed', 'type') and self.tk(i + 1) not in ('of',):
            if self.tk(i) == 'type':
                ent['strong'] = True
            i += 1
        x = self.tk(i)
        if x == 'class':
            nx = self.tk(i + 1)
            if nx == 'of':
                ent['kind'] = 'classref'
                sink.append(ent)
                return self.skip_stmt(i)
            j = i + 1
            if self.tk(j) in ('abstract', 'sealed'):
                j += 1
            if self.tk(j) == 'helper':
                ent['kind'] = 'helper'
                j += 1
            else:
                ent['kind'] = 'class'
            if self.tk(j) == '(':
                k = self.skip_balanced(j, '(', ')')
                ent['bases'] = [self.t[m][1] for m in range(j + 1, k - 1)
                                if self.tk(m) not in (',',)]
                j = k
            if self.tk(j) == 'for':        # class helper for X
                k = j + 1
                while self.tk(k) not in ('', ';') and self.tk(k) not in VIS and \
                        self.tk(k) not in ROUTINE_KW and self.tk(k) != 'end':
                    k += 1
                ent['bases'] = [self.t[j + 1][1]]
                j = k
            if self.tk(j) == ';':
                # `class;` is a forward declaration, `class(Parent);` is a
                # complete class without members of its own (EAbort ...)
                if not ent['bases']:
                    ent['kind'] = 'forward'
                sink.append(ent)
                return j + 1
            j = self.parse_body(j, ent, 'class')
            sink.append(ent)
            return self.skip_after_end(j)
        if x in ('record', 'object'):
            ent['kind'] = 'record' if x == 'record' else 'object'
            j = i + 1
            if self.tk(j) == 'helper':
                ent['kind'] = 'helper'
                j += 1
                if self.tk(j) == 'for':
                    ent['bases'] = [self.t[j + 1][1]]
                    j += 2
            j = self.parse_body(j, ent, 'record')
            sink.append(ent)
            return self.skip_after_end(j)
        if x in ('interface', 'dispinterface'):
            ent['kind'] = 'interface'
            j = i + 1
            if self.tk(j) == '(':
                k = self.skip_balanced(j, '(', ')')
                ent['bases'] = [self.t[m][1] for m in range(j + 1, k - 1)
                                if self.tk(m) not in (',',)]
                j = k
            if self.tk(j) == ';':
                ent['kind'] = 'forward'
                sink.append(ent)
                return j + 1
            if self.tk(j) == '[':           # GUID
                j = self.skip_balanced(j, '[', ']')
            j = self.parse_body(j, ent, 'interface')
            sink.append(ent)
            return self.skip_after_end(j)
        if x == '(':
            k = self.skip_balanced(i, '(', ')')
            cnt = 1
            d = 0
            for m in range(i + 1, k - 1):
                if self.tk(m) == '(':
                    d += 1
                elif self.tk(m) == ')':
                    d -= 1
                elif self.tk(m) == ',' and d == 0:
                    cnt += 1
            ent['kind'] = 'enum'
            ent['items'] = cnt
            ent['explicit'] = any(self.tk(m) == '=' for m in range(i + 1, k - 1))
            sink.append(ent)
            return self.skip_stmt(k)
        if x == 'set':
            ent['kind'] = 'set'
        elif x == 'array':
            ent['kind'] = 'array'
        elif x == '^':
            ent['kind'] = 'pointer'
        elif x == 'reference':
            ent['kind'] = 'anonmethod'
        elif x in ('procedure', 'function'):
            ent['kind'] = 'proctype'
            j = self.skip_stmt(i)
            ent['ofobject'] = any(self.tk(m) == 'object' for m in range(i, j))
            sink.append(ent)
            return self.absorb_directives(j)
        elif x == 'file':
            ent['kind'] = 'file'
        j = self.skip_stmt(i)
        if ent['kind'] == 'alias':
            d = 0
            for m in range(i, j):
                if self.tk(m) in ('(', '['):
                    d += 1
                elif self.tk(m) in (')', ']'):
                    d -= 1
                elif self.tk(m) == '..' and d == 0:
                    ent['subrange'] = True
        sink.append(ent)
        return j

    def skip_after_end(self, j):
        # j at 'end' (or beyond); skip 'end' and trailing ';' / directives
        if self.tk(j) == 'end':
            j += 1
        if self.tk(j) == 'align':         # 'end align 8' rare
            j = self.skip_stmt(j)
        elif self.tk(j) == ';':
            j += 1
        return j

    def absorb_directives(self, j):
        while self.tk(j) in DIRECTIVES or (self.tk(j) == 'name' and False):
            j = self.skip_stmt(j)
        return j

    def parse_body(self, i, ent, kind):
        """Parse members until the matching 'end'; returns index of 'end'."""
        vis = 'public' if kind in ('record', 'interface') else 'default'
        members = ent['members']
        mode = None            # None | 'field' | 'const' | 'type'
        is_class = False
        while i < self.n:
            x = self.tk(i)
            if x == 'end':
                return i
            if x == 'implementation':
                return i
            if x == 'strict':
                vis = 'strict ' + self.tk(i + 1)
                i += 2
                mode = None
                continue
            if x in VIS:
                vis = x
                i += 1
                mode = None
                continue
            if x == '[':
                i = self.skip_balanced(i, '[', ']')
                continue
            if x == 'case' and kind == 'record':
                # variant part: skip to 'of', then members until 'end'
                j = i
                while self.tk(j) not in ('of', 'end', ''):
                    j += 1
                i = j + 1
                ent['variant'] = True
                mode = 'variantfield'
                continue
            if x == 'class' and self.tk(i + 1) in ROUTINE_KW | {'property', 'var', 'const', 'type'}:
                is_class = True
                i += 1
                continue
            if x in ROUTINE_KW:
                i, r = self.parse_routine(i, ent, vis, is_class=is_class)
                if r and r['k'] == 'operator':
                    ent['has_operators'] = True
                if r and ent['kind'] in ('record',):
                    ent['has_methods'] = True
                is_class = False
                mode = None
                continue
            if x == 'property':
                i = self.parse_property(i, ent, vis, is_class)
                is_class = False
                mode = None
                continue
            if x == 'var':
                mode = 'field'
                i += 1
                continue
            if x == 'const':
                mode = 'const'
                i += 1
                continue
            if x == 'type':
                mode = 'type'
                i += 1
                continue
            if mode == 'const':
                i = self.const_entry(i, ent.setdefault('consts', []))
                continue
            if mode == 'type':
                i = self.type_entry(i, ent['nested'], ent['name'])
                continue
            if mode == 'variantfield':
                if x in ('(', ')', ';'):
                    i += 1
                    continue
            # field declaration
            j = self.skip_stmt(i)
            cnt = 1
            k = i
            while k < j and self.tk(k) != ':':
                if self.tk(k) == ',':
                    cnt += 1
                k += 1
            for m in range(cnt):
                members.append({'k': 'field', 'vis': vis, 'name': self.t[i][1] if m == 0 else '?',
                                'static': is_class})
            is_class = False
            i = j
        return i

    def parse_routine(self, i, owner, vis, is_class=False, top=False):
        if self.tk(i) == 'class':
            is_class = True
            i += 1
        kind = self.tk(i)
        i += 1
        # name, possibly Class.Name (not in interface) or operator symbol
        name = self.t[i][1] if i < self.n else ''
        i += 1
        while self.tk(i) == '.':
            name = self.t[i + 1][1]
            i += 2
        r = {'k': kind, 'vis': vis, 'name': name, 'static': is_class,
             'generic': False, 'params': 0, 'default': False,
             'aoc': False, 'openarr': False, 'ptr': False, 'anon': False,
             'dirs': [], 'result': None, 'varparams': 0}
        if self.tk(i) == '<':
            r['generic'] = True
            i = self.skip_balanced(i, '<', '>')
        ptxt = []
        if self.tk(i) == '(':
            j = self.skip_balanced(i, '(', ')')
            ptxt = [self.t[m] for m in range(i + 1, j - 1)]
            i = j
        res = []
        if self.tk(i) == ':':
            i += 1
            while i < self.n and self.tk(i) != ';':
                res.append(self.t[i])
                i += 1
        if self.tk(i) == ';':
            i += 1
        # analyse params
        if ptxt:
            d = 0
            groups = 1
            for idx, (lw, _) in enumerate(ptxt):
                if lw in ('(', '['):
                    d += 1
                elif lw in (')', ']'):
                    d -= 1
                elif lw == ';' and d == 0:
                    groups += 1
                elif lw == '=' and d == 0:
                    r['default'] = True
                elif lw in ('var', 'out') and (idx == 0 or ptxt[idx - 1][0] in (';', '(')):
                    r['varparams'] += 1
            # parameter count = identifiers before ':' in each group
            names = 0
            cur = ptxt
            seg = []
            segs = []
            d = 0
            for lw, o in cur:
                if lw in ('(', '['):
                    d += 1
                elif lw in (')', ']'):
                    d -= 1
                if lw == ';' and d == 0:
                    segs.append(seg)
                    seg = []
                else:
                    seg.append((lw, o))
            segs.append(seg)
            for sg in segs:
                n = 1
                for lw, _ in sg:
                    if lw == ':':
                        break
                    if lw == ',':
                        n += 1
                names += n
            r['params'] = names
            joined = ' '.join(lw for lw, _ in ptxt)
            r['aoc'] = bool(re.search(r'\barray of const\b', joined))
            r['openarr'] = bool(re.search(r'\barray of\b', joined)) and not r['aoc'] \
                or bool(re.search(r'\barray of const\b.*\barray of (?!const)', joined))
            r['anon'] = 'reference' in joined
            r['ptr'] = bool(re.search(r'\^|\bpointer\b|\bp[a-z]\w*\b', joined)) and \
                bool(re.search(r'\^|\bpointer\b|\bp(?:ansi|wide|unicode|char|byte|integer|word|'
                               r'cardinal|int64|double|single|dword|longint|longword|boolean|'
                               r'smallint|shortint|uint64|nativeint|nativeuint|pointer|'
                               r'security|point|rect|msg|\w*info|\w*struct)\w*\b', joined))
        if res:
            rj = ' '.join(lw for lw, _ in res)
            r['result'] = ' '.join(o for _, o in res)
            if re.search(r'^p[a-z]|\^|\bpointer\b', rj):
                r['ptr_result'] = True
        # directives
        while self.tk(i) in DIRECTIVES:
            d0 = self.tk(i)
            r['dirs'].append(d0)
            i = self.skip_stmt(i)
        if top:
            self.unit['routines'].append(r)
        elif owner is not None:
            owner['members'].append(r)
        return i, r

    def parse_property(self, i, owner, vis, is_class):
        i += 1
        name = self.t[i][1] if i < self.n else ''
        i += 1
        p = {'k': 'property', 'vis': vis, 'name': name, 'static': is_class,
             'indexed': False, 'default': False, 'type': None}
        if self.tk(i) == '[':
            p['indexed'] = True
            i = self.skip_balanced(i, '[', ']')
        if self.tk(i) == ':':
            p['type'] = self.t[i + 1][1] if i + 1 < self.n else None
        j = self.skip_stmt(i)
        # property redeclaration (no type) allowed
        if self.tk(j) == 'default' and self.tk(j + 1) == ';':
            p['default'] = True
            j += 2
        owner['members'].append(p)
        return j


# ------------------------------------------------------------ public API

def scan_text(text, defines=DEFINES_D12, cv=36.0, name='?'):
    src = strip_source(text, defines, cv)
    sc = Scanner(tokenize(src))
    u = sc.run()
    u['name'] = name
    u['lines'] = text.count('\n') + 1
    return u


def read_text(path):
    raw = open(path, 'rb').read()
    for enc in ('utf-8-sig', 'cp1252'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode('latin-1')


def scan_file(path, defines=DEFINES_D12, cv=36.0):
    import os
    nm = os.path.splitext(os.path.basename(path))[0]
    return scan_text(read_text(path), defines, cv, nm)


def summarize(u):
    """Flatten a scanned unit into counters (for the inventory tables)."""
    types = []

    def walk(ts):
        for t in ts:
            types.append(t)
            walk(t.get('nested', []))
    walk(u['types'])
    s = {
        'lines': u['lines'], 'consts': len(u['consts']), 'vars': u['vars'],
        'routines': len(u['routines']),
        'ext_routines': sum(1 for r in u['routines'] if 'external' in r['dirs']),
        'types': len(types),
    }
    kinds = {}
    for t in types:
        kinds[t['kind']] = kinds.get(t['kind'], 0) + 1
    s['kinds'] = kinds
    members = [m for t in types for m in t['members']]
    pub = [m for m in members if m['vis'] in ('public', 'published', 'default')]
    s['members'] = len(members)
    s['members_pub'] = len(pub)
    s['methods_pub'] = sum(1 for m in pub if m['k'] in ROUTINE_KW)
    s['props_pub'] = sum(1 for m in pub if m['k'] == 'property')
    s['fields_pub'] = sum(1 for m in pub if m['k'] == 'field')
    # PascalScript-hostile constructs
    allr = u['routines'] + [m for m in members if m['k'] in ROUTINE_KW]
    s['generic_types'] = sum(1 for t in types if t['generic'])
    s['generic_routines'] = sum(1 for r in allr if r['generic'])
    s['classref'] = kinds.get('classref', 0)
    s['anonmethod_types'] = kinds.get('anonmethod', 0)
    s['anon_params'] = sum(1 for r in allr if r['anon'])
    s['record_methods'] = sum(1 for t in types if t['kind'] == 'record' and t.get('has_methods'))
    s['record_ops'] = sum(1 for t in types if t.get('has_operators'))
    s['helpers'] = kinds.get('helper', 0)
    s['aoc'] = sum(1 for r in allr if r['aoc'])
    s['default_params'] = sum(1 for r in allr if r['default'])
    s['ptr_params'] = sum(1 for r in allr if r['ptr'])
    s['inline'] = sum(1 for r in allr if 'inline' in r['dirs'])
    # overloads: same (owner, name) more than once
    from collections import Counter
    c = Counter(r['name'].lower() for r in u['routines'])
    s['overload_routines'] = sum(v for v in c.values() if v > 1)
    s['overload_names'] = sum(1 for v in c.values() if v > 1)
    ov = 0
    for t in types:
        cc = Counter(m['name'].lower() for m in t['members'] if m['k'] in ROUTINE_KW)
        ov += sum(v for v in cc.values() if v > 1)
    s['overload_methods'] = ov
    # additional language-feature counters (for the PascalScript limits table)
    allm = [m for t in types for m in t['members'] if m['k'] in ROUTINE_KW]
    s['static_methods'] = sum(1 for m in allm if m.get('static')) +         sum(1 for r in u['routines'] if r.get('static'))
    s['static_props'] = sum(1 for m in members if m['k'] == 'property' and m.get('static'))
    s['class_fields'] = sum(1 for m in members if m['k'] == 'field' and m.get('static'))
    s['enums'] = kinds.get('enum', 0)
    s['enum_explicit'] = sum(1 for t in types if t['kind'] == 'enum' and t.get('explicit'))
    s['subrange'] = sum(1 for t in types if t.get('subrange'))
    s['variant_records'] = sum(1 for t in types if t.get('variant'))
    s['records'] = kinds.get('record', 0)
    s['nested_types'] = sum(len(t.get('nested', [])) for t in types)
    s['interfaces'] = kinds.get('interface', 0)
    s['classes'] = kinds.get('class', 0)
    s['events'] = sum(1 for t in types if t['kind'] == 'proctype' and t.get('ofobject'))
    s['proctypes'] = kinds.get('proctype', 0)
    s['pointer_types'] = kinds.get('pointer', 0)
    s['exception_classes'] = sum(1 for t in types if t['kind'] == 'class' and
                                 any(b.lower() in ('exception',) or (b[:1] == 'E' and b[1:2].isupper()) for b in t['bases']))
    s['methods_all'] = len(allm) + len(u['routines'])
    s['props_all'] = s['props_pub']
    return s


if __name__ == '__main__':
    for p in sys.argv[1:]:
        u = scan_file(p)
        print(json.dumps({'unit': u['name'], **summarize(u)}, indent=1))
