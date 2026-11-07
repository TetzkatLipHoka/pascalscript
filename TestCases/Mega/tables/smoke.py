"""A few entries of each kind: if these hold, the pipeline holds."""
from megagen import N, A, S, E, H

SECTION = 'smoke'
TESTS = [
    N('integer', 'RI(2 + 3);'),
    N('variable', 'a := 40; RI(a + 2);', 'var a: Integer;'),
    N('string', "s := 'ab'; s := s + 'c'; RS(s); RI(Length(s));", 'var s: string;'),
    N('function', 'RI(F(20));', 'function F(x: Integer): Integer;\nbegin\n  Result := x * 2;\nend;\n'),
    N('float', 'd := 2.5; RF(d * 2);', 'var d: Double;'),
    A('refused by Delphi', "i := 'x'; RI(i);", 'var i: Integer;'),
    A('Boolean from Integer', 'i := 1; b := i; RB(b);', 'var i: Integer; b: Boolean;'),
    S('pinned', 'RI(1);'),
    S('given', 'RI(1);', want='1'),
    E('syntax error', 'begin RI(1) RI(2); end.'),
    E('runtime error', "begin RaiseException(erCustomError, 'boom'); end."),
    H('hint', 'var unused: Integer; begin end.'),
]
