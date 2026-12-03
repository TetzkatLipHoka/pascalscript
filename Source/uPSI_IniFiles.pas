unit uPSI_IniFiles;
{ IniFiles for TPSScript: the plugin and the entry points this unit had (UnitParser v0.7), now around the generated
  import of IniFiles (uPSC_IniFiles, uPSR_IniFiles, Generator/emit.py): Delphi's and Free Pascal's (fcl-base). The
  compile side registers the class libraries its classes need itself (Classes); the run time side needs theirs
  registered too (RIRegister_Std, RIRegister_Classes). }
{$I PascalScript.inc}
interface

uses
  SysUtils, Classes, uPSComponent, uPSRuntime, uPSCompiler;

type
  TPSImport_IniFiles = class(TPSPlugin)
  public
    procedure CompileImport1(CompExec: TPSScript); override;
    procedure ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter); override;
  end;

{ compile-time registration functions: the whole library, each of them }
procedure SIRegister_TIniFile(CL: TPSPascalCompiler);
procedure SIRegister_TMemIniFile(CL: TPSPascalCompiler);
procedure SIRegister_THashedStringList(CL: TPSPascalCompiler);
procedure SIRegister_TStringHash(CL: TPSPascalCompiler);
procedure SIRegister_TCustomIniFile(CL: TPSPascalCompiler);
procedure SIRegister_IniFiles(CL: TPSPascalCompiler);

{ run-time registration functions: the class, the whole library }
procedure RIRegister_TIniFile(CL: TPSRuntimeClassImporter);
procedure RIRegister_TMemIniFile(CL: TPSRuntimeClassImporter);
procedure RIRegister_THashedStringList(CL: TPSRuntimeClassImporter);
procedure RIRegister_TStringHash(CL: TPSRuntimeClassImporter);
procedure RIRegister_TCustomIniFile(CL: TPSRuntimeClassImporter);
procedure RIRegister_IniFiles(CL: TPSRuntimeClassImporter);

procedure Register;

implementation

uses
  uPSC_IniFiles, uPSR_IniFiles;

procedure Register;
begin
  RegisterComponents('Pascal Script', [TPSImport_IniFiles]);
end;

procedure SIRegister_IniFiles(CL: TPSPascalCompiler);
begin
  uPSC_IniFiles.SIRegister_IniFiles(CL);
end;

procedure SIRegister_TIniFile(CL: TPSPascalCompiler);
begin
  SIRegister_IniFiles(CL);
end;

procedure SIRegister_TMemIniFile(CL: TPSPascalCompiler);
begin
  SIRegister_IniFiles(CL);
end;

procedure SIRegister_THashedStringList(CL: TPSPascalCompiler);
begin
  SIRegister_IniFiles(CL);
end;

procedure SIRegister_TStringHash(CL: TPSPascalCompiler);
begin
  SIRegister_IniFiles(CL);
end;

procedure SIRegister_TCustomIniFile(CL: TPSPascalCompiler);
begin
  SIRegister_IniFiles(CL);
end;

procedure RIRegister_IniFiles(CL: TPSRuntimeClassImporter);
begin
  uPSR_IniFiles.RIRegister_IniFiles(CL);
end;

procedure RIRegister_TIniFile(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTIniFile(CL);
end;

procedure RIRegister_TMemIniFile(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTMemIniFile(CL);
end;

procedure RIRegister_THashedStringList(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTHashedStringList(CL);
end;

procedure RIRegister_TStringHash(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTStringHash(CL);
end;

procedure RIRegister_TCustomIniFile(CL: TPSRuntimeClassImporter);
begin
  RIRegisterTCustomIniFile(CL);
end;

{ TPSImport_IniFiles }

procedure TPSImport_IniFiles.CompileImport1(CompExec: TPSScript);
begin
  SIRegister_IniFiles(CompExec.Comp);
end;

procedure TPSImport_IniFiles.ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter);
begin
  RIRegister_IniFiles(ri);
end;

end.
