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
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'TestCases', 'tools'))
import emit  # noqa: E402
import merge  # noqa: E402
import spaces  # noqa: E402
import vclatoms  # noqa: E402

SRC = emit.SRC  # the engine's units
NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win'
VCL = {'Graphics', 'Menus', 'Controls', 'Forms', 'StdCtrls', 'ExtCtrls', 'Buttons', 'Grids', 'SynEdit', 'Mask', 'Dialogs'}


lcl_dirs = spaces.lcl_dirs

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
  %(lcl)sSysUtils, Classes, uPSUtils, uPSCompiler, uPSRuntime, %(units)s;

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
%(rroutines)s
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
                sub = '[%s]' % ', '.join(var(emit.renamed(m, emit.script_type(p.type, uni), 0)) for p in d.params) \
                    if d.params else ''
                t = var(emit.renamed(m, emit.script_type(d.type, uni), 0))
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
                    args.append(var(emit.renamed(m, emit.script_type(p.type, uni), 0)))
            call = '%s%s' % (d.name, '(' + ', '.join(args) + ')' if args else '')
            if d.rkind == 'constructor':
                lines.append('    %s := %s.%s;' % (o, c.name, call))
            else:
                lines.append('    %s.%s;' % (o, call))
        if sp.name in c.stubs:
            n += 1
            lines.append('    %s := %s.Create;' % (o, c.name))
    for it in e.items:
        if it[0] != 'F' or sp.name not in it[2]:
            continue
        d = it[1]
        args = ['[]' if p.type and merge.norm(p.type) == 'arrayofconst' else var(emit.bare(p.type) if p.type else 'Integer')
                for p in d.params]
        n += 1
        lines.append('    %s%s;' % (d.name, '(' + ', '.join(args) + ')' if args else ''))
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
    """exit code and output of cmd; a kill deletes the VCL atoms left, a program that ended by itself and left its own
    says so in the output (vclatoms.LEFT)"""
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    try:
        o, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        vclatoms.kill(p)
        return -1, 'TIMEOUT'
    return p.returncode, o.decode('latin-1') + vclatoms.check(p.pid)


def build(e, sp):
    """(ok, calls, output) of the library's host in space sp; its folder in %TEMP% stays only where it failed (a
    build of the VCL leaves some 5 MB, a round of all libraries in all spaces gigabytes)"""
    d = tempfile.mkdtemp(prefix='ck_%s_%s_' % (e.lib.unit, sp.name.replace('.', '_')))
    r = build_in(e, sp, d)
    if r[0]:
        shutil.rmtree(d, ignore_errors=True)
    return r


def build_in(e, sp, d):
    lib = e.lib
    if lib.kind == 'classes':
        src, n = class_script(e, sp)
        libs = [emit.LIBS[x] for x in lib.deps] + [lib]
        host = CHOST % {'units': ', '.join(x.cfile + ', ' + x.rfile for x in libs),
                        'centries': '\n'.join('    %s(Sender%s);' % (x.centry, ', True' if x.streams else '')
                                              for x in libs),
                        'rentries': '\n'.join('  %s(I%s);' % (x.rentry, ', True' if x.streams else '')
                                              for x in libs),
                        'rroutines': '  %s_Routines(X);' % lib.rentry if any(it[0] == 'F' for it in e.items) else '',
                        # the LCL's Forms makes its Application with the widgetset, which Interfaces registers
                        'lcl': '{$IFDEF FPC}Interfaces, {$ENDIF}' if lib.unit in VCL else ''}
    else:
        src, n = script(e, sp)
        host = HOST % {'c': lib.cfile, 'r': lib.rfile, 'centry': lib.centry, 'rentry': lib.rentry}
    open(os.path.join(d, 'ck.ps'), 'w', encoding='utf-8').write(src)
    open(os.path.join(d, 'ck.dpr'), 'w').write(host)
    exe = os.path.join(d, 'ck.exe')
    if sp.family == 'delphi':
        if sp.ver in ('7', '2009'):
            for f in os.listdir(SRC):
                if f.endswith(('.pas', '.inc')):
                    shutil.copy(os.path.join(SRC, f), d)
            lib_ = '%s/%s/lib' % (spaces.DELPHI, sp.ver)
            if lib.unit == 'SynEdit':
                lib_ = ';'.join([lib_] + spaces.synedit_dirs(sp))
            cmd = ['%s/%s/bin/dcc32.exe' % (spaces.DELPHI, sp.ver), '-B', '-Q', '-U' + lib_, '-I' + lib_, '-R' + lib_]
            if sp.ver != '7':
                cmd.append('-DPS_NATIVESTRINGS')
            cmd.append('ck.dpr')
        else:
            dc = 'dcc32' if sp.plat == 'w32' else 'dcc64'
            lib_ = '%s/%s/lib/%s/release' % (spaces.DELPHI, sp.ver, 'win32' if dc == 'dcc32' else 'win64')
            syn = ''.join(';' + x for x in spaces.synedit_dirs(sp)) if lib.unit == 'SynEdit' else ''
            cmd = ['%s/%s/bin/%s.exe' % (spaces.DELPHI, sp.ver, dc), '-B', '-Q', NS, '-I%s;%s%s' % (SRC, lib_, syn),
                   '-U%s;%s%s' % (SRC, lib_, syn), '-R' + lib_ + syn, '-DPS_NATIVESTRINGS', 'ck.dpr']
        rc, t = run(cmd, d)
    elif sp.plat == 'lx64':
        wd = '/mnt/' + d[0].lower() + d[2:].replace('\\', '/')
        root = '/mnt/' + SRC[0].lower() + SRC[2:].replace('\\', '/')
        lcl = ''.join(' -Fu"%s"' % x for x in lcl_dirs('lx64', '$HOME/lazarus')) if lib.unit in VCL else ''
        if lib.unit == 'SynEdit':
            lcl += ''.join(' -Fu"%s"' % x for x in spaces.synedit_units('lx64', '$HOME/lazarus'))
        # the LCL's before the packages': Free Vision (units/*/fv) has a Dialogs of its own; -FD: fpcres for
        # the LCL's resources
        rc, t = run(['wsl', '-e', 'bash', '-lc', "cd '%s' && ~/fpc/bin/fpc -Mdelphi -dPS_NATIVESTRINGS -Fu'%s' "
                     "-Fi'%s' -FU.%s -Fu\"$HOME/fpc/lib/fpc/3.2.2/units/x86_64-linux/*\" -FD$HOME/fpc/bin ck.dpr && ./ck"
                     % (wd, root, root, lcl)], d)
        ok = any(x.strip() == 'OK' for x in t.splitlines())
        return ok, n, t if not ok else ''
    else:
        extra = ['-Twin64', '-Px86_64'] if sp.plat == 'w64' else []
        if lib.unit in VCL:
            extra += ['-Fu' + x for x in lcl_dirs(sp.plat, spaces.LAZARUS)]
        if lib.unit == 'SynEdit':
            extra += ['-Fu' + x for x in spaces.synedit_units(sp.plat)]
        # -FU: the units' .ppu go beside the program, not beside the sources
        rc, t = run([spaces.FPC_BIN, '-Mdelphi', '-dPS_NATIVESTRINGS', '-Fu' + SRC, '-Fi' + SRC, '-FU' + d] + extra +
                    ['ck.dpr'], d)
    if not os.path.isfile(exe):
        return False, n, t
    rc, out = run([exe], d)
    ok = rc == 0 and out.startswith('OK') and vclatoms.LEFT not in out
    return ok, n, out if not ok else ''


def main(argv):
    sys.stdout.reconfigure(errors='replace')
    unit = argv[0]
    e = emit.emitter(unit)
    e.collect()
    e.accept()
    names = argv[1:] or [s.name for s in spaces.SPACES if s.name in e.universe]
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
