{ What the generated host sections share (TestCases/tools/gen_hostvcl.py): the same statements run compiled by this
  very compiler and in a script, in one process, so each compiler's own VCL and RTL is the judge. }

var
  HV_TESrc: TbtString = '';

procedure HV_TERun;
var
  s: string;
begin
  s := Observe(HV_TESrc);
  GOut := s;
end;

{ as T, outside the leak check }
procedure TE(const Name: string; const Src: TbtString; const Want: string);
begin
  HV_TESrc := Src;
  P(Name, HV_TERun, Want);
end;

{ the Delphi side of a test: its output is what the script has to print }
procedure B(const Name: string; Fn: TTestProc; const Src: TbtString);
var
  Want: string;
begin
  GOut := '';
  try
    Fn();
    Want := GOut;
  except
    on E: Exception do
      Want := GOut + '#D:' + E.ClassName;
  end;
  GOut := '';
  T(Name, Src, Want);
end;

{$IFNDEF FPC}

{$IF CompilerVersion >= 20}{$DEFINE HOST2009UP}{$IFEND}
{$IF CompilerVersion >= 21}{$DEFINE HOST2010UP}{$IFEND}
{$IF CompilerVersion >= 23}{$DEFINE HOSTXE2UP}{$IFEND}
{$IF CompilerVersion >= 30}{$DEFINE HOST10UP}{$IFEND}
{$IF CompilerVersion >= 31}{$DEFINE HOST101UP}{$IFEND}
{$IF CompilerVersion >= 32}{$DEFINE HOST102UP}{$IFEND}
{$IF CompilerVersion >= 33}{$DEFINE HOST103UP}{$IFEND}
{$IF CompilerVersion >= 34}{$DEFINE HOST104UP}{$IFEND}
{$IF CompilerVersion >= 35}{$DEFINE HOST11UP}{$IFEND}
{ uPSI_Dialogs takes @CreateMessageDialog, and that is the overload of 3 parameters on 7 and 10 to 10.3, of 5 from 10.4,
  of 4 on 2009, measured.  The script declares 3: on 2009 the callee's ret 4 takes the process with it, so no test there }
{$IF (CompilerVersion < 20) or (CompilerVersion >= 30)}{$DEFINE HOST_MSGDLG}{$IFEND}
{$IF Defined(CPUX64) and (CompilerVersion < 33)}{$DEFINE HOST_POINT64}{$IFEND}
{$IF Defined(CPUX64) or (CompilerVersion < 20)}{$DEFINE HOST_HKEYCONST}{$IFEND}

var
  HV_RT: TPSRuntimeClassImporter = nil;
  HV_Dir: string = '';

{ a file in the suite's own temporary folder }
function HVTemp(const Name: string): string;
var
  Buf: array[0..511] of Char;
begin
  if HV_Dir = '' then
  begin
    GetTempPath(512, Buf);
    HV_Dir := string(Buf) + 'PascalScriptMegaTest' + IntToStr(GetCurrentProcessId) + '\';
    ForceDirectories(HV_Dir);
  end;
  Result := HV_Dir + Name;
end;

procedure HVTempGone;
var
  R: TSearchRec;
begin
  if HV_Dir = '' then
    Exit;
  if FindFirst(HV_Dir + '*', faAnyFile, R) = 0 then
  begin
    repeat
      if (R.Attr and faDirectory) = 0 then
        SysUtils.DeleteFile(HV_Dir + R.Name);
    until FindNext(R) <> 0;
    SysUtils.FindClose(R);
  end;
  RemoveDir(HV_Dir);
  HV_Dir := '';
end;

function HVApp: TApplication;
begin
  Result := Application;
end;

type
  THV_Form = class(TForm)
  public
    function ShowModal: Integer; override;
  end;

function THV_Form.ShowModal: Integer;
begin
  Result := 42;
end;

function HVModal: TForm;
begin
  Result := THV_Form.CreateNew(nil, 0);
end;

procedure HVPoke(P: PChar; Size: Integer);
begin
  StrPLCopy(P, 'xyz', Size - 1);
end;

function HVCharSize: Integer;
begin
  Result := SizeOf(Char);
end;

function HVFmCreate: Integer;
begin
  Result := fmCreate;
end;

function HVHKCU: HKEY;
begin
  Result := HKEY_CURRENT_USER;
end;

function HVPopups: TPopupList;
begin
  Result := PopupList;
end;

function HVInst: THandle;
begin
  Result := THandle(HInstance);
end;

{ whether the published event holds a method }
function HVEv(O: TObject; const Name: string): Boolean;
var
  M: TMethod;
begin
  M := GetMethodProp(O, Name);
  Result := M.Code <> nil;
end;

{ runs the published TNotifyEvent }
{ a published event of each signature the imports declare, called with values the script reports }
procedure HVFireK(O: TObject; const Name: string; Kind: Integer);
var
  M: TMethod;
  w: Word;
  c: Char;
  b: Boolean;
  r: TRect;
  i, j: Integer;
  a: TCloseAction;
  d: TDragObject;
  bmp: TBitmap;
begin
  if Kind >= 19 then
  begin
    { not published }
    if Kind = 19 then
    begin
      b := False;
      TApplication(O).OnIdle(O, b);
      RB(b);
    end
    else
    begin
      b := False;
      RB(TApplication(O).OnHelp(3, 4, b));
      RB(b);
    end;
    Exit;
  end;
  M := GetMethodProp(O, Name);
  r.Left := 1;
  r.Top := 2;
  r.Right := 3;
  r.Bottom := 4;
  case Kind of
    1:
      begin
        w := 65;
        TKeyEvent(M)(O, w, [ssCtrl, ssAlt]);
        RI(w);
      end;
    2:
      begin
        c := 'a';
        TKeyPressEvent(M)(O, c);
        RC(c);
      end;
    3: TMouseEvent(M)(O, mbRight, [ssShift], 3, 4);
    4: TMouseMoveEvent(M)(O, [ssAlt], 5, 6);
    5: TDragDropEvent(M)(O, O, 7, 8);
    6:
      begin
        b := False;
        TDragOverEvent(M)(O, O, 1, 2, dsDragMove, b);
        RB(b);
      end;
    7: TEndDragEvent(M)(O, O, 1, 2);
    8:
      begin
        d := nil;
        TStartDragEvent(M)(O, d);
        RB(d = nil);
      end;
    9: TDrawItemEvent(M)(TWinControl(O), 1, r, [odSelected, odFocused]);
    10:
      begin
        i := 5;
        TMeasureItemEvent(M)(TWinControl(O), 1, i);
        RI(i);
      end;
    11:
      begin
        a := caHide;
        TCloseEvent(M)(O, a);
        RI(Ord(a));
      end;
    12:
      begin
        b := True;
        TCloseQueryEvent(M)(O, b);
        RB(b);
      end;
    13:
      begin
        i := 3;
        TScrollEvent(M)(O, scLineUp, i);
        RI(i);
      end;
    14: TSectionEvent(M)(O, 1, 2);
    15, 16, 17:
      begin
        bmp := TBitmap.Create;
        try
          i := 5;
          j := 6;
          case Kind of
            15: TMenuDrawItemEvent(M)(O, bmp.Canvas, r, True);
            16:
              begin
                TMenuMeasureItemEvent(M)(O, bmp.Canvas, i, j);
                RI(i);
                RI(j);
              end;
            17: TAdvancedMenuDrawItemEvent(M)(O, bmp.Canvas, r, [odFocused]);
          end;
        finally
          bmp.Free;
        end;
      end;
  end;
end;

procedure HVFire(O: TObject; const Name: string);
var
  M: TMethod;
begin
  M := GetMethodProp(O, Name);
  if M.Code <> nil then
    TNotifyEvent(M)(O);
end;

{ ---- a data set in memory, no database: each record a block of slots holding a field's bytes as TField passed them ---- }

{$IF CompilerVersion >= 30}{$DEFINE HDS_RECBUF}{$IFEND}

type
  {$IF CompilerVersion >= 20}
  THD_Buf = TRecordBuffer;
  {$ELSE}
  THD_Buf = PChar;
  {$IFEND}

  PHD_Head = ^THD_Head;
  THD_Head = packed record
    Flag: TBookmarkFlag;
    Id: Integer;
  end;

  THD = class(TDataSet)
  private
    FRecs: TList;
    FBlobs: TStringList;
    FOpen: Boolean;
    FCur: Integer;
    FSize: Integer;
    FLastId: Integer;
    FFilterBuf: Pointer;
    function CurBuf: Pointer;
    function SlotOf(Field: TField): Integer;
    function DoGet(Field: TField; P: Pointer): Boolean;
    procedure DoSet(Field: TField; P: Pointer);
    function IndexOfId(Id: Integer): Integer;
    procedure DoPost(Buf: Pointer; Append: Boolean);
    function BlobKey(Field: TField): string;
    procedure ClearAll;
    procedure InitBuf(Buf: Pointer);
    function ReadRec(Buffer: Pointer; GetMode: TGetMode; DoCheck: Boolean): TGetResult;
  protected
    function AllocRecordBuffer: THD_Buf; override;
    procedure FreeRecordBuffer(var Buffer: THD_Buf); override;
    function GetRecordSize: Word; override;
    {$IFDEF HDS_RECBUF}
    procedure GetBookmarkData(Buffer: TRecBuf; Data: TBookmark); overload; override;
    function GetBookmarkFlag(Buffer: TRecBuf): TBookmarkFlag; overload; override;
    procedure InternalAddRecord(Buffer: TRecBuf; Append: Boolean); overload; override;
    procedure InternalGotoBookmark(Bookmark: TBookmark); overload; override;
    procedure InternalInitRecord(Buffer: TRecBuf); overload; override;
    procedure InternalSetToRecord(Buffer: TRecBuf); overload; override;
    procedure SetBookmarkFlag(Buffer: TRecBuf; Value: TBookmarkFlag); overload; override;
    procedure SetBookmarkData(Buffer: TRecBuf; Data: TBookmark); overload; override;
    function GetRecord(Buffer: TRecBuf; GetMode: TGetMode; DoCheck: Boolean): TGetResult; overload; override;
    procedure SetFieldData(Field: TField; Buffer: TValueBuffer); overload; override;
    {$ELSE}
    procedure GetBookmarkData(Buffer: THD_Buf; Data: Pointer); override;
    function GetBookmarkFlag(Buffer: THD_Buf): TBookmarkFlag; override;
    procedure InternalAddRecord(Buffer: Pointer; Append: Boolean); override;
    procedure InternalGotoBookmark(Bookmark: Pointer); override;
    procedure InternalInitRecord(Buffer: THD_Buf); override;
    procedure InternalSetToRecord(Buffer: THD_Buf); override;
    procedure SetBookmarkFlag(Buffer: THD_Buf; Value: TBookmarkFlag); override;
    procedure SetBookmarkData(Buffer: THD_Buf; Data: Pointer); override;
    function GetRecord(Buffer: THD_Buf; GetMode: TGetMode; DoCheck: Boolean): TGetResult; override;
    procedure SetFieldData(Field: TField; Buffer: Pointer); overload; override;
    {$ENDIF}
    procedure InternalClose; override;
    procedure InternalDelete; override;
    procedure InternalFirst; override;
    procedure InternalHandleException; override;
    procedure InternalInitFieldDefs; override;
    procedure InternalLast; override;
    procedure InternalOpen; override;
    procedure InternalPost; override;
    function IsCursorOpen: Boolean; override;
    function GetRecordCount: Integer; override;
    function GetRecNo: Integer; override;
    procedure SetRecNo(Value: Integer); override;
  public
    FailPost, FailDelete, FailEdit: Boolean;
    constructor Create(AOwner: TComponent); override;
    destructor Destroy; override;
    {$IFDEF HDS_RECBUF}
    function GetFieldData(Field: TField; var Buffer: TValueBuffer): Boolean; overload; override;
    {$ELSE}
    function GetFieldData(Field: TField; Buffer: Pointer): Boolean; overload; override;
    {$ENDIF}
    function CreateBlobStream(Field: TField; Mode: TBlobStreamMode): TStream; override;
  end;

  THD_Blob = class(TMemoryStream)
  private
    FDS: THD;
    FKey: string;
    FField: TField;
    FWrite: Boolean;
  public
    destructor Destroy; override;
  end;

const
  HD_HeadSize = SizeOf(THD_Head);
  HD_SlotSize = 64;

constructor THD.Create(AOwner: TComponent);
begin
  inherited Create(AOwner);
  FRecs := TList.Create;
  FBlobs := TStringList.Create;
  FCur := -1;
end;

procedure THD.ClearAll;
var
  i: Integer;
begin
  for i := 0 to FRecs.Count - 1 do
    FreeMem(FRecs[i]);
  FRecs.Clear;
  for i := 0 to FBlobs.Count - 1 do
    FBlobs.Objects[i].Free;
  FBlobs.Clear;
end;

destructor THD.Destroy;
begin
  Close;
  ClearAll;
  FRecs.Free;
  FBlobs.Free;
  inherited Destroy;
end;

function THD.AllocRecordBuffer: THD_Buf;
begin
  GetMem(Pointer(Result), FSize);
  InitBuf(Pointer(Result));
end;

procedure THD.FreeRecordBuffer(var Buffer: THD_Buf);
begin
  FreeMem(Pointer(Buffer));
  Buffer := nil;
end;

function THD.GetRecordSize: Word;
begin
  Result := FSize;
end;

procedure THD.InitBuf(Buf: Pointer);
begin
  FillChar(Buf^, FSize, 0);
end;

function THD.CurBuf: Pointer;
begin
  case State of
    dsBrowse:
      if IsEmpty then
        Result := nil
      else
        Result := Pointer(ActiveBuffer);
    dsEdit, dsInsert, dsNewValue, dsCurValue, dsOldValue:
      Result := Pointer(ActiveBuffer);
    dsCalcFields:
      Result := Pointer(CalcBuffer);
    dsFilter:
      Result := FFilterBuf;
  else
    Result := nil;
  end;
end;

function THD.SlotOf(Field: TField): Integer;
begin
  Result := HD_HeadSize + (Field.FieldNo - 1) * HD_SlotSize;
end;

function THD.DoGet(Field: TField; P: Pointer): Boolean;
var
  B: PByte;
begin
  Result := False;
  if Field.FieldNo <= 0 then
    Exit;
  B := CurBuf;
  if B = nil then
    Exit;
  Inc(B, SlotOf(Field));
  if B^ = 0 then
    Exit;
  Result := True;
  if P <> nil then
  begin
    Inc(B);
    Move(B^, P^, Field.DataSize);
  end;
end;

procedure THD.DoSet(Field: TField; P: Pointer);
var
  B: PByte;
begin
  if not (State in dsWriteModes) then
    DatabaseError('Not in edit mode', Self);
  B := CurBuf;
  if (B = nil) or (Field.FieldNo <= 0) then
    Exit;
  Inc(B, SlotOf(Field));
  if P = nil then
    B^ := 0
  else
  begin
    B^ := 1;
    Inc(B);
    Move(P^, B^, Field.DataSize);
  end;
  if not (State in [dsCalcFields, dsFilter, dsNewValue]) then
    DataEvent(deFieldChange, NativeInt(Field));
end;

function THD.IndexOfId(Id: Integer): Integer;
var
  i: Integer;
begin
  for i := 0 to FRecs.Count - 1 do
    if PHD_Head(FRecs[i])^.Id = Id then
    begin
      Result := i;
      Exit;
    end;
  Result := -1;
end;

procedure THD.DoPost(Buf: Pointer; Append: Boolean);
var
  P: Pointer;
begin
  GetMem(P, FSize);
  Move(Buf^, P^, FSize);
  Inc(FLastId);
  PHD_Head(P)^.Id := FLastId;
  if Append or (FCur < 0) or (FCur >= FRecs.Count) then
  begin
    FRecs.Add(P);
    FCur := FRecs.Count - 1;
  end
  else
    FRecs.Insert(FCur, P);
end;

function THD.ReadRec(Buffer: Pointer; GetMode: TGetMode; DoCheck: Boolean): TGetResult;
var
  Accept: Boolean;
  Save: TDataSetState;
begin
  repeat
    Accept := True;
    Result := grOK;
    case GetMode of
      gmNext:
        if FCur < FRecs.Count - 1 then
          Inc(FCur)
        else
          Result := grEOF;
      gmPrior:
        if FCur > 0 then
          Dec(FCur)
        else
          Result := grBOF;
      gmCurrent:
        if (FCur < 0) or (FCur >= FRecs.Count) then
          Result := grError;
    end;
    if Result = grOK then
    begin
      Move(FRecs[FCur]^, Buffer^, FSize);
      PHD_Head(Buffer)^.Flag := bfCurrent;
      if Filtered and Assigned(OnFilterRecord) then
      begin
        Save := SetTempState(dsFilter);
        FFilterBuf := Buffer;
        OnFilterRecord(Self, Accept);
        RestoreState(Save);
        if (not Accept) and (GetMode = gmCurrent) then
          Result := grError;
      end;
    end
    else if (Result = grError) and DoCheck then
      DatabaseError('No current record', Self);
  until (Result <> grOK) or Accept;
end;

{$IFDEF HDS_RECBUF}
procedure THD.GetBookmarkData(Buffer: TRecBuf; Data: TBookmark);
begin
  PInteger(@Data[0])^ := PHD_Head(Buffer)^.Id;
end;

function THD.GetBookmarkFlag(Buffer: TRecBuf): TBookmarkFlag;
begin
  Result := PHD_Head(Buffer)^.Flag;
end;

procedure THD.InternalAddRecord(Buffer: TRecBuf; Append: Boolean);
begin
  DoPost(Pointer(Buffer), Append);
end;

procedure THD.InternalGotoBookmark(Bookmark: TBookmark);
begin
  FCur := IndexOfId(PInteger(@Bookmark[0])^);
end;

procedure THD.InternalInitRecord(Buffer: TRecBuf);
begin
  InitBuf(Pointer(Buffer));
end;

procedure THD.InternalSetToRecord(Buffer: TRecBuf);
begin
  FCur := IndexOfId(PHD_Head(Buffer)^.Id);
end;

procedure THD.SetBookmarkFlag(Buffer: TRecBuf; Value: TBookmarkFlag);
begin
  PHD_Head(Buffer)^.Flag := Value;
end;

procedure THD.SetBookmarkData(Buffer: TRecBuf; Data: TBookmark);
begin
  PHD_Head(Buffer)^.Id := PInteger(@Data[0])^;
end;

function THD.GetRecord(Buffer: TRecBuf; GetMode: TGetMode; DoCheck: Boolean): TGetResult;
begin
  Result := ReadRec(Pointer(Buffer), GetMode, DoCheck);
end;

procedure THD.SetFieldData(Field: TField; Buffer: TValueBuffer);
begin
  Field.Validate(Buffer);
  if Buffer = nil then
    DoSet(Field, nil)
  else
    DoSet(Field, @Buffer[0]);
end;

function THD.GetFieldData(Field: TField; var Buffer: TValueBuffer): Boolean;
begin
  if Buffer = nil then
    Result := DoGet(Field, nil)
  else
    Result := DoGet(Field, @Buffer[0]);
end;
{$ELSE}
procedure THD.GetBookmarkData(Buffer: THD_Buf; Data: Pointer);
begin
  PInteger(Data)^ := PHD_Head(Buffer)^.Id;
end;

function THD.GetBookmarkFlag(Buffer: THD_Buf): TBookmarkFlag;
begin
  Result := PHD_Head(Buffer)^.Flag;
end;

procedure THD.InternalAddRecord(Buffer: Pointer; Append: Boolean);
begin
  DoPost(Buffer, Append);
end;

procedure THD.InternalGotoBookmark(Bookmark: Pointer);
begin
  FCur := IndexOfId(PInteger(Bookmark)^);
end;

procedure THD.InternalInitRecord(Buffer: THD_Buf);
begin
  InitBuf(Buffer);
end;

procedure THD.InternalSetToRecord(Buffer: THD_Buf);
begin
  FCur := IndexOfId(PHD_Head(Buffer)^.Id);
end;

procedure THD.SetBookmarkFlag(Buffer: THD_Buf; Value: TBookmarkFlag);
begin
  PHD_Head(Buffer)^.Flag := Value;
end;

procedure THD.SetBookmarkData(Buffer: THD_Buf; Data: Pointer);
begin
  PHD_Head(Buffer)^.Id := PInteger(Data)^;
end;

function THD.GetRecord(Buffer: THD_Buf; GetMode: TGetMode; DoCheck: Boolean): TGetResult;
begin
  Result := ReadRec(Buffer, GetMode, DoCheck);
end;

procedure THD.SetFieldData(Field: TField; Buffer: Pointer);
begin
  Field.Validate(Buffer);
  DoSet(Field, Buffer);
end;

function THD.GetFieldData(Field: TField; Buffer: Pointer): Boolean;
begin
  Result := DoGet(Field, Buffer);
end;
{$ENDIF}

procedure THD.InternalClose;
begin
  BindFields(False);
  if DefaultFields then
    DestroyFields;
  FOpen := False;
end;

procedure THD.InternalDelete;
begin
  if FailDelete then
    DatabaseError('delete refused', Self);
  if (FCur >= 0) and (FCur < FRecs.Count) then
  begin
    FreeMem(FRecs[FCur]);
    FRecs.Delete(FCur);
    if FCur >= FRecs.Count then
      FCur := FRecs.Count - 1;
  end;
end;

procedure THD.InternalFirst;
begin
  FCur := -1;
end;

procedure THD.InternalHandleException;
begin
  { nothing: Application would put up a box }
end;

procedure THD.InternalInitFieldDefs;
begin
  FieldDefs.Clear;
  FieldDefs.Add('ID', ftInteger);
  FieldDefs.Add('NAME', ftString, 20);
  FieldDefs.Add('QTY', ftFloat);
  FieldDefs.Add('FLAG', ftBoolean);
  FieldDefs.Add('WHN', ftDateTime);
  FieldDefs.Add('BIG', ftLargeint);
  FieldDefs.Add('CUR', ftCurrency);
  FieldDefs.Add('SM', ftSmallint);
  FieldDefs.Add('WD', ftWord);
  {$IF CompilerVersion >= 20}
  FieldDefs.Add('WS', ftWideString, 20);
  {$ELSE}
  FieldDefs.Add('WS', ftString, 20); { Delphi 7 keeps a reference in the slot }
  {$IFEND}
  FieldDefs.Add('NOTE', ftMemo);
  FieldDefs.Add('BLB', ftBlob);
  FieldDefs.Add('DT', ftDate);
  FieldDefs.Add('TM', ftTime);
  FieldDefs.Add('BC', ftBCD, 4);
  FieldDefs.Add('FB', ftFMTBcd, 4);
  FieldDefs.Add('BY', ftBytes, 4);
  FieldDefs.Add('VB', ftVarBytes, 4);
  FieldDefs.Add('GD', ftGuid, 38);
  FieldDefs.Add('AI', ftAutoInc);
  FieldDefs.Add('GR', ftGraphic);
end;

procedure THD.InternalLast;
begin
  FCur := FRecs.Count;
end;

procedure THD.InternalOpen;
begin
  InternalInitFieldDefs;
  if DefaultFields then
    CreateFields;
  BindFields(True);
  BookmarkSize := SizeOf(Integer);
  FSize := HD_HeadSize + (FieldDefs.Count + 1) * HD_SlotSize;
  FCur := -1;
  FOpen := True;
end;

procedure THD.InternalPost;
begin
  if FailPost then
    DatabaseError('post refused', Self);
  if State = dsEdit then
    Move(Pointer(ActiveBuffer)^, FRecs[FCur]^, FSize)
  else
    DoPost(Pointer(ActiveBuffer), GetBookmarkFlag(ActiveBuffer) = bfEOF);
end;

function THD.IsCursorOpen: Boolean;
begin
  Result := FOpen;
end;

function THD.GetRecordCount: Integer;
begin
  Result := FRecs.Count;
end;

function THD.GetRecNo: Integer;
begin
  if (State = dsBrowse) and not IsEmpty then
    Result := IndexOfId(PHD_Head(ActiveBuffer)^.Id) + 1
  else
    Result := -1;
end;

procedure THD.SetRecNo(Value: Integer);
begin
  CheckBrowseMode;
  if (Value >= 1) and (Value <= FRecs.Count) then
  begin
    FCur := Value - 1;
    Resync([]);
  end;
end;

function THD.BlobKey(Field: TField): string;
var
  B: Pointer;
begin
  B := CurBuf;
  if B = nil then
    Result := ''
  else
    Result := IntToStr(PHD_Head(B)^.Id) + '/' + IntToStr(Field.FieldNo);
end;

function THD.CreateBlobStream(Field: TField; Mode: TBlobStreamMode): TStream;
var
  S: THD_Blob;
  i: Integer;
begin
  S := THD_Blob.Create;
  S.FDS := Self;
  S.FField := Field;
  S.FKey := BlobKey(Field);
  S.FWrite := Mode <> bmRead;
  if Mode <> bmWrite then
  begin
    i := FBlobs.IndexOf(S.FKey);
    if i >= 0 then
    begin
      TMemoryStream(FBlobs.Objects[i]).Position := 0;
      S.CopyFrom(TMemoryStream(FBlobs.Objects[i]), TMemoryStream(FBlobs.Objects[i]).Size);
      S.Position := 0;
    end;
  end;
  Result := S;
end;

destructor THD_Blob.Destroy;
var
  i: Integer;
  M: TMemoryStream;
begin
  if FWrite and (FKey <> '') then
  begin
    i := FDS.FBlobs.IndexOf(FKey);
    if i < 0 then
      i := FDS.FBlobs.AddObject(FKey, TMemoryStream.Create);
    M := TMemoryStream(FDS.FBlobs.Objects[i]);
    M.Size := 0;
    Position := 0;
    M.CopyFrom(Self, Size);
    if FDS.State in dsWriteModes then
      FDS.DataEvent(deFieldChange, NativeInt(FField));
  end;
  inherited Destroy;
end;

{ a closed data set, for what happens before it opens }
function HVDS: TDataSet;
begin
  Result := THD.Create(nil);
end;

{ open, with three records }
function HVDSOpen: TDataSet;
var
  i: Integer;
const
  Names: array[1..3] of string = ('alpha', 'beta', 'gamma');
begin
  Result := THD.Create(nil);
  Result.Open;
  for i := 1 to 3 do
  begin
    Result.Append;
    Result.FieldByName('ID').AsInteger := i;
    Result.FieldByName('NAME').AsString := Names[i];
    Result.FieldByName('QTY').AsFloat := i + 0.5;
    Result.FieldByName('FLAG').AsBoolean := Odd(i);
    Result.FieldByName('WHN').AsDateTime := 40000 + i;
    Result.FieldByName('BIG').AsFloat := 1000 * i;
    Result.FieldByName('CUR').AsCurrency := i + 0.25;
    Result.FieldByName('SM').AsInteger := -i;
    Result.FieldByName('WD').AsInteger := 100 + i;
    Result.FieldByName('WS').AsString := 'w' + Names[i];
    Result.FieldByName('DT').AsDateTime := 40000 + i;
    Result.FieldByName('TM').AsDateTime := i / 8;
    Result.FieldByName('NOTE').AsString := 'note' + IntToStr(i);
    Result.FieldByName('AI').AsInteger := i;
    Result.Post;
  end;
  Result.First;
end;

procedure HVDSFail(D: TDataSet; Post, Del: Boolean);
begin
  THD(D).FailPost := Post;
  THD(D).FailDelete := Del;
end;

{ the event's method, called as the data set would }
procedure HVFieldText(F: TField);
var
  s: string;
begin
  s := F.DisplayText;
  RS(s);
end;

{ the suite's own key under HKEY_CURRENT_USER\Software\PascalScriptTests; suites that run at once keep apart }
function HVRegKey: string;
begin
  Result := 'Software\PascalScriptTests\Mega' + IntToStr(GetCurrentProcessId);
end;

{ the suite's own registry key gone, whatever a test left, and PascalScriptTests too where nothing else is in it
  (RegDeleteKey leaves a key that has a subkey) }
procedure HVRegGone;
var
  R: TRegistry;
begin
  R := TRegistry.Create;
  try
    R.RootKey := HKEY_CURRENT_USER;
    R.DeleteKey(HVRegKey);
  finally
    R.Free;
  end;
  RegDeleteKey(HKEY_CURRENT_USER, 'Software\PascalScriptTests');
end;

procedure HVDel(const Name: string);
begin
  SysUtils.DeleteFile(HVTemp(Name));
end;

procedure HV_Comp(Sender: TPSPascalCompiler);
begin
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, True);
  RegisterDateTimeLibrary_C(Sender);
  SIRegister_Graphics(Sender, True);
  SIRegister_Controls(Sender);
  SIRegister_Forms(Sender);
  SIRegister_StdCtrls(Sender);
  SIRegister_ExtCtrls(Sender);
  SIRegister_Buttons(Sender);
  SIRegister_Menus(Sender);
  SIRegister_Grids(Sender);
  Sender.AddTypeS('TFileName', 'string'); { uPSI_Dialogs names it, uPSC_SysUtils declares it }
  SIRegister_Dialogs(Sender);
  SIRegister_IniFiles(Sender);
  SIRegister_Registry(Sender);
  SIRegister_DB(Sender);
  Sender.AddDelphiFunction('function HVApp: TApplication');
  Sender.AddDelphiFunction('function HVPopups: TPopupList');
  Sender.AddDelphiFunction('function HVInst: THandle');
  Sender.AddDelphiFunction('procedure HVPoke(P: PChar; Size: Integer)');
  Sender.AddDelphiFunction('function HVCharSize: Integer');
  Sender.AddDelphiFunction('function HVFmCreate: Integer');
  Sender.AddDelphiFunction('function HVHKCU: HKEY');
  Sender.AddDelphiFunction('function HVModal: TForm');
  Sender.AddDelphiFunction('function HVDS: TDataSet');
  Sender.AddDelphiFunction('function HVDSOpen: TDataSet');
  Sender.AddDelphiFunction('procedure HVDSFail(D: TDataSet; Post, Del: Boolean)');
  Sender.AddDelphiFunction('procedure HVFieldText(F: TField)');
  Sender.AddDelphiFunction('function HVRegKey: string');
  Sender.AddDelphiFunction('procedure HVRegGone');
  Sender.AddDelphiFunction('procedure HVDel(const Name: string)');
  Sender.AddDelphiFunction('procedure HVFireK(O: TObject; const Name: string; Kind: Integer)');
  Sender.AddDelphiFunction('function HVTemp(const Name: string): string');
  Sender.AddDelphiFunction('function HVEv(O: TObject; const Name: string): Boolean');
  Sender.AddDelphiFunction('procedure HVFire(O: TObject; const Name: string)');
end;

procedure HV_Exec(Exec: TPSExec);
begin
  if HV_RT = nil then
  begin
    HV_RT := TPSRuntimeClassImporter.Create;
    RIRegister_Std(HV_RT);
    RIRegister_Classes(HV_RT, True);
    RIRegister_Graphics(HV_RT, True);
    RIRegister_Controls(HV_RT);
    RIRegister_StdCtrls(HV_RT);
    RIRegister_ExtCtrls(HV_RT);
    RIRegister_Buttons(HV_RT);
    RIRegister_Forms(HV_RT);
    RIRegister_Menus(HV_RT);
    RIRegister_Grids(HV_RT);
    RIRegister_Dialogs(HV_RT);
    RIRegister_IniFiles(HV_RT);
    RIRegister_Registry(HV_RT);
    RIRegister_DB(HV_RT);
  end;
  RegisterClassLibraryRuntime(Exec, HV_RT);
  RegisterDateTimeLibrary_R(Exec);
  RIRegister_Classes_Routines(Exec);
  RIRegister_Graphics_Routines(Exec);
  RIRegister_Controls_Routines(Exec);
  RIRegister_Forms_Routines(Exec);
  RIRegister_ExtCtrls_Routines(Exec);
  RIRegister_DB_Routines(Exec);
  RIRegister_Grids_Routines(Exec);
  RIRegister_Buttons_Routines(Exec);
  RIRegister_Menus_Routines(Exec);
  RIRegister_Dialogs_Routines(Exec);
  Exec.RegisterDelphiFunction(@HVApp, 'HVAPP', cdRegister);
  Exec.RegisterDelphiFunction(@HVPopups, 'HVPOPUPS', cdRegister);
  Exec.RegisterDelphiFunction(@HVInst, 'HVINST', cdRegister);
  Exec.RegisterDelphiFunction(@HVPoke, 'HVPOKE', cdRegister);
  Exec.RegisterDelphiFunction(@HVCharSize, 'HVCHARSIZE', cdRegister);
  Exec.RegisterDelphiFunction(@HVFmCreate, 'HVFMCREATE', cdRegister);
  Exec.RegisterDelphiFunction(@HVHKCU, 'HVHKCU', cdRegister);
  Exec.RegisterDelphiFunction(@HVModal, 'HVMODAL', cdRegister);
  Exec.RegisterDelphiFunction(@HVDS, 'HVDS', cdRegister);
  Exec.RegisterDelphiFunction(@HVDSOpen, 'HVDSOPEN', cdRegister);
  Exec.RegisterDelphiFunction(@HVDSFail, 'HVDSFAIL', cdRegister);
  Exec.RegisterDelphiFunction(@HVFieldText, 'HVFIELDTEXT', cdRegister);
  Exec.RegisterDelphiFunction(@HVRegKey, 'HVREGKEY', cdRegister);
  Exec.RegisterDelphiFunction(@HVRegGone, 'HVREGGONE', cdRegister);
  Exec.RegisterDelphiFunction(@HVDel, 'HVDEL', cdRegister);
  Exec.RegisterDelphiFunction(@HVFireK, 'HVFIREK', cdRegister);
  Exec.RegisterDelphiFunction(@HVTemp, 'HVTEMP', cdRegister);
  Exec.RegisterDelphiFunction(@HVEv, 'HVEV', cdRegister);
  Exec.RegisterDelphiFunction(@HVFire, 'HVFIRE', cdRegister);
end;

var
  HV_DeclSrc: TbtString = '';

procedure HV_DeclRun;
var
  Data: TbtAnsiString;
  Obs: string;
begin
  if CompileOnly(HV_DeclSrc, Data, Obs) then
    RN('ok')
  else
    RN(Obs);
end;

{ that the script compiles: what it calls would wait for a user or end the message loop }
procedure HV_Declared(const Name: string; const Src: TbtString);
begin
  HV_DeclSrc := Src;
  P(Name, HV_DeclRun, 'ok');
end;

procedure HV_Free;
begin
  FreeAndNil(HV_RT);
  HVTempGone;
end;

{$ENDIF}
