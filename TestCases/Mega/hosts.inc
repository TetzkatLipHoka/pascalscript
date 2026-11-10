{ What the sections' scripts can call beyond the sinks of MegaCore. A table names these as COMP and EXEC.
  Host routines for one section belong into that section's own sec_*.inc. }

procedure CompLibs(Sender: TPSPascalCompiler);
begin
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, True);
  RegisterDateTimeLibrary_C(Sender);
  RegisterSysUtilsLibrary_C(Sender);
  RegisterMathLibrary_C(Sender);
  RegisterStrUtilsLibrary_C(Sender);
end;

procedure ExecLibs(Exec: TPSExec);
begin
  if GRuntimeClasses = nil then
  begin
    GRuntimeClasses := TPSRuntimeClassImporter.Create;
    RIRegister_Std(GRuntimeClasses);
    RIRegister_Classes(GRuntimeClasses, True);
  end;
  RegisterClassLibraryRuntime(Exec, GRuntimeClasses);
  RIRegister_Classes_Routines(Exec);
  RegisterDateTimeLibrary_R(Exec);
  RegisterSysUtilsLibrary_R(Exec);
  RegisterMathLibrary_R(Exec);
  RegisterStrUtilsLibrary_R(Exec);
end;
