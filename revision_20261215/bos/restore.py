"""Deadline-safe restoration of reference inequalities with incumbent machine order."""
from dataclasses import replace
from .bos_core import Schedule
from .recovery import validate_recovery
from . import structure as st, repair


def restore(rec, deadline, incumbent, budget=100):
    validate_recovery(rec, incumbent)
    g = st.order_graph(rec)
    T = deadline - rec.tau
    if incumbent.makespan > T:
        raise ValueError('on-time incumbent required')
    seqs = [sorted((i for i in range(g.n) if incumbent.machine[i] == m),
                   key=lambda i: (incumbent.start[i], i)) for m in range(rec.residual.machines)]
    base = repair.graph_with_sequences(g, seqs)
    phys = dict(base.phys)
    best = incumbent
    attempts = 0
    for arc, w in g.mach.items():
        if arc not in st.violated_arcs(g, best.start):
            phys[arc] = max(phys.get(arc, 0), w)
    for arc in sorted(st.violated_arcs(g, best.start)):
        if attempts >= budget:
            break
        if arc not in st.violated_arcs(g, best.start):
            continue
        trial = dict(phys)
        trial[arc] = max(trial.get(arc, 0), g.mach[arc])
        attempts += 1
        try:
            x = st.earliest_starts(replace(base, phys=trial), floors=False)
        except ValueError:
            continue
        ends = tuple(x[i] + g.h[i] for i in range(g.n))
        if max(ends) > T:
            continue
        s = Schedule('restored', tuple(x), base.machine, ends, max(ends),
                     tuple(sorted(range(g.n), key=lambda i: (x[i], i))), ())
        validate_recovery(rec, s)
        assert set(st.violated_arcs(g, s.start)) < set(st.violated_arcs(g, best.start))
        for e, w in g.mach.items():
            if e not in st.violated_arcs(g, s.start):
                trial[e] = max(trial.get(e, 0), w)
        phys, best = trial, s
    return best, attempts
