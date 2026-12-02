# bridge.md — mem and frames for another harness, over standard input and output

What this file is: `gnosh bridge`, the way a harness that is not gnosh (pi
first) gives its model gnosh's machines, mem and frames without carrying
any of their code. The harness starts `gnosh bridge` as a child process and
speaks JSON lines with it: it asks for gnosh's tools and runs their calls
through it, and before every request to its model it hands over the
conversation and gets back what gnosh would send. The frame rule stays in
one place, `internal/transcript`, as `frames.md` gives it; the other
harness maps its messages to gnosh's entries and back, and nothing more.

Priority: P2 (after everything Jae relies on). The parts marked
**later** are not in the first version.

---

## 1. Why a bridge, and not a port or an MCP server

- **A port** of `frames.md` into another language is a second
  implementation of a rule that is still changing, with its wording to
  the model (`internal/prompt`) copied beside it. Every change to either
  would have to be made twice.
- **An MCP server** alone would give a host mem's calls and none of the
  cut. mem's own receipts tell the model that "everything from here until
  the pop is removed from your context"; on a host that never cuts, that
  is false, and the model is told so on every push. The bridge serves the
  tools and the view together, and §6.4 says what a host that never asks
  for the view is told.
- **The bridge** runs gnosh's own code for both: the tools are
  `internal/gnovm/tools`, the machines run in gnosh's GnoVM worker as in a
  session, and the view is `transcript.View`. The host keeps its own
  conversation, its own permissions and its own model.

## 2. Starting it

    gnosh bridge [--cwd <folder>]

- The project is the folder's project, as for `gnosh mem`: the repository
  root that holds the folder, or the folder. mem and the machines are the
  project's own, shared with every gnosh session on it (`peers.md`).
- It reads requests on standard input and writes replies on standard
  output, and nothing else goes to standard output. What it has to say for
  a person (a worker that died, a problem with the data folder) goes to
  standard error, one line each.
- It needs no model, no provider and no config: like every gnosh
  subcommand it works with the model server off (`app.Command`).
- It ends when standard input ends, or on SIGINT or SIGTERM, after the
  request it is running has answered. Ending it ends its worker.
- A folder that is not trusted may still use the bridge: it reads no
  settings of the project's own (SAFE-7).

## 3. Framing

- One request a line on standard input, one reply a line on standard
  output: a JSON object in UTF-8, ended by `\n`, with no newline inside
  it (JSON escapes them). A line may be up to 64 MiB.
- Requests are answered one at a time, in the order they came. A host may
  write the next request before the last reply came; it is read once the
  one before has answered.
- Every request has `op`, and may have `id`, any JSON string or number the
  host chooses; the reply carries the same `id` back. A reply always has
  `ok`.
- Field names are lower case with underscores. A field the bridge does not
  know is ignored, so a newer host works with an older bridge as far as
  their protocol versions agree (§4). A field the bridge leaves out of a
  reply means its zero value.

## 4. `hello`: the handshake

The first request must be `hello`. Any other first request is answered
with the error `protocol` and the bridge ends.

    → {"op":"hello","id":1,"protocol":1,"client":"pi-gnosh 0.1.0"}
    ← {"ok":true,"id":1,"protocol":1,"build":"<build id>","version":"<gnosh --version line>","project":"/abs/project","ops":["hello","tools","call","view"]}

- `protocol` is the version of this file the host speaks. The bridge
  answers with the version it will speak: the host's, if it can, and
  otherwise the error `protocol` with the versions it can speak in
  `error.protocols`, and then it ends. This file is version **1**.
- `build` is the build id the GnoVM worker's handshake compares
  (`buildinfo.BuildID`): two bridges with the same build id are the same
  program. A host may keep it to say which gnosh it ran against; it is not
  compared. The worker is the bridge's own child, so the host never meets
  the worker's handshake.
- `ops` lists the requests this bridge answers, so a host can tell which
  of the **later** ones it has.
- `client` is only for the bridge's messages on standard error.
- `side`, when true, says the host answers side requests (§11.1).

## 5. `tools`: what the model may call

    → {"op":"tools"}
    ← {"ok":true,"tools":[{"name":"gnovm_run","description":"…","input_schema":{…},"confirm":false}, …]}

- The tools are gnosh's own machine tools (`gnovm_run`, `gnovm_new`,
  `gnovm_list`, `gnovm_drop`), with the descriptions and input schemas a
  gnosh session gives its model, unchanged. The host gives them to its
  model under these names.
- The list and its order are the same for the life of one bridge. The
  host may ask again; it gets the same answer.
- `confirm` is true for a tool some of whose calls a person must approve
  first (§6.2).
- The wording of the tools, and of the lines a gnosh session puts on its
  prompt about mem (**later**: `prompt_lines`), is gnosh's; a host passes
  it on as it is.

## 6. `call`: run one tool call

    → {"op":"call","session":"S","call_id":"toolu_1","name":"gnovm_run","input":{"name":"mem","code":"mem.Todo(\"fix the port\").Push()"}}
    ← {"ok":true,"content":[{"type":"text","text":"added `fix-port` …"}],"is_error":false,"frames":[{"kind":"push","id":"fix-port","purpose":"fix the port","session":"S"}]}

### 6.1 The fields

- `session` is the host's id for its session: what mem knows the caller
  by, what its scratch machine is named after, and whose stack the call is
  made from. It must not be empty. The same id must be used in `view`.
- `call_id` is the id of the model's tool call. A frame entry the host
  writes names it (§7.2).
- `input` is the call's arguments, one JSON object, as the model gave
  them.
- `content` is what the model is to be shown: gnosh's content blocks
  (`internal/core`: text and image blocks). `is_error` marks a call that
  failed in a way the model should see and act on: a compile error, a
  refused pop, gas spent. Those are `ok: true`; the call ran.
- `frames` are the frames the call pushed and popped, in order, as mem
  kept them (`gnovm.MemFrame`: `kind` `push` or `pop`, `id`, `purpose`,
  `result`, `thoughts`, `session`). A host keeps them with the call's
  result and turns them into frame entries (§7.2). Only frames of this
  session count; a host leaves out any whose `session` is another's.

### 6.2 Calls a person must approve

A call whose description says a person must be asked first
(`core.Action.Confirm`; today `gnovm_drop` with `action: delete`) is not
run unless the request says `"confirmed":true`. Without it the reply is the
error `confirm`, with `error.summary`, the one line that says what the
call would do. The host asks its person and sends the call again with
`"confirmed":true`, or tells its model the call was refused. Every other
call is the host's to allow or refuse by its own rules before it sends it;
the machine tools touch nothing outside gnosh's own data (`app.ToolName`
Quiet).

### 6.3 The stack a call is made from

mem needs the session's stack before each call to `mem` (`MemStack`,
`machines.md`). The bridge keeps it for each session: it is the stack of
the entries of the session's last `view` (`transcript.Stack`), with the
frames of the calls the bridge ran for that session since then applied in
order. A session the bridge has seen no view of starts at the root.

A call may carry `entries`, the session's conversation through the calling
reply (§7.2, the results of the reply's earlier calls included). The bridge
then checks the call as a session's (§11): mem's refusal to pop a fresh
frame (`MemFresh`), the close check, the pop's receipt. A call without
`entries` is checked against the last conversation the session sent, and
its closes against nothing (they are kept unchecked).

### 6.4 A host that never asks for the view

The bridge cannot know whether a host cuts. A host that does not use
`view` must not give its model the push and pop calls of mem, since mem's
receipts would tell the model something untrue (§1). In version 1 the
bridge serves them to every host, and keeping this rule is the host's.

## 7. `view`: what the model is sent

    → {"op":"view","session":"S","entries":[…],"budget":0}
    ← {"ok":true,"messages":[{"role":"user","content":[…]}, …],"sources":[["e0"],["e1"],…],"stack":[…],"tokens":1234,"over_budget":false,"new_slides":[]}

### 7.1 The request

- `entries` is the session's conversation as gnosh's own entries
  (`transcript.Entry`, the lines of a session file, `frames.md` §2), in
  order, oldest first. Every entry has a `uuid` unique in the list; the
  entries need no `parentUuid` and no `timestamp`. `sessionId` on a frame
  entry is the `session` of the calls that made it, and on every other
  entry it may be left out.
- `budget` is the most tokens the view should hold, by gnosh's estimate;
  0 means no limit, so the view never slides. `room` and `keep_rounds`
  are `ViewOptions.Room` and `KeepRounds`. `prompt` is the uuid of the
  prompt being answered: a slide never cuts it.
- The view is computed from the entries alone. The bridge keeps nothing
  of them but the stack (§6.3).

### 7.2 Mapping a host's conversation to entries

The host owns the mapping; these are the rules gnosh's view relies on.

| The host's | Entry |
| :- | :- |
| a prompt a person typed | `user`, `source: prompt`, its text |
| a model reply | `assistant`, its text, reasoning (`thinking`) and tool calls (`tool_use`, with the host's call ids), `stop` (`tool_use` when it made calls, else `end_turn`) |
| the results of one reply's calls, together | one `user` entry, `source: tool_results`, one `tool_result` block per call, in the order the calls were made |
| the frames of a call (§6.1) | one `frame` entry each, right after the entry holding the call's result: `op` push with `frame` and `label` (the purpose), or pop with `frame`, `label` and `result`; `toolUseId` the `call_id`; `sessionId` the session |
| a summary that stands in for what came before | `summary`, with `covers` the uuid of the last entry it stands in for |
| a note the harness itself adds | `user`, `source: notice` |

A slide is an entry the bridge plans (§7.3); the host writes the ones it
is handed and sends them back in later views.

### 7.3 The reply

- `messages` is the conversation the model is to be sent, without the
  system prompt or the tools, which stay the host's.
- `sources[i]` is the list of uuids of the entries `messages[i]` came
  from (`ViewInfo.Sources`). A message the view made up itself has none.
  A host that keeps its own message objects maps back through it: it
  sends its own messages for those uuids, in the order given, so that
  what only it knows of them (a provider's signatures, its metadata)
  stays as it was. A `tool_result` block of the view whose text goes on
  past the host's own result holds a note the view added (`frames.md`
  §4.4 and §8.6); the host adds that text to the result it sends.
- `stack` is the frames the session stands in, bottom to top: `id`,
  `label`, `call_id` (the call that pushed it) and `slid` (its start has
  left the view to make room), from `transcript.Frame`.
- `tokens` and `over_budget` are `ViewInfo.Tokens` and `OverBudget`.
- `new_slides` are the slide entries this view planned because it was
  over `budget`; the view has them applied. The host must keep them
  with the conversation and send them in every later view, at the end of
  the entries as they stood, so that every later view cuts the same.

### 7.4 The prompt cache

The view keeps what `frames.md` §12.2 promises: after a pop, the request
shares its prefix with the requests before it through the push's call,
and a request that follows another with nothing popped or slid between
them extends it. A host keeps that promise only if it sends its own
messages unchanged where the view kept them, and puts nothing of its own
in front of them that changes between requests.

## 8. Errors

A request that could not be carried out is answered with

    ← {"ok":false,"id":…,"error":{"code":"…","message":"…"}}

and the bridge goes on with the next request, except where it says it ends.

| `code` | When |
| :- | :- |
| `bad_request` | the line is not a JSON object, or a field the op needs is missing or of the wrong kind; `message` names it |
| `protocol` | the first request was not `hello`, or no common version (`error.protocols`); the bridge ends |
| `unknown_op` | an `op` this bridge does not answer |
| `unknown_tool` | a `call` of a tool not in `tools` |
| `confirm` | a call a person must approve, sent without `confirmed` (§6.2) |
| `unavailable` | reserved: the bridge itself cannot serve calls. Machines that cannot be started are, as in a session, a result the model sees (`is_error`), and the next call tries again. |
| `internal` | anything else; `message` says what was being done |

A failure the model should see is not an error: it is `ok: true` with
`is_error: true` (§6.1).

## 9. What stays stable

- Within a protocol version: the ops, their fields and meaning, and the
  error codes. A new optional field or a new op (listed in `ops`) does not
  change the version; a change to the meaning of anything that exists does.
- The entries are gnosh's session file format, which is versioned on its
  own (`v`) and kept readable across gnosh versions (`transcript`).
- Not stable: the wording of the tools, the receipts and the notes (it is
  gnosh's to improve), and the shape of a view beyond what `frames.md`
  promises. A host must not parse them.

## 10. What a session tells its model, and the slide

Without these a host has mem's calls and the cut, and its model is told
nothing of either: it does not push, so nothing is ever popped, and the
host's own summary still governs length. A host that wants a gnosh
session's behaviour asks for them as gnosh's session would use them. They
are listed in `ops`; protocol 1 is unchanged.

### 10.1 `prompt`

    → {"op":"prompt","session":"S","first":true,"entries":[…]}
    ← {"ok":true,"system":"<memory>…</memory>","parts":["<mem>…</mem>","Use mem and Gno …","<system-reminder>You are in `x` …</system-reminder>"]}

- `system` is the system prompt's part about mem (`prompt.Memory`, the
  lean text), the same bytes every time: the host puts it after its own
  system prompt, so the prefix a provider caches stays the same.
- `parts` go after a prompt a person typed, in order: with `first`, the
  digest of mem (`<mem>`, when mem holds anything); the mem line; and the
  frame line while the session stands in a frame (its stack from
  `entries` when given, else as the bridge keeps it, §6.3).

### 10.2 `room`: the slide, instead of a summary

    → {"op":"room","session":"S","entries":[…],"need":12000,"prompt":"e40","edit_tools":["edit","write"]}
    ← {"ok":true,"new_slides":[{"type":"frame","op":"slide",…}],"freed":13100,"parts":["<system-reminder>The start of `x` left your context …</system-reminder>"],"notice":"slid `x`: …"}

- The host asks at the point where it would summarize (frames.md §8.2),
  with `need` = what is over the point plus a tenth of the window, by its
  own count. The bridge plans the cut with `transcript.Slide`, as a
  session's `MakeRoom` does.
- `new_slides` are slide entries with a `uuid` and `sessionId` of their
  own: the host keeps them with the conversation and sends them, at the
  end of the entries as they stood, in every later `view`, `room` and
  `step`. `freed` is about how many tokens left the view.
- `freed` 0 and no slides means nothing could slide: the session stands in
  no frame, or too little is left. Then, and only then, the host makes
  room its own way (a summary); "compaction remains only with no frame to
  cut".
- `parts` is the slide's line, for the host to add as a note of its own
  before the model's next reply (frames.md §8.6). `edit_tools` names the
  host's file-editing tools, whose `file_path` arguments the line names;
  they default to gnosh's own.

### 10.3 `step`: between two rounds of a turn

    → {"op":"step","session":"S","entries":[…],"used":61000,"point":98000}
    ← {"ok":true,"parts":["This todo is large: …"]}

- The host asks after each round's results are in, before the model's
  next reply. `used` is its token count of the request just answered and
  `point` the count at which it would summarize.
- `parts` are notes for the host to add before the next reply, each once
  as a session gives it: the large-step line (frames.md §8.7), measured
  from `used` when the top frame was entered, and the mem reminder after
  ten replies with no call on mem.

### 10.4 Covered slides: only what mem holds a record of

A gnosh session slides "since mem holds the plan, the results and the
thoughts" (`frames.md` §8.1), and tells its model so. A model that kept
nothing in mem while it worked loses that work to a slide, with no summary.
A host may ask, with `covered: true` on `room` and
`step`, that the bridge slide only what mem covers:

- `room` makes the cut only when a call that kept something in mem (a
  thought, fact, rule, todo, result, a reopened or dropped todo) came at or
  after the first entry the cut would take. Kept is read from the call's
  result among the entries: a call mem refused (an error, as a refused
  close is) or that failed kept nothing. When one of the planned cuts is
  not covered, nothing slides: `freed` is 0, `notice` says why, and the
  host makes room its own way, by a summary.
- `step` adds the slide-soon line once per todo, and again after each slide
  of it, when `used` is past seven eighths of `point` and nothing has been
  kept in mem since the todo was entered or last slid: the oldest rounds
  are about to leave with no summary, so keep what later work needs as a
  thought, or pop.
- `room` stops sliding a frame that keeps sliding without being popped. After
  it has slid a frame `maxFrameSlides` times, `room` makes no cut of it:
  `freed` is 0 and `notice` says why, so the host compacts instead and a run
  can never slide worse than it would compact. `step` warns the model once, as
  the frame nears that limit, to split it into smaller todos or pop it.
- `step` points the model to verify after it closes its todos. When the stack
  is empty again after a pop, `step` tells it once that its closed todos' work
  is out of context and to re-check the result against the task and the files
  before relying on a closed todo's summary in the final answer. These two
  lines are correctness guards: they are given under `lean` too.

`maxFrameSlides` is 6: above what a frame that is going to be popped needs,
and far below a frame that slides on and never pops. It is a guard, not a fit.

Without `covered`, both answer as a gnosh session does.

### 10.5 Lean: only the lines that matter under context pressure

A host may ask, with `lean: true` on `prompt` and `step`, that the bridge give
only the lines that bear on making room, leaving out the nudges that bias the
model toward mem and early pops on work a host that is not gnosh would keep in
context:

- `prompt` with `lean` returns `system` (the memory text) and no `parts`: no
  mem line, no frame line, no mem digest.
- `step` with `lean` returns neither the large-step line nor the mem reminder.
  The slide-soon line (§10.4) is unaffected, since it fires only under real
  context pressure.

`room` is unaffected: a slide only ever happens at the point. Without `lean`,
both answer as a gnosh session does. `lean` is a host option; gnosh's own agent
loop does not use the bridge, so its behaviour is the same either way.

### 10.6 Kept facts: what a pop must not lock away

A pop leaves its result and nothing else, so a wrong or unchecked conclusion
in it is never looked at again: a check the model could not run can be called
done by the pops that follow, and the task's own line asking for that check is
gone with the frame. A host may ask, with `keep: true` and the
task as `text` on `prompt`, for the bridge to hold it:

- The session's first push gets one more line with its result: a pop's result
  must carry, word for word, the task's exact requirements and constraints it
  touches, file paths, numbers and identifiers, and anything not checked or
  that could not be checked. It stays in context, since it is a tool result of
  the push.
- The bridge keeps the task's requirement lines word for word: bullets and
  numbered lines, and lines with a path, a number, a backtick or a constraint
  word. Lines that ask for a check (make sure, check, verify, ensure, confirm,
  validate, satisfy) come first and are marked still to confirm. A long line of
  story is left out unless it asks for a check or sets a limit. The list is
  capped at 14 lines and about 1600 bytes, 300 per line.
- The bridge also reads each pop's `result` for what it says it left unchecked
  (not verified, could not, unable to, assumed) and adds up to six of those
  sentences, marked as left unchecked by a closed todo.
- `step` shows the list once the model has popped, when the stack is empty
  again, joined to the verify note of §10.4, and again after each later pop. It
  shows it after the session's first pop even when a frame is still open. It
  is a correctness guard: given under `lean` too. It costs the length of the
  list once per pop, not per step.

Without `keep`, `prompt`, `call` and `step` are as before. `keep` is a host
option; gnosh's own agent loop does not use the bridge.

### 10.7 Fewer summaries: the todo line and the automatic keep

A host that slides only what mem covers (§10.4) still summarizes where a slide
cannot go. Most such summaries come while the session stands in no todo (it
never pushed one, or its last was closed), so there is nothing to slide; the
rest come after `room` refused, for work mem had no record of or a todo that
had slid `maxFrameSlides` times, after which the todo's push is behind the
summary and nothing of it can slide. Two things are added for a host that
asks; neither changes what a slide is or what gnosh's own loop does.

- `step` with `nudge: true` adds the todo line when the session stands in no
  todo and `used` reaches 40% of `point`, and again at 75%. It tells the model
  that a summary written over all of its context is the only way left to make
  room, and to put the work in todos (`mem.Todo(…).Push()`, `mem.Next()`),
  keep what it finds, and pop each with its result: the work of a popped todo
  leaves the context with no summary. The line is said once per level, and
  again after `used` fell below 25% of `point` (a summary or a pop). It is
  pressure-gated, so it is given under `lean` too, and not inside a todo.
- `room` with `covered: true` and `autokeep: true` keeps a digest itself, in
  place of refusing, when a cut would take work mem has no record of. The
  digest is made with no model call from the entries the cut removes: what the
  model said and each call it made, with the head and last line of its result,
  at most about 6000 bytes (rounds from the middle are left out first, and it
  says so). It is written to mem as a thought, by the same call the model would
  make (`mem.Think`), on the todo the entries stand in, and the slide goes on.
  `parts` then carries a second note: what was kept, up to about 2800 bytes,
  and that it is the head of each result, not the whole. `notice` says a digest
  was kept. mem keeps no secrets: when it refuses the digest (a hash, a key, a
  long path read as one), it is written again with the value after a word that
  names a secret and the end of any run of 20 or more characters cut short, and
  says so. If mem refuses that too, or has no todo to put it on, nothing slides
  and the host summarizes as before. A slide over several frames plans one cut
  per frame and keeps a digest for each in turn; when mem refuses a later one,
  nothing slides and `notice` says that the digest of the cuts before it stays
  in mem, since it cannot be taken back. Work is never dropped that is kept
  nowhere.

The slide limit (§10.4) is unchanged and holds with `autokeep`: a todo that
has slid `maxFrameSlides` times is left to the host's summary. A todo is also
beyond slides once a summary has put its push behind it: gnosh's cut starts
from the push, so nothing more of it slides until it is popped.

The bridge needs `Options.KeepCall`, the call that keeps a thought, to keep
anything itself: `gnosh bridge` sets it; without it `autokeep` is ignored and
`room` answers as §10.4 says.

### 10.8 The todo line, kept in bounds: depth, once, and a reply of reasoning alone

A todo line that says to split the work can lead a model to enter todos inside
todos until the start of the deep path can be neither slid nor summarized and
the context overflows. A line can also be answered with reasoning alone (no
call, no text), which ends the host's run, or come late, after the model has
used and popped a todo, asking for another when the work is nearly done.

So:

- The todo line asks for one todo, kept shallow ("pop one before you open the
  next"); it no longer mentions splitting the work or `mem.Next()`. The
  stuck-frame line (§10.4) says to pop and go on in a new todo at the same
  level, not inside the one that is stuck.
- `step` says the todo line only to a session that never stood in a todo: not
  after any todo was pushed or popped. (After a pop the model knows todos;
  what it does at the root then is what it chose.) It is still said once per
  level and again after the context stood low.
- `call` takes `max_depth`. A call whose input enters todos (`.Push(`, `Next(`)
  and pops none is not run when the session would stand more than `max_depth`
  todos deep after it: the reply is `is_error` with a line that says the depth
  and the limit and to pop first. 0 or absent sets no limit. The depth is the
  stack the bridge keeps from the frames its calls made.
- A host re-asks once when the model's reply is reasoning alone (no call, no
  text, a normal stop): it sends a note that the run would have ended and asks
  the model to go on, and does not ask again until the model has answered with
  a call or text. This is the host's; the bridge is not involved.
- A host whose own summary can be written with no reasoning writes it so: with
  reasoning on, the summary can be cut off at the output limit and fail, which
  leaves the run with no room.

`max_depth` is a host option; gnosh's own agent loop does not use the bridge.

### 10.9 The todo line at a small window

At a small point a single tool result can carry the context from under 40% of
the point to past it, so the todo line of §10.7 comes after the work that
should have been in a todo, and nothing can slide. So, when `point` is at most
32768 tokens:

- `prompt` takes `point` too (the host's window less its reserve; before its
  first request a host has no count, so it sends its model's window less the
  reserve). With a small `point`, and a session that never stood in a todo,
  `parts` ends with the small-window todo line: the context is small, it is
  summarized at about `point` tokens, and the work goes in a todo now
  (`mem.Todo(…).Push()`, named as a `gnovm_run` call with name `mem`, since a
  small model may otherwise send it to its shell), kept shallow, with what is found kept as it goes and
  the todo popped with its result. It is said under `lean` too.
- A host that sends no `point` with the prompt gets the same line at its first
  `step` with `nudge: true` and a small `point`, whatever `used` is.
- The line is said once a session. The 40% and 75% lines of §10.7 still
  follow, as before. At a larger `point` nothing changes.

## 11. A session's checks: the call, the turn's end, and side requests

A gnosh session does not take its model's word that work is done
(`close-check.md`, `internal/memjoin/goal.go`). The bridge gives each host
session the same join a gnosh session gets (`memjoin/bridgehost.go`), so the
checks are gnosh's own code. They read the conversation the host sends with
`call` (§6.3), `prompt` and `end`.

- `prompt` with `text`, what the person typed, starts a turn: the turn-end
  checks count from it.
- A `call` to mem goes through the fresh guard, the namer and the close
  check (the entered-and-closed check, the claim check, and the review of
  the close by a model); a refused close is the call's error, as in a
  session, and mem keeps nothing of the call. A pop's result says what left
  the model's context (`frames.md` §5). `notices` are lines for the person.

### 11.0 `end`

    → {"op":"end","session":"S","entries":[…],"reply":{"role":"assistant","content":[{"type":"text","text":"Done."}]},"finished":true}
    ← {"ok":true,"action":"continue","send":"The check of `ship` found it not met: …","driver":"mem-goal","objection":"…","notices":["…"]}

- The host asks as its turn would end: its model answered with no tool call.
  `finished` says the model ended the reply itself (not cut off at its
  length). A turn that was stopped or failed is not asked about.
- The bridge asks gnosh's drivers in a session's order: a refused close that
  the turn would end in sends the model back once a turn; then every
  top-level todo closed as done in the turn, and not already approved by the
  review, is judged by a model; one found not met is opened again in mem.
- `action` `continue`: the host sends `send` to its model as a hidden
  prompt of its own and goes on. `end`: the turn may end. Every tenth
  send-back in a row of one driver asks the model first whether there is a
  genuine reason to stop; its reply ending in the marker `<!-- GNOSH_STOP -->`
  ends the turn (`stopped` holds its reason), as in a session
  (`harness-agent-loop.md` LOOP-20).

### 11.1 Side requests

The close review, the goal judge and the namer ask a model. The bridge has
none: while it answers a request it writes, as a line of its own,

    ← {"side":{"id":1,"purpose":"goal-judge","system":"…","prompt":"…","max_tokens":300,"temperature":0,"timeout_ms":120000}}

and waits for the host's answer before it goes on:

    → {"op":"side_answer","side_id":1,"answer":"{\"ok\": false, …}","stop":"end_turn"}
    → {"op":"side_answer","side_id":1,"failed":"the provider failed"}

- Only a host whose `hello` said `side: true` is asked; for any other the
  checks find no model, and do what a session with none does (a close is
  kept unchecked, the judge's check stands unchecked).
- The host asks its model with `system` as the system prompt and `prompt`
  as the one user message, at `temperature` with at most `max_tokens`, and
  no more thinking than the model needs (a session's side requests think
  as little as possible). `stop` `max_tokens` makes the answer none.
- Requests the host writes while a side request waits are answered after
  the request that asked it. An answer to a side request the bridge no
  longer waits on (its time ran out) is dropped while another side request
  waits, and refused with `bad_request` otherwise.
