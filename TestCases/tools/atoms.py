"""The global atom table of the Windows session: how full it is, and the atoms Delphi's VCL left behind.

usage: python TestCases/tools/atoms.py [--clean]

A VCL program adds Delphi<pid>, ControlOfs<instance><tid> and WndProcPtr<instance><tid> at start and deletes them in its
finalization; one that ends without it (ExitProcess, TerminateProcess, a crash) leaves them until the user logs off. The
table holds 16384; when it is full, the clipboard and the elevation prompt fail all over Windows. --clean deletes those
of processes that no longer run. A ControlOfs or WndProcPtr atom stays only while its thread runs in a process that has
its Delphi<pid> atom: Vcl.Controls adds the two together, and a thread id is soon given to another program.
"""
import collections
import ctypes
import re
import sys
from ctypes import wintypes

k = ctypes.WinDLL('kernel32', use_last_error=True)
k.OpenProcess.restype = wintypes.HANDLE
k.OpenThread.restype = wintypes.HANDLE
k.GetProcessIdOfThread.argtypes = [wintypes.HANDLE]
k.GetProcessIdOfThread.restype = wintypes.DWORD
k.GlobalFindAtomW.argtypes = [wintypes.LPCWSTR]
k.GlobalFindAtomW.restype = wintypes.ATOM
k.GlobalDeleteAtom.argtypes = [wintypes.ATOM]
k.GlobalDeleteAtom.restype = wintypes.ATOM
ACCESS_DENIED = 5


def names():
    buf = ctypes.create_unicode_buffer(256)
    return [buf.value for a in range(0xC000, 0x10000) if k.GlobalGetAtomNameW(a, buf, 256)]


def alive(open_fn, access, ident):
    h = open_fn(access, False, ident)
    if h:
        k.CloseHandle(h)
        return True
    return ctypes.get_last_error() == ACCESS_DENIED


def process_of_thread(tid):
    """The process a running thread belongs to, None when it does not run or cannot be asked."""
    h = k.OpenThread(0x0800, False, tid)
    if not h:
        return None
    pid = k.GetProcessIdOfThread(h)
    k.CloseHandle(h)
    return pid or None


def dead_vcl(n, vcl_pids):
    m = re.fullmatch(r'Delphi([0-9A-F]{8})', n)
    if m:
        return not alive(k.OpenProcess, 0x1000, int(m.group(1), 16))
    m = re.fullmatch(r'(?:ControlOfs|WndProcPtr)[0-9A-F]{8,16}?([0-9A-F]{8})', n)
    if not m:
        return False
    tid = int(m.group(1), 16)
    if not alive(k.OpenThread, 0x0800, tid):
        return True
    pid = process_of_thread(tid)
    return pid is not None and pid not in vcl_pids


all_names = names()
print(f'{len(all_names)} of 16384 in use')
for key, v in collections.Counter(re.sub(r'[0-9A-Fa-f]{6,}.*$', '<hex>', n)[:40] for n in all_names).most_common(5):
    print(f'{v:7}  {key}')
if '--clean' in sys.argv:
    gone = 0
    vcl_pids = {int(n[6:], 16) for n in all_names if re.fullmatch(r'Delphi[0-9A-F]{8}', n)}
    for n in all_names:
        if dead_vcl(n, vcl_pids):
            for _ in range(10000):
                a = k.GlobalFindAtomW(n)
                if not a:
                    break
                k.GlobalDeleteAtom(a)
            gone += 1
    print(f'deleted {gone}; {len(names())} of 16384 in use now')
