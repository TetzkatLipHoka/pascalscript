"""The atom tables of the Windows session: how full they are, and the atoms Delphi's VCL left behind.

usage: python TestCases/tools/atoms.py [--clean]

The global table: a VCL program adds Delphi<pid>, ControlOfs<instance><tid> and WndProcPtr<instance><tid> at start and
deletes them in its finalization; one that ends without it (ExitProcess, TerminateProcess, a crash) leaves them until the
user logs off. The table holds 16384; when it is full, the clipboard, the elevation prompt and media players fail all
over Windows. --clean deletes those of processes that no longer run (vclatoms.clean_dead, which the test tools call
after every program they kill).

The user table (RegisterWindowMessage, RegisterClipboardFormat, window classes) only counts: the VCL registers a message
ControlOfs<instance><tid> per program run there, and nothing deletes it before the user logs off.
"""
import collections
import ctypes
import re
import sys
from ctypes import wintypes

import vclatoms


def show(title, all_names):
    print(f'{title}: {len(all_names)} of 16384 in use')
    for key, v in collections.Counter(re.sub(r'[0-9A-Fa-f]{6,}.*$', '<hex>', n)[:40] for n in all_names).most_common(5):
        print(f'{v:7}  {key}')


all_names = vclatoms.names()
show('global', all_names)
vcl_pids = {int(n[6:], 16) for n in all_names if re.fullmatch(r'Delphi[0-9A-F]{8}', n)}
print(f'        {sum(1 for n in all_names if vclatoms.dead(n, vcl_pids))} of them left by VCL processes that no longer run')
u = ctypes.WinDLL('user32')
u.GetClipboardFormatNameW.argtypes = [wintypes.UINT, wintypes.LPWSTR, ctypes.c_int]
buf = ctypes.create_unicode_buffer(256)
show('user', [buf.value for a in range(0xC000, 0x10000) if u.GetClipboardFormatNameW(a, buf, 256)])
if '--clean' in sys.argv:
    gone = vclatoms.clean_dead()
    print(f'deleted {gone}; {len(vclatoms.names())} of 16384 in use now')
