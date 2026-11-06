program ProbeRec;

{$APPTYPE CONSOLE}

uses
  SysUtils, TypInfo, Rtti, uPSUtils, uPSCompiler;

type
  TFruit = (frApple, frBanana, frCherry);
  TFruits = set of TFruit;
  TIntArr = array of Integer;
  TInner = packed record
    X, Y: Integer;
  end;
  TFull = packed record
    A: AnsiChar;
    N: Integer;
    Buf: array[0..7] of AnsiChar;
    D: Double;
    Fr: TFruit;
    S: string;
    Inner: TInner;
    Arr: TIntArr;
  end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;

  procedure TryS(const n, d: TbtString);
  begin
    try
      if Sender.AddTypeS(n, d) <> nil then
        WriteLn('ok   S: ', n)
      else
        WriteLn('NIL  S: ', n);
    except
      on E: Exception do
        WriteLn('FAIL S: ', n, ' -> ', E.Message);
    end;
  end;

  procedure TryT(const n: TbtString; ti: Pointer);
  begin
    try
      if Sender.AddType(n, PTypeInfo(ti)) <> nil then
        WriteLn('ok   T: ', n)
      else
        WriteLn('NIL  T: ', n);
    except
      on E: Exception do
        WriteLn('FAIL T: ', n, ' -> ', E.Message);
    end;
  end;

begin
  if Name = 'SYSTEM' then
  begin
    TryT('', TypeInfo(TFruits));
    TryT('', TypeInfo(TIntArr));
    TryT('', TypeInfo(TInner));
    TryS('TR1', 'record A: AnsiChar; N: Integer; end;');
    TryS('TR2', 'record Buf: array[0..7] of AnsiChar; end;');
    TryS('TR3', 'record Fr: TFruit; end;');
    TryS('TR4', 'record S: string; end;');
    TryS('TR5', 'record I: TInner; end;');
    TryS('TR6', 'record Arr: TIntArr; end;');
    TryS('TR7', 'record A: AnsiChar; N: Integer; Buf: array[0..7] of AnsiChar; D: Double; Fr: TFruit; S: string; I: TInner; Arr: TIntArr; end;');
    TryT('', TypeInfo(TFull));
    Result := True;
  end
  else
    Result := False;
end;

var
  Comp: TPSPascalCompiler;
  ctx: TRttiContext;
  fld: TRttiField;
begin
  ctx := TRttiContext.Create;
  try
    for fld in ctx.GetType(TypeInfo(TFull)).GetFields do
    begin
      Write('field ', fld.Name, ' ofs=', fld.Offset);
      if fld.FieldType = nil then
        WriteLn(' FieldType=NIL')
      else
        WriteLn(' type=', fld.FieldType.Name, ' kind=', Ord(fld.FieldType.TypeKind),
          ' size=', fld.FieldType.TypeSize, ' class=', fld.FieldType.ClassName);
    end;
  finally
    ctx.Free;
  end;
  Comp := TPSPascalCompiler.Create;
  try
    Comp.OnUses := ScriptOnUses;
    Comp.Compile('begin end.');
  finally
    Comp.Free;
  end;
end.
