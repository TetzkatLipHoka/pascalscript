# Script gegen Delphi

Generiert von `TestCases/tools/gen_mega.py`: Ausdrücke, die Script und Delphi verschieden behandeln.
Alles hier ist gemessen, nicht jede Abweichung ist ein Fehler.

## smoke

### Script nimmt an, Delphi lehnt ab (1)

- `Boolean from Integer`: `i := 1; b := i; RB(b);`: E2010 Incompatible types: 'Boolean' and 'Integer'
