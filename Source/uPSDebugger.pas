unit uPSDebugger;

{$I PascalScript.inc}
interface


uses
  SysUtils, uPSRuntime, uPSUtils;

type
  
  TDebugMode = (dmRun 
  , dmStepOver 
  , dmStepInto
  , dmStepTo
  , dmPaused 
  );
  
  TPSCustomDebugExec = class(TPSExec)
  protected
    FDebugDataLoaded: Boolean;
    FDebugDataForProcs: TIfList;
    FLastProc: TPSProcRec;
    FCurrentDebugProc: Pointer;
    FProcNames: TIFStringList;
    FGlobalVarNames: TIfStringList;
    FCurrentSourcePos, FCurrentRow, FCurrentCol: Cardinal;
    FCurrentFile: tbtstring;

    function GetCurrentProcParams: TIfStringList;

    function GetCurrentProcVars: TIfStringList;
  protected

    procedure ClearDebug; virtual;
    { looks the current routine's debug record up }
    procedure FindCurrentDebugProc;
  public
    function GetCurrentProcNo: Cardinal;

    function GetCurrentPosition: Cardinal;

    function TranslatePosition(Proc, Position: Cardinal): Cardinal;

    function TranslatePositionEx(Proc, Position: Cardinal; var Pos, Row, Col: Cardinal; var Fn: tbtstring): Boolean;

    { True when any opcode of any procedure maps to source row Row. This is
      the exact "may a breakpoint sit on this line" test for IDEs - only
      meaningful while DebugDataLoaded is True. Fn filters by source/module
      name ('' = any file). }
    function HasCodeAtRow(Row: Cardinal; const Fn: tbtstring = ''): Boolean;

    function LoadDebugData(const Data: tbtstring): Longint;

    procedure Clear; override;
    
    property DebugDataLoaded: Boolean read FDebugDataLoaded;
    property GlobalVarNames: TIfStringList read FGlobalVarNames;
  
    property ProcNames: TIfStringList read FProcNames;
  
    property CurrentProcVars: TIfStringList read GetCurrentProcVars;
  
    property CurrentProcParams: TIfStringList read GetCurrentProcParams;

    function FindVariable(Name : AnsiString): PIfVariant;

    function GetGlobalVar(Name : AnsiString): PIfVariant; overload;

    function GetGlobalVar(I: Cardinal): PIfVariant; overload;

    function GetProcVar(Name : AnsiString): PIfVariant; overload;

    function GetProcVar(I: Cardinal): PIfVariant; overload;

    function GetProcParam(Name : AnsiString): PIfVariant; overload;

    function GetProcParam(I: Cardinal): PIfVariant; overload;
  
    function GetCallStack(var Count: Cardinal): tbtString;
  
    constructor Create;
  
    destructor Destroy; override;
  end;
  TPSDebugExec = class;
  
  TOnSourceLine = procedure (Sender: TPSDebugExec; const Name: tbtstring; Position, Row, Col: Cardinal);
  
  TOnIdleCall = procedure (Sender: TPSDebugExec);
  
  TPSDebugExec = class(TPSCustomDebugExec)
  private
    FDebugMode: TDebugMode;
    FStepOverProc: TPSInternalProcRec;
    FStepOverStackBase: Cardinal;
    FOnIdleCall: TOnIdleCall;
    FOnSourceLine: TOnSourceLine;
    FDebugEnabled: Boolean;
    FStepToLine: Cardinal;
    { the run paused at this instruction, its source line reported: resumed, it runs }
    FResuming: Boolean;
  protected
    
    procedure SourceChanged;
    procedure ClearDebug; override;
    procedure RunLine; override;
  public
    constructor Create;
    
    function LoadData(const s: TbtAnsiString): Boolean; override;
    
    procedure Pause; override;
    
    procedure Run;
    
    procedure StepInto;
    
    procedure StepOver;

    procedure StepTo( Line : Cardinal );
    
    procedure Stop; override;
  
    property DebugMode: TDebugMode read FDebugMode;
    
    property OnSourceLine: TOnSourceLine read FOnSourceLine write FOnSourceLine;
  
    property OnIdleCall: TOnIdleCall read FOnIdleCall write FOnIdleCall;
    
    property DebugEnabled: Boolean read FDebugEnabled write FDebugEnabled;
  end;
  TIFPSDebugExec = TPSDebugExec;

implementation

{$if Defined( DELPHI3UP ) or Defined( FPC )}
resourceString
{$ELSE}
const
{$IFEND}

  RPS_ExpectedReturnAddressStackBase = 'Expected return address at stack base';

type
  PPositionData = ^TPositionData;
  TPositionData = packed record
    FileName: tbtstring;
    Position,
    Row,
    Col,
    SourcePosition: Cardinal;
  end;
  PFunctionInfo = ^TFunctionInfo;
  TFunctionInfo = packed record
    Func: TPSProcRec;
    FParamNames: TIfStringList;
    FVariableNames: TIfStringList;
    FPositionTable: TIfList;
  end;

{ TPSCustomDebugExec }

procedure TPSCustomDebugExec.Clear;
begin
  inherited Clear;
  ClearDebug;
end;

procedure TPSCustomDebugExec.ClearDebug;
var
  i, j: Longint;
  p: PFunctionInfo;
  ppd: PPositionData;
begin
  FCurrentDebugProc := nil;
  FLastProc := nil;
  FDebugDataLoaded := False;
  if (FProcNames <> nil) then
    FProcNames.Clear;
  if (FGlobalVarNames <> nil) then
    FGlobalVarNames.Clear;
  FCurrentSourcePos := 0;
  FCurrentRow := 0;
  FCurrentCol := 0;
  FCurrentFile := '';
  if (FDebugDataForProcs = nil) then
    Exit;
  for i := 0 to FDebugDataForProcs.Count -1 do
  begin
    p := FDebugDataForProcs[I];
    if p = nil then
      Continue;
    for j := 0 to p^.FPositionTable.Count -1 do
    begin
      ppd := PPositionData(P^.FPositionTable[J]);
      if (ppd <> nil) then
        Dispose(ppd);
    end;
    p^.FPositionTable.Free;
    p^.FPositionTable := nil;
    p^.FParamNames.Free;
    p^.FParamNames := nil;
    p^.FVariableNames.Free;
    p^.FVariableNames := nil;
    FDebugDataForProcs[I] := nil;
    Dispose(p);
  end;
  FDebugDataForProcs.Clear;
end;

constructor TPSCustomDebugExec.Create;
begin
  inherited Create;
  FCurrentSourcePos := 0;
  FCurrentRow := 0;
  FCurrentCol := 0;
  FCurrentFile := '';
  FDebugDataForProcs := TIfList.Create;
  FLastProc := nil;
  FCurrentDebugProc := nil;
  FProcNames := TIFStringList.Create;
  FGlobalVarNames := TIfStringList.Create;
  FDebugDataLoaded := False;
end;

destructor TPSCustomDebugExec.Destroy;
begin
  Clear;
  FreeAndNil( FDebugDataForProcs );
  FreeAndNil( FProcNames );
  FreeAndNil( FGlobalVarNames );
  inherited;
end;

procedure TPSCustomDebugExec.FindCurrentDebugProc;
var
  lIdx: Longint;
begin
  FLastProc := FCurrProc;
  FCurrentDebugProc := nil;
  for lIdx := 0 to FDebugDataForProcs.Count -1 do
    if PFunctionInfo(FDebugDataForProcs[lIdx])^.Func = FLastProc then
    begin
      FCurrentDebugProc := FDebugDataForProcs[lIdx];
      break;
    end;
end;

function TPSCustomDebugExec.GetCurrentPosition: Cardinal;
begin
  Result := TranslatePosition(GetCurrentProcNo, FCurrentPosition);
end;

function TPSCustomDebugExec.GetCurrentProcNo: Cardinal;
var
  i: Longint;
begin
  for i := 0 to FProcs.Count -1 do
  begin
    if FProcs[i]=  FCurrProc then
    begin
      Result := I;
      Exit;
    end;
  end;
  Result := Cardinal(-1);
end;

function TPSCustomDebugExec.GetCurrentProcParams: TIfStringList;
begin
  { a script routine that native code ran, or the end of a run, can have
    changed the current routine since the record was looked up }
  if FLastProc <> FCurrProc then
    FindCurrentDebugProc;
  if FCurrentDebugProc <> nil then
  begin
    Result := PFunctionInfo(FCurrentDebugProc)^.FParamNames;
  end else Result := nil;
end;

function TPSCustomDebugExec.GetCurrentProcVars: TIfStringList;
begin
  if FLastProc <> FCurrProc then
    FindCurrentDebugProc;
  if FCurrentDebugProc <> nil then
  begin
    Result := PFunctionInfo(FCurrentDebugProc)^.FVariableNames;
  end else Result := nil;
end;

function TPSCustomDebugExec.FindVariable(Name : AnsiString): PIfVariant;
begin
  result := GetGlobalVar( Name );
  if NOT Assigned( result ) then
    result := GetProcParam( Name );
  if NOT Assigned( result ) then
    result := GetProcVar( Name );
end;

function TPSCustomDebugExec.GetGlobalVar(Name : AnsiString): PIfVariant;
var
  i: integer;
begin
  result := nil;
  Name := FastUppercase( Name );
  for i := 0 to FGlobalVarNames.Count-1 do
    begin
    if ( FastUppercase( FGlobalVarNames[ i ] ) = Name ) then
      begin
      result := FGlobalVars[i];
      break;
      end;
    end;
end;

function TPSCustomDebugExec.GetGlobalVar(I: Cardinal): PIfVariant;
begin
  Result := FGlobalVars[I];
end;

function TPSCustomDebugExec.GetProcParam(Name : AnsiString): PIfVariant;
var
  i: integer;
begin
  result := nil;
  Name := FastUppercase( Name );
  for i := 0 to CurrentProcParams.Count-1 do
    begin
    if ( FastUppercase( CurrentProcParams[ i ] ) = Name ) then
      begin
      result := FStack[Cardinal(Longint(FCurrStackBase) - Longint(I) - 1)];
      break;
      end;
    end;
end;

function TPSCustomDebugExec.GetProcParam(I: Cardinal): PIfVariant;
begin
  Result := FStack[Cardinal(Longint(FCurrStackBase) - Longint(I) - 1)];
end;

function TPSCustomDebugExec.GetProcVar(Name : AnsiString): PIfVariant;
var
  i: integer;
begin
  result := nil;
  Name := FastUppercase( Name );
  for i := 0 to CurrentProcVars.Count-1 do
    begin
    if ( FastUppercase( CurrentProcVars[ i ] ) = Name ) then
      begin
      result := FStack[Cardinal(Longint(FCurrStackBase) + Longint(I) + 1)];
      break;
      end;
    end;
end;

function TPSCustomDebugExec.GetProcVar(I: Cardinal): PIfVariant;
begin
  Result := FStack[Cardinal(Longint(FCurrStackBase) + Longint(I) + 1)];
end;

function GetProcDebugInfo(FProcs: TIFList; Proc: TPSProcRec): PFunctionInfo;
var
  i: Longint;
  c: PFunctionInfo;
begin
  if Proc = nil then
  begin
    Result := nil;
    exit;
  end;
  for i := FProcs.Count -1 downto 0 do
  begin
    c := FProcs.Data^[I];
    if c^.Func = Proc then
    begin
      Result := c;
      exit;
    end;
  end;
  new(c);
  c^.Func := Proc;
  c^.FPositionTable := TIfList.Create;
  c^.FVariableNames := TIfStringList.Create;
  c^.FParamNames := TIfStringList.Create;
  FProcs.Add(c);
  REsult := c;
end;

function TPSCustomDebugExec.HasCodeAtRow(Row: Cardinal; const Fn: tbtstring): Boolean;
var
  i, j: Longint;
  fi: PFunctionInfo;
  r: PPositionData;
begin
  Result := False;
  if FDebugDataForProcs = nil then
    Exit;
  for i := 0 to FDebugDataForProcs.Count - 1 do
  begin
    fi := FDebugDataForProcs[i];
    if fi^.FPositionTable = nil then
      Continue;
    for j := 0 to fi^.FPositionTable.Count - 1 do
    begin
      r := PPositionData(fi^.FPositionTable[j]);
      if (r^.Row = Row) and ((Fn = '') or (r^.FileName = Fn)) then
      begin
        Result := True;
        Exit;
      end;
    end;
  end;
end;

function TPSCustomDebugExec.LoadDebugData(const Data: tbtstring): Longint;
var
  CP, I: Longint;
  c: tbtchar;
  CurrProcNo, LastProcNo: Cardinal;
  LastProc: PFunctionInfo;
  NewLoc: PPositionData;
  s: tbtstring;
begin
  Result := 0;
  ClearDebug;
  if FStatus = isNotLoaded then exit;
  FDebugDataLoaded := False;
  try
    CP := 1;
    LastProcNo := Cardinal(-1);
    LastProc := nil;
    while CP <= length(Data) do
    begin
      c := Data[CP];
      inc(cp);
      case c of
        #0:
          begin
            i := cp;
            if i > length(data) then exit;
            while Data[i] <> #0 do
            begin
              if Data[i] = #1 then
              begin
                FProcNames.Add(Copy(Data, cp, i-cp));
                cp := I + 1;
                Inc(Result);
              end;
              inc(I);
              if I > length(data) then exit;
            end;
            cp := i + 1;
          end;
        #1:
          begin
            i := cp;
            if i > length(data) then exit;
            while Data[i] <> #0 do
            begin
              if Data[i] = #1 then
              begin
                FGlobalVarNames.Add(Copy(Data, cp, i-cp));
                cp := I + 1;
                Inc(Result);
              end;
              inc(I);
              if I > length(data) then exit;
            end;
            cp := i + 1;
          end;
        #2:
          begin
            if cp + 4 - 1 > Length(data) then exit;
            CurrProcNo := Cardinal((@Data[cp])^);
            if CurrProcNo = Cardinal(-1) then Exit;
            if CurrProcNo <> LastProcNo then
            begin
              LastProcNo := CurrProcNo;
              LastProc := GetProcDebugInfo(FDebugDataForProcs, FProcs[CurrProcNo]);
              if LastProc = nil then exit;
              Inc(Result);
            end;
            inc(cp, 4);

            i := cp;
            if i > length(data) then exit;
            while Data[i] <> #0 do
            begin
              if Data[i] = #1 then
              begin
                LastProc^.FParamNames.Add(Copy(Data, cp, i-cp));
                cp := I + 1;
                Inc(Result);
              end;
              inc(I);
              if I > length(data) then exit;
            end;
            cp := i + 1;
          end;
        #3:
          begin
            if cp + 4 - 1 > Length(data) then exit;
            CurrProcNo := Cardinal((@Data[cp])^);
            if CurrProcNo = Cardinal(-1) then Exit;
            if CurrProcNo <> LastProcNo then
            begin
              LastProcNo := CurrProcNo;
              LastProc := GetProcDebugInfo(FDebugDataForProcs, FProcs[CurrProcNo]);
              if LastProc = nil then exit;
              Inc(Result);
            end;
            inc(cp, 4);

            i := cp;
            if i > length(data) then exit;
            while Data[i] <> #0 do
            begin
              if Data[i] = #1 then
              begin
                LastProc^.FVariableNames.Add(Copy(Data, cp, i-cp));
                cp := I + 1;
                Inc(Result);
              end;
              inc(I);
              if I > length(data) then exit;
            end;
            cp := i + 1;
          end;
        #4:
          begin
            i := cp;
            if i > length(data) then exit;
            while Data[i] <> #0 do
            begin
              if Data[i] = #1 then
              begin
                s := Copy(Data, cp, i-cp);
                cp := I + 1;
                Break;
              end;
              inc(I);
              if I > length(data) then exit;
            end;
            if Data[i] <> #1 then
            begin
              ClearDebug;
              Result := 0;
              Exit;
            end;
            if cp + 4 - 1 > Length(data) then exit;
            CurrProcNo := Cardinal((@Data[cp])^);
            if CurrProcNo = Cardinal(-1) then Exit;
            if CurrProcNo <> LastProcNo then
            begin
              LastProcNo := CurrProcNo;
              LastProc := GetProcDebugInfo(FDebugDataForProcs, FProcs[CurrProcNo]);
              if LastProc = nil then exit;
              Inc(Result);
            end;
            inc(cp, 4);
            if cp + 16 - 1 > Length(data) then exit;
            new(NewLoc);
            NewLoc^.Position := Cardinal((@Data[Cp])^);
            NewLoc^.FileName := s;
            NewLoc^.SourcePosition := Cardinal((@Data[Cp+4])^);
            NewLoc^.Row := Cardinal((@Data[Cp+8])^);
            NewLoc^.Col := Cardinal((@Data[Cp+12])^);
            inc(cp, 16);
            LastProc^.FPositionTable.Add(NewLoc);
            Inc(Result);
          end;
        else
          begin
            ClearDebug;
            Result := 0;
            Exit;
          end;
      end;
    end;
  finally
    FDebugDataLoaded := Result > 0;
  end;
end;

function TPSCustomDebugExec.TranslatePosition(Proc, Position: Cardinal): Cardinal;
var
  D1, D2: Cardinal;
  s: tbtstring;
begin
  if not TranslatePositionEx(Proc, Position, Result, D1, D2, s) then
    Result := 0;
end;

function TPSCustomDebugExec.TranslatePositionEx(Proc, Position: Cardinal;
  var Pos, Row, Col: Cardinal; var Fn: tbtstring): Boolean;
// Made by Martijn Laan (mlaan@wintax.nl)
var
  i: LongInt;
  fi, fitmp: PFunctionInfo;
  pt: TIfList;
  r: PPositionData;
  lastfn: tbtstring;
  LastPos, LastRow, LastCol: Cardinal;
  pp: TPSProcRec;
begin
  Result := False;
  fi := nil;
  pp := FProcs[Proc];
  if pp = nil then Exit;
  for i := 0 to FDebugDataForProcs.Count -1 do
  begin
    fitmp := FDebugDataForProcs[i];
    if fitmp^.Func = pp then
    begin
      fi := fitmp;
      Break;
    end;
  end;

  if fi <> nil then begin
  LastFn := '';
  LastPos := 0;
  LastRow := 0;
  LastCol := 0;
    pt := fi^.FPositionTable;
    for i := 0 to pt.Count -1 do
    begin
      r := pt[I];
      if r^.Position >= Position then
      begin
        if (r^.Position = Position) or (LastRow = 0) then
        begin
          Pos := r^.SourcePosition;
          Row := r^.Row;
          Col := r^.Col;
          Fn := r^.Filename;
        end
        else
        begin
          Pos := LastPos;
          Row := LastRow;
          Col := LastCol;
          Fn := LastFn;
        end;
        Result := True;
        exit;
      end else
      begin
        LastPos := r^.SourcePosition;
        LastRow := r^.Row;
        LastCol := r^.Col;
        LastFn := r^.FileName;
      end;
    end;
    Pos := LastPos;
    Row := LastRow;
    Col := LastCol;
    Fn := LastFn;
    Result := True;
  end;
end;

function TPSCustomDebugExec.GetCallStack(var Count: Cardinal): tbtString;

  function GetProcIndex(Proc: TPSInternalProcRec): Cardinal;
  var
    I: Longint;
  begin
    for I := 0 to FProcs.Count -1 do
    begin
      if FProcs[I] = Proc then
      begin
        Result := I;
        Exit;
      end;
    end;
    Result := Cardinal(-1);
  end;

  function ParseParams(ParamList: TIfStringList; StackBase: Cardinal): tbtString;
  var
    I: Integer;
  begin
    Result := '';
    if ParamList = nil then Exit;
    for I := 0 to ParamList.Count-1 do
      if (ParamList.Items[I] = 'Result') or (ParamList.Items[I] = '') then
        Continue
      else
        Result:= Result + ParamList.Items[I] + ': ' +
                 PSVariantToString(NewTPSVariantIFC(FStack[Cardinal(Longint(StackBase) - Longint(I) - 1)], False), '') + '; ';
    if Result <> '' then
      SetLength(Result, Length(Result)-2);
  end;

var
  StackBase: Cardinal;
  DebugProc: PFunctionInfo;
  Name: tbtString;
  I: Integer;
  V: PPSVariant;
begin
  { named as the walk below names a caller }
  I := GetProcIndex(FCurrProc);
  if I <= 0 then
  begin
    if Assigned(FCurrProc) then
      Name := FCurrProc.ExportName
    else
      Name := '';
  end else
    Name := ProcNames[I];
  Result := Name + '(' + ParseParams(GetCurrentProcParams, FCurrStackBase) + ')';
  Count := 1;

  StackBase := FCurrStackBase;

  while (StackBase > 0) and (FStack[StackBase] <> nil) do
  begin
    { the run's entry routine has no return address at its stack base }
    V := FStack[StackBase];
    if (V = nil) or (V.FType <> FReturnAddressType) then
      Break;
    DebugProc := nil;

    for I := 0 to FDebugDataForProcs.Count -1 do
      if PFunctionInfo(FDebugDataForProcs[I])^.Func = PPSVariantReturnAddress(FStack[StackBase]).Addr.ProcNo then
      begin
        DebugProc := FDebugDataForProcs[I];
        Break;
      end;

    I := GetProcIndex(PPSVariantReturnAddress(FStack[StackBase]).Addr.ProcNo);
      if (I <= 0) then
      begin
      if Assigned(PPSVariantReturnAddress(FStack[StackBase]).Addr.ProcNo) then
        Name := PPSVariantReturnAddress(FStack[StackBase]).Addr.ProcNo.ExportName
      else
        Exit;
      end
    else
      Name := ProcNames[I];

    StackBase := PPSVariantReturnAddress(FStack[StackBase]).Addr.StackBase;
    if Assigned(DebugProc) then
      Result := Result + #13#10 + Name + '(' + ParseParams(DebugProc.FParamNames, StackBase) + ')'
    else
      Result := Result + #13#10 + Name + '(???)';

    Inc(Count);
  end;
end;

{ the index of the first entry of aTable -- a routine's positions, which the
  compiler writes in code order -- at or after aPosition; Count when none is }
function _FirstPositionFrom(aTable: TIfList; aPosition: Cardinal): Longint;
var
  lLow, lHigh, lMid: Longint;
begin
  lLow := 0;
  lHigh := Longint(aTable.Count);
  while lLow < lHigh do
  begin
    lMid := lLow + (lHigh - lLow) div 2;
    if PPositionData(aTable[lMid])^.Position < aPosition then
      lLow := lMid + 1
    else
      lHigh := lMid;
  end;
  Result := lLow;
end;

{ TPSDebugExec }
procedure TPSDebugExec.ClearDebug;
begin
  inherited;
  FResuming := False;
  FDebugMode := dmRun;
end;

function TPSDebugExec.LoadData(const s: TbtAnsiString): Boolean;
begin
  Result := inherited LoadData(s);
  FResuming := False;
  FDebugMode := dmRun;
end;

procedure TPSDebugExec.RunLine;
var
  i: Longint;
  pt: TIfList;
  r: PPositionData;
begin
  inherited RunLine;
  if NOT DebugEnabled OR NOT FDebugDataLoaded then exit;
  { a line hook that stopped the script: the instruction does not run, nor
    does its source line }
  if FStatus <> isRunning then exit;
  if FCurrProc <> FLastProc then
    FindCurrentDebugProc;
  if FCurrentDebugProc <> nil then
  begin
    pt := PFunctionInfo(FCurrentDebugProc)^.FPositionTable;
    i := _FirstPositionFrom(pt, FCurrentPosition);
    if i < Longint(pt.Count) then
    begin
      r := pt[I];
      if (r^.Position = FCurrentPosition) and not FResuming then
      begin
        FCurrentSourcePos := r^.SourcePosition;
        FCurrentRow := r^.Row;
        FCurrentCol := r^.Col;
        FCurrentFile := r^.FileName;
        SourceChanged;
      end;
    end;
  end else
  begin
    FCurrentSourcePos := 0;
    FCurrentRow := 0;
    FCurrentCol := 0;
    FCurrentFile := '';
  end;
  while FDebugMode = dmPaused do
  begin
    if @FOnIdleCall <> nil then
    begin
      FOnIdleCall(Self);
    end else
    begin
      { no idle call to wait in: the executor's own pause, as Pause takes
        without one }
      FDebugMode := dmRun;
      inherited Pause;
    end;
  end;
  FResuming := FStatus = isPaused;
end;


procedure TPSDebugExec.SourceChanged;

  function StepOverShouldPause: Boolean;
  var
    I: Cardinal;
    V: PPSVariant;
  begin
    if (FCurrProc <> FStepOverProc) or (FCurrStackBase <> FStepOverStackBase) then
    begin
      { We're not inside the function being stepped, so scan the call stack to
        see if we're inside a function called by the function being stepped }
      I := FCurrStackBase;
      while Longint(I) > Longint(FStepOverStackBase) do
      begin
        V := FStack.Items[I];
        if (V = nil) or (V.FType <> FReturnAddressType) then
          raise Exception.Create(RPS_ExpectedReturnAddressStackBase);
        { a return address that names no routine is RunProc's: native code
          called by the routine at that stack base runs this script routine }
        if ((PPSVariantReturnAddress(V).Addr.ProcNo = FStepOverProc) or
            (PPSVariantReturnAddress(V).Addr.ProcNo = nil)) and
           (PPSVariantReturnAddress(V).Addr.StackBase = FStepOverStackBase) then
        begin
          { We are, so don't pause }
          Result := False;
          Exit;
        end;
        I := PPSVariantReturnAddress(V).Addr.StackBase;
      end;
    end;
    Result := True;
  end;

begin
  case FDebugMode of
    dmStepInto: FDebugMode := dmPaused;
    dmStepOver:
      begin
        if StepOverShouldPause then
          FDebugMode := dmPaused;
      end;
    dmStepTo:
      begin
      if FCurrentRow = FStepToLine then
        FDebugMode := dmPaused;
      end;
  end;
  if @FOnSourceLine <> nil then
    FOnSourceLine(Self, FCurrentFile, FCurrentSourcePos, FCurrentRow, FCurrentCol);
end;

procedure TPSDebugExec.Pause;
begin
  { the debugger's wait at the next line needs an idle call to wait in }
  if @FOnIdleCall = nil then
    inherited Pause
  else
    FDebugMode := dmPaused;
end;

procedure TPSDebugExec.Stop;
begin
  FResuming := False;
  FDebugMode := dmRun;
  inherited Stop;
end;

procedure TPSDebugExec.Run;
begin
  FDebugMode := dmRun;
end;

procedure TPSDebugExec.StepInto;
begin
  FDebugMode := dmStepInto;
end;

procedure TPSDebugExec.StepOver;
begin
  FStepOverProc := FCurrProc;
  FStepOverStackBase := FCurrStackBase;
  FDebugMode := dmStepOver;
end;

procedure TPSDebugExec.StepTo( Line : Cardinal );
begin
  FStepToLine := Line;
  FDebugMode := dmStepTo;
end;

constructor TPSDebugExec.Create;
begin
  inherited Create;
  FDebugEnabled := True;
end;

end.
