unit uPSI_Dialogs;
{ Dialogs for TPSScript: the plugin and the entry points this unit had (UnitParser v0.7), now around the generated
  import of Delphi's Dialogs and the LCL's (uPSC_Dialogs, uPSR_Dialogs, Generator/emit.py). The compile side registers
  the class libraries its members name itself (Classes, Graphics, Forms); the run time side needs theirs registered
  too (the plugins of Classes, Graphics, Controls, Forms ...). The LCL has no TPrintDialog, TPrinterSetupDialog and
  TPageSetupDialog in Dialogs (Printer4Lazarus' PrintersDlgs has them): no entry point of theirs on Free Pascal. }
{$I PascalScript.inc}
interface

uses
  SysUtils, Classes, uPSComponent, uPSRuntime, uPSCompiler;

type
  TPSImport_Dialogs = class(TPSPlugin)
  public
    procedure CompileImport1(CompExec: TPSScript); override;
    procedure ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter); override;
  end;

{ compile-time registration functions: the whole library, each of them }
procedure SIRegister_TReplaceDialog(CL: TPSPascalCompiler);
procedure SIRegister_TFindDialog(CL: TPSPascalCompiler);
{$IFNDEF FPC}
procedure SIRegister_TPageSetupDialog(CL: TPSPascalCompiler);
procedure SIRegister_TPrintDialog(CL: TPSPascalCompiler);
procedure SIRegister_TPrinterSetupDialog(CL: TPSPascalCompiler);
{$ENDIF}
procedure SIRegister_TFontDialog(CL: TPSPascalCompiler);
procedure SIRegister_TColorDialog(CL: TPSPascalCompiler);
procedure SIRegister_TSaveDialog(CL: TPSPascalCompiler);
procedure SIRegister_TOpenDialog(CL: TPSPascalCompiler);
procedure SIRegister_TCommonDialog(CL: TPSPascalCompiler);
procedure SIRegister_Dialogs(CL: TPSPascalCompiler);

{ run-time registration functions: the routines, the class, the whole library }
procedure RIRegister_Dialogs_Routines(S: TPSExec);
procedure RIRegister_TReplaceDialog(CL: TPSRuntimeClassImporter);
procedure RIRegister_TFindDialog(CL: TPSRuntimeClassImporter);
{$IFNDEF FPC}
procedure RIRegister_TPageSetupDialog(CL: TPSRuntimeClassImporter);
procedure RIRegister_TPrintDialog(CL: TPSRuntimeClassImporter);
procedure RIRegister_TPrinterSetupDialog(CL: TPSRuntimeClassImporter);
{$ENDIF}
procedure RIRegister_TFontDialog(CL: TPSRuntimeClassImporter);
procedure RIRegister_TColorDialog(CL: TPSRuntimeClassImporter);
procedure RIRegister_TSaveDialog(CL: TPSRuntimeClassImporter);
procedure RIRegister_TOpenDialog(CL: TPSRuntimeClassImporter);
procedure RIRegister_TCommonDialog(CL: TPSRuntimeClassImporter);
procedure RIRegister_Dialogs(CL: TPSRuntimeClassImporter);

procedure Register;

implementation

uses
  uPSC_Dialogs, uPSR_Dialogs;

procedure Register;
begin
  RegisterComponents('Pascal Script', [TPSImport_Dialogs]);
end;

procedure SIRegister_Dialogs(CL: TPSPascalCompiler);
begin
  uPSC_Dialogs.SIRegister_Dialogs(CL);
end;

procedure SIRegister_TReplaceDialog(CL: TPSPascalCompiler);
begin
  SIRegister_Dialogs(CL);
end;

procedure SIRegister_TFindDialog(CL: TPSPascalCompiler);
begin
  SIRegister_Dialogs(CL);
end;

{$IFNDEF FPC}
procedure SIRegister_TPageSetupDialog(CL: TPSPascalCompiler);
begin
  SIRegister_Dialogs(CL);
end;

procedure SIRegister_TPrintDialog(CL: TPSPascalCompiler);
begin
  SIRegister_Dialogs(CL);
end;

procedure SIRegister_TPrinterSetupDialog(CL: TPSPascalCompiler);
begin
  SIRegister_Dialogs(CL);
end;
{$ENDIF}

procedure SIRegister_TFontDialog(CL: TPSPascalCompiler);
begin
  SIRegister_Dialogs(CL);
end;

procedure SIRegister_TColorDialog(CL: TPSPascalCompiler);
begin
  SIRegister_Dialogs(CL);
end;

procedure SIRegister_TSaveDialog(CL: TPSPascalCompiler);
begin
  SIRegister_Dialogs(CL);
end;

procedure SIRegister_TOpenDialog(CL: TPSPascalCompiler);
begin
  SIRegister_Dialogs(CL);
end;

procedure SIRegister_TCommonDialog(CL: TPSPascalCompiler);
begin
  SIRegister_Dialogs(CL);
end;

procedure RIRegister_Dialogs_Routines(S: TPSExec);
begin
  uPSR_Dialogs.RIRegister_Dialogs_Routines(S);
end;

procedure RIRegister_Dialogs(CL: TPSRuntimeClassImporter);
begin
  uPSR_Dialogs.RIRegister_Dialogs(CL);
end;

procedure RIRegister_TReplaceDialog(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTReplaceDialog(CL);
end;

procedure RIRegister_TFindDialog(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTFindDialog(CL);
end;

{$IFNDEF FPC}
procedure RIRegister_TPageSetupDialog(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTPageSetupDialog(CL);
end;

procedure RIRegister_TPrintDialog(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTPrintDialog(CL);
end;

procedure RIRegister_TPrinterSetupDialog(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTPrinterSetupDialog(CL);
end;
{$ENDIF}

procedure RIRegister_TFontDialog(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTFontDialog(CL);
end;

procedure RIRegister_TColorDialog(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTColorDialog(CL);
end;

procedure RIRegister_TSaveDialog(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTSaveDialog(CL);
end;

procedure RIRegister_TOpenDialog(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTOpenDialog(CL);
end;

procedure RIRegister_TCommonDialog(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTCommonDialog(CL);
end;

{ TPSImport_Dialogs }

procedure TPSImport_Dialogs.CompileImport1(CompExec: TPSScript);
begin
  SIRegister_Dialogs(CompExec.Comp);
end;

procedure TPSImport_Dialogs.ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter);
begin
  RIRegister_Dialogs(ri);
  RIRegister_Dialogs_Routines(CompExec.Exec);
end;

end.
