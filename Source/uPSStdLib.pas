{
  uPSStdLib - one-call registration of the standard RTL/VCL libraries for
  RemObjects PascalScript, resolved by the unit name a script `uses`.

  The individual SIRegister_*/RIRegister_* helpers already ship with
  PascalScript; this unit turns them into a single name-keyed resolver so a
  host does not have to hand-roll the big if-else chain (and get the
  dependency order right) in its OnCompUses handler.

  The RTL core - System, SysUtils, DateUtils, Math, StrUtils, Classes - is
  ALWAYS compiled in; it has no VCL dependency and works on FPC and in
  console programs. Everything that pulls in the VCL or a platform library
  is opt-in through a define, so this unit does not drag the VCL into a
  console build:

    PS_STDLIB_VCL        Graphics, Controls, Forms, StdCtrls, ExtCtrls,
                         Buttons, Menus, Grids, Dialogs, Mask
    PS_STDLIB_DB         DB
    PS_STDLIB_COMOBJ     ComObj            (Windows)
    PS_STDLIB_REGISTRY   Registry          (Windows)
    PS_STDLIB_INIFILES   IniFiles
    PS_STDLIB_ALL        shorthand for all of the above

  Typical use in a host OnCompUses, letting the script's own custom units win
  and falling back to the standard resolver:

    function TMyHost.OnCompUses(Sender: TObject; C: TPSPascalCompiler;
      const Name: tbtString): Boolean;
    begin
      Result := True;
      if Name = 'MYUNIT' then RegisterMyUnit(C)
      else Result := StdLibRegisterUses(C, Name);   // SysUtils, Math, ...
    end;

  and once, on the runtime side (harmless to register libraries the script
  did not use - it only makes host symbols importable):

    StdLibRegisterRuntime(Exec, RuntimeClassImporter);
}

unit uPSStdLib;

{$I PascalScript.inc}

{$IFDEF PS_STDLIB_ALL}
  {$DEFINE PS_STDLIB_VCL}
  {$DEFINE PS_STDLIB_DB}
  {$IFDEF MSWINDOWS}
    {$DEFINE PS_STDLIB_COMOBJ}
    {$DEFINE PS_STDLIB_REGISTRY}
  {$ENDIF}
  {$DEFINE PS_STDLIB_INIFILES}
{$ENDIF}

{ ComObj and Registry are Windows-only regardless of how they were requested }
{$IFNDEF MSWINDOWS}
  {$UNDEF PS_STDLIB_COMOBJ}
  {$UNDEF PS_STDLIB_REGISTRY}
{$ENDIF}

interface

uses
  uPSCompiler, uPSRuntime, uPSUtils,
  uPSC_std, uPSR_std,
  uPSC_classes, uPSR_classes,
  uPSC_SysUtils, uPSR_SysUtils,
  uPSC_dateutils, uPSR_dateutils,
  uPSC_Math, uPSR_Math,
  uPSC_StrUtils, uPSR_StrUtils
  {$IFDEF PS_STDLIB_VCL}
  , uPSC_graphics, uPSR_graphics
  , uPSC_controls, uPSR_controls
  , uPSC_forms, uPSR_forms
  , uPSC_stdctrls, uPSR_stdctrls
  , uPSC_extctrls, uPSR_extctrls
  , uPSC_buttons, uPSR_buttons
  , uPSC_menus, uPSR_menus
  , uPSC_grids, uPSR_grids
  , uPSC_Dialogs, uPSR_Dialogs
  , uPSC_Mask, uPSR_Mask
  {$ENDIF}
  {$IFDEF PS_STDLIB_DB}
  , uPSC_DB, uPSR_DB
  {$ENDIF}
  {$IFDEF PS_STDLIB_COMOBJ}
  , uPSC_comobj, uPSR_comobj
  {$ENDIF}
  {$IFDEF PS_STDLIB_REGISTRY}
  , uPSC_Registry, uPSR_Registry
  {$ENDIF}
  {$IFDEF PS_STDLIB_INIFILES}
  , uPSC_IniFiles, uPSR_IniFiles
  {$ENDIF}
  ;

{ True when Name is a standard unit this build knows how to register.
  Useful for editors/tooling that want to offer the available uses names. }
function StdLibHandlesUses(const Name: tbtString): Boolean;

{ Compile-time resolution of a `uses` name (case-insensitive). Registers the
  unit and its dependencies into Comp and returns True; returns False for an
  unknown name so the caller can fall back to its own handling. Passing
  'SYSTEM' returns True without doing anything (the engine registers System
  itself). }
function StdLibRegisterUses(Comp: TPSPascalCompiler; const Name: tbtString): Boolean;

{ Compile-time counterpart to StdLibRegisterRuntime: register EVERY standard
  library compiled into this unit at once, each exactly once and in correct
  dependency order. Use this in an OnCompImport handler (fired for 'SYSTEM')
  when you want the whole standard library available eagerly; the OnCompUses
  handler then only has to accept the names via StdLibHandlesUses instead of
  registering per unit (which would double-register the shared dependencies
  Graphics/Controls/... and raise duplicate-identifier errors). }
procedure StdLibRegisterCompiletime(Comp: TPSPascalCompiler);

{ Runtime side: register every standard library compiled into this unit.
  Call once after creating the runtime class importer. Registering a library
  the script did not `use` is harmless - it only publishes host symbols. }
procedure StdLibRegisterRuntime(Exec: TPSExec; RCI: TPSRuntimeClassImporter);

implementation

function StdLibHandlesUses(const Name: tbtString): Boolean;
begin
  Result := StdLibRegisterUses(nil, Name);
end;

function StdLibRegisterUses(Comp: TPSPascalCompiler; const Name: tbtString): Boolean;
var
  N: tbtString;
begin
  Result := True;
  N := FastUpperCase(Name);

  { 'probe only' mode: StdLibHandlesUses passes Comp=nil just to ask whether
    the name is known. Registration is skipped, the verdict is the same. }

  if (N = 'SYSTEM') then
    { the engine registers System itself; accept the name }
  else if (N = 'SYSUTILS') then
  begin
    if Comp <> nil then
    begin
      { SysUtils formatting types reference TDateTime helpers on XE7+;
        register the date/time library first }
      RegisterDateTimeLibrary_C(Comp);
      RegisterSysUtilsLibrary_C(Comp);
    end;
  end
  else if (N = 'DATEUTILS') then
  begin
    if Comp <> nil then RegisterDateTimeLibrary_C(Comp);
  end
  else if (N = 'MATH') then
  begin
    if Comp <> nil then RegisterMathLibrary_C(Comp);
  end
  else if (N = 'STRUTILS') then
  begin
    if Comp <> nil then RegisterStrUtilsLibrary_C(Comp);
  end
  else if (N = 'CLASSES') then
  begin
    if Comp <> nil then
    begin
      if Comp.FindClass('TPersistent') = nil then
        SIRegister_Std(Comp);
      SIRegister_Classes(Comp, True);
    end;
  end
  {$IFDEF PS_STDLIB_VCL}
  else if (N = 'GRAPHICS') then
  begin
    if Comp <> nil then SIRegister_Graphics(Comp, True);
  end
  else if (N = 'CONTROLS') then
  begin
    if Comp <> nil then
    begin
      SIRegister_Graphics(Comp, True);
      SIRegister_Controls(Comp);
    end;
  end
  else if (N = 'FORMS') then
  begin
    if Comp <> nil then
    begin
      SIRegister_Graphics(Comp, True);
      SIRegister_Controls(Comp);
      SIRegister_Forms(Comp);
    end;
  end
  else if (N = 'STDCTRLS') then
  begin
    if Comp <> nil then
    begin
      SIRegister_Graphics(Comp, True);
      SIRegister_Controls(Comp);
      SIRegister_StdCtrls(Comp);
    end;
  end
  else if (N = 'EXTCTRLS') then
  begin
    if Comp <> nil then
    begin
      SIRegister_Graphics(Comp, True);
      SIRegister_Controls(Comp);
      SIRegister_StdCtrls(Comp);
      SIRegister_ExtCtrls(Comp);
    end;
  end
  else if (N = 'BUTTONS') then
  begin
    if Comp <> nil then
    begin
      SIRegister_Graphics(Comp, True);
      SIRegister_Controls(Comp);
      SIRegister_StdCtrls(Comp);
      SIRegister_Buttons(Comp);
    end;
  end
  else if (N = 'MENUS') then
  begin
    if Comp <> nil then
    begin
      SIRegister_Graphics(Comp, True);
      SIRegister_Controls(Comp);
      SIRegister_StdCtrls(Comp);
      SIRegister_Forms(Comp);
      SIRegister_Menus(Comp);
    end;
  end
  else if (N = 'GRIDS') then
  begin
    { the library registers the libraries its classes name }
    if Comp <> nil then SIRegister_Grids(Comp);
  end
  else if (N = 'DIALOGS') then
  begin
    if Comp <> nil then
    begin
      SIRegister_Graphics(Comp, True);
      SIRegister_Controls(Comp);
      SIRegister_Forms(Comp);
      SIRegister_Dialogs(Comp);
    end;
  end
  else if (N = 'MASK') then
  begin
    if Comp <> nil then SIRegister_Mask(Comp);
  end
  {$ENDIF PS_STDLIB_VCL}
  {$IFDEF PS_STDLIB_DB}
  else if (N = 'DB') then
  begin
    if Comp <> nil then SIRegister_DB(Comp);
  end
  {$ENDIF}
  {$IFDEF PS_STDLIB_COMOBJ}
  else if (N = 'COMOBJ') then
  begin
    if Comp <> nil then SIRegister_ComObj(Comp);
  end
  {$ENDIF}
  {$IFDEF PS_STDLIB_REGISTRY}
  else if (N = 'REGISTRY') then
  begin
    if Comp <> nil then SIRegister_Registry(Comp);
  end
  {$ENDIF}
  {$IFDEF PS_STDLIB_INIFILES}
  else if (N = 'INIFILES') then
  begin
    if Comp <> nil then SIRegister_IniFiles(Comp);
  end
  {$ENDIF}
  else
    Result := False;
end;

procedure StdLibRegisterCompiletime(Comp: TPSPascalCompiler);
begin
  { RTL core - each base registered once, dependencies first }
  SIRegister_Std(Comp);
  SIRegister_Classes(Comp, True);
  RegisterDateTimeLibrary_C(Comp);   { before SysUtils - TEraInfo needs TDate }
  RegisterSysUtilsLibrary_C(Comp);
  RegisterMathLibrary_C(Comp);
  RegisterStrUtilsLibrary_C(Comp);
  {$IFDEF PS_STDLIB_VCL}
  { GUI - strict dependency order: Graphics, Controls, Forms, then the rest }
  SIRegister_Graphics(Comp, True);
  SIRegister_Controls(Comp);
  SIRegister_Forms(Comp);
  SIRegister_StdCtrls(Comp);
  SIRegister_ExtCtrls(Comp);
  SIRegister_Buttons(Comp);
  SIRegister_Menus(Comp);
  SIRegister_Grids(Comp);
  SIRegister_Dialogs(Comp);
  SIRegister_Mask(Comp);
  {$ENDIF}
  {$IFDEF PS_STDLIB_DB}
  SIRegister_DB(Comp);
  {$ENDIF}
  {$IFDEF PS_STDLIB_COMOBJ}
  SIRegister_ComObj(Comp);
  {$ENDIF}
  {$IFDEF PS_STDLIB_REGISTRY}
  SIRegister_Registry(Comp);
  {$ENDIF}
  {$IFDEF PS_STDLIB_INIFILES}
  SIRegister_IniFiles(Comp);
  {$ENDIF}
end;

procedure StdLibRegisterRuntime(Exec: TPSExec; RCI: TPSRuntimeClassImporter);
begin
  RIRegister_Std(RCI);
  RIRegister_Classes(RCI, True);
  RIRegister_Classes_Routines(Exec);
  RegisterDateTimeLibrary_R(Exec);
  RegisterSysUtilsLibrary_R(Exec);
  RegisterMathLibrary_R(Exec);
  RegisterStrUtilsLibrary_R(Exec);
  {$IFDEF PS_STDLIB_VCL}
  RIRegister_Graphics(RCI, True);
  RIRegister_Controls(RCI);
  RIRegister_StdCtrls(RCI);
  RIRegister_ExtCtrls(RCI);
  RIRegister_Buttons(RCI);
  RIRegister_Forms(RCI);
  RIRegister_Menus(RCI);
  RIRegister_Grids(RCI);
  { the routines of the class libraries: their compile sides declare them }
  RIRegister_Graphics_Routines(Exec);
  RIRegister_Controls_Routines(Exec);
  RIRegister_StdCtrls_Routines(Exec);
  RIRegister_ExtCtrls_Routines(Exec);
  RIRegister_Buttons_Routines(Exec);
  RIRegister_Forms_Routines(Exec);
  RIRegister_Menus_Routines(Exec);
  RIRegister_Grids_Routines(Exec);
  RIRegister_Dialogs(RCI);
  RIRegister_Dialogs_Routines(Exec);
  RIRegister_Mask(RCI);
  RIRegister_Mask_Routines(Exec);
  {$ENDIF}
  {$IFDEF PS_STDLIB_DB}
  RIRegister_DB(RCI);
  RIRegister_DB_Routines(Exec);
  {$ENDIF}
  {$IFDEF PS_STDLIB_COMOBJ}
  RIRegister_ComObj(Exec);
  {$ENDIF}
  {$IFDEF PS_STDLIB_REGISTRY}
  RIRegister_Registry(RCI);
  RIRegister_Registry_Routines(Exec);
  {$ENDIF}
  {$IFDEF PS_STDLIB_INIFILES}
  RIRegister_IniFiles(RCI);
  {$ENDIF}
end;

end.
