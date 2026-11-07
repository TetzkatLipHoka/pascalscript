"""What the runtime routines do with objects and interfaces: the class library has to be there for a script to have them."""
from megagen import N, S

SECTION = 'rtlib'
COMP = 'CompLibs'
EXEC = 'ExecLibs'
TESTS = [
    N('SizeOf an object', 'RI(SizeOf(x));', 'var x: TObject;'),
    N('Assigned nil object', 'x := nil; RB(Assigned(x));', 'var x: TObject;'),
    N('Assigned object', 'x := TObject.Create; RB(Assigned(x)); x.Free;', 'var x: TObject;'),
    S('Assigned fresh global object', 'RB(Assigned(x));', 'var x: TObject;', want='F'),
    N('Assigned interface', 'x := nil; RB(Assigned(x));', 'var x: IUnknown;'),
    S('static array of objects whole', 'a[1] := TObject.Create; b := a; RB(b[1] = a[1]); RB(b[0] = nil); a[1].Free;', 'type TA = array[0..1] of TObject;\nvar a, b: TA;', want='T,T'),
    S('array of objects made unique', 'SetLength(a, 2); a[1] := TObject.Create; b := a; SetLength(b, 3); RB(b[1] = a[1]); a[1].Free;', 'var a, b: array of TObject;', want='T'),
    S('record of an object whole', 'r.f := TObject.Create; q := r; RB(q.f = r.f); r.f.Free;', 'type TR = record f: TObject; end;\nvar r, q: TR;', want='T'),
    S('nil object method', 'x := nil; x.Free; RI(1);', 'var x: TObject;', want='?'),
    S('an object into an interface it lacks', 'x := TObject.Create; try i := x; except RI(Ord(ExceptionType)); RB(Pos(\'Cannot cast\', ExceptionParam) > 0); end; x.Free;', 'var x: TObject; i: IUnknown;', want='?'),
    S('an object into an interface it lacks, uncaught', 'x := TObject.Create; try i := x; finally x.Free; end;', 'var x: TObject; i: IUnknown;', want='?'),
    S('nil object into an interface', 'x := nil; i := x; RB(i = nil);', 'var x: TObject; i: IUnknown;', want='?'),
    S('Assigned TStrings', 'x := TStringList.Create; RB(Assigned(x)); x.Free; x := nil; RB(Assigned(x));', 'var x: TStringList;', want='T,F'),
]
