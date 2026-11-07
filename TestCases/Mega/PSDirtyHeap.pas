unit PSDirtyHeap;
{ Wraps the memory manager, on every compiler the same way. Always: HeapBytes counts the bytes in use, for
  the leak checks. With -dirty on the command line: new blocks hold garbage, freed blocks are overwritten and
  kept back for a while, and every reallocation moves the block. That finds reads of uninitialized memory and
  of freed blocks, which on a clean heap mostly go unnoticed.
  Must be the first unit of the program. Uses System only, so that nothing allocates before it. }

interface

var
  HeapBytes: Int64 = 0;
  DirtyHeapOn: Boolean = False;

{ overwrites the stack below the caller, in dirty mode only }
procedure DirtyStack;

implementation

{$IFDEF FPC}
type
  TSize = PtrUInt;
  TNat = PtrUInt;
{$ELSE}
  {$IF CompilerVersion >= 23}
type
  TSize = NativeInt;
  TNat = NativeUInt;
  {$ELSE}
type
  TSize = Integer;
  TNat = Cardinal;
  {$IFEND}
{$ENDIF}

const
  HDR = 16;
  MAGIC = TNat($5AFEB10C);
  FILL_NEW = $A5;
  FILL_FREED = $DD;
  RING_SIZE = 8192;

type
  PHdr = ^THdr;
  THdr = record
    Size: TNat;
    Magic: TNat;
  end;

var
  {$IFDEF FPC}
  Old: TMemoryManager;
  {$ELSE}
  {$IF CompilerVersion >= 18}
  Old: TMemoryManagerEx;
  {$ELSE}
  Old: TMemoryManager;
  {$IFEND}
  {$ENDIF}
  { ponytail: one thread only, the test programs have no others; a lock if that changes }
  Ring: array[0..RING_SIZE - 1] of Pointer;
  RingPos: Integer = 0;

function Base(P: Pointer): PHdr;
begin
  Result := PHdr(TNat(P) - HDR);
end;

function Ours(P: Pointer): Boolean;
begin
  { a block from before the wrapper was installed has no header }
  Result := Base(P)^.Magic = MAGIC;
end;

function RawGet(Size: TNat): Pointer;
begin
  {$IFDEF FPC}
  Result := Old.Getmem(Size + HDR);
  {$ELSE}
  Result := Old.GetMem(Size + HDR);
  {$ENDIF}
  if Result = nil then Exit;
  PHdr(Result)^.Size := Size;
  PHdr(Result)^.Magic := MAGIC;
  Result := Pointer(TNat(Result) + HDR);
  Inc(HeapBytes, Size);
  if DirtyHeapOn then
    FillChar(Result^, Size, FILL_NEW);
end;

procedure RawRelease(B: PHdr);
begin
  {$IFDEF FPC}
  Old.Freemem(B);
  {$ELSE}
  Old.FreeMem(B);
  {$ENDIF}
end;

procedure RawFree(P: Pointer);
var
  B, Back: PHdr;
begin
  B := Base(P);
  Dec(HeapBytes, B^.Size);
  B^.Magic := 0;
  if DirtyHeapOn then
  begin
    FillChar(P^, B^.Size, FILL_FREED);
    Back := Ring[RingPos];
    Ring[RingPos] := B;
    RingPos := (RingPos + 1) mod RING_SIZE;
    if Back <> nil then
      RawRelease(Back);
  end
  else
    RawRelease(B);
end;

function RawRealloc(P: Pointer; Size: TNat): Pointer;
var
  B: PHdr;
  OldSize: TNat;
begin
  B := Base(P);
  OldSize := B^.Size;
  if DirtyHeapOn then
  begin
    Result := RawGet(Size);
    if Result = nil then Exit;
    if OldSize < Size then
      Move(P^, Result^, OldSize)
    else
      Move(P^, Result^, Size);
    RawFree(P);
  end
  else
  begin
    {$IFDEF FPC}
    Result := B;
    Old.ReAllocMem(Result, Size + HDR);
    {$ELSE}
    Result := Old.ReallocMem(B, Size + HDR);
    {$ENDIF}
    if Result = nil then Exit;
    PHdr(Result)^.Size := Size;
    Result := Pointer(TNat(Result) + HDR);
    Inc(HeapBytes, Int64(Size) - Int64(OldSize));
  end;
end;

{$IFDEF FPC}
function DGet(Size: PtrUInt): Pointer;
begin
  Result := RawGet(Size);
end;

function DFree(P: Pointer): PtrUInt;
var
  B: PHdr;
begin
  if P = nil then
  begin
    Result := 0;
    Exit;
  end;
  if Ours(P) then
  begin
    B := Base(P);
    Result := B^.Size;
    RawFree(P);
  end
  else
    Result := Old.Freemem(P);
end;

function DFreeSize(P: Pointer; Size: PtrUInt): PtrUInt;
begin
  Result := DFree(P);
end;

function DAlloc(Size: PtrUInt): Pointer;
begin
  Result := RawGet(Size);
  if Result <> nil then
    FillChar(Result^, Size, 0);
end;

function DRealloc(var P: Pointer; Size: PtrUInt): Pointer;
begin
  if P = nil then
    P := RawGet(Size)
  else if Size = 0 then
  begin
    DFree(P);
    P := nil;
  end
  else if Ours(P) then
    P := RawRealloc(P, Size)
  else
    Old.ReAllocMem(P, Size);
  Result := P;
end;

function DMemSize(P: Pointer): PtrUInt;
begin
  if (P <> nil) and Ours(P) then
    Result := Base(P)^.Size
  else
    Result := Old.MemSize(P);
end;

{$ELSE}

function DGet(Size: TSize): Pointer;
begin
  Result := RawGet(Size);
end;

function DFree(P: Pointer): Integer;
begin
  Result := 0;
  if Ours(P) then
    RawFree(P)
  else
    Result := Old.FreeMem(P);
end;

function DRealloc(P: Pointer; Size: TSize): Pointer;
begin
  if Ours(P) then
    Result := RawRealloc(P, Size)
  else
    Result := Old.ReallocMem(P, Size);
end;

{$IF CompilerVersion >= 18}
function DAlloc(Size: {$IF CompilerVersion >= 23}NativeInt{$ELSE}Cardinal{$IFEND}): Pointer;
begin
  Result := RawGet(Size);
  if Result <> nil then
    FillChar(Result^, Size, 0);
end;
{$IFEND}
{$ENDIF}

procedure DirtyStack;
var
  Buf: array[0..32767] of Byte;
begin
  if DirtyHeapOn then
    FillChar(Buf, SizeOf(Buf), FILL_NEW);
end;

{$IFDEF MSWINDOWS}
function GetEnvironmentVariableA(lpName, lpBuffer: PAnsiChar; nSize: Cardinal): Cardinal; stdcall;
  external 'kernel32.dll' name 'GetEnvironmentVariableA';
{$ENDIF}

procedure Install;
var
  i: Integer;
  {$IFDEF MSWINDOWS}
  EnvBuf: array[0..7] of AnsiChar;
  {$ENDIF}
  {$IFDEF FPC}
  M: TMemoryManager;
  {$ELSE}
  {$IF CompilerVersion >= 18}
  M: TMemoryManagerEx;
  {$ELSE}
  M: TMemoryManager;
  {$IFEND}
  {$ENDIF}
begin
  GetMemoryManager(Old);
  M := Old;
  {$IFDEF FPC}
  M.Getmem := DGet;
  M.Freemem := DFree;
  M.FreememSize := DFreeSize;
  M.AllocMem := DAlloc;
  M.ReAllocMem := DRealloc;
  M.MemSize := DMemSize;
  {$ELSE}
  M.GetMem := DGet;
  M.FreeMem := DFree;
  M.ReallocMem := DRealloc;
  {$IF CompilerVersion >= 18}
  M.AllocMem := DAlloc;
  {$IFEND}
  {$ENDIF}
  SetMemoryManager(M);
  for i := 1 to ParamCount do
    if ParamStr(i) = '-dirty' then
      DirtyHeapOn := True;
  {$IFDEF MSWINDOWS}
  { for a program that spawns itself or takes no such switch, TestCases/tools/dirtyrun.py }
  if GetEnvironmentVariableA('PS_DIRTYHEAP', EnvBuf, SizeOf(EnvBuf)) > 0 then
    DirtyHeapOn := True;
  {$ENDIF}
end;

initialization
  Install;
end.
