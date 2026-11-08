  { FPC has no CompilerVersion. 23 is what the version guards of this library need to select what
    FPC has: the StrToUInt64 family and UIntToStr (no fallbacks), but no newer overloads either }
  {$MACRO ON}
  {$DEFINE CompilerVersion:=23}

  {.$DEFINE FPC_UNICODE}

  {$IFDEF FPC_UNICODE}
    {$MODE DELPHIUNICODE}
    {$DEFINE UNICODE}
  {$ELSE}
    {$MODE DELPHI}
  {$ENDIF}

  {$IF (defined(cpuaarch64) or defined(cpuarm))}
    {$DEFINE USEINVOKECALL}
  {$IFEND}

  {$DEFINE PS_HAVEVARIANT}
  {$DEFINE PS_DYNARRAY}
  {$ifndef mswindows}
    {$DEFINE PS_NOIDISPATCH}
  {$endif}
  {$if (fpc_version>2) or ((fpc_version=2) and ((fpc_release=2) and (fpc_patch>=4)) or (fpc_release>2))}
    {$UNDEF FPC_OLD_FIX}
    {$DEFINE PS_STACKALIGN}
    {$UNDEF PS_FPCSTRINGWORKAROUND}
    {$DEFINE PS_RESBEFOREPARAMETERS}
    {$DEFINE x64_string_result_as_varparameter}
    {$ifdef mswindows}
      {$if (fpc_version>2) or ((fpc_version=2) and (fpc_release>5))}
       {$DEFINE PS_FPC_HAS_COM}
      {$IFEND}
    {$endif}
  {FreePascal 2.3.1 and above has much Delphi compatibility bugs fixed}
  {$else}
    {$DEFINE FPC_OLD_FIX}
    {$DEFINE PS_FPCSTRINGWORKAROUND}
  {$ifend}
  {$DEFINE DELPHI3UP}
  { FPC_UNICODE: string is UnicodeString, as from Delphi 2009 on (upstream PR #324) }
  {$IFDEF FPC_UNICODE}
    {$DEFINE DELPHI4UP}
    {$DEFINE DELPHI2009UP}
  {$ENDIF}
  {$DEFINE DELPHI6UP}
  { fcl-db declares TObjectField, TArrayField, TField.ParentField, TFieldDefs.ParentDef,
    TDataSet.SparseArrays and TFieldDef's child definitions from Free Pascal 3.2.4 on }
  {$IF FPC_FULLVERSION < 30204}
    {$DEFINE PS_FCLDB_NO_OBJECT_FIELD}
  {$IFEND}
