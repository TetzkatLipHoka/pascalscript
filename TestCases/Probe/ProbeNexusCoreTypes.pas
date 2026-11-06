unit ProbeNexusCoreTypes;
{ In a unit of its own: the Rtti call path finds a class result by name through TRttiContext.GetTypes, and that did
  not list this class declared in the program file (measured on Delphi 12.3: the call was skipped, the result nil). }
interface

uses
  Classes;

type
  TSmall = (s0, s1);

  TProbeObj = class(TPersistent)
  private
    FC: Char;
    FI: Integer;
    FOnEv: TNotifyEvent;
    FSm: TSmall;
  public
    function GetSelfInt(X: Integer): Integer; cdecl;
    function GetSelfIntStd(X: Integer): Integer; stdcall;
  published
    property C: Char read FC write FC;
    property I: Integer read FI write FI;
    property OnEv: TNotifyEvent read FOnEv write FOnEv;
    property Sm: TSmall read FSm write FSm;
  end;

implementation

function TProbeObj.GetSelfInt(X: Integer): Integer;
begin
  Result := FI + X;
end;

function TProbeObj.GetSelfIntStd(X: Integer): Integer;
begin
  Result := FI + X;
end;

end.
