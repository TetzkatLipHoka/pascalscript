"""The global atoms of the VCL: a Delphi program adds Delphi<pid>, ControlOfs<instance><tid> and WndProcPtr<instance><tid>
at start and deletes them in its finalization, which a crash or a kill skips. Left, they stay until the user logs off,
and when the table of 16384 is full the clipboard, the elevation prompt and media players fail all over Windows.

Every tool that runs a test program goes through here: kill() ends a program's process tree and deletes the atoms of
processes that no longer run; check() says whether a program that ended by itself left its own (a fault of that
program: the logs name it). atoms.py counts the table."""
import re
import subprocess
import sys

LEFT = 'ATOMS LEFT:'
ACCESS_DENIED = 5
STILL_ACTIVE = 259

if sys.platform == 'win32':
    import ctypes
    from ctypes import wintypes
    _k = ctypes.WinDLL('kernel32', use_last_error=True)
    _k.GlobalFindAtomW.argtypes = [wintypes.LPCWSTR]
    _k.GlobalFindAtomW.restype = wintypes.ATOM
    _k.GlobalDeleteAtom.argtypes = [wintypes.ATOM]
    _k.GlobalDeleteAtom.restype = wintypes.ATOM
    _k.GlobalGetAtomNameW.argtypes = [wintypes.ATOM, wintypes.LPWSTR, ctypes.c_int]
    _k.OpenProcess.restype = wintypes.HANDLE
    _k.OpenThread.restype = wintypes.HANDLE
    _k.GetProcessIdOfThread.argtypes = [wintypes.HANDLE]
    _k.GetProcessIdOfThread.restype = wintypes.DWORD
    _k.CloseHandle.argtypes = [wintypes.HANDLE]
    _k.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    _k.GetExitCodeThread.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]


def named(output):
    """The names in the ATOMS line of a run's output."""
    m = re.search(r'(?m)^ATOMS (.*?)\s*$', output)
    return m.group(1).split() if m else []


def drop(names):
    """Deletes these atoms, every reference to each: only a process of the same id or thread id shares the name, and
    that one is gone."""
    if sys.platform != 'win32':
        return
    for n in names:
        for _ in range(10000):           # a reused thread id adds a reference to a name left before
            a = _k.GlobalFindAtomW(n)
            if not a:
                break
            _k.GlobalDeleteAtom(a)


def names():
    """Every name in the session's global atom table."""
    buf = ctypes.create_unicode_buffer(256)
    return [buf.value for a in range(0xC000, 0x10000) if _k.GlobalGetAtomNameW(a, buf, 256)]


def _alive(open_fn, access, ident):
    """whether process or thread ident runs: one that ended but whose object a handle keeps (the Popen of a tool that
    ran it) is no longer running; one Windows does not let us ask counts as running"""
    h = open_fn(access, False, ident)
    if not h:
        return ctypes.get_last_error() == ACCESS_DENIED
    code = wintypes.DWORD()
    ok = (_k.GetExitCodeProcess if open_fn == _k.OpenProcess else _k.GetExitCodeThread)(h, ctypes.byref(code))
    _k.CloseHandle(h)
    return not ok or code.value == STILL_ACTIVE


def _process_of_thread(tid):
    h = _k.OpenThread(0x0800, False, tid)
    if not h:
        return None
    pid = _k.GetProcessIdOfThread(h)
    _k.CloseHandle(h)
    return pid or None


def dead(n, vcl_pids):
    """Whether VCL atom n belongs to a process that no longer runs. A ControlOfs or WndProcPtr atom stays only while
    its thread runs in a process that has its Delphi<pid> atom: Vcl.Controls adds the two together, and a thread id is
    soon given to another program."""
    m = re.fullmatch(r'Delphi([0-9A-F]{8})', n)
    if m:
        return not _alive(_k.OpenProcess, 0x1000, int(m.group(1), 16))
    m = re.fullmatch(r'(?:ControlOfs|WndProcPtr)[0-9A-F]{8,16}?([0-9A-F]{8})', n)
    if not m:
        return False
    tid = int(m.group(1), 16)
    if not _alive(_k.OpenThread, 0x0800, tid):
        return True
    pid = _process_of_thread(tid)
    return pid is not None and pid not in vcl_pids


def clean_dead():
    """Deletes the VCL atoms of processes that no longer run, whoever left them (as Delphi's IDE does at start with
    DDevExtensions); the number deleted"""
    if sys.platform != 'win32':
        return 0
    all_names = names()
    vcl_pids = {int(n[6:], 16) for n in all_names if re.fullmatch(r'Delphi[0-9A-F]{8}', n)}
    gone = [n for n in all_names if dead(n, vcl_pids)]
    drop(gone)
    return len(gone)


def kill(p):
    """Ends process p and its children, then deletes the atoms they leave"""
    if sys.platform != 'win32':
        p.kill()
        return
    subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
    try:
        p.wait(timeout=30)
    except subprocess.TimeoutExpired:
        pass
    clean_dead()


def check(pid):
    """After process pid ended by itself: '' when its Delphi<pid> atom is gone (its finalization ran, or it is no VCL
    program), else a line that names it, after deleting what it and other dead processes left"""
    if sys.platform != 'win32':
        return ''
    n = 'Delphi%08X' % pid
    if not _k.GlobalFindAtomW(n):
        return ''
    clean_dead()
    return '\n%s %s (the program ended without the VCL\'s finalization; deleted)\n' % (LEFT, n)


if __name__ == '__main__':
    assert named('x\nATOMS Delphi0000ABCD ControlOfs1 WndProcPtr2\nRUN 1 a') == ['Delphi0000ABCD', 'ControlOfs1', 'WndProcPtr2']
    assert named('RUN 1 a') == []
    drop(['MegaSuiteSelfTestNoSuchAtom'])
    if sys.platform == 'win32':
        import os
        # a name of a process that does not run is dead, this one's is not; a program that is gone left nothing
        assert dead('Delphi%08X' % 0xFFFFFFF0, set()) and not dead('Delphi%08X' % os.getpid(), set())
        p = subprocess.Popen([sys.executable, '-c', 'pass'])
        p.wait()
        assert check(p.pid) == ''
    print('ok')
