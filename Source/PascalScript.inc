{----------------------------------------------------------------------------}
{ RemObjects Pascal Script                                                   }
{                                                                            }
{ compiler: Delphi 2 and up, Kylix 3 and up                                  }
{ platform: Win32, Linux                                                     }
{                                                                            }
{ (c)opyright RemObjects Software. all rights reserved.                      }
{                                                                            }
{----------------------------------------------------------------------------}


{$INCLUDE eDefines.inc}

{$IFDEF FPC}
  {$H+} // the mode comes with PascalScriptFPC.inc: FPC refuses a second {$MODE}
{$ENDIF FPC}

{$IFNDEF FPC}
  {$IFDEF VER125}{C4}{$B-}{$X+}{$T-}{$H+}{$ENDIF}
  {$IFDEF VER110}{C3}{$B-}{$X+}{$T-}{$H+}{$ENDIF}
  {$IFDEF VER93}{C1}{$B-}{$X+}{$T-}{$H+}{$ENDIF}

  {$IFDEF DELPHI4UP}
    {$DEFINE PS_HAVEVARIANT}
    {$DEFINE PS_DYNARRAY}
  {$ENDIF}
{$ENDIF !FPC}

{$IFNDEF FPC}
  {$B-}{$X+}{$T-}{$H+}
{$ELSE}
  {$R-}{$Q-}
{$ENDIF}

{$IFNDEF FPC}
  {$IFNDEF DELPHI4UP}
    {$IFNDEF LINUX}
      {$DEFINE PS_NOINT64}
      {$DEFINE PS_NOUINT64}
    {$ENDIF !LINUX}
  {$ENDIF !DELPHI4UP}

  {$IFDEF DELPHI2}
    {$DEFINE PS_NOINT64}
    {$DEFINE PS_NOUINT64}
    {$DEFINE PS_NOWIDESTRING}
    {$B-}{$X+}{$T-}{$H+}
  {$ENDIF}

  {$IFDEF LINUX}{KYLIX}{$DEFINE CLX}{$DEFINE DELPHI3UP}{$DEFINE DELPHI6UP}{$ENDIF}
{$ENDIF !FPC}
{$R-}{$Q-}


{
Defines:
  PS_NOSMARTLIST    - Don't use the smart list option
  PS_NOIDISPATCH
  PS_NOWIDESTRING
  PS_NOINT64
  PS_NOUINT64
  PS_DELPHIDIV      - / of two integers is a real and div of a real an error, as in
                      Delphi; without it / divides integers as div does
  PS_USECLASSICINVOKE
  PS_USESSUPPORT
  PS_NATIVESTRINGS  - Char/PChar/string (and TbtChar/TbtPChar/TbtString) follow the
                      host compiler's native types (Delphi 2009+ = Unicode);
                      without it the Ansi types are used
}

{$DEFINE PS_NATIVESTRINGS} { optional: default: defined }
{$DEFINE PS_DELPHIDIV}     { optional: default: defined }
{$DEFINE PS_USESSUPPORT}   { optional: default: defined }

{$UNDEF DEBUG}

{$IFDEF CLX}
{$DEFINE PS_NOIDISPATCH} // not implemented
{$ENDIF}
{$IFNDEF MSWINDOWS}
  {$DEFINE PS_NOIDISPATCH} // not implemented
{$ENDIF}

{$IFDEF CPUX64}
  {.$UNDEF PS_NOINT64}
  {.$UNDEF PS_NOUINT64}
{$ENDIF}

{$IFDEF FPC}
  {$I PascalScriptFPC.inc}
  {$DEFINE class_helper_present}
  {$IFDEF FPC_HAS_TYPE_EXTENDED}
    {$DEFINE TExtended80Rec_present}
  {$ENDIF}
  
//  {$warn 4015 off}  // FPC: Hint: Use DIV instead to get an integer result
//  {$warn 4035 off}  // FPC: Hint: Mixing signed expressions and longwords gives a 64bit result
//  {$warn 4055 off}  // FPC: Hint: Conversion between ordinals and pointers is not portable
//  {$warn 4056 off}  // FPC: Warning: Conversion between ordinals and pointers is not portable
//  {$warn 4081 off}  // FPC: Hint: Converting the operands to "$1" before doing the multiply could prevent overflow errors.
//  {-warn 5057 off}  // FPC: Hint: Local variable "$1" does not seem to be initialized  
{$ELSE !FPC}
  { Delphi 2005 and 2006 stop with an internal error on a class derived directly from one that a run-time
    library unit the declaring unit uses has a class helper for, so they take the procedure form, as Delphi 7 does }
  {$IFDEF DELPHI2007UP}
    {$DEFINE class_helper_present}
  {$ENDIF}

  {$IFDEF DELPHI16UP}
    {$DEFINE TExtended80Rec_present}
  {$ENDIF}

  {$IFDEF DELPHI18UP} // DELPHIXE4 UP
    {$ZEROBASEDSTRINGS OFF}
  {$ENDIF}
  
  {$IFDEF DELPHI25UP} // 10.2: 10 and 10.1 reject these names with E1030
    {$WARN IMPLICIT_INTEGER_CAST_LOSS OFF}  // W1071
    {$WARN IMPLICIT_CONVERSION_LOSS OFF}    // W1072
    {$WARN COMBINING_SIGNED_UNSIGNED64 OFF}
  {$ENDIF}

  {$IFDEF DELPHI16UP} // XE2

    {$WARN IMPLICIT_STRING_CAST OFF}      // W1057
    {$WARN IMPLICIT_STRING_CAST_LOSS OFF} // W1058
    {$WARN EXPLICIT_STRING_CAST OFF}      // W1059
    {$WARN EXPLICIT_STRING_CAST_LOSS OFF} // W1060
    
    {$LEGACYIFEND ON}
  {$ENDIF}

  {$WARN UNSAFE_CAST OFF} // W1048
  {$WARN UNSAFE_TYPE OFF}
  {$WARN UNSAFE_CODE OFF}
  {$WARN SYMBOL_PLATFORM OFF}
  {$WARN SYMBOL_DEPRECATED OFF}
{$ENDIF !FPC}

{$IFDEF CPUX64}
  {$UNDEF PS_NOINT64}

  {$IFDEF TExtended80Rec_present}
    { ^ This combination is not True on FPC }
    {$DEFINE CPU64_and_TExtended80Rec_present}
  {$ENDIF}
{$ENDIF}