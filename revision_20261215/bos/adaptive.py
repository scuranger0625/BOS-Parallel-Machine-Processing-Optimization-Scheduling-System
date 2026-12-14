"""1215-R1: candidate delay sensitivity and certified recovery."""
from math import inf
from .bos_core import Schedule, bos_scores, simulate, validate_schedule, verify_approximation_bound
from .recovery import validate_recovery
from .tolerance import right_shift
from . import repair, structure as st
from .restore import restore

def future_priority(inst, now, starts, ready, h=1, full_lag=False, scores=None):
    """Capacity-relaxed delay sensitivity, not exact makespan regret."""
    if h <= 0:
        raise ValueError("h must be positive")
    b = bos_scores(inst) if scores is None else scores
    def projection(defer=None):
        x = [s if s >= 0 else max(now, inst.release[i]) for i,s in enumerate(starts)]
        if defer is not None:
            x[defer] = max(x[defer], now+h)
        for v in inst.topological_order:
            if starts[v] < 0:
                for u,lag in inst.predecessors[v]:
                    x[v] = max(x[v], x[u]+(inst.p[u] if full_lag else lag))
        return x
    x = projection()
    c = max(x[i]+inst.p[i] for i in range(inst.n))
    def key(j):
        y = projection(j)
        return (max(y[i]+inst.p[i] for i in range(inst.n))-c,
                sum(y[i]-x[i] for i in range(inst.n) if i!=j and starts[i]<0), b[j], -j)
    return max(ready, key=key)

def simulate_future(inst, h=1, full_lag=False):
    """Dispatch only truly executable tasks; no intentional idling."""
    n=inst.n; s=[-1]*n; mu=[-1]*n; ends=[0]*inst.machines; order=[]; t=0; b=bos_scores(inst)
    while len(order)<n:
        idle=[m for m in range(inst.machines) if ends[m]<=t]
        ready=[i for i in range(n) if s[i]<0 and inst.release[i]<=t and
               all(s[u]>=0 and s[u]+lag<=t for u,lag in inst.predecessors[i])]
        if idle and ready:
            i=future_priority(inst,t,s,ready,h,full_lag,b); m=idle[0]
            s[i]=t; mu[i]=m; ends[m]=t+inst.p[i]; order.append(i)
            continue
        events=[e for e in ends if e>t]
        for i in range(n):
            if s[i]<0:
                if inst.release[i]>t: events.append(inst.release[i])
                events.extend(s[u]+lag for u,lag in inst.predecessors[i] if s[u]>=0 and s[u]+lag>t)
        if not events: raise RuntimeError("no future event")
        t=min(events)
    c=tuple(s[i]+inst.p[i] for i in range(n))
    out=Schedule("future",tuple(s),tuple(mu),c,max(c),tuple(order),())
    validate_schedule(inst,out)
    verify_approximation_bound(inst,out)
    return out

def recover(rec, deadline, search_budget=250, restoration_budget=100):
    """Apply restoration to every on-time candidate; unproved failure is UNKNOWN."""
    g=st.order_graph(rec); T=deadline-rec.tau; res=rec.residual
    shift,_=right_shift(rec)
    if shift.makespan<=T:
        return shift,dict(lower=0,upper=0,certified=True,status="accepted")
    lower=st.disjoint_witness_packing(g,deadline)
    if lower==inf:
        return None,dict(lower=None,upper=None,certified=False,status="infeasible_witness")
    _,info=st.deletion_relaxation(g,deadline,budget=3,node_limit=1000)
    if info["lower"]==inf:
        return None,dict(lower=None,upper=None,certified=False,status="infeasible_relaxation")
    lower=max(lower,info["lower"]); best=None; key=None
    def consider(s):
        nonlocal best,key
        if s.makespan>T: return
        validate_recovery(rec,s)
        s,_=restore(rec,deadline,s,restoration_budget)
        v=len(st.violated_arcs(g,s.start)); assert v>=lower
        k=(v,sum(abs(a-b) for a,b in zip(g.a,s.start)),s.makespan)
        if key is None or k<key: best,key=s,k
    consider(repair.reference_list(res,g))
    consider(simulate(res,"bos",record_decisions=False))
    if key is None or key[0]>lower:
        _,graph,info=repair.critical_block_search(g,res.machines,deadline,max_moves=25,max_evals=search_budget)
        if info["on_time"]: consider(repair.schedule_of_order(g,graph,deadline))
    upper=None if key is None else key[0]
    return best,dict(lower=lower,upper=upper,certified=upper==lower,
                     status="unknown" if best is None else ("optimal_disruption" if upper==lower else "feasible"))
