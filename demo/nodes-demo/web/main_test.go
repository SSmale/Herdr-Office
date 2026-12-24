package main

import (
	"html/template"
	"strings"
	"testing"
)

func TestParseLs(t *testing.T) {
	in := `{"hidden_finished":0,"machines":[{"name":"node2","state":"disconnected"},{"name":"node1","state":"connected"}],
"terminals":[{"address":"node1/t1","agent":"sh","cwd":"/home/herdr","state":"live","turn":0},{"address":"t3","agent":"x","cwd":"/","state":"live"}]}`
	n, err := parseLs([]byte(in))
	if err != nil {
		t.Fatal(err)
	}
	if len(n) != 3 || n[0].Name != "local" || n[1].Name != "node1" || n[2].Name != "node2" {
		t.Fatalf("nodes: %+v", n)
	}
	if len(n[1].Terminals) != 1 || n[1].Terminals[0].Address != "node1/t1" || n[1].State != "connected" {
		t.Fatalf("node1: %+v", n[1])
	}
	if n[2].State != "disconnected" || len(n[2].Terminals) != 0 {
		t.Fatalf("node2: %+v", n[2])
	}
}

func TestParseLsBad(t *testing.T) {
	if _, err := parseLs([]byte("nope")); err == nil {
		t.Fatal("want error")
	}
}

func TestFloorOf(t *testing.T) {
	for in, want := range map[string]string{"alpha-manager": "alpha", "beta-dev": "beta", "plain": "", "": ""} {
		if got := floorOf(in); got != want {
			t.Errorf("floorOf(%q) = %q, want %q", in, got, want)
		}
	}
}

func TestParseRead(t *testing.T) {
	tail, waiting, err := parseRead([]byte(`{"complete":true,"how":"screen","text":"a\n\nb\nc\nd\n[dev] NEEDS INPUT: approve? [y/n]\n\n"}`), 3)
	if err != nil {
		t.Fatal(err)
	}
	if !waiting || len(tail) != 3 || tail[0] != "c" {
		t.Fatalf("tail %q waiting %v", tail, waiting)
	}
	_, waiting, _ = parseRead([]byte(`{"text":"x\n[dev] NEEDS INPUT: ok?\n[dev] (fake answer: y)\ny"}`), 3)
	if waiting {
		t.Fatal("answered prompt must not be waiting")
	}
	if _, _, err := parseRead([]byte("nope"), 3); err == nil {
		t.Fatal("want error")
	}
}

func TestGroupFloors(t *testing.T) {
	ts := []Terminal{{Name: "beta-dev"}, {Name: "beta-manager"}, {Name: "alpha-qa"}, {Name: "odd"}}
	g := groupFloors(ts)
	if len(g) != 3 || g[0].Name != "" || g[1].Name != "alpha" || g[2].Name != "beta" || len(g[2].Terminals) != 2 {
		t.Fatalf("%+v", g)
	}
}

func TestParseRepo(t *testing.T) {
	r, err := parseRepo("beta\tmain\tabc1234\tadd file\t2 minutes ago\n")
	if err != nil || r.Name != "beta" || r.Branch != "main" || r.Commit != "abc1234" || r.Subject != "add file" || r.When != "2 minutes ago" {
		t.Fatalf("%+v %v", r, err)
	}
	if _, err := parseRepo("garbage"); err == nil {
		t.Fatal("want error")
	}
}

func TestValidTermName(t *testing.T) {
	for in, want := range map[string]bool{"alpha-manager": true, "a1": true, "": false, "../x": false, "a b": false, "a/b": false, "A": false, "-a": false, "a;rm": false} {
		if got := validTermName(in); got != want {
			t.Errorf("validTermName(%q) = %v, want %v", in, got, want)
		}
	}
}

func TestFindTerminal(t *testing.T) {
	nodes := []Node{{Machine: Machine{Name: "node1"}, Terminals: []Terminal{{Name: "alpha-manager", Address: "node1/t1"}}}}
	if a, ok := findTerminal(nodes, "alpha-manager"); !ok || a != "node1/t1" {
		t.Fatalf("%q %v", a, ok)
	}
	if _, ok := findTerminal(nodes, "gamma-manager"); ok {
		t.Fatal("not allowed terminal must not be found")
	}
	if _, ok := findTerminal(nodes, "../etc"); ok {
		t.Fatal("bad name must not be found")
	}
}

func TestStripANSI(t *testing.T) {
	if got := stripANSI("\x1b[31mred\x1b[0m ok\x1b]0;title\x07!"); got != "red ok!" {
		t.Fatalf("%q", got)
	}
}

func TestParseReply(t *testing.T) {
	for in, want := range map[string]Reply{
		"on\tperson1\n":       {State: "on", Person: "person1"},
		"off\n":               {State: "off"},
		"unknown\tno gitea\n": {State: "unknown", Reason: "no gitea"},
		"garbage":             {State: "unknown", Reason: "unexpected answer from the node"},
		"on\n":                {State: "unknown", Reason: "unexpected answer from the node"},
		"on\tbad name;rm\n":   {State: "unknown", Reason: "unexpected answer from the node"},
	} {
		if got := parseReply(in); got != want {
			t.Errorf("parseReply(%q) = %+v, want %+v", in, got, want)
		}
	}
}

func renderFloor(t *testing.T, r *Reply) string {
	t.Helper()
	var sb strings.Builder
	n := []Node{{Machine: Machine{Name: "node1", State: "connected"}, Floors: []Floor{{Name: "alpha", Reply: r}}}}
	if err := fragment.Execute(&sb, map[string]any{"Nodes": n, "Now": "now"}); err != nil {
		t.Fatal(err)
	}
	return sb.String()
}

func TestRenderReplies(t *testing.T) {
	on := renderFloor(t, &Reply{State: "on", Person: "person1"})
	for _, w := range []string{"Replies:", ">on<", "as <b>person1</b>", "[agent]", "<details class=\"how\">"} {
		if !strings.Contains(on, w) {
			t.Errorf("on: missing %q in %s", w, on)
		}
	}
	if strings.Contains(on, "<details class=\"how\" open>") {
		t.Error("on: how-to must be collapsed")
	}
	off := renderFloor(t, &Reply{State: "off"})
	for _, w := range []string{">off<", "replies are off for floor alpha (this node has no write token): nothing was posted", "DEMO_REPLIES_ALPHA=on", "<details class=\"how\" open>"} {
		if !strings.Contains(off, w) {
			t.Errorf("off: missing %q in %s", w, off)
		}
	}
	unk := renderFloor(t, &Reply{State: "unknown", Reason: "node did not answer"})
	if !strings.Contains(unk, ">unknown<") || !strings.Contains(unk, "node did not answer") {
		t.Errorf("unknown: %s", unk)
	}
	if strings.Contains(renderFloor(t, nil), "Replies:") != true {
		t.Error("nil reply must render as unknown")
	}
}

func TestParseFacts(t *testing.T) {
	f := parseFacts([]byte(`{"labels":{"floor":"alpha","repo":"alpha\tmain\tabc123\tadd x\t2 minutes ago","reply":"on\tperson1","lastcomment":"root: hi\n"}}`))
	if f.Repo == nil || f.Repo.Commit != "abc123" || f.Reply == nil || f.Reply.State != "on" || f.Reply.Person != "person1" || !f.HaveComment || f.LastComment != "root: hi" {
		t.Fatalf("facts: %+v", f)
	}
	// published but no comment yet: empty, no fallback needed
	f = parseFacts([]byte(`{"labels":{"repo":"a\tb\tc\td\te","reply":"off"}}`))
	if !f.HaveComment || f.LastComment != "" || f.Reply.State != "off" {
		t.Fatalf("no comment: %+v", f)
	}
	// older node: no labels -> everything nil, fallback
	f = parseFacts([]byte(`{"labels":{"floor":"alpha"}}`))
	if f.Repo != nil || f.Reply != nil || f.HaveComment {
		t.Fatalf("older node: %+v", f)
	}
	// garbage and a bad reply label are never guessed
	if f = parseFacts([]byte(`nope`)); f.Repo != nil || f.Reply != nil {
		t.Fatalf("garbage: %+v", f)
	}
	if f = parseFacts([]byte(`{"labels":{"repo":"x","reply":"on\tbad name"}}`)); f.Repo != nil || f.Reply.State != "unknown" {
		t.Fatalf("bad labels: %+v", f)
	}
}

func TestFindManager(t *testing.T) {
	ts := []Terminal{{Address: "n/t2", Name: "alpha-dev"}, {Address: "n/t1", Name: "alpha-manager"}}
	if findManager(ts, "alpha") != "n/t1" || findManager(ts, "beta") != "" {
		t.Fatal("findManager")
	}
}

// UX-144: a self-refreshing page must not redraw while text is selected.
func TestPagesSkipRefreshWhileSelecting(t *testing.T) {
	for name, tpl := range map[string]*template.Template{"termPage": termPage, "shell": shell} {
		var sb strings.Builder
		if err := tpl.Execute(&sb, map[string]string{}); err != nil {
			t.Fatal(name, err)
		}
		out := sb.String()
		if !strings.Contains(out, "getSelection()") {
			t.Errorf("%s: tick does not check the selection", name)
		}
		if strings.Contains(out, "user-select:none") {
			t.Errorf("%s: sets user-select:none", name)
		}
	}
}
