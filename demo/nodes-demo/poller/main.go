// poller: watches one Gitea repo for new issues, pull requests and comments and tells the floor's manager, qa or dev
// terminal (through `hc send`) with a number and a link only. Standard library only. See docs/tickets/ND-008.md and FA-115.
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net/http"
	"os"
	"os/exec"
	"sort"
	"strconv"
	"strings"
	"time"
)

// AgentMarker starts every comment the floor agent posts itself (gitea-comment); the poller never feeds those back.
const AgentMarker = "[agent]"

// AgentUserPrefix: Gitea users named agent-<floor> are the floor agents; their comments are never delivered.
const AgentUserPrefix = "agent-"

func IsAgentUser(login string) bool { return strings.HasPrefix(login, AgentUserPrefix) }

type Comment struct {
	ID   int64  `json:"id"`
	Body string `json:"body"`
	User struct {
		Login string `json:"login"`
	} `json:"user"`
	Num int64 `json:"-"` // the issue or pull request it is on
	PR  bool  `json:"-"`
}

// Source lists open issues and pull requests (numbers only) and the comments on one of them (Gitea: PR comments are
// issue comments, and issue and PR numbers share one counter).
type Source interface {
	OpenIssues() ([]int64, error)
	OpenPRs() ([]int64, error)
	Comments(num int64) ([]Comment, error)
}

// Sender delivers a message to the terminal of a role (manager, qa, dev).
type Sender func(role, text string) error

// State is what the poller has announced: the highest issue/PR number and the highest comment id. Both only grow.
type State struct{ Item, Comment int64 }

type item struct {
	n  int64
	pr bool
}

// Poller announces new issues, pull requests and comments. A message carries a number and a link, never text from
// Gitea: a stranger's words are data, and the role reads them itself with tea.
type Poller struct {
	Src     Source
	Send    Sender
	Link    func(pr bool, n int64) string
	Allowed map[string]bool
	St      State
	Save    func(State) error // persists the state after each handled item
	Seen    func(c Comment)   // called for each announced comment (last comment shown in the web view)
	MaxMsgs int               // cost guard: stop delivering after this many messages (0 = no limit)
	Sent    int
}

func (p *Poller) deliver(role, text string) error {
	if p.MaxMsgs > 0 && p.Sent >= p.MaxMsgs {
		return fmt.Errorf("cost guard: %d messages sent, not delivering %q (restart the node to reset)", p.Sent, text)
	}
	if err := p.Send(role, text); err != nil {
		return err
	}
	p.Sent++
	return nil
}

func (p *Poller) save() error {
	if p.Save != nil {
		return p.Save(p.St)
	}
	return nil
}

// Once does one poll. Items and comments are handled in order; if sending fails it stops there, leaving the state
// before the failed one, so the next poll retries it (never skipped, never delivered twice).
func (p *Poller) Once() error {
	issues, err := p.Src.OpenIssues()
	if err != nil {
		return err
	}
	prs, err := p.Src.OpenPRs()
	if err != nil {
		return err
	}
	var items []item
	for _, n := range issues {
		items = append(items, item{n, false})
	}
	for _, n := range prs {
		items = append(items, item{n, true})
	}
	var fresh []Comment
	for _, it := range items {
		cs, err := p.Src.Comments(it.n)
		if err != nil {
			return err
		}
		for _, c := range cs {
			if c.ID > p.St.Comment {
				c.Num, c.PR = it.n, it.pr
				fresh = append(fresh, c)
			}
		}
	}
	sort.Slice(items, func(i, j int) bool { return items[i].n < items[j].n })
	for _, it := range items {
		if it.n <= p.St.Item {
			continue
		}
		role, word := "manager", "ISSUE"
		if it.pr {
			role, word = "qa", "REVIEW PR"
		}
		if err := p.deliver(role, fmt.Sprintf("%s #%d %s", word, it.n, p.Link(it.pr, it.n))); err != nil {
			return err
		}
		p.St.Item = it.n
		if err := p.save(); err != nil {
			return err
		}
	}
	sort.Slice(fresh, func(i, j int) bool { return fresh[i].ID < fresh[j].ID })
	for _, c := range fresh {
		if p.Allowed[c.User.Login] && !IsAgentUser(c.User.Login) && !strings.HasPrefix(strings.TrimSpace(c.Body), AgentMarker) {
			role, word := "manager", "COMMENT ISSUE"
			if c.PR {
				role, word = "dev", "COMMENT PR"
			}
			if err := p.deliver(role, fmt.Sprintf("%s #%d %s", word, c.Num, p.Link(c.PR, c.Num))); err != nil {
				return err
			}
			if p.Seen != nil {
				p.Seen(c)
			}
		}
		p.St.Comment = c.ID
		if err := p.save(); err != nil {
			return err
		}
	}
	return nil
}

// Resolve picks the terminal role for a message: the role itself if it exists on the floor, else the manager.
func Resolve(role string, exists func(string) bool) string {
	if role != "manager" && !exists(role) {
		return "manager"
	}
	return role
}

// giteaSource reads with the node's read-only API token (ND-014); there is no password fallback.
type giteaSource struct{ base, repo, token string }

// readToken returns the trimmed content of a token file ("" if missing). The token is never logged.
func readToken(path string) string {
	b, err := os.ReadFile(path)
	if err != nil {
		return ""
	}
	return strings.TrimSpace(string(b))
}

func (g giteaSource) get(path string, v any) error {
	req, _ := http.NewRequest("GET", g.base+"/api/v1/repos/"+g.repo+path, nil)
	if g.token == "" {
		return fmt.Errorf("no read token (file missing or empty): not polling")
	}
	req.Header.Set("Authorization", "token "+g.token)
	c := http.Client{Timeout: 15 * time.Second}
	resp, err := c.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	b, _ := io.ReadAll(resp.Body)
	if resp.StatusCode != 200 {
		return fmt.Errorf("gitea %s: %d", path, resp.StatusCode)
	}
	return json.Unmarshal(b, v)
}

func (g giteaSource) numbers(path string) ([]int64, error) {
	var l []struct {
		Number int64 `json:"number"`
	}
	if err := g.get(path, &l); err != nil {
		return nil, err
	}
	var out []int64
	for _, p := range l {
		out = append(out, p.Number)
	}
	return out, nil
}

func (g giteaSource) OpenPRs() ([]int64, error) { return g.numbers("/pulls?state=open&limit=50") }

func (g giteaSource) OpenIssues() ([]int64, error) {
	return g.numbers("/issues?type=issues&state=open&limit=50")
}

func (g giteaSource) Comments(pr int64) ([]Comment, error) {
	var cs []Comment
	err := g.get("/issues/"+strconv.FormatInt(pr, 10)+"/comments", &cs)
	return cs, err
}

// loadState reads "<item> <comment>"; a missing file falls back to the old single comment cursor (ND-008).
func loadState(path, old string) State {
	var st State
	if b, err := os.ReadFile(path); err == nil {
		fmt.Sscan(string(b), &st.Item, &st.Comment)
		return st
	}
	if b, err := os.ReadFile(old); err == nil {
		fmt.Sscan(string(b), &st.Comment)
	}
	return st
}

func env(k, d string) string {
	if v := os.Getenv(k); v != "" {
		return v
	}
	return d
}

func hc(args ...string) ([]byte, error) {
	return exec.Command("runuser", append([]string{"-u", "herdr", "--", "env", "HOME=/home/herdr", "USER=herdr", "LOGNAME=herdr", "hc"}, args...)...).CombinedOutput()
}

func main() {
	floor := os.Getenv("FLOOR")
	repo := env("REPO", "factory/"+floor)
	base := env("GITEA_URL", "http://gitea:3000")
	state := env("STATE_DIR", "/home/herdr/.poller")
	os.MkdirAll(state, 0o755)
	name := strings.ReplaceAll(repo, "/", "_")
	stf := state + "/state-" + name
	allowed := map[string]bool{}
	for _, u := range strings.Fields(env("ALLOWED", "root")) {
		allowed[u] = true
	}
	every, _ := time.ParseDuration(env("INTERVAL", "30s"))
	max, _ := strconv.Atoi(env("MAX_MSGS", "20"))
	p := &Poller{
		Src:     giteaSource{base, repo, readToken(env("GITEA_TOKEN_FILE", "/etc/herdr-tokens/read"))},
		Allowed: allowed, St: loadState(stf, state+"/cursor-"+name), MaxMsgs: max,
		Link: func(pr bool, n int64) string {
			k := "issues"
			if pr {
				k = "pulls"
			}
			return fmt.Sprintf("%s/%s/%s/%d", base, repo, k, n)
		},
		Send: func(role, text string) error {
			r := Resolve(role, func(r string) bool { _, err := hc("get", floor+"-"+r); return err == nil })
			if out, err := hc("send", floor+"-"+r, text); err != nil {
				return fmt.Errorf("hc send: %v: %s", err, out)
			}
			return nil
		},
		Save: func(s State) error { return os.WriteFile(stf, []byte(fmt.Sprintf("%d %d", s.Item, s.Comment)), 0o644) },
		Seen: func(c Comment) {
			line := fmt.Sprintf("#%d, %s: %s", c.Num, c.User.Login, strings.Join(strings.Fields(c.Body), " "))
			if r := []rune(line); len(r) > 200 {
				line = string(r[:200]) + "..."
			}
			os.WriteFile(state+"/last-comment", []byte(line+"\n"), 0o644)
		},
	}
	log.Printf("polling %s every %s, floor %s, allowed %v, state %+v", repo, every, floor, allowed, p.St)
	for {
		if err := p.Once(); err != nil {
			log.Printf("poll: %v", err)
		}
		time.Sleep(every)
	}
}
