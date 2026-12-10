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


# Native integration: only the six observed floating-point detail fields.
# All counters, identifiers, analytical targets and other fields stay exact.
def integration_fields(p):
    return (len(p)==3 and p[0]=='details' and isinstance(p[1],int)
            and p[2] in ('go_error','js_error','Q','V0','V_current','V_reference'))


def compare_integration(old,new):
    errors,deltas=compare(old,new,integration_fields)
    for key,d in deltas.items():
        if d>1e-12: errors.append(key+': outside integration absolute tolerance 1e-12')
    return errors,deltas


def portable_table_rows(old,new):
    """Check every row exactly except the rounded QP error diagnostic.
    Return errors and a comparison-only copy; never alter raw outputs.
    """
    if len(old)!=117 or len(new)!=117:
        return ['table row count mismatch'],None
    normalized=[list(r) for r in new]
    errors=[]; matches=0
    for i,(a,b) in enumerate(zip(old,new)):
        if len(a)!=4 or len(b)!=4:
            errors.append('row shape '+str(i)); continue
        if (a[0],a[1],a[3])==('certification','qp_max_abs_difference','certification.json'):
            matches+=1
            if (a[0],a[1],a[3])!=(b[0],b[1],b[3]):
                errors.append('diagnostic row identity mismatch'); continue
            try:
                x,y=float(a[2]),float(b[2])
                if not (math.isfinite(x) and math.isfinite(y) and 0<=x<=ATOL and 0<=y<=ATOL and abs(x-y)<=ATOL):
                    raise ValueError('diagnostic outside tolerance')
            except (ValueError,TypeError):
                errors.append('invalid QP diagnostic row'); continue
            normalized[i][2]=a[2]
        elif a!=b: errors.append('exact table row mismatch '+str(i))
    if matches!=1: errors.append('expected exactly one QP diagnostic row')
    return errors,normalized
