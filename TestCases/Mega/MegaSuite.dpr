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
  SysUtils,
  Classes,
  Variants,
  MegaSink,
  MegaCore,
  uPSUtils,
  uPSCompiler,
  uPSRuntime,
  uPSDisassembly,
  uPSPreProcessor,
  uPSDebugger,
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
  RunSuite(RunAll);
  GRuntimeClasses.Free;
end.
