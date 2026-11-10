"""uPSC_comobj, uPSR_comobj: COM objects from a script against the same statements in Delphi. Delphi only, Windows only:
Free Pascal's run time differs and the suite leaves those units out there."""
from libsig import finish
from megagen import N, S

SECTION = 'libs_comobj'
COMP = 'CompComT'
EXEC = 'ExecComT'
G = ['MSWINDOWS', '!FPC']
TESTS = []


def C(name, body, decl='var a, d, d2, v: Variant; i: IDispatch; s: string; n: Integer; w: WideString; x: Double; cu: Currency; b: Boolean; dt: TDateTime; k: Int64;', **kw):
    TESTS.append(N(name, body, decl, guard=G, **kw))


DICT = "d := CreateOleObject('Scripting.Dictionary');\n"
C('CreateOleObject', DICT + "RI(d.Count);")
C('CreateOleObject unknown', "try i := CreateOleObject('No.Such.Class.Megalib'); RN('no exc'); except RN('exc'); end;")
C('CreateOleObject empty', "try i := CreateOleObject(''); RN('no exc'); except RN('exc'); end;")
C('GetActiveOleObject', "try i := GetActiveOleObject('No.Such.Class.Megalib'); RN('no exc'); except RN('exc'); end;")
C('IDispatch variable', "i := CreateOleObject('Scripting.Dictionary'); d := i; RI(d.Count); a := 'a'; v := 1; d.Add(a, v); RI(d.Count); i := nil; RI(d.Count); d := Unassigned;")
# the arguments as Delphi's dispatcher has to get them for the Dictionary: in variants
A = "a := 'a'; "
C('variant Integer', DICT + A + "v := 7; d.Add(a, v); RI(d.Item[a]); RI(d.Count);")
C('variant Int64', DICT + A + "k := 123456789012; v := k; d.Add(a, v); v := d.Item[a]; RS(VarToStr(v));")
C('variant string', DICT + A + "v := 'val'; d.Add(a, v); RS(d.Item[a]);")
C('variant empty string', DICT + "a := ''; v := ''; d.Add(a, v); RI(d.Count); RS(d.Item[a]);")
C('variant Double', DICT + A + "v := 1.5; d.Add(a, v); x := d.Item[a]; RF(x);")
C('variant Currency', DICT + A + "cu := 2.25; v := cu; d.Add(a, v); cu := d.Item[a]; RF(cu);")
C('variant Boolean', DICT + A + "v := True; d.Add(a, v); b := d.Item[a]; RB(b);")
C('variant TDateTime', DICT + A + "dt := 45351.5; v := dt; d.Add(a, v); x := d.Item[a]; RF(x);")
C('variant Null', DICT + A + "v := Null; d.Add(a, v); RB(VarIsNull(d.Item[a]));")
C('variant Empty', DICT + A + "v := Unassigned; d.Add(a, v); RB(VarIsEmpty(d.Item[a]));")
C('variant IDispatch', DICT + A + "d2 := CreateOleObject('Scripting.Dictionary'); v := 42; d2.Add(a, v); d.Add(a, d2); RI(d.Item[a].Count); RI(d.Item[a].Item[a]);")
# a script also passes its own types straight: Delphi's dispatcher does not manage those on this object, so by hand
SV = 'var d, d2, v: Variant; s: string; w: WideString; x: Double; cu: Currency; b: Boolean; dt: TDateTime; k: Int64; n: Integer; by: Byte; wd: Word; si: Single;'


def L(name, body, want):
    TESTS.append(S(name, DICT + body, SV, want=want, guard=G))


L('direct Integer', "n := 7; d.Add('a', n); RI(d.Item('a')); d.Add('l', 8); RI(d.Item('l'));", '7,8')
L('direct Int64', "k := 123456789012; d.Add('a', k); RS(VarToStr(d.Item('a')));", '123456789012')
L('direct Byte, Word', "by := 2; wd := 400; d.Add('a', by); d.Add('b', wd); RI(d.Item('a')); RI(d.Item('b'));", '2,400')
L('direct string', "s := 'val'; d.Add('a', s); RS(d.Item('a')); d.Add('l', 'lit'); RS(d.Item('l')); d.Add('', ''); RS(d.Item(''));", 'val,lit,')
L('direct WideString', "w := 'wide'; d.Add('a', w); RS(d.Item('a'));", 'wide')
L('direct Double', "x := 1.5; d.Add('a', x); x := d.Item('a'); RF(x); d.Add('l', 2.5); x := d.Item('l'); RF(x);", '1.5,2.5')
L('direct Single', "si := 0.5; d.Add('a', si); x := d.Item('a'); RF(x);", '0.5')
L('direct Currency', "cu := 2.25; d.Add('a', cu); cu := d.Item('a'); RF(cu);", '2.25')
L('direct Boolean', "b := True; d.Add('a', b); b := d.Item('a'); RB(b); d.Add('c', False); b := d.Item('c'); RB(b);", 'T,F')
L('direct TDateTime', "dt := 45351.5; d.Add('a', dt); x := d.Item('a'); RF(x);", '45351.5')
L('direct Variant', "v := 5; d.Add('a', v); v := 'x'; d.Add('b', v); RI(d.Item('a')); RS(d.Item('b'));", '5,x')
L('direct Null and Unassigned', "d.Add('a', Null); d.Add('b', Unassigned); RB(VarIsNull(d.Item('a'))); RB(VarIsEmpty(d.Item('b')));", 'T,T')
L('direct IDispatch', "d2 := CreateOleObject('Scripting.Dictionary'); d2.Add('x', 42); d.Add('o', d2); RI(d.Item('o').Count); RI(d.Item('o').Item('x'));", '1,42')
L('indexed property put', "d.Item('a') := 1; RI(d.Count); d.Item('a') := 2; RI(d.Item('a'));", '1,2')
C('function result', DICT + "a := 'a'; v := 1; d.Add(a, v); RB(d.Exists(a)); a := 'b'; RB(d.Exists(a));")
C('procedure call', DICT + "a := 'a'; v := 1; d.Add(a, v); d.Remove(a); RI(d.Count); d.Add(a, v); d.RemoveAll; RI(d.Count);")
C('property get and put', DICT + "d.CompareMode := 1; RI(d.CompareMode); a := 'A'; v := 1; d.Add(a, v); a := 'a'; RB(d.Exists(a));")
C('Keys array', DICT + "a := 'a'; v := 1; d.Add(a, v); a := 'b'; d.Add(a, v); v := d.Keys; RI(VarArrayHighBound(v, 1)); RS(v[1]);")
C('unknown method', DICT + "try d.NoSuchMethod; RN('no exc'); except RN('exc'); end;")
C('unknown property', DICT + "try v := d.NoSuchProperty; RN('no exc'); except RN('exc'); end;")
C('wrong arguments', DICT + "try d.Add('a'); RN('no exc'); except RN('exc'); end;")
C('duplicate key refused', DICT + "a := 'a'; v := 1; d.Add(a, v); try d.Add(a, v); RN('no exc'); except RN('exc'); end;")
C('dispatch on nothing', "try v := Unassigned; v.Foo; RN('no exc'); except RN('exc'); end;")
C('OleCheck', "OleCheck(0); RN('ok'); OleCheck(1); RN('ok'); try OleCheck(-2147467259); RN('no exc'); except RN('exc'); end;")
C('CreateComObject', "g := StringToGUID('{EE09B103-97E0-11CF-978F-00A02463E06F}'); u := CreateComObject(g); RB(u <> nil); u := nil;", 'var g: TGUID; u: IUnknown;')
C('CreateComObject unknown', "g := StringToGUID('{00000000-0000-0000-0000-00000000BEEF}'); try u := CreateComObject(g); RN('no exc'); except RN('exc'); end;", 'var g: TGUID; u: IUnknown;')
GU = "'{01234567-89AB-CDEF-0123-456789ABCDEF}'"
C('StringToGUID', f"g := StringToGUID({GU}); RI(g.D1); RI(g.D2); RI(g.D3); RI(g.D4[0]); RI(g.D4[7]);\ntry g := StringToGUID('x'); RN('no exc'); except RN('exc'); end;", 'var g: TGUID;')
C('GUIDToString', f"g := StringToGUID({GU}); RS(GUIDToString(g)); g.D1 := 0; g.D2 := 0; g.D3 := 0; for n := 0 to 7 do g.D4[n] := 0; RS(GUIDToString(g));", 'var g: TGUID; n: Integer;')
C('IsEqualGUID', f"g := StringToGUID({GU}); h := g; RB(IsEqualGUID(g, h)); h.D1 := 1; RB(IsEqualGUID(g, h));", 'var g, h: TGUID;')
C('CreateGUID', "RI(CreateGUID(g)); RB(GUIDToString(g) <> '{00000000-0000-0000-0000-000000000000}');", 'var g: TGUID;')
C('t.HResult', 'h := -1; RI(h);', 'var h: HResult;')
C('t.TCLSID', 'g.D1 := 7; RI(g.D1);', 'var g: TCLSID;')
C('t.TIID', 'g.D2 := 7; RI(g.D2);', 'var g: TIID;')
# no TOleEnum: Delphi's ComObj has none (ActiveX's), and the generated unit follows Delphi

TESTS = finish(SECTION, TESTS)
