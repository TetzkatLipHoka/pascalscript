{ The defines of the call matrix, for MegaCalls.pas (through sec_calls.inc) and the units of its native routines. }

{ the three call layers: Rtti.Invoke is the default from Delphi 10 Seattle on, the rest uses x86.inc and x64.inc }
{$IFDEF FPC}
  {$DEFINE CA_CLASSIC}
  {$IFDEF CPUX64}
    {$IFDEF MSWINDOWS}
    {$DEFINE CA_NOHANDLER} { Free Pascal Win64 has no native stub for a script method: empty_methods_handler; Unix has x64sysvhandler.inc }
    {$ENDIF}
  {$ELSE}
    {$DEFINE CA_FPC32}
  {$ENDIF}
  {$IFNDEF MSWINDOWS}
    {$DEFINE CA_FPCUNIX} { safecall takes no open array there }
  {$ENDIF}
{$ELSE}
  {$IF CompilerVersion < 30}
    {$DEFINE CA_CLASSIC}
  {$IFEND}
  {$IFDEF PS_USECLASSICINVOKE}
    {$DEFINE CA_CLASSIC}
  {$ENDIF}
{$ENDIF}
{$IFNDEF CA_CLASSIC}
  {$DEFINE CA_RTTI}
{$ENDIF}
{$IFNDEF CA_NOHANDLER}
  {$DEFINE CA_HANDLER}
{$ENDIF}
{ E2158 missing @FinalizeArray for a local static array of Variant }
{$IFDEF VER150}{$DEFINE CA_NOVARSTATIC}{$ENDIF}
{$IFDEF VER200}{$DEFINE CA_NOVARSTATIC}{$ENDIF}
{$IFNDEF CPUX64}
  {$IFDEF VER300}{$DEFINE CA_NOVARSTATIC}{$ENDIF}
  {$IFDEF VER310}{$DEFINE CA_NOVARSTATIC}{$ENDIF}
{$ENDIF}

{ this configuration by name: what the matrix measured is looked up by it }
{$IFDEF FPC}
  {$IFDEF CPUX64}{$IFDEF MSWINDOWS}{$DEFINE CA_C_fpc64}{$ELSE}{$DEFINE CA_C_lx64}{$ENDIF}{$ELSE}{$DEFINE CA_C_fpc32}{$ENDIF}
{$ENDIF}
{$IFDEF VER150}{$DEFINE CA_C_D7}{$ENDIF}
{$IFDEF VER200}{$DEFINE CA_C_D2009}{$ENDIF}
{$IFDEF CPUX64}
  {$IFDEF VER300}{$DEFINE CA_C_10_64}{$ENDIF}
  {$IFDEF VER310}{$DEFINE CA_C_10_1_64}{$ENDIF}
  {$IFDEF VER320}{$DEFINE CA_C_10_2_64}{$ENDIF}
  {$IFDEF VER330}{$DEFINE CA_C_10_3_64}{$ENDIF}
  {$IFDEF VER340}{$DEFINE CA_C_10_4_64}{$ENDIF}
  {$IFDEF VER350}{$DEFINE CA_C_11_3_64}{$ENDIF}
  {$IFDEF VER360}{$IFDEF CA_CLASSIC}{$DEFINE CA_C_12_3c_64}{$ELSE}{$DEFINE CA_C_12_3_64}{$ENDIF}{$ENDIF}
  {$IFDEF VER370}{$DEFINE CA_C_13_2_64}{$ENDIF}
{$ELSE}
  {$IFDEF VER300}{$DEFINE CA_C_10_32}{$ENDIF}
  {$IFDEF VER310}{$DEFINE CA_C_10_1_32}{$ENDIF}
  {$IFDEF VER320}{$DEFINE CA_C_10_2_32}{$ENDIF}
  {$IFDEF VER330}{$DEFINE CA_C_10_3_32}{$ENDIF}
  {$IFDEF VER340}{$DEFINE CA_C_10_4_32}{$ENDIF}
  {$IFDEF VER350}{$DEFINE CA_C_11_3_32}{$ENDIF}
  {$IFDEF VER360}{$IFDEF CA_CLASSIC}{$DEFINE CA_C_12_3c_32}{$ELSE}{$DEFINE CA_C_12_3_32}{$ENDIF}{$ENDIF}
  {$IFDEF VER370}{$DEFINE CA_C_13_2_32}{$ENDIF}
{$ENDIF}
