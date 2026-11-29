#!/usr/bin/env python3
"""Round 4 vs round 3: per arm and per task. Reads the trial dirs only (no spend).
usage: analyze_r4.py [--md]  (jobs under /workspace/fhe-runs/jobs-piext)
Counts per trial: pass (reward==1.0), cost (list prices, as analyze_piext.py), pi summaries (compaction entries) with their cause
(causes.py rules), slides (gnosh-slides entries), digest keeps (notes 'gnosh kept this much'), automatic-keep failures (log lines),
todo lines (notes 'working in no todo') and their follow-through (a todo pushed within 3 model replies of the line),
uncovered / limit refusals, pushes/pops, send-backs.
"""
import glob,json,os,re,sys,collections,subprocess
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from analyze_piext import trial as base_trial
J='/workspace/fhe-runs/jobs-piext'
HERE=os.path.dirname(os.path.abspath(__file__))
CAUSES=os.path.join(os.path.dirname(os.path.abspath(__file__)),'causes.py')

def causes_of(job):
    out='/tmp/causes-%s.json'%job
    subprocess.run(['python3',CAUSES,f'{J}/{job}',out],capture_output=True)
    c=collections.defaultdict(collections.Counter)
    if os.path.exists(out):
        for r in json.load(open(out)): c[r['trial']][r['cause']]+=1
    return c

def extras(d):
    o=collections.Counter()
    for s in glob.glob(d+'/agent/pi/sessions/*.jsonl'):
        ev=[]
        for l in open(s):
            try: e=json.loads(l)
            except Exception: continue
            ev.append(e)
        replies=0; pending=[]
        for e in ev:
            if e.get('type')=='custom_message' and e.get('customType')=='gnosh':
                t=str(e.get('content',''))
                if 'gnosh kept this much of the work' in t: o['digest_keeps']+=1
                if 'working in no todo' in t:
                    o['todo_lines']+=1; pending.append(3)
                if 'left your context' in t or 'instead of compacting' in t: o['slide_notes']+=1
            m=e.get('message') or {}
            if m.get('role')=='assistant':
                nxt=[]
                for p in pending:
                    nxt.append(p-1)
                pending=nxt
            if m.get('role')=='toolResult':
                if any(f.get('kind')=='push' for f in ((m.get('details') or {}).get('gnoshFrames') or [])):
                    if pending:
                        o['todo_followed']+=len([p for p in pending if p>=0]); 
                    pending=[p for p in pending if False]
            pending=[p for p in pending if p>0]
    f=d+'/agent/pi.txt'
    if os.path.exists(f):
        for line in open(f,errors='ignore'):
            if 'the automatic keep failed' in line and line.startswith('gnosh:'): o['keep_failed']+=1
            if line.startswith('pi-gnosh: slid instead') and 'kept a digest' in line: o['digest_slides']+=1
            if line.startswith('pi-gnosh: nothing slid:'):
                o['capped_notices' if 'without being popped' in line else 'uncovered_notices']+=1
    return o

def collect(job):
    rows=[]
    cs=causes_of(job)
    for d in sorted(glob.glob(f'{J}/{job}/*__*/')):
        d=d.rstrip('/')
        t=base_trial(d); x=extras(d); t['x']=x; t['causes']=cs.get(os.path.basename(d),collections.Counter()); t['job']=job
        rows.append(t)
    return rows

def fin(r): return r['reward'] is not None or r['exc']
def summ(rows):
    rs=[r for r in rows if fin(r)]
    S=lambda f: sum(f(r) for r in rs)
    return dict(n=len(rs),passed=sum(1 for r in rs if r['reward']==1.0),cost=S(lambda r:r['cost']),
        comp=S(lambda r:r['compactions']),slides=S(lambda r:r['slides']),pushes=S(lambda r:r['pushes']),pops=S(lambda r:r['pops']),
        digest=S(lambda r:r['x']['digest_keeps']),keepfail=S(lambda r:r['x']['keep_failed']),
        todo=S(lambda r:r['x']['todo_lines']),followed=S(lambda r:r['x']['todo_followed']),
        unc=S(lambda r:r['x']['uncovered_notices']),cap=S(lambda r:r['x']['capped_notices']),sent=S(lambda r:r['sentback']),
        noframe=S(lambda r:r['causes']['no-frame']),uncovered=S(lambda r:r['causes']['uncovered']),capped=S(lambda r:r['causes']['capped']),inframe=S(lambda r:r['causes']['in-frame']),
        wall=S(lambda r:r['wall'] or 0)/3600, timeouts=sum(1 for r in rs if r['exc']=='AgentTimeoutError'),
        nopush=sum(1 for r in rs if r['pushes']==0))
def main():
    data={j:collect(j) for j in ['r3-vanilla','r3-gnosh','r4-vanilla','r4-gnosh']}
    print('## Per arm\n')
    print('| job | trials | pass | cost | pi summaries | of which no todo open | refused: uncovered | refused: limit | in-frame after summary | slides | digest keeps | keep failed | todo lines | todo followed (≤3 replies) | trials with no todo | pushes | pops | send-backs |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for j,rows in data.items():
        s=summ(rows)
        print(f"| {j} | {s['n']} | {s['passed']} | ${s['cost']:.2f} | {s['comp']} | {s['noframe']} | {s['uncovered']} | {s['capped']} | {s['inframe']} | {s['slides']} | {s['digest']} | {s['keepfail']} | {s['todo']} | {s['followed']} | {s['nopush']} | {s['pushes']} | {s['pops']} | {s['sent']} |")
    tasks=sorted({r['task'] for rows in data.values() for r in rows})
    print('\n## Per task (pass/n, mean cost, pi summaries, slides)\n')
    print('| task | r3-vanilla | r4-vanilla | r3-gnosh | r4-gnosh |'); print('|---|---|---|---|---|')
    for t in tasks:
        cells=[]
        for j in ['r3-vanilla','r4-vanilla','r3-gnosh','r4-gnosh']:
            rs=[r for r in data[j] if r['task']==t and fin(r)]
            if not rs: cells.append('–'); continue
            p=sum(1 for r in rs if r['reward']==1.0); c=sum(r['cost'] for r in rs)/len(rs)
            cells.append(f"{p}/{len(rs)}, ${c:.2f}, {sum(r['compactions'] for r in rs)} sum, {sum(r['slides'] for r in rs)} sl")
        print(f"| {t} | "+' | '.join(cells)+' |')
    print('\n## Per task, gnosh arms: causes of pi summaries and digests\n')
    print('| task | job | summaries | no todo | uncovered | limit | in-frame | digest keeps | keep failed | todo lines | followed |'); print('|---|---|---|---|---|---|---|---|---|---|---|')
    for t in tasks:
        for j in ['r3-gnosh','r4-gnosh']:
            rs=[r for r in data[j] if r['task']==t and fin(r)]
            if not rs: continue
            s=summ(rs)
            print(f"| {t} | {j} | {s['comp']} | {s['noframe']} | {s['uncovered']} | {s['capped']} | {s['inframe']} | {s['digest']} | {s['keepfail']} | {s['todo']} | {s['followed']} |")
    print('\n## Trials\n')
    print('| job | trial | reward | exc | wall | cost | summaries | slides | digests | todo lines | followed | pushes | pops |'); print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for j in ['r4-vanilla','r4-gnosh']:
        for r in data[j]:
            x=r['x']; print(f"| {j} | {r['trial'].split('__')[0]}__{r['trial'].split('__')[1][:4]} | {r['reward']} | {r['exc'] or ''} | {(r['wall'] or 0)/60:.0f}m | ${r['cost']:.2f} | {r['compactions']} | {r['slides']} | {x['digest_keeps']} | {x['todo_lines']} | {x['todo_followed']} | {r['pushes']} | {r['pops']} |")
if __name__=='__main__': main()
