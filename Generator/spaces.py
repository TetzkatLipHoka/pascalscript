"""The version spaces of the import model: one compiler, one platform, its sources.

A space is what one build of a host sees: Delphi 7 ... 13.2 on Win32 and, from XE2 on, Win64; FPC 3.2.2 on
Win32, Win64 and Linux x86_64. Each has its own predefined symbols (measured by predef.py into
predef/<space>.txt), its CompilerVersion and the folders its units' sources are in.
"""
import glob
import os

# where the compilers are; each can be moved with an environment variable
DELPHI = os.environ.get('PS_DELPHI', 'C:/Delphi')  # <DELPHI>/<version>/bin, lib, source
FPC = os.environ.get('PS_FPC', 'C:/FPC/3.2.2')  # Free Pascal for Windows: bin/i386-Win32, units, src
FPC_SRC = FPC + '/src/fpc-3.2.2'
# Free Pascal's VCL: the LCL of Lazarus 4.8 (its units built for each FPC space: lazbuild-free, see README)
LAZARUS = os.environ.get('PS_LAZARUS', 'C:/Lazarus/4.8/src/lazarus')
FPC_BIN = FPC + '/bin/i386-Win32/fpc.exe'
# SynEdit, a library of its own per line: the classic one for Delphi 7 and 2009, the maintained fork (VSoft) from 10,
# Lazarus' for Free Pascal; the two Delphi lines as committed (a git archive of each tree, the commit in the name)
SYNEDIT_CLASSIC = os.environ.get('PS_SYNEDIT_CLASSIC', 'C:/SynEdit/classic-7794c59')
SYNEDIT_VSOFT = os.environ.get('PS_SYNEDIT_VSOFT', 'C:/SynEdit/vsoft-3f64367')


def synedit_dirs(sp):
    """the sources of a space's SynEdit, after the compiler's own: a unit of both is the compiler's"""
    if sp.family == 'fpc':
        return [os.path.join(LAZARUS, d) for d in ('components/synedit', 'components/lazedit')]
    if sp.ver in ('7', '2009'):
        return [os.path.join(SYNEDIT_CLASSIC, d) for d in ('Source', 'Source/Highlighters')]
    return [os.path.join(SYNEDIT_VSOFT, d) for d in ('Source', 'Source/Highlighters')]


def synedit_units(plat, root=LAZARUS, ws=None):
    """Free Pascal: Lazarus' LazEdit and SynEdit built for a platform (make in each, README), with a widgetset"""
    t = {'w32': 'i386-win32', 'w64': 'x86_64-win64', 'lx64': 'x86_64-linux'}[plat]
    ws = ws or ('nogui' if plat == 'lx64' else 'win32')
    return ['%s/components/lazedit/lib/%s' % (root, t), '%s/components/synedit/units/%s/%s' % (root, t, ws)]


def lcl_dirs(plat, root=LAZARUS):
    """the LCL's built units for a Free Pascal platform (w32, w64, lx64): lazbuild-free, make in each part (README)"""
    t = {'w32': 'i386-win32', 'w64': 'x86_64-win64', 'lx64': 'x86_64-linux'}[plat]
    ws = 'nogui' if plat == 'lx64' else 'win32'
    return ['%s/lcl/units/%s' % (root, t), '%s/lcl/units/%s/%s' % (root, t, ws), '%s/components/lazutils/lib/%s' % (root, t),
            '%s/components/freetype/lib/%s' % (root, t), '%s/packager/units/%s' % (root, t)]


def src(tree):
    """the folder of a tree's engine units and includes: <tree>/Source (upstream's layout), else the tree itself (an
    old flat tree)"""
    s = os.path.join(tree, 'Source')
    return s if os.path.isdir(s) else tree


def src_units(tree):
    """a tree's engine unit path, ';'-separated (dcc -U, fpc -Fu): src(tree) and its ThirdParty (uPSI_Dialogs,
    uPSI_Registry), where there is one"""
    t = os.path.join(src(tree), 'ThirdParty')
    return src(tree) + ';' + t if os.path.isdir(t) else src(tree)


HERE = os.path.dirname(os.path.abspath(__file__))

# Free Pascal's folders a late library's unit is found in, which the search had not before (fcl-registry's registry):
# a unit of them is none to the libraries before that one (emit.late_root_spaces)
LATE_ROOTS = ['packages/fcl-registry/src']

# the namespaces a unit's short name is found under (System.SysUtils is SysUtils)
PREFIXES = ('System.Win.', 'System.', 'Winapi.', 'Vcl.', 'Data.', 'Soap.', 'Xml.', 'Web.')


class Space:
    def __init__(self, name, family, ver, cv, plat):
        self.name = name          # d13.2-w64, fpc-lx64
        self.family = family      # delphi | fpc
        self.ver = ver            # 13.2, 3.2.2
        self.cv = cv              # CompilerVersion (FPC: None)
        self.plat = plat          # w32 | w64 | lx64
        self._files = None

    def __repr__(self):
        return self.name

    # --- sources
    def roots(self):
        if self.family == 'fpc':
            r = FPC_SRC
            osdir = {'w32': ['win', 'win32', 'win/wininc'], 'w64': ['win', 'win64', 'win/wininc'],
                     'lx64': ['unix', 'linux', 'linux/x86_64']}[self.plat]
            cpu = {'w32': 'i386', 'w64': 'x86_64', 'lx64': 'x86_64'}[self.plat]
            dirs = ['rtl/' + d for d in osdir] + ['rtl/' + cpu, 'rtl/inc', 'rtl/objpas', 'rtl/objpas/sysutils',
                                                   'rtl/objpas/classes', 'rtl/' + cpu.replace('i386', 'x86'),
                                                   'packages/rtl-objpas/src/inc', 'packages/fcl-base/src',
                                                   'packages/fcl-db/src/base', 'packages/rtl-extra/src/inc'] + LATE_ROOTS
            if self.plat != 'lx64':
                dirs += ['packages/winunits-base/src', 'packages/rtl-objpas/src/win']
            else:
                dirs += ['packages/rtl-objpas/src/unix']
            # what the LCL's interfaces use: FPImage, FPCanvas ..., ZStream, Process (not PasJPEG: no member names
            # its types, and the reader trips in jdmarker)
            dirs += ['packages/fcl-image/src', 'packages/paszlib/src', 'packages/fcl-process/src',
                     'packages/fcl-process/src/' + ('unix' if self.plat == 'lx64' else 'win'), 'packages/fcl-xml/src',
                     'packages/chm/src']
            # after the RTL's: a unit of both is the RTL's (the LCL's Messages is Linux' only one)
            laz = ['lcl', 'lcl/widgetset', 'lcl/include', 'components/lazutils']
            if self.plat == 'lx64':
                laz.append('lcl/nonwin32')
            return [os.path.join(r, d) for d in dirs] + [os.path.join(LAZARUS, d) for d in laz] + synedit_dirs(self)
        r = os.path.join(DELPHI, self.ver, 'source')
        if self.ver == '7':
            subs = ['RTL/Win', 'RTL/Sys', 'RTL/Common', 'VCL']
        elif self.ver == '2009':
            subs = ['Win32/rtl/win', 'Win32/rtl/sys', 'Win32/rtl/common', 'Win32/vcl', 'Win32/db']
        else:
            subs = ['rtl/win', 'rtl/sys', 'rtl/common', 'vcl', 'data']
        return [os.path.join(r, s) for s in subs] + synedit_dirs(self)

    def files(self):
        """short unit name (lower case) -> path; the first root wins, so a platform's folder before common."""
        if self._files is None:
            self._files = {}
            for d in self.roots():
                for f in sorted(glob.glob(os.path.join(d, '*.pas')) + glob.glob(os.path.join(d, '*.pp'))):
                    self._files.setdefault(short(os.path.splitext(os.path.basename(f))[0]).lower(), f)
        return self._files

    def find_unit(self, name):
        return self.files().get(short(name).lower())

    def find_include(self, name, here):
        """{$I name} from the file in folder here: that folder first, then the space's folders."""
        cands = [name] if os.path.splitext(name)[1] else [name, name + '.inc', name + '.pp', name + '.pas']
        for d in [here] + self.roots():
            for c in cands:
                p = os.path.join(d, c)
                if os.path.isfile(p):
                    return p
                # FPC's includes are lower case, Delphi's sources mixed
                if os.path.isdir(d):
                    for e in os.listdir(d):
                        if e.lower() == c.lower():
                            return os.path.join(d, e)
        return None

    # --- predefined symbols, measured
    def predef_path(self):
        return os.path.join(HERE, 'predef', self.name + '.txt')

    def predefined(self):
        """(defined symbols, names System declares, {type: SizeOf}, {IFOPT letter: on}), all upper case, as
        predef.py measured them"""
        defs, decl, sizes, opts = set(), set(), {}, {}
        for line in open(self.predef_path(), encoding='utf-8'):
            w = line.split()
            if not w:
                continue
            if w[0] == 'opt':
                opts[w[1][0]] = w[1][1] == '+'
            elif w[0] == 'declared':
                decl.add(w[1])
            elif w[0] == 'size':
                sizes[w[1]] = int(w[2])
            else:
                defs.add(w[0])
        return defs, decl, sizes, opts


def short(name):
    for p in PREFIXES:
        if name.lower().startswith(p.lower()):
            return name[len(p):]
    return name


def _all():
    out = [Space('d7-w32', 'delphi', '7', 15.0, 'w32'), Space('d2009-w32', 'delphi', '2009', 20.0, 'w32')]
    for ver, cv in [('10', 30.0), ('10.1', 31.0), ('10.2', 32.0), ('10.3', 33.0), ('10.4', 34.0),
                    ('11.3', 35.0), ('12.3', 36.0), ('13.2', 37.0)]:
        for plat in ('w32', 'w64'):
            out.append(Space('d%s-%s' % (ver, plat), 'delphi', ver, cv, plat))
    for plat in ('w32', 'w64', 'lx64'):
        out.append(Space('fpc-' + plat, 'fpc', '3.2.2', None, plat))
    return out


SPACES = _all()
BY_NAME = {s.name: s for s in SPACES}
