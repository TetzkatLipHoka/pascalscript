unit uPSI_Mask;
{ Mask for TPSScript: the plugin this unit had (UnitParser v0.5), now around the generated import of Delphi's Mask and
  MaskUtils and of the LCL's MaskEdit (uPSC_Mask, uPSR_Mask, Generator/emit.py). The compile side registers the class
  libraries its members name itself; TCustomMaskEdit is a TCustomEdit, registered where StdCtrls' TCustomEdit is. The
  run time side needs theirs registered too (the plugins of Classes, Graphics, Controls, StdCtrls ...). }
{$I PascalScript.inc}
interface

uses
  SysUtils, Classes, uPSComponent, uPSCompiler, uPSRuntime;

type
  TPSImport_Mask = class(TPSPlugin)
  public
    procedure CompOnUses(CompExec: TPSScript); override;
    procedure ExecOnUses(CompExec: TPSScript); override;
    procedure CompileImport1(CompExec: TPSScript); override;
    procedure CompileImport2(CompExec: TPSScript); override;
    procedure ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter); override;
    procedure ExecImport2(CompExec: TPSScript; const ri: TPSRuntimeClassImporter); override;
  end;

implementation

uses
  uPSC_Mask, uPSR_Mask;

{ TPSImport_Mask }

procedure TPSImport_Mask.CompOnUses(CompExec: TPSScript);
begin
  { nothing }
end;

procedure TPSImport_Mask.ExecOnUses(CompExec: TPSScript);
begin
  { nothing }
end;

procedure TPSImport_Mask.CompileImport1(CompExec: TPSScript);
begin
  SIRegister_Mask(CompExec.Comp);
end;

procedure TPSImport_Mask.CompileImport2(CompExec: TPSScript);
begin
  { nothing }
end;

procedure TPSImport_Mask.ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter);
begin
  RIRegister_Mask(ri);
  RIRegister_Mask_Routines(CompExec.Exec);
end;

procedure TPSImport_Mask.ExecImport2(CompExec: TPSScript; const ri: TPSRuntimeClassImporter);
begin
  { nothing }
end;

end.
