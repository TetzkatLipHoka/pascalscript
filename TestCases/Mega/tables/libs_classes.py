"""uPSC_std, uPSR_std, uPSC_classes, uPSR_classes (generated, Generator/emit.py): the methods and properties of what
the libraries import, against Delphi. OnChange and OnChanging are in sec_libs.inc. Generator/build.py compiles a call
of every member in every space; these tests run them.

Stream.Read and Write take the buffer differently in a script (AnyString) than in Delphi (an untyped var): those
are S tests with the values worked out by hand.
"""
from libsig import finish
from megagen import A, N, S

SECTION = 'libs_classes'
COMP = 'CompClassesT'
EXEC = 'ExecClassesT'

TESTS = []
SL = 'var sl, sl2: TStringList; st: TStrings; i: Integer; s: string; o: TObject; p: PChar; ms: TMemoryStream;'


def T(name, body, decl=SL, **kw):
    """Body between the creation and the freeing of a string list sl."""
    TESTS.append(N(name, "sl := TStringList.Create;\ntry\n" + body + "\nfinally\n  sl.Free;\nend;", decl, **kw))


def X(stmt):
    """One statement of which a refusal is the expected case, or at least compared."""
    return f"try {stmt}; RN('no exc'); except RN('exc'); end;"


T('TStrings.Add', "RI(sl.Add('a')); RI(sl.Add('')); RI(sl.Add('b')); RI(sl.Count); RS(sl[0]); RS(sl[1]); RS(sl[2]);")
T('TStrings.Append', "sl.Append('a'); sl.Append('b'); RI(sl.Count); RS(sl[1]);")
T('TStrings.AddStrings', "sl2 := TStringList.Create; sl2.Add('x'); sl2.Add('y'); sl.Add('a'); sl.AddStrings(sl2); RI(sl.Count); RS(sl[2]); sl2.Free;")
T('TStrings.Clear', "sl.Add('a'); sl.Clear; RI(sl.Count); sl.Clear; RI(sl.Count);")
T('TStrings.Delete', "sl.Add('a'); sl.Add('b'); sl.Delete(0); RS(sl[0]); RI(sl.Count);\n" + X('sl.Delete(5)') + X('sl.Delete(-1)'))
T('TStrings.IndexOf', "sl.Add('a'); sl.Add('B'); RI(sl.IndexOf('b')); RI(sl.IndexOf('x')); RI(sl.IndexOf('')); sl.Add(''); RI(sl.IndexOf(''));")
T('TStrings.Insert', "sl.Add('a'); sl.Insert(0, 'z'); sl.Insert(2, 'y'); RS(sl.Text);\n" + X("sl.Insert(9, 'q')") + X("sl.Insert(-1, 'q')"))
T('TStrings.Capacity', "sl.Capacity := 20; RI(sl.Capacity); sl.Add('a'); sl.Capacity := 1; RI(sl.Capacity);")
# Delphi 7 lets the list shrink under its strings, which ruins the heap in Delphi as well
T('TStrings.Capacity below Count', "sl.Add('a'); sl.Add('b');\n" + X('sl.Capacity := 1'), guard='!VER150')
T('TStrings.Delimiter', "RS(sl.Delimiter); sl.Delimiter := ';'; RS(sl.Delimiter); sl.Add('a'); sl.Add('b'); RS(sl.DelimitedText);")
T('TStrings.StrictDelimiter', "RB(sl.StrictDelimiter); sl.StrictDelimiter := True; RB(sl.StrictDelimiter); sl.Delimiter := ';'; sl.DelimitedText := 'a b;c'; RI(sl.Count); RS(sl[0]);\n"
  "sl.StrictDelimiter := False; sl.DelimitedText := 'a b;c'; RI(sl.Count); RS(sl[0]);")
T('TStrings.DelimitedText', "sl.DelimitedText := 'a,b,\"c d\"'; RI(sl.Count); RS(sl[2]); RS(sl.DelimitedText); sl.DelimitedText := ''; RI(sl.Count);")
T('TStrings.NameValueSeparator', "RS(sl.NameValueSeparator); sl.NameValueSeparator := ':'; sl.Add('k:v'); RS(sl.Names[0]); RS(sl.Values['k']);")
T('TStrings.QuoteChar', "RS(sl.QuoteChar); sl.QuoteChar := ''''; sl.Add('a b'); RS(sl.DelimitedText);")
T('TStrings.Count', "RI(sl.Count); sl.Add('a'); RI(sl.Count);")
T('TStrings.Text', "RS(sl.Text); sl.Text := 'a' + #13#10 + 'b'; RI(sl.Count); RS(sl[1]); RS(sl.Text); sl.Text := ''; RI(sl.Count); sl.Text := 'x'; RS(sl.Text);")
T('TStrings.CommaText', "sl.CommaText := 'a,b c,\"d e\",'; RI(sl.Count); RS(sl[1]); RS(sl.CommaText); sl.CommaText := ''; RI(sl.Count);")
T('TStrings.Strings', "sl.Add('a'); RS(sl.Strings[0]); sl.Strings[0] := 'b'; RS(sl[0]); sl[0] := 'c'; RS(sl.Strings[0]);\n" + X('s := sl[5]') + X('s := sl[-1]') + X("sl[5] := 'x'"))
T('TStrings.Objects', "sl.Add('a'); o := sl; sl.Objects[0] := o; RB(sl.Objects[0] = sl); sl.Objects[0] := nil; RB(sl.Objects[0] = nil);\n" + X('o := sl.Objects[5]') + X('sl.Objects[5] := nil'))
T('TStrings.BeginUpdate', "sl.BeginUpdate; sl.Add('a'); sl.BeginUpdate; sl.EndUpdate; sl.EndUpdate; RI(sl.Count);")
T('TStrings.Equals', "sl2 := TStringList.Create; RB(sl.Equals(sl2)); sl.Add('a'); RB(sl.Equals(sl2)); sl2.Add('a'); RB(sl.Equals(sl2)); sl2[0] := 'A'; RB(sl.Equals(sl2)); sl2.Free;")
T('TStrings.Exchange', "sl.Add('a'); sl.Add('b'); sl.Exchange(0, 1); RS(sl[0]); sl.Exchange(0, 0); RS(sl[0]);\n" + X('sl.Exchange(0, 5)') + X('sl.Exchange(-1, 0)'))
T('TStrings.IndexOfName', "sl.Add('k=v'); sl.Add('K2=w'); sl.Add('nope'); RI(sl.IndexOfName('k2')); RI(sl.IndexOfName('x')); RI(sl.IndexOfName('')); RI(sl.IndexOfName('nope'));")
T('TStrings.Move', "sl.Add('a'); sl.Add('b'); sl.Add('c'); sl.Move(0, 2); RS(sl.CommaText); sl.Move(1, 1); RS(sl.CommaText);\n" + X('sl.Move(0, 9)') + X('sl.Move(9, 0)'))
T('TStrings.SetText', "p := 'x' + #13#10 + 'y'; sl.SetText(p); RI(sl.Count); RS(sl[1]);")
T('TStrings.Names', "sl.Add('k=v'); sl.Add('nope'); sl.Add('=w'); RS(sl.Names[0]); RS(sl.Names[1]); RS(sl.Names[2]);\n" + X('s := sl.Names[5]'))
T('TStrings.Values', "sl.Values['k'] := 'v'; RS(sl.Text); RS(sl.Values['k']); RS(sl.Values['x']); sl.Values['k'] := 'w'; RS(sl.Text); sl.Values['k'] := ''; RI(sl.Count); RS(sl.Values['']);")
T('TStrings.ValueFromIndex', "sl.Add('k=v'); sl.Add('nope'); RS(sl.ValueFromIndex[0]); sl.ValueFromIndex[0] := 'w'; RS(sl[0]); sl.ValueFromIndex[0] := ''; RS(sl[0]);")
T('TStrings.ValueFromIndex without a name', "sl.Add('nope'); RS(sl.ValueFromIndex[0]);")
T('TStrings.AddObject', "o := sl; RI(sl.AddObject('a', o)); RB(sl.Objects[0] = sl); RI(sl.AddObject('b', nil)); RB(sl.Objects[1] = nil);")
T('TStrings.IndexOfObject', "o := sl; sl.AddObject('a', nil); sl.AddObject('b', o); RI(sl.IndexOfObject(o)); RI(sl.IndexOfObject(nil));")
T('TStrings.InsertObject', "sl.Add('a'); o := sl; sl.InsertObject(0, 'z', o); RS(sl[0]); RB(sl.Objects[0] = sl);\n" + X("sl.InsertObject(9, 'q', nil)"))
T('TStrings.typed var', "st := sl; st.Add('a'); RI(st.Count); RS(st[0]); RB(st = sl);")
T('TStrings.SaveToFile', "sl.Add('a'); sl.Add('b'); s := LibTemp('sl.txt'); sl.SaveToFile(s); sl.Clear; sl.LoadFromFile(s); RI(sl.Count); RS(sl[1]); DeleteFile(s);\n" + X("sl.LoadFromFile(LibTemp('none.txt'))") + X("sl.SaveToFile(LibTemp('nonexistent_megalib\\x.txt'))") + "\nLibTempDel;")
T('TStrings.SaveToStream', "sl.Add('a'); sl.Add('b'); ms := TMemoryStream.Create; sl.SaveToStream(ms); RI(ms.Size); ms.Position := 0; sl.Clear; sl.LoadFromStream(ms); RI(sl.Count); RS(sl[1]); ms.Position := ms.Size; sl.LoadFromStream(ms); RI(sl.Count); ms.Free;")
T('TStrings.Assign', "sl.Add('a'); sl2 := TStringList.Create; sl2.Assign(sl); RI(sl2.Count); RS(sl2[0]); sl2.Clear; sl.Assign(sl2); RI(sl.Count); sl2.Free;\n" + X('sl.Assign(nil)'))

T('TStringList.Find', "sl.Sorted := True; sl.Add('b'); sl.Add('d'); RB(sl.Find('b', i)); RI(i); RB(sl.Find('c', i)); RI(i); RB(sl.Find('z', i)); RI(i); RB(sl.Find('', i)); RI(i);")
T('TStringList.Sort', "sl.Add('c'); sl.Add('a'); sl.Add('b'); sl.Sort; RS(sl.CommaText); sl.Clear; sl.Sort; RI(sl.Count);")
T('TStringList.CaseSensitive', "RB(sl.CaseSensitive); sl.Add('a'); RI(sl.IndexOf('A')); sl.CaseSensitive := True; RB(sl.CaseSensitive); RI(sl.IndexOf('A')); RI(sl.IndexOf('a'));")
T('TStringList.Duplicates', "RI(Ord(sl.Duplicates)); sl.Sorted := True; sl.Duplicates := dupIgnore; RI(Ord(sl.Duplicates)); RI(sl.Add('a')); RI(sl.Add('a')); RI(sl.Count);\n"
  "sl.Duplicates := dupAccept; RI(sl.Add('a')); RI(sl.Count); sl.Clear; sl.Duplicates := dupError; sl.Add('a');\n" + X("sl.Add('a')"))
T('TStringList.Sorted', "RB(sl.Sorted); sl.Add('b'); sl.Add('a'); sl.Sorted := True; RB(sl.Sorted); RS(sl[0]);\n" + X("sl.Insert(0, 'z')") + X("sl[0] := 'x'") + X('sl.Exchange(0, 1)') + "\nsl.Sorted := False; sl.Insert(0, 'z'); RS(sl[0]);")
TESTS.append(N('TStringList.free nil-safe', "sl := nil; sl.Free; RN('ok');", 'var sl: TStringList;'))
BIT = 'var b: TBits; i: Integer;'
TESTS.append(N('TBits.all', "b := TBits.Create; RI(b.Size); b.Size := 10; RI(b.Size); RI(b.OpenBit); b[0] := True; RB(b[0]); RB(b.Bits[1]); RI(b.OpenBit); b.Bits[1] := True; RI(b.OpenBit);\n"
               "b[20] := True; RI(b.Size); RB(b[20]);\n" + X('i := b.Size; b.Size := -1') + X('b[-1] := True') + X('if b[100] then RN(\'x\')') + "\nb.Free;", BIT))

# streams: everything that does not need a buffer goes against Delphi
MS = 'var m, m2: TMemoryStream; ss: TStringStream; fs: TFileStream; hs: THandleStream; k: Int64; s, f: string;'
TESTS.append(N('TStream.Size', 'm := TMemoryStream.Create; RI(m.Size); m.Size := 10; RI(m.Size); RI(m.Position); m.Size := 0; RI(m.Size); m.Free;', MS))
TESTS.append(N('TStream.Position', 'm := TMemoryStream.Create; m.Size := 10; m.Position := 4; RI(m.Position); m.Position := 100; RI(m.Position); m.Position := 0; RI(m.Position); m.Free;', MS))
TESTS.append(N('TStream.Seek', 'm := TMemoryStream.Create; m.Size := 10; k := 4; RI(m.Seek(k, soFromBeginning)); k := 2; RI(m.Seek(k, soFromCurrent)); k := -1; RI(m.Seek(k, soFromEnd)); k := 100; RI(m.Seek(k, soFromBeginning)); m.Free;', MS))
TESTS.append(N('TMemoryStream.Clear', 'm := TMemoryStream.Create; m.Size := 10; m.Position := 5; m.Clear; RI(m.Size); RI(m.Position); m.Free;', MS))
TESTS.append(N('TMemoryStream.SetSize', 'm := TMemoryStream.Create; m.SetSize(5); RI(m.Size); m.SetSize(0); RI(m.Size); m.Free;', MS))
TESTS.append(N('TMemoryStream.LoadFromStream', 'm := TMemoryStream.Create; m2 := TMemoryStream.Create; m.Size := 7; m2.LoadFromStream(m); RI(m2.Size); RI(m2.Position); m.Free; m2.Free;', MS))
TESTS.append(N('TMemoryStream.SaveToStream', 'm := TMemoryStream.Create; m2 := TMemoryStream.Create; m.Size := 7; m.SaveToStream(m2); RI(m2.Size); RI(m2.Position); m.Free; m2.Free;', MS))
TESTS.append(N('TMemoryStream.SaveToFile', "m := TMemoryStream.Create; m.Size := 7; f := LibTemp('m.bin'); m.SaveToFile(f); m.Clear; m.LoadFromFile(f); RI(m.Size); DeleteFile(f);\n" + X("m.LoadFromFile(LibTemp('none.bin'))") + "\nm.Free; LibTempDel;", MS))
TESTS.append(N('TStream.CopyFrom', 'm := TMemoryStream.Create; m2 := TMemoryStream.Create; m.Size := 7; m.Position := 2; k := 3; RI(m2.CopyFrom(m, k)); RI(m2.Size); RI(m.Position); k := 0; RI(m2.CopyFrom(m, k)); RI(m2.Size); m.Position := 6; k := 9;\n' + X('m2.CopyFrom(m, k)') + '\nm.Free; m2.Free;', MS))
TESTS.append(N('TStringStream.Create', "ss := TStringStream.Create('abc'); RI(ss.Size); RI(ss.Position); ss.Free; ss := TStringStream.Create(''); RI(ss.Size); ss.Free;", MS))
TESTS.append(N('TFileStream.Create', "f := LibTemp('f.bin'); fs := TFileStream.Create(f, fmCreate); RI(fs.Size); fs.Size := 5; RI(fs.Size); RI(fs.Position); fs.Position := 3; RI(fs.Position); fs.Free;\n"
               "fs := TFileStream.Create(f, fmOpenRead or fmShareDenyNone); RI(fs.Size); RB(fs.Handle <> 0); fs.Free; DeleteFile(f);\n" + X("fs := TFileStream.Create(LibTemp('none.bin'), fmOpenRead)") + X("fs := TFileStream.Create(LibTemp('nonexistent_megalib\\x.bin'), fmCreate)") + "\nLibTempDel;", MS))
TESTS.append(N('THandleStream.Create', "f := LibTemp('h.bin'); fs := TFileStream.Create(f, fmCreate); fs.Size := 4; hs := THandleStream.Create(fs.Handle); RI(hs.Size); RB(hs.Handle = fs.Handle); hs.Position := 2; RI(fs.Position); hs.Free; fs.Free; DeleteFile(f); LibTempDel;", MS))
TESTS.append(N('TResourceStream.none', "try r := TResourceStream.Create(0, 'NONE_MEGALIB', 'RCDATA'); RN('no exc'); r.Free; except RN('exc'); end;\n"
               "try r := TResourceStream.CreateFromID(0, 32000, 'RCDATA'); RN('no exc'); r.Free; except RN('exc'); end;", 'var r: TResourceStream;'))
# the buffers a script writes through AnyString: count bytes of the string
RW = 'var m: TMemoryStream; ss: TStringStream; s, r: string; a: AnsiString; i: Integer;'
A1 = "m := TMemoryStream.Create; a := 'abcdef'; "
TESTS.append(S('TStream.Write', A1 + "RI(m.Write(a, 3)); RI(m.Position); RI(m.Size); RI(m.Write(a, 0)); RI(m.Size); m.Free;", RW, want='3,3,3,0,3'))
TESTS.append(S('TStream.Read', A1 + "m.Write(a, 6); m.Position := 1; SetLength(a, 2); RI(m.Read(a, 2)); RA(a); RI(m.Position); m.Position := 5; SetLength(a, 4); RI(m.Read(a, 4)); m.Free;", RW, want='2,a:bc,3,1'))
TESTS.append(S('TStream.WriteBuffer', A1 + "m.WriteBuffer(a, 4); RI(m.Size); m.Free;", RW, want='4'))
TESTS.append(S('TStream.ReadBuffer', A1 + "m.WriteBuffer(a, 4); m.Position := 0; SetLength(a, 2); m.ReadBuffer(a, 2); RA(a); RI(m.Position); SetLength(a, 8);\n" + X('m.ReadBuffer(a, 8)') + "\nm.Free;", RW, want='a:ab,2,exc'))
TESTS.append(S('TStringStream.content', "ss := TStringStream.Create('xyz'); SetLength(a, 3); RI(ss.Read(a, 3)); RA(a); ss.Free;", RW, want='3,a:xyz'))

# TParser reads what a stream holds
PR = "var ss: TStringStream; p: TParser; m2: TMemoryStream;"
PRS = "LibFmtOn; ss := TStringStream.Create({src}); p := TParser.Create(ss); try\n{b}\nfinally p.Free; ss.Free; LibFmtOff; end;"


def P(name, src, b, **kw):
    TESTS.append(N('TParser.' + name, PRS.format(src=src, b=b), PR, **kw))


P('tokens', "'abc 12 1.5 ''str'' + x'", "RI(Ord(p.Token)); RS(p.TokenString); RI(p.SourceLine); RB(p.TokenSymbolIs('ABC')); RB(p.TokenSymbolIs('zz'));\n"
  "RI(Ord(p.NextToken)); RI(p.TokenInt); RS(p.TokenString);\nRI(Ord(p.NextToken)); RF(p.TokenFloat);\nRI(Ord(p.NextToken)); RS(p.TokenString);\nRI(Ord(p.NextToken)); RI(Ord(p.Token));\nRI(Ord(p.NextToken)); RS(p.TokenComponentIdent);\nRI(Ord(p.NextToken)); RI(p.SourceLine);")
P('CheckToken', "'abc 12'", "p.CheckToken(toSymbol); RN('ok');\n" + X('p.CheckToken(toString)'))
P('CheckTokenSymbol', "'abc'", "p.CheckTokenSymbol('abc'); RN('ok');\n" + X("p.CheckTokenSymbol('zzz')"))
P('Error', "'abc'", X("p.Error('msg')"))
P('ErrorStr', "'abc'", X("p.ErrorStr('msg')"))
P('SourcePos', "'abc def'", "RI(p.SourcePos); p.NextToken; RI(p.SourcePos);")
P('HexToBinary', "'{0A0B}'", "m2 := TMemoryStream.Create; RI(Ord(p.Token)); p.HexToBinary(m2); RI(m2.Size); m2.Free;")
P('HexToBinary bad', "'{0}'", "m2 := TMemoryStream.Create;\n" + X('p.HexToBinary(m2)') + "\nm2.Free;")
TESTS.append(N('TParser.lines', "ss := TStringStream.Create('a' + #13#10 + 'b'); p := TParser.Create(ss); p.NextToken; RI(p.SourceLine); RS(p.TokenString); p.Free; ss.Free;", PR))

# a collection is what the host hands out: a script cannot name the item class
CO = 'var c: TCollection; it, it2: TCollectionItem; ow: TPersistent;'
CC = "c := LibCollection;\ntry\n{b}\nfinally\nc.Free;\nend;"


def L(name, b, **kw):
    TESTS.append(N('TCollection.' + name, CC.format(b=b), CO, **kw))


L('Add', "it := c.Add; RI(c.Count); RI(it.Index); RI(it.ID); it2 := c.Add; RI(c.Count); RI(it2.Index); RI(it2.ID); RB(c.Items[1] = it2);")
L('Owner', "RB(c.Owner = nil);", guard='!FPC')
L('BeginUpdate', "c.BeginUpdate; c.Add; c.EndUpdate; RI(c.Count);")
L('Clear', "c.Add; c.Clear; RI(c.Count); c.Clear;")
L('Delete', "c.Add; c.Add; c.Delete(0); RI(c.Count);\n" + X('c.Delete(5)') + X('c.Delete(-1)'))
L('FindItemID', "it := c.Add; RB(c.FindItemID(it.ID) = it); RB(c.FindItemID(99) = nil);")
L('Insert', "it := c.Add; it2 := c.Insert(0); RI(it2.Index); RI(it.Index); RI(c.Count);")
L('Items', "it := c.Add; it2 := c.Add; RB(c.Items[0] = it); it.DisplayName := 'x'; RS(c.Items[0].DisplayName);\n" + X('c.Items[1] := it') + X('it := c.Items[9]') + X('c.Items[9] := it') + X('it := c.Items[-1]'))
TESTS.append(N('TCollection.Items put', "c := LibCollectionA; it := c.Add; it2 := c.Add; it.DisplayName := 'x'; c.Items[1] := it; RS(c.Items[1].DisplayName); RI(c.Count); c.Free;", CO))
L('ItemClass', "RB(c.ItemClass <> nil);", known='LIMIT: ItemClass is a TCollectionItemClass, a class reference, which a script has no type for: the property is not imported')
L('Item.Create', "it := TCollectionItem.Create(c); RI(c.Count); RB(it.Collection = c); it := TCollectionItem.Create(nil); RB(it.Collection = nil); it.Free;")
L('Item.Collection', "it := c.Add; RB(it.Collection = c); it.Collection := nil; RI(c.Count); RB(it.Collection = nil); it.Collection := c; RI(c.Count);")
L('Item.Index', "it := c.Add; it2 := c.Add; RI(it.Index); it.Index := 1; RI(it.Index); RI(it2.Index);\n" + X('it.Index := 99') + X('it.Index := -5'))
L('Item.ID', "it := c.Add; it2 := c.Add; RI(it2.ID - it.ID); c.Delete(0); it := c.Add; RI(it.ID - it2.ID);")
L('Item.DisplayName', "it := c.Add; RS(it.DisplayName); it.DisplayName := 'n'; RS(it.DisplayName); it.DisplayName := ''; RS(it.DisplayName);")
TESTS.append(S('TCollection.Create refuses', "try c := TCollection.Create; RN('no exc'); c.Free; except RN('exc'); end;", 'var c: TCollection;', want='exc'))
TESTS.append(S('TOwnedCollection.Create refuses', "try c := TOwnedCollection.Create; RN('no exc'); c.Free; except RN('exc'); end;", 'var c: TOwnedCollection;', want='exc'))

# abstract classes: Delphi creates them, and only a call of what is abstract fails. A script may refuse earlier, that is conformance.md's
TESTS.append(A('TStrings.Create', "st := TStrings.Create; RB(st <> nil); st.Free;", 'var st: TStrings;'))
TESTS.append(A('TStream.Create', "s := TStream.Create; RB(s <> nil); s.Free;", 'var s: TStream;'))

# TObject, TPersistent, TComponent
TESTS.append(N('TObject.Create', "o := TObject.Create; RB(o <> nil); o.Free;", 'var o: TObject;'))
TESTS.append(N('TObject.Destroy', "o := TObject.Create; o.Destroy; RN('ok');", 'var o: TObject;'))
TESTS.append(N('TObject.Free nil', "o := nil; o.Free; RN('ok');", 'var o: TObject;'))
TESTS.append(N('TObject.ClassName', "o := TStringList.Create; RS(o.ClassName); o.Free;", 'var o: TObject;'))
TESTS.append(N('TPersistent.Assign', "a := TStringList.Create; b := TStringList.Create; TStringList(a).Add('x'); b.Assign(a); RI(TStringList(b).Count); a.Free; b.Free;\n"
               "a := TPersistent.Create;\n" + X('a.Assign(nil)') + "\na.Free;", 'var a, b: TPersistent;'))
TC = 'var c, d, e: TComponent; o: TObject; i: Integer;'
TESTS.append(N('TComponent.Create', "c := TComponent.Create(nil); RB(c.Owner = nil); d := TComponent.Create(c); RB(d.Owner = c); RI(c.ComponentCount); c.Free;", TC))
TESTS.append(N('TComponent.Name', "c := TComponent.Create(nil); RS(c.Name); c.Name := 'abc'; RS(c.Name); c.Name := ''; RS(c.Name);\n" + X("c.Name := '1 x'") + "\nc.Free;", TC))
TESTS.append(N('TComponent.Tag', "c := TComponent.Create(nil); RI(c.Tag); c.Tag := 7; RI(c.Tag); c.Tag := -1; RI(c.Tag); c.Free;", TC))
TESTS.append(N('TComponent.FindComponent', "c := TComponent.Create(nil); d := TComponent.Create(c); d.Name := 'kid'; RB(c.FindComponent('kid') = d); RB(c.FindComponent('KID') = d); RB(c.FindComponent('x') = nil); RB(c.FindComponent('') = nil); c.Free;", TC))
TESTS.append(N('TComponent.Components', "c := TComponent.Create(nil); d := TComponent.Create(c); e := TComponent.Create(c); RB(c.Components[0] = d); RB(c.Components[1] = e);\n" + X('d := c.Components[5]') + "\nc.Free;", TC))
TESTS.append(N('TComponent.ComponentCount', "c := TComponent.Create(nil); RI(c.ComponentCount); d := TComponent.Create(c); RI(c.ComponentCount); d.Free; RI(c.ComponentCount); c.Free;", TC))
TESTS.append(N('TComponent.ComponentIndex', "c := TComponent.Create(nil); d := TComponent.Create(c); e := TComponent.Create(c); RI(d.ComponentIndex); RI(e.ComponentIndex); e.ComponentIndex := 0; RI(e.ComponentIndex); RI(d.ComponentIndex); c.Free;", TC))
TESTS.append(N('TComponent.ComponentState', "c := TComponent.Create(nil); RB(csDestroying in c.ComponentState); RB(csLoading in c.ComponentState); c.Free;", TC))
TESTS.append(N('TComponent.DesignInfo', "c := TComponent.Create(nil); RI(c.DesignInfo); c.DesignInfo := 5; RI(c.DesignInfo); c.Free;", TC))
TESTS.append(N('TComponent.DestroyComponents', "c := TComponent.Create(nil); d := TComponent.Create(c); e := TComponent.Create(c); c.DestroyComponents; RI(c.ComponentCount); c.DestroyComponents; c.Free;", TC))
TESTS.append(N('TComponent.Owner', "c := TComponent.Create(nil); d := TComponent.Create(c); RB(d.Owner = c); RB(c.Owner = nil); c.Free;", TC))
TESTS.append(N('TComponent.Assign refused', "c := TComponent.Create(nil); d := TComponent.Create(nil);\n" + X('c.Assign(d)') + "\nc.Free; d.Free;", TC))

# what the generated units import beyond the hand-written ones
TL = 'var l, l2: TList; t: TThreadList; p: Pointer;'
TESTS.append(N('TList.all', "l := TList.Create; RI(l.Count); l.Add(Pointer(5)); l.Add(Pointer(0)); l.Add(Pointer(7)); RI(l.Count); RI(NativeInt(l[0])); RI(NativeInt(l.Items[2]));\n"
               "RI(l.IndexOf(Pointer(7))); RI(l.IndexOf(Pointer(9))); l.Exchange(0, 2); RI(NativeInt(l.First)); RI(NativeInt(l.Last)); l.Move(0, 1); RI(NativeInt(l[1]));\n"
               "l.Pack; RI(l.Count); RI(l.Remove(Pointer(5))); RI(l.Count); RI(NativeInt(l.Extract(Pointer(7)))); RI(l.Count); RB(NativeInt(l.Extract(Pointer(7))) = 0);\n"
               "l.Insert(0, Pointer(3)); RI(NativeInt(l[0])); l[0] := Pointer(4); RI(NativeInt(l[0])); l.Delete(0); RI(l.Count); l.Capacity := 10; RI(l.Capacity); RB(l.Expand = l);\n"
               "l.Clear; RI(l.Count);\n" + X('l.Delete(5)') + X('p := l[3]') + X('l.Insert(9, Pointer(0))') + "\nl.Free;", TL))
TESTS.append(N('TList.nil', "l := TList.Create; l.Add(nil); RI(l.Count); l.Free;", TL))
TESTS.append(N('TList.Assign', "l := TList.Create; l2 := TList.Create; l.Add(Pointer(1)); l.Add(Pointer(2)); l2.Add(Pointer(2)); l2.Add(Pointer(3));\n"
               "l2.Assign(l); RI(l2.Count); RI(NativeInt(l2[1])); l2.Clear; l2.Add(Pointer(3)); l2.Assign(l, laOr); RI(l2.Count); l2.Assign(l, laAnd); RI(l2.Count);\n"
               "l.Free; l2.Free;", TL))
TESTS.append(N('TThreadList.all', "t := TThreadList.Create; RI(Ord(t.Duplicates)); t.Duplicates := dupAccept; t.Add(Pointer(1)); t.Add(Pointer(1)); t.Add(Pointer(2));\n"
               "l := t.LockList; RI(l.Count); t.UnlockList; t.Remove(Pointer(1)); l := t.LockList; RI(l.Count); t.UnlockList;\n"
               "t.Duplicates := dupIgnore; t.Add(Pointer(2)); l := t.LockList; RI(l.Count); t.UnlockList; t.Clear; l := t.LockList; RI(l.Count); t.UnlockList; t.Free;", TL))
TESTS.append(N('TObject.ClassNameIs', "o := TStringList.Create; RB(o.ClassNameIs('TStringList')); RB(o.ClassNameIs('tstringlist')); RB(o.ClassNameIs('TStrings')); o.Free;", 'var o: TObject;'))
TESTS.append(N('TObject.Equals', "o := TObject.Create; o2 := TObject.Create; RB(o.Equals(o)); RB(o.Equals(o2)); RB(o.Equals(nil)); o.Free; o2.Free;", 'var o, o2: TObject;', guard='!VER150'))
TESTS.append(N('TObject.ToString', "o := TStringList.Create; RS(o.ToString); RB(o.GetHashCode = o.GetHashCode); o.Free;", 'var o: TObject;', guard='!VER150'))
TESTS.append(N('TPersistent.GetNamePath', "c := TComponent.Create(nil); RS(c.GetNamePath); c.Name := 'abc'; RS(c.GetNamePath); c.Free; a := TStringList.Create; RS(a.GetNamePath); a.Free;", TC + ' a: TPersistent;'))
TESTS.append(N('TComponent.more', "c := TComponent.Create(nil); d := TComponent.Create(nil); RB(c.HasParent); RB(c.GetParentComponent = nil); RB(csInheritable in c.ComponentStyle);\n"
               "c.InsertComponent(d); RI(c.ComponentCount); RB(d.Owner = c); c.RemoveComponent(d); RI(c.ComponentCount); RB(d.Owner = nil);\n"
               "c.SetSubComponent(True); RB(csSubComponent in c.ComponentStyle); c.SetSubComponent(False); RB(csSubComponent in c.ComponentStyle);\n"
               "c.FreeNotification(d); c.RemoveFreeNotification(d); c.Destroying; RB(csDestroying in c.ComponentState); d.Free; c.Free;", TC))
TESTS.append(N('TStringStream.strings', "ss := TStringStream.Create('ab'); ss.Position := 2; ss.WriteString('cd'); RS(ss.DataString); RI(ss.Size); ss.Position := 1; RS(ss.ReadString(2)); RI(ss.Position); ss.Free;", MS))
TESTS.append(N('TBytesStream.Create', "SetLength(x, 3); x[0] := 65; x[2] := 67; bs := TBytesStream.Create(x); RI(bs.Size); RI(Length(bs.Bytes)); x := bs.Bytes; RI(x[2]); bs.Free;",
               'var bs: TBytesStream; x: TBytes;', guard='!VER150'))
# TStringStream.Create(const ABytes: TBytes) hides TBytesStream's of the same parameters, as in Delphi; Delphi 2009's has
# none, there TBytesStream's leaves the encoding unset, natively too
TESTS.append(N('TStringStream.Create bytes', "SetLength(x, 2); x[0] := 104; x[1] := 105; ss := TStringStream.Create(x); RS(ss.DataString); RI(ss.Size); ss.Free;",
               'var ss: TStringStream; x: TBytes;', guard=['!VER150', '!VER200']))
TESTS.append(N('TStringList.OwnsObjects', "sl := TStringList.Create; RB(sl.OwnsObjects); sl.OwnsObjects := True; sl.AddObject('a', TStringList.Create); RI(sl.Count); RB(sl.OwnsObjects); sl.Free;",
               'var sl: TStringList;', guard='!VER150'))

# constants and types
for c in ['soFromBeginning', 'soFromCurrent', 'soFromEnd', 'fmCreate', 'fmOpenRead', 'fmOpenWrite', 'fmOpenReadWrite', 'fmShareCompat', 'fmShareExclusive',
          'fmShareDenyWrite', 'fmShareDenyRead', 'fmShareDenyNone', 'SecsPerDay', 'DateDelta']:
    TESTS.append(N('c.' + c, f'RI({c});'))
for c in ['toEOF', 'toSymbol', 'toString', 'toInteger', 'toFloat']:
    TESTS.append(N('c.' + c, f'RI(Ord({c}));'))
for en, vals in {'TAlignment': ['taLeftJustify', 'taRightJustify', 'taCenter'], 'TDuplicates': ['dupIgnore', 'dupAccept', 'dupError'], 'TOperation': ['opInsert', 'opRemove']}.items():
    TESTS.append(N('t.' + en, ' '.join(f'a := {v}; RI(Ord(a));' for v in vals), f'var a: {en};'))
TESTS.append(N('t.THandle', 'h := 7; RI(h);', 'var h: THandle;'))
TESTS.append(N('t.TRect', 'r.Left := 1; r.Top := 2; r.Right := 3; r.Bottom := 4; RI(r.Left); RI(r.Top); RI(r.Right); RI(r.Bottom);', 'var r: TRect;'))
TESTS.append(N('t.TComponentState', "s := [csLoading, csUpdating]; RB(csLoading in s); RB(csReading in s); s := []; RB(csLoading in s);", 'var s: TComponentState;'))
TESTS.append(S('t.TNotifyEvent', "e := @H; e(nil); e := nil; RB(e = nil);", "var e: TNotifyEvent;\nprocedure H(Sender: TObject);\nbegin\n  RB(Sender = nil);\nend;\n", want='T,T'))
TESTS.append(S('t.TGetStrProc', "e := @H; e('x');", "var e: TGetStrProc;\nprocedure H(const S: string);\nbegin\n  RS(S);\nend;\n", want='x'))
TESTS.append(S('t.THelpEvent', "b := True; e := @H; RB(e(1, 2, b)); RB(b);", "var e: THelpEvent; b: Boolean;\nfunction H(Command: Word; Data: NativeInt; var CallHelp: Boolean): Boolean;\nbegin\n  CallHelp := False; Result := Command = 1;\nend;\n", want='T,F', guard='!FPC'))

# the routines of Classes (RIRegister_Classes_Routines), each overload under the guard of the spaces the model has it in;
# a test of a routine a space lacks is not built there
from libsig import routines, unique_names  # noqa: E402

ROUTINE_GUARDS = {n: r.conds for n, r in unique_names(routines('uPSC_classes.pas'))}
ROUTINES_TESTED = set()


def R(name, body, decl='', kind=N, **kw):
    """a routine of Classes against Delphi (kind S: by hand, where Delphi needs other syntax)"""
    ROUTINES_TESTED.add(name)
    g = list(ROUTINE_GUARDS[name]) + ([kw.pop('guard')] if 'guard' in kw else [])
    leak = kw.pop('leak', 0)
    TESTS.append(kind('f.' + name, body, decl, guard=g or None, **kw))
    TESTS[-1].leak = leak


PT = 'var p, q: TPoint; sp, sq: TSmallPoint; r: TRect;'
R('Point', 'p := Point(3, -4); RI(p.X); RI(p.Y);', PT)
R('SmallPoint', 'sp := SmallPoint(3, -4); RI(sp.x); RI(sp.y); sp := SmallPoint(32767, -32768); RI(sp.x); RI(sp.y);', PT)
R('PointsEqual(TPoint,TPoint)', 'RB(PointsEqual(Point(1, 2), Point(1, 2))); RB(PointsEqual(Point(1, 2), Point(2, 1)));', PT)
R('PointsEqual(TSmallPoint,TSmallPoint)', 'RB(PointsEqual(SmallPoint(1, 2), SmallPoint(1, 2))); RB(PointsEqual(SmallPoint(1, 2), SmallPoint(1, 3)));', PT)
R('InvalidPoint(Integer,Integer)', 'RB(InvalidPoint(-1, -1)); RB(InvalidPoint(0, 0)); RB(InvalidPoint(-1, 0));', PT)
R('InvalidPoint(TPoint)', 'RB(InvalidPoint(Point(-1, -1))); RB(InvalidPoint(Point(1, 1)));', PT)
R('InvalidPoint(TSmallPoint)', 'RB(InvalidPoint(SmallPoint(-1, -1))); RB(InvalidPoint(SmallPoint(1, 1)));', PT)
R('Rect(Integer,Integer,Integer,Integer)', 'r := Rect(1, 2, 3, 4); RI(r.Left); RI(r.Top); RI(r.Right); RI(r.Bottom); r := Rect(5, 6, 1, 2); RI(r.Right);', PT)
# by hand: in the oracle Types' Rect, of Integers only, hides this overload of Classes
R('Rect(TPoint,TPoint)', 'r := Rect(Point(1, 2), Point(3, 4)); RI(r.Left); RI(r.Top); RI(r.Right); RI(r.Bottom);', PT, kind=S, want='1,2,3,4')
R('Bounds', 'r := Bounds(1, 2, 30, 40); RI(r.Left); RI(r.Top); RI(r.Right); RI(r.Bottom);', PT)
R('UnRegisterModuleClasses', "UnRegisterModuleClasses(0); RN('ok');")
R('FindGlobalComponent', "RB(FindGlobalComponent('NoSuchComponentName') = nil);")
R('IsUniqueGlobalComponentName', "RB(IsUniqueGlobalComponentName('NoSuchComponentName'));")
CV = 'var c, d: TComponent; sl: TStringList;'
R('InitComponentRes', "c := TComponent.Create(nil); RB(InitComponentRes('NOSUCHRES', c)); c.Free;", CV)
R('ReadComponentRes', "c := TComponent.Create(nil); try ReadComponentRes('NOSUCHRES', c); RN('read'); except RN('exc'); end; c.Free;", CV)
R('ReadComponentResEx', "try c := ReadComponentResEx(0, 'NOSUCHRES'); RB(c = nil); except RN('exc'); end;", CV)
R('GlobalFixupReferences', "GlobalFixupReferences; RN('ok');")
R('BeginGlobalLoading', "BeginGlobalLoading; NotifyGlobalLoading; EndGlobalLoading; RN('ok');")
ROUTINES_TESTED.update({'NotifyGlobalLoading', 'EndGlobalLoading'})
R('LineStart(PChar,PChar)', "p := 'ab' + #10 + 'cd'; RS(LineStart(p, p));", 'var p: PChar;')
R('LineStart(PAnsiChar,PAnsiChar)', "p := 'ab' + #10 + 'cd'; RS(string(LineStart(p, p)));", 'var p: PAnsiChar;')
R('LineStart(TBytes,NativeInt)', "SetLength(b, 5); b[0] := 97; b[1] := 10; b[2] := 98; b[3] := 99; b[4] := 10; RI(LineStart(b, 3)); RI(LineStart(b, 1)); RI(LineStart(b, 0));",
  'var b: TBytes;')
R('ExtractStrings', "sl := TStringList.Create; RI(ExtractStrings([','], [' '], 'a, b,,c', sl)); RS(sl.CommaText); sl.Free;", CV)
R('CheckSynchronize', 'RB(CheckSynchronize);')
R('FreeObjectInstance', "FreeObjectInstance(nil); RN('ok');")
R('DeallocateHWnd', "DeallocateHWnd(0); RN('ok');")
# a method of the script as a window's procedure: Delphi writes it as a method of an object. The method's record stays,
# by design (uPSRuntime PFree): native code may still hold it
WM = 'var h: HWND; n: Integer;\nprocedure W(var Message: TMessage);\nbegin\n  n := n + 1;\nend;\n'
R('AllocateHWnd', "n := 0; h := AllocateHWnd(@W); RB(h <> 0); DeallocateHWnd(h); RB(n > 0);", WM, kind=S, want='T,T', leak=64)
R('MakeObjectInstance', "n := 0; p := MakeObjectInstance(@W); RB(p <> nil); FreeObjectInstance(p); RI(n);",
  WM.replace('var h: HWND;', 'var p: Pointer;'), kind=S, want='T,0', leak=64)
HX = 'var a, t: AnsiString; w: string; b, c: TBytes; i: Integer;'
R('BinToHex(PAnsiChar,PWideChar,Integer)', "a := 'AB'; w := StringOfChar(' ', 4); BinToHex(PAnsiChar(a), PWideChar(w), 2); RS(w);", HX)
R('BinToHex(PAnsiChar,PAnsiChar,Integer)', "a := 'AB'; t := StringOfChar(' ', 4); BinToHex(PAnsiChar(a), PAnsiChar(t), 2); RS(string(t));", HX)
R('BinToHex(Pointer,PWideChar,Integer)', "a := 'AB'; w := StringOfChar(' ', 4); BinToHex(Pointer(a), PWideChar(w), 2); RS(w);", HX)
R('BinToHex(Pointer,PAnsiChar,Integer)', "a := 'AB'; t := StringOfChar(' ', 4); BinToHex(Pointer(a), PAnsiChar(t), 2); RS(string(t));", HX)
R('BinToHex(TBytes,Integer,TBytes,Integer,Integer)', "SetLength(b, 2); b[0] := 171; b[1] := 205; SetLength(c, 4); BinToHex(b, 0, c, 0, 2); for i := 0 to 3 do RI(c[i]);", HX)
R('HexToBin(PWideChar,PAnsiChar,Integer)', "w := '4142x'; t := StringOfChar(' ', 3); RI(HexToBin(PWideChar(w), PAnsiChar(t), 3)); RS(string(t));", HX)
R('HexToBin(PAnsiChar,PAnsiChar,Integer)', "a := '4142'; t := StringOfChar(' ', 2); RI(HexToBin(PAnsiChar(a), PAnsiChar(t), 2)); RS(string(t));", HX)
R('HexToBin(PWideChar,Pointer,Integer)', "w := '4142'; t := StringOfChar(' ', 2); RI(HexToBin(PWideChar(w), Pointer(t), 2)); RS(string(t));", HX)
R('HexToBin(PAnsiChar,Pointer,Integer)', "a := '4142'; t := StringOfChar(' ', 2); RI(HexToBin(PAnsiChar(a), Pointer(t), 2)); RS(string(t));", HX)
R('HexToBin(PChar,Integer,TBytes,Integer,Integer)', "w := 'xx4142'; SetLength(b, 3); RI(HexToBin(PChar(w), 2, b, 1, 2)); for i := 0 to 2 do RI(b[i]);", HX)
R('HexToBin(TBytes,Integer,TBytes,Integer,Integer)', "SetLength(c, 4); c[0] := 52; c[1] := 49; c[2] := 52; c[3] := 50; SetLength(b, 2); RI(HexToBin(c, 0, b, 0, 2)); RI(b[0]); RI(b[1]);", HX)
R('ReportClassGroups', "sl := TStringList.Create; ReportClassGroups(sl); RB(sl.Count > 0); sl.Free;", CV)
IM = 'var m: array of TIdentMapEntry; i: Integer; s: string;'
MAP = "SetLength(m, 2); m[0].Value := 1; m[0].Name := 'one'; m[1].Value := 2; m[1].Name := 'two';"
R('IdentToInt', MAP + " RB(IdentToInt('two', i, m)); RI(i); RB(IdentToInt('TWO', i, m)); RB(IdentToInt('three', i, m));", IM)
R('IntToIdent', MAP + " RB(IntToIdent(1, s, m)); RS(s); RB(IntToIdent(3, s, m));", IM)
R('ReadComponentDeltaRes', "c := TComponent.Create(nil); try d := ReadComponentDeltaRes(c, [], nil); RB(d = c); except RN('exc'); end; c.Free;", CV)
R('WriteComponentResFile', "c := TComponent.Create(nil); c.Name := 'Comp1'; c.Tag := 5; WriteComponentResFile(LibTemp('c.res'), c); c.Free;\n"
  "d := TComponent.Create(nil); ReadComponentResFile(LibTemp('c.res'), d); RS(d.Name); RI(d.Tag); d.Free; DeleteFile(LibTemp('c.res')); LibTempDel;", CV)
ROUTINES_TESTED.add('ReadComponentResFile')
R('GetFixupReferenceNames', "c := TComponent.Create(nil); sl := TStringList.Create; GetFixupReferenceNames(c, sl); RI(sl.Count); GetFixupInstanceNames(c, 'x', sl); RI(sl.Count);\n"
  "RedirectFixupReferences(c, 'a', 'b'); RemoveFixupReferences(c, 'a'); RemoveFixups(c); sl.Free; c.Free; RN('ok');", CV)
ROUTINES_TESTED.update({'GetFixupInstanceNames', 'RedirectFixupReferences', 'RemoveFixupReferences', 'RemoveFixups'})
R('FindNestedComponent', "c := TComponent.Create(nil); d := TComponent.Create(c); d.Name := 'Inner'; RB(FindNestedComponent(c, 'Inner') = d); RB(FindNestedComponent(c, 'None') = nil); c.Free;", CV)
CO = 'var a, b: TCollection; it: TCollectionItem; c: TComponent;'
R('CollectionsEqual', "a := LibCollection; b := LibCollection; RB(CollectionsEqual(a, b, nil, nil)); b.Add; RB(CollectionsEqual(a, b, nil, nil)); a.Free; b.Free;", CO)
R('GetUltimateOwner(TCollectionItem)', "a := LibCollection; it := a.Add; RB(GetUltimateOwner(it) = nil); a.Free;", CO)
R('GetUltimateOwner(TCollection)', "a := LibCollection; RB(GetUltimateOwner(a) = nil); a.Free;", CO)
R('GetUltimateOwner(TPersistent)', "c := TComponent.Create(nil); RB(GetUltimateOwner(c) = nil); c.Free;", CO)
# a component as text and back, through every form the streaming routines have
ST = 'var c: TComponent; m1, m2, m3: TMemoryStream; s: TStringStream; f: TStreamOriginalFormat; n: string;'
MK = "c := TComponent.Create(nil); c.Name := 'Comp1'; c.Tag := 7; m1 := TMemoryStream.Create; m1.WriteComponent(c); c.Free; m1.Position := 0; m2 := TMemoryStream.Create; m3 := TMemoryStream.Create;"
FR = ' m1.Free; m2.Free; m3.Free;'
R('ObjectBinaryToText(TStream,TStream)', MK + " ObjectBinaryToText(m1, m2); m2.Position := 0; s := TStringStream.Create(''); s.CopyFrom(m2, 0); RS(s.DataString); s.Free;" + FR, ST)
R('ObjectBinaryToText(TStream,TStream,TStreamOriginalFormat)', MK + " f := sofText; ObjectBinaryToText(m1, m2, f); RI(Ord(f)); RB(m2.Size > 0);" + FR, ST)
R('ObjectTextToBinary(TStream,TStream)', MK + " ObjectBinaryToText(m1, m2); m2.Position := 0; ObjectTextToBinary(m2, m3); RB(m3.Size = m1.Size); m3.Position := 0; RI(Ord(TestStreamFormat(m3)));" + FR, ST)
R('ObjectTextToBinary(TStream,TStream,TStreamOriginalFormat)', MK + " ObjectBinaryToText(m1, m2); m2.Position := 0; f := sofUnknown; ObjectTextToBinary(m2, m3, f); RI(Ord(f)); RB(m3.Size = m1.Size);" + FR, ST)
R('ObjectTextToResource(TStream,TStream,string)', MK + " ObjectBinaryToText(m1, m2); m2.Position := 0; ObjectTextToResource(m2, m3, 'RES1'); m3.Position := 0; RI(Ord(TestStreamFormat(m3)));"
  " m3.Position := 0; RB(GetResourceName(m3, n)); RS(n);" + FR, ST)
R('ObjectTextToResource(TStream,TStream,TStreamOriginalFormat,string)', MK + " ObjectBinaryToText(m1, m2); m2.Position := 0; f := sofUnknown; ObjectTextToResource(m2, m3, f, 'RES1'); RI(Ord(f)); RB(m3.Size > m1.Size);" + FR, ST)
R('ObjectResourceToText(TStream,TStream)', MK + " ObjectBinaryToText(m1, m2); m2.Position := 0; ObjectTextToResource(m2, m3, 'RES1'); m3.Position := 0; m2.Clear; ObjectResourceToText(m3, m2);"
  " m2.Position := 0; s := TStringStream.Create(''); s.CopyFrom(m2, 0); RS(s.DataString); s.Free;" + FR, ST)
R('ObjectResourceToText(TStream,TStream,TStreamOriginalFormat)', MK + " ObjectBinaryToText(m1, m2); m2.Position := 0; ObjectTextToResource(m2, m3, 'RES1'); m3.Position := 0; m2.Clear;"
  " f := sofText; ObjectResourceToText(m3, m2, f); RI(Ord(f)); RB(m2.Size > 0);" + FR, ST)
R('TestStreamFormat', MK + " RI(Ord(TestStreamFormat(m1))); RI(Ord(TestStreamFormat(m2)));" + FR, ST)
R('GetResourceName', MK + " RB(GetResourceName(m1, n)); RS(n);" + FR, ST)
R('WriteObjectResourceHeader', MK + " WriteObjectResourceHeader(m1, m2, 'RES2'); RB(m2.Size > 0); m2.Position := 0; RB(GetResourceName(m2, n)); RS(n);" + FR, ST)
HD = ST + ' x: TBytes;'
R('Write16bitResourceHeader', MK + " SetLength(x, 2); x[0] := 65; x[1] := 66; Write16bitResourceHeader(x, 10, m2); RI(m2.Size);" + FR, HD)
R('Write32bitResourceHeader', MK + " SetLength(x, 2); x[0] := 65; x[1] := 66; Write32bitResourceHeader(x, 10, m2); RI(m2.Size);" + FR, HD)
R('AncestorIsValid', "c := TComponent.Create(nil); RB(AncestorIsValid(nil, c, nil)); RB(AncestorIsValid(c, c, c)); c.Free;", 'var c: TComponent;')
R('GetComponentFieldAddress', "c := TComponent.Create(nil); RB(GetComponentFieldAddress(c, 'NoSuchField') = nil); c.Free;", 'var c: TComponent;')
R('SetComponentFieldAddressCache', "SetComponentFieldAddressCache(True, 16); SetComponentFieldAddressCache(False, 16); RN('ok');")
R('SwapHexEndianness', "RS(SwapHexEndianness('A1B2C3D4')); RS(SwapHexEndianness('')); RS(SwapHexEndianness('ABC'));")
UNTESTED = sorted(set(ROUTINE_GUARDS) - ROUTINES_TESTED)
assert not UNTESTED, f'routines of Classes without a test: {UNTESTED}'

TESTS = finish(SECTION, TESTS)
