# NexusDB-Serie: unabhängige Prüf-Suite

Prüft die rund 690 Fixes der NexusDB-Serie ([remobjects/pascalscript#325](https://github.com/remobjects/pascalscript/pull/325) bis #333, Ref `refs/pr/333`). Die Serie bringt selbst keine Tests mit. Die Erwartungen stammen aus den Fix-Beschreibungen, nicht aus einem Merge-Ergebnis. Dieselbe Quelle läuft auf Upstream, #333, dem Workdir und dem Gesamtstand, der die Serie übernommen hat.

## Aufruf

Eintrag ist `NexusChecks.dpr`, die Checks stehen in `chk_*.inc` (je Bereich eine Datei). Bauen wie die übrigen Testprogramme, mit dem Quellbaum im Such- und Include-Pfad:

```bash
C:/Delphi/12.3/bin/dcc32.exe -B -Q "-NSSystem.Win;Winapi;System;Vcl;Data" -I<tree> -U<tree> -E<out> -N<out> [-DPS_NATIVESTRINGS] NexusChecks.dpr
```

| Schalter | Wirkung |
|---|---|
| (keiner) | alle Checks; ein gefundener Fehler meldet `SKIP [bug: ...]`, Exit-Code 0 |
| `-strict` | ein gefundener Fehler ist `FAIL`, Exit-Code 1 |
| `-only C24` | ein Check |
| `-list` | Ids und Titel |
| `-eval f.pas` | ein Skript mit dem Host der Checks ausführen und seine Ausgabe zeigen |
| `-timeout 30` | Sekunden je Check, Standard 20 |

Jeder Check läuft in einem eigenen Kindprozess. Ein Absturz, ein zerstörter Stack oder ein Hänger trifft deshalb nur diesen Check. Ein `SKIP` ohne `bug:` heißt, dass der Check hier nicht anwendbar ist (Plattform, fehlende API).

Eine Zeile lautet `FAIL: C24 f0c425e | Titel [Beobachtung]`: Id, Commit der Fix-Liste, Titel. Im Quelltext steht über jedem Check die zitierte Fix-Zeile.

Die ganze Messung wiederholt:

```bash
python TestCases/NexusDB/measure.py "<fork-clone>" <leerer-arbeitsordner>
```

Das Skript extrahiert die Bäume per `git archive` in den Arbeitsordner, baut dort und schreibt die Rohausgaben. Ein dritter Parameter ersetzt den Ref des Gesamtstands. Einzelergebnisse aller Konfigurationen stehen in [matrix.md](matrix.md).

## Ergebnis

Stand: Delphi 12.3, `-strict`, 328 Checks. Workdir `30498a5` und Gesamtstand `f644b3c` (`claude/nexusdb-noncore-786374`), beide mit `-DPS_NATIVESTRINGS`; Upstream `20c4c18`, #333 `ffbea65`. Jede Zelle ist PASS/FAIL/SKIP. Der Buchstabe einer Id nennt den Bereich: C Compiler, U uPSUtils, R Runtime, K Aufrufschicht, D Debugger, L DLL, B DB, P Präprozessor, H Classes/DateUtils, V VCL, M Komponenten.

**Standardkonfiguration** (auf D12 der RTTI-Aufrufpfad `InvokeCall.inc`):

| Bereich | Checks | Upstream 32 | Upstream 64 | #333 32 | #333 64 | Workdir 32 | Workdir 64 | Gesamtstand 32 | Gesamtstand 64 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Compiler | 132 | 13/115/4 | 10/119/3 | 127/1/4 | 128/1/3 | 21/110/1 | 18/114/0 | 122/9/1 | 123/9/0 |
| uPSUtils | 4 | 0/4/0 | 0/4/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 |
| Runtime | 71 | 12/59/0 | 10/60/1 | 67/4/0 | 66/4/1 | 14/57/0 | 14/56/1 | 66/5/0 | 65/5/1 |
| Aufrufschicht | 22 | 15/7/0 | 15/7/0 | 18/4/0 | 18/4/0 | 15/7/0 | 15/7/0 | 21/1/0 | 21/1/0 |
| Debugger | 9 | 4/5/0 | 4/5/0 | 9/0/0 | 9/0/0 | 5/4/0 | 5/4/0 | 9/0/0 | 9/0/0 |
| DLL | 7 | 2/4/1 | 2/4/1 | 7/0/0 | 7/0/0 | 2/4/1 | 2/4/1 | 7/0/0 | 7/0/0 |
| DB | 11 | 1/10/0 | 1/10/0 | 11/0/0 | 11/0/0 | 0/11/0 | 0/11/0 | 10/1/0 | 10/1/0 |
| Präprozessor | 20 | 3/17/0 | 3/17/0 | 20/0/0 | 20/0/0 | 4/16/0 | 4/16/0 | 20/0/0 | 20/0/0 |
| Classes/DateUtils | 17 | 1/16/0 | 1/16/0 | 17/0/0 | 17/0/0 | 4/13/0 | 4/13/0 | 17/0/0 | 17/0/0 |
| VCL | 23 | 2/21/0 | 2/21/0 | 23/0/0 | 23/0/0 | 6/17/0 | 6/17/0 | 22/1/0 | 22/1/0 |
| Komponenten | 12 | 0/12/0 | 0/12/0 | 12/0/0 | 12/0/0 | 1/11/0 | 1/11/0 | 12/0/0 | 12/0/0 |
| **Summe** | **328** | **53/270/5** | **48/275/5** | **315/9/4** | **315/9/4** | **76/250/2** | **73/253/2** | **310/17/1** | **310/17/1** |

**Konfiguration der NexusDB-Hosts** (`-DPS_USECLASSICINVOKE -DPS_USESSUPPORT`, Aufrufpfad `x86.inc`/`x64.inc`):

| Bereich | Checks | Upstream 32 | Upstream 64 | #333 32 | #333 64 | Workdir 32 | Workdir 64 | Gesamtstand 32 | Gesamtstand 64 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Compiler | 132 | 11/120/1 | 8/124/0 | 131/0/1 | 132/0/0 | 21/110/1 | 18/114/0 | 122/9/1 | 123/9/0 |
| uPSUtils | 4 | 0/4/0 | 0/4/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 |
| Runtime | 71 | 11/60/0 | 9/61/1 | 69/2/0 | 68/2/1 | 15/56/0 | 15/55/1 | 68/3/0 | 67/3/1 |
| Aufrufschicht | 22 | 9/13/0 | 14/8/0 | 22/0/0 | 22/0/0 | 9/13/0 | 14/8/0 | 22/0/0 | 22/0/0 |
| Debugger | 9 | 4/5/0 | 4/5/0 | 9/0/0 | 9/0/0 | 5/4/0 | 5/4/0 | 9/0/0 | 9/0/0 |
| DLL | 7 | 2/4/1 | 2/4/1 | 7/0/0 | 7/0/0 | 2/4/1 | 2/4/1 | 7/0/0 | 7/0/0 |
| DB | 11 | 1/10/0 | 1/10/0 | 11/0/0 | 11/0/0 | 0/11/0 | 0/11/0 | 10/1/0 | 10/1/0 |
| Präprozessor | 20 | 3/17/0 | 3/17/0 | 20/0/0 | 20/0/0 | 4/16/0 | 4/16/0 | 20/0/0 | 20/0/0 |
| Classes/DateUtils | 17 | 1/16/0 | 1/16/0 | 17/0/0 | 17/0/0 | 4/13/0 | 4/13/0 | 17/0/0 | 17/0/0 |
| VCL | 23 | 2/21/0 | 2/21/0 | 23/0/0 | 23/0/0 | 6/17/0 | 6/17/0 | 22/1/0 | 22/1/0 |
| Komponenten | 12 | 0/12/0 | 0/12/0 | 12/0/0 | 12/0/0 | 1/11/0 | 1/11/0 | 12/0/0 | 12/0/0 |
| **Summe** | **328** | **44/282/2** | **44/282/2** | **325/2/1** | **325/2/1** | **71/255/2** | **73/253/2** | **313/14/1** | **313/14/1** |

So lesen sich die Zahlen:

- #333 besteht in der NexusDB-Konfiguration alles bis auf zwei Checks (R23, R25). In der Standardkonfiguration kommen die Lücken im RTTI-Pfad dazu, siehe „Fehler in der Serie".
- Das Workdir hat bisher nur uPSUtils aus der Serie übernommen, was man an der Zeile uPSUtils sieht. Der Kern der Serie fehlt noch, deshalb liegt es nahe bei Upstream.
- Der Gesamtstand liegt nahe bei #333. Die verbleibenden Unterschiede erklärt der nächste Abschnitt.
- Mehrere Läufe hintereinander ergaben dieselben Urteile für alle Checks.

## Gesamtstand gegen #333

Der Gesamtstand (`f644b3c`) scheitert an 17 Checks in der Standardkonfiguration und an 14 in der NexusDB-Konfiguration, jeweils auf Win32 und Win64. **Kein einziger scheitert an der Breite des Script-Char.** Die Ursachen sind nachgelesen, die Vorschläge in einer Scratch-Kopie gemessen.

| Checks | Beobachtung | Art | Ursache und gemessener Vorschlag |
|---|---|---|---|
| R49, B11, V11 | Event-Property lesen stoppt mit „Could not call proc", alle Konfigurationen | **Lücke im Merge**, Folge von `PS_NATIVESTRINGS` | `uPSRuntime.pas:14854` nimmt `FindType2(btPChar)` als rohen Zeigerträger. Im Native-Modus hat ein Skript diesen Typ nicht. Der übernommene nil-Fix macht aus der AV des Workdirs nur eine Weigerung. Mit `btPWideChar` im Native-Modus bestehen alle drei. |
| C42, C72–C78, C83 | `if wb`, `b := wb`, `RB(wb)` und `[wb]` melden Type mismatch, alle Konfigurationen | **Baum-Regel, nicht die Serie:** die Regel stand schon vor dem Merge da | `uPSCompiler.pas:4047` lässt Enums nur bei gleichem Namen zu (`p1.Name = p2.Name`, seit dem Baseline `b08915f`). Upstream und #333 erlauben jedes Enum auf jedes Enum. Die WordBool-Fixes der Serie laufen dadurch ins Leere. Delphi nimmt `if wb` (gemessen). Mit `(p1.Name = p2.Name) or (IsBoolean(p1) and IsBoolean(p2))` bestehen alle neun, verschiedene Enums bleiben getrennt. Das ist eine Entscheidung über eure strenge Regel. |
| R08 | `array of const` mit nicht gesetztem Element: AV, nur Standardkonfiguration | **Baum-Code ohne nil-Prüfung** | `InvokeCall.inc:360` liest `elemIFC.aType.BaseType` ohne Prüfung. Die Zeile stammt aus dem eigenen `elemTypes`-Code, den #333 nicht hat. Mit einer Prüfung meldet der Check „Could not call proc" wie #333, bleibt also rot wie dort. |
| R23, R25 | `b div i` und `c div i` | Fehler der Serie, mitübernommen | siehe „Fehler in der Serie", Punkt 2 |
| R07, K20 | „Could not call proc", nur Standardkonfiguration | Grenze der Serie, mitübernommen | siehe „Fehler in der Serie", Punkt 3 |

Mit diesen drei Änderungen (Trägertyp, Boolean-Ausnahme, nil-Prüfung) ergibt die Scratch-Kopie 322/5/1 in der Standardkonfiguration und 325/2/1 in der NexusDB-Konfiguration, auf Win32 und Win64. Der zweite Wert ist genau der von #333. Die Kopie liegt nicht im Repo, und `PascalScriptTestSuite` ist darauf nicht gelaufen.

Der Gesamtstand ist an einer Stelle besser als #333: C11, K09, K10 und K16 bestehen auch im RTTI-Pfad, Punkt 1 unter „Fehler in der Serie" ist dort also behoben.

Wegen des breiten Script-Char bestehen diese Checks schon auf dem Workdir vor dem Merge. Sie belegen dort nichts über die übernommenen Fixes, weil die ANSI-Umwandlung, die sie prüfen, im Native-Modus wegfällt: C02, C34, C36, C46, C47, C49, H10–H12, R19, V13, V21–V23.

## Fehler, die im Workdir heute bestehen

Stand `30498a5`, also vor dem Merge. Was davon im Gesamtstand noch offen ist, steht im Abschnitt davor. Sortiert nach Schwere. Gemessen auf Win32 und Win64 in beiden Konfigurationen, Abweichungen sind genannt. Die Ids führen zur genauen Beobachtung in [matrix.md](matrix.md).

### 1. Absturz, überschriebener Speicher, Hänger bei gültigen Skripten

| Fehler | Checks |
|---|---|
| **Nur im Workdir, Upstream nicht betroffen:** Das Lesen einer Event-Property über ihren Helper (`e := sl.OnChange`) löst eine AV aus. `uPSRuntime.pas:13424` holt `FindType2(btPChar)`. Unter `PS_NATIVESTRINGS` hat ein Skript diesen Typ nicht, die Rückgabe ist nil, und `CreateHeapVariant(nil)` liest die Größe von nil (gemessen: nil im Workdir, gesetzt auf Upstream und #333). Der Fix der Serie an `CreateHeapVariant` macht daraus nur eine Weigerung; das Lesen braucht einen Trägertyp, den es im Native-Modus gibt. | R49, B11, V11 |
| `SetLength` über die Longint-Größe hinaus: Der Prozess stirbt am Heap-Überlauf | R09 |
| `TStringStream.Create`, `TParser.Create`: AV durch Sprung auf eine Stack-Adresse | H06, H07, H09 |
| Native Routine ruft das Skript zurück und der Stack wächst: Ergebnis und var-Parameter landen in freigegebenem Speicher und gehen verloren | R32, K17, K18, K19 |
| `Include`/`Exclude` jenseits der Set-Größe überschreibt das nächste Feld; `ShortCutToKey` schreibt ein Byte hinter die Variable | R16, R17, V04 |
| Index vom Typ Int64 wird auf 32 Bit gekürzt: Schreibt `a[0]` statt die Grenze zu prüfen | C48, C51, C52, R31 |
| `TParams.Create`, `TCollection.Create`, `TParam.AsBlob`: AV beim ersten Zugriff | B01, H05, B10 |
| `case F.N of` (Feld eines Record-Ergebnisses): AV in `Compile` | C71 |
| `while F.N < 3` (Feld eines Record-Ergebnisses) liest den Wert einmal: Endlosschleife | C69 |
| Aufruf über eine nil-Prozedurvariable startet den Hauptblock neu: Endlosschleife (Upstream nur in der klassischen Konfiguration, im Workdir in beiden) | R45 |
| Script-Prozedur als Methode: Der native Aufrufer bekommt seinen Record überschrieben, weil der Wert-Parameter keine eigene Kopie ist | R68 |
| `array of const` mit nicht gesetztem Element: AV beim Aufräumen (Standardkonfiguration) | R08 |
| Nur klassischer Aufrufpfad: cdecl-Methode bekommt Self an falscher Stelle, Open Array unter cdecl/stdcall/safecall, Int64-Ergebnis unter cdecl ohne Parameter, Ergebnis ohne Result-Zeiger | K02, K05, K06, K07, K11, K21, K22 |

### 2. Host-API: AV oder Hänger bei legaler Benutzung

| Fehler | Checks |
|---|---|
| `GetProcAsMethodN` einer Host-Routine, Script-Methode nach dem Skriptende aufgerufen | R58, R59 |
| Class-Importer mit `CreateAndRegister`/AutoFree: Zweites `LoadData` löst eine AV aus | R63 |
| Gespeicherte native Methode, die wirft: AV statt Exception im Skript | R70, R71 |
| `CreateHeapVariant(nil)` | R65 |
| Fortgesetzter Lauf endet pausiert, der nächste Lauf geht hinter das Skriptende; `Pause` in `RunProc` verliert den Rest der Routine; `RunProcP` mit Record-Ergebnis liefert Müll statt Null | R60, R61, R66 |
| AV in `Compile` bei fehlerhaftem Skript: `[nil]`, `a[nil]`, `s[nil]`, `s[1] := nil`, `Pos(nil, ...)`, `Length(nil)`, `Low(nil)`, `High(nil)`, `Include(s, nil)`, Array-Element als Aufruf ohne Ergebnis; `AddDelphiFunction` außerhalb einer Kompilierung | C15–C23, C115, C132 |
| `1e5000` bei unmaskierten FP-Exceptions: Exception aus `Compile` | C91 |

### 3. Falsches Ergebnis ohne Fehlermeldung

| Fehler | Checks |
|---|---|
| Casts: `i := Byte(x)` ergibt 300, `g := Integer(c)` ergibt 4294967295, leerer Variant bleibt leer | C24–C28 |
| `Round`/`Trunc` über 32 Bit: 705032704 statt 5000000000 | C55 |
| Vergleiche ganzer Zahlen lesen rechts in der Breite von links: `Byte(0) < Integer(-1)` ist True | C31, R12 |
| `div`/`mod` mit gemischter Breite oder Vorzeichen | C37–C39, R21–R26 |
| Negation und `not` in fremder Breite: `-Byte(1)` ist 255, `(-b) < 0` ist False, `Ord(a) - Ord(b)` nie negativ | C32, C40, C41, C44, C45, C50, C53, C56, C57 |
| `for`: Endwert wird je Durchlauf neu berechnet, Reihenfolge Start/Ende falsch, `F.N` als Grenze stoppt mit Out Of Stack Range | C58, C59, C66–C68 |
| `Break` in try/finally oder Except läuft weiter; `Break` aus `with`/`case` lässt Werte auf dem Stack, lokale Variable liest danach falsch | C60, C62–C64, R29, R30 |
| `High` eines Enums mit zwei Werten ist 255; Enum-Cast behält 32 Bit; Konstantenausdruck liest die letzte statt die erste Registrierung eines Namens | C03, C30, C43 |
| Unit-Text ohne Unit-Kopf: Der Hauptblock des Programms läuft nicht | C119 |
| `with a[i].S, b[i].U` in einer Schleife: Zweiter Durchlauf stoppt mit Null Pointer Exception | C118 |
| `Copy(c, 2, 1)` eines Char liefert ein Zeichen statt leer; `UnixToDateTime` vor 1899 einen Tag daneben | C33, H17 |
| Exceptions: `ExceptionParam` und `RaiseLastException` im verschachtelten try des Handlers leer oder wirkungslos; `Exit`/`Break` aus finally lässt die Exception wieder auftauchen; zweites finally vom eigenen except gefangen; Host behandelt die Exception einer Script-Routine, und das Skript läuft kaputt weiter | R33–R41 |
| Dynamische Arrays: Selbstzuweisung über var-Parameter leert, `SetLength` auf gleiche Länge teilt weiter, negatives `SetLength` leert | R02, R03, R10 |
| Vergleich Currency/Real und AnsiString/Wide falsch; Text gegen numerischen Variant vergleicht als Text | R14, R15, R48 |
| `[wb]` für `array of Boolean`, `wb or WordBool(0)`, gescheitertes `as` überschreibt das Ziel, Host-Set-Konstante wird verändert, `#$1F600` wird abgeschnitten | C76, C83, C99, C117, C93 |
| Nur Win64: Currency-Konstanten verlieren Nachkommastellen, `Single`-Cast | C29, C35, C54, C96 |
| Published-Fallback speichert Enum-Wert außerhalb des Delphi-Typs, schiebt zu breites Set durch vier Bytes, leert ein zurückgeschriebenes Event | R55, R56, R69 |
| `TStream.Position`/`Size` über 2 GB abgeschnitten, `fmCreate` falsch ($FFFF statt $FF00, laut Fix-Zeile in 13 Florence exklusives Anlegen), virtuelle Methoden am Override vorbei | H01, H04, H13, H14 |
| VCL: `mrAll`-Konstanten falsch, `AutoHotkeys` nimmt Wert außerhalb des Bereichs, HelpContext auf 16 Bit, `TCanvas.Create` ohne Font | V01, V10, V16, V17 |
| `ptInput`..`ptResult` sind Bitmasken statt Ordinalzahlen, `ptInput` erreicht Delphi als `ptOutput` | B02 |
| Präprozessor aktiviert falschen Code: `UNDEF` nach zwei `DEFINE`, `(*)`, `(*$IFDEF*)` | P01–P03 |
| Präprozessor sonst: Tab als Trenner, `{$DEFINE}` ohne Symbol, Zustand nach Ablehnung, `Defines` teilt die Liste, Zeile/Spalte/Position nach Include, Scanner läuft hinter das Textende, `// ` am Include-Ende, Include gleichen Namens | P05, P07–P10, P12–P15, P17–P20 |
| DLL: `DllGetLastError` nach Ladefehler, verweigerter Aufruf läuft stillschweigend weiter, `UnloadDll` lädt nicht neu, `@` im Bibliothekspfad | L01, L04–L06 |
| Debugger: `Pause` und `StepInto` ohne Idle-Call laufen weiter und hinterlassen den Debugger pausiert, Positionssuche je Instruktion (quadratische Laufzeit), `GetCallStack` nennt den Hauptblock nicht | D01, D02, D06, D09 |
| TPSScript: Fehler in `SuppressLoadData`, alte Ausgabe nach Präprozessor-Ablehnung, `Script := Script` leert, `Plugins` übernimmt die fremde Collection, `TranslatePositionPos` ignoriert die Position, Kompilieren unter laufendem Skript, `SetCompiled`-Zustand | M01–M06, M08–M12 |

### 4. Gültiges Skript abgelehnt, Deklaration fehlt

| Fehler | Checks |
|---|---|
| **Nur im Workdir, Upstream akzeptiert es:** `if wb` und `b := wb` mit `WordBool` melden Type mismatch. Upstream erlaubt jedes Enum auf jedes Enum (gemessen: Delphi `if wb` geht in den then-Zweig) | C78, dazu C42, C72–C75, C77 |
| `IUnknown`/`IInterface`, var-Parameter und Prozedurtypen bei Aliasen; `Assigned` von Prozedurvariable und dynamischem Array; var Open Array nativer Routinen | C04–C12 |
| Laufzeit stoppt mit Type Mismatch oder verweigert den Aufruf: `Take([[e1]])`, `s := -v`, verschachtelter Array-Konstruktor, Vergleich Integer/Real und Integer/Currency, `Include` eines Char, gescheiterte Variant-Array-Zuweisung, nil-Interface-Casts, Array of Records an Open Array | C88, C89, C107, R07, R13, R27, R46, R47, R50–R53 |
| `StrGet2` lädt nicht, `nil.Free` stoppt, Skript darf `Succ`/`Assigned` nicht deklarieren, `repeat ... until F.Done` mit `Continue` scheitert ohne Meldung | R01, R06, C112, C113, C70 |
| Fehlende oder falsche Deklarationen: DB (`FilterOptions`, `ftSingle`, `TFieldChars`, `TFieldAttributes`, `TGuidField`, `AssignValues`, `TLookupList`), Classes (`TBits`-Default, `TParser.Error`, `CopyFrom`), VCL (`alCustom`, `ssTouch`, `PopupMenu`, `TScrollBar.Kind`, `TForm.Menu`, `lbVirtualOwnerDraw`, `BorderStyle`, `PixelsPerInch`, Menüs vor StdCtrls) | B03–B09, H03, H08, H15, V02, V03, V05–V09, V12, V15, V20 |

### 5. Fehlerhaftes Skript angenommen, Meldungen, Leaks

| Fehler | Checks |
|---|---|
| Kompiliert, obwohl falsch: `F("x").N`, `with F("x")`, `Exit(F())` verwirft den Aufruf, Operand mit Fehler, `[256]` und `[e1]` in Open Arrays, `[TObject.Create]` und `[v]` für Klassen-Arrays, Char in Enum- oder Byte-Set, Literale und Konstanten außerhalb des Bereichs, `for f(7) :=`, Array-Grenze über 32 Bit, Konstruktor für statisches Array, doppelte Parameter- und Enum-Namen, Forward mit anderen Namen, `TSizeConstraints.Create` | C79–C82, C84–C86, C90, C92, C94, C95, C97, C100, C101, C104, C106, C108, C110, C111, C114, R28, V18, H16 |
| Meldungen: `external` ohne Handler und doppelt gemeldet, unbekannter Name ohne Namen, lexikalischer Fehler und Forward in Units, `uses System` importiert doppelt, Modulname `System` bleibt hängen | C102, C105, C120–C122, C124, C125 |
| Leaks je abgelehnter Kompilierung: `AddTypeS`, berechneter Index, `with` auf zwei berechneten Zielen | C127–C129 |
| `AddClass`/`AddClassN` bei vorab deklarierter Klasse und doppelter Registrierung | C130, C131 |

## Fehler in der Serie selbst

Diese Punkte bestehen auf #333. Die Checks sind nachgeprüft, das Delphi-Verhalten ist gemessen, wo es genannt ist.

1. **Var Open Array im RTTI-Pfad: AV (C11, K09, K10, K16).** Der Compiler-Fix lässt `var a: array of T` für native Routinen zu, Upstream lehnte das beim Kompilieren ab. Der Aufruf ist nur in `x86.inc`/`x64.inc` nachgezogen. `InvokeCall.inc:423` übergibt `btArray` als einzelnen Zeiger, ohne Daten und High. In der Standardkonfiguration auf D12 wird aus der Ablehnung beim Kompilieren also eine AV zur Laufzeit, Win32 und Win64. Mit `PS_USECLASSICINVOKE` korrekt. Im Gesamtstand behoben.
2. **`b div i` und `c div i` behalten den Typ des linken Operanden (R23, R25).** `b: Byte = 10`, `i: Integer = -3`, `g := b div i` ergibt 253 statt -3, `c: Cardinal = 10` ergibt 4294967293 statt -3. Delphi 12.3 liefert auf Win32 und Win64 jeweils -3 (gemessen). Die Fix-Zeilen behandeln nur das Lesen des Divisors; `mod` stimmt (R22, R24). Alle Konfigurationen.
3. **Fixes, die den RTTI-Pfad nicht erreichen (R07, R08, K20).** Array of Records an Open Array, `array of const` mit nicht gesetztem Element und ein Event-Wert als Argument einer nativen Routine laufen nur klassisch. Im RTTI-Pfad stoppt das Skript sauber mit „Could not call proc". Das ist kein Absturz, aber die Fix-Zeilen nennen die Einschränkung nicht.

Nebenbefunde auf allen Bäumen, nicht von der Serie verursacht:

- `TPSScript.Compile` beachtet `SuppressLoadData` nur im Präprozessor-Zweig.
- Der RTTI-Pfad sucht Klassen- und Record-Ergebnisse per Name in der erweiterten RTTI. Findet er den Typ nicht, ruft er die Routine still nicht auf und das Ergebnis bleibt nil oder leer.

## Kein Beleg auf Upstream

Diese Checks bestehen auf Upstream in allen vier Konfigurationen, sind dort also kein Beleg für den Fehler. Sie bleiben als Regressionsschutz.

- **Kontrollen ohne Fix-Bezug:** K01, K03, K04, K08, K12, K13, K14, K15, R54, R57.
- **Fix behebt einen Rückschritt innerhalb der Entwicklung der Serie** („the previous release", „since"): C65, C78, C87, R20, L02, L03.
- **Upstream verhält sich hier schon richtig oder der Fehler braucht eine Lage, die der Check nicht herstellt:** C61, C98, C103, C109, R42, R43, R44, R62, R64, D03, D04, D07, D08, P04, P06, P16, H02, V14, V19. B11 und R49 bestehen auf Upstream, belegen aber den Workdir-Fehler.
- **Nur auf einer Plattform oder in einer Konfiguration Beleg:** C29, C35, C54, C96, R05 (Win64); C119–C121, C123, R45, K02, K05–K07, K11, K22 (klassisch beziehungsweise `PS_USESSUPPORT`); K21 (Win64 klassisch).

## Was ausgelassen ist

| Bereich | Fix-Zeilen | Checks | Ausgelassen, und warum |
|---|---|---|---|
| Compiler + uPSUtils (f0c425e, d984b75) | 202 + 13 | 132 + 4 | Free-Pascal-Zeilen und ältere Delphis. Zeilen, die nur Hilfsvariablen zum nächsten Eintrag benennen. Attribute, Namensauflösung über mehrere Module, AnyString-Property-Getter, NaN-Faltung. Listenwachstum bei Speichermangel, weil ein versagender Allokator fehlt. |
| Runtime (42ab35c) | 203 | 71 | Free-Pascal-Zeilen, ältere Delphis, Allokationsfehler-Pfade, Variablen nahe 2 GB. Freigabe-Reihenfolgen, die Host-Ereignisse während der Freigabe bräuchten. Manipulierter Bytecode, Debugger-Text. |
| Aufrufschicht (4866578) | 45 | 22 | Etwa die Hälfte betrifft nur Free Pascal, `arm.inc`, `arm64.inc`, `powerpc.inc` sind hier nicht baubar. Records mit 5–7 Bytes und Sets vor 10.3/10.4 sind auf D12 nicht beobachtbar (K12, K13 als Kontrolle). |
| Debugger/Disassembly (a094458) | 12 | 9 | `uPSDisassembly` hat nur eine Zeile für XE3–XE5. StepOver über eine native Routine ist nicht geprüft. |
| DLL (dae50a7) | 13 | 7 | Free-Pascal-Zeilen, `<utf8>`-Präfix vor 2009, manipulierte Deklarationsbytes. |
| DB (41c1150) | 49 | 11 | Nur, was ohne Datenquelle geht. `MoveBy`-Overrides, `TBlobField` und Lookups brauchen ein Dataset. Dazu rund 30 Free-Pascal-Zeilen. |
| Präprozessor (b5e78a8) | 20 | 20 | Modul-Zuordnung in der Zeileninformation bei Units; nur indirekt über Meldungspositionen erfasst. |
| Classes/DateUtils/std/ComObj (86293ed) | 46 | 17 | `uPSC_std` und `uPSR_comobj` haben nur Free-Pascal-Zeilen. Positionen über 2 GB im `TParser`, negative `ReadBuffer`-Länge auf Win64. `TResourceStream`, weil ohne Ressource nicht zu unterscheiden. |
| VCL (6a5f527) | 44 | 23 | Alles mit Fenster, Handle oder Zeichnen. `BeginDrag`, `GetTextBuf`, Clipboard, Fokus, geteilte Adapter zwischen Controls. Nur Deklarationen und fensterlose Objekte, plus Tastendruck und `ClientWidth`. |
| Komponenten (8b5a0b2) | 40 | 12 | `GetCodeProps` und das Befüllen gebundener Events in `uPSComponentExt`. Meldungspositionen von Units über TPSScript. |

## Was nicht verifiziert ist

- Nur D12.3 Win32 und Win64. D7, FPC und andere Delphis nicht.
- Der Gesamtstand ist als `f644b3c` gemessen. Die drei Vorschläge sind nur mit dieser Suite geprüft, nicht mit `PascalScriptTestSuite` und nicht auf D7 oder FPC. `btPWideChar` als Träger ist auf Win32 und Win64 ohne Absturz gelaufen; einen Leak-Check dafür gibt es nicht.
- V21 und V22 brauchen Code Page 1252, sonst melden sie SKIP. Dieser Rechner hat 1252.
- Erwartungen stammen aus den Fix-Beschreibungen. Gegen Delphi selbst gemessen sind nur R22–R25 und das `if wb`-Verhalten.
- Die Leak-Checks messen das Wachstum über wiederholte Läufe, mit Grenze 8 Bytes je Lauf. Kleinere Leaks bleiben unsichtbar.
- D09 vergleicht Laufzeiten (Faktor 8 bei flachen Kosten, Grenze 24, schnellster von drei Läufen).
- Die Reihenfolge in der Schwere-Liste ist meine Einschätzung, nicht gemessen.

## Nachtrag: Stand nach den Korrekturen

Die Tabellen oben sind der Messstand `f644b3c`. Danach kamen in dieses Repo:

- die Boolean-Regel (jeder Boolean-Typ nimmt jeden anderen über seine Wahrheit, auch gemischt in `and`, `or`, `xor`, `=`, `<>`, geprüft gegen Delphi in `TestCases/Probe/ProbeBooleans.dpr`);
- die Integer-Regel: Operatoren rechnen im Typ, den Delphi nimmt, statt im linken Typ (R23, R25, geprüft in `TestCases/Probe/ProbeIntOps.dpr`, generiert von `TestCases/tools/gen_intops.py`, 2886 Kombinationen gegen den Compiler);
- im Rtti-Pfad: der Träger `btPWideChar` beim Lesen von Event-Properties (R49, B11, V11), ein leeres Element in `array of const` als nil-Zeiger (R08), offene Arrays von Records (R07), Event-Werte als Argument (K20, auf Win64 per Referenz);
- ein Leak-Check fürs Lesen von Events (329 Checks).

| `-strict` | PASS | FAIL | SKIP |
|---|---:|---:|---:|
| D12.3 und D13.2, Win32 und Win64, Standard | 328 | 0 | 1 |
| D12.3, Win32 und Win64, klassisch | 328 | 0 | 1 |

`TestCases/tools/matrix.py` wiederholt diese Abnahme samt Suite und Probes, auch auf D7.

Kein Fehler, aber wissenswert: Jede Script-Routine, die einmal einem nativen Event zugewiesen wurde, hinterlässt einen Datensatz von 12 Byte (Win32) bzw. 24 Byte (Win64) je Lauf und Routine. Die Serie gibt ihn absichtlich nie frei (`PFree`), damit ein Event, das das Script überlebt, sauber abgelehnt wird, statt ins Leere zu springen. Gemessen auf diesem Baum und auf `refs/pr/333`.
