// nodesweb: read-only page showing this user's Herdr nodes and terminals (calls the local `hc`).
package main

import (
	"encoding/json"
	"fmt"
	"html/template"
	"log"
	"net/http"
	"os"
	"os/exec"
	"regexp"
	"sort"
	"strings"
	"sync"
	"time"
)

type Machine struct {
	Name  string `json:"name"`
	State string `json:"state"`
}

type Terminal struct {
	Address string   `json:"address"`
	Agent   string   `json:"agent"`
	Cwd     string   `json:"cwd"`
	State   string   `json:"state"`
	Name    string   `json:"name"`
	Tail    []string `json:"-"` // last lines of output, from `hc read`
	Waiting bool     `json:"-"` // last output is a "needs input" prompt nobody answered
}

type Floor struct {
	Name        string // "" = terminals not named <floor>-<role>
	Terminals   []Terminal
	LastComment string // last PR comment the poller delivered to the manager (ND-008)
	Reply       *Reply // whether agent replies are on for this floor, asked of the node (ND-016)
	Repo        *Repo  // checkout of the floor's repo on its node (nil: not read yet)
}

// Repo is what `repo-info` prints on a node: the floor's checked-out repository, read-only.
type Repo struct {
	Name, Branch, Commit, Subject, When string
}

// Reply is what `reply-info` prints on a node: state on/off/unknown, the person the write token acts as (on), or a reason (unknown).
type Reply struct{ State, Person, Reason string }

var personRe = regexp.MustCompile(`^[A-Za-z0-9._-]{1,64}$`)

// parseReply reads `on<TAB>person`, `off` or `unknown<TAB>reason`; anything else is unknown, never a guess.
func parseReply(out string) Reply {
	bad := Reply{State: "unknown", Reason: "unexpected answer from the node"}
	f := strings.Split(strings.TrimRight(out, "\r\n"), "\t")
	switch {
	case len(f) == 1 && f[0] == "off":
		return Reply{State: "off"}
	case len(f) == 2 && f[0] == "on" && personRe.MatchString(f[1]):
		return Reply{State: "on", Person: f[1]}
	case len(f) == 2 && f[0] == "unknown" && f[1] != "":
		return Reply{State: "unknown", Reason: f[1]}
	}
	return bad
}

// replyEnv is the compose variable that switches replies for a floor.
func replyEnv(floor string) string { return "DEMO_REPLIES_" + strings.ToUpper(floor) }

// parseRepo reads one tab separated line: name, branch, short hash, subject, relative date.
func parseRepo(out string) (*Repo, error) {
	f := strings.Split(strings.TrimRight(out, "\r\n"), "\t")
	if len(f) != 5 {
		return nil, fmt.Errorf("repo-info: want 5 fields, got %q", out)
	}
	return &Repo{f[0], f[1], f[2], f[3], f[4]}, nil
}

// Facts are what a node publishes as labels on the floor's <floor>-manager terminal (ND-019): repo (repo-info line),
// reply (reply-info line), lastcomment. Absent labels mean an older node: the caller falls back to `hc exec --on`.
type Facts struct {
	Repo        *Repo
	Reply       *Reply
	LastComment string
	HaveComment bool // the node publishes labels at all (reply present), so an absent lastcomment means none
}

// parseFacts reads the labels of a terminal (`hc get` JSON). Never fails: whatever is missing or malformed stays nil.
func parseFacts(data []byte) Facts {
	var t struct {
		Labels map[string]string `json:"labels"`
	}
	var f Facts
	if json.Unmarshal(data, &t) != nil {
		return f
	}
	if v, ok := t.Labels["repo"]; ok {
		f.Repo, _ = parseRepo(v)
	}
	if v, ok := t.Labels["reply"]; ok {
		r := parseReply(v)
		f.Reply = &r
		f.HaveComment = true
		f.LastComment = strings.TrimSpace(t.Labels["lastcomment"])
	}
	return f
}

// floorOf: the floor is the part of the terminal name before the first "-" (alpha-manager -> alpha).
func floorOf(name string) string {
	if i := strings.Index(name, "-"); i > 0 {
		return name[:i]
	}
	return ""
}

// groupFloors groups terminals by floor, floors sorted by name, terminals by name.
func groupFloors(ts []Terminal) []Floor {
	by := map[string][]Terminal{}
	for _, t := range ts {
		f := floorOf(t.Name)
		by[f] = append(by[f], t)
	}
	var names []string
	for f := range by {
		names = append(names, f)
	}
	sort.Strings(names)
	out := make([]Floor, 0, len(names))
	for _, f := range names {
		g := by[f]
		sort.Slice(g, func(i, j int) bool { return g[i].Name < g[j].Name })
		out = append(out, Floor{Name: f, Terminals: g})
	}
	return out
}

// parseRead turns `hc read --json` output into the last n non-empty lines and whether the terminal waits for input
// (its last "NEEDS INPUT" line has no later "fake answer" line).
func parseRead(data []byte, n int) ([]string, bool, error) {
	var r struct {
		Text string `json:"text"`
	}
	if err := json.Unmarshal(data, &r); err != nil {
		return nil, false, fmt.Errorf("parse hc read: %w", err)
	}
	var lines []string
	for _, l := range strings.Split(r.Text, "\n") {
		if strings.TrimSpace(l) != "" {
			lines = append(lines, l)
		}
	}
	waiting := false
	for _, l := range lines {
		if strings.Contains(l, "NEEDS INPUT") {
			waiting = true
		} else if strings.Contains(l, "fake answer") {
			waiting = false
		}
	}
	if len(lines) > n {
		lines = lines[len(lines)-n:]
	}
	return lines, waiting, nil
}

type Node struct {
	Machine
	Terminals []Terminal
	Floors    []Floor
}

type listing struct {
	Machines  []Machine  `json:"machines"`
	Terminals []Terminal `json:"terminals"`
}

// parseLs turns `hc ls` JSON into nodes, each with its terminals. A terminal's address is "machine/tN";
// an address without a slash belongs to the local core and is shown under "local".
func parseLs(data []byte) ([]Node, error) {
	var l listing
	if err := json.Unmarshal(data, &l); err != nil {
		return nil, fmt.Errorf("parse hc ls: %w", err)
	}
	byName := map[string]*Node{}
	var order []string
	for _, m := range l.Machines {
		byName[m.Name] = &Node{Machine: m}
		order = append(order, m.Name)
	}
	for _, t := range l.Terminals {
		name := "local"
		if i := strings.Index(t.Address, "/"); i > 0 {
			name = t.Address[:i]
		}
		n, ok := byName[name]
		if !ok {
			n = &Node{Machine: Machine{Name: name, State: "local"}}
			byName[name] = n
			order = append(order, name)
		}
		n.Terminals = append(n.Terminals, t)
	}
	sort.Strings(order)
	out := make([]Node, 0, len(order))
	for _, name := range order {
		n := *byName[name]
		n.Floors = groupFloors(n.Terminals)
		out = append(out, n)
	}
	return out, nil
}

// findManager: address of the floor's manager terminal, where the node publishes its facts ("" if none).
func findManager(ts []Terminal, floor string) string {
	for _, t := range ts {
		if t.Name == floor+"-manager" {
			return t.Address
		}
	}
	return ""
}

const tailLines = 6

var termNameRe = regexp.MustCompile(`^[a-z0-9][a-z0-9-]{0,63}$`)
var ansiRe = regexp.MustCompile("\\x1b\\[[0-9;?]*[ -/]*[@-~]|\\x1b\\][^\\x07\\x1b]*(\\x07|\\x1b\\\\)")

// validTermName: only plain terminal names reach `hc` (no path, space or option characters).
func validTermName(n string) bool { return termNameRe.MatchString(n) }

// stripANSI drops colour and other escape sequences, leaving plain text.
func stripANSI(s string) string { return ansiRe.ReplaceAllString(s, "") }

// findTerminal returns the address of the terminal called name among the terminals this person's own `hc ls` lists
// (so a terminal on a node the person has no key for is simply not found).
func findTerminal(nodes []Node, name string) (string, bool) {
	if !validTermName(name) {
		return "", false
	}
	for _, n := range nodes {
		for _, t := range n.Terminals {
			if t.Name == name {
				return t.Address, true
			}
		}
	}
	return "", false
}

// screenText reads the terminal's whole screen (read-only `hc read`), plain text.
func screenText(name string) (string, bool) {
	out, err := exec.Command("hc", "ls").Output()
	if err != nil {
		return "", false
	}
	nodes, err := parseLs(out)
	if err != nil {
		return "", false
	}
	addr, ok := findTerminal(nodes, name)
	if !ok {
		return "", false
	}
	b, err := exec.Command("hc", "read", "--json", addr).Output()
	if err != nil {
		return "", false
	}
	var r struct {
		Text string `json:"text"`
	}
	if json.Unmarshal(b, &r) != nil {
		return "", false
	}
	return stripANSI(r.Text), true
}

var termPage = template.Must(template.New("t").Parse(`<!doctype html>
<html><head><meta charset="utf-8"><title>{{.Name}} - Herdr</title><style>body{font:15px sans-serif;margin:1.5em}
pre{background:#111;color:#ddd;padding:.6em;font-size:13px;min-height:30em;overflow:auto;white-space:pre-wrap}</style></head>
<body><p><a href="/">&larr; all terminals</a></p><h1>{{.Name}}</h1><pre id="s">{{.Text}}</pre>
<p><small>live: refreshes every 1 s; read-only (no input)</small></p>
<script>
async function tick(){if(String(window.getSelection()).trim())return;try{const r=await fetch('screen');if(r.ok)document.getElementById('s').textContent=await r.text()}catch(e){}}
setInterval(tick,1000)
</script></body></html>`))

// termHandler serves /t/<name> (page) and /t/<name>/screen (plain text); GET only; unknown or not allowed: 404.
func termHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		http.Error(w, "read-only", http.StatusMethodNotAllowed)
		return
	}
	rest := strings.TrimPrefix(r.URL.Path, "/t/")
	name, sub, _ := strings.Cut(rest, "/")
	text, ok := screenText(name)
	if !ok || (sub != "" && sub != "screen") {
		http.NotFound(w, r)
		return
	}
	if sub == "screen" {
		w.Header().Set("Content-Type", "text/plain; charset=utf-8")
		fmt.Fprint(w, text)
		return
	}
	if err := termPage.Execute(w, map[string]string{"Name": name, "Text": text}); err != nil {
		log.Print(err)
	}
}

var style = `body{font:15px sans-serif;margin:1.5em}.node,.floor{border:1px solid #ccc;margin:1em 0;padding:.5em 1em}
.floor{border-color:#99c;background:#f8f8ff}.term{display:inline-block;vertical-align:top;margin:.3em;width:30em}
pre{background:#111;color:#ddd;padding:.4em;margin:.2em 0;font-size:12px;height:8.5em;overflow:hidden;white-space:pre-wrap}
.replies{margin:.2em 0}.replies>b{text-transform:capitalize}.replies b.on{color:#060}.replies b.off{color:#a40}.replies b.unknown{color:#555}.replies details{margin:.2em 0 0 1em;font-size:13px}
@media(max-width:40em){body{margin:.7em}.term{width:100%;box-sizing:border-box;margin:.3em 0}.node,.floor{padding:.3em .6em}}
.connected,.working{color:#080}.down,.waiting{color:#b60;font-weight:bold}`

var shell = template.Must(template.New("s").Parse(`<!doctype html>
<html><head><meta charset="utf-8"><title>{{.User}} - Herdr</title><style>` + style + `</style></head>
<body><h1>Herdr: {{.User}}</h1><div id="c">{{.Body}}</div>
<p><small>live: refreshes every 2 s without reloading; read-only</small></p>
<script>
async function tick(){if(String(window.getSelection()).trim())return;try{const r=await fetch('fragment');if(r.ok)document.getElementById('c').innerHTML=await r.text()}catch(e){}}
setInterval(tick,2000)
</script></body></html>`))

var fragment = template.Must(template.Must(template.New("f").Funcs(template.FuncMap{"env": replyEnv}).Parse(`{{define "replies"}}{{$r := .Reply}}<div class="replies">Replies: {{if not $r}}<b class="unknown">unknown</b> <small>(not asked yet)</small>
{{else if eq $r.State "on"}}<b class="on">on</b> <small>replies are posted as <b>{{$r.Person}}</b>, each starting with [agent]</small>
<details class="how"><summary>How to Change</summary>Set <code>{{env .Name}}=off</code> in <code>.env</code> or the shell, then <code>docker compose up -d</code>.</details>
{{else if eq $r.State "off"}}<b class="off">off</b> <small>replies are off for floor {{.Name}} (this node has no write token): nothing was posted</small>
<details class="how" open><summary>How to Change</summary>Set <code>{{env .Name}}=on</code> in <code>.env</code> or the shell, then <code>docker compose up -d</code>.</details>
{{else}}<b class="unknown">unknown</b> <small>{{$r.Reason}}</small>{{end}}</div>{{end}}`)).Parse(`{{if .Err}}<p class="down">hc failed: {{.Err}}</p>{{end}}
{{range .Nodes}}<div class="node"><h2>{{.Name}} <small class="{{if eq .State "connected"}}connected{{else}}down{{end}}">{{.State}}</small></h2>
{{range .Floors}}<div class="floor">{{if .Name}}<h3>Floor {{.Name}}</h3>{{template "replies" .}}{{with .Repo}}<p class="repo">Repo <b>{{.Name}}</b> on <b>{{.Branch}}</b>: <code>{{.Commit}}</code> {{.Subject}} <small>({{.When}})</small></p>{{else}}<p class="repo"><small>no repo checked out yet</small></p>{{end}}{{if .LastComment}}<p class="repo">Last PR Comment Seen: <i>{{.LastComment}}</i></p>{{end}}{{else}}<h3>Other Terminals</h3>{{end}}
{{range .Terminals}}<div class="term"><b><a href="/t/{{.Name}}">{{.Name}}</a></b> <small>{{.Address}} {{.Agent}}</small>
<span class="{{if .Waiting}}waiting{{else}}working{{end}}">{{if .Waiting}}waiting{{else}}working{{end}}</span>
<pre>{{range .Tail}}{{.}}
{{end}}</pre></div>{{end}}</div>{{else}}<p>no terminals</p>{{end}}</div>{{else}}<p>no nodes</p>{{end}}
<p><small>updated {{.Now}}</small></p>`))

// fetch lists nodes with `hc ls`, then reads each terminal's output tail (`hc read`) in parallel.
func fetch() ([]Node, error) {
	out, err := exec.Command("hc", "ls").Output()
	if err != nil {
		return nil, err
	}
	nodes, err := parseLs(out)
	if err != nil {
		return nil, err
	}
	var wg sync.WaitGroup
	for i := range nodes {
		for j := range nodes[i].Terminals {
			wg.Add(1)
			go func(t *Terminal) {
				defer wg.Done()
				if b, err := exec.Command("hc", "read", "--json", t.Address).Output(); err == nil {
					if tail, w, err := parseRead(b, tailLines); err == nil {
						t.Tail, t.Waiting = tail, w
					}
				}
			}(&nodes[i].Terminals[j])
		}
	}
	wg.Wait()
	for i := range nodes {
		nodes[i].Floors = groupFloors(nodes[i].Terminals)
		for j := range nodes[i].Floors {
			f := &nodes[i].Floors[j]
			if f.Name == "" {
				continue
			}
			wg.Add(1)
			go func(node, mgr string, f *Floor) {
				defer wg.Done()
				var facts Facts
				if mgr != "" {
					if b, err := exec.Command("hc", "get", mgr).Output(); err == nil {
						facts = parseFacts(b)
					}
				}
				f.Repo = facts.Repo
				if f.Repo == nil { // older node, or not published yet: ask the node directly
					if b, err := exec.Command("hc", "exec", "--on", node, "repo-info", f.Name).Output(); err == nil {
						f.Repo, _ = parseRepo(string(b))
					}
				}
				f.Reply = facts.Reply
				if f.Reply == nil {
					rep := Reply{State: "unknown", Reason: "the node could not be asked"}
					if b, err := exec.Command("hc", "exec", "--on", node, "reply-info", f.Name).Output(); err == nil {
						rep = parseReply(string(b))
					}
					f.Reply = &rep
				}
				if facts.HaveComment {
					f.LastComment = facts.LastComment
				} else if b, err := exec.Command("hc", "exec", "--on", node, "last-comment").Output(); err == nil {
					f.LastComment = strings.TrimSpace(string(b))
				}
			}(nodes[i].Name, findManager(nodes[i].Terminals, f.Name), f)
		}
	}
	wg.Wait()
	return nodes, nil
}

func main() {
	user := os.Getenv("NAME")
	addr := ":8080"
	if len(os.Args) > 1 {
		addr = os.Args[1]
	}
	body := func() string {
		nodes, err := fetch()
		d := map[string]any{"Nodes": nodes, "Now": time.Now().Format("15:04:05")}
		if err != nil {
			d["Err"] = err.Error()
		}
		var sb strings.Builder
		if err := fragment.Execute(&sb, d); err != nil {
			log.Print(err)
		}
		return sb.String()
	}
	http.HandleFunc("/fragment", func(w http.ResponseWriter, r *http.Request) {
		b := body()
		fmt.Fprint(w, b)
	})
	http.HandleFunc("/t/", termHandler)
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		b := body()
		if err := shell.Execute(w, map[string]any{"User": user, "Body": template.HTML(b)}); err != nil {
			log.Print(err)
		}
	})
	log.Fatal(http.ListenAndServe(addr, nil))
}
