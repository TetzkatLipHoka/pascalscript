program MegaSuite;
{ Every path of the engine, table by table: see README.md. Sections come from gen_all.inc. }
{$IFDEF FPC}
  {$MODE DELPHI}
  {$LONGSTRINGS ON}
{$ELSE}
  {$APPTYPE CONSOLE}
{$ENDIF}

uses
  PSDirtyHeap, // has to be the first
  {$IFDEF UNIX}
  cwstring, // Free Pascal outside Windows converts to and from WideString only with a widestring manager
  {$ENDIF}
  MegaRtlState, // behind cwstring, before the LCL: the RTL's string state, which LazUtils changes
  uPSUtils,
  SysUtils, // behind uPSUtils: its IntToStr and the like take TbtString
  Classes,
  Variants,
  TypInfo,
  Math,
  StrUtils,
  DateUtils,
  {$IFDEF MSWINDOWS}
  Windows,
  ActiveX,
  ComObj,
  uPSC_dll,
  uPSR_dll,
  {$ENDIF}
  {$IFDEF MEGA_SYNEDIT}{$IFNDEF FPC}
  { SynEdit's generated import, the line of the compiler on its path (sec_hostsyn), before the VCL's units, whose
    names win (SynEdit's TScrollCode is not Forms') }
  SynEdit,
  SynEditTypes,
  SynEditKeyCmds,
  SynEditMiscClasses,
  SynEditHighlighter,
  SynEditTextBuffer,
  uPSC_SynEdit,
  uPSR_SynEdit,
  {$ENDIF}{$ENDIF}
  {$IFNDEF FPC}
  DB,
  FMTBcd,
  Graphics,
  Controls,
  Forms,
  StdCtrls,
  ExtCtrls,
  Buttons,
  Menus,
  Grids,
  Dialogs,
  IniFiles,
  Registry,
  Mask,
  MaskUtils,
  uPSC_comobj,
  uPSR_comobj,
  uPSC_DB,
  uPSR_DB,
  uPSC_graphics,
  uPSR_graphics,
  uPSC_controls,
  uPSR_controls,
  uPSC_forms,
  uPSR_forms,
  uPSC_stdctrls,
  uPSR_stdctrls,
  uPSC_extctrls,
  uPSR_extctrls,
  uPSC_buttons,
  uPSR_buttons,
  uPSC_menus,
  uPSR_menus,
  uPSC_grids,
  uPSR_grids,
  uPSI_Dialogs,
  uPSI_IniFiles,
  uPSI_Registry,
  uPSC_Mask, // the late libraries the plugins are around (sec_hostplug)
  uPSR_Mask,
  uPSI_Mask,
  uPSComponent,
  uPSComponentExt,
  uPSComponent_Default,
  uPSComponent_Forms,
  uPSComponent_Controls,
  uPSComponent_StdCtrls,
  uPSComponent_DB,
  uPSComponent_COM,
  {$ELSE}
  { the LCL, its widgetset first: the generated VCL libraries are the LCL's here (sec_hostlcl) }
  Interfaces,
  LMessages, // TLastMouseInfo and TFPColor of sec_hostlclr, before the rest, whose names win
  FPImage,
  DB,
  Graphics,
  Controls,
  Forms,
  StdCtrls,
  ExtCtrls,
  Buttons,
  Menus,
  Grids,
  IniFiles,
  uPSI_IniFiles, // the late libraries through their plugins (sec_hostplug)
  MaskEdit,
  uPSC_Mask,
  uPSR_Mask,
  uPSI_Mask,
  Dialogs,
  uPSI_Dialogs,
  {$IFDEF MSWINDOWS}
  Registry, // behind Windows: its HKEY and root keys
  uPSI_Registry,
  {$ENDIF}
  uPSC_DB,
  uPSR_DB,
  uPSC_graphics,
  uPSR_graphics,
  uPSC_controls,
  uPSR_controls,
  uPSC_forms,
  uPSR_forms,
  uPSC_stdctrls,
  uPSR_stdctrls,
  uPSC_extctrls,
  uPSR_extctrls,
  uPSC_buttons,
  uPSR_buttons,
  uPSC_menus,
  uPSR_menus,
  uPSC_grids,
  uPSR_grids,
  {$ENDIF}
  {$IFDEF MEGA_SYNEDIT}{$IFDEF FPC}
  { Lazarus' SynEdit and its generated import (sec_hostsynl): behind the LCL, its widgetset first }
  SynEdit,
  SynEditTypes,
  SynEditKeyCmds,
  SynEditMiscClasses,
  SynEditHighlighter,
  SynEditTextBuffer,
  SynGutterBase,
  SynGutter,
  SynEditMarks,
  uPSC_SynEdit,
  uPSR_SynEdit,
  {$ENDIF}{$ENDIF}
  MegaSink,
  MegaCallTypes,
  MegaCore,
  MegaCalls, // the call matrix, a unit of its own: see gen_mega.write_calls_unit
  uPSCompiler,
  uPSRuntime,
  uPSDisassembly,
  uPSPreProcessor,
  uPSDebugger,
  uPSStdLib,
  uPSC_std,
  uPSR_std,
  uPSC_classes,
  uPSR_classes,
  uPSC_SysUtils,
  uPSR_SysUtils,
  uPSC_Math,
  uPSR_Math,
  uPSC_StrUtils,
  uPSR_StrUtils,
  uPSC_dateutils,
  uPSR_dateutils;

var
  GRuntimeClasses: TPSRuntimeClassImporter = nil;

{$I gen_all.inc}

begin
  RestoreRtlState;
  RunSuite(RunAll);
  GRuntimeClasses.Free;
end.
