"""Accoda uno script python all'editor (Saved/PyQueue) e attende l'output. Uso: python3 ue_run.py script.py [timeout_s]"""
import sys, os, time, shutil
Q = os.path.expanduser('~/Documents/Unreal Projects/FitClaudeToscana/Saved/PyQueue')
LOGF = os.path.expanduser('~/Library/Logs/Unreal Engine/FitClaudeToscanaEditor/FitClaudeToscana.log'); L0 = os.path.getsize(LOGF)
name = f'{int(time.time()*1000)}_{os.path.basename(sys.argv[1])}'
tmp = os.path.join(Q, name + '.tmp'); shutil.copy(sys.argv[1], tmp); os.rename(tmp, os.path.join(Q, name))
to = float(sys.argv[2]) if len(sys.argv) > 2 else 600; t0 = time.time()
log = os.path.join(Q, name + '.log')
while time.time() - t0 < to:
    if os.path.exists(os.path.join(Q, name + '.done')):
        out = open(log).read(); print(out)
        f = open(LOGF, errors='ignore'); f.seek(L0); errs = [l.rstrip() for l in f if ('AssertionError' in l or 'Error:' in l or 'LogBlueprint' in l) and 'ResourceWarning' not in l]
        if errs: print('LOG:\n' + '\n'.join(errs[:30])); out = out + ('\nFALLITO' if any('AssertionError' in e for e in errs) else '')
        sys.exit(0 if out.rstrip().endswith('OK') else 1)
    time.sleep(0.5)
print('TIMEOUT'); sys.exit(3)
