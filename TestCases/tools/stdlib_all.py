r"""uPSStdLib with PS_STDLIB_ALL, built and run in every space (the MegaSuite builds it without the PS_STDLIB_*
defines): a script uses Mask, Dialogs, Registry (Windows only) and IniFiles through StdLibRegisterUses and
StdLibRegisterRuntime alone, and its result must equal the same calls made natively. No window opens; the
registry is only read (HKEY_CURRENT_USER\Software).

usage: python TestCases/tools/stdlib_all.py <tree> [filter]     (filter: part of a space's tag, e.g. 13.2-w64)
A space's folder in %TEMP% (stdall_*) stays only where it failed. fpc-lx64 builds in WSL with Free Pascal and
Lazarus in $HOME/fpc and $HOME/lazarus (the LCL's nogui widgetset), as Generator/build.py does."""
import os, shutil, subprocess, sys, tempfile
TREE = os.path.abspath(sys.argv[1])
FLT = sys.argv[2] if len(sys.argv) > 2 else ''
sys.path.insert(0, os.path.join(TREE, 'Generator'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spaces, vclatoms  # noqa: E402

SRC = spaces.src(TREE)
NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win'

HOST = r"""program ck;
{$APPTYPE CONSOLE}
{$IFDEF FPC}{$MODE DELPHI}{$ENDIF}
uses
  {$IFDEF FPC}Interfaces, {$ENDIF}SysUtils, Classes, Forms, Dialogs, {$IFDEF MSWINDOWS}Registry, {$ENDIF}IniFiles,
  {$IFDEF FPC}MaskEdit{$ELSE}MaskUtils{$ENDIF},
  uPSUtils, uPSCompiler, uPSRuntime, uPSStdLib;

var
  Res: string;

procedure WriteOut(const s: string);
begin
  Res := s;
end;

function OnUses(Sender: TPSPascalCompiler; const Name: tbtString): Boolean;
begin
  Result := StdLibRegisterUses(Sender, Name);
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure WriteOut(const s: string)');
    Result := True;
  end;
end;

function Native: string;
var
  {$IFDEF MSWINDOWS}
  r: TRegistry;
  {$ENDIF}
  m: TMemIniFile;
begin
  Result := FormatMaskText('000;0;_', '12');
  {$IFDEF MSWINDOWS}
  r := TRegistry.Create;
  try
    Result := Result + ',' + IntToStr(Ord(r.KeyExists('Software')));
  finally
    r.Free;
  end;
  {$ENDIF}
  m := TMemIniFile.Create('');
  try
    m.WriteString('a', 'b', 'c');
    Result := Result + ',' + m.ReadString('a', 'b', '');
  finally
    m.Free;
  end;
  if mbYesNoCancel = [mbYes, mbNo, mbCancel] then
    Result := Result + ',set';
end;

const
  Script =
    {$IFDEF MSWINDOWS}
    'uses SysUtils, Classes, Mask, Dialogs, Registry, IniFiles;'#13#10 +
    'var r: TRegistry; m: TMemIniFile; s: string;'#13#10 +
    {$ELSE}
    'uses SysUtils, Classes, Mask, Dialogs, IniFiles;'#13#10 +
    'var m: TMemIniFile; s: string;'#13#10 +
    {$ENDIF}
    'begin'#13#10 +
    '  s := FormatMaskText(''000;0;_'', ''12'');'#13#10 +
    {$IFDEF MSWINDOWS}
    '  r := TRegistry.Create;'#13#10 +
    '  try s := s + '','' + IntToStr(Ord(r.KeyExists(''Software''))); finally r.Free; end;'#13#10 +
    {$ENDIF}
    '  m := TMemIniFile.Create('''');'#13#10 +
    '  try m.WriteString(''a'', ''b'', ''c''); s := s + '','' + m.ReadString(''a'', ''b'', ''''); finally m.Free; end;'#13#10 +
    '  if mbYesNoCancel = [mbYes, mbNo, mbCancel] then s := s + '',set'';'#13#10 +
    '  if False then ShowMessage(''x'');'#13#10 +
    {$IFNDEF FPC}{$IF CompilerVersion >= 36}
    '  if False then ReadNone(r, ''x'');'#13#10 +
    {$IFEND}{$ENDIF}
    '  WriteOut(s);'#13#10 +
    'end.';

var
  C: TPSPascalCompiler;
  X: TPSExec;
  I: TPSRuntimeClassImporter;
  D: TbtAnsiString;
  k: Integer;
  S: string;
begin
  C := TPSPascalCompiler.Create;
  C.OnUses := OnUses;
  if not C.Compile(tbtString(Script)) then
  begin
    for k := 0 to C.MsgCount - 1 do
      WriteLn('COMPILE ', C.Msg[k].MessageToString);
    Halt(1);
  end;
  C.GetOutput(D);
  C.Free;
  X := TPSExec.Create;
  I := TPSRuntimeClassImporter.Create;
  StdLibRegisterRuntime(X, I);
  RegisterClassLibraryRuntime(X, I);
  X.RegisterDelphiFunction(@WriteOut, 'WRITEOUT', cdRegister);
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
  X.Free;
  I.Free;
  S := Native;
  if S = Res then
    WriteLn('OK ', S)
  else
    WriteLn('DIFF script=', Res, ' native=', S);
end.
"""


def run(cmd, cwd, timeout=600):
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    try:
        out, _ = p.communicate(timeout=timeout)
        return p.returncode, out.decode('latin1', 'replace')
    except subprocess.TimeoutExpired:
        vclatoms.kill(p)
        return -1, 'TIMEOUT'


SPACES = [('7', 'w32'), ('2009', 'w32')] + [(v, p) for v in ('10', '10.1', '10.2', '10.3', '10.4', '11.3', '12.3', '13.2')
                                             for p in ('w32', 'w64')] + [('fpc', 'w32'), ('fpc', 'w64'), ('fpc', 'lx64')]
bad = 0
for ver, plat in SPACES:
    tag = '%s-%s' % (ver, plat)
    if FLT and FLT not in tag:
        continue
    d = tempfile.mkdtemp(prefix='stdall_%s_' % tag.replace('.', '_'))
    open(os.path.join(d, 'ck.dpr'), 'w').write(HOST)
    if ver in ('7', '2009'):
        for f in os.listdir(SRC):
            if f.endswith(('.pas', '.inc')):
                shutil.copy(os.path.join(SRC, f), d)
        lib = '%s/%s/lib' % (spaces.DELPHI, ver)
        cmd = ['%s/%s/bin/dcc32.exe' % (spaces.DELPHI, ver), '-B', '-Q', '-U' + lib, '-I' + lib, '-R' + lib,
               '-DPS_STDLIB_ALL'] + ([] if ver == '7' else ['-DPS_NATIVESTRINGS']) + ['ck.dpr']
    elif plat == 'lx64':
        wd = '/mnt/' + d[0].lower() + d[2:].replace('\\', '/')
        root = '/mnt/' + SRC[0].lower() + SRC[2:].replace('\\', '/')
        lcl = ''.join(' -Fu"%s"' % x for x in spaces.lcl_dirs('lx64', '$HOME/lazarus'))
        rc, t = run(['wsl', '-e', 'bash', '-lc', "cd '%s' && ~/fpc/bin/fpc -Mdelphi -dPS_NATIVESTRINGS -dPS_STDLIB_ALL "
                     "-Fu'%s' -Fi'%s' -FU.%s -Fu\"$HOME/fpc/lib/fpc/3.2.2/units/x86_64-linux/*\" -FD$HOME/fpc/bin ck.dpr "
                     "> build.txt 2>&1; [ -x ck ] && ./ck || grep -E 'Error|Fatal' build.txt" % (wd, root, root, lcl)], d)
        ok = t.startswith('OK')
        print('%-12s %s' % (tag, t.strip().splitlines()[0] if t.strip() else 'NO OUTPUT'))
        if ok:
            shutil.rmtree(d, ignore_errors=True)
        else:
            bad += 1
            print('\n'.join('    ' + x[:170] for x in t.strip().splitlines()[1:12]))
            print('    (kept: %s)' % d)
        continue
    elif ver == 'fpc':
        extra = (['-Twin64', '-Px86_64'] if plat == 'w64' else []) + ['-Fu' + x for x in spaces.lcl_dirs(plat, spaces.LAZARUS)]
        cmd = [spaces.FPC_BIN, '-Mdelphi', '-dPS_NATIVESTRINGS', '-dPS_STDLIB_ALL', '-Fu' + SRC, '-Fi' + SRC, '-FU' + d] + extra + ['ck.dpr']
    else:
        dc = 'dcc32' if plat == 'w32' else 'dcc64'
        lib = '%s/%s/lib/%s/release' % (spaces.DELPHI, ver, 'win32' if plat == 'w32' else 'win64')
        cmd = ['%s/%s/bin/%s.exe' % (spaces.DELPHI, ver, dc), '-B', '-Q', NS, '-I%s;%s' % (SRC, lib), '-U%s;%s' % (SRC, lib),
               '-R' + lib, '-DPS_NATIVESTRINGS', '-DPS_STDLIB_ALL', 'ck.dpr']
    rc, t = run(cmd, d)
    exe = os.path.join(d, 'ck.exe')
    if not os.path.isfile(exe):
        bad += 1
        errs = [x for x in t.splitlines() if 'rror' in x or 'Fatal' in x]
        print('%-12s NO BUILD' % tag)
        for x in errs[:12]:
            print('    ' + x.strip()[:170])
        print('    (kept: %s)' % d)
        continue
    rc, out = run([exe], d)
    ok = rc == 0 and out.startswith('OK') and vclatoms.LEFT not in out
    print('%-12s %s' % (tag, out.strip().splitlines()[0] if out.strip() else 'rc=%d' % rc))
    if ok:
        shutil.rmtree(d, ignore_errors=True)
    else:
        bad += 1
        print('    (kept: %s)' % d)
print('Flagged: %d' % bad)
