# Coda di script per automazione (FitClaudeToscana): esegue Saved/PyQueue/*.py, output in *.log, poi *.done
import unreal, os, io, sys, traceback, time
_Q = os.path.join(unreal.Paths.project_saved_dir(), 'PyQueue')
os.makedirs(_Q, exist_ok=True)
_last = [0.0]
def _tick(dt):
    if time.time() - _last[0] < 0.5: return
    _last[0] = time.time()
    for f in sorted(os.listdir(_Q)):
        if not f.endswith('.py'): continue
        p = os.path.join(_Q, f); buf = io.StringIO(); old = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = buf; ok = True
        try:
            src = open(p).read(); os.rename(p, p + '.run')
            exec(compile(src, p, 'exec'), {'__name__': '__queue__'})
        except Exception:
            ok = False; traceback.print_exc()
        finally:
            sys.stdout, sys.stderr = old
        open(p + '.log', 'w').write(buf.getvalue() + ('\nOK\n' if ok else '\nFALLITO\n'))
        os.rename(p + '.run', p + '.done')
        break
unreal.register_slate_post_tick_callback(_tick)
unreal.log('PyQueue attiva: ' + _Q)
