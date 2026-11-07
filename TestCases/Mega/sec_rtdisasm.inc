{ uPSDisassembly: the text of every kind of table entry, constant and instruction. Pinned and read through by hand:
  the routine's offsets depend on the width of a character and of an Extended, so what holds a string or an Extended
  is compared without its offsets. }

var
  GRtImageD: TbtAnsiString = '';
  GRtCodeD: TbtAnsiString = '';
  GRtAttrLog: string = '';

{ the text from the variables on: the type table is the same for each and has its own test. Offsets of instructions
  out on request, lines joined by | }
function RtDisNormal(const S: string): string; forward;

function RtDisText(const Src: TbtString; KeepOffsets, Whole: Boolean): string;
var
  lData: TbtAnsiString;
  lOut: string;
  i: Integer;
begin
  lData := RtCompile(Src);
  lOut := 'unset';
  if not IFPS3DataToText(lData, lOut) then
    Result := '#false'
  else
  begin
    Result := '';
    i := 1;
    if not Whole then
      i := Pos('[VARS]', lOut);
    while i <= Length(lOut) do
    begin
      if (not KeepOffsets) and (i < Length(lOut)) and (lOut[i] = ' ') and (lOut[i + 1] = '[') and
        ((i = 1) or (lOut[i - 1] = #10)) then
      begin
        { a line ' [12] ASSIGN ...': the number goes }
        while (i <= Length(lOut)) and (lOut[i] <> ']') do
          Inc(i);
        Result := Result + ' []';
        Inc(i);
        Continue;
      end;
      if lOut[i] = #13 then
      begin
        Inc(i);
        Continue;
      end;
      if lOut[i] = #10 then
        Result := Result + '|'
      else if lOut[i] = ',' then
        Result := Result + ';'
      else
        Result := Result + lOut[i];
      Inc(i);
    end;
    if not Whole then
      Result := RtDisNormal(Result);
  end;
end;

{ type numbers out: they differ between 32 and 64 bits, by what Pointer is }
function RtDisNormal(const S: string): string;
var
  i, lStart: Integer;
  lInDecl: Boolean;

  function At(const What: string): Boolean;
  begin
    Result := Copy(S, i, Length(What)) = What;
  end;

begin
  Result := '';
  i := 1;
  lInDecl := False;
  while i <= Length(S) do
  begin
    if S[i] = '|' then
      lInDecl := False;
    if At('Export: ') then
    begin
      lInDecl := True;
      Result := Result + Copy(S, i, 8);
      Inc(i, 8);
      Continue;
    end;
    if lInDecl and (S[i] >= '0') and (S[i] <= '9') then
    begin
      Inc(i);
      Continue;
    end;
    if At('PUSHTYPE ') then
    begin
      Result := Result + 'PUSHTYPE ';
      Inc(i, 9);
      while (i <= Length(S)) and (S[i] >= '0') and (S[i] <= '9') do
        Inc(i);
      Continue;
    end;
    if At('Var [') then
    begin
      lStart := i;
      while (i <= Length(S)) and (S[i] <> ':') do
        Inc(i);
      Result := Result + Copy(S, lStart, i - lStart + 2);
      Inc(i, 2);
      while (i <= Length(S)) and (S[i] >= '0') and (S[i] <= '9') do
        Inc(i);
      Inc(i);
      Continue;
    end;
    Result := Result + S[i];
    Inc(i);
  end;
end;

var
  GRtDisSrc: TbtString = '';
  GRtDisKeep: Boolean = True;

procedure RtDisRun;
begin
  RN(RtDisText(GRtDisSrc, GRtDisKeep, False));
end;

{ the whole type table is the compiler's own, and differs from one compiler to the next: what stands in it }
procedure RtDisTableRun;
var
  lText: string;
begin
  lText := RtDisText('begin end.', True, True);
  RB(Pos('[TYPES]|Type [0]: ', lText) = 1);
  RB(Pos('U8 Export: BOOLEAN', lText) > 0);
  RB(Pos('ProcPtr Export: ANYMETHOD', lText) > 0);
  RB(Pos('Array of U8 Export: TBYTES', lText) > 0);
  RB(Pos('|[VARS]|[PROCS]|', lText) > 0);
end;

{ whether the main routine's text goes on to its end }
procedure RtDisReachesEndRun;
var
  lText: string;
  lMain: Integer;
begin
  lText := RtDisText(GRtDisSrc, True, False);
  lMain := Pos('!MASTERPROC', lText);
  RB(Pos(' RET|Proc', Copy(lText, 1, lMain)) > 0);
  RB(Pos('Disasm Error', lText) = 0);
end;

{ what the compiled script leaves in its table, as text, whatever a text falls short of: the compiler's own, so only
  on a compiler where the string types have their own numbers }
function RtU(const S: string): string;
begin
  {$IFDEF UNICODE}
  Result := S;
  {$ELSE}
  if S = '' then ;
  Result := '?';
  {$ENDIF}
end;

procedure RtDis(const Name: string; const Src: TbtString; Keep: Boolean; const Want: string);
begin
  GRtDisSrc := Src;
  GRtDisKeep := Keep;
  P(Name, RtDisRun, Want);
end;

{ images by hand: what the compiler does not write }
procedure RtDisImageRun;
var
  lOut: string;
begin
  lOut := '';
  if IFPS3DataToText(GRtImageD, lOut) then
    RN(StringReplace(StringReplace(lOut, #13#10, '|', [rfReplaceAll]), ',', ';', [rfReplaceAll]))
  else
    RN('#false');
end;

procedure RtDisImg(const Name: string; const Image: TbtAnsiString; const Want: string);
begin
  GRtImageD := Image;
  P(Name, RtDisImageRun, Want);
end;

{ one routine, with a table of the standard types behind it }
function RtDisCode(const Code: TbtAnsiString): TbtAnsiString;
var
  lTypes, lCode: TbtAnsiString;
  i: Integer;
begin
  lTypes := '';
  for i := 0 to RtTypeCount - 1 do
    lTypes := lTypes + RtStdType(i);
  lCode := Code;
  Result := RtHdr(RtTypeCount, 1, 0, 0, PSCurrentBuildNo) + lTypes;
  Result := Result + RtProc(Length(Result) + 9, Length(lCode)) + lCode;
end;

{ what is left behind of an image the text falls over }
procedure RtDisLeakRun;
var
  lOut: string;
  lImage: TbtAnsiString;
  lBefore: Int64;
begin
  lImage := RtDisCode(RtB(Cm_Pt) + RtL(RtNoVar));
  IFPS3DataToText(lImage, lOut);
  lOut := '';
  lBefore := HeapBytes;
  RB(IFPS3DataToText(lImage, lOut));
  lOut := '';
  RB(HeapBytes = lBefore);
end;

{ the text of one routine, its head lines cut off }
procedure RtDisOneRun;
var
  lOut: string;
  i: Integer;
begin
  lOut := '';
  if not IFPS3DataToText(RtDisCode(GRtCodeD), lOut) then
  begin
    RN('#false');
    Exit;
  end;
  i := Pos('[PROCS]', lOut);
  lOut := Copy(lOut, i + 9, MaxInt);
  i := Pos(#10, lOut);
  lOut := Copy(lOut, i + 1, MaxInt);
  RN(StringReplace(StringReplace(lOut, #13#10, '|', [rfReplaceAll]), ',', ';', [rfReplaceAll]));
end;

procedure RtDisOne(const Name: string; const Code: TbtAnsiString; const Want: string);
begin
  GRtCodeD := Code;
  P(Name, RtDisOneRun, Want);
end;

procedure RtDisAttrComp(Sender: TPSPascalCompiler);
var
  A: uPSCompiler.TPSAttributeType;
begin
  RtCompBt(Sender);
  A := Sender.AddAttributeType;
  A.OrgName := 'Mark';
  with A.AddField do
  begin
    FieldOrgName := 'Value';
    FieldType := Sender.FindType('Integer');
  end;
  A := Sender.AddAttributeType;
  A.OrgName := 'Tag';
  with A.AddField do
  begin
    FieldOrgName := 'Value';
    FieldType := Sender.FindType('string');
  end;
end;

{ attribute values reach the host's list }
function RtDisUse(Sender: TPSExec; const AttribType: TbtString; Attr: TPSRuntimeAttribute): Boolean;
var
  i: Integer;
begin
  GRtAttrLog := GRtAttrLog + string(AttribType) + '(';
  for i := 0 to Attr.ValueCount - 1 do
    GRtAttrLog := GRtAttrLog + PSVariantToString(NewTPSVariantIFC(Attr.Value[i], False), False, True);
  GRtAttrLog := GRtAttrLog + ');';
  Result := True;
end;

procedure RtDisAttrRun;
var
  E: TPSExec;
  lData: TbtAnsiString;
  lProc: TPSProcRec;
begin
  try
    lData := RtCompile(
      'type [Mark(5)] TT = Integer;' + #10 +
      '[Tag(''xy'')] procedure Pr; begin end;' + #10 +
      'var a: TT;' + #10 +
      'begin a := 1; Pr; end.');
  except
    on X: Exception do
    begin
      RN(X.Message);
      Exit;
    end;
  end;
  GRtAttrLog := '';
  E := TPSExec.Create;
  try
    RtRegSinks(E);
    E.RegisterAttributeType(RtDisUse, 'MARK');
    E.RegisterAttributeType(RtDisUse, 'TAG');
    RB(E.LoadData(lData));
    RN(GRtAttrLog);
    lProc := E.GetProcNo(E.GetProc('PR'));
    RI(lProc.Attributes.Count);
    RB(lProc.Attributes.FindAttribute('TAG') <> nil);
    RB(lProc.Attributes.FindAttribute('MARK') = nil);
    RS(string(lProc.Attributes[0].AttribType));
    RI(lProc.Attributes[0].ValueCount);
  finally
    E.Free;
  end;
end;

procedure Sec_rtdisasm;
begin
  Section('rtdisasm', RtCompBt);
  P('the type table', RtDisTableRun, 'T,T,T,T,T');
  RtDis('nothing', 'begin end.', True, RtU('[VARS]|[PROCS]|Proc [0] Export: !MAIN -| [0] RET|Proc [1] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('an Integer', 'var a: Integer; begin a := 5; end.', True, RtU('[VARS]|Var [0]: S32 |[PROCS]|Proc [0] Export: !MAIN -| [0] ASSIGN GlobalVar[0]; [5]| [15] RET|Proc [1] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('integer types', 'var a: Byte; b: ShortInt; c: Word; d: SmallInt; e: Cardinal; f: Int64; g: UInt64; begin a := 200; b := -5; c := 60000; d := -300; e := 4000000000; f := 5000000000; g := 6000000000; end.', True, RtU('[VARS]|Var [0]: U8 |Var [1]: S8 |Var [2]: U16 |Var [3]: S16 |Var [4]: U32 |Var [5]: S64 |Var [6]: U64 |[PROCS]|Proc [0] Export: !MAIN -| [0] ASSIGN Gl' +
    'obalVar[0]; [200]| [15] ASSIGN GlobalVar[1]; [-5]| [30] ASSIGN GlobalVar[2]; [60000]| [45] ASSIGN GlobalVar[3]; [-300]| [60] ASSIGN GlobalVar[4]; [400' +
    '0000000]| [75] ASSIGN GlobalVar[5]; [5000000000]| [94] ASSIGN GlobalVar[6]; [6000000000]| [113] RET|Proc [1] Export: !MASTERPROC -| [0] CALL' +
    ' 0| [5] RET|'));
  RtDis('float types', 'var a: Single; b: Double; begin a := 2.0; b := 3.0; end.', True, RtU('[VARS]|Var [0]: Single |Var [1]: Double |[PROCS]|Proc [0] Export: !MAIN -| [0] ASSIGN GlobalVar[0]; [2]| [15] ASSIGN GlobalVar[1]; [3]| [34] RET|Proc ' +
    '[1] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('an Extended', 'var a: Extended; begin a := 2.0; end.', False, RtU('[VARS]|Var [0]: Extended |[PROCS]|Proc [0] Export: !MAIN -| [] ASSIGN GlobalVar[0]; [2]| [] RET|Proc [1] Export: !MASTERPROC -| [] CALL 0| [] RET|'));
  RtDis('string constants', 'var a: string; b: tbtString; c: PChar; begin a := ''ab''; b := ''it''''s''; c := ''x''; end.', False, RtU('[VARS]|Var [0]: UnicodeString |Var [1]: UnicodeString |Var [2]: PWideChar |[PROCS]|Proc [0] Export: !MAIN -| [] ASSIGN GlobalVar[0]; [''ab'']| [] ASSIGN' +
    ' GlobalVar[1]; [''it''''s'']| [] ASSIGN GlobalVar[2]; [#120]| [] RET|Proc [1] Export: !MASTERPROC -| [] CALL 0| [] RET|'));
  RtDis('wide constants', 'var a: WideString; b: WideChar; c: PWideChar; begin a := ''wi''; b := ''c''; c := ''y''; end.', False, RtU('[VARS]|Var [0]: WideString |Var [1]: WideChar |Var [2]: PWideChar |[PROCS]|Proc [0] Export: !MAIN -| [] ASSIGN GlobalVar[0]; [''wi'']| [] ASSIGN GlobalV' +
    'ar[1]; [#99]| [] ASSIGN GlobalVar[2]; [#121]| [] RET|Proc [1] Export: !MASTERPROC -| [] CALL 0| [] RET|'));
  RtDis('ansi constants', 'var a: AnsiString; b: AnsiChar; c: PAnsiChar; begin a := ''an''; b := ''d''; c := ''q''; end.', False, RtU('[VARS]|Var [0]: AnsiString |Var [1]: AnsiChar |Var [2]: PAnsiChar |[PROCS]|Proc [0] Export: !MAIN -| [] ASSIGN GlobalVar[0]; [''an'']| [] ASSIGN GlobalV' +
    'ar[1]; [#100]| [] ASSIGN GlobalVar[2]; [#113]| [] RET|Proc [1] Export: !MASTERPROC -| [] CALL 0| [] RET|'));
  RtDis('char constants', 'var a: Char; b: RtbChar; begin a := ''c''; b := ''e''; end.', False, RtU('[VARS]|Var [0]: WideChar |Var [1]: WideChar |[PROCS]|Proc [0] Export: !MAIN -| [] ASSIGN GlobalVar[0]; [#99]| [] ASSIGN GlobalVar[1]; [#101]| [] RET|P' +
    'roc [1] Export: !MASTERPROC -| [] CALL 0| [] RET|'));
  RtDis('a routine constant', 'type TF = procedure; var a: TF; procedure Q; begin end; begin a := @Q; a(); end.', True, RtU('[VARS]|Var [0]: ProcPtr |[PROCS]|Proc [0] Export: !MAIN -| [0] ASSIGN GlobalVar[0]; [PROC: 1]| [15] CALLVAR GlobalVar[0]| [21] RET|Proc [1] Export: Q ' +
    '-| [0] RET|Proc [2] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('types', 'type TR = record a: Integer; s: string; end; var a: TR; b: array of Integer; c: array[3..5] of Byte; d: Variant; e: array of TR; begin end.', True, RtU('[VARS]|Var [0]: Record(S32;UnicodeString) |Var [1]: Array of S32 |Var [2]: StaticArray[3..5] of U8 |Var [3]: Variant |Var [4]: Array of Record(S32;Uni' +
    'codeString) |[PROCS]|Proc [0] Export: !MAIN -| [0] RET|Proc [1] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('a named type', 'var b: Boolean; begin b := True; end.', True, RtU('[VARS]|Var [0]: U8 BOOLEAN|[PROCS]|Proc [0] Export: !MAIN -| [0] ASSIGN GlobalVar[0]; [1]| [12] RET|Proc [1] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('an external routine', 'begin RI(1); end.', True, RtU('[VARS]|[PROCS]|Proc [0] Export: !MAIN -| [0] PUSHTYPE (S64) // 1| [5] ASSIGN Base[1]; [1]| [20] CALL 1| [25] POP // 0| [26] RET|Proc [1]: External Dec' +
    'l: \00\00 RI|Proc [2] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('parameters', 'procedure Q(a: Integer; var b: string; const c: Double); begin end; var s: string; begin Q(1, s, 2.0); end.', False, RtU('[VARS]|Var [0]: UnicodeString |[PROCS]|Proc [0] Export: !MAIN -| [] PUSHTYPE (Double) // 1| [] ASSIGN Base[1]; [2]| [] PUSHTYPE (Pointer) // 2| [] SET' +
    'POINTER Base[2]: GlobalVar[0]| [] PUSHTYPE (S32) // 3| [] ASSIGN Base[3]; [1]| [] CALL 1| [] POP // 2| [] POP // 1| [] POP // 0| [] RET|Proc [1] Expor' +
    't: Q - @ ! @| [] RET|Proc [2] Export: !MASTERPROC -| [] CALL 0| [] RET|'));
  RtDis('function', 'function F(a: Integer): Integer; begin Result := a; end; begin F(1); end.', True, RtU('[VARS]|[PROCS]|Proc [0] Export: !MAIN -| [0] PUSHTYPE (S32) // 1| [5] PUSHTYPE (S32) // 2| [10] ASSIGN Base[2]; [1]| [25] PUSHVAR Base[1] // 3| [31] C' +
    'ALL 1| [36] POP // 2| [37] POP // 1| [38] POP // 0| [39] RET|Proc [1] Export: F  @| [0] ASSIGN Base[-1]; Base[-2]| [11] RET|Proc [2] Export: !MASTERPR' +
    'OC -| [0] CALL 0| [5] RET|'));
  RtDis('calc', 'var i, j: Integer; begin i := 1 + 2; i := i - 3; i := i * 4; i := i div 5; i := i mod 6; j := i shl 1; j := j shr 1; j := j and 7; j := j or 8; j := j xor 9; end.', True, RtU('[VARS]|Var [0]: S32 |Var [1]: S32 |[PROCS]|Proc [0] Export: !MAIN -| [0] ASSIGN GlobalVar[0]; [3]| [15] CALC GlobalVar[0] - [3]| [31] CALC GlobalVar[0' +
    '] * [4]| [47] CALC GlobalVar[0] / [5]| [63] CALC GlobalVar[0] MOD [6]| [79] ASSIGN GlobalVar[1]; GlobalVar[0]| [90] CALC GlobalVar[1] SHL [1]| [106] C' +
    'ALC GlobalVar[1] SHR [1]| [122] CALC GlobalVar[1] AND [7]| [138] CALC GlobalVar[1] OR [8]| [154] CALC GlobalVar[1] XOR [9]| [170] RET|Proc [1] Export:' +
    ' !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('compare', 'var i, j: Integer; b: Boolean; begin b := i >= j; b := i <= j; b := i > j; b := i < j; b := i <> j; b := i = j; end.', True, RtU('[VARS]|Var [0]: S32 |Var [1]: S32 |Var [2]: U8 BOOLEAN|[PROCS]|Proc [0] Export: !MAIN -| [0] COMPARE into GlobalVar[2]: GlobalVar[0] >= GlobalVar[1]| ' +
    '[17] COMPARE into GlobalVar[2]: GlobalVar[0] <= GlobalVar[1]| [34] COMPARE into GlobalVar[2]: GlobalVar[0] > GlobalVar[1]| [51] COMPARE into GlobalVar' +
    '[2]: GlobalVar[0] < GlobalVar[1]| [68] COMPARE into GlobalVar[2]: GlobalVar[0] <> GlobalVar[1]| [85] COMPARE into GlobalVar[2]: GlobalVar[0] = GlobalV' +
    'ar[1]| [102] RET|Proc [1] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('unary', 'var i: Integer; b: Boolean; d: Double; begin b := not b; i := not i; i := -i; d := -d; end.', True, RtU('[VARS]|Var [0]: S32 |Var [1]: U8 BOOLEAN|Var [2]: Double |[PROCS]|Proc [0] Export: !MAIN -| [0] BNOT GlobalVar[1]| [6] INOT GlobalVar[0]| [12] MINUS G' +
    'lobalVar[0]| [18] MINUS GlobalVar[2]| [24] RET|Proc [1] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('loops', 'var i, j: Integer; b: Boolean; begin for i := 1 to 3 do j := j + i; for i := 3 downto 1 do Dec(j); while b do b := False; repeat b := True; until b; end.', True, RtU('[VARS]|Var [0]: S32 |Var [1]: S32 |Var [2]: U8 BOOLEAN|[PROCS]|Proc [0] Export: !MAIN -| [0] ASSIGN GlobalVar[0]; [1]| [15] PUSHTYPE (U8) // 1| [20] C' +
    'OMPARE into Base[1]: GlobalVar[0] <= [3]| [41] COND_NOT_GOTO currpos + 54 Base[1] [105]| [51] CALC GlobalVar[1] + GlobalVar[0]| [63] COMPARE into Base' +
    '[1]: GlobalVar[0] = [2147483647]| [84] COND_GOTO currpos + 11 Base[1] [105]| [94] INC GlobalVar[0]| [100] GOTO currpos + 4294967211 [20]| [105] POP //' +
    ' 0| [106] ASSIGN GlobalVar[0]; [3]| [121] PUSHTYPE (U8) // 1| [126] COMPARE into Base[1]: GlobalVar[0] >= [1]| [147] COND_NOT_GOTO currpos + 64 Base[1' +
    '] [221]| [157] PUSHTYPE (Pointer) // 2| [162] SETPOINTER Base[2]: GlobalVar[1]| [173] CALL 1| [178] POP // 1| [179] COMPARE into Base[1]: GlobalVar[0]' +
    ' = [-2147483648]| [200] COND_GOTO currpos + 11 Base[1] [221]| [210] DEC GlobalVar[0]| [216] GOTO currpos + 4294967201 [126]| [221] POP // 0| [222] PUS' +
    'HTYPE (U8) // 1| [227] ASSIGN Base[1]; GlobalVar[2]| [238] COND_NOT_GOTO currpos + 17 Base[1] [265]| [248] ASSIGN GlobalVar[2]; [0]| [260] GOTO currpo' +
    's + 4294967258 [227]| [265] POP // 0| [266] PUSHTYPE (U8) // 1| [271] ASSIGN GlobalVar[2]; [1]| [283] ASSIGN Base[1]; GlobalVar[2]| [294] COND_NOT_GOT' +
    'O currpos + 4294967263 Base[1] [271]| [304] POP // 0| [305] RET|Proc [1]: External Decl: \00 DEC|Proc [2] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('branches', 'var j: Integer; b: Boolean; begin if b then j := 1 else j := 2; case j of 1: j := 3; 2: j := 4; else j := 5; end; end.', True, RtU('[VARS]|Var [0]: S32 |Var [1]: U8 BOOLEAN|[PROCS]|Proc [0] Export: !MAIN -| [0] PUSHTYPE (U8) // 1| [5] ASSIGN Base[1]; GlobalVar[1]| [16] SETFLAG NOT ' +
    'Base[1]| [23] POP // 0| [24] FLAGGOTO currpos + 20 [49]| [29] ASSIGN GlobalVar[0]; [1]| [44] GOTO currpos + 15 [64]| [49] ASSIGN GlobalVar[0]; [2]| [6' +
    '4] PUSHTYPE (S32) // 1| [69] ASSIGN Base[1]; GlobalVar[0]| [80] PUSHTYPE (U8) // 2| [85] COMPARE into Base[2]: [1] = Base[1]| [106] COND_NOT_GOTO curr' +
    'pos + 20 Base[2] [136]| [116] ASSIGN GlobalVar[0]; [3]| [131] GOTO currpos + 66 [202]| [136] COMPARE into Base[2]: [2] = Base[1]| [157] COND_NOT_GOTO ' +
    'currpos + 20 Base[2] [187]| [167] ASSIGN GlobalVar[0]; [4]| [182] GOTO currpos + 15 [202]| [187] ASSIGN GlobalVar[0]; [5]| [202] POP // 1| [203] POP /' +
    '/ 0| [204] RET|Proc [1] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('exception frames', 'var i: Integer; begin try i := 1; finally i := 2; end; try try i := 1; finally i := 2; end; except i := 3; end; end.', True, RtU('[VARS]|Var [0]: S32 |[PROCS]|Proc [0] Export: !MAIN -| [0] PUSHEXCEPTION 17 4294967295 4294967295 34| [17] ASSIGN GlobalVar[0]; [1]| [32] POPEXCEPTION' +
    ' 0| [34] ASSIGN GlobalVar[0]; [2]| [49] POPEXCEPTION 1| [51] PUSHEXCEPTION 4294967295 53 4294967295 70| [68] PUSHEXCEPTION 17 4294967295 4294967295 34' +
    '| [85] ASSIGN GlobalVar[0]; [1]| [100] POPEXCEPTION 0| [102] ASSIGN GlobalVar[0]; [2]| [117] POPEXCEPTION 1| [119] POPEXCEPTION 0| [121] ASSIGN Global' +
    'Var[0]; [3]| [136] POPEXCEPTION 2| [138] RET|Proc [1] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('a variable call', 'type TF = procedure(x: Integer); var p: TF; procedure Q(x: Integer); begin end; begin p := @Q; p(1); end.', True, RtU('[VARS]|Var [0]: ProcPtr |[PROCS]|Proc [0] Export: !MAIN -| [0] ASSIGN GlobalVar[0]; [PROC: 1]| [15] PUSHTYPE (S32) // 1| [20] ASSIGN Base[1]; [1]| [35' +
    '] CALLVAR GlobalVar[0]| [41] POP // 0| [42] RET|Proc [1] Export: Q - @| [0] RET|Proc [2] Export: !MASTERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('a Variant', 'var v: Variant; begin v := 1; v := v + 1; end.', True, RtU('[VARS]|Var [0]: Variant |[PROCS]|Proc [0] Export: !MAIN -| [0] ASSIGN GlobalVar[0]; [1]| [15] CALC GlobalVar[0] + [1]| [31] RET|Proc [1] Export: !MAST' +
    'ERPROC -| [0] CALL 0| [5] RET|'));
  RtDis('element and field', 'var a: array of Integer; r: record f: Integer; end; i: Integer; begin SetLength(a, 2); a[1] := 2; a[i] := 3; r.f := 4; end.', True, RtU('[VARS]|Var [0]: Array of S32 |Var [1]: Record(S32) |Var [2]: S32 |[PROCS]|Proc [0] Export: !MAIN -| [0] PUSHTYPE (S32) // 1| [5] ASSIGN Base[1]; [2]| ' +
    '[20] PUSHTYPE (Pointer) // 2| [25] SETPOINTER Base[2]: GlobalVar[0]| [36] CALL 1| [41] POP // 1| [42] POP // 0| [43] ASSIGN GlobalVar[0].[1]; [2]| [62' +
    '] ASSIGN GlobalVar[0].GlobalVar[2]; [3]| [81] ASSIGN GlobalVar[1].[0]; [4]| [100] RET|Proc [1]: External Decl: \00 SETLENGTH|Proc [2] Export: !MASTERP' +
    'ROC -| [0] CALL 0| [5] RET|'));

  { what the text falls short of on what a compiler writes }
  GRtDisSrc := 'type TE = (e0, e1); var b: Boolean; s: set of TE; e: TE; begin b := e in s; b := True; end.';
  K('BUG: the disassembler knows comparisons 0 to 5, the text of a routine ends at IN (uPSDisassembly.pas:325)');
  P('a compiled in', RtDisReachesEndRun, 'T,T');
  GRtDisSrc := 'var c: Currency; begin c := 3.5; c := 4; end.';
  K('BUG: the disassembler has no arm for a Currency constant: nothing is read and the rest of the routine is read from the wrong place (uPSDisassembly.pas:149)');
  P('a compiled Currency constant', RtDisReachesEndRun, 'T,T');
  GRtDisSrc := 'var b: set of Byte; begin b := [1, 200]; b := []; end.';
  {$IFDEF UNICODE}
  K('BUG: a set constant is read as bytes into a string of as many wide characters, whose second half is uninitialized heap in the text (uPSDisassembly.pas:165)');
  {$ENDIF}
  GRtCodeD := RtB(CM_P) + RtCT(RtTSet, RtB(65) + RtB(66));
  P('a set constant', RtDisOneRun, ' [0] PUSH [''AB''] // 1|');
  K('BUG: when the text falls over the executor of IFPS3DataToText is not freed (uPSDisassembly.pas:434)');
  P('nothing left behind of a damaged image', RtDisLeakRun, 'F,T');

  { what the compiler does not write: each instruction, by hand }
  RtDisOne('A', RtB(CM_A) + RtG(1) + RtC32(5), ' [0] ASSIGN GlobalVar[1]; [5]|');
  RtDisOne('A of the stack', RtB(CM_A) + RtSk(1) + RtSk(-1), ' [0] ASSIGN Base[1]; Base[-1]|');
  RtDisOne('field', RtB(CM_A) + RtF(1, 2) + RtX(3, 4), ' [0] ASSIGN GlobalVar[1].[2]; GlobalVar[3].GlobalVar[4]|');
  RtDisOne('operand of no kind', RtB(CM_A) + RtB(9) + RtL(0) + RtG(1), ' [0] ASSIGN ; GlobalVar[0]| [7] CALC  + |');
  RtDisOne('stack count back to none', RtB(Cm_Pt) + RtL(RtTInt) + RtB(CM_PO), ' [0] PUSHTYPE 0(S32) // 1| [5] POP // 0|');
  RtDisOne('ST', RtB(Cm_ST) + RtL(1) + RtL(2), ' [0] SETSTACKTYPE Base[1] 2|');
  RtDisOne('ST cut', RtB(Cm_ST) + RtL(1), '');
  RtDisOne('Pt', RtB(Cm_Pt) + RtL(RtTInt), ' [0] PUSHTYPE 0(S32) // 1|');
  RtDisOne('Pt of no type', RtB(Cm_Pt) + RtL(RtNoVar), '#false');
  RtDisOne('Pt cut', RtB(Cm_Pt) + 'xyz', '');
  RtDisOne('P', RtB(CM_P) + RtG(1), ' [0] PUSH GlobalVar[1] // 1|');
  RtDisOne('PV', RtB(CM_PV) + RtG(1), ' [0] PUSHVAR GlobalVar[1] // 1|');
  RtDisOne('PO', RtB(CM_PO), ' [0] POP // 4294967295|');
  RtDisOne('C', RtB(Cm_C) + RtL(7), ' [0] CALL 7|');
  RtDisOne('C cut', RtB(Cm_C) + 'xyz', '');
  RtDisOne('G', RtB(Cm_G) + RtL(2), ' [0] GOTO currpos + 2 [7]|');
  RtDisOne('G cut', RtB(Cm_G) + 'xyz', '');
  RtDisOne('PG', RtB(Cm_PG) + RtL(2), ' [0] POP/GOTO currpos + 2 [7]|');
  RtDisOne('PG cut', RtB(Cm_PG) + 'xyz', '');
  RtDisOne('P2G', RtB(Cm_P2G) + RtL(2), ' [0] POP2/GOTO currpos + 2 [7]|');
  RtDisOne('P2G cut', RtB(Cm_P2G) + 'xyz', '');
  RtDisOne('CG', RtB(Cm_CG) + RtL(2) + RtG(1), ' [0] COND_GOTO currpos + 2 GlobalVar[1] [12]|');
  RtDisOne('CG cut', RtB(Cm_CG) + 'xyz', '');
  RtDisOne('CNG', RtB(Cm_CNG) + RtL(2) + RtG(1), ' [0] COND_NOT_GOTO currpos + 2 GlobalVar[1] [12]|');
  RtDisOne('CNG cut', RtB(Cm_CNG) + 'xyz', '');
  RtDisOne('R', RtB(Cm_R), ' [0] RET|');
  RtDisOne('CV', RtB(Cm_cv) + RtG(1), ' [0] CALLVAR GlobalVar[1]|');
  RtDisOne('INC', RtB(cm_inc) + RtG(1), ' [0] INC GlobalVar[1]|');
  RtDisOne('DEC', RtB(cm_dec) + RtG(1), ' [0] DEC GlobalVar[1]|');
  RtDisOne('SP', RtB(cm_sp) + RtG(1) + RtG(2), ' [0] SETPOINTER GlobalVar[1]: GlobalVar[2]|');
  RtDisOne('SPC', RtB(cm_spc) + RtG(1) + RtG(2), ' [0] SETCOPYPOINTER GlobalVar[1]: GlobalVar[2]|');
  RtDisOne('IN', RtB(cm_in) + RtG(1), ' [0] INOT GlobalVar[1]|');
  RtDisOne('BN', RtB(cm_bn) + RtG(1), ' [0] BNOT GlobalVar[1]|');
  RtDisOne('VM', RtB(cm_vm) + RtG(1), ' [0] MINUS GlobalVar[1]|');
  RtDisOne('SF', RtB(cm_sf) + RtG(1) + RtB(0), ' [0] SETFLAG GlobalVar[1]|');
  RtDisOne('SF not', RtB(cm_sf) + RtG(1) + RtB(1), ' [0] SETFLAG NOT GlobalVar[1]|');
  RtDisOne('SF cut', RtB(cm_sf) + RtG(1), '');
  RtDisOne('FG', RtB(cm_fg) + RtL(2), ' [0] FLAGGOTO currpos + 2 [7]|');
  RtDisOne('FG cut', RtB(cm_fg) + 'xyz', '');
  RtDisOne('PUEXH', RtB(cm_puexh) + RtL(1) + RtL(2) + RtL(3) + RtL(4), ' [0] PUSHEXCEPTION 1 2 3 4|');
  RtDisOne('PUEXH cut', RtB(cm_puexh) + RtL(1) + 'xyz', '');
  RtDisOne('PUEXH cut 2', RtB(cm_puexh) + RtL(1) + RtL(2) + 'xyz', '');
  RtDisOne('PUEXH cut 3', RtB(cm_puexh) + RtL(1) + RtL(2) + RtL(3) + 'xyz', '');
  RtDisOne('PUEXH cut 4', RtB(cm_puexh) + 'xyz', '');
  RtDisOne('POEXH', RtB(cm_poexh) + RtB(3), ' [0] POPEXCEPTION 3|');
  RtDisOne('POEXH cut', RtB(cm_poexh), '');
  RtDisOne('CA +', RtB(CM_CA) + RtB(0) + RtG(1) + RtG(2), ' [0] CALC GlobalVar[1] + GlobalVar[2]|');
  RtDisOne('CA -', RtB(CM_CA) + RtB(1) + RtG(1) + RtG(2), ' [0] CALC GlobalVar[1] - GlobalVar[2]|');
  RtDisOne('CA *', RtB(CM_CA) + RtB(2) + RtG(1) + RtG(2), ' [0] CALC GlobalVar[1] * GlobalVar[2]|');
  RtDisOne('CA /', RtB(CM_CA) + RtB(3) + RtG(1) + RtG(2), ' [0] CALC GlobalVar[1] / GlobalVar[2]|');
  RtDisOne('CA mod', RtB(CM_CA) + RtB(4) + RtG(1) + RtG(2), ' [0] CALC GlobalVar[1] MOD GlobalVar[2]|');
  RtDisOne('CA shl', RtB(CM_CA) + RtB(5) + RtG(1) + RtG(2), ' [0] CALC GlobalVar[1] SHL GlobalVar[2]|');
  RtDisOne('CA shr', RtB(CM_CA) + RtB(6) + RtG(1) + RtG(2), ' [0] CALC GlobalVar[1] SHR GlobalVar[2]|');
  RtDisOne('CA and', RtB(CM_CA) + RtB(7) + RtG(1) + RtG(2), ' [0] CALC GlobalVar[1] AND GlobalVar[2]|');
  RtDisOne('CA or', RtB(CM_CA) + RtB(8) + RtG(1) + RtG(2), ' [0] CALC GlobalVar[1] OR GlobalVar[2]|');
  RtDisOne('CA xor', RtB(CM_CA) + RtB(9) + RtG(1) + RtG(2), ' [0] CALC GlobalVar[1] XOR GlobalVar[2]|');
  RtDisOne('CA as', RtB(CM_CA) + RtB(10) + RtG(1) + RtG(2), ' [0] CALC GlobalVar[1] AS GlobalVar[2]|');
  RtDisOne('CA of no kind', RtB(CM_CA) + RtB(11) + RtG(1) + RtG(2), '');
  RtDisOne('CA cut', RtB(CM_CA), '');
  RtDisOne('CO >=', RtB(CM_CO) + RtB(0) + RtG(1) + RtG(2) + RtG(3), ' [0] COMPARE into GlobalVar[1]: GlobalVar[2] >= GlobalVar[3]|');
  RtDisOne('CO <=', RtB(CM_CO) + RtB(1) + RtG(1) + RtG(2) + RtG(3), ' [0] COMPARE into GlobalVar[1]: GlobalVar[2] <= GlobalVar[3]|');
  RtDisOne('CO >', RtB(CM_CO) + RtB(2) + RtG(1) + RtG(2) + RtG(3), ' [0] COMPARE into GlobalVar[1]: GlobalVar[2] > GlobalVar[3]|');
  RtDisOne('CO <', RtB(CM_CO) + RtB(3) + RtG(1) + RtG(2) + RtG(3), ' [0] COMPARE into GlobalVar[1]: GlobalVar[2] < GlobalVar[3]|');
  RtDisOne('CO <>', RtB(CM_CO) + RtB(4) + RtG(1) + RtG(2) + RtG(3), ' [0] COMPARE into GlobalVar[1]: GlobalVar[2] <> GlobalVar[3]|');
  RtDisOne('CO =', RtB(CM_CO) + RtB(5) + RtG(1) + RtG(2) + RtG(3), ' [0] COMPARE into GlobalVar[1]: GlobalVar[2] = GlobalVar[3]|');
  K('BUG: the disassembler knows comparisons 0 to 5, the text of a routine ends at IN (uPSDisassembly.pas:325)');
  RtDisOne('CO in', RtB(CM_CO) + RtB(6) + RtG(1) + RtG(2) + RtG(3), ' [0] COMPARE into GlobalVar[1]: GlobalVar[2] IN GlobalVar[3]|');
  K('BUG: the disassembler knows comparisons 0 to 5, the text of a routine ends at IS (uPSDisassembly.pas:325)');
  RtDisOne('CO is', RtB(CM_CO) + RtB(7) + RtG(1) + RtG(2) + RtG(3), ' [0] COMPARE into GlobalVar[1]: GlobalVar[2] IS GlobalVar[3]|');
  RtDisOne('CO cut', RtB(CM_CO), '');
  K('BUG: cm_nop, which RunScript runs, is an error to the disassembler (uPSDisassembly.pas:388)');
  RtDisOne('nop', RtB(cm_nop), ' [0] NOP|');
  K('BUG: cm_nop, which RunScript runs, is an error to the disassembler (uPSDisassembly.pas:388)');
  RtDisOne('nop among others', RtB(cm_nop) + RtB(Cm_R), ' [0] NOP| [1] RET|');
  RtDisOne('no such instruction', RtB(99), ' Disasm Error|');
  RtDisOne('no such instruction stops it', RtB(99) + RtB(Cm_R), ' Disasm Error|');

  { constants by type }
  RtDisOne('const U8', RtB(CM_P) + RtCT(RtTU8, RtB(200)), ' [0] PUSH [200] // 1|');
  RtDisOne('const S8', RtB(CM_P) + RtCT(RtTS8, RtB(251)), ' [0] PUSH [-5] // 1|');
  RtDisOne('const U16', RtB(CM_P) + RtCT(RtTU16, RtB(1) + RtB(1)), ' [0] PUSH [257] // 1|');
  RtDisOne('const S16', RtB(CM_P) + RtCT(RtTS16, RtB(255) + RtB(255)), ' [0] PUSH [-1] // 1|');
  RtDisOne('const U32', RtB(CM_P) + RtCT(RtTU32, RtL(4000000000)), ' [0] PUSH [4000000000] // 1|');
  RtDisOne('const S32', RtB(CM_P) + RtC32(-7), ' [0] PUSH [-7] // 1|');
  RtDisOne('const S64', RtB(CM_P) + RtCT(RtTS64, RtL(1) + RtL(1)), ' [0] PUSH [4294967297] // 1|');
  RtDisOne('const U64', RtB(CM_P) + RtCT(RtTU64, RtL(1) + RtL(1)), ' [0] PUSH [4294967297] // 1|');
  RtDisOne('const routine', RtB(CM_P) + RtCT(RtTProc, RtL(3)), ' [0] PUSH [PROC: 3] // 1|');
  RtDisOne('const string', RtB(CM_P) + RtCT(RtTStr, RtName('a''b')), ' [0] PUSH [''a''''b''] // 1|');
  RtDisOne('const PChar', RtB(CM_P) + RtCT(RtTPCh, RtName('c')), ' [0] PUSH [''c''] // 1|');
  RtDisOne('const empty string', RtB(CM_P) + RtCT(RtTStr, RtL(0)), ' [0] PUSH [''''] // 1|');
  RtDisOne('const Char', RtB(CM_P) + RtCT(RtTChar, RtChars('c')), ' [0] PUSH [#99] // 1|');
  RtDisOne('const WideChar', RtB(CM_P) + RtCT(RtTWCh, RtB(65) + RtB(0)), ' [0] PUSH [#65] // 1|');
  RtDisOne('const WideString', RtB(CM_P) + RtCT(RtTWStr, RtWName('wi')), ' [0] PUSH [''wi''] // 1|');
  RtDisOne('const PWideChar', RtB(CM_P) + RtCT(RtTPWCh, RtWName('pw')), ' [0] PUSH [''pw''] // 1|');
  K('BUG: the disassembler has no arm for an AnsiString constant: nothing is read and the rest of the routine is read from the wrong place (uPSDisassembly.pas:149)');
  RtDisOne('const AnsiString', RtB(CM_P) + RtCT(RtTAStr, RtANameL('an')) + RtB(Cm_R), ' [0] PUSH [''an''] // 1| [14] RET|');
  K('BUG: the disassembler has no arm for a UnicodeString constant: nothing is read and the rest of the routine is read from the wrong place (uPSDisassembly.pas:149)');
  RtDisOne('const UnicodeString', RtB(CM_P) + RtCT(RtTUStr, RtWName('un')) + RtB(Cm_R), ' [0] PUSH [''un''] // 1| [16] RET|');
  K('BUG: the disassembler has no arm for a Currency constant: nothing is read and the rest of the routine is read from the wrong place (uPSDisassembly.pas:149)');
  RtDisOne('const Currency', RtB(CM_P) + RtCT(RtTCur, RtL(15000) + RtL(0)) + RtB(Cm_R), ' [0] PUSH [1.5] // 1| [14] RET|');
  K('BUG: the disassembler has no arm for an AnsiChar constant: nothing is read and the rest of the routine is read from the wrong place (uPSDisassembly.pas:149)');
  RtDisOne('const AnsiChar', RtB(CM_P) + RtCT(RtTACh, 'a') + RtB(Cm_R), ' [0] PUSH [#97] // 1| [7] RET|');
  K('BUG: the disassembler has no arm for a PAnsiChar constant: nothing is read and the rest of the routine is read from the wrong place (uPSDisassembly.pas:149)');
  RtDisOne('const PAnsiChar', RtB(CM_P) + RtCT(RtTPACh, RtANameL('an')) + RtB(Cm_R), ' [0] PUSH [''an''] // 1| [12] RET|');
  RtDisOne('const of no type', RtB(CM_P) + RtCT(RtNoVar, ''), ' [0] PUSH [] // 1|');
  RtDisOne('const U8 cut', RtB(CM_P) + RtCT(RtTU8, ''), ' [0] PUSH [] // 1|');
  RtDisOne('const U16 cut', RtB(CM_P) + RtCT(RtTU16, 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const U32 cut', RtB(CM_P) + RtCT(RtTU32, 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const S64 cut', RtB(CM_P) + RtCT(RtTS64, 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const U64 cut', RtB(CM_P) + RtCT(RtTU64, 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const Single cut', RtB(CM_P) + RtCT(RtTSgl, 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const Double cut', RtB(CM_P) + RtCT(RtTDbl, 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const Extended cut', RtB(CM_P) + RtCT(RtTExt, 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const string length cut', RtB(CM_P) + RtCT(RtTStr, 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const string cut', RtB(CM_P) + RtCT(RtTStr, RtL(9) + 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const WideString cut', RtB(CM_P) + RtCT(RtTWStr, RtL(9) + 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const set cut', RtB(CM_P) + RtCT(RtTSet, 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const routine cut', RtB(CM_P) + RtCT(RtTProc, 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('const Char cut', RtB(CM_P) + RtCT(RtTChar, ''), ' [0] PUSH [] // 1|');
  RtDisOne('const WideChar cut', RtB(CM_P) + RtCT(RtTWCh, 'x'), ' [0] PUSH [] // 1| Disasm Error|');
  RtDisOne('operand number cut', RtB(CM_P) + RtB(0) + 'xyz', ' [0] PUSH  // 1| Disasm Error|');
  RtDisOne('type number cut', RtB(CM_P) + RtB(1) + 'xyz', ' [0] PUSH  // 1| Disasm Error|');
  RtDisOne('field cut', RtB(CM_P) + RtB(2) + 'xyz', ' [0] PUSH  // 1| Disasm Error|');
  RtDisOne('field second cut', RtB(CM_P) + RtB(2) + RtL(1) + 'xyz', ' [0] PUSH  // 1| Disasm Error|');
  RtDisOne('index cut', RtB(CM_P) + RtB(3) + 'xyz', ' [0] PUSH  // 1| Disasm Error|');
  RtDisOne('index second cut', RtB(CM_P) + RtB(3) + RtL(1) + 'xyz', ' [0] PUSH  // 1| Disasm Error|');
  RtDisOne('operand cut', RtB(CM_P), ' [0] PUSH  // 1|');

  { tables by hand }
  RtDisImg('refused', 'nonsense', '#false');
  RtDisImg('empty', '', '#false');
  RtDisImg('no routines', RtHdr(1, 0, 1, InvalidVal, PSCurrentBuildNo) + RtTy(btS32) + RtL(0) + RtB(0), '[TYPES]|Type [0]: S32|[VARS]|Var [0]: 0 S32 |[PROCS]|');
  RtDisImg('a named type in a table', RtHdr(1, 0, 0, InvalidVal, PSCurrentBuildNo) + RtB(128 + btS32) + RtName('MYTYPE') + RtL(0), '[TYPES]|Type [0]: S32 Export: MYTYPE|[VARS]|[PROCS]|');
  RtDisImg('an imported routine', RtHdr(0, 1, 0, InvalidVal, PSCurrentBuildNo) + RtB(1) + RtB(3) + RtChars('ABC'), '[TYPES]|[VARS]|[PROCS]|Proc [0]: External: ABC|');
  RtDisImg('an imported routine with a declaration', RtHdr(0, 1, 0, InvalidVal, PSCurrentBuildNo) + RtB(3) + RtB(3) + RtChars('ABC') + RtName('dll:x' + #1 + '\y'), '[TYPES]|[VARS]|[PROCS]|Proc [0]: External Decl: dll:x\01\\y ABC|');
  RtDisImg('an exported routine', RtHdr(0, 1, 0, 0, PSCurrentBuildNo) + RtB(2) + RtL(28 + 1 + 8 + 4 + SizeOf(TbtChar) + 4 + 2 * SizeOf(TbtChar)) + RtL(1) + RtName('F') + RtName('-1') + TbtAnsiChar(Cm_R), '[TYPES]|[VARS]|[PROCS]|Proc [0] Export: F -1| [0] RET|');
  RtDisImg('each simple type', RtHdr(9, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btU8) + RtTy(btS8) + RtTy(btU16) + RtTy(btS16) + RtTy(btU32) + RtTy(btS32) + RtTy(btS64) + RtTy(btU64) + RtTy(btSingle), '[TYPES]|Type [0]: U8|Type [1]: S8|Type [2]: U16|Type [3]: S16|Type [4]: U32|Type [5]: S32|Type [6]: S64|Type [7]: U64|Type [8]: Single|[VARS]|[PROCS]|');
  RtDisImg('each other type', RtHdr(14, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btDouble) + RtTy(btExtended) + RtTy(btCurrency) + RtTy(btU8) + RtTy(btAnsiString) + RtTy(btWideString) + RtTy(btUnicodeString) + RtTy(btU8) + RtTy(btAnsiChar) + RtTy(btWideChar) + RtTy(btU8) + RtTy(btPAnsiChar) + RtTy(btPWideChar) + RtTy(btVariant), '[TYPES]|Type [0]: Double|Type [1]: Extended|Type [2]: Currency|Type [3]: U8|Type [4]: AnsiString|Type [5]: WideString|Type [6]: UnicodeString|Type [7]: U8|' +
    'Type [8]: AnsiChar|Type [9]: WideChar|Type [10]: U8|Type [11]: PAnsiChar|Type [12]: PWideChar|Type [13]: Variant|[VARS]|[PROCS]|');
  RtDisImg('a pointer type', RtHdr(1, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btPointer), '[TYPES]|Type [0]: Pointer|[VARS]|[PROCS]|');
  RtDisImg('composite types', RtHdr(6, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btS32) + RtStdType(RtTClass) + RtB(btArray) + RtL(0) + RtL(0) + RtB(btStaticArray) + RtL(0) + RtL(3) + RtL(5) + RtL(0) + RtB(btRecord) + RtL(2) + RtL(0) + RtL(2) + RtL(0) + RtB(btProcPtr) + RtL(0) + RtL(0), '[TYPES]|Type [0]: S32|Type [1]: Class :TX|Type [2]: Array of S32|Type [3]: StaticArray[5..7] of S32|Type [4]: Record(S32;Array of S32)|Type [5]: ProcP' +
    'tr|[VARS]|[PROCS]|');
  RtDisImg('a set type', RtHdr(1, 0, 0, InvalidVal, PSCurrentBuildNo) + RtB(btSet) + RtL(8) + RtL(0), '[TYPES]|Type [0]: Set|[VARS]|[PROCS]|');
  RtDisImg('an interface type', RtHdr(1, 0, 0, InvalidVal, PSCurrentBuildNo) + RtB(btInterface) + RtL(1) + RtL(1) + RtL(1) + RtL(1) + RtL(0), '[TYPES]|Type [0]: Interface|[VARS]|[PROCS]|');
  RtDisImg('a variable that is exported', RtHdr(1, 0, 1, InvalidVal, PSCurrentBuildNo) + RtTy(btS32) + RtL(0) + RtB(1) + RtName('V'), '[TYPES]|Type [0]: S32|[VARS]|Var [0]: 0 S32 |[PROCS]|');

  Section('rtdisasm2', RtDisAttrComp);
  GRtSrc := 'type [Mark(5)] TT = Integer;' + #10 + '[Tag(''x'')] procedure Pr; begin end;' + #10 + 'begin Pr; end.';
  {$IF SizeOf(TbtChar) = 1}
  K('BUG: a text of one character is refused for an attribute field of type string where a Char is one byte (ReadAttributes, uPSCompiler.pas:17373)');
  {$IFEND}
  T('attribute of a one-character text', GRtSrc, '');
  P('attribute values', RtDisAttrRun, 'T,TAG(xy);,1,T,T,TAG,1');
  RtDis('attributes do not change the text',
    'type [Mark(5)] TT = Integer;' + #10 + '[Tag(''xy'')] procedure Pr; begin end;' + #10 + 'var a: TT;' + #10 + 'begin a := 1; Pr; end.', True, '?');
end;
