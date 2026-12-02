# bridge.md — mem and frames for another harness, over standard input and output

What this file is: `gnosh bridge`, the protocol by which a harness that is not
gnosh (the host; pi first, `extensions/pi`) gives its model gnosh's machines,
mem and frames without carrying any of their code. The host starts `gnosh
bridge` as a child and speaks JSON lines with it: it runs gnosh's tools
through it, and before every request to its model it sends the conversation
and gets back what gnosh would send. The rules themselves stay gnosh's and are
not repeated here: the frame rule, the cut and the slide (`frames.md`), mem
and its receipts (`mem.md`), the machines and their tools (`machines.md`), the
close check (`close-check.md`). This file says only how a host reaches them.

Priority: P2.

---

## 1. What the bridge serves

- `tools` and `call`: gnosh's machine tools, run by gnosh's own code
  (`internal/gnovm/tools`, the machines in gnosh's GnoVM worker).
- `view`: what the model is sent, by `transcript.View`.
- `prompt`, `room`, `step`: what a gnosh session tells its model about mem,
  and the slide in place of a summary (§10).
- `end`, and side requests: gnosh's close checks and turn-end checks, with
  the host's model answering what they ask a model (§11).

The host keeps its own conversation, permissions and model.

## 2. Starting it

    gnosh bridge [--cwd <folder>]

- The project is the folder's, as for `gnosh mem`: the repository root that
  holds the folder, or the folder. Its mem and machines are shared with every
  gnosh session on it (`peers.md`).
- Requests are read on standard input and replies written on standard output;
  nothing else goes to standard output. Lines for a person go to standard
  error, one each.
- It needs no model, provider or config, and works in a folder that is not
  trusted.
- It ends when standard input ends, and its worker with it. A host stops it by
  closing standard input.

## 3. Framing

- One request a line on standard input, one reply a line on standard output:
  a JSON object in UTF-8 ended by `\n`. A request line may be up to 64 MiB; a
  longer one is answered with `bad_request` and the bridge ends.
- Requests are answered one at a time, in the order they came. A host may
  write the next before the last is answered. Empty lines are skipped.
- Every request has `op`, and may have `id`, a JSON string or number the
  reply carries back. Every reply has `ok`.
- Field names are lower case with underscores. An unknown field is ignored; a
  field left out of a reply means its zero value.

## 4. `hello`

The first request must be `hello`; any other first request (or a first line
that is not JSON) is answered with `protocol` and the bridge ends.

    → {"op":"hello","id":1,"protocol":1,"client":"pi-gnosh 0.1.0","side":true}
    ← {"ok":true,"id":1,"protocol":1,"build":"<build id>","version":"gnosh <build id> <time>","project":"/abs/project","ops":["hello","tools","call","view","prompt","room","step","end"]}

- `protocol` is the version of this file the host speaks. This file is
  version **1**. Any other is answered with `protocol`, the versions the
  bridge speaks in `error.protocols`, and the bridge ends.
- `build` is `buildinfo.BuildID`, for the host's record; it is not compared.
- `ops` lists the requests this bridge answers (`side_answer` is not listed:
  it is never asked on its own).
- `client` is only for the bridge's lines on standard error.
- `side: true` says the host answers side requests (§11.1).

## 5. `tools`

    → {"op":"tools"}
    ← {"ok":true,"tools":[{"name":"gnovm_run","description":"…","input_schema":{…}}, …,{"name":"gnovm_drop",…,"confirm":true}]}

- gnosh's machine tools (`machines.md` §9), with the names, descriptions and
  input schemas a gnosh session gives its model. The host passes them on
  unchanged.
- The list and its order are the same for the life of one bridge.
- `confirm` is true for a tool some of whose calls a person must approve
  (§6.2).

## 6. `call`

    → {"op":"call","session":"S","call_id":"toolu_1","name":"gnovm_run","input":{"name":"mem","code":"mem.Todo(\"fix the port\").Push()"}}
    ← {"ok":true,"content":[{"type":"text","text":"added `fix-port` …"}],"frames":[{"kind":"push","id":"fix-port","purpose":"fix the port","session":"S"}]}

### 6.1 The fields

- `session` (needed): the host's id for its session. mem knows the caller by
  it, its scratch machine is named after it, and its stack is the one the
  call is made from. The same id is used in every other op.
- `call_id` (needed): the id of the model's tool call; frame entries name it
  (§7.2).
- `name` (needed): the tool. One not in `tools` is `unknown_tool`.
- `input`: the call's arguments, one JSON object; absent or `null` is `{}`.
- `content`: what the model is shown, gnosh's content blocks
  (`internal/core`: text and image). `is_error` marks a failure the model
  should see (a compile error, a refused pop, gas spent); the call ran, so
  the reply is `ok: true`.
- `frames`: the frames the call pushed and popped, in order, as mem kept them
  (`kind` `push` or `pop`, `id`, `purpose`, `result`, `thoughts`, `session`).
  Only this session's are returned. The host turns them into frame entries
  (§7.2).
- `notices`: lines for the person from gnosh's checks (§11).
- `max_depth`: see §10.8.

### 6.2 Calls a person must approve

A call that needs a person's approval (`core.Action.Confirm`; today
`gnovm_drop` with `action: delete`) is not run without `"confirmed":true`. It
is answered with the error `confirm`, with `error.summary`, the one line that
says what the call would do. The host asks its person and sends the call
again with `confirmed`, or tells its model it was refused. Every other call
is the host's to allow by its own rules before it sends it.

### 6.3 The stack a call is made from

mem needs the session's stack before each call (`MemStack`, `machines.md`).
The bridge keeps it per session: the stack of the entries of the session's
last `view` (`transcript.Stack`), with the frames of the calls it ran since
applied in order. A session with no view yet starts at the root.

A call may carry `entries`, the conversation through the calling reply (the
results of that reply's earlier calls included). The bridge then checks the
call as a session's (§11). A call without `entries` is checked against the
conversation the session last sent with `call`, `prompt` or `end`.

### 6.4 A host that never asks for the view

mem's receipts tell the model that a pop removes the frame's work from its
context. A host that does not send the model `view`'s messages must not give
it mem's push and pop. The bridge cannot tell, so this rule is the host's.

## 7. `view`

    → {"op":"view","session":"S","entries":[…],"budget":0}
    ← {"ok":true,"messages":[{"role":"user","content":[…]}, …],"sources":[["e0"],["e1"],…],"stack":[…],"tokens":1234,"over_budget":false,"new_slides":[]}

### 7.1 The request

- `entries`: the session's conversation as gnosh entries (`transcript.Entry`,
  the lines of a session file, `frames.md` §2), oldest first. Each needs a
  `uuid` unique in the list; `parentUuid` and `timestamp` are not needed.
  `sessionId` on a frame entry is the `session` of the call that made it
  (§7.2); elsewhere it may be left out.
- `budget`: the most tokens the view should hold, by gnosh's estimate; 0 is no
  limit, so the view never slides. `room` and `keep_rounds` are
  `ViewOptions.Room` and `KeepRounds`. `prompt` is the uuid of the prompt
  being answered, which a slide never cuts.
- The view is computed from the entries alone; the bridge keeps only the
  stack (§6.3).

### 7.2 Mapping a host's conversation to entries

| The host's | Entry |
| :- | :- |
| a prompt a person typed | `user`, `source: prompt`, its text |
| a model reply | `assistant`, its text, reasoning (`thinking`) and tool calls (`tool_use`, with the host's call ids), `stop` (`tool_use` when it made calls, else `end_turn`) |
| the results of one reply's calls | one `user` entry, `source: tool_results`, one `tool_result` block per call, in call order |
| the frames of a call (§6.1) | one `frame` entry each, right after the entry holding the call's result: `op` `push` with `frame` and `label` (the purpose), or `pop` with `frame`, `label` and `result`; `toolUseId` the `call_id`; `sessionId` the session |
| a summary standing in for what came before | `summary`, with `covers` the uuid of the last entry it stands in for |
| a note the host adds | `user`, `source: notice` |
| a slide the bridge handed out (§7.3, §10.2) | the entry as it was handed out |

### 7.3 The reply

- `messages`: what the model is sent, without the system prompt or tools.
- `sources[i]`: the uuids of the entries `messages[i]` came from; empty for a
  message the view made itself. A host that keeps its own message objects
  sends its own for those uuids, in the order given, so that what only it
  knows of them (signatures, metadata) is kept. A `tool_result` whose text
  goes on past the host's own result holds a note the view added (`frames.md`
  §4.4, §8.6); the host adds that text to the result it sends.
- `stack`: the frames the session stands in, bottom to top: `id`, `label`,
  `call_id` (the call that pushed it), `slid` (its start left the view).
- `tokens`, `over_budget`: `ViewInfo.Tokens` and `OverBudget`.
- `new_slides`: slide entries this view planned because it was over `budget`,
  already applied, each with a `uuid` and `sessionId`. The host keeps them and
  sends them in every later request, at the end of the entries as they stood
  then, so every later view cuts the same.

### 7.4 The prompt cache

The view keeps `frames.md` §12.2: after a pop the request shares its prefix
through the push's call with the requests before it, and a request with
nothing popped or slid since the last extends it. That holds only if the host
sends its own messages unchanged where the view kept them and puts nothing
that changes between requests in front of them.

## 8. Errors

    ← {"ok":false,"id":…,"error":{"code":"…","message":"…"}}

The bridge goes on with the next request, except where the table says it ends.

| `code` | When |
| :- | :- |
| `bad_request` | not a JSON object, no `op`, a field the op needs missing or wrong (`message` names it), entries without unique uuids, a `side_answer` no side request waits on; a line over 64 MiB, after which the bridge ends |
| `protocol` | the first request was not `hello`, or no common version (`error.protocols`); the bridge ends |
| `unknown_op` | an `op` this bridge does not answer |
| `unknown_tool` | a `call` of a tool not in `tools` |
| `confirm` | a call a person must approve, sent without `confirmed` (§6.2) |
| `unavailable` | reserved; not sent today (a machine that cannot start is an `is_error` result, and the next call tries again) |
| `internal` | anything else; `message` says what was being done |

## 9. What stays stable

- Within a protocol version: the ops, their fields and meaning, and the error
  codes. A new optional field or a new op (listed in `ops`) does not change
  the version; a change to the meaning of anything that exists does.
- The entries are gnosh's session file format, versioned on its own (`v`).
- Not stable: the wording of the tools, receipts and lines, and the shape of a
  view beyond what `frames.md` promises. A host must not parse them.

## 10. What a session tells its model, and the slide

These ops give the host's model what a gnosh session's model is told, and let
the host slide where it would summarize. Every option below is off unless
the host sends it; gnosh's own agent loop does not use the bridge.

### 10.1 `prompt`

    → {"op":"prompt","session":"S","first":true,"text":"fix the port","entries":[…]}
    ← {"ok":true,"system":"<memory>…</memory>","parts":["<mem>…</mem>","Use mem and Gno …","<system-reminder>You are in `x` …</system-reminder>"]}

Sent with every prompt a person types; it starts a turn (§11).

- `system`: the system prompt's part about mem (`prompt.Memory`, the lean
  text), the same bytes every time. The host puts it after its own system
  prompt, so the provider's cached prefix holds.
- `parts`, to go after the prompt, in order: with `first`, mem's digest
  (`<mem>`, when mem holds anything); the mem line; the frame line
  (`frames.md` §7) while the session stands in a frame (from `entries` when
  sent, else §6.3); the small-window todo line (§10.9).
- `text`: what the person typed; the turn-end checks read it, and `keep` takes
  it as the task (§10.6).
- `lean: true`: `parts` holds only the small-window todo line.
- `keep: true` and `point`: §10.6, §10.9.

### 10.2 `room`: the slide, instead of a summary

    → {"op":"room","session":"S","entries":[…],"need":12000,"prompt":"e40","edit_tools":["edit","write"]}
    ← {"ok":true,"new_slides":[{"type":"frame","op":"slide",…}],"freed":13100,"parts":["<system-reminder>The start of `x` left your context …</system-reminder>"],"notice":"slid `x`: …"}

- Asked where the host would summarize (`frames.md` §8.2), with `need`
  (needed, above 0) the tokens over the point plus a tenth of the window, by
  the host's count. The cut is `transcript.Slide`'s (`frames.md` §8).
  `prompt` and `keep_rounds` are as in `view`.
- `new_slides` are kept and sent back as in §7.3. `freed` is about how many
  tokens left the view.
- No slides (`freed` 0) means nothing could slide; then, and only then, the
  host makes room its own way (a summary).
- `parts` is the slide line (`frames.md` §8.6), for the host to add as a note
  before the model's next reply. It names the files the slid work changed,
  read from the calls of `edit_tools` (their `file_path`); the default is
  gnosh's `Edit`, `Write`, `MultiEdit`.
- `notice` is a line for the person.
- `covered` and `autokeep`: §10.4, §10.7.

### 10.3 `step`: between two rounds of a turn

    → {"op":"step","session":"S","entries":[…],"used":61000,"point":98000}
    ← {"ok":true,"parts":["This todo is large: …"]}

- Asked after each round's results are in, before the model's next reply.
  `used` is the host's token count of the request just answered, `point` the
  count at which it would summarize. Without `entries` the reply is empty.
- `parts`, notes for the host to add before the next reply:
  - the large-step line (`frames.md` §8.7), once per frame, when the context
    grew by more than half the room the top frame had when it was entered
    (measured from the `used` last sent before the push) and by more than a
    tenth of `point`;
  - the mem reminder, after ten replies with no call on mem;
  - the verify note, once each time the stack is empty again after a pop:
    the closed todos' work is out of context, so re-check the answer against
    the task and the files;
  - the lines of §10.4 and §10.6 to §10.9 that the host asked for.
- `lean: true` leaves out the large-step line and the mem reminder; every
  other line is still given.

### 10.4 `covered`: slide only what mem holds a record of

With `covered: true` on `room` and `step`:

- `room` makes a cut only when a call that kept something in mem (a thought,
  fact, rule, todo, result, reopened or dropped todo) came at or after the
  first entry the cut takes. What a call kept is read from its result in the
  entries: a call mem refused or that failed kept nothing. If any planned cut
  is not covered, nothing slides: `freed` 0, and `notice` says why.
- `room` does not slide a frame that has slid 6 times since it was pushed
  (the count is dropped when it is popped): `freed` 0, `notice` says why.
- `step` adds the slide-soon line once per todo, and again after each slide
  of it, when `used` is at least seven eighths of `point` and nothing was kept
  in mem since the todo was entered or last slid.
- `step` adds the stuck-frame line once, when the top frame has slid 5 times:
  pop it with what it has and go on in a new todo at the same level.

### 10.5 `lean`

`lean: true` on `prompt` and `step` leaves out the lines that steer the model
toward mem on work a host would keep in context anyway (§10.1, §10.3). It does
not change `room`, the slide line, or any line that comes only under context
pressure or after a pop.

### 10.6 `keep`: the task's requirements, after a pop

With `keep: true` on `prompt` (`text` is the task; each prompt with text
replaces it):

- The session's first push gets one more line in its result: a pop's result
  must carry, word for word, the task's requirements and constraints it
  touches, paths, numbers and identifiers, and what was not or could not be
  checked.
- From the task the bridge keeps the requirement lines word for word:
  bullets, numbered lines, and lines with a backtick, a digit, a path or a
  constraint word. Lines that ask for a check (make sure, check, verify,
  ensure, confirm, validate, satisfy) come first, marked still to confirm. A
  line of more than 200 characters that is not a bullet is left out unless it
  asks for a check or sets a hard limit. At most 14 lines and about 1600
  bytes, 300 a line.
- From each pop's `result` it keeps the sentences that say something was left
  unchecked (not verified, could not, unable to, assumed, …), the last six.
- `step` shows the list after the session's first pop, wherever it comes, and
  again each time the stack is empty after a later pop, joined to the verify
  note when that is due.

### 10.7 `nudge` and `autokeep`: fewer summaries

- `step` with `nudge: true` adds the todo line when the session stands in no
  todo, has never stood in one (§10.8), and `used` reaches 40% of `point`, and
  again at 75%. The line says a summary over the whole context is the only
  way left to make room, and asks for one shallow todo, popped with its
  result. Each level is said once, and both again after `used` fell below 25%
  of `point`.
- `room` with `covered: true` and `autokeep: true`, where a cut would take
  work mem has no record of, keeps a digest of it in mem instead of refusing,
  then slides. The digest is made with no model call from the entries the cut
  removes: what the model said, and each call with the head and last line of
  its result, at most about 6000 bytes (rounds from the middle left out
  first, and it says so). It is kept with `mem.Think` on the todo the entries
  stand in. `parts` gets a second note with what was kept (up to about 2800
  bytes); `notice` says a digest was kept. When mem refuses it (mem keeps no
  secrets), it is kept again with the value after a word naming a secret and
  the end of every run of 20 or more non-space characters cut short. If mem
  refuses that too, or the cut holds nothing to digest, or has no todo to put
  it on, nothing slides. A slide over several frames plans one cut per frame
  and keeps a digest for each in turn; when mem refuses a later one, nothing
  slides and `notice` says that the digest of the cuts before it stays in mem,
  since it cannot be taken back. The 6-slide limit of §10.4 still holds.

### 10.8 `max_depth`, and the todo line kept in bounds

- The todo line asks for one todo, kept shallow ("pop one before you open the
  next"), and the stuck-frame line says to go on at the same level, so that a
  model does not nest todos until nothing can be slid or summarized.
- The todo line (§10.7, §10.9) is said only to a session that has never
  pushed or popped a todo.
- `call` with `max_depth` above 0: a call whose input enters todos (`.Push(`,
  `Next(`) and holds no `Pop(` is not run when the session would then stand
  more than `max_depth` todos deep (by the stack of §6.3). The reply is
  `ok: true`, `is_error: true`, with a line giving the depth and the limit and
  saying to pop first.

### 10.9 The todo line at a small window

When `point` is at most 32768, one tool result can take the context past 40%
of it in one step, so the todo line comes up front:

- `prompt` with `point` (before its first request a host has no count, so it
  sends its model's window less its reserve), for a session that never stood
  in a todo and is in none: `parts` ends with the small-window todo line. It
  says the context is small and summarized at about `point` tokens, and asks
  for a todo now, spelled as a `gnovm_run` call with name `mem`. It is given
  under `lean` too.
- A host that sends no `point` with the prompt gets the same line at its
  first `step` with `nudge: true` and a small `point`.
- It is said once a session. The 40% and 75% lines still follow.

## 11. Checks: the call, the turn's end, and side requests

Each host session gets the join a gnosh session gets
(`internal/memjoin/bridgehost.go`), so the checks are gnosh's own code,
reading the conversation the host sends with `call` (§6.3), `prompt` and
`end`.

- `prompt` starts a turn: the turn-end checks count from it.
- A `call` to mem goes through the fresh guard (`frames.md` §9), the namer and
  the close check (`close-check.md`: the entered-and-closed check, the claim
  check, the review). A refused close is the call's `is_error` result, as in
  a session, and mem keeps nothing of the call.

### 11.0 `end`

    → {"op":"end","session":"S","entries":[…],"reply":{"role":"assistant","content":[{"type":"text","text":"Done."}]},"finished":true}
    ← {"ok":true,"action":"continue","send":"The check of `ship` found it not met: …","driver":"mem-goal","objection":"…","notices":["…"]}

- Asked as the host's turn would end: its model answered with no tool call.
  `finished` says the model ended the reply itself (not cut off at its
  length). A turn that was stopped or failed is not asked about.
- The drivers run in a session's order: a turn that would end in a refused
  close is sent back once; then every top-level todo closed as done in the
  turn, and not already approved by the review, is judged; one found not met
  is opened again in mem.
- `action` `continue`: the host sends `send` to its model as a hidden prompt
  and goes on; `driver` and `objection` say which check and why. `end`: the
  turn may end. Every tenth send-back in a row asks the model first whether it
  has a genuine reason to stop; a reply ending in `<!-- GNOSH_STOP -->` ends
  the turn, with its reason in `stopped` (`harness-agent-loop.md` LOOP-20).

### 11.1 Side requests

The close review, the goal judge and the namer ask a model. While it answers
a request, the bridge writes a line of its own and waits for the answer:

    ← {"side":{"id":1,"purpose":"goal-judge","system":"…","prompt":"…","max_tokens":300,"temperature":0,"timeout_ms":120000}}
    → {"op":"side_answer","side_id":1,"answer":"{\"ok\": false, …}","stop":"end_turn"}
    → {"op":"side_answer","side_id":1,"failed":"the provider failed"}

- Only a host whose `hello` said `side: true` is asked. For any other the
  checks have no model and do what a session with none does (a close is kept
  unchecked, the judge's check stands unchecked).
- The host asks its model with `system` as the system prompt and `prompt` as
  the one user message, at `temperature`, with at most `max_tokens`, and as
  little reasoning as it can. `stop` `max_tokens`, an empty answer, or
  `failed` is no answer.
- The bridge waits `timeout_ms` and 30 seconds more. Requests the host writes
  meanwhile are answered after the one that asked. An answer to a side request
  no longer waited on is dropped while another waits, and is `bad_request`
  otherwise.

## 12. What the host does on its own

Not part of the protocol, but what pi does and a second host should too:

- Ask `room` at its compaction point and summarize only when nothing slid.
- Send a reply of reasoning alone (no call, no text) back once, with a note
  that the run would have ended, rather than end the run.
- Write its own summary, when it must, with reasoning off, so it is not cut
  off at the output limit.
