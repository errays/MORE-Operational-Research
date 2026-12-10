"""Allowlisted numeric comparisons; exact for all other fields."""
import math
from numbers import Real

RTOL = 1e-7
ATOL = 1e-8
THREAD_KEYS = ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'BLIS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'NUMEXPR_NUM_THREADS')


def compare(old, new, allowed, path=()):
    """Return discrepancies and per-field absolute changes. No ignored keys.

    allowed(path) identifies only numeric leaves, not entire containers.
    Symmetric relative tolerance; reject booleans, NaN and infinity.
    """
    errors, deltas = [], {}
    def walk(a, b, p):
        name = '/'.join(map(str, p))
        if allowed(p):
            if (isinstance(a, bool) or isinstance(b, bool) or
                not isinstance(a, Real) or not isinstance(b, Real) or
                not math.isfinite(a) or not math.isfinite(b)):
                errors.append(name + ': invalid numeric diagnostic'); return
            d = abs(a-b); deltas[name] = d
            if not math.isclose(a,b,rel_tol=RTOL,abs_tol=ATOL):
                errors.append(name + ': outside tolerance')
        elif type(a) is not type(b):
            errors.append(name + ': type mismatch')
        elif isinstance(a, dict):
            if a.keys() != b.keys(): errors.append(name + ': key mismatch')
            for k in sorted(a.keys() & b.keys()): walk(a[k],b[k],p+(k,))
        elif isinstance(a, list):
            if len(a) != len(b): errors.append(name + ': length mismatch')
            for i,(x,y) in enumerate(zip(a,b)): walk(x,y,p+(i,))
        elif isinstance(a,float) and (not math.isfinite(a) or not math.isfinite(b)):
            errors.append(name + ': nonfinite value')
        elif a != b:
            errors.append(name + ': exact mismatch')
    walk(old,new,path)
    return errors,deltas


def certification_fields(p):
    return p == ('qp_max_abs_difference',) or (len(p)==3 and p[0]=='qp' and isinstance(p[1],int) and p[2] in ('slsqp','difference'))


def advanced_fields(p):
    return len(p)==2 and p[0]=='nlp_scipy' and isinstance(p[1],int)
