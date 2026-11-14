{ x86_64 System V: a script procedure called as a Pascal method (GetProcAsMethod).
  From upstream PR #324 (dkounal), on this tree's helpers: the parameters are copied as
  MyAllMethodsHandler64 copies them, a method parameter or result goes through
  MethodParameter and ProcPtrToMethod, and an exception reaches the native caller as there.
  RDI = Self (PScriptMethodInfo), then the hidden result pointer if any, then the
  parameters: integers in RSI RDX RCX R8 R9, floats in XMM0..7, the rest on the stack.
  Extended travels on the stack, 16 bytes on the next eightbyte (Free Pascal 3.2.2, measured;
  the ABI would align it on 16). }
type
  TSysVFrame = packed record
    Int: array[0..5] of IPointer;     //   0: RDI RSI RDX RCX R8 R9
    Xmm: array[0..7] of Double;       //  48: XMM0..7, raw bits
    Stack: Pointer;                   // 112
    ResRax, ResRdx: IPointer;         // 120, 128
    ResXmm0, ResXmm1: Double;         // 136, 144
    ResIsExt: IPointer;               // 152
    ResExt: array[0..1] of IPointer;  // 160
  end;
  PSysVFrame = ^TSysVFrame;

function SysVHiddenResult(t: TPSTypeRec): Boolean;
begin
  case t.BaseType of
    btString, btWideString, btUnicodeString, btAnsiString, btInterface, btArray, btVariant,
    btStaticArray:
      Result := True;
    btRecord: { class MEMORY, or a managed field, as Free Pascal returns it }
      Result := not SysVInRegisters(t) or IsManagedType(t);
    btSet: { Free Pascal returns a set in RAX only when it is a small one, of at most 4 bytes }
      Result := t.RealSize > 4;
  else
    Result := False;
  end;
end;

procedure SysVHandler(F: PSysVFrame);
var
  Self: PScriptMethodInfo;
  Decl, s, e: tbtString;
  I, C, ir, fr: Integer;
  Params: TPSList;
  Res, Tmp: PIFVariant;
  cpt: PIFTypeRec;
  fmod: tbtchar;
  sp: PByte;
  ex: TPSExceptionHandler;
  cl: TSysVClasses;
  buf: array[0..1] of IPointer;
  slot: Pointer;
  lHidden, lCopied: Boolean;
  lWriteBacks: array of Pointer;
  lPosition, lStackBase, lRaised: Cardinal;
  lMethod: TMethod;

  function NextInt: Pointer;
  begin
    if ir < 6 then
    begin
      Result := @F^.Int[ir];
      Inc(ir);
    end
    else
    begin
      Result := sp;
      Inc(sp, 8);
    end;
  end;

  function NextFloat: Pointer;
  begin
    if fr < 8 then
    begin
      Result := @F^.Xmm[fr];
      Inc(fr);
    end
    else
    begin
      Result := sp;
      Inc(sp, 8);
    end;
  end;

  { a record of up to 16 bytes into buf: each eightbyte from the register of its class,
    or the whole from the stack when the registers left do not hold it }
  procedure SmallRecord(t: TPSTypeRec);
  var k, ni, nf, n: Integer;
  begin
    n := (t.RealSize + 7) div 8;
    cl[0] := scNone;
    cl[1] := scNone;
    SysVWalk(t, 0, cl);
    ni := 0;
    nf := 0;
    for k := 0 to n - 1 do
      if cl[k] = scSse then
        Inc(nf)
      else
        Inc(ni);
    buf[0] := 0;
    buf[1] := 0;
    if (ir + ni <= 6) and (fr + nf <= 8) then
    begin
      for k := 0 to n - 1 do
        if cl[k] = scSse then
          buf[k] := IPointer(NextFloat^)
        else
          buf[k] := IPointer(NextInt^);
    end
    else
    begin
      Move(sp^, buf, n * 8);
      Inc(sp, n * 8);
    end;
  end;

begin
  Self := PScriptMethodInfo(F^.Int[0]);
  { a method kept by native code after its script ended }
  if not Assigned(Self^.Se) then
    raise Exception.Create(RPS_EndedScriptMethod);
  { a host routine's declaration holds the modes of its parameters, not their types }
  if TObject(Self^.Se.FProcs[Self^.ProcNo]) is TPSExternalProcRec then
    raise Exception.Create(RPS_HostRoutineAsMethod);
  ir := 1;
  fr := 0;
  sp := F^.Stack;
  Res := nil;
  lHidden := False;
  lCopied := True;
  Decl := TPSInternalProcRec(Self^.Se.FProcs[Self^.ProcNo]).ExportDecl;
  Params := TPSList.Create;
  s := Decl;
  grfw(s);
  while s <> '' do
  begin
    Params.Add(nil);
    grfw(s);
  end;
  C := Params.Count;
  SetLength(lWriteBacks, C);

  s := Decl;
  e := grfw(s);
  if e <> '-1' then
  begin
    cpt := Self^.Se.GetTypeNo(StrToInt(e));
    if SysVHiddenResult(cpt) then
    begin
      lHidden := True;
      Res := CreateHeapVariant(Self^.Se.FindType2(btPointer));
      PPSVariantPointer(Res).DestType := cpt;
      PPSVariantPointer(Res).DataDest := Pointer(NextInt^);
      PSClearPCharSlots(cpt, PPSVariantPointer(Res).DataDest);
      { the ABI hands the hidden pointer back in RAX }
      F^.ResRax := IPointer(PPSVariantPointer(Res).DataDest);
    end
    else
      Res := CreateHeapVariant(cpt);
    Params.Add(Res);
  end;

  { the parameters come in declaration order, the list holds them the other way round }
  for I := C - 1 downto 0 do
  begin
    e := grfw(s);
    fmod := e[1];
    Delete(e, 1, 1);
    cpt := Self^.Se.GetTypeNo(StrToInt(e));
    if cpt.BaseType = btProcPtr then
    begin
      if (fmod = '!') or (fmod = '%') then
        slot := Pointer(NextInt^)
      else
      begin
        { a method by value: Code and Data, two eightbytes of class INTEGER }
        if ir + 2 <= 6 then
        begin
          buf[0] := IPointer(NextInt^);
          buf[1] := IPointer(NextInt^);
        end
        else
        begin
          Move(sp^, buf, 16);
          Inc(sp, 16);
        end;
        slot := @buf;
      end;
      Params[I] := MethodParameter(Self^.Se, fmod, cpt, slot, Params, lWriteBacks, I);
    end
    else if (fmod = '!') or (fmod = '%') or (cpt.BaseType in [btVariant, btStaticArray]) or
       ((cpt.BaseType = btSet) and (cpt.RealSize > 4)) or
       { a const record of class MEMORY comes by reference, a value one as a copy on the stack }
       ((fmod = '#') and (cpt.BaseType = btRecord) and not SysVInRegisters(cpt)) then
      Params[I] := NativeReferenceParameter(Self^.Se, fmod, cpt, Pointer(NextInt^), lCopied)
    else
    begin
      Tmp := CreateHeapVariant(cpt);
      Params[I] := Tmp;
      case cpt.BaseType of
        btSingle, btDouble:
          slot := NextFloat;
        btExtended: { 16 bytes on the next eightbyte: Free Pascal does not align it on 16 }
          begin
            slot := sp;
            Inc(sp, 16);
          end;
        btRecord:
          if not SysVInRegisters(cpt) then
          begin
            { class MEMORY: a copy on the stack }
            slot := sp;
            Inc(sp, (cpt.RealSize + 7) and not 7);
          end
          else
          begin
            SmallRecord(cpt);
            slot := @buf;
          end;
      else
        slot := NextInt;
      end;
      CopyNativeParameter(@PPSVariantData(Tmp)^.Data, slot, cpt, lCopied);
    end;
  end;
  if not lCopied then
    RefuseNativeParameters(Params);

  ex := TPSExceptionHandler.Create;
  ex.FinallyOffset := InvalidVal;
  ex.ExceptOffset := InvalidVal;
  ex.Finally2Offset := InvalidVal;
  ex.EndOfBlock := InvalidVal;
  ex.CurrProc := nil;
  ex.BasePtr := Self^.Se.FCurrStackBase;
  ex.StackSize := Self^.Se.FStack.Count;
  I := Self^.Se.FExceptionStack.Add(ex);
  { where the interpreter stands while the native code runs the script }
  lPosition := Self^.Se.FCurrentPosition;
  lStackBase := Self^.Se.FCurrStackBase;
  lRaised := Self^.Se.FRaisedCount;
  Self^.Se.RunProc(Params, Self^.ProcNo);
  if Self^.Se.FExceptionStack[I] = ex then
  begin
    Self^.Se.FExceptionStack.Remove(ex);
    ex.Free;
  end
  else
  begin
    { the script's exception ended the call at this frame: the interpreter is back where
      the native code called it }
    Self^.Se.FCurrentPosition := lPosition;
    Self^.Se.FCurrStackBase := lStackBase;
  end;

  StoreMethodParameters(Self^.Se, Params, lWriteBacks);
  if Res <> nil then
  begin
    Params.DeleteLast;
    cpt := Res^.FType;
    if not lHidden then
      case cpt.BaseType of
        btSingle:
          PSingle(@F^.ResXmm0)^ := PPSVariantSingle(Res).Data;
        btDouble:
          F^.ResXmm0 := PPSVariantDouble(Res).Data;
        btExtended:
          begin
            Move(PPSVariantExtended(Res).Data, F^.ResExt, SizeOf(tbtextended));
            F^.ResIsExt := 1;
          end;
        btCurrency: { scaled Int64, but returned in ST0 }
          begin
            Move(PPSVariantCurrency(Res).Data, F^.ResExt, 8);
            F^.ResIsExt := 2;
          end;
        btProcPtr: { a method: Code in RAX, Data in RDX }
          if Self^.Se.ExEx = erNoError then
          begin
            lMethod := ProcPtrToMethod(Self^.Se, @PPSVariantData(Res)^.Data);
            F^.ResRax := IPointer(lMethod.Code);
            F^.ResRdx := IPointer(lMethod.Data);
          end;
        btRecord:
          begin
            cl[0] := scNone;
            cl[1] := scNone;
            SysVWalk(cpt, 0, cl);
            buf[0] := 0;
            buf[1] := 0;
            CopyArrayContents(@buf, @PPSVariantData(Res)^.Data, 1, cpt);
            ir := 0;
            fr := 0;
            for I := 0 to (cpt.RealSize + 7) div 8 - 1 do
              if cl[I] = scSse then
              begin
                if fr = 0 then
                  Double(Pointer(@F^.ResXmm0)^) := Double(Pointer(@buf[I])^)
                else
                  Double(Pointer(@F^.ResXmm1)^) := Double(Pointer(@buf[I])^);
                Inc(fr);
              end
              else
              begin
                if ir = 0 then
                  F^.ResRax := buf[I]
                else
                  F^.ResRdx := buf[I];
                Inc(ir);
              end;
          end;
      else
        CopyArrayContents(@F^.ResRax, @PPSVariantData(Res)^.Data, 1, cpt);
      end;
    DestroyHeapVariant(Res);
  end;
  for I := 0 to Params.Count - 1 do
    DestroyHeapVariant(Params[I]);
  Params.Free;
  if Self^.Se.ExEx <> erNoError then
  begin
    { the exception goes to the native code, which may handle it and go on: the executor
      holds it no longer, and counts it again only if the native code lets it come back }
    if Self^.Se.ExObject <> nil then
    begin
      slot := Self^.Se.ExObject;
      Self^.Se.ExObject := nil;
    end
    else
      slot := EPSException.Create(PSErrorToString(Self^.Se.ExceptionCode, Self^.Se.ExceptionString),
        Self^.Se, Self^.Se.ExProc, Self^.Se.ExPos);
    Self^.Se.ExceptionProc(InvalidVal, InvalidVal, erNoError, '', nil);
    Self^.Se.FRaisedCount := lRaised;
    raise TObject(slot);
  end;
end;

procedure MyAllMethodsHandler; assembler; nostackframe;
asm
  push rbp
  mov rbp, rsp
  sub rsp, 176
  mov [rsp+0], rdi
  mov [rsp+8], rsi
  mov [rsp+16], rdx
  mov [rsp+24], rcx
  mov [rsp+32], r8
  mov [rsp+40], r9
  movq [rsp+48], xmm0
  movq [rsp+56], xmm1
  movq [rsp+64], xmm2
  movq [rsp+72], xmm3
  movq [rsp+80], xmm4
  movq [rsp+88], xmm5
  movq [rsp+96], xmm6
  movq [rsp+104], xmm7
  lea rax, [rbp+16]
  mov [rsp+112], rax
  xor eax, eax
  mov [rsp+120], rax
  mov [rsp+128], rax
  mov [rsp+136], rax
  mov [rsp+144], rax
  mov [rsp+152], rax
  mov rdi, rsp
  call SysVHandler
  mov rax, [rsp+120]
  mov rdx, [rsp+128]
  movq xmm0, [rsp+136]
  movq xmm1, [rsp+144]
  mov rcx, [rsp+152]
  cmp rcx, 1
  jne @nofld
  fld tbyte ptr [rsp+160]
@nofld:
  cmp rcx, 2
  jne @nofild
  fild qword ptr [rsp+160]
@nofild:
  leave
  ret
end;
