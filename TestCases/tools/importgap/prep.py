#!/usr/bin/env python3
"""prep.py - mechanical source rewrites that let the 2004-era unit importer
(ParserU) read newer Delphi syntax.  Each pass targets one measured error
class of the importer; passes are independent and meant to be switched on
one by one so their effect can be measured.

Each pass: text -> text.  The unit semantic is NOT kept for what is dropped
(attributes, class vars, deprecated markers ...) - the importer ignores it
anyway or would not survive it.
"""
import re

BS = chr(92)


def _protect_uses(text):
    """Cut out uses clauses so later passes do not touch dotted unit names."""
    store = []

    def keep(m):
        store.append(m.group(0))
        return '@@USES%d@@' % (len(store) - 1)
    t = re.sub(r'(?is)' + BS + 'buses' + BS + 's[^;]*;', keep, text)
    return t, store


def _restore_uses(text, store):
    for i, s in enumerate(store):
        text = text.replace('@@USES%d@@' % i, s)
    return text


def fields(text):
    """`A, B: T;` -> `A: T; B: T;` (importer: 'Expecting :' at field lists)."""
    pat = re.compile(r'^(' + BS + 's*)([A-Za-z_]' + BS + 'w*(?:' + BS + 's*,' + BS + 's*[A-Za-z_]' +
                     BS + 'w*)+)' + BS + 's*:' + BS + 's*([^;=()]+;' + BS + 's*(?://.*)?)$')
    out = []
    for line in text.split('\n'):
        m = pat.match(line.rstrip('\r'))
        if m and not line.lstrip().lower().startswith(('uses', 'const', 'type', 'var ')):
            for n in re.split(BS + 's*,' + BS + 's*', m.group(2)):
                out.append('%s%s: %s' % (m.group(1), n, m.group(3)))
        else:
            out.append(line)
    return '\n'.join(out)


UNIT_NAMES = set()      # filled by the caller with the short names of known units


def qualified(text):
    """System.PLongint / UITypes.TImageIndex -> PLongint (the importer cannot read
    unit-qualified identifiers)."""
    t, st = _protect_uses(text)
    names = {'System', 'Windows', 'SysUtils', 'Classes', 'Types', 'Variants', 'Controls', 'Graphics',
             'Forms', 'Messages', 'ActiveX', 'Winsock', 'CommCtrl', 'RTLConsts', 'TypInfo'} | UNIT_NAMES
    names = sorted((n for n in names if n and '.' not in n), key=len, reverse=True)
    t = re.sub(BS + 'b(?:' + '|'.join(re.escape(n) for n in names) + ')' + BS + '.(?=[A-Za-z_])', '', t,
               flags=re.I)
    return _restore_uses(t, st)


def attributes(text):
    """Drop attribute lines and inline [weak]-style attributes."""
    t = re.sub(r'(?m)^' + BS + 's*' + BS + '[[A-Za-z_][^' + BS + ']]*' + BS + ']' + BS + 's*$', '', text)
    t = re.sub(BS + '[(?:weak|unsafe|ref|volatile|Weak|Unsafe|Ref|Volatile)' + BS + ']' + BS + 's*', '', t)
    return t


def packed(text):
    """`packed record/array/set` -> without `packed` (importer: Expecting ';' but record)."""
    return re.sub(r'(?i)' + BS + 'bpacked' + BS + 's+(?=record|array|set|object|class)', '', text)


def resourcestring(text):
    return re.sub(r'(?im)^resourcestring' + BS + 'b', 'const', text)


def strict(text):
    return re.sub(r'(?i)' + BS + 'bstrict' + BS + 's+(private|protected)', r'\1', text)


def classmembers(text):
    """Drop single-line `class var/property/constructor/destructor/operator` members."""
    return re.sub(r'(?im)^' + BS + 's*class' + BS + 's+(?:var|property|constructor|destructor|operator)'
                  + BS + 'b[^;' + BS + 'n]*;[^' + BS + 'n]*$', '', text)


def directives(text):
    """deprecated/platform/experimental/inline/unsafe markers after routines."""
    t = re.sub(r"(?i);" + BS + "s*(?:deprecated(?:" + BS + "s+'[^']*')?|platform|experimental|inline|unsafe|delayed)"
               + BS + "s*(?=;)", '', text)
    return t


PASSES = [('packed', packed), ('fields', fields), ('qualified', qualified), ('attributes', attributes),
          ('resourcestring', resourcestring), ('strict', strict),
          ('classmembers', classmembers), ('directives', directives)]


def apply_all(text, names=None):
    for n, f in PASSES:
        if names is None or n in names:
            text = f(text)
    return text
