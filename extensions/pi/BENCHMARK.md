# pi with and without pi-gnosh

The question: does gnosh's mem stack and Gno machines, with frames and slides
in place of pi's summary, do better than pi's own compaction?

## Setup

Both arms are the same pi (1.6.0), model, effort and settings; only the
extension differs.

| | |
| :- | :- |
| tasks | FrontierHarness `frontier-harness-eval@v1.1.0` (Harbor 0.26, Docker), the tasks where pi compacted in earlier 128K runs plus two other long ones: dna-assembly, dna-insert, gcode-to-text, intrastat-meldung, mteb-leaderboard, vpp-loss-divergence, wal-recovery-ordering |
| model | `deepseek/deepseek-v4.1-flash-1017` on OpenRouter, provider pinned (BaseTen), reasoning effort max, also for pi's summary calls |
| window (round 1) | 65,536 tokens in pi's `models.json` for both arms (pi's default 128K made compaction rare), max output 32,768. Round 2 used 128K; see the settings table below. |
| compaction | `reserveTokens` 16,384 (point 49,152), `keepRecentTokens` 20,000 |
| pi-gnosh | slides at the same point; pi's summary only when slides cannot bring the context under it |

Round 3 is reported below the round-2 settings. Both arms are complete (42 trials).

## Results (round 1, 2026-11-23/24, one trial per task and arm)

| task | pi | pi + pi-gnosh |
| :- | :- | :- |
| gcode-to-text (pilot) | **pass**, 13.1m, 78K out, $0.17, 4 compactions | timeout (15m), 71K out, $0.15, 0 compactions, 4 slides, 4 pushes / 2 pops |
| dna-assembly | timeout (30m), 184K out, $0.33, 6 compactions | fail, 13.3m, 88K out, $0.15, 0 compactions, 2 slides, 5 / 5 |
| dna-insert | **pass**, 13.1m, 81K out, $0.14, 2 compactions | fail, 4.7m, 29K out, $0.05, 0 compactions, 0 slides, 6 / 6 |
| intrastat-meldung | fail, 96.3m, 486K out, $1.03, 22 compactions | fail, 10.8m, 63K out, $0.16, 0 compactions, 0 slides, 14 / 14 |
| mteb-leaderboard | **pass**, 10.3m, 43K out, $0.12, 3 compactions | **pass**, 15.6m, 29K out, $0.12, 0 compactions, 4 slides, 4 / 4 |
| vpp-loss-divergence | fail, 157.4m, 1,067K out, $2.11, 43 compactions | fail, 9.5m, 31K out, $0.22, 0 compactions, 12 slides, 2 / 0 |
| wal-recovery-ordering | **pass**, 26.8m, 185K out, $0.36, 7 compactions | fail (2 of 97 hidden tests), 14.2m, 87K out, $0.13, 0 compactions, 1 slide, 6 / 6 |
| **total** | **4/7**, 347m, 2.12M out, $4.26, 87 compactions | **1/7**, 83m, 0.40M out, $0.97, 0 compactions, 23 slides, 37 pops |

Costs are from each session's own usage at BaseTen list prices (input
$0.30, cached $0.007, output $1.20 per M), pi's summary calls included.
`python3 bench/analyze.py` gives the full table (requests, cached tokens,
peak context, Gno calls).

What it shows, and what it does not:

- **pi-gnosh replaced compaction completely in these runs.** It never let
  pi summarize. Peak context was 36–58K against 48–61K for plain pi;
  both sometimes exceeded the 49,152-token compaction point.
- **It lost on the answers. Early stopping is a hypothesis, not a proven
  cause of those failures.** On dna-insert and intrastat-meldung no rounds
  slid, but frame pops still removed work from context. Thus zero slides
  does not rule out information loss. The pi-gnosh runs ended much sooner,
  with about a fifth of plain pi's output: the model popped its plan and
  stopped. A gnosh session checks every
  top-level todo closed as done before a turn may end, and sends the model
  back when it does not hold (`internal/memjoin/goal.go`). `gnosh bridge` did
  not run that check, so pi stopped on the model's word. vpp-loss-divergence
  even stopped with its frame still open. Round 1 ran without gnosh's
  checks: neither the close check with its review nor the turn-end judge.
  Both now run in the bridge, as gnosh's own code (see the README).
- **One trial per task is noise.** One rerun of dna-insert with the check
  (below) ran 28 minutes instead of 4.7, before the check ever fired. 4/7
  against 1/7 is not a significant difference either way, and gcode-to-text
  timed out at 15 minutes, which cuts the gnosh arm short.
- The 64K window is smaller than pi's default 128K. It was chosen so that
  compaction happens at all on these tasks.

### With a self-check before stopping (one trial; since replaced)

Between round 1 and the bridge's own checks, the extension sent the same
model back to check its work itself before the run could end. That was not
gnosh's check (no separate judge, no close review), and it has been replaced
by gnosh's own.

| task | pi + pi-gnosh with the self-check |
| :- | :- |
| dna-insert | fail, 28.0m, 192K out, $0.35, 0 compactions, 7 slides, 8 / 8. The check fired once, after the top todo's pop. The model re-checked with its tools and kept the same wrong primer split (Tm difference 7.4 °C by the verifier's annealing region, against the 5 °C allowed). |

The self-check fired as intended: the run was sent back once and the model
attempted verification against the files, but kept a wrong answer. This
is not an independent judge and does not establish correctness. A single
trial cannot say whether it closes the gap.

### What a meaningful comparison needs

Three trials per task and arm on these seven tasks, with gnosh's checks in
the bridge, was the plan for round 2. The estimate beforehand was about $20
to $32 and 6–8 hours. Round 2 ran those settings and is reported below. It
was cut short by the API key's own $50 limit, so nine trials never got a
model reply.


## Results (round 2, 2026-11-24, 128K window, up to three trials)

Both arms used the settings in the table below, on the same seven tasks, with
gnosh's close review and turn-end judge in the bridge, slides only when mem
held a record of the work, and the fix for pi's answer cap after a cut. The
run started at 21:59 UTC+1 and the last scored trial finished at 23:58 UTC+1.

The OpenRouter key's own limit is $50. That is separate from the $75 ceiling
that had been approved for this round, and it cannot be raised from the
runner. The local proxy was therefore capped at $47.25 so the key would not
start refusing mid-reply. The proxy began returning 429 at 23:54 UTC+1
(spent $47.10). In-flight replies pushed spend to $47.32. Key usage ended at
$49.66 of $50.

Nine trials that Harbor still scored as reward 0 were not real attempts: the
agent ran for one or two seconds, the first completion came back with
`stopReason: error` and no tokens, and the verifier then marked the untouched
workspace as a fail. They are listed at the end and are excluded from the
counts and means below. A raw 9/21 against 3/21 would count those as fails.

| task | pi | pi + pi-gnosh |
| :- | :- | :- |
| dna-assembly | **2/3**, mean 16.1m, $0.22, 5 compactions | 0/3, mean 12.8m, $0.19, 0 compactions, 0 slides, 20 / 20 |
| dna-insert | **2/2**, mean 8.7m, $0.09, 0 compactions (1 unrun) | **1/2**, mean 7.3m, $0.10, 0 slides, 12 / 12 (1 unrun) |
| gcode-to-text | **2/3**, mean 10.2m, $0.14, 2 compactions | 0/2, mean 12.0m, $0.14, 1 slide, 8 / 6; one 15m timeout (1 unrun) |
| intrastat-meldung | 0/2, mean 38.2m, $0.77, 16 compactions (1 unrun) | 0/2, mean 15.0m, $0.33, 3 slides, 19 / 18 (1 unrun) |
| mteb-leaderboard | **2/3**, mean 14.3m, $0.18, 5 compactions | **2/3**, mean 18.2m, $0.14, 2 slides, 15 / 12 |
| vpp-loss-divergence | **1/2**, mean 48.5m, $0.71, 17 compactions (1 unrun) | 0/2, mean 77.0m, $1.31, 50 slides, 23 / 16 (1 unrun) |
| wal-recovery-ordering | 0/2, mean 10.7m, $0.15, 1 compaction (1 unrun) | 0/2, mean 10.1m, $0.15, 0 slides, 14 / 14 (1 unrun) |
| **total (scored)** | **9/17**, 334m, 2.15M out, $5.03, 46 compactions | **3/16**, 336m, 1.62M out, $5.09, 3 compactions, 56 slides, 111 pushes / 98 pops |

Costs are again from each session's own usage at the same BaseTen list
prices, side requests included. The gnosh arm's close reviews, judges and
namers cost $0.42 of its $5.09. Key spend for the round was about $10.35.
`python3 bench/analyze.py` still prints every Harbor trial, including the
nine unrun ones; drop trials with no tokens before you take a mean.

What it shows, and what it does not:

- **On the trials that actually ran, pi-gnosh still lost.** 3/16 against
  9/17. It matched plain pi only on mteb-leaderboard (2/3 each) and did not
  beat it on any task. That is not explained by the nine unrun trials, by
  cut-off replies (there were no length stops), or by a missing close check
  in the bridge.
- **Early stopping is no longer the whole story.** Several short tasks had
  similar run times on both arms. On vpp-loss-divergence the gnosh arm ran
  longer and spent more (99.2m + 54.9m, $1.94 + $0.69) than plain pi
  (47.7m + 49.3m, $0.74 + $0.67) and still failed both. One of those gnosh
  runs slid 44 times, never popped a frame, and never reached the turn-end
  judge.
- **Some losses were not from slides.** All three dna-assembly trials on
  the gnosh arm failed with zero slides; peak context was 42–89K, under or
  around the 96K compaction point. The model closed its frames (20 pops)
  and stopped. wal-recovery-ordering was the same pattern: 0/2 each, no
  slides on the gnosh arm, similar time and cost.
- **The mem stack did not fully replace compaction.** The gnosh arm still
  let pi write a summary three times, when a slide was refused or could not
  bring the context under the point (four slides were refused because mem
  held no record). 56 slides went ahead, most of them on vpp-loss-divergence.
- **The turn-end judge never sent the model back** (0 send-backs). It ran
  on 12 of the 16 scored trials; five of those 12 replies were cut off at
  300 output tokens, because reasoning used most of the small cap, and
  those trials still ended. Four scored trials never reached a turn-end
  judge at all: the 15-minute gcode-to-text timeout, one mteb-leaderboard
  fail that had 11 mid-run API errors, and both vpp-loss-divergence fails.
  Close reviews mostly completed (90 of 91). Almost every frame-namer call
  also hit the length cap; that is a setup problem for names, and it is
  not counted as a send-back.
- **The Gno VM was barely used for maths** (20 scratch calls). The rest of
  the gnovm calls are mem. This round still tests the memory stack more
  than the VM.
- **The 15-minute gcode-to-text timeout** is the task's own limit. One
  gnosh trial hit it; plain pi's three trials all finished under it.

### Trials that did not run

All nine started after the proxy was already returning 429 (from 23:54
UTC+1). Each agent's first model call failed; wall time was under two
minutes, most of it setup.

| arm | trial | started (UTC+1) |
| :- | :- | :- |
| pi | dna-insert__KVGN39S | 23:55:55 |
| pi | wal-recovery-ordering__nG4JMf4 | 23:56:04 |
| pi | vpp-loss-divergence__LB6zJY5 | 23:56:38 |
| pi | intrastat-meldung__gzHtx4d | 23:57:06 |
| pi + pi-gnosh | gcode-to-text__mrXWi2F | 23:56:12 |
| pi + pi-gnosh | dna-insert__zdp7sh3 | 23:56:51 |
| pi + pi-gnosh | vpp-loss-divergence__ftM9Usa | 23:57:03 |
| pi + pi-gnosh | wal-recovery-ordering__EeYrivV | 23:57:02 |
| pi + pi-gnosh | intrastat-meldung__iPr8oR3 | 23:57:33 |

No other trial was left unrun. The one Harbor exception among the scored
trials is gcode-to-text__F3rG7nZ on the gnosh arm (`AgentTimeoutError` at
15 minutes); that is a real attempt and is counted in 0/2 above.

To finish the planned 3×7×2, the OpenRouter key limit has to be raised
(it has $0.34 left of $50). Only these nine trials should be rerun, at the
same settings. That is likely about $4 to $8 more, most of it one more
vpp-loss-divergence and one more intrastat-meldung on each arm. The 33
scored trials should be kept.

## Rerun

Everything is in [`bench/`](bench): `pi_harbor/agent.py` (`PiArm`, Harbor's
pi agent with the window and compaction settings set, and for the gnosh arm
this extension and a gnosh binary uploaded and gnosh put on `PATH`),
`run.sh`, `tasks.txt`, and `analyze.py` for the table.

    cd bench
    (cd ../../.. && CGO_ENABLED=0 GOOS=linux go build -trimpath -o /tmp/gnosh .)
    export GNOSH_BIN=/tmp/gnosh OPENAI_BASE_URL=https://openrouter.ai/api/v1 OPENAI_API_KEY=...
    ARM=vanilla JOBNAME=r2-vanilla ./run.sh
    ARM=gnosh   JOBNAME=r2-gnosh   ./run.sh
    python3 analyze.py jobs/r2-vanilla jobs/r2-gnosh

The runs here also went through a small local proxy, which:

- pins the provider (BaseTen);
- sets max reasoning effort on the main requests and on pi's summary
  calls;
- sets low effort on gnosh's own check requests (tools-less, at most 2,048
  tokens: the close review, the goal judge and the namer). gnosh asks its
  lowest thinking for those.

Without the proxy, OpenRouter may route each request to a different
provider.

## Settings used in round 2, and why

| setting | round 1 | round 2 | why |
| :- | :- | :- | :- |
| window | 64K | 128K | Both arms use the same window. The model's own window is 1M, so the window is artificial on purpose: with no compaction there is nothing to compare. At 64K, plain pi compacted 83 times on six tasks (43 on vpp-loss-divergence alone, a 157-minute run). The gnosh arm carried about 2.8K more fixed prefix (4.4–5.1K against 1.6–2.3K) and slid inside todos 19 times. 128K is still small enough that the long tasks compact (vpp-loss-divergence, intrastat-meldung, wal-recovery-ordering, dna-assembly), and it is the regime gnosh's frames are designed for (`frames.md` §8.8: "for the intended regime run 32K or more"). |
| reserve | 16K | 32K | pi caps each answer at window − input − margin (pi-ai `clampMaxTokensToContext`). In round 1 that cap cut replies to one token: vanilla's 400 errors "max_tokens must be at least 2" and the length stops that ended both vpp runs. A 32K reserve leaves about 28K of answer at the point, above the largest reply seen (21K). |
| keep recent | 20K | 20K | pi's default |
| max output | 32K | 32K | no reply came near it (largest 21K) |
| timeouts | ×1 | ×1 | the tasks' own; `TMULT` changes it for both arms |
| trials | 1 | 3 per task and arm, 7 tasks | |

The gnosh arm's own fix for the one-token cap is in the extension (`staleUsage`). After a pop or slide, pi sized requests from a reply's usage that still counted the removed work.

## Results (round 3, 2026-11-26, 128K window, three trials)

Same seven tasks and the same settings as round 2 (128K window, 32K reserve,
20K keep recent, 32K max output). The gnosh arm is the lean build of
`e789bc9` (PR #12): lean mode on by default, check requests with reasoning
off, a verify-after-pop note, a per-frame slide cap of 6, and kept facts
shown at the root after a pop. A 5-cent smoke test first confirmed that, with
reasoning off, the judge returns a complete JSON verdict (`finish_reason`
stop, 53 tokens, no reasoning) and the namer returns usable names (reasoning
tokens 0).

The run started at 09:32 UTC+1. A box replacement at about 11:50 UTC+1
stopped the in-flight trials; finished results were kept. The job was resumed
at 12:36 UTC+1 on a new OpenRouter key (limit $50, starting from $0) with
`harbor jobs resume`. The gnosh arm finished all 21 trials. One plain-pi
trial, `intrastat-meldung__cHAhLeY`, ran until it hit the 8-hour agent limit
(`AgentTimeoutError`, reward 0) on Nov 27 at 14:40 UTC+1; the last 5.5 hours of
it were one `grep -R` over the container's whole filesystem. The box was idle
for much of the time, so its wall clock (27 h) is much longer than its 8 h
of container time. All 42 trials are in the totals below.

| task | pi | pi + pi-gnosh |
| :- | :- | :- |
| dna-assembly | 0/3, mean 5.8m, $0.08, 0 compactions | 0/3, mean 9.5m, $0.16, 0 compactions, 1 slide |
| dna-insert | 1/3, mean 4.8m, $0.06, 0 compactions | **2/3**, mean 8.5m, $0.16, 3 compactions, 0 slides |
| gcode-to-text | **2/3**, mean 7.8m, $0.11, 3 compactions; one 15m timeout | **2/3**, mean 12.7m, $0.19, 0 compactions, 3 slides; one 15m timeout that still passed |
| intrastat-meldung | 0/3, mean 562.7m (one 8h timeout), $0.63, 19 compactions | 0/3, mean 34.2m, $0.82, 10 compactions, 16 slides, 8 refused, 2 send-backs |
| mteb-leaderboard | **3/3**, mean 23.8m, $0.16, 4 compactions | **2/3**, mean 29.8m, $0.14, 2 compactions, 1 slide; one 60m timeout |
| vpp-loss-divergence | **1/3**, mean 112.8m, $1.63, 57 compactions | **3/3**, mean 96.5m, $1.45, 42 compactions, 12 slides |
| wal-recovery-ordering | **2/3**, mean 10.2m, $0.17, 3 compactions | **2/3**, mean 8.1m, $0.14, 0 compactions, 0 slides |
| **total** | **9/21**, 2183m, 3.58M out, $8.55, 86 compactions | **11/21**, 598m, 3.68M out, $9.16, 57 compactions, 33 slides, 89 pops |

Costs are from each session's own usage at the same BaseTen list prices, side
requests included. The gnosh arm's close reviews, judges and namers cost
$0.33 of its $9.16. Proxy spend for the whole of round 3 is about $23.8.

What it shows, and what it does not:

- **The extension is ahead, 11/21 against 9/21.** In round 2 the scored
  trials were 3/16 against plain pi's 9/17. The last plain-pi
  `intrastat-meldung` trial timed out at 8 h with reward 0, so the final
  score on both arms of that task is 0/3.
- **The gain is on the long task that used to be a loss.** All three
  `vpp-loss-divergence` trials passed on the gnosh arm (3/3, mean 96.5m,
  12 slides, 42 compactions), against 1/3 on plain pi (mean 112.8m, 57
  compactions). In round 2 the gnosh arm was 0/2 on this task, including a
  44-slide runaway that never popped. The slide cap of 6 held: the busiest
  finished frame path on vpp was 7 slides of a trial that also compacted,
  and that trial passed. One of the three vpp wins used no frames at all
  and fell through to pi's summaries 23 times (lean mode, no pushes).
- **On the short tasks the arms now match or the extension is slightly
  ahead:** dna-insert 2/3 vs 1/3, gcode-to-text 2/3 each, wal-recovery-ordering
  2/3 each. mteb-leaderboard is 2/3 against plain pi's 3/3.
  **dna-assembly is still 0/3 on both arms** (plain pi was 2/3 in round 2).
  Kept facts did fire: the push addendum on 18 of 21 gnosh trials, the
  kept-facts list 30 times across 13 trials, and the verify-after-pop note
  51 times across 16 trials. That did not produce a passing primer set.
- **The namer still hits its 24-token cap** (62 of 93 calls ended with
  `finish_reason` length; 31 finished with `stop`). Reasoning is not the
  cause (0 reasoning tokens, as in the smoke test). For a single text the
  namer's budget is 24 tokens (`internal/memjoin/namer.go`); the model often
  writes more than one candidate name, or a name plus extra lines, and is
  cut off. When several texts are named together the budget is 16 per line,
  and complete answers often use 28–38 tokens. Raising the single-name cap
  from 24 to 48 or 64, and tightening the prompt to one name on one line,
  would stop most of these cut-offs. `readNames` already takes the first
  line, so the names used in this run were usually still usable.
- **The turn-end judge ran to completion** (18/18 goal-judge calls and 86/86
  close reviews finished with `stop`). It sent the model back twice, both
  on `intrastat-meldung__zVEXhkU`, when it found the close not met (portal
  rejected, then a mismatch between the hub XML and the archived XML). On
  every other finished trial the `end` op returned `action: end`. That is
  not a wiring failure: on the failed dna-assembly, wal, and gcode trials
  the judge said "Task done", taking the agent's visible files and
  self-reported checks as proof, while the hidden verifier later failed.
  A send-back only happens when the judge says a closed todo is not met.
  Tightening the judge so it does not treat the agent's own summary as
  sufficient evidence is the follow-up, not another connection fix. The
  two send-backs on intrastat did not turn that trial into a pass.

The table is final: `intrastat-meldung__cHAhLeY` finished (timeout, reward 0).

## Why pi-gnosh still compacts, and what changed (round 3 follow-up)

Round 3's gnosh arm made 57 pi summaries beside 33 slides. `bench/r3-compactions/causes.py`
classifies each one from the session logs (the compaction entries, the extension's
`pi compacts … the slides freed N` and `nothing slid` lines, and the frame stack rebuilt from
each tool result's frames):

| cause | summaries | where |
|---|---|---|
| the session stood in no todo, so nothing could slide | **44** | `vpp-loss-divergence` 33 (23 in one trial that never pushed a todo, 9 in one that pushed its first at round 219, 1 after its last pop), `dna-insert` 3 and `mteb-leaderboard` 2 (trials that never pushed), `intrastat-meldung` 6 (after its root todo was popped) |
| `room` refused: work mem had no record of | 2 | `intrastat-meldung` |
| `room` refused: the todo had slid 6 times | 3 | `intrastat-meldung` 2, `vpp-loss-divergence` 1 |
| after such a summary the todo's own push is behind it, so nothing of it can slide until it pops | 8 | `vpp-loss-divergence`, one trial, one todo |
| a slide freed less than it was asked | **0** | |

Every slide that happened freed enough (the 33). The summaries are not a failure of the slide; they
are the places no slide could start. Three trials (28 summaries) never entered a todo at all, though
each used mem (`mem.Show`, `mem.Fact`): lean mode no longer tells the model to push.

Two changes, both in the bridge and the extension, none in gnosh's own loop
(`spec/gnosh/bridge.md` §10.7, README "Fewer summaries"):

1. **The todo line** (`step`, `nudge`): with no todo open, at 40% and 75% of the point, the model is told
   that a summary is the only way left to make room and to put the work in todos. In round 3 the
   model kept something in mem within three replies of a slide-soon line in 38 of 49 cases.
2. **The automatic keep** (`room`, `autokeep`): where a slide would take work mem has no record of, the
   bridge writes a digest of it to mem as a thought, with no model call, and slides instead of refusing.
   The model is shown what was kept. If mem refuses it as a secret, it is written again with long values
   cut short; if it refuses that, nothing slides. The slide limit stays.

**Offline replay** (no model calls, no spend; `bench/r3-compactions/replay_fix.py` through the real
bridge with a fresh mem per compaction): each of the 57 contexts is rebuilt as the extension had it and
`room` is asked with `covered` and `autokeep`. The two uncovered refusals slid (38K and 44K tokens against
13K and 15K asked). For the 44 top-level summaries the replay assumes the model opened one todo a round after the
todo line (the first context at 40% of the point); that is a hypothesis, not a measurement. Before the
limit of 6 slides per todo, 41 of the 44 slid. mem refused the digest of 8 of them as a secret
(a hash, a path read as a key); the shortened digest was accepted every time. Only the first summary of a
stretch is a clean replay; later ones assume the earlier slides happened.

| task | summaries | top-level, replay slides | …with the limit of 6 per todo | top-level, still summary | uncovered → slide | capped | in-frame after a summary |
|---|---|---|---|---|---|---|---|
| dna-insert | 3 | 3 | 3 | 0 | 0 | 0 | 0 |
| intrastat-meldung | 10 | 4 | 4 | 2 | 2 | 2 | 0 |
| mteb-leaderboard | 2 | 2 | 2 | 0 | 0 | 0 | 0 |
| vpp-loss-divergence | 42 | 32 | 12 | 1 | 0 | 1 | 8 |
| **all** | **57** | **41** | **21** | **3** | **2** | **3** | **8** |

summaries that become slides: 43 of 57 without the limit, 23 of 57 with it; at the measured 78% follow-through of a nudge: about 18 to 34

So the fix, if the model follows the line, turns up to 43 of 57 summaries into slides (23 with the limit of
6 slides per todo, which bites on the two vpp trials that would stay in one todo; about 18 to 34 at the
78% follow-through measured above). It cannot touch the 8 that follow a summary inside one todo, the 3
refused by the limit, and the 3 top-level cases where nothing could be cut. Whether it raises the score is
unmeasured: a new benchmark run is needed. Round 3's 21 gnosh trials cost $9.16 by the results' own count
(about $12 on the proxy, which also saw the side calls and the first attempts); a gnosh-only round on this build
would cost about the same, and both arms about $20 to $24. The proxy's key had about $38 left when this was written.


## Results (round 4 and round 5, 2026-11-27 to 11-29)

Both rounds use the same 7 tasks, 3 attempts each, 128K window, 32K reserve, `keepRecent` 20K, max output 32K,
deepseek-v4.1-flash through the proxy with `-check-effort off`. Round 4 ran both arms on the build of PR #14 (the todo
line and the automatic keep); round 5 ran the gnosh arm only, on PR #15. The analysis is in `bench/r4-r5/`
(`analyze_r5.py`, which reads the Harbor job directories and the sessions' logs, and its output
`r5-analysis.md`/`.json`; `r4-diagnosis-interim.md` is the note written when 40 of the 42 trials of round 4 were done).

**The extension did not pass more tasks than plain pi in either round: 11/21 (r3), 7/21 (r4) and 6/21 (r5) for the
extension, against 9/21 (r3) and 13/21 (r4) for plain pi.**

| | plain pi, r3 | plain pi, r4 | pi-gnosh, r3 | pi-gnosh, r4 | pi-gnosh, r5 |
|---|---|---|---|---|---|
| passed | 9/21 | **13/21** | **11/21** | 7/21 | 6/21 |
| agent timeouts | 2 | 3 | 2 | 4 | 3 |
| cost, list price of the sessions' own usage | $8.55 | $7.34 | $9.16 | $6.85 | $6.52 |
| cost, proxy ledger (all attempts and side calls, lost work included) | $11.27 | $10.81 | $12.31 | $7.13 | $6.74 |

(The round 3 ledger figures are the sums over the time window of round 3. The ledger counts trials that a box reset
killed; see "Box resets" below.)

| task | plain r3 | plain r4 | gnosh r3 | gnosh r4 | gnosh r5 |
|---|---|---|---|---|---|
| dna-assembly | 0,0,0 | 0t,1,1 | 0,0,0 | 0t,0,1 | 0t,0,0 |
| dna-insert | 0,0,1 | 1,0,1t | 1,1,0 | 0,0,0 | 0,0,0 |
| gcode-to-text | 0t,1,1 | 1,1,0t | 1,0,1t | 0,0t,1t | 0t,1,0t |
| intrastat-meldung | 0,0t,0 | 0,0,0 | 0,0,0 | 0,0,0 | 0,0,0 |
| mteb-leaderboard | 1,1,1 | 1,1,1 | 1,0t,1 | 1t,1,1 | 1,1,1 |
| vpp-loss-divergence | 1,0,0 | 0,1,0 | 1,1,1 | 1,0,0 | 1,1,0 |
| wal-recovery-ordering | 0,1,1 | 1,1,1 | 0,1,1 | 0,1,0 | 0,0,0 |
| **total** | **9** | **13** | **11** | **7** | **6** |

(One result per attempt: 1 pass, 0 fail, `t` the agent hit its time limit; a trial that hit it can still have
passed.)

Counters, for the gnosh arms (r3 is the build before PR #14; r4 and r5 have it):

| | r3-gnosh | r4-gnosh | r5-gnosh |
|---|---|---|---|
| pi summaries written | 57 | **0** | **0** |
| pi summaries that failed (of those, "generation hit the token cap") | 0 | 21 (19) | 0 |
| compactions the extension cancelled because a slide was enough | 33 | 71 | 51 |
| slides | 33 | 83 | 51 |
| digest keeps (the automatic keep) | 0 | 27 | 7 |
| digest keeps that failed | 0 | 1 | 2 |
| todo lines said / followed by a todo in the next replies | 0 / 0 | 19 / 15 | 7 / 6 |
| pushes / pops of todos | 100 / 89 | 234 / 172 | 148 / 143 |
| re-asks after a reply of reasoning alone | 0 | 0 | 0 |
| bare replies (reasoning alone, no call, no text) | 0 | 1 | 0 |
| calls refused for the todo depth limit | 0 | 0 | 0 |
| deepest todo path (levels); trials past 4 | 3; 0 | **54**; 2 | 8; 1 |
| provider error replies (pi retries them) | 6 | 39 | 59 |

Plain pi in the same counters: summaries written 86 (r3) and 67 (r4), failed 7 (all the token cap) and 1; provider error
replies 4 and 39.

### Round 4 (both arms, PR #14)

PR #14 did what it was written to do mechanically. The gnosh arm made no pi summary in round 4 (57 in round 3) and
slid instead, 83 times, the automatic keep wrote 27 digests, and the todo line was followed 15 times in 19. The
pass rate did not follow: 7/21 against 13/21 for plain pi in the same round and 11/21 for the extension in round 3.

What we think happened (from the 40 of 42 trials that were done at the time; the last two trials, plain pi on
`vpp-loss-divergence`, changed nothing in it):

1. **Most of the drop against round 3 is noise.** On the five tasks other than `vpp-loss-divergence` and
   `intrastat-meldung` (15 trials per arm) the passes were plain r3 8, gnosh r3 8, plain r4 12, gnosh r4 6. Two-sided Fisher: gnosh r3
   against gnosh r4 p=0.72, plain r3 against plain r4 p=0.25, gnosh r4 against plain r4 p=0.06. The failed `dna-insert`
   trials (Tm gap above 5 °C twice, an annealed part above 45 nt once) have the same asserts as plain pi's failures in
   rounds 3 and 4; the two failed `wal-recovery-ordering` trials both failed `test_scenario_30`, which a round 3 gnosh
   trial failed too; of the `gcode-to-text` failures one misread the font and one hit the task's own 900 s limit,
   as one plain pi trial did.
2. **The provider got flakier between rounds.** Replies that ended in an error or in reasoning alone, which pi retries:
   4 (plain r3), 6 (gnosh r3), 39 (plain r4), 39 (gnosh r4), 59 (gnosh r5). Both arms see about six times as many in
   round 4 as in round 3.
3. **Two real faults of the todo line, both on `vpp-loss-divergence`.**
   - *Runaway nesting.* One trial got 18 to 54 levels deep (the deepest in round 3 was 3). Its todo line said
     "split what is left into pieces" with `mem.Todo(...)`, which most likely drove it. It made 99 pushes and 45 pops,
     14 "nothing slid" notices, and 58 compaction attempts, of which 18 pi summaries failed with "generation hit the token
     cap" and 2 with a provider 400; then the context overflow recovery failed and the run died after 2261 messages at $2.25. (A plain pi trial
     of round 3 also had seven of those failed summaries, so the cap is pi's problem too.)
   - *An early stop.* One trial got the todo line 46% into the window after two minutes of reading large diffs, answered it with
     reasoning alone (no call, no text), and pi ended the run on it with no work done.
4. The todo line fired late in the short tasks (35-93% of the way through, after the first todo was popped), asking for a
   new todo when the work was about done. Outside `vpp` the nudged trials passed 5 of 14 and the others 1 of 4: too few to
   say anything either way.
5. Not the cause: digest keeps (1 failed), send-backs (1 against 2 in round 3), timeouts (4, against 3 for plain pi).

### Round 5 (gnosh arm only, PR #15)

PR #15 (`0ad69bb`, on `main`) made four changes (spec §10.8): the todo line asks for one shallow todo and no longer says to
split, and is said only to a session that never stood in a todo; a depth limit of 4 todos (`max_depth`); one re-ask after a
reply of reasoning alone; and pi's summary written with reasoning off (falling back to pi's own).

**The extension passed 6/21, the lowest of the five arms.** That is no recovery from round 4 (Fisher on all 21: r5 against
r4 p=1.0), and lower than round 3 (p=0.21). Over the five short tasks the extension passed 10 of 30 in rounds 4 and 5 (6 + 4) and
plain pi 20 of 30 in rounds 3 and 4 (8 + 12), p=0.02. That comparison was picked after the results were seen, the arms ran in
different windows, and round 3 alone was a tie on those tasks (8 against 8), so it is a signal to test and not a finding.
Nothing here shows the extension ahead of plain pi on pass rate, and rounds 4 and 5 lean the other way.

Did PR #15's changes show up in the logs?

| change | in the logs? | what the logs show |
|---|---|---|
| shallower todo line, said only to a session that never stood in a todo | **yes** | 7 lines in 21 trials, against 19 in round 4; 6 followed. The deepest path fell from 54 to 8, in one `vpp` trial; every other trial stayed at 2 or less |
| depth limit of 4 | **no: it was off** | 0 calls refused, and one trial stood 8 deep. `PI_GNOSH_MAXDEPTH` unset parsed to `NaN`, so the extension never sent `max_depth`; its test set the variable. This branch fixes the default (4) with a test that runs with the variable unset. Round 5 says nothing about the limit |
| re-ask after a reply of reasoning alone | **no occasion** | 0 bare replies in 21 trials, so 0 re-asks. The early stop of round 4 did not recur, but nothing shows the re-ask would have caught it |
| pi's summary without reasoning | **no occasion** | pi wrote no summary in round 5 (its 51 compactions were all cancelled by the extension because a slide was enough), so the new summary call and its fallback never ran in a trial. The 21 failed summaries of round 4 did not recur because there were none to fail |

So only the new wording of the line was tested. With it `vpp-loss-divergence` went 2/3 (1/3 in round 4, 3/3 in round 3), the
other tasks did not improve, and `wal-recovery-ordering` and `dna-insert` went 0/3 each, including trials that were
never given a todo line or a digest (the three `wal` trials: no lines, no slides), which points at the provider window or at
something in the build before PR #14, not at the line. Two trials ended in minutes by the model's own choice and not
by an interruption: `dna-insert__7ypV` (4 min, Tm gap 6.5 °C) and `wal-recovery-ordering__NTfu` (7 min, two hidden tests failed).

| trial | result | wall | cost | slides | digests | todo lines | deepest path | error replies |
|---|---|---|---|---|---|---|---|---|
| dna-assembly__EBAZ | fail (agent timeout) | 120m | $0.14 | 0 | 0 | 0 | 2 | 3 |
| dna-assembly__PZQT | fail | 112m | $0.21 | 0 | 0 | 0 | 2 | 3 |
| dna-assembly__QFfu | fail | 80m | $0.18 | 1 | 0 | 0 | 2 | 2 |
| dna-insert__7ypV | fail | 4m | $0.07 | 0 | 0 | 1 | 1 | 0 |
| dna-insert__L7NG | fail | 181m | $0.23 | 0 | 0 | 0 | 2 | 5 |
| dna-insert__uxd4 | fail | 66m | $0.10 | 0 | 0 | 0 | 2 | 2 |
| gcode-to-text__3ayS | fail (agent timeout) | 58m | $0.09 | 0 | 0 | 0 | 2 | 0 |
| gcode-to-text__NH9w | pass | 108m | $0.18 | 0 | 0 | 1 | 2 | 2 |
| gcode-to-text__dWSC | fail (agent timeout) | 147m | $0.12 | 0 | 0 | 0 | 2 | 3 |
| intrastat-meldung__6JRf | fail | 175m | $0.44 | 1 | 1 | 0 | 2 | 5 |
| intrastat-meldung__UEMD | fail | 115m | $0.26 | 1 | 0 | 1 | 2 | 1 |
| intrastat-meldung__f8Vb | fail | 772m | $0.71 | 4 | 0 | 0 | 2 | 10 |
| mteb-leaderboard__U4oq | pass | 229m | $0.22 | 2 | 1 | 1 | 2 | 2 |
| mteb-leaderboard__avCw | pass | 297m | $0.23 | 1 | 1 | 0 | 2 | 1 |
| mteb-leaderboard__hbhk | pass | 130m | $0.18 | 0 | 0 | 0 | 2 | 2 |
| vpp-loss-divergence__PQAT | pass | 295m | $0.63 | 10 | 1 | 1 | 2 | 4 |
| vpp-loss-divergence__TNdG | pass | 124m | $0.35 | 6 | 0 | 1 | 2 | 2 |
| vpp-loss-divergence__bJJS | fail | 887m | $1.65 | 25 | 3 | 1 | 8 | 3 |
| wal-recovery-ordering__5VpB | fail | 716m | $0.21 | 0 | 0 | 0 | 2 | 5 |
| wal-recovery-ordering__NTfu | fail | 7m | $0.14 | 0 | 0 | 0 | 2 | 0 |
| wal-recovery-ordering__zXHv | fail | 125m | $0.19 | 0 | 0 | 0 | 2 | 4 |

### Box resets

The machine the runs ran on was replaced nine times: on Nov 28 at 08:48, 10:26, 12:10, 13:58, 15:45, 17:13, 18:53 and 20:37
and on Nov 29 at 07:53 (Europe/Amsterdam time). A replacement kills the trials in flight, which were then run again from the
start with the same settings and the same frozen extension; finished trials were kept. Concretely:

- the two plain pi `vpp-loss-divergence` trials of round 4 that were mid-run at the Nov 28 08:48 reset restarted from scratch;
- several round 5 trials restarted from scratch the same way, and the walls above (up to 887 minutes) probably include the
  time the box was down, so the walls are not a measure of speed and no time comparison is made between the arms.

A restart changes nothing about the finished trial but its start, so the pass counts are not affected. The proxy ledger,
though, also counts the work that was lost: plain pi round 4 costs $10.81 on the ledger against $7.34 at list price, gnosh round 4 $7.13
against $6.85, round 5 $6.74 against $6.52.

### What this shows and does not show

- The mem stack's slide works as a replacement for pi's summary: the gnosh arm wrote no pi summary in rounds 4 and 5 (57 in
  round 3, and 67 to 86 for plain pi), sliding 83 and 51 times instead.
- It has not bought a better pass rate on these seven tasks: 11, 7 and 6 of 21 for the extension in rounds 3, 4 and 5, against 9
  and 13 of 21 for plain pi in rounds 3 and 4. Three attempts per task and a provider that changed between rounds make the
  intervals wide, but the direction of rounds 4 and 5 is not in the extension's favour.
- No round shows a cost advantage: round 5's list-price cost ($6.52) is about plain pi's in round 4 ($7.34), and the
  gnosh arm's walls cannot be compared after the resets.
- Open: whether the todo line and the automatic keep hurt the short tasks (round 5 had few lines and few keeps and still did
  worse on `wal` and `dna-insert`); whether the depth limit, now on by default, changes `vpp-loss-divergence`; and
  whether a re-run of plain pi and the extension on the same day shrinks the gap, which is the experiment to do before
  drawing anything from rounds 4 and 5.

### Spend

The proxy ledger stands at $95.57 against the cap of $108.65 (round 4: plain pi $10.81, gnosh $7.13; round 5: $6.74).
The OpenRouter key shows $38.88 of $50 used.
