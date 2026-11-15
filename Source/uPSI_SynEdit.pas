unit uPSI_SynEdit;
{ SynEdit for TPSScript: the plugin and the entry points this unit had (UnitParser v0.7), now around the generated
  import of SynEdit's core in its three lines (uPSC_SynEdit, uPSR_SynEdit, Generator/emit.py). The compile side
  registers the class libraries its classes need itself; the run time side needs theirs registered too (the
  plugins of Classes, Graphics, Controls, Forms ...). }
interface

uses
  SysUtils, Classes, uPSComponent, uPSRuntime, uPSCompiler;

type
  TPSImport_SynEdit = class(TPSPlugin)
  public
    procedure CompileImport1(CompExec: TPSScript); override;
    procedure ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter); override;
  end;

{ the whole library; the class entries of the old unit register it whole too }
procedure SIRegister_SynEdit(CL: TPSPascalCompiler);
procedure RIRegister_SynEdit(CL: TPSRuntimeClassImporter);
procedure SIRegister_TSynEdit(CL: TPSPascalCompiler);
procedure SIRegister_TCustomSynEdit(CL: TPSPascalCompiler);
procedure SIRegister_TSynEditPlugin(CL: TPSPascalCompiler);
procedure SIRegister_TSynEditMarkList(CL: TPSPascalCompiler);
procedure SIRegister_TSynEditMark(CL: TPSPascalCompiler);

procedure Register;

implementation

uses
  uPSC_SynEdit, uPSR_SynEdit;

procedure Register;
begin
  RegisterComponents('Pascal Script', [TPSImport_SynEdit]);
end;

procedure SIRegister_SynEdit(CL: TPSPascalCompiler);
begin
  uPSC_SynEdit.SIRegister_SynEdit(CL);
end;

procedure RIRegister_SynEdit(CL: TPSRuntimeClassImporter);
begin
  uPSR_SynEdit.RIRegister_SynEdit(CL);
end;

procedure SIRegister_TSynEdit(CL: TPSPascalCompiler);
begin
  SIRegister_SynEdit(CL);
end;

procedure SIRegister_TCustomSynEdit(CL: TPSPascalCompiler);
begin
  SIRegister_SynEdit(CL);
end;

procedure SIRegister_TSynEditPlugin(CL: TPSPascalCompiler);
begin
  SIRegister_SynEdit(CL);
end;

procedure SIRegister_TSynEditMarkList(CL: TPSPascalCompiler);
begin
  SIRegister_SynEdit(CL);
end;

procedure SIRegister_TSynEditMark(CL: TPSPascalCompiler);
begin
  SIRegister_SynEdit(CL);
end;

{ TPSImport_SynEdit }

procedure TPSImport_SynEdit.CompileImport1(CompExec: TPSScript);
begin
  SIRegister_SynEdit(CompExec.Comp);
end;

procedure TPSImport_SynEdit.ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter);
begin
  RIRegister_SynEdit(ri);
  RIRegister_SynEdit_Routines(CompExec.Exec);
end;

end.
