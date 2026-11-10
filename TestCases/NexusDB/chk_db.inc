{ uPSC_DB, uPSR_DB (41c1150): only what needs neither a database nor a data set }

procedure TableDB;
begin
  Area('B', '41c1150');
  CurHosts := [hClasses, hDB];
  // "TParams declared no constructor, so a script's TParams.Create reached TObject.Create"
  R('TParams.Create initialises the list', 'var p: TParams; begin p := TParams.Create; RI(p.Count); p.Free; end.', '0');
  // "TParamType is the enumeration ... and the script declares it a Byte with these constants as bit masks"
  R('ptInput..ptResult are the ordinals', 'begin RI(Ord(ptInput)); RI(Ord(ptOutput)); RI(Ord(ptInputOutput)); RI(Ord(ptResult)); end.', '1,2,3,4');
  // "TDataSet.FilterOptions is declared with TFilterOptions, which nothing declared, so the property was dropped"
  CO('TDataSet.FilterOptions is declared', 'var d: TDataSet; begin d.FilterOptions := [foCaseInsensitive]; end.');
  // "An enumeration declared to scripts with fewer members than Delphi's ... TFieldType"
  R('TFieldType reaches Delphi''s last member', 'begin RI(Ord(ftSingle)); end.', IntToStr(Ord(DB.ftSingle)));
  // "And TFieldChars ... was declared nowhere, so TField.ValidChars was dropped"
  CO('TField.ValidChars is declared', 'var f: TField; s: TFieldChars; begin s := f.ValidChars; end.');
  // "TFieldAttributes was declared as a Byte with its members as numeric constants"
  CO('TFieldAttributes takes the set form', 'var fd: TFieldDef; begin fd.Attributes := [faRequired]; end.');
  // "TGuidField derives from TStringField"
  CO('TGuidField is a TStringField', 'var g: TGuidField; s: TStringField; begin s := g; end.');
  // "The compiler declares TParams.AssignValues and the run time's registration of it is commented out"
  R('TParams.AssignValues loads', 'var a, b: TParams; begin a := TParams.Create; b := TParams.Create; a.AssignValues(b); a.Free; b.Free; RI(1); end.', '1');
  // "From Delphi 2009 TLookupList is abstract ... a script creating a TLookupList got an object whose every list call raised EAbstractError"
  // As in Delphi now (the generated uPSC_DB): from Delphi 2009 the list is a TDefaultLookupList, a TLookupList is abstract
  {$IF defined(FPC) or (CompilerVersion < 20)}
  R('TLookupList.Create gives a working list', 'var l: TLookupList; begin l := TLookupList.Create; l.Add("a", 1); RV(l.ValueOfKey("a")); l.Free; end.', '1');
  {$ELSE}
  R('TDefaultLookupList.Create gives a working list', 'var l: TLookupList; begin l := TDefaultLookupList.Create; l.Add("a", 1); RV(l.ValueOfKey("a")); l.Free; end.', '1');
  {$IFEND}
  // "TParam.AsBlob is declared to scripts as TBlobData = string, and from Delphi 2009 Delphi's TBlobData is bytes"
  R('TParam.AsBlob round trip', 'var ps: TParams; p: TParam; begin ps := TParams.Create; p := ps.CreateParam(ftBlob, "b", ptInput); p.AsBlob := "abc"; RS(p.AsBlob); ps.Free; end.', 'abc');
  // "An event property bound with RegisterPropertyHelper -- a script could assign it and stopped reading it"
  R('TField.OnChange can be read back',
    'procedure H(Sender: TField); begin end; var f: TStringField; e: TFieldNotifyEvent; begin f := TStringField.Create(nil); f.OnChange := @H; try e := f.OnChange; RI(1); except RI(2); end; f.Free; end.', '1');
  CurHosts := [];
end;
