## Per arm

| job | trials | pass | list-price cost | pi summaries written | summaries failed | of which token cap | cancelled for a slide | slides | digest keeps | todo lines | followed | re-asks | summaries without reasoning (ok / failed) | depth calls refused | deepest todo path (max) | trials past depth 4 | bare replies | error replies | agent timeouts |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| r3-vanilla | 21 | 9 | $8.55 | 86 | 7 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 4 | 2 |
| r4-vanilla | 21 | 13 | $7.34 | 67 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 0 | 0 | 0 | 39 | 3 |
| r3-gnosh | 21 | 11 | $9.16 | 57 | 0 | 0 | 33 | 33 | 0 | 0 | 0 | 0 | 0 / 0 | 0 | 3 | 0 | 0 | 6 | 2 |
| r4-gnosh | 21 | 7 | $6.85 | 0 | 21 | 19 | 71 | 83 | 27 | 19 | 15 | 0 | 0 / 0 | 0 | 54 | 2 | 1 | 39 | 4 |
| r5-gnosh | 21 | 6 | $6.52 | 0 | 0 | 0 | 51 | 51 | 7 | 7 | 6 | 0 | 0 / 0 | 0 | 8 | 1 | 0 | 59 | 3 |

## Per task (pass/n)

| task | r3-vanilla | r4-vanilla | r3-gnosh | r4-gnosh | r5-gnosh |
|---|---|---|---|---|---|
| dna-assembly | 0/3 | 2/3 | 0/3 | 1/3 | 0/3 |
| dna-insert | 1/3 | 2/3 | 2/3 | 0/3 | 0/3 |
| gcode-to-text | 2/3 | 2/3 | 2/3 | 1/3 | 1/3 |
| intrastat-meldung | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| mteb-leaderboard | 3/3 | 3/3 | 2/3 | 3/3 | 3/3 |
| vpp-loss-divergence | 1/3 | 1/3 | 3/3 | 1/3 | 2/3 |
| wal-recovery-ordering | 2/3 | 3/3 | 2/3 | 1/3 | 0/3 |

## Per task, per trial outcome (1 pass, 0 fail, t timeout)

| task | r3-vanilla | r4-vanilla | r3-gnosh | r4-gnosh | r5-gnosh |
|---|---|---|---|---|---|
| dna-assembly | 0,0,0 | 0t,1,1 | 0,0,0 | 0t,0,1 | 0t,0,0 |
| dna-insert | 0,0,1 | 1,0,1t | 1,1,0 | 0,0,0 | 0,0,0 |
| gcode-to-text | 0t,1,1 | 1,1,0t | 1,0,1t | 0,0t,1t | 0t,1,0t |
| intrastat-meldung | 0,0t,0 | 0,0,0 | 0,0,0 | 0,0,0 | 0,0,0 |
| mteb-leaderboard | 1,1,1 | 1,1,1 | 1,0t,1 | 1t,1,1 | 1,1,1 |
| vpp-loss-divergence | 1,0,0 | 0,1,0 | 1,1,1 | 1,0,0 | 1,1,0 |
| wal-recovery-ordering | 0,1,1 | 1,1,1 | 0,1,1 | 0,1,0 | 0,0,0 |

## Per task, mean list-price cost per trial

| task | r3-vanilla | r4-vanilla | r3-gnosh | r4-gnosh | r5-gnosh |
|---|---|---|---|---|---|
| dna-assembly | $0.08 | $0.12 | $0.16 | $0.13 | $0.18 |
| dna-insert | $0.06 | $0.21 | $0.16 | $0.16 | $0.14 |
| gcode-to-text | $0.11 | $0.09 | $0.19 | $0.10 | $0.13 |
| intrastat-meldung | $0.63 | $0.53 | $0.82 | $0.37 | $0.47 |
| mteb-leaderboard | $0.16 | $0.23 | $0.14 | $0.23 | $0.21 |
| vpp-loss-divergence | $1.63 | $1.07 | $1.45 | $1.08 | $0.88 |
| wal-recovery-ordering | $0.17 | $0.20 | $0.14 | $0.21 | $0.18 |

## Per task, gnosh arms: summaries written / failed, slides, digest keeps, todo lines, deepest path

| task | job | summaries | failed | slides | digests | todo lines | followed | re-asks | deepest |
|---|---|---|---|---|---|---|---|---|---|
| dna-assembly | r3-gnosh | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 |
| dna-assembly | r4-gnosh | 0 | 0 | 0 | 0 | 2 | 1 | 0 | 2 |
| dna-assembly | r5-gnosh | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 |
| dna-insert | r3-gnosh | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| dna-insert | r4-gnosh | 0 | 0 | 1 | 0 | 4 | 3 | 0 | 2 |
| dna-insert | r5-gnosh | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 2 |
| gcode-to-text | r3-gnosh | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 2 |
| gcode-to-text | r4-gnosh | 0 | 0 | 1 | 0 | 3 | 3 | 0 | 2 |
| gcode-to-text | r5-gnosh | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 2 |
| intrastat-meldung | r3-gnosh | 10 | 0 | 16 | 0 | 0 | 0 | 0 | 3 |
| intrastat-meldung | r4-gnosh | 0 | 0 | 7 | 1 | 1 | 1 | 0 | 2 |
| intrastat-meldung | r5-gnosh | 0 | 0 | 6 | 1 | 1 | 0 | 0 | 2 |
| mteb-leaderboard | r3-gnosh | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 2 |
| mteb-leaderboard | r4-gnosh | 0 | 0 | 7 | 0 | 3 | 2 | 0 | 2 |
| mteb-leaderboard | r5-gnosh | 0 | 0 | 3 | 2 | 1 | 1 | 0 | 2 |
| vpp-loss-divergence | r3-gnosh | 42 | 0 | 12 | 0 | 0 | 0 | 0 | 2 |
| vpp-loss-divergence | r4-gnosh | 0 | 21 | 67 | 26 | 3 | 2 | 0 | 54 |
| vpp-loss-divergence | r5-gnosh | 0 | 0 | 41 | 4 | 3 | 3 | 0 | 8 |
| wal-recovery-ordering | r3-gnosh | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| wal-recovery-ordering | r4-gnosh | 0 | 0 | 0 | 0 | 3 | 3 | 0 | 2 |
| wal-recovery-ordering | r5-gnosh | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |

## r5-gnosh trials

| trial | reward | exc | wall | cost | summaries | failed | slides | digests | todo lines | re-asks | depth refused | deepest | bare | error replies |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dna-assembly__EBAZ | 0.0 | AgentTimeoutError | 120m | $0.14 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 3 |
| dna-assembly__PZQT | 0.0 |  | 112m | $0.21 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 3 |
| dna-assembly__QFfu | 0.0 |  | 80m | $0.18 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 0 | 2 |
| dna-insert__7ypV | 0.0 |  | 4m | $0.07 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0 |
| dna-insert__L7NG | 0.0 |  | 181m | $0.23 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 5 |
| dna-insert__uxd4 | 0.0 |  | 66m | $0.10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 2 |
| gcode-to-text__3ayS | 0.0 | AgentTimeoutError | 58m | $0.09 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| gcode-to-text__NH9w | 1.0 |  | 108m | $0.18 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 2 | 0 | 2 |
| gcode-to-text__dWSC | 0.0 | AgentTimeoutError | 147m | $0.12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 3 |
| intrastat-meldung__6JRf | 0.0 |  | 175m | $0.44 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 2 | 0 | 5 |
| intrastat-meldung__UEMD | 0.0 |  | 115m | $0.26 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 2 | 0 | 1 |
| intrastat-meldung__f8Vb | 0.0 |  | 772m | $0.71 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 2 | 0 | 10 |
| mteb-leaderboard__U4oq | 1.0 |  | 229m | $0.22 | 0 | 0 | 2 | 1 | 1 | 0 | 0 | 2 | 0 | 2 |
| mteb-leaderboard__avCw | 1.0 |  | 297m | $0.23 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 2 | 0 | 1 |
| mteb-leaderboard__hbhk | 1.0 |  | 130m | $0.18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 2 |
| vpp-loss-divergence__PQAT | 1.0 |  | 295m | $0.63 | 0 | 0 | 10 | 1 | 1 | 0 | 0 | 2 | 0 | 4 |
| vpp-loss-divergence__TNdG | 1.0 |  | 124m | $0.35 | 0 | 0 | 6 | 0 | 1 | 0 | 0 | 2 | 0 | 2 |
| vpp-loss-divergence__bJJS | 0.0 |  | 887m | $1.65 | 0 | 0 | 25 | 3 | 1 | 0 | 0 | 8 | 0 | 3 |
| wal-recovery-ordering__5VpB | 0.0 |  | 716m | $0.21 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 5 |
| wal-recovery-ordering__NTfu | 0.0 |  | 7m | $0.14 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| wal-recovery-ordering__zXHv | 0.0 |  | 125m | $0.19 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 4 |
