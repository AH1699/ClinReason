"""Renew price evidence/output paths for the never-admitted fixed unit only.

Original native code, design, identities, budget, tests and readiness stay intact.
The same authority book and unit ID prevent a second admission by either entry.
"""
from . import native


def configure():
    native.WORK=native.ROOT/'work/broader-multistage-v1/renewal-r1'
    native.RUN=native.WORK/'run'
    native.PLAN=native.WORK/'DESIGN.json'
    return native


if __name__=='__main__':
    configure()
    from . import runner
    runner.main()
