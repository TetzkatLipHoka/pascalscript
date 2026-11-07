unit uPSR_comobj;

{$I PascalScript.inc}
interface


uses
  uPSRuntime, uPSUtils;


procedure RIRegister_ComObj(cl: TPSExec);

implementation
uses
  SysUtils,
{$IFDEF FPC}
  {$IFDEF PS_FPC_HAS_COM}
  ComObj;
  {$ENDIF}
{$ELSE}
  {$IFDEF DELPHI3UP}
  ComObj;
  {$ELSE}
  Ole2;
  {$ENDIF}
{$ENDIF}
{$IFDEF PS_FPC_HAS_COM}
{ Free Pascal's StringToGUID, CreateOleObject and GetActiveOleObject take the RTL's
  string, an AnsiString in the Unicode mode: called through these, so the script's
  text converts rather than arriving as UTF-16 bytes. }
function _PsStringToGUID(const S: string): TGUID;
begin
  Result := StringToGUID(S);
end;

function _PsCreateOleObject(const ClassName: string): IDispatch;
begin
  Result := CreateOleObject(ClassName);
end;

function _PsGetActiveOleObject(const ClassName: string): IDispatch;
begin
  Result := GetActiveOleObject(ClassName);
end;
{$ENDIF}
{$IFNDEF DELPHI3UP}

const
  RPS_OLEError = 'OLE error %.8x';
function OleErrorMessage(ErrorCode: HResult): String;
begin
  Result := SysErrorMessage(ErrorCode);
  if Result = '' then
    Result := Format(RPS_OLEError, [ErrorCode]);
end;

procedure OleError(ErrorCode: HResult);
begin
  raise Exception.Create(OleErrorMessage(ErrorCode));
end;

procedure OleCheck(Result: HResult);
begin
  if Result < 0 then OleError(Result);
end;

procedure CreateOleObject(const ClassName: string; var Disp: IDispatch);
var
  OldDisp: IDispatch;
  ClassID: TCLSID;
  WideCharBuf: array[0..127] of WideChar;
begin
  StringToWideChar(ClassName, WideCharBuf, SizeOf(WideCharBuf) div SizeOf(WideCharBuf[0]));
  OleCheck(CLSIDFromProgID(WideCharBuf, ClassID));
  if Disp <> nil then
  begin
    OldDisp := Disp;
    Disp := nil;
    OldDisp.Release;
  end;
  OleCheck(CoCreateInstance(ClassID, nil, CLSCTX_INPROC_SERVER or
    CLSCTX_LOCAL_SERVER, IID_IDispatch, Disp));
end;

procedure GetActiveOleObject(const ClassName: string; var Disp: IDispatch);
var
  Unknown: IUnknown;
  OldDisp: IDispatch;
  ClassID: TCLSID;
  WideCharBuf: array[0..127] of WideChar;
begin
  StringToWideChar(ClassName, WideCharBuf, SizeOf(WideCharBuf) div SizeOf(WideCharBuf[0]));
  OleCheck(CLSIDFromProgID(WideCharBuf, ClassID));
  OleCheck(GetActiveObject(ClassID, nil, Unknown));
  try
    if Disp <> nil then
    begin
      OldDisp := Disp;
      Disp := nil;
      OldDisp.Release;
    end;
    OleCheck(Unknown.QueryInterface(IID_IDispatch, Disp));
  finally
    Unknown.Release;
  end;
end;

{$ENDIF}


{$if (defined(DELPHI3UP) or defined(FPC))}
{ stdcall on the older compilers, not on the later ones }
function PSCreateGUID(out Guid: TGUID): HResult;
begin
  Result := CreateGUID(Guid);
end;

function PSIsEqualGUID(const Guid1, Guid2: TGUID): Boolean;
begin
  Result := IsEqualGUID(Guid1, Guid2);
end;
{$ifend}

procedure RIRegister_ComObj(cl: TPSExec);
begin
{$if (defined(DELPHI3UP) or defined(FPC))}
  cl.RegisterDelphiFunction(@PSCreateGUID, 'CreateGUID', cdRegister);
  cl.RegisterDelphiFunction({$IFDEF PS_FPC_HAS_COM}@_PsStringToGUID{$ELSE}@StringToGUID{$ENDIF}, 'StringToGUID', cdRegister);
  cl.RegisterDelphiFunction(@GUIDToString, 'GUIDToString', cdRegister);
  cl.RegisterDelphiFunction(@PSIsEqualGUID, 'IsEqualGUID', cdRegister);
{$ifend}
{$IFDEF FPC}
    {$IFNDEF PS_NOINTERFACES}{$IFDEF PS_FPC_HAS_COM}
    cl.RegisterDelphiFunction(@OleCheck, 'OleCheck', cdRegister);
    cl.RegisterDelphiFunction(@CreateComObject, 'CreateComObject', cdRegister);
    cl.RegisterDelphiFunction(@_PsCreateOleObject, 'CreateOleObject', cdRegister);
    cl.RegisterDelphiFunction(@_PsGetActiveOleObject, 'GetActiveOleObject', cdRegister);
    {$ENDIF}{$ENDIF}
{$ELSE !FPC}
  cl.RegisterDelphiFunction(@OleCheck, 'OleCheck', cdRegister);
{$IFNDEF PS_NOINTERFACES}
{$IFDEF DELPHI3UP}
  cl.RegisterDelphiFunction(@CreateComObject, 'CreateComObject', cdRegister);
{$ENDIF}
{$ENDIF}
  cl.RegisterDelphiFunction(@CreateOleObject, 'CreateOleObject', cdRegister);
  cl.RegisterDelphiFunction(@GetActiveOleObject, 'GetActiveOleObject', cdRegister);
{$ENDIF !FPC}
end;

end.
