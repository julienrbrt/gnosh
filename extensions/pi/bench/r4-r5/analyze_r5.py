#!/usr/bin/env python3
"""Rounds 3, 4 and 5, both arms: pass rate, ledger and list-price cost, and the counters of the todo-line and PR #15 fixes.
Reads the trial dirs (no spend). usage: analyze_r5.py [--json out.json]
Per trial, beyond analyze_r4.py: pi summaries written (compaction_end with no error), summaries that failed (error text), compactions the
extension cancelled (aborted), the extension's own end stats (reasks, summaries, summaryFailed), 'Not run: you are' (refused depth calls),
re-ask log lines, deepest todo path (from pushed frame ids), and empty/error provider replies.
"""
import glob,json,os,re,sys,collections,datetime
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import analyze_r4 as A
J=A.J
JOBS=['r3-vanilla','r4-vanilla','r3-gnosh','r4-gnosh','r5-gnosh']
GN=['r3-gnosh','r4-gnosh','r5-gnosh']

def more(d):
    o=collections.Counter(); depth=0; paths=set()
    for s in glob.glob(d+'/agent/pi/sessions/*.jsonl'):
        for l in open(s):
            try: e=json.loads(l)
            except Exception: continue
            m=e.get('message') or {}
            if m.get('role')=='toolResult':
                txt=' '.join(str(c.get('text','')) for c in (m.get('content') or []) if isinstance(c,dict))
                if 'Not run: you are' in txt and 'todos deep' in txt: o['depth_refused']+=1
                for f in (m.get('details') or {}).get('gnoshFrames') or []:
                    if f.get('kind')=='push': depth=max(depth,f['id'].count('/')+1)
            if m.get('role')=='assistant':
                c=m.get('content') or []
                if m.get('stopReason')=='error': o['reply_error']+=1
                elif m.get('stopReason')=='stop' and isinstance(c,list) and not any(x.get('type')=='toolCall' or (x.get('type')=='text' and (x.get('text') or '').strip()) for x in c): o['reply_bare']+=1
    f=d+'/agent/pi.txt'
    last=None
    if os.path.exists(f):
        for line in open(f,errors='ignore'):
            if line.startswith('pi-gnosh: end {'):
                try: last=json.loads(line[len('pi-gnosh: end '):])
                except Exception: pass
            if line.startswith('pi-gnosh: the reply was reasoning alone'): o['reask_lines']+=1
            if line.startswith("pi-gnosh: pi's summary written without reasoning"): o['summary_ok_lines']+=1
            if line.startswith("pi-gnosh: pi's summary without reasoning failed"): o['summary_fail_lines']+=1
            if '"type":"compaction_end"' in line:
                try: e=json.loads(line)
                except Exception: continue
                if e.get('aborted'): o['comp_aborted']+=1
                elif e.get('errorMessage'):
                    o['comp_failed']+=1
                    if 'token cap' in e['errorMessage']: o['comp_failed_cap']+=1
                else: o['comp_ok']+=1
    o['max_depth']=depth
    for k in ('reasks','summaries','summaryFailed'): o['end_'+k]=(last or {}).get(k,0)
    o['has_end']=1 if last else 0
    return o

def main():
    data={}
    for j in JOBS:
        rows=A.collect(j)
        for r in rows: r['m']=more(J+'/'+j+'/'+r['trial'])
        data[j]=rows
    out={}
    print('## Per arm\n')
    print('| job | trials | pass | list-price cost | pi summaries written | summaries failed | of which token cap | cancelled for a slide | slides | digest keeps | todo lines | followed | re-asks | summaries without reasoning (ok / failed) | depth calls refused | deepest todo path (max) | trials past depth 4 | bare replies | error replies | agent timeouts |')
    print('|'+'---|'*20)
    for j,rows in data.items():
        rs=[r for r in rows if A.fin(r)]
        S=lambda k: sum(r['m'][k] for r in rs)
        s=A.summ(rows)
        dm=max([r['m']['max_depth'] for r in rs] or [0]); past=sum(1 for r in rs if r['m']['max_depth']>4)
        print(f"| {j} | {s['n']} | {s['passed']} | ${s['cost']:.2f} | {S('comp_ok')} | {S('comp_failed')} | {S('comp_failed_cap')} | {S('comp_aborted')} | {s['slides']} | {s['digest']} | {s['todo']} | {s['followed']} | {S('reask_lines')} | {S('summary_ok_lines')} / {S('summary_fail_lines')} | {S('depth_refused')} | {dm} | {past} | {S('reply_bare')} | {S('reply_error')} | {s['timeouts']} |")
        out[j]=dict(summ=s,**{k:S(k) for k in ('comp_ok','comp_failed','comp_failed_cap','comp_aborted','reask_lines','summary_ok_lines','summary_fail_lines','depth_refused','reply_bare','reply_error')},deepest=dm,past4=past)
    tasks=sorted({r['task'] for rows in data.values() for r in rows})
    print('\n## Per task (pass/n)\n'); print('| task | '+' | '.join(JOBS)+' |'); print('|'+'---|'*(len(JOBS)+1))
    for t in tasks:
        cells=[]
        for j in JOBS:
            rs=[r for r in data[j] if r['task']==t and A.fin(r)]
            cells.append('–' if not rs else f"{sum(1 for r in rs if r['reward']==1.0)}/{len(rs)}")
        print(f"| {t} | "+' | '.join(cells)+' |')
    print('\n## Per task, per trial outcome (1 pass, 0 fail, t timeout)\n'); print('| task | '+' | '.join(JOBS)+' |'); print('|'+'---|'*(len(JOBS)+1))
    for t in tasks:
        cells=[]
        for j in JOBS:
            rs=[r for r in data[j] if r['task']==t and A.fin(r)]
            cells.append(','.join(('1' if r['reward']==1.0 else '0')+('t' if r['exc']=='AgentTimeoutError' else '') for r in sorted(rs,key=lambda r:r['trial'])))
        print(f"| {t} | "+' | '.join(cells)+' |')
    print('\n## Per task, mean list-price cost per trial\n'); print('| task | '+' | '.join(JOBS)+' |'); print('|'+'---|'*(len(JOBS)+1))
    for t in tasks:
        cells=[]
        for j in JOBS:
            rs=[r for r in data[j] if r['task']==t and A.fin(r)]
            cells.append('–' if not rs else f"${sum(r['cost'] for r in rs)/len(rs):.2f}")
        print(f"| {t} | "+' | '.join(cells)+' |')
    print('\n## Per task, gnosh arms: summaries written / failed, slides, digest keeps, todo lines, deepest path\n'); print('| task | job | summaries | failed | slides | digests | todo lines | followed | re-asks | deepest |'); print('|'+'---|'*10)
    for t in tasks:
        for j in GN:
            rs=[r for r in data[j] if r['task']==t and A.fin(r)]
            if not rs: continue
            S=lambda k: sum(r['m'][k] for r in rs); s=A.summ(rs)
            print(f"| {t} | {j} | {S('comp_ok')} | {S('comp_failed')} | {s['slides']} | {s['digest']} | {s['todo']} | {s['followed']} | {S('reask_lines')} | {max(r['m']['max_depth'] for r in rs)} |")
    print('\n## r5-gnosh trials\n'); print('| trial | reward | exc | wall | cost | summaries | failed | slides | digests | todo lines | re-asks | depth refused | deepest | bare | error replies |'); print('|'+'---|'*15)
    for r in data['r5-gnosh']:
        m=r['m']; x=r['x']
        print(f"| {r['trial'].split('__')[0]}__{r['trial'].split('__')[1][:4]} | {r['reward']} | {r['exc'] or ''} | {(r['wall'] or 0)/60:.0f}m | ${r['cost']:.2f} | {m['comp_ok']} | {m['comp_failed']} | {r['slides']} | {x['digest_keeps']} | {x['todo_lines']} | {m['reask_lines']} | {m['depth_refused']} | {m['max_depth']} | {m['reply_bare']} | {m['reply_error']} |")
    if '--json' in sys.argv: json.dump(out,open(sys.argv[sys.argv.index('--json')+1],'w'),indent=1)

if __name__=='__main__': main()
