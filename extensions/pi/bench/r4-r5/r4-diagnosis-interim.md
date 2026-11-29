# Round 4 regression diagnosis (saved 20:35, 40/42 done: r4-gnosh 21/21, r4-vanilla 19/21; 2 vpp vanilla still running)

## Numbers
- Per arm (finished): r3-vanilla 9/21, r3-gnosh 11/21, r4-vanilla 12/19, r4-gnosh 7/21 ($6.85).
- 5 tasks other than vpp/intrastat (15 trials each): r3 vanilla 8, r3 gnosh 8, r4 vanilla 12, r4 gnosh 6.
  Fisher (two-sided): r4 gnosh vs r4 vanilla p=0.06; r3 gnosh vs r4 gnosh p=0.72; r3 vs r4 vanilla p=0.25; r3 gnosh vs r3 vanilla p=1.0; pooled both rounds gnosh 14/30 vs vanilla 20/30 p=0.19.
- intrastat 0/3 on all four arms. vpp: r3 gnosh 3/3, r4 gnosh 1/3, r3 vanilla 1/3, r4 vanilla 0/1 (+2 running).

## Findings
1. The dna-insert / gcode / wal losses are task-intrinsic, not mechanism:
   - dna-insert 3/3 fails: Tm diff >5C (x2), annealed part >45 nt (x1) - identical asserts to vanilla fails in r3 and r4.
   - wal 2 fails: both hidden test_scenario_30, the same test r3-gnosh failed.
   - gcode: EK7s misread the font (gc0d3_iz_ch4ll3nging), UvTh hit the 900 s task timeout (same as r4-vanilla yj6Q).
   - Gnosh's r3 numbers on these 5 tasks were equal to vanilla's (8 vs 8), r4 vanilla simply drew 12/15; 6 vs 8 for gnosh r3->r4 is well inside noise.
2. Provider drift between rounds: thinking-only/error replies (pi retries them): r3 vanilla 4, r3 gnosh 6, r4 vanilla 25, r4 gnosh 40. Both r4 arms see ~6x more.
3. REAL defect from the nudge on long tasks (vpp):
   - r4-gnosh vpp Le5rM4S (0.0): frame paths reached ~18-54 levels deep (r3-gnosh vpp max path depth 1-2; r4 vpp 69tQ 9). 99 pushes vs 45 pops, 24 digest keeps, 49 slides, 14 "nothing slid: the start of <deep frame> is hidden", 58 compaction attempts: 37 aborted by the extension, 18 pi summaries failed "generation hit the token cap", 2 provider 400, then context overflow recovery failed and the run died after 2261 msgs at $2.25. The nudge wording "split what is left into pieces with mem.Todo(...)" most likely drives the nesting. (r3-vanilla vpp iZcifoC also had 7 token-cap summary failures, so the summariser cap is a pi-side problem too.)
   - r4-gnosh vpp PoEyR9B (0.0): the nudge fired at 46% of the compaction point with no todo open after 2 minutes of big diff reads; model replied thinking-only ("Need create todos now") with stopReason=stop and no tool call, so pi ended the run at 2 min with no work done. One trial, but a hard loss caused by the note.
4. Nudge fires late in short tasks (35-93% of the trial, after the first todo popped), asking for a new todo when work is about done. Outside vpp, nudged trials passed 5/14 and un-nudged 1/4 (n too small; no signal either way).
5. Not culprits: digest keeps (27, only 1 keep failure, no refused slide), send-backs (1 vs 2), timeouts (4 vs 3 AgentTimeoutError in r4 gnosh vs r4 vanilla), cost ($6.85 vs vanilla $5.42, mostly the one runaway vpp trial).
6. pi summaries: 0 successful in r4-gnosh (47 in r4-vanilla). Its 83 slides replaced them: the fix works mechanically (compactions down) but pass rate did not improve.

## Fix ideas (not applied)
- Nudge wording: drop "split what is left into pieces"; do not fire after the first pop when fewer than ~N tool calls remain; once per root and never when a reply is thinking-only (re-ask).
- Cap frame depth (e.g. 4) in the bridge.
- Summariser: raise cap / reasoning off for the pi summary call (pi side).
