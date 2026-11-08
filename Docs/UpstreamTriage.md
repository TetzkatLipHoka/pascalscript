# Upstream-Triage: offene PRs und Issues von remobjects/pascalscript

Stand 2026-11-08, geprüft gegen Branch `work/mega-suite` (HEAD 1238a6b) und die Commits darauf, nicht gegen Upstream. Gelesen wurden alle offenen PRs, die noch nicht in unserem Baum waren, und alle 52 offenen Issues mit ihren Kommentaren.

**Belege.** `upstream.i<n>` ist ein Test im neuen Handabschnitt `TestCases/Mega/sec_upstream.inc` (Commit 472aae3), ein Repro je Issue, möglichst so, wie es gemeldet wurde. Andere Namen sind bestehende MegaSuite-Tests (`-list` nennt sie). Ein Test mit Known-Marke scheitert hier noch, seine Begründung steht dabei. Alle `upstream.*`-Tests laufen auf D7, D2009, 13.2 Win32/Win64 (Rtti), 12.3 Win32/Win64 classic und FPC Win32/Win64; auf 13.2 auch mit `-dirty -leaks -strict`.

**Nicht prüfbar hier.** Delphi für Linux, macOS, iOS und Android: Die Compiler sind installiert, die RTL der Zielplattformen nicht (`lib/linux64/release` u. a. ohne `System.dcu`). FPC für Linux: Im WSL ist kein FPC mehr (`~/fpc` fehlt). ARM wird nirgends gebaut.

## Pull Requests

| PR | Titel | Jahr | Urteil | Beleg | Commit |
|---|---|---|---|---|---|
| #324 | Fpc linux x64 (dkounal) | 2026 | teilweise übernommen, Rest schon da oder zurückgestellt, siehe unten | siehe unten | 7fce1f2 |
| #299 | Fix Delphi Linux StrToFloat build (MaxLogic) | 2026 | schon da | `uPSUtils.StrToFloat` mit dem Fix des PR, Wache `POSIX` statt `LINUX` (Kylix definiert `LINUX` und hat kein `TFormatSettings.Invariant`). Linux-Build nicht prüfbar | – |
| #281 | Add full Delphi .gitignore | 2025 | schon da | `.gitignore` = Inhalt des PR plus `*.dcu`, `*.local`, `*.identcache`, `__pycache__/` | – |
| #210 | Add none-native calling for class methods/properties (User4martin) | 2019 | schon da | `TPSRuntimeClass.RegisterMethodName`, `RegisterPropertyNameHelper` (beide Formen); `calls.form.named`, `calls.form.propnamehelper.one`, `.two` | – |
| #149 | Fix 20170321 x64call (pult) | 2017 | Kern schon da, Rest nicht übernommen | Der x64call mit Exceptions kam upstream mit 83b7ad08 (Jan. 2026) und ist bei uns `REG_STACK_PTR_OFFSET0` in `x64.inc` (Delphi Win64). FPC Win64 behält den alten Assembler, Exceptions kommen dort trotzdem an: `calls.raise.*` auf fpc-w64 grün. Nicht übernommen: die Pascal-Fassung von x64call (nicht nötig); `PSDebugExecClass` (der Konstruktor von `TPSExec` ist nicht virtuell, über die Klassenreferenz liefe nur `TPSDebugExec.Create`, nie der einer Unterklasse; ginge nur mit API-Änderung); `TPSExceptionHandler` im Interface und `TPSScript` private→protected (Öffnung von Interna ohne Anlass); Samples und Umformatierung | – |

### #324 im Einzelnen

Basis des Merges ist `merge-base(PR, upstream/master)` = 20c4c18; `classify.py` fand 18 echte Konfliktblöcke, keinen nur scheinbaren.

| Commit des PR | Inhalt | Urteil |
|---|---|---|
| e1aac6d | Build: `Inc`/`Dec` auf Variant, `ResultAsRegister` vor `empty_methods_handler` | schon da (unser #313), eigene Form mit `{$IFDEF FPC}` |
| 4afb77d | `FPC_UNICODE` baut | Defines in `PascalScriptFPC.inc` **übernommen**, dazu `FindFirstFile` in `GetFileSize_` (FPCs Windows-Unit bleibt Ansi). `ReadString`/`UTF8Decode`, `TPSPluginItem.GetDisplayName` und `uPSUtils`-`Dec(Byte(..))` waren gleichwertig da. Beleg: `python TestCases/tools/fpcunits.py . <out> -dFPC_UNICODE -dPS_NATIVESTRINGS`: alle Kern-Units bauen; **offen** `uPSR_SysUtils` (3 Stellen) und `uPSR_dateutils` (1): unsere TFormatSettings-Wrapper aus 8df8ddd rufen die RTL mit `var string`/`PChar`, die unter `FPC_UNICODE` Ansi bleibt. Laufzeit unter `FPC_UNICODE` ungetestet, die MegaSuite läuft auf FPC nur ohne |
| 1b72dd3 | System V: Script→nativ (Extended, Currency, Records ≤ 16 Byte, Dynarray by value) | zurückgestellt: nur unter Linux testbar. Beim Dynarray by value ist unsere Fassung schon richtig (`Dta^` ohne Wache, `calls.*` auf fpc-w64 grün); die des PR (`{$IF defined(FPC) and defined(WINDOWS)}` → Slot-Adresse) bricht FPC Win64: in unseren Baum eingesetzt scheitern dort 312 von 6969 `calls`-Tests (z. B. `calls.free.reg.di.val`: Müll statt `2,110000,110001`), gemessen 2026-11-08 |
| 5b82738 | System V: echter `MyAllMethodsHandler` (`x64sysvhandler.inc`) | zurückgestellt: nur unter Linux testbar |
| d4efbf6 | `const` in Deklarationen (`#2` in `ImportDecl`, `&` im Export) | nicht übernommen: das const-Flag ist Teil von Block B (Bytecode-Build 24) |
| c053b3b | `uPSUtils.IntToStr` mit Int64 | schon da: unser `uPSUtils` hat kein eigenes `IntToStr` mehr, es gilt `SysUtils.IntToStr` |
| de39de5 | Konstruktoren von `TStrings`/`TStringList` auch unter FPC | schon da (`uPSC_classes`, `uPSR_classes`); `upstream.i154` auf fpc-w32/w64 |
| 2bce5e3 | dunit-Läufer für FPC, SysV-Tests | nicht übernommen: unser Testgerüst ist die MegaSuite, einen `dunit`-Ordner gibt es bei uns nicht |

## Issues

Urteile: **behoben** (mit Beleg), **besteht** (mit Repro), **nicht reproduzierbar**, **Feature-Wunsch**, **alter Importer** (wird durch den eigenen Generator ersetzt, nur notiert), **außer Reichweite**.

| Issue | Titel | Jahr | Urteil | Beleg | Commit |
|---|---|---|---|---|---|
| #296 | Array of const broken in 32bit, Stack issue in 64bit | 2026 | behoben | `upstream.i296`: `Format` auf Einträgen registrierter `TStrings`-Variablen, Rtti und classic, Win32 und Win64 (durch `PS_NATIVESTRINGS` und die array-of-const-Fixes) | – |
| #286 | Need Old Delphi 7 for Legacy App | 2025 | behoben (Build), Rest Nutzungsfrage | Die MegaSuite baut und läuft auf D7 (Matrix). Die „seltsame Zahl“ ist die Bytecode-Position; die Zeile liefert `TPSDebugExec`: `hostcomp.script: TranslatePositionPos, TranslatePositionRC`, `hostdebug.table: TranslatePosition` | – |
| #279 | Using unit-importer on newer delphi versions | 2025 | alter Importer | an den Generator (`Docs/ImportAnalyse.md`) | – |
| #276 | Universal support for any processor for Lazarus | 2025 | Feature-Wunsch, außer Reichweite | braucht FPC 3.3.1 (`ffi.manager` für `Rtti.Invoke`). `PascalScriptFPC.inc` wählt auf ARM schon `InvokeCall.inc`; kein FPC trunk, kein ARM hier | – |
| #275 | Dynamic Method Not Support? AV occured | 2025 | besteht (Delphi), ohne AV | `upstream.i275` ×2, known: `RegisterVirtualMethod` sucht nur in der VMT, eine dynamische Methode (`TPersistent.GetNamePath`) findet es nicht, `LoadData` lehnt mit `erCannotImport` ab statt später eine AV. FPC grün (dort ist `dynamic` = `virtual`). Fix: Selektor in der DMT suchen und beim Aufruf über die Klasse des Objekts auflösen, etwa 50 Zeilen in `uPSRuntime` | – |
| #268 | Platform support FMX | 2023 | außer Reichweite | Unter Delphi bekommen nur `cpuarm`/`cpuarm64` `empty_methods_handler`; die Ziel-RTL von Android, iOS, macOS fehlt hier | – |
| #255 | delphi 11 is case sensitive | 2021 | behoben | Ursache ist keine Groß-/Kleinschreibung, sondern ein unregistrierter Property-Typ: `RegisterProperty` verwarf die Property still. Jetzt Opt-in `StrictPropertyRegistration`, `RegisterPublishedProperty` liefert False (unser #307); `calls.register.errors` | – |
| #246 | packed and bitpacked records | 2021 | `packed` behoben, `bitpacked` Feature-Wunsch | `upstream.i246 packed record`, `lang_type.record packed`; `upstream.i246 bitpacked record` pinnt `ecUnknownType` | – |
| #242 | Run at Linux64 bits on docker | 2021 | außer Reichweite | Delphi Linux64 hier nicht baubar; siehe #208 | – |
| #208 | Unable to compile PascalScript_Core_D26.dpk for Linux64/MacOS64 | 2019 | außer Reichweite, vermutlich besteht | Der `Val`-Fehler in `uPSUtils` ist behoben (#299). Offen nach Lesen: `MyAllMethodsHandler` und `PutOnFPUStackExtended` sind Assembler, unter Delphi aber nur für ARM abgeschaltet; x86_64-POSIX (LLVM-Backend, kein `asm`) bräuchte `empty_methods_handler` und `InvokeCall.inc`; dazu ist `LongInt` laut dem Kommentar von Vizit0r auf POSIX64 64 Bit breit (Embarcadero-Doku, hier nicht nachgemessen). Mittlerer Aufwand, braucht die Linux64-RTL | – |
| #198 | Dynamic array result types cause Access Violation in FPC | 2019 | behoben | `upstream.i198` auf fpc-w32/w64 und allen Delphi (unsere #301, #315) | – |
| #154 | FPC 3 - Constructors doesn't work from script | 2017 | behoben (Windows) | `upstream.i154` auf fpc-w64 (`TStringList.Create`, `TComponent.Create(nil)`); Linux x64 nicht prüfbar | – |
| #150 | AV: FPC X64 OPENARRAY | 2017 | behoben | `upstream.i150` ×2 (Builtin `Format` und nativer cdRegister-Aufruf) auf fpc-w64 | – |
| #148 | Idea: RTTI class import during compilation | 2017 | Feature-Wunsch | teils: `AddType(PTypeInfo)`, `AddRecordWithRTTI` (unser #311) für Typen; Klassen per RTTI nicht | – |
| #145 | Character Encoding Problem (MessageBoxW) | 2017 | behoben | `upstream.i110 i145`: `lstrlenW` mit `PWideChar`, `PChar` und `string`, Nicht-ASCII-Text; `libs_dll.PWideChar` (Unicode-Delphi mit `PS_NATIVESTRINGS`) | – |
| #143 | Invalid pointer operation of TPSScript.OnFindUnknownFile | 2016 | behoben | `hostcomp.script: uses, OnFindUnknownFile` | – |
| #136 | PascalScript & Lazarus 1.6 | 2016 | behoben (1, 2), (3) ohne LCL nicht prüfbar | (1) FPC baut, Matrix fpc-w32/w64; (2) `upstream.i136` auf FPC; (3) Script-Ereignis an Steuerelementen auf Delphi: `hostvcl.TScrollBox.OnClick` u. a. | – |
| #132 | Calling RaiseException in script lead to resource leak | 2016 | behoben | `upstream.i132` ×2, unter `-leaks -dirty` ohne Leck: die Exception wird nach `ExceptionProc` freigegeben | – |
| #131 | Class property helpers change | 2016 | Feature-Wunsch | Helfer bleiben `procedure(Self; var Value)`; der Generator kann sie erzeugen | – |
| #121 | assignment expected for call | 2015 | behoben | `upstream.i121` (Interface-Methode als Anweisung, Objekt an Interface-Variable), `calls.assign.intf.fromobject` | – |
| #120 | btClass Return Type not implemented in arm | 2015 | behoben, nur gelesen | `arm.inc`: `btClass` im Result-Fall. `arm.inc` steckt in keinem Standard-Build mehr (FPC-ARM nimmt `InvokeCall.inc`) und wird hier nicht gebaut | c658c9a |
| #112 | Possible bug with TDateTime type | 2015 | nicht reproduzierbar (Windows), Linux nicht prüfbar | `upstream.i112` auf allen Windows-Konfigurationen; der SysV-Pfad (#324) ist hier nicht testbar | – |
| #110 | Add PWideChar type | 2015 | behoben | `upstream.i110 i145`, `ops_types`/`ops_str` mit `PWideChar` (`PS_NATIVESTRINGS`) | – |
| #109 | Add support for COM enumerators/collections | 2015 | Feature-Wunsch | kein for-in (#52); `IEnumVARIANT` nur über einen Host-Import | – |
| #100 | No error message when dynamic dll does not exist | 2015 | teilweise behoben | `upstream.i100`: `LoadData` liefert False, `erCannotImport`, der Text nennt die DLL, allerdings roh (Importdeklaration mit `#0`-Trennern). `TPSScript.Compile` gibt False ohne Compiler-Meldung zurück, der Host muss den Exec-Fehler lesen. `libs_dll.no such library` u. a. | – |
| #88 | TFileStream not useable in FPC | 2014 | behoben | `upstream.i88`, `libs_classes.TFileStream.Create` auf fpc-w32/w64 | – |
| #85 | 'Unable to register type TDrawItemEvent' | 2014 | behoben | `uPSC_stdctrls` registriert `TDrawItemEvent` mit `TOwnerDrawState`; `hostvcl.TListBox.OnDrawItem`, `hostvcl.TComboBox.OnDrawItem` | – |
| #74 | Support for local constants | 2014 | Feature-Wunsch, besteht | `upstream.i74`, known; `lang_rout.local const` in `conformance.md` | – |
| #71 | Unicode version: Code type check bug | 2013 | besteht | `upstream.i71` ×2, known: Objekt an Integer-Parameter und Integer an Objekt-Parameter kompilieren. Gleiche Lockerheit bei der Zuweisung (`ops_obj.object to int`). Verschärfen ändert das Verhalten bestehender Scripts, also Sache des Users | – |
| #59 | Clean up (PascalScriptFCL.lpk) | 2013 | außer Reichweite | keine Lazarus-Pakete in unserem Baum | – |
| #57 | FCL(runtime) package fix | 2013 | außer Reichweite | Patch nicht mehr abrufbar, keine `.lpk` bei uns | – |
| #54 | Demos and Lazarus | 2013 | außer Reichweite | keine Samples in unserem Baum | – |
| #52 | for X in Y do | 2013 | Feature-Wunsch | `upstream.i52` pinnt `ecTypeMismatch` | – |
| #35 | Record properties doesn't work in class | 2013 | behoben | `upstream.i35` (`lkomp.Value.dblResult`) | – |
| #33 | AV when we use delphi function with 'array of const' parameters in FPC | 2013 | behoben | `upstream.i33` auf fpc-w32/w64 | – |
| #27 | Unicode string concatenation | 2012 | behoben | `upstream.i27` (`'abc' + #1074#1099`, Vergleiche), Unicode-Builds | – |
| #21 | Check support of Int64 variables | 2012 | behoben | `upstream.i21` (bis `$7FFFFFFFFFFFFFFF`) | – |
| #20 | Add methods and properties for data navigation for data table | 2012 | behoben | `uPSC_DB`: `First`, `Last`, `Next`, `Prior`, `MoveBy`, `EOF`, `BOF`; `hostdb.TDataSet.First, Last, Next, Prior, MoveBy()`, `hostdb.TDataSet.EOF` | – |
| #19 | PascalScript isn't compiled with FPC 2.6.1+Win x64 | 2012 | behoben | `x64.inc` nimmt `PtrUInt` unter FPC; Matrix fpc-w64; Konstruktoren `upstream.i154` | – |
| #17 | Unit Importing new feature request | 2012 | alter Importer | an den Generator | – |
| #16 | Invalid Jump? | 2012 | besteht | `upstream.i16`, known: `goto` aus einem `case`-Zweig zu einem Label des umgebenden Blocks ergibt `ecInvalidJump`. Ursache: `case` (wie `for`) hält Temporäre auf dem Stack, ein Sprung nach außen müsste sie abräumen wie `Break`. Compiler-Eingriff mittlerer Größe | – |
| #15 | Wrong error position for "period ('.') expected" | 2012 | behoben | `upstream.i15`: ohne und mit Dateinamen Zeile 3, Spalte 4; `hostpp.*` | – |
| #14 | TBits methods doesn't work properly | 2012 | behoben | `upstream.i14`, `libs_classes.TBits.all` | – |
| #13 | Label/Goto unsupported? | 2012 | behoben | `upstream.i13` ×2, auch hinter `uses` | – |
| #12 | TestApp sample is broken | 2012 | behoben (Rechnung), Sample außer Reichweite | `upstream.i12`; `writeln` fehlt der Sample-App, Samples gibt es bei uns nicht | – |
| #10 | Retest PS samples on Linux | 2012 | außer Reichweite | keine Samples, kein Linux | – |
| #9 | Some methods declared incorrectly in SIRegisterTPARSER | 2012 | behoben | `uPSC_classes`: `Error(Ident: string)`, `TokenInt: Int64`; `libs_classes.TParser.Error`, `libs_classes.TParser.tokens` | – |
| #8 | AV when assign a new event to TDataSet.OnNewRecord | 2012 | behoben | `hostdb.TDataSet.OnNewRecord` | – |
| #6 | PChar bug | 2012 | behoben | `upstream.i6`, auch auf D7 im Ansi-Modus | – |
| #4 | TestApplication raises AV | 2012 | außer Reichweite | Sample, nicht in unserem Baum | – |
| #2 | Add BCD variant support | 2012 | besteht | `upstream.i2`, known: `v / 4` auf einem BCD-Variant nimmt den `div`-Zweig und wirft. Ursache: ein Opcode für `/` und `div` (der QUIRK in `ops_variant`); gehört zu Block B (Bytecode-Build 24) | – |
| #1 | Debug sample doesn't compile in 3.0.49.861 | 2012 | außer Reichweite | Sample, nicht in unserem Baum | – |

## Zählung

| Urteil | Anzahl | Issues |
|---|---|---|
| behoben | 28 | #296, #286, #255, #198, #154, #150, #145, #143, #136, #132, #121, #120, #110, #88, #85, #35, #33, #27, #21, #20, #19, #15, #14, #13, #12, #9, #8, #6 |
| behoben bis auf einen Feature-Wunsch | 1 | #246 (`packed` ja, `bitpacked` nein) |
| teilweise behoben | 1 | #100 |
| besteht | 4 | #2, #16, #71, #275 |
| nicht reproduzierbar | 1 | #112 (Windows) |
| Feature-Wunsch | 6 | #52, #74, #109, #131, #148, #276 |
| alter Importer | 2 | #17, #279 |
| außer Reichweite | 9 | #1, #4, #10, #54, #57, #59, #208, #242, #268 |

## Was noch zu tun wäre

1. **#275, dynamische Methoden:** `RegisterVirtualMethod` (oder ein neues `RegisterDynamicMethod`) sucht in der DMT, ruft über den Selektor. Nur `uPSRuntime`, etwa 50 Zeilen, testbar auf allen Delphi.
2. **#16, goto aus case/for:** Der Sprung muss die Temporären des Blocks abräumen wie `Break`. Compiler, nach der Overload-Arbeit nebenan.
3. **#2, `/` gegen `div` bei Variants:** eigener Opcode, mit Bytecode-Build 24 (Block B).
4. **#71:** Klasse ↔ Integer bei Argumenten und Zuweisungen verschärfen? Entscheidung des Users, bricht womöglich alte Scripts.
5. **#100:** Die Meldung beim fehlenden DLL-Import lesbar machen (Name und DLL statt Rohdeklaration), und ob `TPSScript.Compile` einen `LoadData`-Fehler als Meldung aufnimmt.
6. **#324, SysV:** Mit FPC für Linux testen und übernehmen (Download nur mit OK des Users).
7. **`FPC_UNICODE`:** `uPSR_SysUtils` und `uPSR_dateutils` ohne `var string`/`PChar` an die RTL (oder gleich vom Generator), dann ein Matrix-Eintrag für `FPC_UNICODE`.
8. **#208, Delphi POSIX64:** `empty_methods_handler` und `InvokeCall.inc` für x86_64 ohne Windows, `LongInt`-Breite; braucht die Linux64-RTL.

## Nebenfund

`TPSPascalCompiler.Compile` liefert False **ohne jede Meldung**, wenn `OnUses` den Namen `SYSTEM` ablehnt. Gefunden beim Schreiben von `upstream.i15`; kein Upstream-Issue, nicht behoben.
