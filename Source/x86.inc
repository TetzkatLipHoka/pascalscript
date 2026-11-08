{ implementation of x86         abi }
{ Pure assembler: Delphi 12.3 sometimes generates a bad instruction for the
  Result of a float function that contains an asm block }
function RealFloatCall_Register(p: Pointer;
  _EAX, _EDX, _ECX: Cardinal;
  StackData: Pointer;
  StackDataLen: Longint // stack length are in 4 bytes. (so 1 = 4 bytes)
  ): Extended; Stdcall; // make sure all things are on stack
asm
    mov ecx, stackdatalen
    jecxz @@2
    mov eax, stackdata
    @@1:
    mov edx, [eax]
    push edx
    sub eax, 4
    dec ecx
    or ecx, ecx
    jnz @@1
    @@2:
    mov eax,_EAX
    mov edx,_EDX
    mov ecx,_ECX
    call p
    mov esp, ebp // restore esp even if the callee popped the wrong size
end;

function RealFloatCall_Other(p: Pointer;
  StackData: Pointer;
  StackDataLen: Longint // stack length are in 4 bytes. (so 1 = 4 bytes)
  ): Extended; Stdcall; // make sure all things are on stack
asm
    mov ecx, stackdatalen
    jecxz @@2
    mov eax, stackdata
    @@1:
    mov edx, [eax]
    push edx
    sub eax, 4
    dec ecx
    or ecx, ecx
    jnz @@1
    @@2:
    call p
    mov esp, ebp // restore esp even if the callee popped the wrong size
end;

function RealFloatCall_CDecl(p: Pointer;
  StackData: Pointer;
  StackDataLen: Longint // stack length are in 4 bytes. (so 1 = 4 bytes)
  ): Extended; Stdcall; // make sure all things are on stack
asm
    mov ecx, stackdatalen
    jecxz @@2
    mov eax, stackdata
    @@1:
    mov edx, [eax]
    push edx
    sub eax, 4
    dec ecx
    or ecx, ecx
    jnz @@1
    @@2:
    call p
    mov esp, ebp // pops the parameters
end;

function RealCall_Register(p: Pointer;
  _EAX, _EDX, _ECX: Cardinal;
  StackData: Pointer;
  StackDataLen: Longint; // stack length are in 4 bytes. (so 1 = 4 bytes)
  ResultLength: Longint; ResEDX: Pointer): Longint; Stdcall; // make sure all things are on stack
var
  r: Longint;
begin
  asm
    mov ecx, stackdatalen
    jecxz @@2
    mov eax, stackdata
    @@1:
    mov edx, [eax]
    push edx
    sub eax, 4
    dec ecx
    or ecx, ecx
    jnz @@1
    @@2:
    mov eax,_EAX
    mov edx,_EDX
    mov ecx,_ECX
    call p
    mov ecx, resultlength
    cmp ecx, 0
    je @@5
    cmp ecx, 1
    je @@3
    cmp ecx, 2
    je @@4
    mov r, eax
    jmp @@5
    @@3:
    xor ecx, ecx
    mov cl, al
    mov r, ecx
    jmp @@5
    @@4:
    xor ecx, ecx
    mov cx, ax
    mov r, ecx
    @@5:
    mov ecx, resedx
    jecxz @@6
    mov [ecx], edx
    @@6:
  end;
  Result := r;
end;

function RealCall_Other(p: Pointer;
  StackData: Pointer;
  StackDataLen: Longint; // stack length are in 4 bytes. (so 1 = 4 bytes)
  ResultLength: Longint; ResEDX: Pointer): Longint; Stdcall; // make sure all things are on stack
var
  r: Longint;
begin
  asm
    mov ecx, stackdatalen
    jecxz @@2
    mov eax, stackdata
    @@1:
    mov edx, [eax]
    push edx
    sub eax, 4
    dec ecx
    or ecx, ecx
    jnz @@1
    @@2:
    call p
    mov ecx, resultlength
    cmp ecx, 0
    je @@5
    cmp ecx, 1
    je @@3
    cmp ecx, 2
    je @@4
    mov r, eax
    jmp @@5
    @@3:
    xor ecx, ecx
    mov cl, al
    mov r, ecx
    jmp @@5
    @@4:
    xor ecx, ecx
    mov cx, ax
    mov r, ecx
    @@5:
    mov ecx, resedx
    jecxz @@6
    mov [ecx], edx
    @@6:
  end;
  Result := r;
end;

function RealCall_CDecl(p: Pointer;
  StackData: Pointer;
  StackDataLen: Longint; // stack length are in 4 bytes. (so 1 = 4 bytes)
  ResultLength: Longint; ResEDX: Pointer): Longint; Stdcall; // make sure all things are on stack
var
  r: Longint;
begin
  asm
    mov ecx, stackdatalen
    jecxz @@2
    mov eax, stackdata
    @@1:
    mov edx, [eax]
    push edx
    sub eax, 4
    dec ecx
    or ecx, ecx
    jnz @@1
    @@2:
    call p
    mov ecx, resultlength
    cmp ecx, 0
    je @@5
    cmp ecx, 1
    je @@3
    cmp ecx, 2
    je @@4
    mov r, eax
    jmp @@5
    @@3:
    xor ecx, ecx
    mov cl, al
    mov r, ecx
    jmp @@5
    @@4:
    xor ecx, ecx
    mov cx, ax
    mov r, ecx
    @@5:
    mov ecx, stackdatalen
    jecxz @@8
    @@6:
    pop eax
    dec ecx
    or ecx, ecx
    jnz @@6
    @@8:
    mov ecx, resedx
    jecxz @@7
    mov [ecx], edx
    @@7:
  end;
  Result := r;
end;

const
  EmptyPchar: array[0..1] of char = (#0, #0);

{$IFDEF DELPHI}{$IFDEF MSWINDOWS}{$DEFINE DELPHI_and_MSWINDOWS}{$ENDIF}{$ENDIF}

{$IFDEF DELPHI_and_MSWINDOWS}
{ Delphi Win32 passes a by-value record or static array of 4 bytes containing managed data (such as record S: String
  end) without reference counting the raw copy, like a by-value string parameter, under every convention: the callee
  counts its own copy (measured from Delphi 7 to 13: a counted copy here is never given back) }
{$ENDIF}

function TPSExec.PlatformInnerfuseCall(_Self, Address: Pointer; CallingConv: TPSCallingConvention; Params: TPSList; res: PPSVariantIFC): Boolean;
var
  Stack: ansistring;
  I: Longint;
  RegUsage: Byte;
  CallData: TPSList;
  pp: ^Byte;
{$IFDEF FPC}
  IsConstructor,IsVirtualCons: Boolean;
{$ENDIF}

  EAX, EDX, ECX: Longint;
  BorrowList: TPSPCharBorrowList;

  function rp(p: PPSVariantIFC): PPSVariantIFC;
  begin
    if (p = nil) or (p.aType = nil) then
    begin
      result := nil;
      exit;
    end;
    if p.aType.BaseType = btPointer then
    begin
      p^.aType := Pointer(Pointer(IPointer(p^.dta) + 4)^);
      p^.Dta := Pointer(p^.dta^);
    end;
    Result := p;
  end;

  function ResultUsesResultPointer(res: PPSVariantIFC): Boolean;
  begin
    {$IFDEF DELPHI_and_MSWINDOWS}
    { Delphi Win32 ABI: a record result is returned in AL/AX at sizes 1 and 2,
      and in EAX at size 4 only when the record contains no managed field;
      size 3, every size above 4, and the managed 4-byte record are written
      through a hidden result pointer (see System.Rtti's UseResultPointer).
      The rule does not depend on the calling convention. Static arrays follow
      the same rule: UseResultPointer treats tkArray like tkRecord. }
    if res^.aType.BaseType in [btRecord, btStaticArray] then
      Result := not (res^.aType.RealSize in [1, 2]) and
        ((res^.aType.RealSize <> 4) or IsManagedType(res^.aType))
    else
    {$ENDIF}
    {$IF defined(FPC) and defined(MSWINDOWS)}
    { Free Pascal Win32: a record result is returned in EAX at 1, 2 or 4 bytes,
      and by a cdecl routine in EAX:EDX up to 8 bytes; a larger one, one
      holding a managed field, and a pascal routine's are written through the
      hidden result pointer }
    if res^.aType.BaseType = btRecord then
      Result := IsManagedType(res^.aType) or (CallingConv = cdPascal) or
        ((CallingConv = cdCdecl) and (res^.aType.RealSize > 8)) or
        ((CallingConv <> cdCdecl) and not (res^.aType.RealSize in [1, 2, 4]))
    else
    {$IFEND}
    begin
      {$IFDEF MSWINDOWS}
      Result := res^.aType.RealSize > 4;
      {$ELSE}
      Result := True;
      {$ENDIF}
    end;
  end;

  {$IFDEF FPC}
  { Free Pascal's RTL and fcl-db keep an enumeration or a set of up to 32 members in 4 bytes (their
    units are compiled in objfpc mode), where the script holds it in 1 to 3: a native routine writing
    such a var parameter would overrun the script's value.  It gets a zero-extended copy instead,
    whose script-sized part is written back after the call }
  type
    TNarrowedVar = record
      AType  : Byte; { 1; must be first, matching uPSRuntime's TOpenArray }
      Size   : Longint;
      Target : Pointer;
      Data   : array[0..31] of Byte;
    end;
    PNarrowedVar = ^TNarrowedVar;
    { a method pointer passed by reference: a copy per parameter, alive until the call returns }
    TMethodCallData = record
      AType : Byte; { 255; must be first, matching uPSRuntime's TOpenArray }
      Data  : TMethod;
    end;
    PMethodCallData = ^TMethodCallData;

  function NarrowedVar(aTarget: Pointer; aSize: Longint): Pointer;
  var
    lRec: PNarrowedVar;
    lIdx: Longint;
  begin
    { the same script value passed twice by reference shares one copy, as it shares one address on Delphi }
    if CallData <> nil then
      for lIdx := 0 to CallData.Count - 1 do
      begin
        lRec := CallData[lIdx];
        if (lRec^.AType = 1) and (lRec^.Target = aTarget) then
        begin
          Result := @lRec^.Data;
          Exit;
        end;
      end;
    New(lRec);
    FillChar(lRec^, SizeOf(lRec^), 0);
    lRec^.AType := 1;
    lRec^.Size := aSize;
    lRec^.Target := aTarget;
    Move(aTarget^, lRec^.Data, aSize);
    if CallData = nil then
      CallData := TPSList.Create;
    CallData.Add(lRec);
    Result := @lRec^.Data;
  end;
  {$ENDIF}

  function GetPtr(fVar: PPSVariantIFC): Boolean;
  var
    varPtr: Pointer;
    UseReg: Boolean;
    tempstr: TbtAnsiString; // raw byte buffer: MUST stay Ansi (see Stack)
    p: Pointer;
    DataSize: Cardinal;
  begin
    Result := False;
    if FVar = nil then
      Exit;
    if fVar.VarParam then
    begin
      case fvar.aType.BaseType of
        btArray:
          begin
            if Copy(fvar.aType.ExportName, 1, 10) = '!OPENARRAY' then
            begin
              PSBorrowOpenArray(fvar, BorrowList);
              p := CreateOpenArray(True, Self, FVar, CallData);
              if p = nil then
                Exit;
              // [#velter#]: https://github.com/remobjects/pascalscript/pull/107
              //                 https://github.com/velter/pascalscript/commit/406ae70bd5ce46aa36c1c3e00911e761ce1e5660
              //                 https://github.com/remobjects/pascalscript/pull/107/files#diff-1
              if CallData = nil then
                CallData := TPSList.Create();
              CallData.Add(p);
              {$IFDEF FPC}
              if (RegUsage >= 3) and (CallingConv = cdCdecl) then
              begin
                { Free Pascal has a cdecl routine take an array of const only as an
                  external one, whose values go one by one as C varargs: refused }
                if TPSTypeRec_Array(fvar.aType).ArrayType.BaseType = btPointer then
                  Exit;
                { Free Pascal passes a cdecl open array as its data alone, with no high bound }
                Stack := StringOfChar(AnsiChar(#0),4) + Stack;
                Pointer((@Stack[1])^) := POpenArray(p)^.Data;
                Result := True;
                Exit;
              end;
              {$ENDIF}
              if (RegUsage >= 3) and (CallingConv in [cdCdecl, cdStdCall, cdSafeCall]) then
              begin
                { pushed from right to left: the data pointer sits below the high bound }
                Stack := StringOfChar(AnsiChar(#0),8) + Stack;
                Pointer((@Stack[1])^) := POpenArray(p)^.Data;
                Longint((@Stack[5])^) := POpenArray(p)^.ItemCount -1;
                Result := True;
                Exit;
              end;
              case RegUsage of
                0: begin EAX := Longint(POpenArray(p)^.Data); Inc(RegUsage); end;
                1: begin EDX := Longint(POpenArray(p)^.Data); Inc(RegUsage); end;
                2: begin ECX := Longint(POpenArray(p)^.Data); Inc(RegUsage); end;
                else begin
                  Stack := StringOfChar(AnsiChar(#0),4) + Stack;
                  Pointer((@Stack[1])^) := POpenArray(p)^.Data;
                end;
              end;
              case RegUsage of
                0: begin EAX := Longint(POpenArray(p)^.ItemCount -1); Inc(RegUsage); end;
                1: begin EDX := Longint(POpenArray(p)^.ItemCount -1); Inc(RegUsage); end;
                2: begin ECX := Longint(POpenArray(p)^.ItemCount -1); Inc(RegUsage); end;
                else begin
                  Stack := StringOfChar(AnsiChar(#0),4) + Stack;
                  Longint((@Stack[1])^) := POpenArray(p)^.ItemCount -1;
                end;
              end;
              Result := True;
              Exit;
            end else begin
            {$IFDEF PS_DYNARRAY}
              varptr := fvar.Dta;
            {$ELSE}
              Exit;
            {$ENDIF}
            end;
          end; // btArray
        btProcPtr: varptr := PSBorrowMethod(Self, fvar.Dta, BorrowList);
        btVariant,
        btSet,
        btStaticArray,
        btRecord,
        btInterface,
        btClass,
        {$IFNDEF PS_NOWIDESTRING} btUnicodeString, btWideString, btWideChar, btPWideChar,{$ENDIF}
        btAnsiString, btAnsiChar, btPAnsiChar,
        btU8, btS8, btU16, btS16, btU32, btS32, btSingle, btDouble, btExtended, btString, btPChar, btChar,
        btCurrency
        {$IFNDEF PS_NOINT64}, bts64{$ENDIF}
        {$IFNDEF PS_NOUINT64}, btu64{$ENDIF}:
          begin
            // the callee may overwrite P-Char slots (directly or inside
            // records/static arrays); borrow their ownership around the call
            PSBorrowPCharOwnership(fvar.aType, fvar.Dta, BorrowList);
            Varptr := fvar.Dta;
          end;
      else begin
          exit; //invalid type
        end;
      end; {case}
      {$IFDEF FPC}
      if fvar.aType.BaseType in [btU8, btS8, btU16, btS16] then
        VarPtr := NarrowedVar(VarPtr, fvar.aType.RealSize)
      else if (fvar.aType.BaseType = btSet) and (TPSTypeRec_Set(fvar.aType).aByteSize < 32) then
        VarPtr := NarrowedVar(VarPtr, TPSTypeRec_Set(fvar.aType).aByteSize);
      {$ENDIF}
      case RegUsage of
        0: begin EAX := Longint(VarPtr); Inc(RegUsage); end;
        1: begin EDX := Longint(VarPtr); Inc(RegUsage); end;
        2: begin ECX := Longint(VarPtr); Inc(RegUsage); end;
        else begin
          Stack := StringOfChar(AnsiChar(#0),4) + Stack;
          Pointer((@Stack[1])^) := VarPtr;
        end;
      end;
    end else begin
      UseReg := True;
      case fVar^.aType.BaseType of
        btSet, btRecord:
          begin
            if fVar^.aType.BaseType = btSet then
              DataSize := TPSTypeRec_Set(fvar.aType).aByteSize
            else
              DataSize := fvar^.aType.RealSize;
            {$IFDEF DELPHI_and_MSWINDOWS}
            { Delphi Win32 ABI: under the register and pascal conventions a
              record is passed by value at sizes 1, 2, and 4 (in a register
              when one is free), by value on the stack at size 3, and by
              reference at 5 and up. Under stdcall/cdecl/safecall a record is
              passed by value on the stack at every size, rounded up to whole
              4-byte slots; except that when it contains managed data the
              caller must reference count the pushed copy. For a managed record
              above 4 bytes it is not implemented, so a pointer is passed
              instead and the native side must declare the parameter as const
              to match (a const record of 5 bytes and up is passed by
              reference). A set is by value at its native size of 1, 2, or 4
              bytes (a 3-byte ROPS set is a native 4-byte set, copied with
              zero extension) and by reference at 5 and up, under all
              conventions. For static arrays see the btVariant/btStaticArray
              branch below }
            if (fVar^.aType.BaseType = btRecord) and (DataSize > 4) and
               (CallingConv in [cdCdecl, cdStdCall, cdSafeCall]) and
               not IsManagedType(fVar^.aType) and
               { a const one goes by reference (bytecode build 24 says which) }
               not fVar^.ConstParam then
            begin
              UseReg := False;
              tempstr := StringOfChar(AnsiChar(#0), ((DataSize + 3) div 4) * 4);
              Move(fvar.dta^, tempstr[1], DataSize);
            end else
            {$ENDIF}
            begin
              tempstr := StringOfChar(AnsiChar(#0),4);
              case DataSize of
                1: Byte((@tempstr[1])^) := byte(fvar.dta^);
                2: word((@tempstr[1])^) := word(fvar.dta^);
                {$IFDEF DELPHI_and_MSWINDOWS}
                3: begin
                    Move(fvar.dta^, tempstr[1], 3);
                    if fVar^.aType.BaseType = btRecord then
                      UseReg := False;
                  end;
                4: begin
                    cardinal((@tempstr[1])^) := cardinal(fvar.dta^);
                  end;
                {$ELSE}
                {$IFDEF FPC}
                3: Move(fvar.dta^, tempstr[1], 3);
                4: cardinal((@tempstr[1])^) := cardinal(fvar.dta^);
                {$ELSE}
                3, 4: cardinal((@tempstr[1])^) := cardinal(fvar.dta^);
                {$ENDIF}
                {$ENDIF}
                else
                  pointer((@tempstr[1])^) := fvar.dta;
              end;
            end;
            {$IFDEF FPC}
            { Free Pascal Win32: a record of 1-4 bytes is passed by value on the
              stack, never in a register, and under cdecl and stdcall a larger one
              is passed by value on the stack too, rounded up to whole 4-byte slots }
            if fVar^.aType.BaseType = btRecord then
              if DataSize <= 4 then
                UseReg := False
              { a const one goes by reference under stdcall, by value under
                cdecl, a managed one too: the routine reads it there as it is }
              else if ((CallingConv = cdCdecl) and (not IsManagedType(fVar^.aType) or fVar^.ConstParam)) or
                ((CallingConv = cdStdCall) and not IsManagedType(fVar^.aType) and not fVar^.ConstParam) then
              begin
                UseReg := False;
                tempstr := StringOfChar(AnsiChar(#0), ((DataSize + 3) div 4) * 4);
                Move(fvar.dta^, tempstr[1], DataSize);
              end;
            { and so is a set larger than 4 bytes under cdecl, which every other
              convention passes by reference }
            if (fVar^.aType.BaseType = btSet) and (DataSize > 4) and (CallingConv = cdCdecl) then
            begin
              UseReg := False;
              tempstr := StringOfChar(AnsiChar(#0), ((DataSize + 3) div 4) * 4);
              Move(fvar.dta^, tempstr[1], DataSize);
            end;
            {$ENDIF}
          end;
        btArray:
          begin
            if Copy(fvar^.aType.ExportName, 1, 10) = '!OPENARRAY' then
            begin
              p := CreateOpenArray(False, SElf, FVar, CallData);
              if p =nil then
                exit;
              if CallData = nil then
                CallData := TPSList.Create();
              CallData.Add(p);
              {$IFDEF FPC}
              if (RegUsage >= 3) and (CallingConv = cdCdecl) then
              begin
                { Free Pascal has a cdecl routine take an array of const only as an
                  external one, whose values go one by one as C varargs: refused }
                if TPSTypeRec_Array(fvar.aType).ArrayType.BaseType = btPointer then
                  Exit;
                { Free Pascal passes a cdecl open array as its data alone, with no high bound }
                Stack := StringOfChar(AnsiChar(#0),4) + Stack;
                Pointer((@Stack[1])^) := POpenArray(p)^.Data;
                Result := True;
                Exit;
              end;
              {$ENDIF}
              if (RegUsage >= 3) and (CallingConv in [cdCdecl, cdStdCall, cdSafeCall]) then
              begin
                { pushed from right to left: the data pointer sits below the high bound }
                Stack := StringOfChar(AnsiChar(#0),8) + Stack;
                Pointer((@Stack[1])^) := POpenArray(p)^.Data;
                Longint((@Stack[5])^) := POpenArray(p)^.ItemCount -1;
                Result := True;
                Exit;
              end;
              case RegUsage of
                0: begin EAX := Longint(POpenArray(p)^.Data); Inc(RegUsage); end;
                1: begin EDX := Longint(POpenArray(p)^.Data); Inc(RegUsage); end;
                2: begin ECX := Longint(POpenArray(p)^.Data); Inc(RegUsage); end;
                else begin
                  Stack := StringOfChar(AnsiChar(#0),4) + Stack;
                  Pointer((@Stack[1])^) := POpenArray(p)^.Data;
                end;
              end;
              case RegUsage of
                0: begin EAX := Longint(POpenArray(p)^.ItemCount -1); Inc(RegUsage); end;
                1: begin EDX := Longint(POpenArray(p)^.ItemCount -1); Inc(RegUsage); end;
                2: begin ECX := Longint(POpenArray(p)^.ItemCount -1); Inc(RegUsage); end;
                else begin
                  Stack := StringOfChar(AnsiChar(#0),4) + Stack;
                  Longint((@Stack[1])^) := POpenArray(p)^.ItemCount -1;
                end;
              end;
              Result := True;
              exit;
            end else begin
            {$IFDEF PS_DYNARRAY}
              TempStr := StringOfChar(AnsiChar(#0),4);
              Pointer((@TempStr[1])^) := Pointer(fvar.Dta^);
            {$IFDEF PS_ARRAY_ON_STACK}
              UseReg := false;
            {$ENDIF}
            {$ELSE !PS_DYNARRAY}
              Exit;
            {$ENDIF !PS_DYNARRAY}
            end;
          end;
        btVariant, btStaticArray:
          begin
            {$IFDEF DELPHI_and_MSWINDOWS}
            { Delphi Win32 ABI: a static array of 1-4 bytes is passed by value
              like a record of that size (1, 2, and 4 in a register when one is
              free, 3 always by value on the stack; see the btSet/btRecord
              branch above), and by reference at 5 and up, under all
              conventions }
            if (fVar^.aType.BaseType = btStaticArray) and
               (fvar^.aType.RealSize <= 4) then
            begin
              DataSize := fvar^.aType.RealSize;
              tempstr := StringOfChar(AnsiChar(#0),4);
              Move(fvar.dta^, tempstr[1], DataSize);
              if DataSize = 3 then
                UseReg := False;
            end else
            { a Variant by value goes whole on the stack under cdecl, stdcall
              and safecall, as it is: the routine copies it itself and clears
              its copy (measured on Delphi 7, 2009, 13.2); a const one, and
              one under register, by reference }
            if (fVar^.aType.BaseType = btVariant) and not fVar^.ConstParam and
               (CallingConv in [cdCdecl, cdStdCall, cdSafeCall]) then
            begin
              tempstr := StringOfChar(AnsiChar(#0), SizeOf(Variant));
              Move(fvar.dta^, tempstr[1], SizeOf(Variant));
              UseReg := False;
            end else
            {$ENDIF}
            {$IFDEF FPC}
            { Free Pascal Win32: a static array of 1-4 bytes is passed by value
              on the stack, never in a register, under every convention but
              cdecl, which passes every static array by reference }
            if (fVar^.aType.BaseType = btStaticArray) and
               (fvar^.aType.RealSize <= 4) and (CallingConv <> cdCdecl) then
            begin
              tempstr := StringOfChar(AnsiChar(#0),4);
              Move(fvar.dta^, tempstr[1], fvar^.aType.RealSize);
              UseReg := False;
            end else
            { Free Pascal Win32 pushes a Variant whole under cdecl and pascal,
              a value one under stdcall and safecall too, and takes a const one
              by reference there and under register; the routine copies a value
              one itself (measured on 3.2.2) }
            if (fVar^.aType.BaseType = btVariant) and ((CallingConv in [cdCdecl, cdPascal]) or
               ((CallingConv in [cdStdCall, cdSafeCall]) and not fVar^.ConstParam)) then
            begin
              tempstr := StringOfChar(AnsiChar(#0), SizeOf(Variant));
              Move(fvar.dta^, tempstr[1], SizeOf(Variant));
              UseReg := False;
            end else
            {$ENDIF}
            begin
              TempStr := StringOfChar(AnsiChar(#0),4);
              Pointer((@TempStr[1])^) := Pointer(fvar.Dta);
            end;
          end;
        btDouble: {8 bytes} begin
            TempStr := StringOfChar(AnsiChar(#0),8);
            UseReg := False;
            double((@TempStr[1])^) := double(fvar.dta^);
          end;
        btCurrency: {8 bytes} begin
            TempStr := StringOfChar(AnsiChar(#0),8);
            UseReg := False;
            currency((@TempStr[1])^) := currency(fvar.dta^);
          end;
        btSingle: {4 bytes} begin
            TempStr := StringOfChar(AnsiChar(#0),4);;
            UseReg := False;
            Single((@TempStr[1])^) := single(fvar.dta^);
          end;

        btExtended: {10 bytes} begin
            UseReg := False;
            TempStr:= StringOfChar(AnsiChar(#0),12);
            Extended((@TempStr[1])^) := extended(fvar.dta^);
          end;
        btChar: begin
            TempStr := StringOfChar(AnsiChar(#0),4);
            {$if SizeOf(TbtChar) = 2}
            Word((@TempStr[1])^) := Word(fVar^.dta^);
            {$else}
            Byte((@TempStr[1])^) := Byte(fVar^.dta^);
            {$ifend}
          end;
        btU8,
        btS8: begin
            TempStr := StringOfChar(AnsiChar(#0),4);
            Byte((@TempStr[1])^) := Byte(fVar^.dta^);
          end;

        {$IFNDEF PS_NOWIDESTRING}btWideChar, {$ENDIF}
        btu16, btS16: begin
            TempStr := StringOfChar(AnsiChar(#0),4);
            Word((@TempStr[1])^) := word(fVar^.dta^);
          end;
        btu32, bts32: begin
            TempStr := StringOfChar(AnsiChar(#0),4);
            Longint((@TempStr[1])^) := Longint(fVar^.dta^);
          end;
        btPchar:
          begin
            TempStr := StringOfChar(AnsiChar(#0),4);
            if pointer(fvar^.dta^) = nil then
              Pointer((@TempStr[1])^) := @EmptyPchar
            else
              Pointer((@TempStr[1])^) := pointer(fvar^.dta^);
          end;
        btPAnsiChar:
          begin
            TempStr := StringOfChar(AnsiChar(#0),4);
            if pointer(fvar^.dta^) = nil then
              Pointer((@TempStr[1])^) := @EmptyPchar
            else
              Pointer((@TempStr[1])^) := pointer(fvar^.dta^);
          end;
        btAnsiChar:
          begin
            TempStr := StringOfChar(AnsiChar(#0),4);
            Byte((@TempStr[1])^) := Byte(fVar^.dta^);
          end;
        {$IFNDEF PS_NOWIDESTRING}
        btPWideChar:
          begin
          TempStr := StringOfChar(AnsiChar(#0),4);
          if Pointer(fvar^.Dta^) = nil then
            Pointer((@TempStr[1])^) := @EmptyPChar
          else
            Pointer((@TempStr[1])^) := Pointer(fvar^.Dta^);
          end;
        {$ENDIF !PS_NOWIDESTRING}
        btclass, btinterface, btString, btAnsiString:
          begin
            TempStr := StringOfChar(AnsiChar(#0),4);
            Pointer((@TempStr[1])^) := pointer(fvar^.dta^);
          end;
        {$IFNDEF PS_NOWIDESTRING}
        btWideString: begin
            TempStr := StringOfChar(AnsiChar(#0),4);
            Pointer((@TempStr[1])^) := pointer(fvar^.dta^);
          end;
        btUnicodeString: begin
            TempStr := StringOfChar(AnsiChar(#0),4);
            Pointer((@TempStr[1])^) := pointer(fvar^.dta^);
          end;
        {$ENDIF !PS_NOWIDESTRING}

        btProcPtr:
          begin
          {$IFDEF FPC}
            { Free Pascal Win32 passes a method pointer by value under cdecl and by
              reference under the other conventions, each one in a copy of its own }
            if CallingConv = cdCdecl then
            begin
              TempStr := StringOfChar(AnsiChar(#0),8);
              TMethod((@TempStr[1])^) := ProcPtrToMethod(Self, FVar.Dta);
              UseReg := False;
            end else
            begin
              p := New(PMethodCallData);
              PMethodCallData(p)^.AType := 255;
              if CallData = nil then
                CallData := TPSList.Create();
              CallData.Add(p);
              PMethodCallData(p)^.Data := ProcPtrToMethod(Self, FVar.Dta);
              TempStr := StringOfChar(AnsiChar(#0),4);
              Pointer((@TempStr[1])^) := @PMethodCallData(p)^.Data;
            end;
          {$ELSE !FPC}
            TempStr := StringOfChar(AnsiChar(#0),8);
            TMethod((@TempStr[1])^) := ProcPtrToMethod(Self, FVar.Dta);
            UseReg := false;
          {$ENDIF !FPC}
          end;

        {$IFNDEF PS_NOINT64}
        bts64: begin
            TempStr:= StringOfChar(AnsiChar(#0),8);
            Int64((@TempStr[1])^) := int64(fvar^.dta^);
            UseReg := False;
        end;{$ENDIF}
        {$IFNDEF PS_NOUINT64}
        btu64: begin
            TempStr:= StringOfChar(AnsiChar(#0),8);
            {$IFNDEF FPC}
            {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
              {$IFOPT R+}
                {$DEFINE RANGECHECK_REENABLE}
                {$RANGECHECKS OFF} // {$R-}
              {$ENDIF}
            {$IFEND CompilerVersion <= 20} 
            {$ENDIF ~FPC}
            UInt64((@TempStr[1])^) := tbtu64(fvar^.dta^);
            {$IFNDEF FPC}
            {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
              {$IFDEF RANGECHECK_REENABLE}
                {$RANGECHECKS ON} // {$R+}
                {$UNDEF RANGECHECK_REENABLE}
              {$ENDIF}
            {$IFEND CompilerVersion <= 20} 
            {$ENDIF ~FPC}            
            UseReg := False;
        end;{$ENDIF}
      end; {case}
      if UseReg then
      begin
        case RegUsage of
          0: begin EAX := Longint((@Tempstr[1])^); Inc(RegUsage); end;
          1: begin EDX := Longint((@Tempstr[1])^); Inc(RegUsage); end;
          2: begin ECX := Longint((@Tempstr[1])^); Inc(RegUsage); end;
          else begin
          {$IFDEF FPC_OLD_FIX}
            if CallingConv = cdRegister then
            Stack := Stack + TempStr
          else
          {$ENDIF}
            Stack := TempStr + Stack;
          end;
        end;
      end else begin
        {$IFDEF FPC_OLD_FIX}
            if CallingConv = cdRegister then
            Stack := Stack + TempStr
          else
        {$ENDIF}
          Stack := TempStr + Stack;
      end;
    end;
    Result := True;
  end;
{$IFDEF FPC}
  { Free Pascal passes a cdecl or stdcall method Self ahead of its hidden result pointer, where Delphi
    passes the result pointer first: called right after GetPtr(res) has put that pointer in front of
    Self, this exchanges the two }
  procedure SelfAheadOfResult;
  var
    lSelf: Pointer;
  begin
    if Assigned(_Self) then
    begin
      lSelf := Pointer((@Stack[5])^);
      Pointer((@Stack[5])^) := Pointer((@Stack[1])^);
      Pointer((@Stack[1])^) := lSelf;
    end;
  end;
{$ENDIF}
begin
  {$IFDEF FPC}
  if (Integer(CallingConv) and 128) <> 0 then begin
    IsVirtualCons := true;
    CAllingConv := TPSCallingConvention(Integer(CallingConv) and not 128);
  end else
    IsVirtualCons:= false;
  if (Integer(CallingConv) and 64) <> 0 then begin
    IsConstructor := true;
    CAllingConv := TPSCallingConvention(Integer(CallingConv) and not 64);
  end else
    IsConstructor := false;
  {$ENDIF FPC}
  PlatformInnerfuseCall := False;
  if Address = nil then
    exit; // need address
  Stack := '';
//  CallData := TPSList.Create;
  CallData := nil;
  res := rp(res);
  if res <> nil then
    res.VarParam := true;
  try
    { a record or static array result: native code writes its P-Chars as plain pointers }
    if assigned(res) and (res^.aType.BaseType in [btRecord, btStaticArray]) then
      PSBorrowPCharOwnership(res^.aType, res^.Dta, BorrowList);
    case CallingConv of
      cdRegister: begin
          EAX := 0;
          EDX := 0;
          ECX := 0;
          RegUsage := 0;

          {$IFDEF FPC} // FIX FOR FPC constructor calls
          if IsConstructor then begin
            if not GetPtr(rp(Params[0])) then exit; // this goes first
            RegUsage := 2;
            EDX := Longint(_Self);
            DisposePPSVariantIFC(Params[0]);
            Params.Delete(0);
          end else
          {$ENDIF FPC}
          if assigned(_Self) then begin
            RegUsage := 1;
            EAX := Longint(_Self);
          end;

          for I := 0 to Params.Count - 1 do
          begin
            if not GetPtr(rp(Params[I])) then Exit;
          end;

          if assigned(res) then begin
            case res^.aType.BaseType of
              {$IFNDEF PS_NOWIDESTRING}btWideString, btUnicodeString,{$ENDIF}
              {$IFNDEF PS_FPCSTRINGWORKAROUND}btstring,{$ENDIF}
              btAnsiString,
              btArray,
              btInterface, btVariant{$IFNDEF DELPHI_and_MSWINDOWS}, btStaticArray{$ENDIF}{$IFNDEF FPC}, btProcPtr{$ENDIF}: GetPtr(res);
              btRecord{$IFDEF DELPHI_and_MSWINDOWS}, btStaticArray{$ENDIF}:
                begin
                  if ResultUsesResultPointer(res) then GetPtr(res);
                end;
              btSet: begin
                if TPSTypeRec_Set(res.aType).aByteSize >4 then
                  GetPtr(res);
              end;
            end;
            {$IFDEF DARWIN}
            if (length(Stack) mod 16) <> 0 then begin
              Stack := Stack + StringOfChar(ansichar(#32), 16 - (Length(Stack) mod 16)) ;
            end;
            {$ENDIF}       
            case res^.aType.BaseType of
              btSet:
                begin
                  case TPSTypeRec_Set(res.aType).aByteSize  of
                    1: byte(res.Dta^) := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
                    2: word(res.Dta^) := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
                    3: begin
                        EAX := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                        Move(EAX, res.Dta^, 3);
                      end;
                    4: Longint(res.Dta^) := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                    else RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil)
                  end;
                end;
              btSingle:      tbtsingle(res.Dta^) := RealFloatCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4);
              btDouble:      tbtdouble(res.Dta^) := RealFloatCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4);
              btExtended:    tbtextended(res.Dta^) := RealFloatCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4);
              {$IF SizeOf(TbtChar) = 1}btchar, {$IFEND}btU8, btS8, btAnsiChar:    tbtu8(res.dta^) := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
              {$IF SizeOf(TbtChar) = 2}btChar, {$IFEND}{$IFNDEF PS_NOWIDESTRING}btWideChar, {$ENDIF}
              btu16, bts16:  tbtu16(res.dta^) := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
              btClass : begin
              {$IF DEFINED (fpc) and (fpc_version < 3)}
                if IsConstructor or IsVirtualCons then
                  tbtu32(res.dta^) := RealCall_Register(Address, EDX, EAX, ECX,
                  @Stack[Length(Stack) - 3], Length(Stack) div 4, 4, nil)
                else
             {$IFEND}
                  tbtu32(res.dta^) := RealCall_Register(Address, EAX, EDX, ECX,
                  @Stack[Length(Stack) - 3], Length(Stack) div 4, 4, nil);
              end;

              btu32,bts32:   tbtu32(res.dta^) := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
              btPChar:       tbtstring(res.dta^) := tbtstring(TbtPChar(RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
              btPAnsiChar:   TbtAnsiString(res.dta^) := TbtAnsiString(PAnsiChar(RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
            {$IFNDEF PS_NOWIDESTRING}
            btPWideChar: tbtunicodestring(res.Dta^) := tbtunicodestring(PWideChar(RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
            {$ENDIF !PS_NOWIDESTRING}
              {$IFNDEF PS_NOINT64}bts64:
                begin
                  EAX := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, @EDX);
                  tbts64(res.dta^) := Int64(Cardinal(EDX)) shl 32 or Cardinal(EAX);
                end;
              {$ENDIF}
              {$IFNDEF PS_NOUINT64}btu64:
                begin
                  {$IFNDEF FPC}
                  {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
                    {$IFOPT R+}
                      {$DEFINE RANGECHECK_REENABLE}
                      {$RANGECHECKS OFF} // {$R-}
                    {$ENDIF}
                  {$IFEND CompilerVersion <= 20} 
                  {$ENDIF ~FPC}
                  EAX := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, @EDX);
                  tbtu64(res.dta^) := UInt64(Cardinal(EDX)) shl 32 or Cardinal(EAX);
                  {$IFNDEF FPC}
                  {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
                    {$IFDEF RANGECHECK_REENABLE}
                      {$RANGECHECKS ON} // {$R+}
                      {$UNDEF RANGECHECK_REENABLE}
                    {$ENDIF}
                  {$IFEND CompilerVersion <= 20}     
                  {$ENDIF ~FPC}
                end;
              {$ENDIF}
              btCurrency:    tbtCurrency(res.Dta^) := RealFloatCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4) / 10000;
              btInterface,
              btVariant,
              {$IFNDEF PS_NOWIDESTRING}btWidestring,btUnicodestring,{$ENDIF}
              btArray,
              {$IFNDEF PS_FPCSTRINGWORKAROUND}btstring,{$ENDIF}
              btAnsiString{$IFNDEF DELPHI_and_MSWINDOWS}, btStaticArray{$ENDIF}{$IFNDEF FPC}, btProcPtr{$ENDIF}: RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
              btRecord{$IFDEF DELPHI_and_MSWINDOWS}, btStaticArray{$ENDIF}:
                begin
                  if not ResultUsesResultPointer(res) then
                    case res.aType.RealSize of
                      1: PByte(res.Dta)^ := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
                      2: PWord(res.Dta)^ := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
                    else
                      PCardinal(res.Dta)^ := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                    end
                  else
                    RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
                end;
              {$IFDEF PS_FPCSTRINGWORKAROUND}
              btstring: begin
                 eax := RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                 Longint(res.dta^) := eax;
              end;
              {$ENDIF PS_FPCSTRINGWORKAROUND}
            else
              exit;
            end; // case res^.aType.BaseType
          end else begin
            {$IFDEF DARWIN}
            if (length(Stack) mod 16) <> 0 then begin
              Stack := Stack + StringOfChar(ansichar(#32), 16 - (Length(Stack) mod 16)) ;
            end;
            {$ENDIF}       
            RealCall_Register(Address, EAX, EDX, ECX, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
    end;
          Result := True;
        end; // cdRegister
      cdPascal: begin
          RegUsage := 3;
          for I :=  0 to Params.Count - 1 do begin
            if not GetPtr(Params[i]) then Exit;
          end;
          if assigned(res) then begin
            case res^.aType.BaseType of
              {$IFNDEF PS_NOWIDESTRING}btWideString, btUnicodeString, {$ENDIF}{$IFNDEF FPC}btProcPtr, {$ENDIF}btInterface, btArray, btString, btAnsiString, btVariant{$IFDEF FPC}, btStaticArray{$ENDIF}: GetPtr(res);
              btRecord{$IFDEF DELPHI_and_MSWINDOWS}, btStaticArray{$ENDIF}:
                begin
                  if ResultUsesResultPointer(res) then GetPtr(res);
                end;
              {$IF Defined(DELPHI_and_MSWINDOWS) or Defined(FPC)}
              btSet:
                begin
                  if TPSTypeRec_Set(res.aType).aByteSize > 4 then GetPtr(res);
                end;
              {$IFEND}
            end;
          end;
          if assigned(_Self) then begin
            {$IFDEF FPC}
            { Free Pascal pushes a pascal method's Self first, above every parameter }
            Stack := Stack + StringOfChar(AnsiChar(#0),4);
            Pointer((@Stack[Length(Stack)-3])^) := _Self;
            {$ELSE}
            Stack := StringOfChar(AnsiChar(#0),4) +Stack;
            Pointer((@Stack[1])^) := _Self;
            {$ENDIF}
          end;
          {$IFDEF DARWIN}
          if (length(Stack) mod 16) <> 0 then begin
            Stack := Stack + StringOfChar(ansichar(#32), 16 - (Length(Stack) mod 16)) ;
          end;
          {$ENDIF}
          if assigned(res) then begin
            case res^.aType.BaseType of
              btSingle:      tbtsingle(res^.Dta^) := RealFloatCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4);
              btDouble:      tbtdouble(res^.Dta^) := RealFloatCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4);
              btExtended:    tbtextended(res^.Dta^) := RealFloatCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4);
              btCurrency:    tbtCurrency(res^.Dta^) := RealFloatCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4) / 10000;
              {$IF SizeOf(TbtChar) = 1}btChar, {$IFEND}btU8, btS8, btAnsiChar:    tbtu8(res^.Dta^) := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
              {$IF SizeOf(TbtChar) = 2}btChar, {$IFEND}{$IFNDEF PS_NOWIDESTRING}btWideChar, {$ENDIF}btu16, bts16:  tbtu16(res^.Dta^) := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
              btClass, btu32, bts32:  tbtu32(res^.Dta^):= RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
              btPChar:       tbtstring(res^.dta^) := tbtstring(TbtPChar(RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
              btPAnsiChar:   TbtAnsiString(res^.dta^) := TbtAnsiString(PAnsiChar(RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
              {$IFNDEF PS_NOWIDESTRING}
              btPWideChar: tbtunicodestring(res^.Dta^) := tbtunicodestring(PWideChar(RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
              {$ENDIF !PS_NOWIDESTRING}
              {$IFNDEF PS_NOINT64}bts64:
                begin
                  EAX := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, @EDX);
                  tbts64(res^.dta^) := Int64(Cardinal(EDX)) shl 32 or Cardinal(EAX);
                end;
              {$ENDIF}
              {$IFNDEF PS_NOUINT64}btu64:
                begin
                  {$IFNDEF FPC}
                  {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
                    {$IFOPT R+}
                      {$DEFINE RANGECHECK_REENABLE}
                      {$RANGECHECKS OFF} // {$R-}
                    {$ENDIF}
                  {$IFEND CompilerVersion <= 20} 
                  {$ENDIF ~FPC}
                  EAX := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, @EDX);
                  tbtu64(res^.dta^) := UInt64(Cardinal(EDX)) shl 32 or Cardinal(EAX);
                  {$IFNDEF FPC}
                  {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
                    {$IFDEF RANGECHECK_REENABLE}
                      {$RANGECHECKS ON} // {$R+}
                      {$UNDEF RANGECHECK_REENABLE}
                    {$ENDIF}
                  {$IFEND CompilerVersion <= 20}
                  {$ENDIF ~FPC}
                end;
              {$ENDIF}
              btVariant, {$IFNDEF PS_NOWIDESTRING}btUnicodeString, btWideString, {$ENDIF}
              {$IFNDEF FPC}btProcPtr, {$ENDIF}btInterface, btArray, btstring, btAnsiString{$IFDEF FPC}, btStaticArray{$ENDIF}: RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
              btRecord{$IFDEF DELPHI_and_MSWINDOWS}, btStaticArray{$ENDIF}:
                begin
                  if not ResultUsesResultPointer(res) then
                    case res.aType.RealSize of
                      1: PByte(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
                      2: PWord(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
                    else
                      PCardinal(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                    end
                  else
                    RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
                end;
              {$IF Defined(DELPHI_and_MSWINDOWS) or Defined(FPC)}
              btSet:
                begin
                  case TPSTypeRec_Set(res.aType).aByteSize of
                    1: PByte(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
                    2: PWord(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
                    3: begin
                        EAX := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                        Move(EAX, res.Dta^, 3);
                      end;
                    4: PCardinal(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                    else RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil)
                  end;
                end;
              {$IFEND}
            else
              exit;
            end;
          end else
            RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
          Result := True;
        end;
      cdSafeCall: begin
          RegUsage := 3;
          if assigned(res) and not GetPtr(res) then
            exit;
          for I :=  Params.Count - 1 downto 0 do begin
            if not GetPtr(Params[i]) then Exit;
          end;
          if assigned(_Self) then begin
            Stack := StringOfChar(AnsiChar(#0),4) +Stack;
            Pointer((@Stack[1])^) := _Self;
          end;
          {$IFDEF DARWIN}
          if (length(Stack) mod 16) <> 0 then begin
            Stack := Stack + StringOfChar(ansichar(#32), 16 - (Length(Stack) mod 16)) ;
          end;
          {$ENDIF}
          OleCheck(RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil));
          Result := True;
        end; // cdSafeCall

      CdCdecl: begin
          RegUsage := 3;
          for I := Params.Count - 1 downto 0 do begin
            if not GetPtr(Params[I]) then Exit;
          end;
          if assigned(_Self) then begin
            Stack := StringOfChar(AnsiChar(#0),4) + Stack;
            Pointer((@Stack[1])^) := _Self;
          end;
          {$IFDEF DARWIN}
          if (length(Stack) mod 16) <> 0 then begin
            Stack := Stack + StringOfChar(ansichar(#32), 16 - (Length(Stack) mod 16)) ;
          end;
          {$ENDIF}
          if assigned(res) then begin
            case res^.aType.BaseType of
              btSingle:      tbtsingle(res^.dta^) := RealFloatCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4);
              btDouble:      tbtdouble(res^.dta^) := RealFloatCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4);
              btExtended:    tbtextended(res^.dta^) := RealFloatCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4);
              btCurrency:    tbtCurrency(res^.dta^) := RealFloatCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4) / 10000;
              {$IF SizeOf(TbtChar) = 1}btCHar, {$IFEND}btU8, btS8, btAnsiChar:    tbtu8(res^.dta^) := RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
              {$IF SizeOf(TbtChar) = 2}btChar, {$IFEND}{$IFNDEF PS_NOWIDESTRING}btWideChar, {$ENDIF}btu16, bts16:  tbtu16(res^.dta^) := RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
              btClass, btu32, bts32:  tbtu32(res^.dta^) := RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
              btPChar:       tbtstring(res^.dta^) := tbtstring(TbtPChar(RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
              btPAnsiChar:   TbtAnsiString(res^.dta^) := TbtAnsiString(PAnsiChar(RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
            {$IFNDEF PS_NOWIDESTRING}
            btPWideChar: tbtunicodestring(res^.Dta^) := tbtunicodestring(PWideChar(RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
            {$ENDIF !PS_NOWIDESTRING}
              {$IFNDEF PS_NOINT64}bts64:
                begin
                  EAX := RealCall_CDecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, @EDX);
                  tbts64(res^.Dta^) := Int64(Cardinal(EDX)) shl 32 or Cardinal(EAX);
                end;
              {$ENDIF}
              {$IFNDEF PS_NOUINT64}btu64:
                begin
                  {$IFNDEF FPC}
                  {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
                    {$IFOPT R+}
                      {$DEFINE RANGECHECK_REENABLE}
                      {$RANGECHECKS OFF} // {$R-}
                    {$ENDIF}
                  {$IFEND CompilerVersion <= 20} 
                  {$ENDIF ~FPC}
                  EAX := RealCall_CDecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, @EDX);
                  tbtu64(res^.Dta^) := UInt64(Cardinal(EDX)) shl 32 or Cardinal(EAX);
                  {$IFNDEF FPC}
                  {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
                    {$IFDEF RANGECHECK_REENABLE}
                      {$RANGECHECKS ON} // {$R+}
                      {$UNDEF RANGECHECK_REENABLE}
                    {$ENDIF}
                  {$IFEND CompilerVersion <= 20}  
                  {$ENDIF ~FPC}
                end;
              {$ENDIF}
              btVariant, {$IFNDEF PS_NOWIDESTRING}btUnicodeString, btWideString, {$ENDIF}
              {$IFNDEF FPC}btProcPtr, {$ENDIF}btInterface, btArray, btstring, btAnsiString{$IFDEF FPC}, btStaticArray{$ENDIF}: begin GetPtr(res); {$IFDEF FPC}SelfAheadOfResult;{$ENDIF} RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil); end;
              btRecord{$IFDEF DELPHI_and_MSWINDOWS}, btStaticArray{$ENDIF}:
                begin
                  if ResultUsesResultPointer(res) then
                  begin
                    GetPtr(res);
                    {$IFDEF FPC}SelfAheadOfResult;{$ENDIF}
                    RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
                  end
                  else
                    case res.aType.RealSize of
                      1: PByte(res.Dta)^ := RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
                      2: PWord(res.Dta)^ := RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
                    {$IFDEF FPC}
                      { Free Pascal returns a cdecl record of up to 8 bytes in EAX:EDX }
                      3, 5..8:
                        begin
                          EAX := RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, @EDX);
                          if res.aType.RealSize < 4 then
                            Move(EAX, res.Dta^, res.aType.RealSize)
                          else begin
                            Move(EAX, res.Dta^, 4);
                            Move(EDX, Pointer(IPointer(res.Dta) + 4)^, res.aType.RealSize - 4);
                          end;
                        end;
                    {$ENDIF}
                    else
                      PCardinal(res.Dta)^ := RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                    end;
                end;
              {$IF Defined(DELPHI_and_MSWINDOWS) or Defined(FPC)}
              btSet:
                begin
                  case TPSTypeRec_Set(res.aType).aByteSize of
                    1: PByte(res.Dta)^ := RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
                    2: PWord(res.Dta)^ := RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
                    3: begin
                        EAX := RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                        Move(EAX, res.Dta^, 3);
                      end;
                    4: PCardinal(res.Dta)^ := RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                    else begin
                      GetPtr(res);
                      {$IFDEF FPC}SelfAheadOfResult;{$ENDIF}
                      RealCall_Cdecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
                    end;
                  end;
                end;
              {$IFEND}
            else
              exit;
            end;
          end else begin
            RealCall_CDecl(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
          end;
          Result := True;
        end;
      CdStdCall: begin
          RegUsage := 3;
          for I := Params.Count - 1 downto 0 do begin
            if not GetPtr(Params[I]) then exit;
          end;
          if assigned(_Self) then begin
            Stack := StringOfChar(AnsiChar(#0),4) + Stack;
            Pointer((@Stack[1])^) := _Self;
          end;
          if assigned(res) then begin
            case res^.aType.BaseType of
              btSingle:  tbtsingle(res^.dta^) := RealFloatCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4);
              btDouble:      tbtdouble(res^.dta^) := RealFloatCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4);
              btExtended:    tbtextended(res^.dta^):= RealFloatCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4);
              btCurrency:    tbtCurrency(res^.dta^) := RealFloatCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4) / 10000;
              {$IF SizeOf(TbtChar) = 1}btChar, {$IFEND}btU8, btS8, btAnsiChar:    tbtu8(res^.dta^) := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
              {$IF SizeOf(TbtChar) = 2}btChar, {$IFEND}{$IFNDEF PS_NOWIDESTRING}btWideChar, {$ENDIF}
              btu16, bts16:  tbtu16(res^.dta^) := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
              btclass, btu32, bts32:  tbtu32(res^.dta^) := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
              btPChar:       tbtstring(res^.dta^) := tbtstring(TbtPChar(RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
              btPAnsiChar:   TbtAnsiString(res^.dta^) := TbtAnsiString(PAnsiChar(RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
              {$IFNDEF PS_NOWIDESTRING}
              btPWideChar: tbtunicodestring(res^.Dta^) := tbtunicodestring(PWideChar(RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil)));
              {$ENDIF !PS_NOWIDESTRING}
              {$IFNDEF PS_NOINT64}bts64:
                begin
                  EAX := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, @EDX);
                  tbts64(res^.dta^) := Int64(Cardinal(EDX)) shl 32 or Cardinal(EAX);
                end;
              {$ENDIF}
              {$IFNDEF PS_NOUINT64}btu64:
                begin
                  {$IFNDEF FPC}
                  {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
                    {$IFOPT R+}
                      {$DEFINE RANGECHECK_REENABLE}
                      {$RANGECHECKS OFF} // {$R-}
                    {$ENDIF}
                  {$IFEND CompilerVersion <= 20} 
                  {$ENDIF ~FPC}
                  EAX := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, @EDX);
                  tbtu64(res^.dta^) := UInt64(Cardinal(EDX)) shl 32 or Cardinal(EAX);
                  {$IFNDEF FPC}
                  {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
                    {$IFDEF RANGECHECK_REENABLE}
                      {$RANGECHECKS ON} // {$R+}
                      {$UNDEF RANGECHECK_REENABLE}
                    {$ENDIF}
                  {$IFEND CompilerVersion <= 20}  
                  {$ENDIF ~FPC}
                end;
              {$ENDIF}
              btVariant, {$IFNDEF PS_NOWIDESTRING}btUnicodeString, btWideString, {$ENDIF}
              {$IFNDEF FPC}btProcPtr, {$ENDIF}btInterface, btArray, btstring, btAnsiString{$IFDEF FPC}, btStaticArray{$ENDIF}: begin GetPtr(res); {$IFDEF FPC}SelfAheadOfResult;{$ENDIF} RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil); end;
              btRecord{$IFDEF DELPHI_and_MSWINDOWS}, btStaticArray{$ENDIF}:
                begin
                  if ResultUsesResultPointer(res) then
                  begin
                    GetPtr(res);
                    {$IFDEF FPC}SelfAheadOfResult;{$ENDIF}
                    RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
                  end
                  else
                    case res.aType.RealSize of
                      1: PByte(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
                      2: PWord(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
                    else
                      PCardinal(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                    end;
                end;
              {$IF Defined(DELPHI_and_MSWINDOWS) or Defined(FPC)}
              btSet:
                begin
                  case TPSTypeRec_Set(res.aType).aByteSize of
                    1: PByte(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 1, nil);
                    2: PWord(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 2, nil);
                    3: begin
                        EAX := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                        Move(EAX, res.Dta^, 3);
                      end;
                    4: PCardinal(res.Dta)^ := RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 4, nil);
                    else begin
                      GetPtr(res);
                      {$IFDEF FPC}SelfAheadOfResult;{$ENDIF}
                      RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
                    end;
                  end;
                end;
              {$IFEND}
            else
              exit;
            end; // case res^.aType.BaseType
          end else begin
            RealCall_Other(Address, @Stack[Length(Stack)-3], Length(Stack) div 4, 0, nil);
          end;
          Result := True;
        end;
    end;
  finally
    PSReownPCharOwnership(BorrowList);
    if CallData<>nil then
    begin
      for i := CallData.Count-1 downto 0 do
      begin
        pp := CallData[i];
        case pp^ of
          0: DestroyOpenArray(Self, Pointer(pp));
{$IFDEF FPC}
          1: begin
               Move(PNarrowedVar(pp)^.Data, PNarrowedVar(pp)^.Target^, PNarrowedVar(pp)^.Size);
               Dispose(PNarrowedVar(pp));
             end;
          255: Dispose(PMethodCallData(pp));
{$ENDIF}
        end;
      end;
      CallData.Free;
    end;
  end;
end;
