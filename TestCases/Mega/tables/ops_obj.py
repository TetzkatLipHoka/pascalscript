"""Classes and interfaces where they meet the other types: assignment, casts and comparison. The classes themselves are another table's."""
from megagen import A, S
from ops_types import INTS, apply_known

SECTION = 'ops_obj'
COMP = 'CompLibs'
EXEC = 'ExecLibs'
TESTS = [
    A('nil object', 'o := nil; RB(o = nil); RB(o <> nil); RB(nil = o);', 'var o: TObject;'),
    A('object copy', 'o := TObject.Create; p := o; RB(o = p); RB(o <> p); o.Free;', 'var o, p: TObject;'),
    A('object differs', 'o := TObject.Create; p := TObject.Create; RB(o = p); RB(o <> p); o.Free; p.Free;', 'var o, p: TObject;'),
    A('object nil as int', 'o := nil; RI(NativeInt(o));', 'var o: TObject;'),
    A('int nil as object', 'i := 0; o := TObject(i); RB(o = nil);', 'var o: TObject; i: NativeInt;'),
    A('object to int', 'o := nil; i := o; RI(i);', 'var o: TObject; i: NativeInt;'),
    A('int to object', 'i := 0; o := i; RB(o = nil);', 'var o: TObject; i: NativeInt;'),
    A('object as int back', 'o := TObject.Create; i := NativeInt(o); p := TObject(i); RB(o = p); o.Free;', 'var o, p: TObject; i: NativeInt;'),
    A('object in Variant', 'o := nil; v := NativeInt(o); RI(v);', 'var o: TObject; v: Variant;'),
    A('object from Variant', 'v := 0; o := v; RB(o = nil);', 'var o: TObject; v: Variant;'),
    A('object cast from Variant', 'v := 0; o := TObject(v); RB(o = nil);', 'var o: TObject; v: Variant;'),
    A('object to string', 'o := nil; s := o;', 'var o: TObject; s: string;'),
    A('string to object', "s := 'x'; o := s;", 'var o: TObject; s: string;'),
    A('object to Boolean', 'o := nil; b := o;', 'var o: TObject; b: Boolean;'),
    A('object to Double', 'o := nil; d := o; RF(d);', 'var o: TObject; d: Double;'),
    A('object plus', 'o := nil; i := o + 1;', 'var o: TObject; i: Integer;'),
    A('object compare int', 'o := nil; i := 0; RB(o = i);', 'var o: TObject; i: Integer;'),
    A('object order', 'o := nil; p := nil; RB(o < p);', 'var o, p: TObject;'),
    A('class to base', "l := TStringList.Create; o := l; RB(o = l); RB(l = o); o.Free;", 'var l: TStringList; o: TObject;'),
    A('base to class', 'o := nil; l := o;', 'var l: TStringList; o: TObject;'),
    A('base cast to class', "l := TStringList.Create; o := l; m := TStringList(o); m.Add('x'); RI(l.Count); l.Free;", 'var l, m: TStringList; o: TObject;'),
    A('as class', "l := TStringList.Create; o := l; m := o as TStringList; m.Add('x'); RI(l.Count); RB(o is TStringList); RB(o is TStrings); RB(o is TComponent); l.Free;", 'var l, m: TStringList; o: TObject;'),
    A('is nil', 'o := nil; RB(o is TStringList);', 'var o: TObject;'),
    A('as nil', 'o := nil; l := o as TStringList; RB(l = nil);', 'var o: TObject; l: TStringList;'),
    A('as wrong', "o := TObject.Create; try l := o as TStringList; except RN('err'); end; o.Free;", 'var o: TObject; l: TStringList;'),
    A('unrelated', 'o := nil; l := o;', 'var l: TStringList; o: TComponent;'),
    A('object byref', 'o := nil; P(o); RB(o = nil); o.Free;', 'procedure P(var x: TObject); begin x := TObject.Create; end; var o: TObject;'),
    A('object const param', 'o := nil; P(o);', 'procedure P(const x: TObject); begin RB(x = nil); end; var o: TObject;'),
    A('object field', 'r.o := nil; RB(r.o = nil);', 'type TR = record o: TObject; end; var r: TR;'),
    A('object element', 'SetLength(d, 1); RB(d[0] = nil); d[0] := TObject.Create; RB(d[0] = nil); d[0].Free;', 'var d: array of TObject;'),
    A('interface nil', 'i := nil; RB(i = nil); RB(i <> nil);', 'var i: IUnknown;'),
    A('interface copy', 'i := nil; j := i; RB(i = j); RB(i <> j);', 'var i, j: IUnknown;'),
    A('interface from nil object', 'o := nil; i := o; RB(i = nil);', 'var o: TObject; i: IUnknown;'),
    A('interface to int', 'i := nil; x := i;', 'var i: IUnknown; x: Integer;'),
    A('interface to object', 'i := nil; o := i;', 'var i: IUnknown; o: TObject;'),
    A('interface in Variant', 'i := nil; v := i; RI(VarType(v));', 'var i: IUnknown; v: Variant;'),
    A('interface from Variant', 'v := Unassigned; i := v; RB(i = nil);', 'var i: IUnknown; v: Variant;'),
    A('dispatch from Variant', 'v := Unassigned; i := v; RB(i = nil);', 'var i: IDispatch; v: Variant;', guard='MSWINDOWS'),  # IDispatch is Windows'
    A('interface to dispatch nil', 'i := nil; d := i as IDispatch;', 'var i: IUnknown; d: IDispatch;'),
    A('interface order', 'i := nil; j := nil; RB(i < j);', 'var i, j: IUnknown;'),
    A('interface compare nil object', 'i := nil; o := nil; RB(i = o);', 'var i: IUnknown; o: TObject;'),
]
apply_known(SECTION, TESTS)
