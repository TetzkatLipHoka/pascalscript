"""The global atoms a MegaSuite built by Delphi names when it runs supervised (ATOMS ...): the VCL adds them at start and
deletes them in its finalization, which a crash or a kill skips. Left, they stay until the user logs off, and when the
table of 16384 is full the clipboard and the elevation prompt fail all over Windows. See atoms.py."""
import re
import sys


def named(output):
    """The names in the ATOMS line of a run's output."""
    m = re.search(r'(?m)^ATOMS (.*?)\s*$', output)
    return m.group(1).split() if m else []


def drop(names):
    """Deletes these atoms, every reference to each: only a process of the same id or thread id shares the name, and
    that one is gone."""
    if sys.platform != 'win32':
        return
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL('kernel32')
    k.GlobalFindAtomW.argtypes = [wintypes.LPCWSTR]
    k.GlobalFindAtomW.restype = wintypes.ATOM
    k.GlobalDeleteAtom.argtypes = [wintypes.ATOM]
    for n in names:
        for _ in range(16):
            a = k.GlobalFindAtomW(n)
            if not a:
                break
            k.GlobalDeleteAtom(a)


if __name__ == '__main__':
    assert named('x\nATOMS Delphi0000ABCD ControlOfs1 WndProcPtr2\nRUN 1 a') == ['Delphi0000ABCD', 'ControlOfs1', 'WndProcPtr2']
    assert named('RUN 1 a') == []
    drop(['MegaSuiteSelfTestNoSuchAtom'])
    print('ok')
