# Issue and pull request conventions

`factory/conventions.py` checks an issue or pull request against rules, with no model and no network for a draft.
Defaults per forge are in `factory/conventions/github.json`, `gitea.json` and `gitlab.json`. A floor overrides any field in
its own repository, in `.herdr/conventions.json` (merged field by field; an unreadable file is ignored).

Fields (all optional): `issue.required_sections`; `pr.required_sections`, `pr.closing_keyword_required` (a line with
`Closes #n`, `Fixes #n` or `Resolves #n`), `pr.title_pattern` (a regular expression; conventional commits by default);
`labels.required_one_of`, `labels.remove_when_closed`, `labels.remove_when_merged`; `templates` (paths in the working tree,
mapped to text).

Example, `.herdr/conventions.json`: a pull request needs a `Why` section and every issue needs a type label.

```json
{"pr": {"required_sections": ["Summary", "Why"]}, "labels": {"required_one_of": ["bug", "feature"]}}
```

```sh
python3 factory/conventions.py check <floor> --pr --title "feat: add x" --body-file draft.md   # before posting
python3 factory/conventions.py check <floor> --pr 12        # GitHub floors, read only
python3 factory/conventions.py sweep <floor>                # merged PRs whose issue is open; closed issues with a stale label
python3 factory/conventions.py sweep <floor> --commands     # one `community.py label <floor> <n> remove <label>` line per stale label
python3 factory/conventions.py templates <floor>            # writes templates into the working tree, never pushes
```

It lists and changes nothing: closing and relabelling stay with `community.py`. The online forms read through the floor's
GitHub App token (never printed); Gitea and GitLab floors use the offline form.

## Where it runs (FA-174)
- Dev, ux and manager role texts run `check --body-file` before opening a pull request or issue; the manager runs `check --pr <n>` before a merge and `sweep <floor>` after, and reports each finding as one line.
- The community manager runs `draft <floor>`: every outside open issue or pull request that breaks the rules gets one **draft** comment from a fixed text (`conv-<n>.md` in `state/<floor>/community/`), once; a sent draft is not written again. No model, and Send stays the human's.
- `sweep` also writes its lines to `state/<floor>/conventions-sweep.txt`; the Drafts screen shows `Convention Findings: n` and `herdr-app do factory.finding-count` puts `<floor>: <n>` on the clipboard.
- `sweep <floor> --commands` prints one `community.py label <floor> <n> remove <label>` line per closed issue that keeps a stale label; the community manager runs those lines (label sync, no other write).
