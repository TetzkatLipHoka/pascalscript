{ uPSC_dll, uPSR_dll (dae50a7).  Scripts here hold " for themselves: no Q(). }

function SysDir: string;
var
  Buf: array[0..MAX_PATH] of Char;
begin
  GetSystemDirectory(Buf, MAX_PATH);
  Result := Buf;
end;

procedure ChkAtInPath;
begin
  { dae50a7 "A routine's name was taken up to the last @ of the whole text, so an @ inside a quoted library path put part of the path into the routine's name" }
  GHosts := [hDll];
  ExpectRun('function T: Cardinal; external ''GetTickCount@"' + SysDir + '\@\..\kernel32.dll" stdcall''; begin RB(T > 0); end.', 'True');
end;

procedure ChkQuoteInName;
begin
  { dae50a7 "A routine name holding @" -- external 'Odd@"Name@kernel32.dll' -- was split there and the declaration refused" }
  GHosts := [hDll];
  ExpectCompiles('function T: Cardinal; external ''Odd@"Name@kernel32.dll stdcall delayload''; begin end.');
end;

procedure ChkQuoteSpaceInName;
begin
  { dae50a7 "A routine name holding a quoted part and a space -- external 'Odd@"Na" me@kernel32.dll' -- was split at the quote" }
  GHosts := [hDll];
  ExpectCompiles('function T: Cardinal; external ''Odd@"Na" me@kernel32.dll stdcall delayload''; begin end.');
end;

procedure ChkLoadErrorCode;
begin
  { dae50a7 "A routine whose library or entry point could not be loaded when it was called left DllGetLastError answering the last successful call's code" }
  GHosts := [hDll];
  ExpectRun('function T: Cardinal; external ''X@nxchk_none.dll stdcall delayload''; begin try T; except end; RI(DllGetLastError); end.', '126');
end;

procedure ChkRefusedCallStops;
{$IFDEF CPUX64}
var
  i: Integer;
  lDecl, lArgs: string;
{$ENDIF}
begin
  { dae50a7 "DllProc discarded the call layer's answer, so a routine the call layer refuses before calling it -- a procedural result or var parameter -- was not called and the script went on" }
  {$IFDEF CPUX64}
  { the procedural var parameter of that commit works by now; what every Win64 layer still refuses is a call of
    more than 64 parameters }
  GHosts := [hDll];
  lDecl := 'a1: Integer';
  lArgs := '0';
  for i := 2 to 70 do
  begin
    lDecl := lDecl + '; a' + IntToStr(i) + ': Integer';
    lArgs := lArgs + ', 0';
  end;
  ExpectRun('procedure T(' + lDecl + '); external ''GetLastError@kernel32.dll stdcall''; begin try T(' + lArgs + '); RI(1); except RI(2); end; end.', '2');
  {$ELSE}
  NotHere('on Win32 every call shape is taken since procedural var parameters work: nothing is left to refuse');
  {$ENDIF}
end;

function TmpDll: string;
begin
  Result := ExtractFilePath(ParamStr(0)) + 'nxchk_tmp.dll';
end;

procedure H_MakeDll;
begin
  CopyFile(PChar(SysDir + '\version.dll'), PChar(TmpDll), False);
end;

procedure CH_MakeDll(C: TPSPascalCompiler);
begin
  C.AddDelphiFunction('procedure MakeDll');
end;

procedure EH_MakeDll(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_MakeDll, 'MAKEDLL', cdRegister);
end;

procedure ChkReloadAfterUnload;
begin
  { dae50a7 "a routine whose load failed stayed refused after UnloadDll, which is the script's way to have a library loaded again" }
  GHosts := [hDll];
  GCompHook := CH_MakeDll;
  GExecHook := EH_MakeDll;
  DeleteFile(TmpDll);
  ExpectRun('function T(a, b: Cardinal): Cardinal; external ''GetFileVersionInfoSizeW@nxchk_tmp.dll stdcall delayload''; ' +
    'begin try T(0, 0); RI(0); except RI(1); end; MakeDll; UnloadDll(''nxchk_tmp.dll''); try T(0, 0); RI(2); except RI(3); end; end.', '1,2');
end;

{$IF DECLARED(UnloadAll)}
procedure H_UnloadAll;
begin
  UnloadAll(GExec);
end;

procedure CH_UnloadAll(C: TPSPascalCompiler);
begin
  C.AddDelphiFunction('procedure HUnloadAll');
end;

procedure EH_UnloadAll(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_UnloadAll, 'HUNLOADALL', cdRegister);
end;
{$IFEND}

procedure ChkUnloadAll;
begin
  { dae50a7 "UnloadAll freed every library and left each routine holding its address, so the routine's next call jumped into the freed library" }
  {$IF DECLARED(UnloadAll)}
  GHosts := [hDll];
  GCompHook := CH_UnloadAll;
  GExecHook := EH_UnloadAll;
  ExpectRun('function T(a, b: Cardinal): Cardinal; external ''GetFileVersionInfoSizeW@version.dll stdcall delayload''; ' +
    'begin T(0, 0); HUnloadAll; T(0, 0); RI(1); end.', '1');
  {$ELSE}
  NotHere('UnloadAll is not declared on this tree');
  {$IFEND}
end;

procedure TableDll;
begin
  Area('L', 'dae50a7');
  P('@ inside a quoted library path', ChkAtInPath);
  P('@" inside a routine name', ChkQuoteInName);
  P('@" and a space inside a routine name', ChkQuoteSpaceInName);
  P('failed load sets DllGetLastError', ChkLoadErrorCode);
  P('call the layer refuses stops the script', ChkRefusedCallStops);
  P('UnloadDll lets a failed routine load again', ChkReloadAfterUnload);
  P('UnloadAll: next call loads the library again', ChkUnloadAll);
end;
