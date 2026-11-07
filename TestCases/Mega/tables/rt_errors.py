"""The runtime errors of TPSError as a script meets them: uncaught, caught, by RaiseException and by what raises them.
Errors that only a host or damaged bytecode can bring are in sec_rt.inc and sec_rtload.inc."""
from megagen import N, A, S, E

SECTION = 'rterr'
TESTS = []


def n(*a, **k):
    TESTS.append(N(*a, **k))


def s(*x, **k):
    TESTS.append(S(*x, **k))


# (name as the script knows it and GetEnumName writes it, text of PSErrorToString with the parameter p)
ERR = [('ErNoError', 'No Error'), ('erCannotImport', 'Cannot Import p'), ('erInvalidType', 'Invalid Type'), ('ErInternalError', 'Internal error'),
       ('erInvalidHeader', 'Invalid Header'), ('erInvalidOpcode', 'Invalid Opcode'), ('erInvalidOpcodeParameter', 'Invalid Opcode Parameter'),
       ('erNoMainProc', 'no Main Proc'), ('erOutOfGlobalVarsRange', 'Out of Global Vars range'), ('erOutOfProcRange', 'Out of Proc Range'),
       ('ErOutOfRange', 'Out Of Range'), ('erOutOfStackRange', 'Out Of Stack Range'), ('ErTypeMismatch', 'Type Mismatch'),
       ('erUnexpectedEof', 'Unexpected End Of File'), ('erVersionError', 'Version error'), ('ErDivideByZero', 'divide by Zero'),
       ('ErMathError', 'Math error'), ('erCouldNotCallProc', 'Could not call proc (p)'), ('erOutofRecordRange', 'Out of Record Fields Range'),
       ('erOutOfMemory', 'Out Of Memory'), ('erException', 'Exception: p'), ('erNullPointerException', 'Null Pointer Exception'),
       ('erNullVariantError', 'Null variant error'), ('erInterfaceNotSupported', 'Interface not supported'), ('erCustomError', 'p')]

for i, (e, text) in enumerate(ERR):
    uncaught = '1,2' if i == 0 else ('1#R:erCustomError:p' if e == 'erCustomError' else f'1#R:{e}')
    s(f'{e} uncaught', f"RI(1); RaiseException({e}, 'p'); RI(2);", want=uncaught)
    if i:
        s(f'{e} caught', f"try RaiseException({e}, 'p'); RN('no'); except RI(Ord(ExceptionType)); RS(ExceptionParam); RS(ExceptionToString(ExceptionType, ExceptionParam)); end; RN('after');",
          want=f'{i},p,{text},after')
    s(f'{e} ExceptionToString', f"RS(ExceptionToString({e}, 'p'));", want=text)
    # with no text of its own an error carries its standard one, as CMD_Err makes it
    empty = {'erCannotImport': 'Cannot Import ', 'erException': 'Exception: ', 'erCouldNotCallProc': 'Could not call proc', 'erCustomError': ''}.get(e, text)
    s(f'{e} ExceptionToString no parameter', f"RS(ExceptionToString({e}, ''));", want=empty)
    if i:
        s(f'{e} caught no parameter', f"try RaiseException({e}, ''); except RS(ExceptionParam); end;", want=empty)

s('erCouldNotCallProc text within', "RS(ExceptionToString(erCouldNotCallProc, 'x Could not call proc y'));", want='x Could not call proc y')
s('past the last error', "RS(ExceptionToString(TIFException(25), 'p'));", want='Unknown error')
s('far past the last error', "RS(ExceptionToString(TIFException(200), 'p'));", want='Unknown error')
s('cannot import cuts control characters', "RS(ExceptionToString(erCannotImport, 'ab' + #1 + 'cd'));", want='Cannot Import ab')
s('error past the enumeration raised', "RaiseException(TIFException(25), 'p');", want='#R:erOutOfArrayRange')
s('error past the enumeration caught', "try RaiseException(TIFException(25), 'p'); except RI(Ord(ExceptionType)); RS(ExceptionParam); end;", want='25,p')
s('uncaught custom with empty text', "RaiseException(erCustomError, '');", want='#R:erCustomError:')

# ---- ExceptionType and friends outside a handler
s('ExceptionType outside', 'RI(Ord(ExceptionType));', want='0')
s('ExceptionParam outside', 'RI(Length(ExceptionParam));', want='0')
s('ExceptionProc outside', 'RU(ExceptionProc);', want='4294967295')
s('ExceptionPos outside', 'RU(ExceptionPos);', want='4294967295')
s('ExceptionType inside a try, no error', 'try RI(Ord(ExceptionType)); except end;', want='0')
s('ExceptionParam inside a try, no error', 'try RI(Length(ExceptionParam)); except end;', want='0')
s('ExceptionProc inside a try, no error', 'try RU(ExceptionProc); except end;', want='4294967295')
s('ExceptionPos inside a try, no error', 'try RU(ExceptionPos); except end;', want='4294967295')
s('ExceptionType after a handler', "try RaiseException(erCustomError, 'x'); except end; RI(Ord(ExceptionType));", want='0')
AFTER = 'BUG: after a handler ExceptionType is erNoError, the text and place of the handled error stay (TPSExec.ExceptionProc clears only ExEx, uPSRuntime.pas:3392)'
s('ExceptionParam after a handler', "try RaiseException(erCustomError, 'x'); except end; RI(Length(ExceptionParam));", want='0', known=AFTER)
s('ExceptionProc after a handler', "try RaiseException(erCustomError, 'x'); except end; RU(ExceptionProc);", want='4294967295', known=AFTER)
s('ExceptionPos after a handler', "try RaiseException(erCustomError, 'x'); except end; RU(ExceptionPos);", want='4294967295', known=AFTER)
s('ExceptionProc in a handler', "try RaiseException(erCustomError, 'x'); except RB(ExceptionProc <> 4294967295); end;", want='T')
s('ExceptionPos in a handler', "try RaiseException(erCustomError, 'x'); except RB(ExceptionPos <> 4294967295); RB(ExceptionPos > 0); end;", want='T,T')
s('ExceptionProc names the raising routine',
  "try Boom; except a := ExceptionProc; end; try RaiseException(erCustomError, 'y'); except RB(a <> ExceptionProc); end;",
  "var a: Cardinal;\nprocedure Boom;\nbegin\n  RaiseException(erCustomError, 'x');\nend;\n", want='T')
s('ExceptionType in nested handler',
  "try RaiseException(erCustomError, 'a'); except try RaiseException(ErMathError, 'b'); except RI(Ord(ExceptionType)); RS(ExceptionParam); end; RI(Ord(ExceptionType)); RS(ExceptionParam); end;",
  want='16,b,24,a')
s('ExceptionType in a finally without error', "try RI(1); finally RI(Ord(ExceptionType)); end;", want='1,0')
s('ExceptionType in a finally with error',
  "try try RaiseException(erCustomError, 'a'); finally RI(Ord(ExceptionType)); RI(Length(ExceptionParam)); end; except RS(ExceptionParam); end;",
  want='?')

# ---- RaiseLastException
s('RaiseLastException outside', 'RaiseLastException; RI(1);', want='1')
s('RaiseLastException in a try without error', 'try RaiseLastException; RI(1); except RI(2); end;', want='1')
s('RaiseLastException in a handler', "try try RaiseException(erCustomError, 'a'); except RaiseLastException; RN('no'); end; except RS(ExceptionParam); end;", want='a')
s('RaiseLastException uncaught', "try RaiseException(erCustomError, 'a'); except RI(1); RaiseLastException; RI(2); end; RI(3);", want='1#R:erCustomError:a')
s('RaiseLastException keeps the type', "try try RaiseException(ErMathError, 'a'); except RaiseLastException; end; except RI(Ord(ExceptionType)); end;", want='16')
s('RaiseLastException through a finally',
  "try try try RaiseException(erCustomError, 'a'); except RaiseLastException; end; finally RN('f'); end; except RS(ExceptionParam); end;", want='f,a')
s('RaiseLastException in a called routine',
  "try try RaiseException(erCustomError, 'a'); except Again; end; except RS(ExceptionParam); end;",
  'procedure Again;\nbegin\n  RaiseLastException;\nend;\n', want='a')
s('RaiseLastException inner of two',
  "try RaiseException(erCustomError, 'a'); except try try RaiseException(erCustomError, 'b'); except RaiseLastException; end; except RS(ExceptionParam); end; RS(ExceptionParam); end;",
  want='b,a')
s('RaiseLastException twice', "try try RaiseException(erCustomError, 'a'); except RaiseLastException; RaiseLastException; end; except RS(ExceptionParam); end;", want='a')
s('RaiseLastException position kept',
  "try try RaiseException(erCustomError, 'a'); except p := ExceptionPos; RaiseLastException; end; except RB(p = ExceptionPos); end;", 'var p: Cardinal;', want='T')
s('RaiseLastException in a finally',
  "try try RaiseException(erCustomError, 'a'); finally RaiseLastException; RN('f'); end; except RS(ExceptionParam); end;", want='?')

# ---- what raises them
BOOM = "function Boom: Integer;\nbegin\n  Result := StrToInt('x');\nend;\n"
for t, v in [('Integer', '0'), ('Byte', '0'), ('Word', '0'), ('ShortInt', '0'), ('SmallInt', '0'), ('Cardinal', '0'), ('Int64', '0'), ('UInt64', '0')]:
    n(f'div by zero {t}', f"a := 7; b := {v}; try RI(a div b); except RN('caught'); end;", f'var a, b: {t};')
    n(f'mod by zero {t}', f"a := 7; b := {v}; try RI(a mod b); except RN('caught'); end;", f'var a, b: {t};')
    s(f'div by zero uncaught {t}', f'a := 7; b := {v}; RI(a div b);', f'var a, b: {t};', want='#R:ErDivideByZero')
    s(f'mod by zero uncaught {t}', f'a := 7; b := {v}; RI(a mod b);', f'var a, b: {t};', want='#R:ErDivideByZero')
s('div by zero type', "a := 7; b := 0; try RI(a div b); except RI(Ord(ExceptionType)); RB(Length(ExceptionParam) > 0); end;", 'var a, b: Integer;', want='15,T')
s('div by zero, the assigning form', 'a := 7; b := 0; a := a div b; RI(a);', 'var a, b: Integer;', want='#R:ErDivideByZero')
s('div by zero in a routine', 'RI(F(0));', 'function F(x: Integer): Integer;\nbegin\n  Result := 1 div x;\nend;\n', want='#R:ErDivideByZero')
s('divide by zero, floats, stays with the mask', "a := 1; b := 0; try a := a / b; except RN('caught'); end;", 'var a, b: Double;', want='?')

# erOutofRecordRange: a value past the set in "in". Delphi answers False, a script stops
INK = 'BUG: x in [..] of an Integer past the set is False in Delphi, DoBooleanCalc raises erOutofRecordRange (uPSRuntime.pas:7616)'
n('in, past a constant set', 'i := 300; RB(i in [1, 2]);', 'var i: Integer;')
n('in, negative', 'i := -1; RB(i in [1, 2]);', 'var i: Integer;')
n('in, negative, of a set variable', 'i := -1; x := [1]; RB(i in x);', 'var i: Integer; x: set of Byte;', known=INK)
n('in, past a set variable', 'i := 256; x := [1]; RB(i in x);', 'var i: Integer; x: set of Byte;', known=INK)
s('in, past an enum set', 'b := 200; x := []; RB(TE(b) in x);', 'type TE = (e0, e1);\nvar x: set of TE; b: Byte;', want='#R:erOutofRecordRange')
s('in, caught', 'b := 200; x := []; try RB(TE(b) in x); except RI(Ord(ExceptionType)); end;', 'type TE = (e0, e1);\nvar x: set of TE; b: Byte;', want='18')

# erNullPointerException
PROC = 'type TP = procedure(x: Integer);\nvar p: TP;'
s('call of a nil procedural', 'p := nil; RI(1); p(2); RI(3);', PROC, want='1#R:erNullPointerException')
s('call of a fresh procedural', 'RI(1); p(2); RI(3);', PROC, want='1#R:erNullPointerException')
s('call of a nil procedural caught', 'p := nil; try p(2); except RI(Ord(ExceptionType)); end;', PROC, want='21')

# erCouldNotCallProc, ErTypeMismatch
s('Low of a Double, caught', 'try RI(Low(d)); except RI(Ord(ExceptionType)); end;', 'var d: Double;', want='17')
s('Inc of a Double, caught', 'try Inc(d); except RI(Ord(ExceptionType)); end;', 'var d: Double;', want='17')
s('Length of an Integer, caught', 'try RI(Length(i)); except RI(Ord(ExceptionType)); end;', 'var i: Integer;', want='12')

# erException: what a routine raised, with its message. The class of exception stays behind in the run
s('StrToInt caught', "try RI(StrToInt('x')); except RI(Ord(ExceptionType)); RB(Pos('x', ExceptionParam) > 0); end;", want='20,T')
s('StrToInt in ExceptionToString', "try RI(StrToInt('x')); except RB(Pos('Exception: ', ExceptionToString(ExceptionType, ExceptionParam)) = 1); end;", want='T')

# array bounds
s('array index past', 'SetLength(a, 2); i := 2; RI(a[i]);', 'var a: array of Integer; i: Integer;', want='#R:erCustomError:Array index out of bounds (2). Length is 2.')
s('array index negative', 'SetLength(a, 2); i := -1; RI(a[i]);', 'var a: array of Integer; i: Integer;', want='#R:erCustomError:Array index out of bounds (-1). Length is 2.')
s('array index of an empty array', 'i := 0; RI(a[i]);', 'var a: array of Integer; i: Integer;', want='#R:erCustomError:Array index out of bounds (0). Length is 0.')
s('array constant index past', 'SetLength(a, 2); RI(a[2]);', 'var a: array of Integer;', want='#R:erCustomError:Array index out of bounds (2). Length is 2.')
s('array store past', 'SetLength(a, 2); i := 5; a[i] := 1;', 'var a: array of Integer; i: Integer;', want='#R:erCustomError:Array index out of bounds (5). Length is 2.')
s('array index caught', 'SetLength(a, 2); i := 2; try RI(a[i]); except RI(Ord(ExceptionType)); RS(ExceptionParam); end;', 'var a: array of Integer; i: Integer;', want='24,Array index out of bounds (2). Length is 2.')
s('static index past', 'i := 2; RI(a[i]);', 'var a: array[0..1] of Integer; i: Integer;', want='#R:erCustomError:Static array index out of bounds (2). Length is 2.')
s('static index below', 'i := 4; RI(a[i]);', 'var a: array[5..6] of Integer; i: Integer;', want='#R:erCustomError:Static array index out of bounds (-1). Length is 2.')
s('static index past with offset', 'i := 7; RI(a[i]);', 'var a: array[5..6] of Integer; i: Integer;', want='#R:erCustomError:Static array index out of bounds (2). Length is 2.')
s('Int64 index past Cardinal', 'SetLength(a, 2); i := 4294967296; RI(a[i]);', 'var a: array of Integer; i: Int64;', want='#R:erCustomError:Array index out of bounds (-1). Length is 2.')
s('Int64 index negative', 'SetLength(a, 2); i := -1; RI(a[i]);', 'var a: array of Integer; i: Int64;', want='#R:erCustomError:Array index out of bounds (-1). Length is 2.')
s('UInt64 index past Cardinal', 'SetLength(a, 2); i := 4294967296; RI(a[i]);', 'var a: array of Integer; i: UInt64;', want='#R:erCustomError:Array index out of bounds (-1). Length is 2.')

# an error stops the script where it stands; what ran before it counts
s('nothing after an uncaught error', "RI(1); RaiseException(erCustomError, 'x'); RI(2);", want='1#R:erCustomError:x')
s('uncaught in a routine', "RI(1); P; RI(2);", "procedure P;\nbegin\n  RaiseException(erCustomError, 'x');\n  RI(3);\nend;\n", want='1#R:erCustomError:x')
s('finally runs for an uncaught error', "try RaiseException(erCustomError, 'x'); finally RI(1); end; RI(2);", want='1#R:erCustomError:x')
s('finally of each level', "try try RaiseException(erCustomError, 'x'); finally RI(1); end; finally RI(2); end; RI(3);", want='1,2#R:erCustomError:x')
s('error in a finally replaces', "try RaiseException(erCustomError, 'a'); finally RaiseException(erCustomError, 'b'); end;", want='#R:erCustomError:b')
s('error in a handler replaces', "try RaiseException(erCustomError, 'a'); except RaiseException(erCustomError, 'b'); end;", want='#R:erCustomError:b')
s('error in a handler goes to the outer', "try try RaiseException(erCustomError, 'a'); except RaiseException(erCustomError, 'b'); end; except RS(ExceptionParam); end;", want='b')
