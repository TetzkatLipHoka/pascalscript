# Import-Lückenanalyse: Delphi-Basis-Units im Script

Stand 2026-11-06, Delphi 12.3 (dcc32 36.0), Branch `claude/import-gap-analysis-5287b4`.
Alle Zahlen sind mit den Skripten unter `TestCases/tools/importgap/` gemessen
(Abschnitt 8). Was nicht gemessen ist, steht in Abschnitt 7.

## 0. Kurzfassung

* **Wir importieren 18 Units** (System plus Classes, SysUtils, DateUtils, Math, StrUtils,
  Graphics, Controls, Forms, StdCtrls, ExtCtrls, Buttons, Menus, Dialogs, DB, ComObj,
  Registry, IniFiles; Dialogs/Registry/IniFiles im `uPSI_`-Layout). Die TMS-Sammlung nennt 263 Units,
  220 davon gibt es in Delphi 12.3 noch: wir decken davon 18 (8 %). Delphi 12.3 hat
  zusätzlich ~100 RTL/VCL/DB-Units, die keine TMS-Version kennt (JSON, IOUtils, RegularExpressions,
  NetEncoding, Hash, Zip, Character ...).
* **Tiefe**: in den 17 Units sind 68 % der Routinen, aber nur 38 % der Konstanten, 30 % der Methoden und
  32 % der Properties registriert (Namensvergleich gegen Delphi 12.3, Abschnitt 3).
* **Stille Verluste**: 40 Properties (wie zuvor gemessen) **und 3 Methoden**, die beim Registrieren
  lautlos wegfallen. 19 der 40 sind reine **Reihenfolgefehler**; drei leere Klassen-Hüllen
  (`AddClassN(nil,'TPopupMenu')` usw.) vor Graphics beseitigen sie (gemessen: 40 → 20).
  18 Properties haben Typen, die nirgends registriert sind (9 davon in Units, die wir schon importieren).
* **Der vorhandene Unit-Importer** (`imp.exe`/`CMDimp`, ParserU von 2004–2024) läuft nach zwei kleinen
  Reparaturen unter Delphi 12 und ist mit einem eigenen Treiber unbeaufsichtigt nutzbar, bleibt aber bei
  modernen Quellen schnell hängen: **D12-Quellen (mit mechanischer Vorverarbeitung): 45 % der Units parsen,
  24 % kompilieren; bei großen Units (>= 100 Deklarationen) 20 % bzw. 10 %, bei den 70 geplanten Wellen-Units
  27 % bzw. 10 %.** Er ist brauchbar für flache Klassen, Konstanten und
  stdcall-Routinen (End-to-End-Test mit Script grün: Masks, Windows-Auszug), nicht für Generics,
  Record-Methoden, Varianten-Records, `class var`/`class operator`, Aufzählungen mit Werten.
* **Empfehlung**: Den Generator nicht fallen lassen, sondern vor Welle 2 an den 13 häufigsten
  Fehlerklassen nachziehen (Tabelle 5.3, decken 68 % der Abbrüche), mit dem Messkopf (`gen_batch.py`) als Abnahme.
  Die Welle-1-Units mit Klassenmethoden/Records (IOUtils, Hash, RegEx, NetEncoding, JSON) bekommen
  von Hand flache Wrapper (`PathCombine`, `MD5String` ...), wie `DateToStrS` es vorgemacht hat.
* **Aufwand/Volumen** (Abschnitt 6): 70 Units in 5 Wellen, ~15 200 Deklarationen, ~59 000 Zeilen
  (Schätzung 3,85 Zeilen je Deklaration aus der Generator-Messung; die Handschrift im Repo liegt bei 4,9),
  70 Dateien im `uPSI_`-Layout (140 im `uPSC_`/`uPSR_`-Layout).
* **Nebenbefund `uPSStdLib`**: `StdLibRegisterUses` scheitert bei `uses Classes;`, `uses Controls;` usw.
  (`Unable to register type TNotifyEvent`), wenn der Host nicht vorher `SIRegister_Std` aufgerufen hat
  (7 von 9 Probe-Scripten, Abschnitt 6.5). Mit `SIRegister_Std` laufen alle 9.

## 1. Methode und Genauigkeit

| Messung | Werkzeug | Exakt? |
|---|---|---|
| Was ist im Compiler registriert (Typen, Klassen, Methoden, Properties, Routinen, Konstanten) | `psdump.dpr`: ruft die `SIRegister_*`-Schritte nacheinander auf und diffed den Compilerzustand | ja, liest den echten Compiler (nur Compile-Seite; `uPSR_*` nicht gezählt) |
| Stille Verluste | `make_loss_copy.py`: Kopie von `uPSCompiler.pas` **außerhalb** des Repos mit Logging in `RegisterProperty` und `RegisterMethod` | ja; Repo-Datei unverändert |
| Was deklariert die Delphi-Unit öffentlich | `passcan.py`: Token-Scanner über die Interface-Section (Delphi 12.3-Quellen), feste Win32-Defines | **Näherung** (s. u.) |
| Unit-Existenz je Compiler | `*.dcu` in `lib` von D7, 2009, 10, 10.1 ... 13.2 | ja für die 10 installierten Compiler |
| TMS-Namen | nur Dateinamen je Versionsordner, `ap_` abgestreift; Inhalte nicht gelesen | ja |
| Generator | `impdrv.dpr` (Treiber um `TUnitParser`), `gen_batch.py`, `droploop.py`, dcc32, `smoke.dpr` | ja |

Genauigkeit des Delphi-Seitenscanners: 439 Units gescannt, keine Ausnahme. Er zählt **distinkte Namen**
(ein Überladungssatz = 1), vergleicht Methoden/Properties **nur nach Namen** und rechnet
public/published (nicht protected). `{$IF}` mit unbekanntem Ausdruck nimmt den ersten Zweig. Ein in Delphi
überschriebener Name gilt als registriert, wenn ihn die PS-Klasse oder eine PS-Vorfahrklasse hat. Unterschätzt
wird, was der Scanner nicht als Member erkennt (`class var`, verschachtelte Typen), überschätzt, was PS nur
unter anderem Namen registriert (Überladungen mit `S`-Suffix). Die Zeile `System` ist nicht aussagekräftig
(compiler-intrinsische Units, PS hat eigene Builtins).

## 2. Unit-Inventar

### 2.1 Mengen

| Quelle | Menge |
|---|---|
| TMS-Namen je Ordner | delphi7 199, 2007 84, 2009 99, 2010 62, 2011 39, xe2 19, xe3 2, xe5 1, xe7 215; Vereinigung **263** |
| davon ohne Unit in Delphi 12.3 (BDE, DBTables, IB*, DBLocal, SimpleDS ...) | 43 |
| Delphi 12.3 gescannt (rtl/common, sys, win, net; vcl; data + ado, dsnap, vclctrls) | **439** |
| nicht gescannt: rtl/android, ios, osx, linux, posix | ~200 |
| Delphi 7 Quellen (RTL, VCL, Internet, Soap, XML, WebSnap, CLX) | 456 |
| bei uns (Repo) | 18 Units (System + 17) + SynEdit; `uPSC_dll` (DLL-Import) |
| bei HostApp `ThirdParty` | Dialogs, Registry, SynEdit (= Repo), Mask, IBX, JvMail |
| bei HostApp `Import` (IFPS3-Altformat `IFSI_`) | Dialogs, IniFiles, Registry, IBCustomDataSet/IBDatabase/IBQuery/IBSQL/IBTable, JvMail |

Die TMS-Sammlung endet bei XE7 (`delphixe7`: 215 Namen; xe2/xe3/xe5: 22 Namen, meist Deltas zu System/SysUtils/Windows).

### 2.2 Lücke nach Gruppe (Delphi 12.3)

| Gruppe | D12-Units | davon TMS-gelistet | bei uns | geplant (Abschn. 6) |
|---|---|---|---|---|
| rtl (System.*) | 69 | 28 | 6 (Classes, SysUtils, DateUtils, Math, StrUtils, IniFiles) | 20 |
| rtl-win (System.Win.*) | 22 | 10 | 2 (Registry, ComObj) | 1 |
| rtl-net | 12 | 0 | 0 | 2 |
| vcl | 107 | 72 | 8 (Graphics, Controls, Forms, StdCtrls, ExtCtrls, Buttons, Menus, Dialogs) | 26 |
| db-core (Data.DB, FMTBcd, SqlTimSt, ADODB ...) | 11 | 9 | 1 (DB) | 4 |
| db-other (DBCtrls, DBGrids, DBClient, Provider ...) | 23 | 22 | 0 | 5 |
| winapi (Winapi.*, ohne Exoten) | 74 | 60 | 0 | 12 |
| winapi-exotic (D3D, DXGI, WIC, WinRT, Vulkan ...) | 61 | 9 | 0 | 0 |
| internal, platform-fremd | 36 | 4 | 0 | 0 |
| other (Skia, Sensors ...) | 12 | 6 | 0 | 0 |

### 2.3 Moderne Units (in keiner TMS-Version) und ihr Compilerbereich

100 RTL/VCL/DB-Units kommen weder in TMS noch in D7 vor. Gemessen per `*.dcu` (x = vorhanden; D2010 bis XE8
sind nicht installiert, der Bereich zwischen den Spalten D2009 und D10 ist deshalb nur als Klammer belegt):

| Unit | D7 | D2009 | D10 | 10.1 | 10.2 | 10.3 | 10.4 | 11.3 | 12.3 | 13.2 |
|---|---|---|---|---|---|---|---|---|---|---|
| System.Character, System.AnsiStrings, Generics.Collections | | x | x | x | x | x | x | x | x | x |
| System.IOUtils, JSON, RegularExpressions, NetEncoding, Hash, Zip, TimeSpan, Diagnostics, UITypes, Math.Vectors, Threading, Rtti, Net.HttpClient | | | x | x | x | x | x | x | x | x |
| Vcl.WinXCtrls, Vcl.Styles | | | x | x | x | x | x | x | x | x |
| Vcl.VirtualImageList | | | | | | x | x | x | x | x |
| Vcl.ControlList, NumberBox, TitleBarCtrls | | | | | | | x | x | x | x |
| Vcl.Skia | | | | | | | | | x | x |

Folgerung für Delphi 7 / 2009: Jede dieser Units braucht `{$IF CompilerVersion >= N}`-Guards im Import
(`uPSStdLib`-Branch und die Unit selbst), sonst bricht der Build auf alten Compilern.

## 3. Tiefe der vorhandenen Importer

### 3.1 Was registriert wird (`psdump`, nur Compile-Seite)

| Schritt | Typen | Klassen | Methoden | Properties | Routinen | Konstanten |
|---|---|---|---|---|---|---|
| Engine (eingebaut) | 66 | | | | 80 | 53 |
| std | 6 | 3 | 12 | 8 | | 11 |
| Classes | 20 | 14 | 66 | 32 | | 28 |
| DateUtils (+SysUtils-Datumsroutinen) | 11 | | 36 | | 215 | 48 |
| SysUtils | 21 | | 24 | | 208 | 47 |
| Math | 4 | | | | 103 | 25 |
| StrUtils | 5 | | | | 44 | 3 |
| Graphics | 20 | 8 | 31 | 33 | | 83 |
| Controls | 31 | 6 | 42 | 33 | | 67 |
| Forms | 21 | 5 | 36 | 105 | | 37 |
| StdCtrls | 31 | 18 | 14 | 307 | | 46 |
| ExtCtrls | 23 | 14 | 1 | 164 | | 21 |
| Buttons | 5 | 2 | | 26 | | 22 |
| Menus | 25 | 8 | 36 | 41 | 10 | 19 |
| Dialogs | 37 | 10 | 11 | 63 | 10 | 113 |
| DB | 71 | 46 | 105 | 208 | | 91 |
| ComObj | 5 | | 4 | | 8 | |
| Registry | 9 | 4 | 69 | 7 | | 12 |
| IniFiles | 6 | 6 | 37 | 2 | | |
| **Summe** | **417** | **144** | **524** | **1029** | **678** | **726** |

(Konstanten zählen Aufzählungselemente mit, "Methoden" bei Records auch deren Felder.) Die Einträge stammen aus
`psdump` mit `PS_STDLIB_ALL`-Äquivalent (VCL, DB, COMOBJ, REGISTRY, INIFILES).

### 3.2 Abdeckung gegen Delphi 12.3 (distinkte Namen, D/PS = Delphi / registriert)

| Unit | Konst. | Typen | Routinen | Klassen | Methoden | Properties |
|---|---|---|---|---|---|---|
| Classes | 52 / 12 (23 %) | 157 / 22 (14 %) | 0 | 74 / 15 (20 %) | 431 / 101 (23 %) | 112 / 32 (29 %) |
| SysUtils | 77 / 43 (56 %) | 161 / 20 (12 %) | 319 / 221 (69 %) | 73 / 0 | 103 / 0 | 38 / 0 |
| DateUtils | 33 / 32 (97 %) | 9 / 1 | 164 / 159 (97 %) | 3 / 0 | 11 / 0 | 5 / 0 |
| Math | 23 / 14 (61 %) | 9 / 1 | 106 / 98 (92 %) | 1 / 0 | | |
| StrUtils | 1 / 0 | 5 / 3 (60 %) | 52 / 44 (85 %) | | | |
| Graphics | 231 / 52 (23 %) | 82 / 16 (20 %) | 26 / 0 | 35 / 8 (23 %) | 196 / 44 (22 %) | 99 / 31 (31 %) |
| Controls | 241 / 47 (20 %) | 196 / 29 (15 %) | 48 / 0 | 62 / 6 (10 %) | 258 / 51 (20 %) | 258 / 32 (12 %) |
| Forms | 11 / 11 (100 %) | 81 / 21 (26 %) | 17 / 0 | 28 / 5 (18 %) | 173 / 30 (17 %) | 506 / 120 (24 %) |
| StdCtrls | 16 / 16 (100 %) | 63 / 30 (48 %) | | 39 / 18 (46 %) | 76 / 26 (34 %) | 742 / 384 (52 %) |
| ExtCtrls | 3 / 0 | 92 / 22 (24 %) | 2 / 0 | 51 / 14 (27 %) | 94 / 18 (19 %) | 1179 / 221 (19 %) |
| Buttons | | 19 / 6 (32 %) | 1 / 0 | 8 / 2 (25 %) | 13 / 2 (15 %) | 145 / 62 (43 %) |
| Menus | 3 / 0 | 25 / 20 (80 %) | 16 / 10 (62 %) | 11 / 8 (73 %) | 56 / 39 (70 %) | 67 / 47 (70 %) |
| Dialogs | 79 / 72 (91 %) | 80 / 37 (46 %) | 13 / 10 (77 %) | 30 / 10 (33 %) | 65 / 22 (34 %) | 215 / 64 (30 %) |
| DB | 14 / 0 | 179 / 71 (40 %) | 8 / 0 | 83 / 46 (55 %) | 329 / 160 (49 %) | 342 / 220 (64 %) |
| ComObj | | 33 / 0 | 26 / 6 (23 %) | 17 / 0 | 52 / 0 | 38 / 0 |
| Registry | 1 / 0 | 7 / 7 | 2 / 0 | 4 / 4 | 84 / 57 (68 %) | 10 / 7 (70 %) |
| IniFiles | | 10 / 6 (60 %) | | 9 / 6 (67 %) | 74 / 60 (81 %) | 16 / 2 (12 %) |
| **Summe (ohne System)** | 785 / 299 (**38 %**) | 1208 / 312 (**26 %**) | 800 / 548 (**68 %**) | 528 / 142 (**27 %**) | 2015 / 610 (**30 %**) | 3772 / 1222 (**32 %**) |

Lesehilfe: Methoden/Properties-Spalten zählen auch die Mitglieder von Klassen, die gar nicht registriert sind
("Klassen 142 von 528"). Innerhalb der registrierten Klassen liegen die Methoden zwischen 46 % (Controls) und
95 % (IniFiles); Classes 74 %, DB 74 %, Graphics 48 %.

Die größten Lücken in registrierten Klassen (Delphi-Methoden/Properties ohne PS-Gegenstück):
`TControl` 35 Methoden/36 Properties (u. a. `ClientToParent`, `Dock`, `DragDrop`), `TWinControl` 22/17
(`Broadcast`, `ControlAtPos`), `TForm` 56 von 111 Properties (`Action`, `AlphaBlend`, `AutoSize`, `BiDiMode`),
`TApplication` 33/37, `TCanvas` 14 Methoden (`AngleArc`, `CopyRect`, `FrameRect`), `TBitmap` 8/8,
`TStream` 16 (`ReadComponent`, `Read64`), `TStrings` 8/11 (`AddPair`, `Contains`, `GetEnumerator`),
`TDataSet` 14 (`CopyFields`, `GetBlobFieldData`), `TField` 10/15, `TRegistry` 5/3 (`ReadInt64`, `WriteInt64`).
Nicht registrierte Klassen: alle 73 SysUtils-Klassen (Exception-Familie, `TEncoding` ...) und die Ausnahmeklassen aus
Classes (`EReadError`, `EFOpenError` ...), `TButtonedEdit`, `TCategoryPanel`, `TCustomFileDialog`/`TFileOpenDialog`,
`TTaskDialog`. Fehlende Routinen: SysUtils 98 (`Abort`, `AdjustLineBreaks`, `BytesOf` ...), Controls 48, Graphics:
0 von 26 registriert (u. a. `ColorToRGB`, `ColorToString`), Forms 0 von 17 (`GetParentForm`).

Mit-abgedeckt ohne eigene Unit (`hidden_coverage.tsv`): `System.UITypes` 35 von 63 Typen (TColor, TModalResult ...,
über Graphics/Dialogs), `System.Types` 7 Typen (TPoint, TRect ...), `System.Variants` 12 von 126 Routinen,
`Winapi.Windows` 29 Typen und 6 Routinen.

### 3.3 Stille Verluste

Beim Registrieren fallen zwei Dinge ohne Meldung weg: `RegisterProperty` mit unbekanntem Typ (`p.Free; Exit`)
und `RegisterMethod`, wenn die Signatur nicht parst (gibt `False` zurück, kein Aufrufer wertet es aus;
`raise` nur unter `{$IFDEF DEBUG}`). `StrictPropertyRegistration` macht nur die erste Property sichtbar (Abbruch
der jeweiligen `SIRegister_*`); die vollständige Liste liefert die Logging-Kopie. Mit `PS_STDLIB_ALL`:
**40 Properties + 3 Methoden**.

| Klasse | Anzahl | Ursache |
|---|---|---|
| **Reihenfolge** (Typ wird später registriert) | 19 Properties + 1 Methode | `PopupMenu` an TButton, TCheckBox, TComboBox, TEdit, TGroupBox, TImage, THeader, TListBox, TMemo, TNotebook, TPaintBox, TPanel, TRadioButton, TRadioGroup, TScrollBar, TScrollBox (16), `TForm.Menu`, `.ObjectMenuItem`, `.WindowMenu` (3), Methode `TMenuItem.GetParentMenu`; die Typen kommen erst mit Menus nach Forms/StdCtrls/ExtCtrls |
| geheilt (später erneut registriert) | 3 Properties | `TForm.PopupMenu`, `TField.EditMask`, `.EditMaskPtr` |
| Typ fehlt in einer Unit, die wir schon importieren | 9 Properties | `TIcon` (TForm.Icon, TApplication.Icon), `TTileMode`, `TBiDiMode` (TMenu), `TBasicAction` (TMenuItem.Action), `TFieldKind`, `TFilterOptions`, `TFieldChars`, `TDataSetDesigner` |
| Typ gehört einer Unit, die wir nicht haben | 7 Properties + 2 Methoden | `TCustomImageList`/`TImageIndex` (ImgList: Menu.Images, SubMenuImages, ImageIndex; Methode GetImageList), `TBCD` (FMTBcd: TField.AsBCD, TFMTBCDField.Value, TParam.AsFMTBCD), `TPageSetupDlg` (CommDlg), Methode `ProcessMenuChar(var TWMMenuChar)` (Messages) |
| Klassenreferenz, in PS nicht ausdrückbar | 2 Properties | `TCollection.ItemClass`, `TFieldDef.FieldClass` |

**Reihenfolge-Fix, gemessen**: Vor `SIRegister_Graphics` drei Hüllen anlegen
(`Sender.AddClassN(nil,'TPopupMenu'); ...('TMainMenu'); ...('TMenuItem')`). `AddClassN` verwendet eine Hülle ohne
Vorfahren später wieder, ohne "Duplicate identifier". Ergebnis: 40 → **20 Properties** verloren, alle `PopupMenu`/`Menu`/
`WindowMenu`-Fälle weg (`psdump -DPSFWD`, `dump_fwd.txt`). Die verbliebenen 20 sind die Zeilen 2 bis 5 der Tabelle
(ohne `TForm.PopupMenu`, das nicht mehr verloren geht).

## 4. Machbarkeit: was PascalScript nicht ausdrückt

### 4.1 Probe der Registrierung (`limits.dpr`, gemessen)

| Konstrukt | Registrierung | Folge |
|---|---|---|
| Überladung (2. `AddDelphiFunction` gleichen Namens) | **akzeptiert** | Die Laufzeitseite bindet über den Namen (`RegisterDelphiFunction(@F, 'Name', ...)`); deshalb die Repo-Konvention `DateToStrS` (der Aufruf mehrdeutiger Namen im Script ist nicht gemessen). Importer-Wrapper (`X_P`) kompilieren nicht (Abschnitt 5.3) |
| Default-Parameter (`A: Integer = 5`) | abgelehnt | Parameter ausschreiben oder Überladungen als eigene Namen |
| `array of const`, offene Arrays | akzeptiert | |
| Anonyme Methode (`reference to`) | abgelehnt | nicht importierbar |
| Klassenreferenz (`class of`) | abgelehnt | Properties wie `ItemClass` entfallen |
| Generics (`TArray<Integer>`) | abgelehnt | feste Instanzen als eigene Typen, `TList<T>` nicht importierbar |
| Zeigertyp (`^Integer`) | abgelehnt | `Pointer` als Parameter geht; typisierte Zeiger nicht |
| Record mit Methoden/Operatoren | abgelehnt | nur Felder; Methoden als freie Funktionen |
| Variantenrecord (`case`) | abgelehnt | |
| Aufzählung mit Werten (`eA = 1`) | **abgelehnt** | trifft viele WinAPI- und Curl-Enums, auch der Importer scheitert daran |
| Teilbereichstyp (`1..10`) | abgelehnt | |
| `class function` (statisch) | abgelehnt | `TPath.Combine` etc. nur über Wrapper |
| Record (nur Felder), Set, statisches Array, Methodenzeiger, Prozedurtyp, var/out-Parameter, Pointer/PChar-Parameter, Konstruktor | akzeptiert | |

Anmerkung aus dem Smoke-Test: `LongBool`/`BOOL` ist in PS ein Aufzählungstyp, ein WinAPI-Ergebnis lässt sich nicht
direkt als Bedingung verwenden (`Type mismatch`); als Anweisung aufgerufen funktioniert der Aufruf.

### 4.2 Wie viel davon steckt in den Kandidaten (224 RTL/VCL/DB-Units ohne die 17 vorhandenen, `feasibility.tsv`)

| Konstrukt | Vorkommen | Units mit mindestens einem |
|---|---|---|
| Überladene Routinen/Methoden | 2796 | 98 |
| Default-Parameter | 1141 | 85 |
| Zeigerparameter | 825 | 57 |
| Record-Methoden/Operatoren | 128 (Records) | 30 |
| Klassenreferenzen | 85 | 34 (Legacy-VCL) |
| Generics (Typen+Routinen) | 171 | 18 (fast nur "moderne" RTL) |
| Anonyme Methoden (Typen+Parameter) | 51 | 18 |
| `array of const` | 35 | 11 |

"Moderne" Units (100 Stück) tragen 87 % der Generics und 84 % der Anonymen Methoden; die VCL-Legacy-Units
(124) haben dagegen die Klassenreferenzen (61 von 85). Win32-API-Units (74) sind arm an PS-Hindernissen
(keine Generics), aber zeigerlastig (1823 Zeigerparameter) und für Scripts nur mit kuratierter Auswahl sinnvoll.

## 5. Generator ausprobieren

### 5.1 Zustand des Werkzeugs

* `CMDimp.dpr` bricht sofort mit `EAccessViolation at 00000000` ab: Der Parser ruft `Writeln`/`Readln`
  (Ereignisse), die nur die GUI setzt. Neuer Treiber `impdrv.dpr` setzt beide (`Readln` antwortet mit dem
  Vorgabenamen) und schreibt `uPSI_<Unit>.pas` (SingleUnit = das `uPSI_`-Layout des Repos) samt Log.
* `BigIni.pas` (nur im älteren Fork-Ordner vorhanden, `imp.exe` ist 2024 gebaut) kompiliert unter Delphi 12 nicht:
  `TSectionList.IndexOf(const S: AnsiString)` (jetzt `string`) und `Byte(bufPtr[ix]) :=` (E2064). Zwei Zeilen
  geändert in der Kopie; sonst baut `ParserU` unverändert. Die Kopie liegt außerhalb des Repos.
* Der Parser benutzt den Tokenizer aus `uPSUtils` (`TPSPascalParser`), nicht den Delphi-Compiler. Das
  Eingabe-Delphi muss ihm also genügen. Er ignoriert `{$IFDEF}`; die Eingabe wird deshalb vorgefiltert
  (`passcan.cond_filter`) und Namensräume abgestreift (`System.SysUtils` -> `SysUtils`), sonst steht ein
  Plattformzweig doppelt in der Ausgabe oder `Types`/`Libc` werden verlangt.
* Ausgabe: eine Unit mit `SIRegister_<Class>`/`RIRegister_<Class>`/`RIRegister_<Unit>_Routines` und einer
  `TPSPlugin`-Hülle. Calling Convention stimmt: stdcall-Routinen kommen als `CdStdCall`
  (gemessen am Windows-Auszug), Konstruktoren als `RegisterConstructor`.

### 5.2 Massenlauf (alle Kandidaten, ohne Plattform-/interne Units)

`gen_batch.py` parst und kompiliert (`dcc32 ... -NS... -I<repo> -U<repo>;<out>`) jede erzeugte Unit.
"Vorverarb." = `prep.py` (Feldlisten `A, B: T` aufspalten, `packed` entfernen, qualifizierte Namen, Attribute,
`resourcestring` -> `const`, `strict`, `class var`-Einzeiler, `deprecated/inline/platform`).

| Eingabe | Units | parst | kompiliert |
|---|---|---|---|
| D7-Quellen roh | 259 | 141 (54 %) | 58 (22 %) |
| D7-Quellen + Vorverarb. | 259 | 175 (68 %) | 74 (29 %) |
| D12-Quellen roh | 341 | 106 (31 %) | 66 (19 %) |
| D12-Quellen + Vorverarb. | 341 | 154 (45 %) | 81 (24 %) |
| D12 + Vorverarb., nur die 70 Wellen-Units | 70 | 19 (27 %) | 7 (10 %) |
| D12 + Vorverarb., Units >= 100 Deklarationen, ohne Winapi | 80 | 16 (20 %) | 8 (10 %) |
| D7 + Vorverarb., Units >= 100 Deklarationen, ohne Winapi | 33 | 16 (48 %) | 8 (24 %) |

"Kompiliert" heißt: die erzeugte `uPSI_`-Unit baut allein mit dcc32 gegen die Repo-Units. Das ist eine untere
Schranke für "brauchbar" und eine obere für "richtig": ob die Registrierung zur Laufzeit stimmt, zeigt erst ein Script
(5.4). Der Erfolg ist **nach Deklarationen gewichtet** schlechter als nach Units: von 33 825 Deklarationen der
Nicht-Winapi-Kandidaten liegen 7 615 (23 %) in Units, die parsen, und 2 780 (8 %) in Units, die kompilieren.
Die D7-Zeilen kompilieren gegen die D12-RTL: ein Teil der Fehler ist Versionsdrift (s. 5.5), keine Generatorfehler.

### 5.3 Fehlerklassen

**Parser** (erster Fehler je Unit, D12 + Vorverarb., 187 Fehlschläge; die 13 Zeilen decken 127):

| Anzahl | Meldung | Konstrukt |
|---|---|---|
| 21 | `Expecting 'end' but 'case'` | Variantenrecord |
| 15 + 4 | `Expecting ';' but '<'`, `Expecting '=' but '<'` | Generics |
| 14 | `Expecting ',' but '='` | Aufzählung mit Werten (`eA = 1`) |
| 12 | `Expecting ';' but 'STDCALL'` | Direktive hinter Prozedurtyp/external |
| 11 | `Unknown keyword 'type'` | verschachtelte `type`-Blöcke in Klassen (`private type`) |
| 9 | `Expecting ';' but '['` | Attribute/GUID-Syntax |
| 7 | `Expecting ';' but 'DEPRECATED'` | Direktive an Typdeklaration (die Vorverarbeitung erfasst nur Routinen) |
| 7 | `Found 'function' instead of ['GUID-string']` | Interface-Deklarationen |
| 6 | `Expecting 'end' but 'private'` | Record mit Sichtbarkeit/Methoden |
| 6 | `Expecting 'Identifier' but End Of File` | nicht untersucht |
| 5 | `Expecting ';' but 'to'` | `reference to` (anonyme Methode) |
| 5 | `Unknown keyword 'const'` | `const` im Klassenkörper |
| 5 | `class must be followed by "function" or "procedure"` | `class var`/`class property`/`class operator` |

Im D7-Pfad (84 Fehlschläge) führen `STDCALL` (18), Variantenrecords (13), `[` (9) und Teilbereiche (`Expecting ';' but '..'`, 5).
Durch die Vorverarbeitung behoben (gemessen am Gewinn von 106 auf 154 geparste D12-Units): `packed record` (im D7-Lauf 35 Fälle),
Feldlisten `Left, Top: Longint`, qualifizierte Namen (`System.PLongint`, `UITypes.TImageIndex`: 16 Fälle), `resourcestring`.

**Erzeugter Code** (Compilerfehler der geparsten Units, D12 + Vorverarb.; Meldungen aus `dcc.txt`, Codes je Unit in `result.tsv`):

* **E2003 (155 Meldungen)**: In 11 erzeugten Units steht `ParserU.<Routine>(...)` (186 Stellen) statt
  `<Quellunit>.<Routine>(...)`: Wrapper für überladene Routinen tragen den Namen der Generator-Unit
  (Ursache nicht geklärt; `ParserU.pas:1612` setzt dort `UnitName` ein).
* **E2254 (113) / E2267 (74)**: Die Überladungs-Wrapper `<Klasse><Name>_P` werden mehrfach gleichnamig deklariert, ohne
  `overload`. Die Konvention ist also kaputt, nicht nur unbequem.
* E2066 (56) / E2010 (54) / E2005 (52): abgeschnittene Deklarationen, Typunverträglichkeiten (u. a. Enums mit Werten),
  Namen, die keine Typen sind.
* F2613 (30): Verweis auf Units, die nicht im Suchpfad liegen (Abhängigkeiten, keine Defekte).
* E2362 (3 Units): Zugriff auf protected-Member (`@TWideStrings.Error`): der Importer registriert, was Delphi verbirgt.

**Laufzeit** (nach erfolgreicher Kompilierung): `TEvent`/`TSimpleEvent` (SyncObjs) stürzen beim ersten Aufruf ab
(`EAccessViolation at 000002E2`, Segmentation fault); `TCriticalSection` läuft. Der D7-Quelltext deklariert
`WaitFor` nicht-virtuell, Delphi 12 virtuell/überladen; `@TEvent.WaitFor` ergibt die falsche Adresse. Der
Konstruktor `TEvent.Create(PSecurityAttributes ...)` ist **still** weg (unbekannter Typ -> `RegisterMethod` gibt False):
das Script scheitert mit `Invalid number of parameters`.

### 5.4 Tiefenversuch an acht Units

Eingabe D12 + Vorverarb., danach `droploop.py` (löscht die Deklaration an der Fehlerstelle und versucht neu; die
gelöschten Deklarationen entsprechen genau der Handarbeit, die bleibt).

| Unit | direkt | nach Vorverarb. | Drop-Loop | erzeugte Unit kompiliert | Script |
|---|---|---|---|---|---|
| Masks | parst nicht (`private type`) | nein | **4 Deklarationen** (der verschachtelte Typblock) | ja | `MatchesMask`, `TMask.Create/Matches`: **5 von 5 grün** |
| Windows (Auszug: 10 stdcall-Routinen + 2 Records, von Hand geschrieben) | nein (Feldliste `Left, Top: Longint`) | ja | 0 | ja, nachdem `uses WinExcerpt` durch `Windows` ersetzt ist | GetTickCount/Sleep/MulDiv/GetCursorPos(var TPoint): **4 von 4 grün**; `GetWindowRect` mit `var TRect`: `Type mismatch` (vermutlich zweite TRect-Registrierung, nicht bestätigt) |
| Contnrs | nein (D7: Feldliste; D12: `TList.TDirection`) | D7 ja, D12 nein | 9 Deklarationen (alle mit `TList.TDirection`) | nein: E2267 (Wrapper ohne `overload`) | nicht ausgeführt |
| Grids | nein | nein | 2 | nein: E2010 | nicht ausgeführt |
| ComCtrls (31 690 Eingabezeilen) | nein | nein | 13 | nein: E2003, E2010, E2250, E2254, E2267, E2362 | nicht ausgeführt |
| SyncObjs, D7-Quelle | ja | ja | 0 | ja | `TCriticalSection` grün; `TEvent`/`TSimpleEvent` Absturz, 4-Arg-`TEvent.Create` fehlt |
| SyncObjs, D12-Quelle | nein | nein | 80 (Limit erreicht) | nein: E2003, E2008, E2029, E2254, E2267 | |
| Types | nein (Generics, `TArray<T>`, Record-Helper) | nein | parst auch nach 80 Löschungen nicht | | |
| System.IOUtils | nein | nein | parst auch nach 80 Löschungen nicht (`class var`, `const` in Klassen, Records) | | |
| Windows.pas komplett | nein | nein | parst auch nach 80 Löschungen nicht (Enums mit Werten, Variantenrecords, Records mit Methoden) | | |

Ausgaben dieser Läufe: `side-session-notes/.../importgap-data/` (erzeugte Units, `droploop_*.json`, `smoke/*.ps`).

### 5.5 Bewertung

* **Was direkt funktioniert**: flache Klassen ohne Überladung, Konstanten, stdcall-Routinen, Records ohne Methoden
  (Masks, MaskUtils, Printers, Clipbrd, DBActns ... 58 D7-Units kompilieren ohne Eingriff). Das sind meist kleine
  Units; bei Units >= 100 Deklarationen gelingt es in 10 % der Fälle.
* **Wie viel Handarbeit bleibt**: 127 von 187 Parser-Abbrüchen (68 %) entfallen auf die 13 Konstrukte der Tabelle 5.3;
  jede Behebung ist eine Grammarerweiterung in `ParserU` (2 550 Zeilen) oder eine weitere Vorverarbeitungsregel.
  Danach bleiben die Überladungs-Wrapper (Defekt im Generator) und die Versionsdrift (virtuell/überladen, `protected`)
  von Hand. Eine Vorverarbeitung hat nur begrenzte Wirkung (D12: 106 -> 154 geparste Units), weil die verbleibenden
  Konstrukte (Variantenrecords, Generics, Enums mit Werten, `class var`) nicht umformbar sind, ohne Mitglieder zu verlieren.
* **Gegenprobe**: `passcan.py` liest alle 439 Units ohne Ausnahme (Richtigkeit bei Details nicht belegt). Ein neuer
  Generator auf dieser Modellbasis wäre robuster, müsste aber Typ-Normalisierung, Überladungsbenennung und das
  Aufrufkonventionswissen von ParserU nachbauen. Empfehlung: erst `ParserU` an den 13 Klassen nachziehen und mit
  `gen_batch.py` messen (Gate: >= 60 % Parsererfolg bei Units >= 100 Deklarationen), erst dann Welle 2 mit dem Generator.
* **Delphi-7-Grenzen**: Das Werkzeug selbst stammt aus der D7-Zeit (alter Tokenizer, `BigIni` mit
  `IndexOf(const S: AnsiString)`); mit D7 gebaut habe ich es nicht. Der Generator-Output hängt von `uPSComponent`. D7-Quellen als Eingabe liefern eine D7-API (SyncObjs ohne `TryEnter`, abweichende
  Virtualität) - für Delphi >= 2009 importieren, immer gegen den jüngsten Quelltext, und fehlende Member mit
  `{$IF CompilerVersion >= N}` oder `{$IF Declared(...)}` schützen (wie `uPSC_SysUtils` es tut). `dcc32` D7 hängt
  bei langen Pfaden (siehe `Delphi_Eigenheiten.md`): lokale Kopie im cwd. Nicht in D7 vorhanden: IOUtils, JSON, Hash,
  RegularExpressions, NetEncoding, Zip, TimeSpan, Diagnostics, Character, UITypes, Threading, Rtti, Generics (Abschnitt 2.3).

## 6. Stufenplan

Reihenfolge ergibt sich aus Abhängigkeiten und Nutzen; "wie" = `gen` Importer plausibel, `wrap` handgeschriebener
flacher Wrapper (Records/Klassenmethoden/Generics/Überladungen), `hand` handgeschriebene Registrierung.
Schätzung des Aufwands (nicht gemessen): `gen`-Units 0,5 bis 1 Tag je 5 kleine Units nach Parser-Nachzug,
`wrap` 0,5 bis 1,5 Tage je Unit, Parser-Nachzug einmalig ~1 Woche.

### Welle 1: RTL ohne UI (`PS_STDLIB_RTLEXT` für D7-fähige, `PS_STDLIB_MODERN` für >= D2010) - 19 Units, 2 669 Deklarationen

| Unit | wie | Deklarationen | Anmerkung |
|---|---|---|---|
| Types | hand | 476 | TPoint/TRect gibt es in `uPSC_std`; TArray-Aliase, Record-Methoden von Hand |
| Variants | gen | 191 | Routinen (VarToStr, VarArrayCreate ...) |
| Contnrs | gen | 95 | TObjectList, TComponentList, TClassList, TStack, TQueue |
| Masks, MaskUtils | gen | 15 + 33 | Masks End-to-End bewiesen |
| UITypes | gen | 380 | Konstanten/Enums (mr*, mb*, TMsgDlgBtn) |
| ConvUtils, StdConvs | gen | 63 + 66 | `Convert()`, `cu*` |
| WideStrUtils | gen | 45 | |
| Character | wrap | 200 | `TCharacter.IsDigit` -> flaches `IsDigit` |
| TimeSpan, Diagnostics | wrap | 48 + 13 | TStopwatch (Record mit `StartNew`) |
| **System.IOUtils** | wrap | 201 (Plan 150) | TPath/TFile/TDirectory -> `PathCombine`, `FileReadAllText` ... |
| **System.JSON** | wrap | 269 (Plan 200) | Generics/anonyme Methoden fallen weg |
| **System.NetEncoding** | wrap | 52 | `Base64Encode/Decode`, `URLEncode` |
| **System.Hash** | wrap | 117 | `MD5String`, `SHA256File` ... |
| **System.RegularExpressions** | wrap | 70 | `RegExMatch`, `RegExReplace`, TMatch, TGroup |
| Zip, ZLib | gen | 141, 314 | TZipFile, TZCompressionStream |

**Top-10 der Welle** (Nutzen im Script x Machbarkeit): Contnrs, Types, Variants, Masks(+MaskUtils), UITypes, IOUtils, JSON,
NetEncoding, Hash, RegularExpressions.

### Welle 2: VCL-Ergänzung und Threads (`PS_STDLIB_VCLEXT`, `PS_STDLIB_THREADS`) - 27 Units, 5 067 Deklarationen

Zuerst ImgList, ActnList (schließen `TCustomImageList`/`TBasicAction` für Menus), dann ComCtrls (83 Klassen, 2 188
Deklarationen), Grids, Mask (liegt in `ThirdParty`), CheckLst, Clipbrd, Printers, ExtDlgs, FileCtrl, Spin, Gauges, Tabs, TabNotBk, ValEdit,
ColorGrd, Calendar, ToolWin, AppEvnts, ButtonGroup, CategoryButtons, jpeg, pngimage, GIFImg, WinXCtrls, Themes (wrap),
SyncObjs (wrap: `TEvent`-Familie von Hand). Voraussetzung: Parser-Nachzug (5.5).

### Welle 3: WinAPI, kuratiert (`PS_STDLIB_WINAPI`) - 12 Units, geplant 4 672 Deklarationen

Messages (WM_*, Records), ShellAPI, ShlObj (nur `SHGetFolderPath`/CSIDL), TlHelp32, PsAPI, WinSvc, WinInet, WinSock,
MMSystem, CommDlg, ActiveX (nur `CoInitialize`, OleVariant) und ein **kuratierter** Windows-Auszug (ca. 600 von 16 779
Deklarationen). Aus dem Script ist der DLL-Import (`uPSC_dll`) schon möglich; die Beipack-Units liefern die Typen und
Konstanten (RECT, POINT, WM_*, MB_*), die man dort sonst selbst deklariert. Enums mit Werten sind ein bekanntes Hindernis.

### Welle 4: Datenbank (`PS_STDLIB_DB2`) - 9 Units, 2 113 Deklarationen

FMTBcd (beseitigt die TBCD-Verluste von DB), SqlTimSt, DBCommon, DBCtrls, DBGrids, DBClient, Provider, ADODB, DBCGrids.

### Welle 5: optional (`PS_STDLIB_NET`) - 3 Units, 703 Deklarationen

ScktComp (TClientSocket/TServerSocket), Net.URLClient und Net.HttpClient (Interfaces + anonyme Methoden: `hand`).

### 6.1 Abhängigkeitsreihenfolge

Std -> Classes -> DateUtils -> SysUtils -> Math/StrUtils -> (Types, Variants, Contnrs, Masks, UITypes ...) -> Graphics ->
**ImgList, ActnList** -> Controls -> Forms -> Menus -> StdCtrls -> ExtCtrls -> Buttons -> Dialogs -> ComCtrls -> Grids ...
-> DB -> FMTBcd -> DBCtrls/ADODB. Die Einfügungen ImgList und ActnList vor Menus schließen vier der verbliebenen
Property-Verluste (`Images`, `SubMenuImages`, `ImageIndex`, `Action`); `TBCD` braucht FMTBcd vor DB.

### 6.2 Was bewusst wegbleibt

| Auslassung | Grund |
|---|---|
| rtl/android, ios, osx, linux, posix (~200 Units) | Windows-Scripting |
| Direct3D, DXGI, WIC, WinRT, Vulkan, OpenGL, Sensors, Bluetooth, Beacon, Notification (61+ Units) | GPU-/Geräte-APIs, Zeiger/COM, kein Script-Nutzen |
| Generics.Collections/Defaults | Generics nicht ausdrückbar; bei Bedarf feste Instanzen |
| Rtti, TypInfo, ObjAuto | RTTI-Objekte; die Engine hat `AddType(PTypeInfo)` |
| Threading, Messaging | `TTask`/`TParallel` brauchen anonyme Methoden und Generics |
| `*Consts`, SysConst, RTLConsts, StrHlpr | nur Resourcestrings |
| Odbc, Sqlite, Curl, Crtl, ZLib-Rohschnittstelle | C-Zeiger-APIs; aus dem Script per DLL-Import |
| StyleAPI, SysStyles, StyleBitmap, Direct2D, Skia | 296 Default-Parameter, VCL-intern/Plattform |
| OleDB, ADOInt, msxml, InternetExplorer, ShlObj-Interfaces | 70 bis 277 COM-Interfaces je Unit; `ComObj` mit Late Binding |
| Gestures, Keyboard, JumpList, Taskbar | Touch-/Shell-Infrastruktur |

### 6.3 Volumen

* 70 Units, ~15 200 Deklarationen -> ~59 000 erzeugte Zeilen (3,85 Zeilen/Deklaration, Median der kompilierbaren
  Generator-Ausgaben, 54 Units); mit der Handschrift des Repos (4,9 Zeilen je registriertem Eintrag) ~75 000 Zeilen.
  Zum Vergleich: die 17 vorhandenen Units sind 17 391 Zeilen (ohne SynEdit).
* Dateien: 70 im `uPSI_`-Layout, 140 im `uPSC_`/`uPSR_`-Layout. Dazu Defines in `PascalScript.inc` und je Welle
  Zweige in `uPSStdLib.pas`.

### 6.4 Defines

`PS_STDLIB_RTLEXT` (Welle 1 ab D7), `PS_STDLIB_MODERN` (>= D2010, Guard `CompilerVersion`), `PS_STDLIB_THREADS`,
`PS_STDLIB_VCLEXT`, `PS_STDLIB_WINAPI`, `PS_STDLIB_DB2`, `PS_STDLIB_NET`; `PS_STDLIB_ALL` zieht alle mit. Wie bisher bleibt der
RTL-Kern immer eingebaut und alles mit VCL/Plattform opt-in.

### 6.5 Ändert das die Registrierungsreihenfolge in `uPSStdLib.pas`?

Ja, an drei Stellen:

1. **Einfügungen vor Menus** (ImgList, ActnList) und **Hüllen vor Graphics** (PopupMenu, MainMenu, MenuItem) in
   `StdLibRegisterCompiletime` ändern die Reihenfolge der vorhandenen Aufrufe nicht, nur ihre Nachbarschaft. Neue
   Zeilen am richtigen Platz reichen.
2. **`StdLibRegisterUses` wächst quadratisch**: jeder Zweig wiederholt seine Abhängigkeiten (`SIRegister_Graphics`,
   `_Controls`, `_Forms` ... in acht Zweigen). Ein zweiter Aufruf desselben `SIRegister_*` verdoppelt die Mitglieder
   ohne Fehler (gemessen an `SIRegister_Classes`: `TStrings` 37 -> 74 Einträge; für Graphics/Controls nicht gemessen).
   Mit 70 weiteren Units ist eine Abhängigkeitstabelle mit "bereits registriert"-Liste je Compiler nötig
   (`TPSPascalCompiler.ID` ist als Schlüssel frei).
3. **Fehler im Ist-Zustand**: `StdLibRegisterUses` registriert `SIRegister_Std` nicht. Probe (`dupuses.dpr`) ohne
   Host-Aufruf: `uses Classes;`, `uses Controls;` und die fünf Kombinationen mit Classes scheitern (7 von 9 Scripten) mit
   `Unable to register type TNotifyEvent`/`TMouseEvent`; mit `SIRegister_Std(Sender)` im Host laufen alle neun.
   Der Header von `uPSStdLib.pas` erwähnt das nicht. Nicht geändert (diese Session schreibt nur Doku und Skripte).

## 7. Nicht verifiziert

* Laufzeitseite (`uPSR_*`): nur die Compile-Seite wurde gezählt, `RIRegister_*` nicht.
* Delphi 7 und FPC: nichts gebaut; die D7-Aussagen stützen sich auf den D7-Quellordner, Skripte und Notizen.
* Die Zuordnung "Delphi-Klasse -> Unit" und die Mitgliedszahlen sind Namensvergleiche; eine gleichnamige Methode mit
  anderer Signatur zählt als registriert.
* Ursache des `ParserU.`-Qualifiers in den Wrappern, der `TEvent`-Abstürze (Hypothese: Virtualität/Überladung) und der
  `TRect`-Doppelregistrierung beim Windows-Auszug sind nicht bestätigt.
* Einführungsversion der modernen Units nur als Klammer (D2009 < x <= D10): D2010 bis XE8 nicht installiert.
* Nur drei Units wurden bis zum Script-Lauf gebracht (Masks, SyncObjs, Windows-Auszug); Contnrs, Grids, ComCtrls
  scheitern vorher an erzeugten Defekten. Der Windows-Auszug ist von Hand geschrieben, keine Delphi-Quelle.
* Aufwandszahlen in Abschnitt 6 sind Schätzungen, nicht gemessen.
* Nicht untersucht: FMX, FireDAC, DataSnap, DBX, REST, Indy, `data/cloud`, `data/ems`.
* Der Generator wurde nur gegen Delphi 12.3 kompiliert, nicht gegen Delphi 7/2009 oder FPC.

## 8. Reproduktion

Alle Pfade relativ zu `TestCases/tools/importgap/`; Ausgaben gehören in ein Verzeichnis außerhalb des Repos.
Unter Git Bash für `dcc32` vorher `MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*'` setzen, sonst werden `-E`/`-N0`-Pfade
verbogen (`F2039`, `C:C:/Program Files/Git/...`).

```
python inventory.py <out>                      # Inventar + d12_scan.json (passcan über 439 Units)
python make_loss_copy.py <lossdir>             # patchte Kopie von uPSCompiler.pas + uPSLoss.pas
dcc32 -B -Q "-NSSystem.Win;Winapi;System;Vcl;Data" -DPSLOSS;PS_STDLIB_VCL;PS_STDLIB_DB;PS_STDLIB_COMOBJ;PS_STDLIB_REGISTRY;PS_STDLIB_INIFILES -I<repo> -U<lossdir>;<repo> psdump.dpr
psdump.exe dump_loss.txt                       # ohne -DPSLOSS und -U<lossdir>: dump_stock.txt; mit -DPSFWD: Hüllen-Experiment
python depth.py <out>/d12_scan.json dump_stock.txt dump_loss.txt <out2>      # Tiefentabelle, Verlustklassen
python feasibility.py <out>/d12_scan.json <out>/inventory.tsv <out3> d12prep=<gen>/d12/result.tsv ...
python waves.py <out3>/feasibility.tsv         # Wellentabellen
# Generator: Importer-Quellen (ParserU, ParserUtils, bigini mit 2 Reparaturen) + impdrv.dpr bauen, dann
python gen_batch.py <work> d12|d7 <impdrv.exe> <repo> <out>/d12_scan.json [Units]   # PREP=all setzt prep.py ein
python droploop.py <work> <impdrv.exe> <repo> <out>/d12_scan.json Masks Contnrs ...
dcc32 ... -DSMOKE_MASKS smoke.dpr; smoke.exe masks.ps
dcc32 ... limits.dpr; dcc32 ... -DPS_STDLIB_VCL;HOST_STD dupuses.dpr
```

## Anhang A: Einzelwerte der geplanten Units

Erzeugt mit `python waves.py <feasibility.tsv> detail`. "decls" = Konstanten + Typen + Routinen + öffentliche
Mitglieder der Delphi-12.3-Unit; "win" = die Unit nutzt Windows/Winapi, ist also nur unter Windows sinnvoll
(fast alle VCL-Units); "first" = erster der installierten Compiler (D7, 2009, 10, 10.1 ...) mit `.dcu` der Unit;
"missing importers" = Interface-`uses` der Unit, die wir noch nicht importieren (nur relevant, wenn deren Typen in
öffentlichen Signaturen stehen; `windows`/`messages` sind meist nur Implementierungs-Abhängigkeiten); die letzte
Spalte zählt Generics/anonyme Methoden/Record-Methoden/Klassenreferenzen/Default-Parameter/Überladungen
(Konstrukte aus Abschnitt 4.1).


#### Welle 1  (PS_STDLIB_RTLEXT / _MODERN)

| unit | how | decls | win | first | missing importers (deps) | gen/anon/recm/cref/defp/ovl |
|---|---|---|---|---|---|---|
| Types | hand | 476 |  | D7 |  | 4/0/7/1/19/125 |
| Variants | gen | 191 |  | D7 | types | 0/0/1/1/2/18 |
| Contnrs | gen | 95 |  | D7 |  | 0/0/0/0/3/6 |
| Masks | gen | 15 |  | D7 |  | 0/0/0/0/0/0 |
| MaskUtils | gen | 33 |  | D7 |  | 0/0/0/0/0/0 |
| UITypes | gen | 380 |  | D10 |  | 0/0/2/0/1/5 |
| ConvUtils | gen | 63 | Y | D7 | types, windows | 0/0/0/0/0/17 |
| StdConvs | gen | 66 |  | D7 | convutils | 0/0/0/0/0/0 |
| WideStrUtils | gen | 45 | Y | D7 | windows | 0/0/0/0/3/2 |
| Character | wrap | 200 |  | D2009 |  | 0/0/1/0/0/188 |
| TimeSpan | wrap | 48 |  | D10 |  | 0/0/1/0/0/13 |
| Diagnostics | wrap | 13 |  | D10 | timespan | 0/0/1/0/0/0 |
| IOUtils | wrap | 201 (plan 150) | Y | D10 | activex, generics.collections, knownfolders, masks, rtlconsts, shlobj, types, windows | 4/2/3/0/11/73 |
| JSON | wrap | 269 (plan 200) |  | D10 | generics.collections, rtti, typinfo | 8/5/1/0/14/90 |
| NetEncoding | wrap | 52 |  | D10 |  | 0/0/0/0/7/27 |
| Hash | wrap | 117 |  | D10 |  | 0/0/7/0/25/59 |
| RegularExpressions | wrap | 70 |  | D10 | regularexpressionscore | 0/0/5/0/3/28 |
| Zip | gen | 141 |  | D10 | generics.collections, ioutils | 0/2/1/0/14/26 |
| ZLib | gen | 314 |  | D7 |  | 0/0/0/0/8/25 |

Wave 1: 19 units, 2669 declarations, ~10275 generated lines

#### Welle 2  (PS_STDLIB_THREADS / _VCLEXT)

| unit | how | decls | win | first | missing importers (deps) | gen/anon/recm/cref/defp/ovl |
|---|---|---|---|---|---|---|
| SyncObjs | wrap | 191 | Y | D7 | messages, rtlconsts, timespan, types, windows | 3/0/3/0/23/84 |
| ImgList | gen | 82 | Y | D7 | commctrl, imagelist, uitypes, windows | 0/0/0/0/7/8 |
| ActnList | gen | 45 |  | D7 | actions, imglist, messages, uitypes | 0/0/0/1/0/0 |
| ComCtrls | gen | 2188 | Y | D7 | commctrl, graphutil, imglist, listactns, messages, richedit, shlobj, themes, toolwin, uitypes, windows | 0/0/0/11/18/73 |
| Grids | gen | 194 | Y | D7 | mask, messages, types, uitypes, variants, windows | 0/0/0/0/0/8 |
| CheckLst | gen | 91 | Y | D7 | messages, windows | 0/0/0/0/1/4 |
| Clipbrd | gen | 19 | Y | D7 | messages, windows | 0/0/0/0/0/0 |
| Printers | gen | 37 | Y | D7 | uitypes, windows, winspool | 0/0/0/0/0/0 |
| ExtDlgs | gen | 15 | Y | D7 | consts, messages, shlobj, windows | 0/0/0/0/0/0 |
| Mask | gen | 78 | Y | D7 | maskutils, messages, windows | 0/0/0/0/0/0 |
| Spin | gen | 93 | Y | D7 | messages, windows | 0/0/0/0/0/0 |
| Gauges | gen | 25 | Y | D7 | messages, windows | 0/0/0/0/0/0 |
| Tabs | gen | 104 | Y | D7 | comctrls, generics.collections, generics.defaults, imglist, messages, themes, windows | 0/0/1/0/2/3 |
| TabNotBk | gen | 48 | Y | D7 | comctrls, messages, windows | 0/0/0/0/0/0 |
| ValEdit | gen | 123 | Y | D7 | grids, messages, variants, windows | 0/0/0/0/3/0 |
| ColorGrd | gen | 49 | Y | D7 | messages, windows | 0/0/0/0/0/0 |
| Calendar | gen | 52 | Y | D7 | grids, messages, windows | 0/0/0/0/0/0 |
| ToolWin | gen | 13 | Y | D7 | messages, windows | 0/0/0/0/0/0 |
| AppEvnts | gen | 23 | Y | D7 | messages, windows | 0/0/0/0/0/0 |
| FileCtrl | gen | 274 | Y | D7 | messages, windows | 0/0/0/0/2/3 |
| ButtonGroup | gen | 105 | Y | D7 | categorybuttons, imglist, messages, windows | 0/0/0/2/0/4 |
| CategoryButtons | gen | 206 | Y | D7 | actnlist, graphutil, imglist, messages, themes, uitypes, windows | 0/0/0/5/6/5 |
| jpeg | gen | 36 | Y | D7 | windows | 0/0/0/0/0/0 |
| pngimage | gen | 213 | Y | D2009 | pnglang, windows, zlib | 0/0/0/1/0/0 |
| GIFImg | gen | 376 | Y | D2009 | windows | 0/0/0/3/1/2 |
| Themes | wrap | 681 (plan 60) | Y | D7 | commctrl, generics.collections, graphutil, messages, uxtheme, windows | 0/0/4/5/65/143 |
| WinXCtrls | gen | 327 | Y | D10 | imagecollection, messages, pngimage, virtualimagelist, windows | 0/0/0/1/0/4 |

Wave 2: 27 units, 5067 declarations, ~19507 generated lines

#### Welle 3  (PS_STDLIB_WINAPI)

| unit | how | decls | win | first | missing importers (deps) | gen/anon/recm/cref/defp/ovl |
|---|---|---|---|---|---|---|
| Messages | gen | 1251 | Y | D7 | windows | 0/0/0/0/1/0 |
| ShellAPI | wrap | 678 (plan 200) | Y | D7 | ipexport, windows, winsock2 | 0/0/4/0/0/0 |
| ShlObj | wrap | 5002 (plan 300) | Y | D7 | activex, commctrl, messages, msxmlintf, objectarray, propsys, regstr, shellapi, urlmon, windows, wininet | 0/1/2/0/0/4 |
| TlHelp32 | gen | 157 | Y | D7 | windows | 0/0/0/0/0/0 |
| PsAPI | gen | 94 | Y | D7 | windows | 0/0/0/0/0/0 |
| WinSvc | gen | 566 | Y | D7 | windows | 0/0/1/0/0/6 |
| WinInet | gen | 1188 (plan 300) | Y | D7 | windows | 0/0/0/0/0/6 |
| WinSock | gen | 205 | Y | D7 | windows | 0/0/1/0/0/0 |
| MMSystem | gen | 2016 (plan 300) | Y | D7 | windows | 0/0/0/0/0/0 |
| CommDlg | gen | 549 | Y | D7 | messages, shlobj, windows | 0/0/0/0/0/0 |
| Windows | wrap | 16779 (plan 600) | Y | D7 | types, uitypes | 0/6/4/0/1/265 |
| ActiveX | wrap | 3094 (plan 150) | Y | D7 | messages, types, windows | 0/0/1/0/0/4 |

Wave 3: 12 units, 4672 declarations, ~17987 generated lines

#### Welle 4  (PS_STDLIB_DB2)

| unit | how | decls | win | first | missing importers (deps) | gen/anon/recm/cref/defp/ovl |
|---|---|---|---|---|---|---|
| FMTBcd | wrap | 81 |  | D7 |  | 0/0/1/0/3/30 |
| SqlTimSt | gen | 66 |  | D7 | variants | 0/0/0/0/1/26 |
| DBCommon | gen | 59 |  | D7 | sqltimst, variants | 0/0/0/0/3/4 |
| DBCtrls | gen | 860 | Y | D7 | comctrls, generics.collections, imagecollection, imglist, mask, messages, richedit, variants, windows | 0/0/0/0/0/10 |
| DBGrids | gen | 189 | Y | D7 | dbctrls, grids, imagecollection, imglist, messages, variants, virtualimagelist, windows | 0/0/0/1/1/4 |
| DBClient | gen | 257 |  | D7 | dbcommon, dbcommontypes, dsintf, generics.collections, midas, sqltimst, variants | 0/0/0/0/11/39 |
| Provider | gen | 171 |  | D7 | activex, dbclient, dsintf, generics.collections, midas, sqltimst, types, variants | 0/1/0/0/6/14 |
| ADODB | gen | 358 | Y | D7 | activex, adoint, generics.collections, oledb, types, typinfo, variants, windows | 0/0/0/0/18/28 |
| DBCGrids | gen | 72 | Y | D7 | messages, windows | 0/0/0/0/0/4 |

Wave 4: 9 units, 2113 declarations, ~8135 generated lines

#### Welle 5  (PS_STDLIB_NET (optional))

| unit | how | decls | win | first | missing importers (deps) | gen/anon/recm/cref/defp/ovl |
|---|---|---|---|---|---|---|
| ScktComp | gen | 170 | Y | D7 | messages, syncobjs, windows, winsock | 0/0/0/0/2/2 |
| Net.URLClient | hand | 244 |  | D10 | generics.collections, generics.defaults, net.mime, types | 0/4/6/1/21/45 |
| Net.HttpClient | hand | 289 |  | D10 | generics.collections, net.mime, net.urlclient, types | 0/3/1/0/78/85 |

Wave 5: 3 units, 703 declarations, ~2706 generated lines

TOTAL: 70 units, 15224 declarations, ~58612 lines
