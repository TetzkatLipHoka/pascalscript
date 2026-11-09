"""Build a generated library in every space and load a script that calls each of its routines once.

Per space: a host compiles with the generated uPSC_x and uPSR_x, registers both sides, compiles a script that
calls every overload the space has (with variables of the parameters' types, so the script compiler picks that
very overload) under if False, and loads the bytecode, which needs each ImportName the compile side wrote to
be one the run time side registered.

    python build.py Math [space ...]
"""
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emit  # noqa: E402
import merge  # noqa: E402
import spaces  # noqa: E402

ROOT = emit.ROOT
NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win'

HOST = r'''program ck;
{$APPTYPE CONSOLE}
uses
  SysUtils, Classes, uPSUtils, uPSCompiler, uPSRuntime, %(c)s, %(r)s;

function OnUses(Sender: TPSPascalCompiler; const Name: tbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
  if Result then
    %(centry)s(Sender);
end;

var
  C: TPSPascalCompiler;
  X: TPSExec;
  D: TbtAnsiString;
  L: TStringList;
  i: Integer;
begin
  L := TStringList.Create;
  L.LoadFromFile('ck.ps');
  C := TPSPascalCompiler.Create;
  C.OnUses := OnUses;
  if not C.Compile(tbtString(L.Text)) then
  begin
    for i := 0 to C.MsgCount - 1 do
      WriteLn('COMPILE ', C.Msg[i].MessageToString);
    Halt(1);
  end;
  C.GetOutput(D);
  X := TPSExec.Create;
  %(rentry)s(X);
  if not X.LoadData(D) then
  begin
    WriteLn('LOAD ', TIFErrorToString(X.ExceptionCode, X.ExceptionString));
    Halt(2);
  end;
  if not X.RunScript then
  begin
    WriteLn('RUN ', TIFErrorToString(X.ExceptionCode, X.ExceptionString));
    Halt(3);
  end;
  WriteLn('OK');
end.
'''


CHOST = r'''program ck;
{$APPTYPE CONSOLE}
uses
  SysUtils, Classes, uPSUtils, uPSCompiler, uPSRuntime, %(units)s;

function OnUses(Sender: TPSPascalCompiler; const Name: tbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
  if Result then
  begin
%(centries)s
  end;
end;

var
  C: TPSPascalCompiler;
  X: TPSExec;
  I: TPSRuntimeClassImporter;
  D: TbtAnsiString;
  L: TStringList;
  k: Integer;
begin
  L := TStringList.Create;
  L.LoadFromFile('ck.ps');
  C := TPSPascalCompiler.Create;
  C.OnUses := OnUses;
  if not C.Compile(tbtString(L.Text)) then
  begin
    for k := 0 to C.MsgCount - 1 do
      WriteLn('COMPILE ', C.Msg[k].MessageToString);
    Halt(1);
  end;
  C.GetOutput(D);
  X := TPSExec.Create;
  I := TPSRuntimeClassImporter.Create;
%(rentries)s
  RegisterClassLibraryRuntime(X, I);
  if not X.LoadData(D) then
  begin
    WriteLn('LOAD ', TIFErrorToString(X.ExceptionCode, X.ExceptionString));
    Halt(2);
  end;
  if not X.RunScript then
  begin
    WriteLn('RUN ', TIFErrorToString(X.ExceptionCode, X.ExceptionString));
    Halt(3);
  end;
  WriteLn('OK');
end.
'''


def class_script(e, sp):
    """per class of the space a variable, and each member used once: a constructor called, a method called with a
    variable of each parameter's type, a property read and written"""
    uni = emit.unicode_in({sp.name})
    vars_, lines, n = {}, [], 0

    def var(t):
        return vars_.setdefault(t, 'v%d' % (len(vars_) + 1))
    for c in e.classes:
        if sp.name not in c.sset:
            continue
        o = var(c.name)
        for m in c.methods + c.props:
            if sp.name not in m.sset:
                continue
            d = m.d
            n += 1
            if m.kind == 'P':
                sub = '[%s]' % ', '.join(var(emit.script_type(p.type, uni)) for p in d.params) if d.params else ''
                t = var(emit.script_type(d.type, uni))
                if d.get('read'):
                    lines.append('    %s := %s.%s%s;' % (t, o, d.name, sub))
                if d.get('write'):
                    lines.append('    %s.%s%s := %s;' % (o, d.name, sub, t))
                continue
            args = []
            for p in d.params:
                if p.type is None:
                    args.append(var('string'))
                elif merge.norm(p.type) == 'arrayofconst':
                    args.append('[]')
                else:
                    args.append(var(emit.script_type(p.type, uni)))
            call = '%s%s' % (d.name, '(' + ', '.join(args) + ')' if args else '')
            if d.rkind == 'constructor':
                lines.append('    %s := %s.%s;' % (o, c.name, call))
            else:
                lines.append('    %s.%s;' % (o, call))
        if sp.name in c.stubs:
            n += 1
            lines.append('    %s := %s.Create;' % (o, c.name))
    out = []
    if vars_:
        out.append('var')
        out += ['  %s: %s;' % (v, t) for t, v in vars_.items()]
    out += ['begin', '  if False then', '  begin'] + lines + ['  end;', 'end.']
    return '\n'.join(out) + '\n', n


def script(e, sp):
    """a call of each routine of the space, with a variable of each parameter's type"""
    vars_, calls = {}, []
    for it in e.items:
        if it[0] != 'F' or sp.name not in it[2]:
            continue
        d = it[1]
        args = []
        for p in d.params:
            t = emit.bare(p.type) if p.type else 'Integer'
            if t.lower() == 'array of const':
                args.append('[]')
                continue
            v = vars_.setdefault(t, 'v%d' % (len(vars_) + 1))
            args.append(v)
        calls.append('    %s%s;' % (d.name, '(' + ', '.join(args) + ')' if args else ''))
    lines = []
    if vars_:
        lines.append('var')
        lines += ['  %s: %s;' % (v, t) for t, v in vars_.items()]
    lines += ['begin', '  if False then', '  begin'] + calls + ['  end;', 'end.']
    return '\n'.join(lines) + '\n', len(calls)


def run(cmd, cwd, timeout=900):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr).decode('latin-1')


def build(e, sp):
    lib = e.lib
    d = tempfile.mkdtemp(prefix='ck_%s_%s_' % (lib.unit, sp.name.replace('.', '_')))
    if lib.kind == 'classes':
        src, n = class_script(e, sp)
        libs = [emit.LIBS[x] for x in lib.deps] + [lib]
        host = CHOST % {'units': ', '.join(x.cfile + ', ' + x.rfile for x in libs),
                        'centries': '\n'.join('    %s(Sender%s);' % (x.centry, ', True' if x.name == 'Classes' else '')
                                              for x in libs),
                        'rentries': '\n'.join('  %s(I%s);' % (x.rentry, ', True' if x.name == 'Classes' else '')
                                              for x in libs)}
    else:
        src, n = script(e, sp)
        host = HOST % {'c': lib.cfile, 'r': lib.rfile, 'centry': lib.centry, 'rentry': lib.rentry}
    open(os.path.join(d, 'ck.ps'), 'w', encoding='utf-8').write(src)
    open(os.path.join(d, 'ck.dpr'), 'w').write(host)
    exe = os.path.join(d, 'ck.exe')
    if sp.family == 'delphi':
        if sp.ver in ('7', '2009'):
            for f in os.listdir(ROOT):
                if f.endswith(('.pas', '.inc')):
                    shutil.copy(os.path.join(ROOT, f), d)
            lib_ = '%s/%s/lib' % (spaces.DELPHI, sp.ver)
            cmd = ['%s/%s/bin/dcc32.exe' % (spaces.DELPHI, sp.ver), '-B', '-Q', '-U' + lib_, '-I' + lib_, '-R' + lib_]
            if sp.ver != '7':
                cmd.append('-DPS_NATIVESTRINGS')
            cmd.append('ck.dpr')
        else:
            dc = 'dcc32' if sp.plat == 'w32' else 'dcc64'
            lib_ = '%s/%s/lib/%s/release' % (spaces.DELPHI, sp.ver, 'win32' if dc == 'dcc32' else 'win64')
            cmd = ['%s/%s/bin/%s.exe' % (spaces.DELPHI, sp.ver, dc), '-B', '-Q', NS, '-I%s;%s' % (ROOT, lib_),
                   '-U%s;%s' % (ROOT, lib_), '-R' + lib_, '-DPS_NATIVESTRINGS', 'ck.dpr']
        rc, t = run(cmd, d)
    elif sp.plat == 'lx64':
        wd = '/mnt/' + d[0].lower() + d[2:].replace('\\', '/')
        root = '/mnt/' + ROOT[0].lower() + ROOT[2:].replace('\\', '/')
        rc, t = run(['wsl', '-e', 'bash', '-lc', "cd '%s' && ~/fpc/bin/fpc -Mdelphi -dPS_NATIVESTRINGS -Fu'%s' "
                     "-Fi'%s' -FU. -Fu'$HOME/fpc/lib/fpc/3.2.2/units/x86_64-linux/*' ck.dpr && ./ck" % (wd, root, root)],
                    d)
        ok = any(x.strip() == 'OK' for x in t.splitlines())
        return ok, n, t if not ok else ''
    else:
        extra = ['-Twin64', '-Px86_64'] if sp.plat == 'w64' else []
        # -FU: the units' .ppu go beside the program, not beside the sources
        rc, t = run([spaces.FPC_BIN, '-Mdelphi', '-dPS_NATIVESTRINGS', '-Fu' + ROOT, '-Fi' + ROOT, '-FU' + d] + extra +
                    ['ck.dpr'], d)
    if not os.path.isfile(exe):
        return False, n, t
    rc, out = run([exe], d)
    return rc == 0 and out.startswith('OK'), n, out if rc else ''


def main(argv):
    unit = argv[0]
    names = argv[1:] or [s.name for s in spaces.SPACES]
    e = emit.emitter(unit)
    e.collect()
    e.accept()
    bad = 0
    for s in names:
        sp = spaces.BY_NAME[s]
        ok, n, out = build(e, sp)
        print('%-12s %-8s %4d calls  %s' % (sp, unit, n, 'ok' if ok else 'FAILED'), flush=True)
        if not ok:
            bad += 1
            lines = [x for x in out.splitlines() if 'rror' in x or 'Fehler' in x or 'COMPILE' in x or 'LOAD' in x or
                     'Fatal' in x]
            print('\n'.join('    ' + x for x in (lines or out.splitlines())[:12]))
    return bad


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1:]) else 0)
