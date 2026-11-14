unit MegaLibs0;
{ In the oracle programs, on every compiler: the helpers of libs_common.inc, which a script calls as host routines,
  and the types a test's declarations name that live in a unit the oracle does not use. }

{$IFDEF FPC}
  {$MODE DELPHI}
{$ENDIF}

interface

uses
  SysUtils, Classes, Types, Math{$IFDEF MSWINDOWS}, Windows{$ENDIF}{$IFNDEF FPC}, Controls{$ENDIF};

type
  TStringDynArray = Types.TStringDynArray;
  {$IFDEF MSWINDOWS} { the Windows routines of the libraries are not declared elsewhere }
  TSystemTime = Windows.TSystemTime;
  TWin32FindData = Windows.TWin32FindData;
  {$ENDIF}
  TRect = Types.TRect;
  {$IFDEF FPC}
  TLibFloats = array of Extended;
  {$ELSE}
  {$IF CompilerVersion < 22}
  TLibFloats = array of Double;
  {$ELSE}
  TLibFloats = array of Extended;
  {$IFEND}
  {$ENDIF}

const
  MSecPerDay = 86400000;

procedure LibFmtOn;
procedure LibFmtOff;
function LibTemp(const Name: string): string;
procedure LibTempDel;
function LibTouch(const Name: string; Size: Integer): string;
function LibExists(const Name: string): Boolean;
function LibDirExists(const Name: string): Boolean;
function LibPtr(const s: string): Pointer;
function LibCollection: TCollection;
function LibCollectionA: TCollection;
{$IFNDEF FPC}
function LibFindControl(Handle: HWND): TObject;
{$ENDIF}

implementation

{$I libs_common.inc}

end.
