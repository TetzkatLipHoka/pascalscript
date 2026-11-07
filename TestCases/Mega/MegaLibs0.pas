unit MegaLibs0;
{ In the oracle programs, on every compiler: the helpers of libs_common.inc, which a script calls as host routines,
  and the types a test's declarations name that live in a unit the oracle does not use. }

{$IFDEF FPC}
  {$MODE DELPHI}
{$ENDIF}

interface

uses
  SysUtils, Classes, Types, Math, Windows;

type
  TStringDynArray = Types.TStringDynArray;
  TSystemTime = Windows.TSystemTime;
  TRect = Types.TRect;
  TWin32FindData = Windows.TWin32FindData;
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

implementation

{$I libs_common.inc}

end.
