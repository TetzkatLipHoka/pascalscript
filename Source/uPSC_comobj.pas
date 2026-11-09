{ compiletime ComObj support }
unit uPSC_comobj;

{$I PascalScript.inc}
interface
uses
  uPSCompiler, uPSUtils;

{
 
Will register:
 
function CreateOleObject(const ClassName: String): IDispatch;
function GetActiveOleObject(const ClassName: String): IDispatch;

}

procedure SIRegister_ComObj(cl: TPSPascalCompiler);

implementation

procedure SIRegister_ComObj(cl: TPSPascalCompiler);
begin
  { the generated SysUtils library has these types and the GUID routines already, as Delphi's SysUtils does }
  if cl.FindType('HResult') = nil then
    cl.AddTypeS('HResult', 'LongInt');
  if cl.FindType('TGUID') = nil then
    cl.AddTypeS('TGUID', 'record D1: LongWord; D2: Word; D3: Word; D4: array[0..7] of Byte; end;');
  if cl.FindType('TCLSID') = nil then
    cl.AddTypeS('TCLSID', 'TGUID');
  if cl.FindType('TIID') = nil then
    cl.AddTypeS('TIID', 'TGUID');
  if cl.FindType('TOleEnum') = nil then
    cl.AddTypeS('TOleEnum', 'LongWord');
{$if (defined(DELPHI3UP) or defined(FPC)) AND NOT Defined(PS_NOINTERFACES)}
  if cl.GetConstant('!LIB_SYSUTILS') = nil then
  begin
    cl.AddDelphiFunction('function CreateGUID(var Guid: TGUID): HRESULT;');
    cl.AddDelphiFunction('function StringToGUID(const S: string): TGUID;');
    cl.AddDelphiFunction('function GUIDToString(const GUID: TGUID): string;');
    cl.AddDelphiFunction('function IsEqualGUID(const guid1, guid2: TGUID): Boolean;');
  end;
{$ifend}
{$IFDEF FPC}
    {$IFDEF PS_FPC_HAS_COM}
    cl.AddDelphiFunction('procedure OleCheck(Result: HResult);');
    cl.AddDelphiFunction('function CreateComObject(const ClassID: TGUID): IUnknown;');
    cl.AddDelphiFunction('function CreateOleObject(const ClassName: string): IDispatch;');
    cl.AddDelphiFunction('function GetActiveOleObject(const ClassName: string): IDispatch;');
    {$ENDIF}
{$ELSE}


  cl.AddDelphiFunction('procedure OleCheck(Result: HResult);');
{$IFNDEF PS_NOINTERFACES}
{$IFDEF DELPHI3UP}
  cl.AddDelphiFunction('function CreateComObject(const ClassID: TGUID): IUnknown;');
{$ENDIF}
{$ENDIF}
  cl.AddDelphiFunction('function CreateOleObject(const ClassName: string): IDispatch;');
  cl.AddDelphiFunction('function GetActiveOleObject(const ClassName: string): IDispatch;');
{$ENDIF}  
end;

end.
