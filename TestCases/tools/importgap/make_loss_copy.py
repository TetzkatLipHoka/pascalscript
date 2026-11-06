#!/usr/bin/env python3
"""make_loss_copy.py - copy uPSCompiler.pas OUTSIDE the repo and add logging
for every silently dropped registration:

  * TPSCompileTimeClass.RegisterProperty  - property type unknown -> dropped
  * TPSCompileTimeClass.RegisterMethod    - signature does not parse -> False

    python make_loss_copy.py <outdir>

Writes <outdir>/uPSCompiler.pas (patched) and <outdir>/uPSLoss.pas (the log
sink).  Build psdump.dpr with -DPSLOSS and -U<outdir> BEFORE -U<repo>.
"""
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))

LOSS_UNIT = """unit uPSLoss;
interface
uses Classes;
var
  PSLossLog: TStrings = nil;
  PSLossLastType: string = '';
procedure PSLossAdd(const Kind, Cls, A, B, C: string);
implementation
procedure PSLossAdd(const Kind, Cls, A, B, C: string);
begin
  if PSLossLog <> nil then
    PSLossLog.Add(Kind + #9 + Cls + #9 + A + #9 + B + #9 + C);
end;
end.
"""


def patch(src):
    n = 0
    # 1. log unit into the implementation uses
    i = src.index('\nimplementation')
    j = src.index('\n  Classes;', i)
    src = src[:j] + '\n  uPSLoss, Classes;' + src[j + len('\n  Classes;'):]
    n += 1
    # 2. RegisterProperty: remember the unresolved type word, log on drop
    old = 'FType := FOwner.FindType(FastUpperCase(grfw(pt)));'
    assert src.count(old) == 1, 'grfw anchor'
    src = src.replace(old, 'PSLossLastType := string(grfw(pt)); '
                      'FType := FOwner.FindType(FastUpperCase(tbtString(PSLossLastType)));')
    m = re.search(r'(    if FType = nil then\r?\n    begin\r?\n      p\.Free;)', src)
    assert m, 'drop anchor'
    src = src[:m.end()] + ("\n      PSLossAdd('PROP', string(Self.FType.OriginalName), "
                           "string(PropertyName), string(PropertyType), PSLossLastType);") + src[m.end():]
    # 3. RegisterMethod: a failed ParseMethod is silent unless DEBUG
    old = '{$IFDEF DEBUG} raise EPSCompilerException.CreateFmt(RPS_UnableToRegister, [Decl]); {$ENDIF}'
    assert src.count(old) == 1, 'method anchor'
    src = src.replace(old, "PSLossAdd('METHOD', string(Self.FType.OriginalName), string(Decl), '', ''); " + old)
    return src


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(REPO, 'uPSCompiler.pas'), 'r', encoding='latin-1', newline='') as f:
        src = f.read()
    with open(os.path.join(outdir, 'uPSCompiler.pas'), 'w', encoding='latin-1', newline='') as f:
        f.write(patch(src))
    with open(os.path.join(outdir, 'uPSLoss.pas'), 'w', encoding='ascii', newline='') as f:
        f.write(LOSS_UNIT)
    print('wrote', outdir)


if __name__ == '__main__':
    main(sys.argv[1])
