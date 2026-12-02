# How `gnosh bridge` conforms to `spec/gnosh/bridge.md`

Each rule of the spec beside the code that keeps it and the test that
proves it. **Spec** is a section of `bridge.md`. **Code** is in this
package unless it names `memjoin` (`internal/memjoin/bridge.go`), which
joins the protocol to the machines. Tests named `TestSpec…` are in
`server_test.go` and use a tool made for the test; `TestBridgePushWorkPop`
(`internal/memjoin/bridge_test.go`) runs the whole program, `gnosh
bridge`, with the real machine tools and mem, the GnoVM in the test's
process.

| Spec | Rule | Code | Test |
| :- | :- | :- | :- |
| 2 | `gnosh bridge [--cwd]`; the folder's project; no model, provider or config needed | `cli` table row `bridge`; `memjoin` `bridgeCommand` | `TestBridgePushWorkPop` (no provider is asked) |
| 2 | ends when standard input ends; its machines go with it | `Serve` returns nil at EOF; `bridgeCommand` defers `p.shutdown` | `TestBridgePushWorkPop` (exit 0 after close) |
| 3 | one JSON object a line each way, up to `MaxLine` | `Serve` | every test |
| 3 | answered one at a time, in order; `id` echoed | `Serve`, `Handle` | `TestSpec3And8Errors` |
| 4 | hello first, else `protocol` and the bridge ends | `Handle` | `TestSpec4Hello` |
| 4 | one version; a host's other version gets `protocol` with `protocols` | `helloReply` | `TestSpec4Hello` |
| 4 | reply: protocol, build, version, project, ops | `helloReply`; `memjoin` passes `buildinfo.BuildID` | `TestSpec4Hello`, `TestBridgePushWorkPop` |
| 5 | gnosh's machine tools, names, descriptions and schemas unchanged, in a fixed order; `confirm` | `toolsReply`; `memjoin` `gnovmtools.New(...).Tools()` | `TestSpec5And6Calls`, `TestBridgePushWorkPop` |
| 6.1 | `session`, `call_id`, `name` needed; empty input is `{}` | `call` | `TestSpec3And8Errors`, `TestSpec5And6Calls` |
| 6.1 | a failure the model sees is `ok` with `is_error` | `call` | `TestSpec5And6Calls` |
| 6.1 | `frames` of the call's own session only | `call`; `memjoin` `bridgeFrames` | `TestSpec5And6Calls`, `TestBridgePushWorkPop` |
| 6.2 | a call `core.Action.Confirm` says needs a person runs only with `confirmed` | `call` | `TestSpec5And6Calls`, `TestBridgePushWorkPop` (`gnovm_drop` delete) |
| 6.3 | a session's stack: its last view's, with later calls' frames applied | `Server.Stack`, `apply`, `view` | `TestSpec5And6Calls`, `TestSpec7View`, `TestBridgePushWorkPop` (the pop is made from it) |
| 6.3 | a call with `entries` is checked against them: `MemFresh`, the close check, the pop's receipt | `call`, `Turns.Sync`; `memjoin` `bridgeHost.options` | `TestSpec11CallAndPrompt`, `TestBridgeCloseCheckAndSendBack`, `TestBridgeReviewAndJudge` |
| 7.1 | entries need unique uuids | `view` | `TestSpec3And8Errors` |
| 7.3 | `messages`, `sources`, `stack`, `tokens`, `over_budget`, `new_slides` from `transcript.View` with `Trace` | `view` | `TestSpec7View`, `TestBridgePushWorkPop` |
| 7.3 | after a pop the popped work is gone and the push's result holds the note | `transcript.View` | `TestBridgePushWorkPop` |
| 7.4 | the prefix through the push is byte for byte the same; a later request extends it | `transcript.View` | `TestBridgePushWorkPop` |
| 8 | the error codes; the bridge goes on after an error but `protocol` | `fail`, `Handle` | `TestSpec3And8Errors`, `TestSpec4Hello` |
| 10.4 | `covered`: room cuts only work mem got a record of since (read from the call and its result: refused or failed calls keep nothing), else frees nothing with a notice; step's slide-soon line once per todo and after each slide | `room`, `step`, `covered`, `recordedSince`; `memjoin` `recordsMem` | `TestBridgeCoveredSlide`, `TestRecordsMem` |
| 10.7 | `autokeep`: an uncovered cut is kept as a digest in mem (shortened when mem refuses it as a secret), then slides; if mem will not take it, nothing slides; the slide limit holds | `room`, `digestOf`, `keepWork`, `keepDigest`; `memjoin` `keepCall` | `TestRoomAutokeepKeepsThenSlides`, `TestRoomAutokeepLeavesCoveredWorkAlone`, `TestRoomAutokeepFailureSlidesNothing`, `TestRoomAutokeepKeepsTheSlideLimit`, `TestAutokeepRetriesShortened`, `TestDigestIsBounded` |
| 10.7 | `nudge`: the todo line at 40% and 75% of the point with the session in no todo, once per level, again after the context stood low | `step`, `rootNudge` | `TestStepNudgesWorkInNoTodo`, `TestStepNoNudgeInsideTodo` |
| 10.8 | the todo line is said only to a session that never stood in a todo, asks for one shallow todo, and does not say to split; the stuck-frame line says to go on at the same level | `step`, `rootNudge`, `session.framed` | `TestStepNoNudgeAfterATodo`, `TestRootNudgeWording` |
| 10.8 | `max_depth` on `call`: a call that enters todos (and pops none) past the limit is not run, with a line to pop first | `call`, `tooDeep` | `TestCallRefusedPastDepthLimit` |
| 10.9 | at a point of at most 32768, the todo line with the first prompt (`point` on `prompt`, lean too) or else at the first `step`, once a session; not in a todo, not at a larger point | `prompt`, `step`, `earlyTodoLine`, `earlyTodo` | `TestSmallWindowTodoLineWithThePrompt`, `TestSmallWindowTodoLineAtTheFirstStep`, `TestSmallWindowTodoLineOnlyWhenSmall` |
| 11 | `prompt` with `text` starts a turn | `prompt`, `Turns.Prompt` | `TestSpec11CallAndPrompt` |
| 11 | a refused close is the call's error; a refused close the turn would end in sends the model back once | `memjoin` `checkCloses`, `closeDriver` | `TestBridgeCloseCheckAndSendBack` |
| 11.0 | `end` asks a session's drivers in order, with checkpoints | `end`; `agent.HostDrivers`; `memjoin` `bridgeHost.End` | `TestBridgeReviewAndJudge`, `TestHostDrivers` |
| 11.0 | a top todo closed as done is judged once; not met, it is opened again and the model sent back | `memjoin` `judgeClosed` | `TestBridgeReviewAndJudge` |
| 11.1 | side requests to a host that said `side`; requests written meanwhile wait; a late answer is refused; a cut-off answer is none | `asker`, `Ask` | `TestSpec11SideRequest`, `TestSpec11NoSide` |

Not yet proved by a test of this package: slides under a `budget`
(`new_slides`; the rule itself is `transcript`'s and tested there), a line
longer than `MaxLine`, and the `unavailable` code (a machine that cannot
start is today a result the model sees, from `gnovm/tools`).
