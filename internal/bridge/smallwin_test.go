package bridge

import (
	"strings"
	"testing"
)

const smallLine = "Your context is small"

func says(r Reply, s string) bool { return strings.Contains(strings.Join(r.Parts, "\n"), s) }

// §10.9: at a small point the todo line comes with the first prompt, lean
// or not, once a session; the step does not say it again.
func TestSmallWindowTodoLineWithThePrompt(t *testing.T) {
	root := `[{"type":"user","uuid":"u1","sessionId":"S","message":{"role":"user","content":[{"type":"text","text":"go"}]}}]`
	for _, lean := range []string{"true", "false"} {
		s := withTexts(t)
		reps, err := serve(t, s, hello,
			`{"op":"prompt","session":"S","first":true,"text":"go","point":13107,"lean":`+lean+`}`,
			`{"op":"prompt","session":"S","text":"more","point":13107,"lean":`+lean+`}`,
			`{"op":"step","session":"S","used":3000,"point":13107,"nudge":true,"lean":`+lean+`,"entries":`+root+`}`,
		)
		if err != nil {
			t.Fatal(err)
		}
		if !says(reps[1], smallLine) || !strings.Contains(strings.Join(reps[1].Parts, ""), "13107 tokens") {
			t.Errorf("lean=%s: the first prompt at a small point must carry the todo line: %q", lean, reps[1].Parts)
		}
		if !says(reps[1], `gnovm_run tool with name "mem"`) {
			t.Errorf("lean=%s: the small-window line names the call that enters a todo: %q", lean, reps[1].Parts)
		}
		if says(reps[2], smallLine) || says(reps[3], smallLine) || says(reps[3], "working in no todo") {
			t.Errorf("lean=%s: the line is said once a session: %q / %q", lean, reps[2].Parts, reps[3].Parts)
		}
	}
}

// §10.9: a host that sends no point with the prompt gets the line at the
// first step, even below 40%; the 40% and 75% lines follow as before.
func TestSmallWindowTodoLineAtTheFirstStep(t *testing.T) {
	root := `[{"type":"user","uuid":"u1","sessionId":"S","message":{"role":"user","content":[{"type":"text","text":"go"}]}}]`
	step := func(used int) string {
		return `{"op":"step","session":"S","used":` + itoa(used) + `,"point":26214,"nudge":true,"lean":true,"entries":` + root + `}`
	}
	s := withTexts(t)
	reps, err := serve(t, s, hello, step(5000), step(6000), step(12000), step(21000))
	if err != nil {
		t.Fatal(err)
	}
	want := []string{smallLine, "", "about 45%", "about 80%"}
	for i, w := range want {
		r := reps[i+1]
		switch {
		case w == "" && len(r.Parts) > 0:
			t.Errorf("step %d: want nothing, got %q", i+1, r.Parts)
		case w != "" && !says(r, w):
			t.Errorf("step %d: want %q, got %q", i+1, w, r.Parts)
		}
	}
}

// §10.9: no early line at a large point, inside a todo, or without a point.
func TestSmallWindowTodoLineOnlyWhenSmall(t *testing.T) {
	root := `[{"type":"user","uuid":"u1","sessionId":"S","message":{"role":"user","content":[{"type":"text","text":"go"}]}}]`
	s := withTexts(t)
	reps, err := serve(t, s, hello,
		`{"op":"prompt","session":"S","first":true,"text":"go","point":98304,"lean":true}`,
		`{"op":"step","session":"S","used":20000,"point":98304,"nudge":true,"lean":true,"entries":`+root+`}`,
		`{"op":"prompt","session":"T","first":true,"text":"go","lean":true}`,
		`{"op":"prompt","session":"S2","first":true,"text":"go","point":13107,"lean":true,"entries":`+strings.ReplaceAll(standing(true), `"S"`, `"S2"`)+`}`,
		`{"op":"step","session":"S3","used":2000,"point":13107,"lean":true,"entries":`+strings.ReplaceAll(root, `"S"`, `"S3"`)+`}`,
	)
	if err != nil {
		t.Fatal(err)
	}
	for i := 1; i < len(reps); i++ {
		if says(reps[i], smallLine) {
			t.Errorf("reply %d: no small-window line expected: %q", i, reps[i].Parts)
		}
	}
}
