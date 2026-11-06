program rttidump;
{
  rttidump - public methods and properties of selected classes straight from the
  compiler's RTTI (System.Rtti, Delphi 2010+).  Used to validate the declaration
  scanner (passcan.py), and as the proof that an exact per-version API model can
  also be had from RTTI for classes - overloads, visibility and parameter types
  included - wherever the compiler emits it.

    rttidump <out.txt>        one line per member:  <Class> TAB M|P TAB <name> TAB <nparams>
}
{$APPTYPE CONSOLE}
uses
  SysUtils, Classes, Rtti, TypInfo, IniFiles, Registry, Menus, Graphics, Controls, Forms,
  StdCtrls, ExtCtrls, DB, Contnrs, SyncObjs, Masks, Buttons, Dialogs, ComCtrls;

procedure Dump(L: TStringList; C: TClass; Ctx: TRttiContext);
var
  T: TRttiType;
  M: TRttiMethod;
  P: TRttiProperty;
begin
  T := Ctx.GetType(C);
  if T = nil then Exit;
  for M in T.GetDeclaredMethods do
    if M.Visibility in [mvPublic, mvPublished] then
      L.Add(C.ClassName + #9'M'#9 + M.Name + #9 + IntToStr(Length(M.GetParameters)));
  for P in T.GetDeclaredProperties do
    if P.Visibility in [mvPublic, mvPublished] then
      L.Add(C.ClassName + #9'P'#9 + P.Name + #9'0');
end;

var
  L: TStringList;
  Ctx: TRttiContext;
  C: TClass;
begin
  L := TStringList.Create;
  Ctx := TRttiContext.Create;
  for C in [TStrings, TStringList, TList, TComponent, TStream, TMemoryStream, TCollection,
            TIniFile, TRegistry, TMenuItem, TPopupMenu, TCanvas, TBitmap, TFont, TControl, TWinControl,
            TForm, TApplication, TEdit, TMemo, TButton, TLabel, TPanel, TListBox, TComboBox,
            TField, TDataSet, TObjectList, TComponentList, TMask, TCriticalSection, TListView,
            TTreeView, TPageControl] do
    Dump(L, C, Ctx);
  if ParamCount >= 1 then L.SaveToFile(ParamStr(1), TEncoding.UTF8);
  WriteLn('members: ', L.Count);
end.
