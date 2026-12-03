"""Stage 1 of absorbing the NexusDB series: everything outside the engine core.

usage: phase1.py <cl333 dir> <workdir>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from blocks import BLOCK, install  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Generator'))
import spaces  # noqa: E402  the engine's folder

C, WD = sys.argv[1:3]
WD = spaces.src(WD)  # the tree's engine units

CLEAN = '''uPSC_DB uPSC_classes uPSC_controls uPSC_dll uPSC_forms uPSC_graphics uPSC_menus uPSC_std
uPSC_stdctrls uPSDisassembly uPSR_DB uPSR_classes uPSR_controls uPSR_extctrls uPSR_forms uPSR_graphics
uPSR_menus uPSR_stdctrls'''.split()

for n in CLEAN:
    b = open(os.path.join(C, n + '.pas.merged'), 'rb').read()
    assert b'<<<<<<< workdir' not in b, n
    install(b, os.path.join(WD, n + '.pas'))

RES = {
    'uPSC_dateutils.pas': {0: 'o'},   # this tree imports far more here; their change is FPC typing only
    'uPSR_dateutils.pas': {0: 'o'},
    'uPSR_comobj.pas': {
        0: 'o',
        1: """    cl.RegisterDelphiFunction(@_PsCreateOleObject, 'CreateOleObject', cdRegister);
    cl.RegisterDelphiFunction(@_PsGetActiveOleObject, 'GetActiveOleObject', cdRegister);
    {$ENDIF}{$ENDIF}
{$ELSE !FPC}
""",
    },
    'uPSR_dll.pas': {
        0: 'o',
        1: """      if Copy(s2, 1, 6) = '<utf8>' then
        Filename := Utf8ToAnsi(Copy(s2, 7, Maxint))
      else
        Filename := s2;
      {$ENDIF !UNICODE}
      {$IFDEF MSWINDOWS}
""",
        2: """      begin
        {$ifdef wince}
        dllHandle := LoadLibraryEx(PWideChar(WideString(FileName)), 0, LOAD_WITH_ALTERED_SEARCH_PATH);
        {$else}
        dllHandle := {$IFDEF FPC}LoadLibraryExW(PWideChar(UnicodeString(Filename)), 0, LOAD_WITH_ALTERED_SEARCH_PATH){$ELSE}LoadLibraryEx(PChar(FileName), 0, LOAD_WITH_ALTERED_SEARCH_PATH){$ENDIF};
        {$endif}
      end
""",
        3: """      {$ENDIF MSWINDOWS}
      begin
        {$ifdef wince}
        dllHandle := LoadLibrary(PWideChar(WideString(FileName)));
        {$else}
        dllHandle := {$IFDEF FPC}LoadLibraryW(PWideChar(UnicodeString(Filename))){$ELSE}LoadLibrary(PChar(FileName)){$ENDIF};
        {$endif}
      end;
      {$ENDIF !UNIX_OR_KYLIX}
""",
    },
    'uPSComponent.pas': {
        0: "    procedure SetCompiled(const Data: TbtAnsiString); virtual;\n",
        1: """  { the executor first: releasing the script's values can run a script event,
    which needs the runtime class importer and the plugins }
  FreeAndNil( FExec );
  FreeAndNil( FDefines );
""",
        2: """  FreeAndNil( FPP );
  FreeAndNil( RI );
  FreeAndNil( FPlugins );
  FreeAndNil( FScript );
  FreeAndNil( FComp );
  inherited;
""",
        3: """    {$IFNDEF PS_USESSUPPORT}
    FComp.MakeError(FComp.UnitName, ecUnknownIdentifier, Name);
    {$ENDIF}
""",
    },
    'uPSComponentExt.pas': {0: 't', 1: 't', 2: 't'},
    'uPSDebugger.pas': {
        0: 't',
        1: """  if NOT DebugEnabled OR NOT FDebugDataLoaded then exit;
  { a line hook that stopped the script: the instruction does not run, nor
    does its source line }
  if FStatus <> isRunning then exit;
""",
        2: 't',
    },
    'uPSPreProcessor.pas': {
        0: """    property Defines: TStringList read FDefines write SetDefines;
    property Compiler : TPSPascalCompiler read fCompiler write fCompiler;
""",
        # their ci := FPos makes the line-break prefix of vizit0r superfluous; ours kept the old row start
        1: """        { from its first character: a token that starts with a line break
          follows a // comment }
        ci := FPos;
        while not
          {$if declared(CharInSet)}
          CharInSet(FText[ci],   [#0,'{', '(', '''', '/'])
          {$else}
          (         FText[ci] in [#0,'{', '(', '''', '/'])
          {$ifend}
          do
""",
        2: """{ the place of the first blank in aText -- a space, a tab, a line break or
  any other character up to a space -- or 0 }
function _BlankPos(const aText: tbtstring): Longint;
var
  lIdx: Longint;
begin
  for lIdx := 1 to Length(aText) do
    if aText[lIdx] <= ' ' then
    begin
      Result := lIdx;
      Exit;
    end;
  Result := 0;
end;

procedure TPSPreProcessor.IntPreProcess(Level: Integer; const OrgFileName: tbtstring; FileName: tbtstring;
  const ModuleName: tbtstring; Dest: TStream);
const
  sDEFINED = 'DEFINED(';
  sDECLARED= 'DECLARED(';
  sNOT     = 'NOT';
  sAND     = 'AND';
  sOR      = 'OR';
  sANDNOT  = 'ANDNOT';
  sORNOT   = 'ORNOT';
  sCompilerVersion = 'COMPILERVERSION';
""",
        3: 't',
        4: """              FAddedPosition := Cardinal(Dest.Position div SizeOf(TbtChar)) - Item.StartPos - Parser.Pos;
              Item.FIncludeEnds.Add(Pointer(Cardinal(Dest.Position div SizeOf(TbtChar)) - Item.StartPos));
              Item.FIncludeAdded.Add(Pointer(FAddedPosition));
              { the directive's blanks follow the include's text: a row that
                starts inside the directive starts past that text }
              lOffsetIdx := Item.FLineOffsets.Count -1;
              while (lOffsetIdx >= 0) and
                (Cardinal(Item.FLineOffsets[lOffsetIdx]) > Parser.Pos + lAdded) do
              begin
                Item.FLineOffsets[lOffsetIdx] :=
                  Pointer(Cardinal(Item.FLineOffsets[lOffsetIdx]) + FAddedPosition - lAdded);
                Dec(lOffsetIdx);
              end;
""",
    },
}

for name, res in RES.items():
    b = open(os.path.join(C, name + '.merged'), 'rb').read()
    idx = [0]

    def f(m):
        r = res[idx[0]]
        idx[0] += 1
        return {'o': m.group(1), 't': m.group(3)}.get(r, r.encode('latin1') if len(r) > 1 else None)

    out = BLOCK.sub(f, b)
    assert idx[0] == len(res), (name, idx[0], len(res))
    if name == 'uPSPreProcessor.pas':
        # keep this tree's more precise "not found" message
        old = (b"        raise EPSPreProcessor.CreateFmt(RPS_IncludeNotFound, [FileName, OrgFileName]);\n")
        new = (b"        if OrgFileName <> '' then\n"
               b"          raise EPSPreProcessor.CreateFmt(RPS_IncludeNotFound + RPS_IncludeNotFoundFrom, [FileName, OrgFileName])\n"
               b"        else\n"
               b"          raise EPSPreProcessor.CreateFmt(RPS_IncludeNotFound, [FileName]);\n")
        assert out.count(old) == 1
        out = out.replace(old, new)
    install(out, os.path.join(WD, name))
print('stage 1 installed')
