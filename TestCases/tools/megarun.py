"""Runs MegaSuite so that a crash or a hang costs one test instead of the rest: it notes the test, starts again behind it.

usage: python TestCases/tools/megarun.py <MegaSuite executable> [its switches]
Exit code 0 only when nothing failed. Prints the suite's FAIL, XFAIL, XPASS and LEAK lines and the same Total line.
"""
import vclatoms
import re
import subprocess
import sys
import threading

TIMEOUT = 120  # seconds without any output from a run
sys.stdout.reconfigure(errors='replace')  # a script's text can hold anything, a console code page cannot

exe = sys.argv[1]
args = sys.argv[2:]
strict = '-strict' in args
start = 0
runs = fails = known = xpass = leaks = crashed = 0


def killer(p):
    subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True) if sys.platform == 'win32' else p.kill()


while True:
    p = subprocess.Popen([exe, '-supervised', '-from', str(start)] + args, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    last = None
    done = False
    timer = None
    atoms = []

    def arm():
        global timer
        if timer:
            timer.cancel()
        timer = threading.Timer(TIMEOUT, killer, [p])
        timer.daemon = True
        timer.start()

    arm()
    for raw in p.stdout:
        arm()
        line = raw.decode('latin1', 'replace').rstrip()
        if line.startswith('ATOMS '):
            atoms = line.split()[1:]
            continue
        m = re.match(r'RUN (\d+) (.*?)( ~known)?$', line)
        if m:
            last = (int(m.group(1)), m.group(2), bool(m.group(3)))
            runs += 1
            continue
        if line.startswith('Total:'):
            done = True
            continue
        if line.startswith('FAIL:'):
            fails += 1
        elif line.startswith('XFAIL:'):
            known += 1
        elif line.startswith('XPASS:'):
            xpass += 1
        elif line.startswith('LEAK:'):
            leaks += 1
        print(line, flush=True)
    rc = p.wait()
    timer.cancel()
    if done:
        break
    vclatoms.drop(atoms)
    if last is None:
        print(f'FAIL: no test ran [exit code {rc}]', flush=True)
        fails += 1
        break
    if last[2]:
        print(f'XFAIL: {last[1]} [known, and the program ended with {rc} or hung]', flush=True)
        known += 1
    else:
        print(f'FAIL: {last[1]} [no verdict: the program ended with {rc} or hung]', flush=True)
        fails += 1
        if '-break' in args:
            print(f'BREAK: {last[1]} [the run stops here]', flush=True)
            crashed += 1
            break
    crashed += 1
    start = last[0] + 1

passed = runs - fails - known - xpass + (1 if last is None else 0)
print(f'Total: {runs}  Passed: {passed}  Failed: {fails}  Known: {known}  XPass: {xpass}  Leaks: {leaks}  Crashes: {crashed}', flush=True)
sys.exit(1 if fails or (strict and (xpass or leaks)) else 0)
