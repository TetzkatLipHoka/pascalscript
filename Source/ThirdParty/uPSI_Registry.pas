unit uPSI_Registry;
{ Registry for TPSScript: the plugin and the entry points this unit had (UnitParser v0.7), now around the generated
  import of Registry (uPSC_Registry, uPSR_Registry, Generator/emit.py): Delphi's, with the root keys of Windows it
  registered (HKEY_CURRENT_USER ...), and Free Pascal's (fcl-registry). The compile side registers the class
  libraries its classes need itself (Classes, IniFiles: TRegistryIniFile is a TCustomIniFile); the run time side needs
  theirs registered too (RIRegister_Std, RIRegister_Classes, RIRegister_IniFiles). }
{$I PascalScript.inc}
interface

uses
  SysUtils, Classes, uPSComponent, uPSRuntime, uPSCompiler;

type
  TPSImport_Registry = class(TPSPlugin)
  public
    procedure CompileImport1(CompExec: TPSScript); override;
    procedure ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter); override;
  end;

{ compile-time registration functions: the whole library, each of them }
procedure SIRegister_TRegistryIniFile(CL: TPSPascalCompiler);
procedure SIRegister_TRegIniFile(CL: TPSPascalCompiler);
procedure SIRegister_TRegistry(CL: TPSPascalCompiler);
procedure SIRegister_Registry(CL: TPSPascalCompiler);

{ run-time registration functions: the class, the whole library }
procedure RIRegister_TRegistryIniFile(CL: TPSRuntimeClassImporter);
procedure RIRegister_TRegIniFile(CL: TPSRuntimeClassImporter);
procedure RIRegister_TRegistry(CL: TPSRuntimeClassImporter);
procedure RIRegister_Registry(CL: TPSRuntimeClassImporter);

procedure Register;

implementation

uses
  uPSC_Registry, uPSR_Registry;

procedure Register;
begin
  RegisterComponents('Pascal Script', [TPSImport_Registry]);
end;

procedure SIRegister_Registry(CL: TPSPascalCompiler);
begin
  uPSC_Registry.SIRegister_Registry(CL);
end;

procedure SIRegister_TRegistryIniFile(CL: TPSPascalCompiler);
begin
  SIRegister_Registry(CL);
end;

procedure SIRegister_TRegIniFile(CL: TPSPascalCompiler);
begin
  SIRegister_Registry(CL);
end;

procedure SIRegister_TRegistry(CL: TPSPascalCompiler);
begin
  SIRegister_Registry(CL);
end;

procedure RIRegister_Registry(CL: TPSRuntimeClassImporter);
begin
  uPSR_Registry.RIRegister_Registry(CL);
end;

procedure RIRegister_TRegistryIniFile(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTRegistryIniFile(CL);
end;

procedure RIRegister_TRegIniFile(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTRegIniFile(CL);
end;

procedure RIRegister_TRegistry(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTRegistry(CL);
end;

{ TPSImport_Registry }

procedure TPSImport_Registry.CompileImport1(CompExec: TPSScript);
begin
  SIRegister_Registry(CompExec.Comp);
end;

procedure TPSImport_Registry.ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter);
begin
  RIRegister_Registry(ri);
  RIRegister_Registry_Routines(CompExec.Exec);
end;

end.
