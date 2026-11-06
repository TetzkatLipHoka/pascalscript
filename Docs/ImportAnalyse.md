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
* **Empfehlung** (Abschnitt 5.6): kein Weiterflicken von `ParserU`, sondern **Neubau in drei Schichten** (Quellleser, Versionsmodell mit
  Guards, Erzeuger für `uPSC_x`/`uPSR_x` aus einem Modell), ca. 5 Wochen (Schätzung); `ParserU` bleibt Notbehelf für einfache Units, der
  Messkopf `gen_batch.py` ist die Abnahme. Bis dahin und für die Welle-1-Units mit Klassenmethoden/Records (IOUtils, Hash, RegEx,
  NetEncoding, JSON) flache Wrapper von Hand (`PathCombine`, `MD5String` ...), wie `DateToStrS` es vorgemacht hat; ob statische
  Klassenaufrufe stattdessen ein Engine-Feature werden, ist die erste Entscheidung (4.3, Frage 1).
* **Aufwand/Volumen** (Abschnitt 6): 70 Units in 5 Wellen, ~15 200 Deklarationen, ~59 000 Zeilen
  (Schätzung 3,85 Zeilen je Deklaration aus der Generator-Messung; die Handschrift im Repo liegt bei 4,9),
  70 Dateien im `uPSI_`-Layout (140 im `uPSC_`/`uPSR_`-Layout).
* **Nebenbefund `uPSStdLib`**: `StdLibRegisterUses` scheitert bei `uses Classes;`, `uses Controls;` usw.
  (`Unable to register type TNotifyEvent`), wenn der Host nicht vorher `SIRegister_Std` aufgerufen hat
  (7 von 9 Probe-Scripten, Abschnitt 6.5). Mit `SIRegister_Std` laufen alle 9.
* **Registriert ist nicht gleich funktioniert** (Abschnitt 3.4): 241 von 599 Routinen-Einträgen der Runtime-Dateien nehmen
  `@Name` einer überladenen Routine (40 %); gemessen zeigt `DateToStrS` auf Win32 einen leeren String und auf Win64 die
  Standardformate. Typisierter Wrapper oder typisierte Prozedurvariable lösen das (beide bestanden, Abschnitt 3.4).
  Zusätzlich gibt es nach `RegisterDateTimeLibrary_C` + `RegisterSysUtilsLibrary_C` **zwei verschiedene Typen
  `TFormatSettings`** (wahrscheinliche Ursache der offenen `Type mismatch`-Fälle) und 8 Namen mit falscher Versions-Guard.
* **Versionsspannen aus den Originalquellen D7 bis 13.2** (Abschnitt 2.4): 532 Unit-Namen; 259 gibt es seit D7, 182 erst ab D10
  (Bereich D2010 bis XE8 nicht installiert, also nur als Klammer messbar). Versions-Guards für eine Datei je Unit lassen sich
  aus den Quellen ableiten (Prototyp `deriveguards.py`). Prüfung der von Hand gepflegten Guards in SysUtils/DateUtils/Math/
  StrUtils: 87 Namen sind auf allen installierten Compilern richtig, 8 sind unsicher (würden D10/10.1/10.2 brechen, aus den
  Quellen bestätigt), 10 zu eng, 294 haben `Declared()` und sind damit Sache des Compilers.
* **TMS-Material inhaltlich** (Abschnitt 2.5): deckt mehr Klassen und Routinen ab als wir (z. B. Classes 55 von 77 Klassen
  gegen 15, SysUtils 247 von 319 Routinen gegen 221), verzichtet aber auf Überladungen (0 doppelt registrierte Namen in
  9 Ordnern) und liefert 720 Dateien für 263 Units (2,7-fach, keine zwei byte-gleich).
* **Generator: Überholen oder Neubau** (Abschnitt 5.6): `ParserU` vermischt Parsen und Ausgabe (kein Zwischenmodell), die
  Ausgabe ist an zentralen Stellen fehlerhaft (die `_P`-Überladungswrapper werden erzeugt, aber nie benutzt). Empfohlen wird
  ein Neubau mit Quellleser + Versions-Modell + Erzeuger auf der gemessen tragfähigen Scan-Basis (99,8 % Übereinstimmung mit
  der Compiler-RTTI); 3 bis 5 Prototyp-Units sind genannt.
* **PascalScript-Grenzen einzeln** (Abschnitt 4.3): 18 Merkmale mit Häufigkeit, Einordnung (entfällt / Wrapper / Engine-
  Kandidat) und Ansatzpunkt; Entscheidungsvorlage und offene Fragen am Ende des Abschnitts.

## 1. Methode und Genauigkeit

| Messung | Werkzeug | Exakt? |
|---|---|---|
| Was ist im Compiler registriert (Typen, Klassen, Methoden, Properties, Routinen, Konstanten) | `psdump.dpr`: ruft die `SIRegister_*`-Schritte nacheinander auf und diffed den Compilerzustand | ja, liest den echten Compiler (nur Compile-Seite; `uPSR_*` nicht gezählt) |
| Stille Verluste | `make_loss_copy.py`: Kopie von `uPSCompiler.pas` **außerhalb** des Repos mit Logging in `RegisterProperty` und `RegisterMethod` | ja; Repo-Datei unverändert |
| Was deklariert die Delphi-Unit öffentlich | `passcan.py`: Token-Scanner über die Interface-Section (Delphi 12.3-Quellen), feste Win32-Defines | **Näherung** (s. u.) |
| Unit-Existenz je Compiler | `*.dcu` in `lib` von D7, 2009, 10, 10.1 ... 13.2 | ja für die 10 installierten Compiler |
| TMS-Namen | nur Dateinamen je Versionsordner, `ap_` abgestreift; Inhalte nicht gelesen | ja |
| Generator | `impdrv.dpr` (Treiber um `TUnitParser`), `gen_batch.py`, `droploop.py`, dcc32, `smoke.dpr` | ja |
| Versionsspannen und API-Änderungen | `versions.py`: Originalquellen aller 10 installierten Versionen (D7, 2009, 10, 10.1 ... 13.2) durch `passcan` | Näherung wie der Scanner; nur installierte Versionen |
| Scanner gegen den Compiler | `rttidump.dpr` (System.Rtti) + `rtticompare.py` | ja für die 33 geprüften Klassen |
| TMS-Inhalt | `tmsparse.py`: liest die Registrierungsaufrufe (Klassen-, Methoden-, Property-, Konstantennamen, Argumentzahlen) | Namen und Zähler, kein Code übernommen |
| Registrierung vs. Funktion | `overloadcheck.py`, `ovltest.dpr`, `guardcheck.py`, `limits.dpr`, `scriptprobe.dpr` | ja |

Genauigkeit des Delphi-Seitenscanners: 439 Units gescannt, keine Ausnahme. **Gegen die Compiler-RTTI geprüft** (Delphi 12.3,
33 Klassen aus Classes, Graphics, Controls, Forms, StdCtrls, DB, Menus, IniFiles, Registry ...): von 516 öffentlichen Methoden
fehlen dem Scanner 3 (`GetTextBuf`; 2 weitere nur in der falsch zugeordneten `TList`), von 1232 Properties keine (Erkennung 99,8 %); dagegen kennt der Scanner 26 Methoden und
25 Properties, die die RTTI nicht liefert (Methoden ohne RTTI, und die Zuordnung `TList` landete bei `TList<T>` aus
Generics.Collections, daher 15 der Mehrtreffer). Er zählt **distinkte Namen**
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

### 2.4 Versionsspanne und API-Änderungen aus den Originalquellen (D7 bis 13.2)

`versions.py` scannt die Quellbäume aller zehn installierten Delphi-Versionen (259 / 225 / 385 / 391 / 398 / 404 / 410 / 411 /
427 / 435 Units in D7, 2009, 10, 10.1, 10.2, 10.3, 10.4, 11.3, 12.3, 13.2; RTL, VCL und Data) mit den jeweiligen Defines
(`VERnnn`, `UNICODE` ab 2009) und vergleicht die öffentliche API je Unit: Routinen (Name + Parameterzahl), Konstanten,
Typen, öffentliche Methoden (Name + Parameterzahl) und Properties. **532 Unit-Namen** insgesamt.

| Erstes Auftreten | 7 | 2009 | 10 | 10.1 | 10.2 | 10.3 | 10.4 | 11.3 | 12.3 | 13.2 |
|---|---|---|---|---|---|---|---|---|---|---|
| Units | 259 | 27 | 182 | 15 | 8 | 6 | 6 | 4 | 17 | 8 |

Zeile "10" enthält alles, was zwischen D2010 und Seattle entstanden ist. 435 Units gibt es in 13.2. 59 Units stehen nur im D7-Baum (u. a. alle `IB*`, `BDE`, `DBLocal`, `DBXpress`: ab 2009 liegen die
IBX-Quellen in einem anderen Ordner, der hier nicht gescannt wird, der Rest wurde entfernt), 24 nur bis D2009; zwei Units haben
eine Lücke (`recerror`, `WinSock2`).

Versionsspanne der 18 importierten Units (neu / entfallen = API-Elemente, die gegenüber der ersten Version hinzukommen bzw.
vor 13.2 verschwinden; Signaturänderungen zählen als entfallen + neu, die Zahlen sind also Obergrenzen):

| Unit | Spanne | Elemente 13.2 | neu / entfallen | wo die Änderungen liegen |
|---|---|---|---|---|
| System | 7-13.2 | 1158 | +681 / -130 | 2009 +177, 10 +413 |
| Classes | 7-13.2 | 811 | +393 / -208 | 2009 +156 / -188, 10 +120, 10.1 +27, 12.3 +33 |
| SysUtils | 7-13.2 | 1184 | +738 / -17 | 2009 +142, 10 +514, 11.3 +26, 12.3 +17 |
| DateUtils | 7-13.2 | 382 | +213 / -4 | 10 +42, **11.3 +158**, 12.3 +7 |
| Math | 7-13.2 | 168 | +45 / -6 | 10 +36, 10.2 +6 |
| StrUtils | 7-13.2 | 72 | +28 / -0 | 2009 +13, 13.2 +14 |
| Graphics | 7-13.2 | 655 | +349 / -30 | 2009 +195, 10 +88, 10.4 +23, 12.3 +21 |
| Controls | 7-13.2 | 1023 | +522 / -25 | 2009 +253, 10 +178, 12.3 +45 |
| Forms | 7-13.2 | 797 | +286 / -28 | 2009 +113, 10 +83, 10.4 +42 |
| StdCtrls | 7-13.2 | 897 | +269 / -10 | 2009 +131, 10 +73, 10.4 +28, 11.3 +26 |
| ExtCtrls | 7-13.2 | 1375 | +839 / -5 | 2009 +709, 10 +59, 10.4 +33 |
| Buttons | 7-13.2 | 182 | +118 / -3 | 10 +54, 2009 +34, 10.4 +28 |
| Menus | 7-13.2 | 171 | +28 / -0 | 2009 +18, 12.3 +4 |
| Dialogs | 7-13.2 | 476 | +350 / -23 | 2009 +249, 10 +86 |
| DB | 7-13.2 | 886 | +262 / -50 | 2009 +121 / -44, 10 +110 |
| ComObj | 7-13.2 | 151 | +36 / -0 | 10 +36 |
| Registry | 7-13.2 | 112 | +18 / -1 | 12.3 +8, 13.2 +4 |
| IniFiles | 7-13.2 | 104 | +37 / -2 | 10.3 +28 |

Die Änderungspunkte lassen sich eingrenzen, ohne jede Zwischenversion zu lesen: Der Sprung 2009 -> 10 (CompilerVersion
20 -> 30) ist der größte (D2010 bis XE8 sind nicht installiert, die wahre Schwelle liegt irgendwo in 21..30); ab 10 sind die
Schritte einzeln aufgelöst (10.1 ... 13.2). Eine Importdatei je Unit braucht deshalb höchstens je ein
`{$IF CompilerVersion >= N}` für die Sprünge 2009, 10 (mit Klammer), 10.2, 10.3, 10.4, 11.3, 12.3, 13.2.

**Ableitung der Guards** (`deriveguards.py <index.json> <unit>`): Ein Element, das in der ersten Version der Unit fehlt und ab
Version V existiert, bekommt `{$IF CompilerVersion >= cv(V)}`; eines, das nach W verschwindet, `{$IF CompilerVersion <= cv(W)}`.
Beispiel `System.Math` (Ausschnitt): `<= 15` 3 Elemente (nur D7: `ArcCos`/`ArcSin` mit anderer Signatur), `>= 30` (Klammer 21..30)
36 Elemente (`DefaultExceptionFlags`, `SEAESNI` ...), `>= 32` 6 (`MaxExtended80` ...), `>= 33` `Hypot` (3 Parameter), `>= 36`
`LegacyExceptionFlags`. Das Ergebnis ist ein Vorschlag je Element, keine fertige Datei.

**Probe an den vorhandenen Guards** (`guardcheck.py`; SysUtils, DateUtils, Math, StrUtils je `uPSC_`/`uPSR_`): 1183 Namen, davon
294 mit `Declared()`/`$IFDEF` (Compiler entscheidet) und 87 mit `CompilerVersion`-Guard, der auf allen installierten Compilern
exakt stimmt. Abweichungen:

* **8 Namen unsicher** (Guard wahr, Element fehlt): `StrToUInt`, `StrToUIntDef`, `TryStrToUInt` (je in `uPSC_` und `uPSR_SysUtils`,
  Guard `>= 28`) sind in D10/10.1 nicht deklariert, öffentlich erst ab 10.2; `DateTimeToMilliseconds`, `TimeToMilliseconds`
  (`uPSR_dateutils`, Guard `> 23`) stehen in D10 bis 10.2 nur im Implementierungsteil, öffentlich ab 10.3. Auf diesen
  Compilern gäbe es `Undeklarierter Bezeichner`. **Mit den echten Compilern bestätigt** (Dreizeiler je Name, `dcc32` der jeweiligen
  Version): `StrToUInt` D10.1 `E2003`, 10.2 übersetzt; `DateTimeToMilliseconds` 10.2 `E2003`, 10.3 übersetzt; `MaxExtended80` (aus der
  Math-Ableitung, Guard-Vorschlag `>= 32`) 10.1 `E2003`, 10.2 übersetzt. Die aus den Quellen abgeleiteten Schwellen stimmen damit
  an allen drei geprüften Stellen. 10 weitere Namen sind zu eng (`SameStr`,
  `ChangeFilePath`, `HashName`, `IsAssembly`, `IntToHex`, `TLocaleOptions`: existieren schon in 2009, Guard `>= 28`).
* 2 Namen sind unbewacht, obwohl sie in älteren Versionen fehlen (`TBytes` ab 2009, `TReplaceFlag` ab 12.3).

Vergleich mit den TMS-Ordnern: Deren Versionsunterschiede sind grob (`Windows` wächst von 318 Elementen in D7 auf 1325 in XE7, `Classes`
von 431 auf 549); `delphixe3` und `delphixe5` enthalten nur 2 bzw. 1 Datei. Als Quelle für Guards taugt das nicht, die
Originalquellen sind genauer.

### 2.5 Zweite Referenz: was die TMS-Dateien wirklich registrieren

Verglichen wurden alle 720 `ap_*.pas` der neun Ordner (Namen, Zähler, Registrierungsaufrufe), im Detail gelesen `ap_Contnrs`,
`ap_Masks`, `ap_SysUtils`, `ap_Math`, `ap_Classes` und `ap_ADODB`/`ap_ComCtrls` (Signaturstrings mit Defaults) sowie `ap_Windows`
(Größe je Version). Kein Code wurde übernommen oder portiert.

**Aufbau**: Pro Unit eine Datei mit einer Wrapper-Prozedur je Methode/Property (`__TObjectListAdd(AMachine)`) und einer
`Init`, die per `DefineClass(T)` / `DefineMethod(Name, ArgZahl, Ergebnisart, Klasse, Prozedur, IstKlassenmethode, Flag, 'Signatur')` /
`DefineProp` / `AddConstant` registriert. Freie Routinen hängen an einer Pseudoklasse `ClassType`. Pro IDE-Version ein Ordner: **720
Dateien für 263 Unit-Namen** (2,7-fach); 705 verschiedene Inhalte, d. h. praktisch keine Datei ist in zwei Ordnern byte-gleich, obwohl die
API oft dieselbe ist. Nur `delphixe7` (215 Dateien) ist vollständig; `delphixe3`/`delphixe5` haben 2 bzw. 1 Datei.

Zähler (Ordner `delphixe7`): 1256 Klassen, 3987 Methoden, 1960 Properties, 3188 freie Routinen, 25 570 Konstanten, 1689 Record-Wrapper,
609 als Klassenmethode markierte Einträge, 1019 `SetVarArgs`-Aufrufe (var/out-Parameter), 224 Ereignis-Adapter, 129 Signaturen mit
Defaultwert.

**Abdeckung gegen Delphi 12.3, TMS (jeweils jüngste vorhandene Version) gegen unsere Importer** (Namensvergleich wie in 3.2;
"Vereinigung" = von einem der beiden registriert):

| Unit | Routinen D / uns / TMS / beide | Klassen D / uns / TMS | Methoden D / uns / TMS / beide | Properties D / uns / TMS / beide |
|---|---|---|---|---|
| Classes | 0 | 77 / 15 / 55 | 432 / 101 / 271 / 278 | 112 / 32 / 66 / 68 |
| SysUtils | 319 / 221 / 247 / 269 | 111 / 6 / 53 | 340 / 0 / 43 / 43 | 67 / 0 / 20 / 20 |
| DateUtils (TMS D7) | 164 / 159 / 154 / 159 | 4 / 0 / 2 | 156 / 0 / 9 / 9 | 11 / 0 / 4 / 4 |
| Math | 106 / 98 / 80 / 103 | 1 / 0 / 1 | 0 | 0 |
| StrUtils | 52 / 44 / 41 / 52 | 0 | 0 | 0 |
| Graphics | 26 / 0 / 16 / 16 | 40 / 8 / 21 | 197 / 44 / 130 / 131 | 99 / 31 / 44 / 62 |
| Controls | 48 / 0 / 38 / 38 | 75 / 6 / 37 | 258 / 51 / 179 / 179 | 258 / 32 / 137 / 149 |
| Forms | 17 / 0 / 7 / 7 | 33 / 5 / 13 | 179 / 30 / 95 / 95 | 506 / 120 / 116 / 214 |
| StdCtrls | 0 | 40 / 18 / 26 | 76 / 26 / 59 / 60 | 742 / 384 / 52 / 424 |
| ExtCtrls | 2 / 0 / 2 / 2 | 51 / 14 / 47 | 94 / 18 / 78 / 78 | 1179 / 221 / 82 / 297 |
| Buttons | 1 / 0 / 1 / 1 | 10 / 2 / 4 | 17 / 2 / 5 / 5 | 145 / 62 / 0 / 62 |
| Menus | 16 / 10 / 10 / 14 | 11 / 8 / 9 | 56 / 39 / 48 / 50 | 67 / 47 / 18 / 51 |
| Dialogs | 13 / 10 / 11 / 13 | 30 / 10 / 29 | 65 / 22 / 54 / 54 | 215 / 64 / 55 / 112 |
| DB | 8 / 0 / 5 / 5 | 86 / 46 / 70 | 329 / 160 / 218 / 227 | 342 / 220 / 169 / 278 |
| ComObj | 26 / 6 / 15 / 18 | 17 / 0 / 16 | 52 / 0 / 26 / 26 | 38 / 0 / 27 / 27 |
| Registry | 2 / 0 / 0 / 0 | 6 / 6 / 4 | 84 / 57 / 80 / 80 | 10 / 7 / 10 / 10 |
| IniFiles | 0 | 10 / 6 / 6 | 74 / 60 / 59 / 61 | 16 / 2 / 3 / 3 |

(Klassen D zählt hier auch Records, Helper und Interfaces der Unit, daher höher als in 3.2.) Lesehilfe:

* **TMS ist breiter bei Klassen und Routinen**: Classes 55 gegen 15 Klassen, SysUtils 53 gegen 6 (die Ausnahmeklassen), ComObj
  16 gegen 0, Graphics/Controls/Forms/DB: freie Routinen 16 / 38 / 7 / 5 gegen 0. Bei SysUtils-Routinen: 247 gegen 221, zusammen 269 (84 %).
* **Wir sind breiter bei Properties der VCL-Komponenten**: StdCtrls 384 gegen 52, ExtCtrls 221 gegen 82. TMS lässt veröffentlichte
  Properties über die Compiler-RTTI auflaufen und listet sie nicht; hier ist die Zahl für TMS also zu niedrig. Das Gegenstück bei uns ist
  `RegisterPublishedProperties` (in den Stock-Importern ungenutzt).
* **Beide zusammen** bringen gegenüber uns allein: SysUtils-Routinen +48, Classes-Methoden +177, Graphics/Controls-Routinen +16/+38.
  Als Lückenliste ist TMS eine brauchbare zweite Referenz, vor allem für Klassen (Ausnahmeklassen, ComObj, Classes-Streams).

**Wie TMS mit den PascalScript-Grenzen umgeht** (gemessen am Material, als Ideenquelle):

| Merkmal | Befund im TMS-Material | Idee für uns |
|---|---|---|
| Überladungen | 0 doppelt registrierte Namen in allen 9 Ordnern; es bleibt ein Eintrag je Name (Min/Max nur `Integer`-Fassung). In D12 sind 326 von 3138 Routinennamen (10 %) und 213 von 3799 Klassenmethoden (6 %) überladen: für sie ist nur eine Überladung im Script | Keine Namenskonvention nötig, aber Funktionsverlust. Wir behalten Suffix-Namen und erzeugen sie per Regel (5.6) |
| Default-Parameter | Defaults stehen im Signaturstring (`'List: TWideStrings; SystemTables: Boolean = False'`, 129 Fälle); die Engine füllt sie | Defaults als Daten im Modell halten; Engine-Kandidat (4.3) |
| Klassenreferenzen | Jede Klasse bekommt einen `class of`-Typ; `Create` ist als Klassenmethode markiert, die Instanz entsteht über die Klasse des Aufrufs (`CurrentClass.ClassRef`) | Konstruktor-Aufruf über die Klassenreferenz statt Sonderfall |
| Records | 1689 Wrapper-Klassen (`TatRecordWrapper`) mit Feldzugriff und Rück-Umwandlung `ObjToRec`; keine Record-Methoden | Records als Wrapper-Objekt mit Felder-Properties; für Records mit Methoden zusätzlich freie Funktionen |
| var/out-Parameter | 1019 Aufrufe `SetVarArgs([i])` am Eintrag | Modifier als Datenfeld je Parameter |
| Ereignisse | 224 `DefineEventAdapter`: je Ereignistyp ein Adapter | bei uns über Methodenzeiger + Adapter (Registrierung akzeptiert, 4.1) |
| Generics, anonyme Methoden | in keiner Datei (0 Dateien mit Generics) | wie bei uns: entfallen |
| Typisierung | Ergebnisart überwiegend `tkVariant` (1881), `tkInteger` (1919), `tkClass` (805): dynamisch typiert | PS ist statisch typisiert: genauer, dafür strenger (z. B. `Type mismatch` bei `LongBool`) |
| Versionen | ein vollständiger Ordner je IDE-Version | bei uns: eine Datei je Unit mit Guards (2.4) |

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

### 3.4 Registriert ist nicht gleich funktioniert

Die Zähler in 3.2 zählen Einträge. Mehrere Klassen von Einträgen sind vorhanden, aber falsch:

**a) `@Name` einer überladenen Routine** (`overloadcheck.py` über alle Runtime-Dateien, auskommentierte Zeilen ausgenommen): Delphi
löst `@Name` bei einem Überladungssatz auf die erste Überladung auf, nicht auf die, die der Script-Name (`DateToStrS`) meint.

| Datei | `@Routine`-Einträge | davon überladen in D12 | davon mit Alias-Namen (`...S`, `...F`) |
|---|---|---|---|
| uPSR_SysUtils | 205 | 110 | 43 |
| uPSR_dateutils | 215 | 34 | 14 |
| uPSR_Math | 103 | 85 | 5 |
| uPSR_StrUtils | 44 | 4 | 0 |
| uPSI_Dialogs | 10 | 8 | 0 |
| übrige (menus, comobj) | 22 | 0 | 0 |
| **Summe** | **599** | **241 (40 %)** | **62** |

Bei Methoden (`@TKlasse.Methode`) sind es 46 von 743 Einträgen (uPSR_classes 23 von 113, controls 8 von 80, graphics 4 von 54,
menus 4 von 77, DB 4 von 210). Das sind Obergrenzen: bei manchen ist die erste Überladung die gemeinte. Die 62 Alias-Einträge sind
die, bei denen eine bestimmte Überladung gemeint war (Math: 5 = die von der fork-workspace-Session genannten `Max`, `Min`, `Hypot`,
`CompareValue`, `SameValue`). **Reproduktion** (`ovltest.dpr`, `DateToStr(D, FS)` mit `FS.DateSeparator = '#'`, erwartet `2024#02#29`):

| Variante | Win32 | Win64 |
|---|---|---|
| A: `RegisterDelphiFunction(@DateToStr, ...)` (heute) | leerer String, danach Zugriffsverletzung | `29.02.2024` (Settings ignoriert) |
| B: typisierter Wrapper `function W(const D: TDateTime; const FS: TFormatSettings): string; begin Result := DateToStr(D, FS); end;` | richtig | richtig |
| C: typisierte Prozedurvariable `var P: TFmtFunc; ... P := DateToStr; Register(@P ...)` | richtig | richtig |

B und C schließen den Fehler aus, weil der Compiler die Überladung über die Typen auswählt, nicht über den Namen.
C braucht keinen Rumpf (auch für `inline`-Routinen) und ist als Zeile pro Eintrag erzeugbar; B ist nötig, wenn Default-Parameter
ausgeschrieben oder `Self` als erster Parameter ergänzt werden muss.

**b) Zwei Typen `TFormatSettings`**: `RegisterDateTimeLibrary_C` (`uPSC_dateutils.pas:41`) und `RegisterSysUtilsLibrary_C`
(`uPSC_SysUtils.pas:104`) rufen beide `AddTypeS('TFormatSettings', ...)`. Nach beiden Aufrufen enthält der Compiler zwei Typen dieses
Namens (gemessen: `GetTypeCount` mit `TFormatSettings` = 2). Mit nur der Datums-Bibliothek liegt der Typ einmal vor und
`GetFS(var FS: TFormatSettings)` samt `DateToStrB` laufen; mit beiden scheitert schon der Aufruf einer Routine mit `var`-Parameter
dieses Typs im Script mit `Type mismatch`. Das ist die wahrscheinlichste Ursache der offenen Fälle `CurrToStrS(1.5, fs)` /
`FloatToStrS(1.5, fs)` (nicht einzeln nachgestellt). Die Duplikatprüfung (`AllowDuplicateRegister`) schlägt dabei nicht an;
`StdLibRegisterCompiletime` ruft beide in dieser Reihenfolge auf.

**c) Falsche Versions-Guards**: 8 unsichere, 10 zu enge, 2 fehlende (2.4).

**d) Überladungs-Wrapper des Generators**: `ParserU` erzeugt zwar `X_P`-Wrapper, registriert aber trotzdem `@X` (im erzeugten
`uPSI_StrUtils`: 44 Vorkommen von `_P`, 0 von 56 Runtime-Registrierungen zeigen auf einen Wrapper; `SearchBuf` steht zweimal mit
demselben Script-Namen). Die Überladung ist damit gebaut und wird nicht benutzt (5.3, 5.6).

**e) `uPSC_SysUtils`/`uPSR_SysUtils` als Hausstil-Vorlage und Stand "begonnen"**: Eine Unit je Delphi-Unit, Einstiegspunkte
`RegisterSysUtilsLibrary_C/_R`, Mehrfachaufruf-Schutz (`if S.FindType('TSysCharSet') <> nil then Exit`), Überladungen als eigene
Script-Namen mit Suffix, Version über `{$IF CompilerVersion >= N}` oder `{$IF Declared(...)}`. Messung: 273 aktive Compile- und 205
Runtime-Einträge, 25 bzw. 23 auskommentiert. Von 319 Delphi-Routinen sind 221 (69 %) registriert, Konstanten 43 von 77 (56 %),
Typen 20 von 161 (12 %), Klassen 0 von 73. Es fehlen 98 Routinen: u. a. `FreeAndNil`, `CharInSet`, `Abort`, `FindCmdLineSwitch`,
`GetEnvironmentVariable`, `BytesOf`, `StringOf`, `AdjustLineBreaks`, `StrToGUID`, `FloatToText`/`TextToFloat`/`FormatBuf` (die Familie ist
auskommentiert), 12 PChar-/Ansi-/Wide-Allokatoren (`AnsiStrAlloc` ...), 4 Exit-/Terminate-Prozeduren, 13 System-Info-Funktionen
(`GetFormatSettings`, `GetLocaleStr` ...); dazu die gesamte Klassen-Familie (Ausnahmeklassen, `TEncoding`, `TLanguages`). Von den
25 auskommentierten Zeilen betreffen 9 Routinen aus dieser Fehlliste (`AnsiStrScan`, `FloatToDecimal`, `FloatToText`, `FloatToTextFmt`,
`FormatBuf`, `HashName`, `TextToFloat`, `WideFormatBuf`), die übrigen 16 (`UpperCase`, `LowerCase`, `Trim`, `FloatToStr`, `StrToFloat`,
`FileRead` ...) sind über S-Varianten oder PS-Builtins erreichbar. Einstufung: **begonnen** (Routinen weit, Typen/Klassen offen,
Überladungsadressen und `TFormatSettings` zu korrigieren).

**Zur Namensgebung** (Abnahme-Maßstab für einen Generator): Von 590 Routinennamen der Importer (ohne Engine-Builtins) sind 530 (90 %)
exakt Delphi-Namen, 38 folgen der Regel "Delphi-Name + `S`" (Überladung mit `TFormatSettings`), 22 sind andere Umbenennungen
(`IntToHexD`, `Int64ToHex`, `MaxF`/`MinF`/`CompareValueF` für die Float-Überladungen, `TextToDouble`, `FileCreateA`). Allein mit der
S-Regel sind 568 von 590 Namen (96 %) reproduzierbar; weitere Regeln ("`F` für Float-Überladung", "Typname als Suffix bei `ToHex`")
decken einen Teil der 22 ab, der Rest ist eine Ausnahmetabelle.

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

### 4.3 Die Grenzen einzeln: Entscheidungsvorlage

Häufigkeit gemessen mit `limitsfreq.py` über 341 Delphi-12.3-Units (126 RTL, 107 VCL, 34 DB, 74 WinAPI; Spalte "Vorkommen" =
RTL / VCL / DB / WinAPI, in Klammern die Zahl der Units mit mindestens einem Vorkommen). "Unbrauchbar ohne" = Units, bei denen >= 50 %
der Deklarationen betroffen sind (Prozentwerte auf 100 begrenzt). "Ansatz/Aufwand" für Engine-Kandidaten ist eine **Schätzung**,
nicht gemessen und nicht gebaut; Ankerpunkte stehen in `uPSCompiler.pas` (`ReadType` Z. 4521, `ParseMethod` Z. 2172,
`ProcessFunction` Z. 5621, `ValidateParameters` Z. 6004, `FindProc` Z. 2496) und `uPSRuntime.pas` (`RegisterFunctionName` Z. 3142).

| # | Merkmal | PascalScript heute (gemessen) | Vorkommen (Units) | Unbrauchbar ohne | Vorschlag | Engine: Ansatz und grober Aufwand |
|---|---|---|---|---|---|---|
| 1 | Überladungen | Registrierung akzeptiert; im Script nicht (`overload` abgelehnt); Laufzeit bindet nach Namen | 3826 / 749 / 274 / 705 (68 / 43 / 13 / 16) | Character 96 %, Math 92 %, NetEncoding, JSON.Builders, Socket | **Wrapper im Import** (Variante C aus 3.4 + Suffix-Regel); Engine später | Auswahl über Argumenttypen in `FindProc`/`ProcessFunction`/`ValidateParameters`; Runtime-Schlüssel aus Name + Deklaration; 2 bis 3 Wochen; Altnamen bleiben als Alias |
| 2 | Default-Parameter | abgelehnt (Registrierung und Script) | 1009 / 570 / 69 / 154 (58 / 42 / 9 / 4) | HttpClientComponent 91 %, StyleAPI 59 %, Socket 57 % | **Engine-Kandidat**; bis dahin Parameter ausschreiben | `ParseMethod` liest `= Konstante` in `TPSParameterDecl`; Aufrufstelle (`ValidateParameters`) ergänzt fehlende Argumente; Runtime unverändert; ca. 1 Woche. TMS trägt Defaults als Daten im Signaturstring |
| 3 | Generics | abgelehnt (`TArray<Integer>`) | 189 / 3 / 0 / 0 (20 / 3 / 0 / 0) | Generics.Collections 78 %, Converters 64 %, WinRT 86 % | **entfällt**; häufige Instanzen als feste Alias-Typen (`TArray<Byte>` = `array of Byte`) | nein (Monate) |
| 4 | Anonyme Methoden | abgelehnt | 77 / 11 / 1 / 24 (22 / 7 / 1 / 5) | keine Unit >= 50 % | **entfällt**; Methodenzeiger als Ersatz | nein (Closure-Rahmen, Monate) |
| 5 | Records mit Methoden/Operatoren | abgelehnt (Registrierung und Script) | 139 / 16 / 1 / 15 (31 / 8 / 1 / 8) | 32 Units >= 50 %: Character, Hash, IOUtils, JSON.*, RegularExpressions (je 100 %) | **Wrapper** (freie Funktionen); starker Engine-Kandidat | `ReadType`-Recordzweig nimmt Methoden auf; `r.M(a)` wird zu externem Aufruf mit `Self` als erstem var-Parameter; 2 bis 3 Wochen |
| 6 | Klassenreferenzen (`class of`) | abgelehnt | 27 / 92 / 17 / 0 (15 / 30 / 3 / 0) | keine Unit >= 50 % | **entfällt** für Properties (`ItemClass`); Konstruktor über Wrapper | Typ `class of` mit Wert `TClass`, Aufruf `TFooClass.Create`; 2 bis 4 Wochen, Nutzen gering |
| 7 | Zeiger-APIs | `Pointer`/`PChar`-Parameter akzeptiert, typisierte `^T` abgelehnt | Parameter 789 / 156 / 117 / 1823 (39 / 20 / 11 / 45); `^T`-Typen 28 / 11 / 10 / 58 Units | AclAPI (100 % typisierte Zeiger), MultiMon 71 %, Winsafer 70 %, pngimage 66 % | **Wrapper** (`^T` -> `Pointer`), WinAPI nur kuratiert | typisierte Zeiger (`^`, `@`) in `ReadType` und Ausdrücken, 3 bis 4 Wochen; niedrige Priorität |
| 8 | `class`-Methoden (statisch) | abgelehnt; Aufruf über Klassennamen im Script unbekannt (`Unknown identifier`) | 1784 / 447 / 61 / 141 (57 / 32 / 7 / 10) | 15 Units >= 50 %: IOUtils (>100 %), TimeSpan 79 %, WinRT, Devices, msxml | **Wrapper jetzt** (`TPath.Combine` -> `PathCombine`); **starker Engine-Kandidat** | `ParseMethod` akzeptiert `class function`; `ProcessIdentifier`/`ProcessSub` lösen `Typname.Methode(...)` zu einem externen Aufruf ohne `Self` auf; Runtime registriert ohne Self; 1 bis 2 Wochen |
| 9 | `class var` / `class property` | abgelehnt | 208 / 102 / 2 / 0 (33 / 16 / 2 / 0) | IOUtils, NetEncoding 60 %, Styles | Wrapper (Getter-Funktion); folgt aus 8 | als Getter/Setter-Aufruf über 8 |
| 10 | Interfaces | vorhanden: `AddInterface(Parent, GUID, Name)`; im Script `interface(IUnknown)`-Syntax | 183 / 25 / 21 / 972 (21 / 15 / 6 / 21) | 27 Units >= 50 %, fast alle COM (ActiveX, ComSvcs, msxml, Cor ...) | **Generator-Erweiterung** für ausgewählte; COM-Masse über `ComObj`-Late-Binding | schon da; Generator muss GUID und Methodentabelle liefern |
| 11 | Class-/Record-Helper | abgelehnt (`s.Trim` im Script) | 28 / 5 / 0 / 0 (6 / 3 / 0 / 0) | keine Unit >= 50 % | **entfällt** im Import (Helper-Methoden als freie Funktionen) | siehe Ideen (String-Helper im Script) |
| 12 | Aufzählung mit Werten | abgelehnt | 26 / 6 / 0 / 77 (12 / 4 / 0 / 13) | 16 Units >= 50 %: Odbc, CommCtrl, Cor, CorHdr, BSON, ComConst | **Wrapper** (Integer-Typ + Konstanten); kleiner Engine-Kandidat | `ReadType`-Enumzweig mit Wertetabelle (`TPSEnumType.HighValue` reicht nicht für Lücken); 3 bis 5 Tage |
| 13 | Variantenrecords | abgelehnt | 37 / 3 / 1 / 97 (13 / 3 / 1 / 22) | StyleBitmap, Vectors 80 %, UITypes 67 % | **entfällt** (größte Variante als flacher Record, kuratiert) | nein (Unions) |
| 14 | Teilbereichstypen | abgelehnt | 17 / 29 / 2 / 0 (6 / 19 / 1 / 0) | Calendar 50 % | **Wrapper** (Alias auf den Basistyp); trivialer Engine-Kandidat | `ReadType`: `a..b` als Alias des Basistyps; 1 bis 2 Tage |
| 15 | Verschachtelte Typen | Typen sind flach | 283 / 94 / 3 / 224 (32 / 17 / 3 / 3) | Devices, Threading, Builders, NetEncoding 60 % | **Wrapper** (`TOuter_TInner`) | kein Bedarf |
| 16 | Ausnahmeklassen | Klassen registrierbar (`AddClassN`), im Script nur `try..except` + `ExceptionToString`, `on E: Class do` abgelehnt | 179 / 61 / 11 / 0 (43 / 25 / 7 / 0) | Variants 88 %, SysUtils 81 % (Anteil Klassen) | Klassen registrieren (**Wrapper**); `on E: ...` ist **Engine-Kandidat** | `ProcessSub` (Try/Except-Zweig) und Typprüfung zur Laufzeit; 2 bis 3 Wochen |
| 17 | Ereignistypen (`of object`) | **unterstützt** (Methodenzeiger akzeptiert) | 234 / 252 / 51 / 0 | - | Generator erzeugt Adapter | - |
| 18 | `array of const` | **unterstützt** | 71 / 2 / 12 / 0 | - | - | - |

**Auch im Script selbst** (`scriptprobe.dpr`, nur Kompilieren): abgelehnt sind Default-Parameter, überladene Script-Routinen,
Records mit Methoden, Klassendeklaration, `class of`, Generics, `reference to`, Aufzählung mit Werten, Teilbereich, `^T`-Typ, `for ... in`,
`on E: Exception do`, `s.Trim`, typisierte Konstanten (`const A: array[0..1] of Integer = (1,2)`), Aufruf auf einem Klassennamen und
Variantenrecords; die `interface`-Deklaration erwartet die Form `interface(IUnknown)`. Was die Registrierung ablehnt, fehlt also meist
auch im Script, ein Engine-Feature wirkt dann an beiden Stellen.

**Offene Fragen und Ideen** (Entscheidung beim Nutzer):

1. **Statische Klassenaufrufe** (Zeile 8) entscheiden die Gestalt von fünf Units der Welle 1 (IOUtils, Hash, RegularExpressions,
   NetEncoding, Character): flache Wrapper (sofort, andere Syntax als Delphi) oder Engine-Feature (1 bis 2 Wochen, Delphi-Syntax, weniger
   Handarbeit je Unit). Vor dem Bau klären.
2. **Echte Überladungen oder Suffix-Konvention?** Die Konvention (`DateToStrS`) ist etabliert und messbar ableitbar (96 %); echte Überladung wäre
   bequemer, aber ein Eingriff in Compiler und Runtime-Schlüssel.
3. **Default-Parameter** als Engine-Feature: Ohne sie bleiben ~1,8 k Deklarationen nur über ausgeschriebene Wrapper erreichbar.
4. **RTTI als Wissensquelle** statt Quelltext: `rtticompare` zeigt 99,8 % Deckung der öffentlichen API bei Klassen (D12), mit Überladungen
   und Parametertypen; ein RTTI-Aufruf (`TRttiMethod.Invoke`, wie `InvokeCall.inc`) kennt die gemeinte Überladung ohne Adresse. Es gibt sie
   aber erst ab D2010 und nicht für freie Routinen mit Zeigern/Records zuverlässig; D7/2009 blieben auf den Quellleser angewiesen.
5. **Welche Delphi-Versionen sind Pflicht?** Entfällt D7/2009, entfällt der größte Guard-Sprung (2009 -> 10); die Guards schrumpfen auf
   10.2, 10.3, 10.4, 11.3, 12.3, 13.2.
6. **Umgang mit Weggelassenem**: still auslassen (heute, 43 stille Verluste) oder Stub, der beim Aufruf im Script eine klare Meldung wirft
   ("nicht verfügbar: generisch"); ein Verlust-Log je Unit als Abnahmekriterium.
7. **`LongBool`/`BOOL` als Bedingung** (`if GetCursorPos(p)`) scheitert mit `Type mismatch`: kleiner Engine-Punkt mit großer Wirkung auf WinAPI-Scripts.
8. **Ein Typ `TFormatSettings`** (3.4b): Datums- und SysUtils-Bibliothek zusammenführen; unabhängig vom Generator.
9. **Querschnittsfeatures wie Unicode**: Kandidaten sind `for ... in`, typisierte Konstanten, `on E: Class do`, String-Helper (`s.Trim`), Default-Parameter.
10. **`StdLibRegisterUses` als Abhängigkeitsauflöser** mit "bereits registriert"-Liste (6.5) und `SIRegister_Std` eingebaut.
11. **Veröffentlichte Properties per `RegisterPublishedProperties`** statt Einzelaufrufen: TMS spart so 90 % der Property-Zeilen bei Komponenten
    (StdCtrls 52 statt 742); bei uns heute ungenutzt, verliert aber unbekannte Typen ebenfalls still.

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
* **Gegenprobe und Konsequenz**: `passcan.py` liest alle 439 Units ohne Ausnahme und stimmt mit der Compiler-RTTI zu 99,8 % überein
  (Abschnitt 1). Ein neuer Generator auf dieser Modellbasis wäre robuster als ein Nachziehen von `ParserU`, müsste aber Typ-Normalisierung,
  Überladungsbenennung und das Aufrufkonventionswissen von ParserU nachbauen. Die Abwägung, der Aufwand und die Prototyp-Units
  stehen in 5.6; Gate für jede Variante: >= 60 % Parsererfolg bei Units >= 100 Deklarationen im `gen_batch.py`.
* **Delphi-7-Grenzen**: Das Werkzeug selbst stammt aus der D7-Zeit (alter Tokenizer, `BigIni` mit
  `IndexOf(const S: AnsiString)`); mit D7 gebaut habe ich es nicht. Der Generator-Output hängt von `uPSComponent`. D7-Quellen als Eingabe liefern eine D7-API (SyncObjs ohne `TryEnter`, abweichende
  Virtualität) - für Delphi >= 2009 importieren, immer gegen den jüngsten Quelltext, und fehlende Member mit
  `{$IF CompilerVersion >= N}` oder `{$IF Declared(...)}` schützen (wie `uPSC_SysUtils` es tut). `dcc32` D7 hängt
  bei langen Pfaden (siehe `Delphi_Eigenheiten.md`): lokale Kopie im cwd. Nicht in D7 vorhanden: IOUtils, JSON, Hash,
  RegularExpressions, NetEncoding, Zip, TimeSpan, Diagnostics, Character, UITypes, Threading, Rtti, Generics (Abschnitt 2.3).

### 5.6 Generator: Überholen oder Neubau

**Woran der vorhandene Importer scheitert** (D12-Quellen mit Vorverarbeitung, 341 Units; Zahlen aus 5.2 und 5.3):

| Stufe | Units | Anteil | Ursache |
|---|---|---|---|
| parst nicht | 187 | 55 % | ca. 70 (37 %) Konstrukte, die PascalScript selbst nicht ausdrückt (Variantenrecords 21, Generics 19, Enums mit Werten 14, Record-Methoden 6, `reference to` 5, `class var` 5); ca. 117 (63 %) Parser-Lücken (benannt 57: `stdcall` 12, verschachtelte Typen 11, Attribute/GUID 16, `deprecated` an Typen 7, `const` im Klassenkörper 5, EOF 6; weitere 60 im Langschwanz) |
| parst, kompiliert nicht | 67 | 20 % | Ausgabefehler: `ParserU.`-Qualifier (11 Units), Wrapper ohne `overload` (E2254/E2267), `protected`-Zugriff; 30 davon nur wegen fehlender Abhängigkeit (kein Defekt) |
| parst und kompiliert | 81 | 24 % | bis zum Script geprüft: Masks (grün); außerdem D7-`SyncObjs` (Laufzeitfehler: Versionsdrift/Überladung) und ein handgeschriebener Windows-Auszug (grün) |

Also: gut ein Drittel der Abbrüche ist keine Parserlücke, sondern eine **Engine-Grenze** (4.3); die Ausgabe hat eigene Defekte; der Parser hat
Lücken. Alle drei Ebenen brauchen Arbeit, und nur die erste ist mit einem besseren Parser zu lösen.

**Ausgabelogik weiterverwenden, nur den Parser ersetzen?** Nein, nicht ohne Umbau: `ParserU` hat kein Zwischenmodell. Von 2551 Zeilen
sind 183 `.Add(`-Zeilen, davon erzeugen 36 Registrierungscode (`RegisterMethod`, `AddClassN`, `RegisterDelphiFunction` ...) direkt in den
Parse-Prozeduren (`ParseClassOrInterfaceDef` 670 Zeilen, `ParseProcDecl` ~320 Zeilen); Deklarationen werden unterwegs in Textfragmente
(`decl`) verwandelt. Im Quelltext kommen `generic`, `strict`, `deprecated`, `inline`, `dispinterface`, `reference`, `operator`, `class var`,
`packed`, `threadvar` und `resourcestring` nicht vor (0 Treffer): das deckt sich mit den gemessenen Abbrüchen. Die Überladungsbehandlung
(`AutoRenameOverloadedMethods`, ab Zeile 1540) gilt für Methoden und freie Funktionen und erzeugt die `X_P`-Wrapper, die Registrierung
bleibt aber bei `@X` (3.4d). Wiederverwendbar sind nur die **Ausgabeformen** (Gerüst `SIRegister_*`/`RIRegister_*`, `TPSPlugin`-Hülle,
`CdStdCall`-Wahl) und `conv.ini` als Wissen über Property-Typen der Basisklassen.

**Empfohlene Aufteilung** (drei Schichten, jeweils für alle Versionen eines Modells):

1. **Quellleser mit Bedingungsauswertung je Compiler und Plattform.** Tragfähig: `passcan.py` liest 439 Units (D12) und 532 Unit-Namen
   über zehn Versionen ohne Ausnahme in 72 s, Übereinstimmung mit der Compiler-RTTI 99,8 % (Abschnitt 1). Offen: Typ- und Parametertexte
   als Modell speichern (bisher nur Zähler), `{$I datei}`-Includes, `{$IF Declared(...)}`, Klassen-/Record-Helper-Zuordnung.
2. **API-Modell je Version und Zusammenführung.** `versions.py` liefert je Element erste/letzte Version, `deriveguards.py` daraus
   `{$IF CompilerVersion >= N}`-Vorschläge (2.4). Dazu je Deklaration das Feld "Behandlung" aus der Regeltabelle von 4.3 (übernehmen /
   Wrapper / auslassen mit Grund).
3. **Erzeuger für `uPSC_x`/`uPSR_x` (und `uPSI_x`)**, Compile- und Runtime-Seite **aus derselben Modellzeile**. Heute pflegt man beide Seiten
   getrennt, und genau daraus stammen die gemessenen Defekte (241 Überladungsadressen, zwei `TFormatSettings`, 20 falsche Guards).

**Version-Guards automatisch?** Ja für die Struktur: Der Prototyp liefert für `System.Math` sofort die sieben Änderungspunkte, und die
Probe an den Handguards (2.4) zeigt, dass die Ableitung die 8 unsicheren und 10 zu engen findet. Zu lösen: Signaturnormalisierung (sonst
zählt `Classes` +393 / -208, vieles davon Rauschen aus `string` gegen `AnsiString`), und die Klammer 2009 -> 10 (kein Compiler dazwischen).

**Überladungen ohne den `@Overload`-Fehler:** Pro Überladung des Modells genau eine typisierte Brücke und eine eindeutige Script-Namens-
Zuordnung (Delphi-Name; bei mehreren Regel S/F/Typ-Suffix, sonst laufende Nummer). Freie Routinen: typisierte Prozedurvariable
(Variante C) oder Wrapper (B), gemessen auf Win32 und Win64 (3.4a). Methoden: Wrapper mit `Self` als erstem Parameter (so versucht es
ParserU). Die Registrierung nimmt **nur** die Brücke, `@Name` wird nirgends erzeugt: der Fehler kann dann nicht mehr entstehen.
Compile-Deklaration und Brücke stammen aus derselben Zeile, die Parameter stimmen also zwangsläufig überein.

**Abnahme, ihre Maßstäbe:**

* *Gegen die Handimporter:* Namen zu 96 % aus der S-Regel reproduzierbar (3.4); die Abdeckungstabelle 3.2 ist der Soll-Mindeststand
  (z. B. SysUtils-Routinen mindestens 221, Ziel alle 319 minus begründete Auslassungen); die Handimporter bleiben Referenz, bis das
  Erzeugnis gleich oder besser ist.
* *Compiler-Matrix:* Jede erzeugte Unit wird mit D7, 2009, 10, 10.1 ... 13.2 gebaut (`C:\Delphi\<v>\bin` vorhanden, Win32 und, wo es
  ihn gibt, `dcc64`). `gen_batch.py` macht bereits Parsen + `dcc32`; die Matrix ist eine Schleife darum.
* *Stille Verluste:* `make_loss_copy.py` + `psdump` (43 heute); Soll für Erzeugtes: 0 außer ausdrücklich aufgeführten Ausnahmen;
  `StrictPropertyRegistration` im Test einschalten.
* *Generierte Smoke-Tests:* je Routine mit skalaren Parametern ein Scriptaufruf gegen den Direktaufruf (Muster `ovltest.dpr`: der Erwartungswert
  kommt aus dem Delphi-Aufruf), je Klasse mit Standardkonstruktor erzeugen und Properties lesen/schreiben (Muster `smoke.dpr`).

**FPC-Units als zweite Quelle (nur grob, nicht gebaut):** Auf dieser Maschine liegen keine FPC-Quellen (`C:\FPC\3.2.2` enthält `bin`, `units`,
`demo`, `doc`), ein Quellleser hätte keine Eingabe; die Quellen (`rtl/objpas`, `fcl-base`) müsste man beschaffen. Erwartbare Unterschiede:
Interface-Abschnitte bestehen stark aus Include-Dateien (`{$I sysutilh.inc}`), der Scanner müsste Includes auflösen; Dialektzeichen
(`generic`/`specialize`, `operator`, `{$mode}`); keine erweiterte RTTI, also kein RTTI-Abgleich. Im Modell wäre FPC ein weiterer
"Versionsraum" neben den Delphi-Versionen, die Erzeugung bliebe gleich. Aufwand für das Einlesen grob 1 bis 2 Wochen; Priorität nach Delphi.

**Aufwand und Empfehlung (Schätzung, nicht gemessen):**

| Option | Inhalt | Aufwand | Ergebnis |
|---|---|---|---|
| A: `ParserU` überholen | 13 Grammatikklassen (je 0,5 bis 1 Tag), Ausgabedefekte (Qualifier, Wrapper-Nutzung, `uses`), Guards bleiben Handarbeit | ca. 3 Wochen | Parser-Erfolg realistisch 60 bis 70 % (die 63 % Parser-Lücken), kein Versionsmodell, keine Regeltabelle für die Engine-Grenzen, Abnahme schwer |
| B: Neubau in drei Schichten | Quellleser ausbauen (1 Woche), Versionsmodell + Guards (1), Erzeuger C/R + Regeltabelle für Überladung/Default/static/Record (2), Abnahme: Matrix, Smoke, Verlustlog (1) | ca. 5 Wochen | ein Modell für zehn Versionen, reproduzierbar, testbar; später FPC |

**Empfehlung: B.** Gründe: gut ein Drittel der Abbrüche ist gar keine Parserlücke (Regeltabelle nötig, die `ParserU` nicht hat); Parser und
Ausgabe sind dort nicht trennbar; die gemessenen Fehlerquellen entstehen, weil Compile- und Runtime-Seite getrennt gepflegt werden. `ParserU` bleibt
als Notbehelf für einfache Units. Zwischenstand nach jeder Schicht ist nutzbar (zuerst Modell + Guards, die schon für die Handpflege helfen).

**Prototyp-Units (3 bis 5):**

1. **System.Math**: reine Funktionen, 283 von 309 Routinen überladen (Single/Double/Extended), sieben Versionsänderungen: prüft Überladungsbrücken,
   Guards und automatische Smoke-Tests; Referenz `uPSC_Math` (98 von 106 vorhanden).
2. **System.DateUtils** (mit dem Datumsteil von SysUtils): Handreferenz `uPSC_dateutils` (159 von 164), `S`-Namen, `TFormatSettings`; der Test, ob die
   Namensregel und der Typ-Fix tragen; 11.3 bringt +158 API-Elemente (Guard-Test).
3. **System.Masks** (mit `MaskUtils`): klein, End-to-End bereits bewiesen; D12 braucht verschachtelte Typen (Regel 15).
4. **System.Hash** (oder NetEncoding): Records/Klassenmethoden (4.3 Zeilen 5 und 8), prüft die Wrapper-Regeln.
5. **System.IniFiles** (oder Vcl.Menus): Klassen mit Properties und Ereignissen; Menus prüft die Hüllen-Regel (Reihenfolge) und das Verlustlog.

Sinnvolle Reihenfolge: Math -> DateUtils -> Masks -> IniFiles -> Hash.

### 5.7 Vergleichsfall: Dlluminator / CImporter (tinyBigGAMES, Apache-2.0)

Nur gelesen (README, Quelltext-Gliederung von `Dlluminator.CImporter.pas`, 4388 Zeilen), nicht gebaut oder ausgeführt. Das Projekt besteht aus
zwei Teilen: einem Win64-Lader für DLLs aus dem Speicher (`Dlluminator.pas`, Haken auf `LdrGetDllHandle`/`LdrLoadDll`) und **CImporter**, der
**C-Header** mit dem mitgelieferten tinycc vorverarbeitet, parst und daraus **Delphi-Importunits für DLLs** erzeugt (`external`, verzögert,
oder Laden aus eingebetteter Ressource). Es ist also kein Delphi-Unit -> PascalScript-Importer, und seine Eingabesprache hat keine Klassen,
Properties, Überladungen, Default-Parameter, Sichtbarkeit oder Versionen, also genau die Dinge, an denen unsere Aufgabe hängt.

Übertragbar ist die **Architektur**, nicht der Code:

* Lexer -> rekursiver Parser -> **Modellsätze** (`TDlmCStructInfo`, `TDlmCEnumInfo`, `TDlmCFunctionInfo`, `TDlmCTypedefInfo`, `TDlmCDefineInfo`)
  -> getrennte Erzeuger. Das ist die Aufteilung, die 5.6 für den Neubau vorschlägt und die `ParserU` nicht hat.
* **Regeltabelle als Konfiguration** (TOML je Bibliothek: ausgeschlossene Typen/Funktionen, Umbenennungen, zusätzliche `uses`, Texteinschübe),
  reproduzierbar eingecheckt: das ist das Feld "Behandlung" je Deklaration aus 4.3 und 5.6.
* **Mehrere Ausgabeformen aus einem Modell** (fünf Bindungsarten): entspricht `uPSC_`/`uPSR_` gegen `uPSI_` aus einem Modell.
* **Enums als `Cardinal` + Konstanten**: dieselbe Lösung wie unsere Wrapper-Zeile 12 (Aufzählung mit Werten), hier an realen Bibliotheken erprobt.
* Ein **echter Präprozessor vor dem Parser** löst Makros und Bedingungen sauber. Für Pascal gibt es kein Gegenstück; unser Ersatz ist die
  Bedingungsauswertung je Version (`passcan.cond_filter`, 2.4) oder die RTTI als "fragen, was der Compiler weiß" (Abschnitt 1, 99,8 %).

Nicht übertragbar: der Speicherlader (nur Win64, Eingriffe in ntdll, kein Win32/FPC/Linux; die Hauptlinie hier ist Win32+Win64 und
HostApp hat eigene Speicherlade-Erfahrung); die C-Typabbildung (`char` -> `UTF8Char`, `void*` -> `Pointer`) hilft für Delphi-Quellen nicht.

Wo es **für PascalScript nützlich** sein könnte: wenn Scripts C-Bibliotheken (raylib, SDL) aufrufen sollen. PascalScript importiert DLL-Funktionen
selbst (`uPSC_dll`/`uPSR_dll`, `external`-Deklarationen im Script); ein CImporter-artiger Erzeuger könnte statt Delphi-Units die
PS-Deklarationen liefern (Funktionen mit Aufrufkonvention, Records, Aufzählungen als Konstanten). Typisierte Zeiger und Unions sind in PS
abgelehnt (4.1), müssten also auf `Pointer` bzw. flache Records abgebildet werden. Das ist ein **eigenes, kleines Vorhaben neben dem
Delphi-Import** (C-Bibliotheken statt RTL/VCL) und nicht Teil der Wellenplanung; ein Wegwerf-Versuch (ein Header, z. B. zlib oder raylib, nach
PS-Deklarationen, außerhalb des Repos) würde in wenigen Tagen zeigen, ob es trägt. Die Lizenz (Apache-2.0, GitHub zeigt wegen des
Copyright-Vorspanns "Other") erlaubt Wiederverwendung mit Namensnennung; die Frage ist hier nicht Recht, sondern Passung.

## 6. Stufenplan

Die Versionsspanne je Unit steht in Anhang A (Spalte "Spanne"). Reihenfolge ergibt sich aus Abhängigkeiten und Nutzen; "wie" = `gen` Importer plausibel, `wrap` handgeschriebener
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
SyncObjs (wrap: `TEvent`-Familie von Hand). Voraussetzung: der Generator aus 5.6 (oder Handarbeit).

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
* TMS-Vergleich: Namensabgleich; veröffentlichte Properties stehen bei TMS nicht in den Dateien (RTTI), die Property-Zahlen für
  StdCtrls/ExtCtrls/Buttons sind für TMS zu niedrig; DateUtils nur im Ordner `delphi7`. Inhaltlich gelesen sind nur die in 2.5
  genannten Dateien, der Rest nur über Zähler.
* Versionsspannen: nur die zehn installierten Versionen; "neu/entfallen" enthält Signaturrauschen; die 59 Units, die nur im D7-Baum
  stehen, sind teils Layout-Artefakt (IBX liegt ab 2009 in einem nicht gescannten Ordner). Die Guard-Probe vergleicht Namen je
  Unit-Familie, keine Signaturen; nachgelesen in den Quellen sind nur `StrToUInt` und `DateTimeToMilliseconds`/`TimeToMilliseconds`.
* Überladungsexperiment: nur `DateToStr` auf Win32 und Win64; die übrigen 240 Einträge und die 46 Methoden sind nicht einzeln
  geprüft ("bis zu"); Wrapper/Variable für Methoden sind nicht gebaut.
* Die Ursache von `CurrToStrS`/`FloatToStrS` ist nicht einzeln nachgestellt; belegt ist nur, dass bei zwei `TFormatSettings`-Typen
  ein `var`-Parameter dieses Typs `Type mismatch` ergibt.
* Engine-Aufwände in 4.3 und 5.6 sind Schätzungen aus dem Code-Aufbau, nichts davon ist gebaut oder gemessen. Die FPC-Aussagen
  beruhen nicht auf FPC-Quellen (es gibt keine auf diesem Rechner).
* Der RTTI-Abgleich deckt 33 Klassen (Methoden und Properties); Routinen, Konstanten und Typen sind nicht gegen den Compiler geprüft.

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
python versions.py <ver>                       # Quellen D7..13.2: versions.tsv, changes.json, index.json (72 s)
python guardcheck.py <repo> <ver>/index.json   # Handguards gegen die Quellen
python deriveguards.py <ver>/index.json math   # Guard-Vorschläge für eine Unit
python overloadcheck.py <repo> <out>/d12_scan.json   # @Name auf überladene Routinen
dcc32/dcc64 ... ovltest.dpr                    # Überladungsexperiment (A/B/C); -DBOTH: zwei TFormatSettings
dcc32 ... scriptprobe.dpr                      # was der Script-Compiler akzeptiert
python limitsfreq.py <out>/d12_scan.json       # Häufigkeit der Grenzen
dcc32 ... rttidump.dpr; python rtticompare.py rtti.txt <out>/d12_scan.json   # Scanner gegen Compiler-RTTI
python tmsparse.py "<TMS-Wurzel>" <out>/d12_scan.json dump_stock.txt <out>   # TMS-Inhalt, Abdeckung (read-only)
python waves.py <feasibility.tsv> detail <ver>/versions.tsv   # Anhang A
```

## Anhang A: Einzelwerte der geplanten Units

Erzeugt mit `python waves.py <feasibility.tsv> detail <versions.tsv>`. "decls" = Konstanten + Typen + Routinen + öffentliche
Mitglieder der Delphi-12.3-Unit; "Spanne (Quellen)" = erste und letzte Delphi-Version (D7, 2009, 10, 10.1 ... 13.2), in deren
Originalquellen die Unit steht (2.4; "D10-13.2" heißt: in D2009 nicht vorhanden, erster installierter Compiler mit ihr ist D10,
tatsächlich zwischen D2010 und Seattle entstanden); "API-Änderungen" = Elemente, die gegenüber der ersten Version neu bzw. bis 13.2
entfallen sind (Guard-Aufwand; Signaturänderungen zählen doppelt); "missing importers" = Interface-`uses` der Unit, die wir noch nicht
importieren (nur relevant, wenn deren Typen in öffentlichen Signaturen stehen; `windows`/`messages` sind meist nur
Implementierungs-Abhängigkeiten); die letzte Spalte zählt Generics/anonyme Methoden/Record-Methoden/Klassenreferenzen/
Default-Parameter/Überladungen (Konstrukte aus Abschnitt 4.1). Fast alle VCL-Units nutzen Windows und sind damit nur unter
Windows sinnvoll.


#### Welle 1  (PS_STDLIB_RTLEXT / _MODERN)

| unit | how | decls | Spanne (Quellen) | API-Änderungen (neu/entfallen) | missing importers (deps) | gen/anon/recm/cref/defp/ovl |
|---|---|---|---|---|---|---|
| Types | hand | 476 | D7-13.2 | +380/-15 |  | 4/0/7/1/19/125 |
| Variants | gen | 191 | D7-13.2 | +20/-4 | types | 0/0/1/1/2/18 |
| Contnrs | gen | 95 | D7-13.2 | +17/-0 |  | 0/0/0/0/3/6 |
| Masks | gen | 15 | D7-13.2 | +7/-1 |  | 0/0/0/0/0/0 |
| MaskUtils | gen | 33 | D7-13.2 | +1/-0 |  | 0/0/0/0/0/0 |
| UITypes | gen | 380 | D10-13.2 | +6/-0 |  | 0/0/2/0/1/5 |
| ConvUtils | gen | 63 | D7-13.2 | +0/-0 | types, windows | 0/0/0/0/0/17 |
| StdConvs | gen | 66 | D7-13.2 | +0/-0 | convutils | 0/0/0/0/0/0 |
| WideStrUtils | gen | 45 | D7-13.2 | +0/-0 | windows | 0/0/0/0/3/2 |
| Character | wrap | 200 | D2009-13.2 | +72/-2 |  | 0/0/1/0/0/188 |
| TimeSpan | wrap | 48 | D10-13.2 | +1/-0 |  | 0/0/1/0/0/13 |
| Diagnostics | wrap | 13 | D10-13.2 | +0/-0 | timespan | 0/0/1/0/0/0 |
| IOUtils | wrap | 201 (plan 150) | D10-13.2 | +42/-8 | activex, generics.collections, knownfolders, masks, rtlconsts, shlobj, types, windows | 4/2/3/0/11/73 |
| JSON | wrap | 269 (plan 200) | D10-13.2 | +100/-40 | generics.collections, rtti, typinfo | 8/5/1/0/14/90 |
| NetEncoding | wrap | 52 | D10-13.2 | +27/-5 |  | 0/0/0/0/7/27 |
| Hash | wrap | 117 | D10-13.2 | +30/-0 |  | 0/0/7/0/25/59 |
| RegularExpressions | wrap | 70 | D10-13.2 | +7/-3 | regularexpressionscore | 0/0/5/0/3/28 |
| Zip | gen | 141 | D10-13.2 | +52/-9 | generics.collections, ioutils | 0/2/1/0/14/26 |
| ZLib | gen | 314 | D7-13.2 | +239/-29 |  | 0/0/0/0/8/25 |

Wave 1: 19 units, 2669 declarations, ~10275 generated lines

#### Welle 2  (PS_STDLIB_THREADS / _VCLEXT)

| unit | how | decls | Spanne (Quellen) | API-Änderungen (neu/entfallen) | missing importers (deps) | gen/anon/recm/cref/defp/ovl |
|---|---|---|---|---|---|---|
| SyncObjs | wrap | 191 | D7-13.2 | +127/-6 | messages, rtlconsts, timespan, types, windows | 3/0/3/0/23/84 |
| ImgList | gen | 82 | D7-13.2 | +26/-8 | commctrl, imagelist, uitypes, windows | 0/0/0/0/7/8 |
| ActnList | gen | 45 | D7-13.2 | +16/-55 | actions, imglist, messages, uitypes | 0/0/0/1/0/0 |
| ComCtrls | gen | 2188 | D7-13.2 | +438/-28 | commctrl, graphutil, imglist, listactns, messages, richedit, shlobj, themes, toolwin, uitypes, windows | 0/0/0/11/18/73 |
| Grids | gen | 194 | D7-13.2 | +38/-2 | mask, messages, types, uitypes, variants, windows | 0/0/0/0/0/8 |
| CheckLst | gen | 91 | D7-13.2 | +27/-7 | messages, windows | 0/0/0/0/1/4 |
| Clipbrd | gen | 19 | D7-13.2 | +1/-0 | messages, windows | 0/0/0/0/0/0 |
| Printers | gen | 37 | D7-13.2 | +10/-4 | uitypes, windows, winspool | 0/0/0/0/0/0 |
| ExtDlgs | gen | 15 | D7-13.2 | +11/-2 | consts, messages, shlobj, windows | 0/0/0/0/0/0 |
| Mask | gen | 78 | D7-13.2 | +14/-0 | maskutils, messages, windows | 0/0/0/0/0/0 |
| Spin | gen | 93 | D10-13.2 | +5/-0 | messages, windows | 0/0/0/0/0/0 |
| Gauges | gen | 25 | D10-13.2 | +0/-0 | messages, windows | 0/0/0/0/0/0 |
| Tabs | gen | 104 | D7-13.2 | +32/-5 | comctrls, generics.collections, generics.defaults, imglist, messages, themes, windows | 0/0/1/0/2/3 |
| TabNotBk | gen | 48 | D7-13.2 | +11/-0 | comctrls, messages, windows | 0/0/0/0/0/0 |
| ValEdit | gen | 123 | D7-13.2 | +14/-0 | grids, messages, variants, windows | 0/0/0/0/3/0 |
| ColorGrd | gen | 49 | D10-13.2 | +1/-0 | messages, windows | 0/0/0/0/0/0 |
| Calendar | gen | 52 | D10-13.2 | +1/-0 | grids, messages, windows | 0/0/0/0/0/0 |
| ToolWin | gen | 13 | D7-13.2 | +0/-0 | messages, windows | 0/0/0/0/0/0 |
| AppEvnts | gen | 23 | D7-13.2 | +4/-0 | messages, windows | 0/0/0/0/0/0 |
| FileCtrl | gen | 274 | D7-13.2 | +53/-1 | messages, windows | 0/0/0/0/2/3 |
| ButtonGroup | gen | 105 | D7-13.2 | +9/-0 | categorybuttons, imglist, messages, windows | 0/0/0/2/0/4 |
| CategoryButtons | gen | 206 | D7-13.2 | +45/-6 | actnlist, graphutil, imglist, messages, themes, uitypes, windows | 0/0/0/5/6/5 |
| jpeg | gen | 36 | D10-13.2 | +1/-0 | windows | 0/0/0/0/0/0 |
| pngimage | gen | 213 | D10-13.2 | +4/-0 | pnglang, windows, zlib | 0/0/0/1/0/0 |
| GIFImg | gen | 376 | D10-13.2 | +1/-0 | windows | 0/0/0/3/1/2 |
| Themes | wrap | 681 (plan 60) | D7-13.2 | +552/-55 | commctrl, generics.collections, graphutil, messages, uxtheme, windows | 0/0/4/5/65/143 |
| WinXCtrls | gen | 327 | D10-13.2 | +12/-0 | imagecollection, messages, pngimage, virtualimagelist, windows | 0/0/0/1/0/4 |

Wave 2: 27 units, 5067 declarations, ~19507 generated lines

#### Welle 3  (PS_STDLIB_WINAPI)

| unit | how | decls | Spanne (Quellen) | API-Änderungen (neu/entfallen) | missing importers (deps) | gen/anon/recm/cref/defp/ovl |
|---|---|---|---|---|---|---|
| Messages | gen | 1251 | D7-13.2 | +54/-0 | windows | 0/0/0/0/1/0 |
| ShellAPI | wrap | 678 (plan 200) | D7-13.2 | +335/-7 | ipexport, windows, winsock2 | 0/0/4/0/0/0 |
| ShlObj | wrap | 5002 (plan 300) | D7-13.2 | +3826/-171 | activex, commctrl, messages, msxmlintf, objectarray, propsys, regstr, shellapi, urlmon, windows, wininet | 0/1/2/0/0/4 |
| TlHelp32 | gen | 157 | D7-13.2 | +24/-6 | windows | 0/0/0/0/0/0 |
| PsAPI | gen | 94 | D7-13.2 | +5/-0 | windows | 0/0/0/0/0/0 |
| WinSvc | gen | 566 | D7-13.2 | +309/-44 | windows | 0/0/1/0/0/6 |
| WinInet | gen | 1188 (plan 300) | D7-13.2 | +109/-5 | windows | 0/0/0/0/0/6 |
| WinSock | gen | 205 | D7-13.2 | +50/-0 | windows | 0/0/1/0/0/0 |
| MMSystem | gen | 2016 (plan 300) | D7-13.2 | +23/-23 | windows | 0/0/0/0/0/0 |
| CommDlg | gen | 549 | D7-13.2 | +26/-9 | messages, shlobj, windows | 0/0/0/0/0/0 |
| Windows | wrap | 16779 (plan 600) | D7-13.2 | +3695/-78 | types, uitypes | 0/6/4/0/1/265 |
| ActiveX | wrap | 3094 (plan 150) | D7-13.2 | +291/-6 | messages, types, windows | 0/0/1/0/0/4 |

Wave 3: 12 units, 4672 declarations, ~17987 generated lines

#### Welle 4  (PS_STDLIB_DB2)

| unit | how | decls | Spanne (Quellen) | API-Änderungen (neu/entfallen) | missing importers (deps) | gen/anon/recm/cref/defp/ovl |
|---|---|---|---|---|---|---|
| FMTBcd | wrap | 81 | D7-13.2 | +29/-3 |  | 0/0/1/0/3/30 |
| SqlTimSt | gen | 66 | D7-13.2 | +32/-4 | variants | 0/0/0/0/1/26 |
| DBCommon | gen | 59 | D7-13.2 | +10/-4 | sqltimst, variants | 0/0/0/0/3/4 |
| DBCtrls | gen | 860 | D7-13.2 | +137/-20 | comctrls, generics.collections, imagecollection, imglist, mask, messages, richedit, variants, windows | 0/0/0/0/0/10 |
| DBGrids | gen | 189 | D7-13.2 | +18/-0 | dbctrls, grids, imagecollection, imglist, messages, variants, virtualimagelist, windows | 0/0/0/1/1/4 |
| DBClient | gen | 257 | D7-13.2 | +25/-2 | dbcommon, dbcommontypes, dsintf, generics.collections, midas, sqltimst, variants | 0/0/0/0/11/39 |
| Provider | gen | 171 | D7-13.2 | +41/-2 | activex, dbclient, dsintf, generics.collections, midas, sqltimst, types, variants | 0/1/0/0/6/14 |
| ADODB | gen | 358 | D7-13.2 | +6/-2 | activex, adoint, generics.collections, oledb, types, typinfo, variants, windows | 0/0/0/0/18/28 |
| DBCGrids | gen | 72 | D7-13.2 | +8/-0 | messages, windows | 0/0/0/0/0/4 |

Wave 4: 9 units, 2113 declarations, ~8135 generated lines

#### Welle 5  (PS_STDLIB_NET (optional))

| unit | how | decls | Spanne (Quellen) | API-Änderungen (neu/entfallen) | missing importers (deps) | gen/anon/recm/cref/defp/ovl |
|---|---|---|---|---|---|---|
| ScktComp | gen | 170 | D7-13.2 | +1/-0 | messages, syncobjs, windows, winsock | 0/0/0/0/2/2 |
| Net.URLClient | hand | 244 | D10-13.2 | +98/-7 | generics.collections, generics.defaults, net.mime, types | 0/4/6/1/21/45 |
| Net.HttpClient | hand | 289 | D10-13.2 | +112/-12 | generics.collections, net.mime, net.urlclient, types | 0/3/1/0/78/85 |

Wave 5: 3 units, 703 declarations, ~2706 generated lines

TOTAL: 70 units, 15224 declarations, ~58612 lines
