"""Re-run 1215-R1 against the 1211 public release CSVs. Run from extracted release root."""
import csv,json
from pathlib import Path
from collections import Counter
from bos.bos_core import simulate
from bos.generators import scale_instance
from bos.recovery import build_recovery
from bos import repair, structure as st
from bos.adaptive import recover,simulate_future
from bos.restore import restore
from run_recovery import make_event
ROOT=Path(__file__).parent

def load(k):
    with (ROOT/'results/recovery'/f'{k}.csv').open() as f:return list(csv.DictReader(f))

def reconstruct(r):
    inst=scale_instance(r['family'],int(r['n']),int(r['m']),float(r['alpha']),int(r['seed']))
    nom=simulate(inst,'bos',record_decisions=False)
    t,gates=make_event(inst,nom,int(r['gates']),int(r['delay']),int(r['case']))
    assert t==int(r['t0']) and nom.makespan==int(r['C0'])
    return inst,build_recovery(inst,nom,t,gates)

def main():
    small=[r for r in load('small') if r['accept']=='0' and r['feasible']=='1']
    out={'strata':{},'suites':{},'priority':{}}; raw=[]
    for label,group in [('all',small),('V=1',[r for r in small if int(r['V_star'])==1]),('V>=2',[r for r in small if int(r['V_star'])>=2])]:
        out['strata'][label]={'n':len(group),'D_equal_V':sum(r['D_star']==r['V_star'] for r in group)}
    for suite in ('small','large'):
        rows=[r for r in load(suite) if r['accept']=='0']; rows=rows if suite=='small' else rows[::10]
        counts=Counter(); sums=Counter(); paired=0
        for r in rows:
            inst,rec=reconstruct(r); B=int(r['B']); T=B-rec.tau; g=st.order_graph(rec); cand={}
            for name,s in [('bos',simulate(rec.residual,'bos',record_decisions=False)),('ref',repair.reference_list(rec.residual,g))]:
                if s.makespan<=T:
                    cand[name]=len(st.violated_arcs(g,s.start)); new,_=restore(rec,B,s)
                    cand[name+'_restore']=len(st.violated_arcs(g,new.start)); assert cand[name+'_restore']<=cand[name]
            avail=[cand[k] for k in ('ref_restore','bos_restore') if k in cand]
            if avail: cand['best_list_restore']=min(avail)
            s,info=recover(rec,B)
            if s is not None:
                cand['adaptive']=len(st.violated_arcs(g,s.start)); assert s.makespan<=T
                if suite=='small':
                    assert r['feasible']=='1' and cand['adaptive']>=int(r['V_star'])
                    if info['certified']: assert cand['adaptive']==int(r['V_star'])
                    if cand['adaptive']==int(r['V_star']): counts['exact_minimum']+=1
            if info['certified']: counts['certified']+=1
            for k,v in cand.items(): counts[k]+=1; sums[k]+=v
            if 'adaptive' in cand and 'best_list_restore' in cand:
                paired+=1; sums['paired_adaptive']+=cand['adaptive']; sums['paired_list_restore']+=cand['best_list_restore']
            raw.append(dict(suite=suite,case=r['case'],B=B,V_star=r['V_star'],status=info['status'],**cand))
        out['suites'][suite]={'n':len(rows),'counts':dict(counts),'sum_violations':dict(sums),'paired_n':paired}
        print(suite,out['suites'][suite],flush=True)
    seen=set(); counts=Counter(); results=[]
    for r in load('large')[::42]:
        key=tuple(r[k] for k in ('family','n','m','alpha','seed'))
        if key in seen:continue
        seen.add(key); inst,_=reconstruct(r)
        b=simulate(inst,'bos',record_decisions=False); a=simulate_future(inst); z=simulate_future(inst,full_lag=True)
        counts['n']+=1; counts['future_win']+=a.makespan<b.makespan; counts['future_tie']+=a.makespan==b.makespan; counts['future_loss']+=a.makespan>b.makespan
        counts['overlap_win']+=a.makespan<z.makespan; counts['overlap_tie']+=a.makespan==z.makespan; counts['overlap_loss']+=a.makespan>z.makespan
        results.append(dict(key=key,bos=b.makespan,future=a.makespan,full_lag_score=z.makespan))
    out['priority']=dict(counts)
    folder=ROOT/'results/revision1215'; folder.mkdir(exist_ok=True)
    (folder/'summary.json').write_text(json.dumps(out,indent=2)); (folder/'raw.json').write_text(json.dumps({'recovery':raw,'priority':results},indent=2))
    print(json.dumps(out,indent=2),flush=True)
if __name__=='__main__': main()
