"""uPSC_Dialogs, uPSR_Dialogs: the routines of Delphi's Dialogs the generated library imports, one test per routine of
Delphi 13.2 under the guard of the spaces it is in. CreateMessageDialog makes a form and shows none: against Delphi.
Every other routine opens a window and waits for a user (MessageDlg, ShowMessage, InputBox, InputQuery,
PromptForFileName, TaskMessageDlg ...): the suite runs unattended, so a script calls it under if False only, which
compiles the call and loads the bytecode (each run time name the compile side wrote is one the run time side
registered); none is called. build.py compiles a call of each too. The host is sec_hostplug's (the late libraries);
the LCL's routines are sec_hostplugl's (gen_hostvcl.py), against Free Pascal."""
from libsig import finish, routines, unique_names
from megagen import N, S

SECTION = 'libs_dialogs'
COMP = 'HK_Comp'
EXEC = 'HK_Exec'
ORACLE_UNITS = ('SysUtils, Classes, Types, Math, StrUtils, DateUtils, Variants, Windows, Messages, Graphics, Controls, Forms, '
                'StdCtrls, Dialogs, MegaSink, MegaLibs0, MegaLibs')

ROUTINES = dict(unique_names(routines('uPSC_Dialogs.pas')))
TESTED = set()
TESTS = []


def guard(name):
    return ['!FPC'] + list(ROUTINES[name].conds)


def R(name, body, decl=''):
    """a routine against Delphi"""
    TESTED.add(name)
    TESTS.append(N('f.' + name, body, decl, guard=guard(name)))


def W(name):
    """a routine that opens a window: a call of it with a variable of each parameter's type, compiled and loaded, not
    made"""
    r = ROUTINES[name]
    decls, args = [], []
    for k, p in enumerate(r.params):
        if p.is_array:
            args.append('[]')
            continue
        decls.append('v%d: %s;' % (k, p.typ))
        args.append('v%d' % k)
    call = '%s(%s)' % (r.name, ', '.join(args)) if args else r.name
    TESTED.add(name)
    TESTS.append(S('w.' + name, f"if False then\n  {call};\nRN('loaded');", ('var ' + ' '.join(decls)) if decls else '',
                   want='loaded', guard=guard(name)))


for n in sorted(ROUTINES):
    if ROUTINES[n].name != 'CreateMessageDialog':
        W(n)

# CreateMessageDialog: a form, not shown; each overload with the arguments past the three (the default button, the
# buttons' own captions)
EXTRA = {'tmsgdlgbtn': 'mbCancel', 'array of string': "['x', 'y']"}
for n in sorted(ROUTINES):
    r = ROUTINES[n]
    if r.name == 'CreateMessageDialog':
        extra = ''.join(', ' + EXTRA[p.typ.lower()] for p in r.params[3:])
        # its caption and its other parts are each Delphi's own (Delphi 7 has an icon more, its captions in the language
        # of its install): its buttons are the same
        R(n, f"f := CreateMessageDialog('m', mtInformation, [mbOK, mbCancel]{extra}); RB(f.Caption <> ''); k := 0; "
             f"for i := 0 to f.ComponentCount - 1 do if f.Components[i] is TButton then k := k + 1; RI(k); "
             f"RB(f.Visible); RI(f.ModalResult); f.Free; f := CreateMessageDialog('n', mtError, []{extra}); RB(f.ComponentCount > 0); f.Free;",
          'var f: TForm; i, k: Integer;')

# the sets of buttons (the hand-written uPSI_Dialogs had them as integers, which no MessageDlg took)
TESTS.append(N('c.button sets', "RB(mbYesNoCancel = [mbYes, mbNo, mbCancel]); RB(mbYesAllNoAllCancel = [mbYes, mbYesToAll, mbNo, mbNoToAll, mbCancel]); "
               "RB(mbOKCancel = [mbOK, mbCancel]); RB(mbAbortRetryIgnore = [mbAbort, mbRetry, mbIgnore]); RB(mbAbortIgnore = [mbAbort, mbIgnore]); "
               "RI(MaxCustomColors);", guard=['!FPC']))
TESTS.append(N('c.mbYesNo', "RB(mbYesNo = [mbYes, mbNo]); RB(mbYes in mbYesNo);", guard=['!FPC', '?CompilerVersion >= 20']))

UNTESTED = sorted(set(ROUTINES) - TESTED)
assert not UNTESTED, f'routines of Dialogs without a test: {UNTESTED}'

TESTS = finish(SECTION, TESTS)
