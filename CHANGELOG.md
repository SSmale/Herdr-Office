# Changelog

## 0.178.1 (2027-01-01)

### Other
- Merge pull request #689 from SSmale/ba/fa-227-demo-sh
- Merge branch 'main' into ba/fa-227-demo-sh
- add FA-227, demo.sh ignores COMPOSE_PROJECT_NAME

## 0.178.0 (2027-01-01)

### Features
- FA-196 the real node floors get their own stack, nodes-floors, apart from the demo

### Fixes
- FA-196 hand-run demo scripts and a test copy's move cannot reach the real floors
- FA-196 demo test scripts and a test copy of the floors leave the real floors alone
- FA-196 a half-done move counts as not moved, and compose never sees the token
- FA-196 starting the real floors' stack waits for no demo web page

### Other
- Merge pull request #688 from SSmale/dev/fa-196
- Merge remote-tracking branch 'origin/main' into HEAD
- Merge branch 'qa/fa-203' into HEAD
- FA-203 QA result for criteria 1, 2, 3 and 5
- FA-196 QA retest result, and demo.sh reads only DEMO_PROJECT
- FA-196 QA result, test scripts reach the real floors
- FA-196 no push rule for a node dev
- Merge remote-tracking branch 'origin/main' into dev/fa-196
- FA-196 two stacks, and what was checked

## 0.177.22 (2027-01-01)

### Other
- Merge pull request #687 from SSmale/ba/fa-226-panel-load
- Merge branch 'main' into ba/fa-226-panel-load
- add FA-226, the panel check fails under load

## 0.177.21 (2027-01-01)

### Fixes
- FA-203 panel e2e tests wait on a report file, not the clipboard and fixed sleeps

### Other
- Merge pull request #686 from SSmale/dev/fa-203
- Merge branch 'main' into dev/fa-203
- FA-203 loaded runs: 1 of 10 passed, panel check fails under load
- FA-203 checks run, the loaded runs still open

## 0.177.20 (2027-01-01)

### Other
- Merge pull request #685 from SSmale/ba/fa-078-no-ec2
- Merge branch 'main' into ba/fa-078-no-ec2
- EC2 leaves the focus block; FA-078 is win1
- add FA-224, the focus block due Monday

## 0.177.19 (2027-01-01)

### Other
- Merge pull request #684 from SSmale/sync/2027-01-01
- publish factory/desk.py, factory/remote.py, factory/test_remote.py, factory/roles/building-manager.md

## 0.177.18 (2027-01-01)

### Other
- Merge pull request #683 from SSmale/ba/ticket-view
- UX-190 is one epic ticket view, option A chosen

## 0.177.17 (2027-01-01)

### Other
- Merge pull request #682 from SSmale/ba/fa-203-seen
- FA-203 seen again on 2027-01-01

## 0.177.16 (2027-01-01)

### Other
- Merge pull request #681 from SSmale/mgr/branch-cleanup
- the manager may delete merged branches

## 0.177.15 (2027-01-01)

### Other
- Merge pull request #680 from SSmale/mgr/docs-batch
- Merge branch 'ba/node-digest' into mgr/docs-batch
- FA-188 covers a node whose roles differ but reads in step
- Merge branch 'ba/node-digest' into mgr/docs-batch
- nodes send no health messages (FA-221); list FA-222
- Merge branch 'ba/node-health-noise' into ba/node-digest
- nodes send no health messages (FA-221); add FA-222, no GitLab warning on Gitea
- Merge branches 'ba/node-digest', 'ba/plans-approved' and 'res/ticket-view' into mgr/docs-batch
- options for one ticket view
- the human approved the Sunday plans; file UX-190 (idea)
- add FA-221, nodes send no digest of their own

## 0.177.14 (2027-01-01)

### Other
- Merge pull request #679 from SSmale/ba/node-replies-again
- Merge branch 'main' into ba/node-replies-again
- Merge remote-tracking branch 'origin/main' into HEAD
- FA-210 seen again on beta; FA-171 covers gt on the agents' PATH

## 0.177.13 (2027-01-01)

### Other
- Merge pull request #678 from SSmale/ba/node-chromium
- add FA-220, demo nodes can run a headless browser check

## 0.177.12 (2027-01-01)

### Other
- Merge pull request #677 from SSmale/ba/sunday-window
- 24 tickets ordered and planned for the Sunday window

## 0.177.11 (2027-01-01)

### Other
- Merge pull request #676 from SSmale/ba/bl-201-node-repo
- add FA-219, node floor repos come from config; note a missing tea login on FA-190

## 0.177.10 (2027-01-01)

### Other
- Merge pull request #675 from SSmale/ba/ux-187-seen-again
- Merge branch 'main' into ba/ux-187-seen-again
- UX-187 seen again on v0.177.8

## 0.177.9 (2027-01-01)

### Other
- Merge pull request #674 from SSmale/mgr/fa-218-ok
- FA-218 record the sign-off for the guard change

## 0.177.8 (2027-01-01)

### Fixes
- FA-195 ready names a missing ~/.local/bin/hc, and a sync removes what a killed run left staged
- FA-195 a failed sync changes nothing on a node, and a made floor list keeps public
- FA-195 a node gets every file a start needs, and ready names any that is missing or stale

### Other
- Merge pull request #673 from SSmale/dev/fa-195
- FA-195 record what QA checked and what is left to try

## 0.177.7 (2027-01-01)

### Fixes
- FA-187 a demo node cannot drive a user's desktop or read a private key

### Other
- Merge pull request #672 from SSmale/dev/fa-187-clean

## 0.177.6 (2027-01-01)

### Other
- Merge pull request #670 from SSmale/ba/guard-echo-env
- add FA-218, the guard refuses echo env

## 0.177.5 (2027-01-01)

### Other
- Merge pull request #669 from SSmale/ba/fa-197-status
- FA-197 is in review, idea files still ping

## 0.177.4 (2027-01-01)

### Other
- Merge pull request #668 from SSmale/sync/2027-01-01
- publish factory/on-stop.sh, factory/test_on_stop.py, docs/running-agents.md

## 0.177.3 (2027-01-01)

### Other
- Merge pull request #667 from SSmale/ba/stale-node-mirror
- file FA-217, the nodes demo web view has no login (idea)

## 0.177.2 (2027-01-01)

### Other
- Merge pull request #666 from SSmale/mgr/fa-216
- add FA-216, held floors and changed counts do not wake the building manager

## 0.177.1 (2027-01-01)

### Fixes
- building: land.py starts under the timer's isolated python

### Other
- Merge pull request #665 from SSmale/fix/bl-202-land-timer

## 0.177.0 (2027-01-01)

### Features
- building: docs-only merges only update the public checkout

### Other
- Merge pull request #664 from SSmale/feat/bl-202-docs-only-land

## 0.176.10 (2027-01-01)

### Other
- Merge pull request #663 from SSmale/mgr/plans-approved
- approve the FA-198, FA-201, FA-187, FA-195 and FA-196 plans
- approve the FA-203, FA-202 and UX-133 plans

## 0.176.9 (2027-01-01)

### Other
- Merge pull request #662 from SSmale/mgr/fa-215
- add FA-215, front desk questions ping the phone

## 0.176.8 (2027-01-01)

### Other
- Merge pull request #661 from SSmale/mgr/roadmap-ux-188
- list UX-188 on the roadmap

## 0.176.7 (2027-01-01)

### Other
- Merge pull request #660 from SSmale/mgr/ux-189
- FA-213 keeps UX-188's plan button on the plan question
- file UX-189, needs-you items in Your messages (idea)

## 0.176.6 (2027-01-01)

### Other
- Merge pull request #659 from SSmale/mgr/ux-188
- Merge branch 'ba/stale-node-mirror' into mgr/ux-188
- add FA-213 and FA-214, only real to-dos reach the human
- FA-197 and FA-199 plans approved, as answered on 2026-12-31
- UX-188 a button that opens a plan from a to-do

## 0.176.5 (2026-12-31)

### Other
- Merge pull request #658 from SSmale/mgr/fa-212
- FA-212 needs a lasting folder approval, scope approved by the human

## 0.176.4 (2026-12-31)

### Other
- Merge pull request #657 from SSmale/mgr/node-sync-tickets
- add FA-212 and extend FA-195 for stale files, from the node sync gaps

## 0.176.3 (2026-12-31)

### Fixes
- FA-144 a refused merge says why; numbered real-setup steps for Gitea accounts

### Other
- Merge pull request #656 from SSmale/mgr/fa-144-done
- Merge branches 'qa/fa-144' and 'ba/stale-node-mirror' into mgr/fa-144-done
- FA-144 criteria 4 and 5 pass, ticket done
- FA-195 also ships chat.py and the scripts the building runs on a node

## 0.176.2 (2026-12-31)

### Other
- Merge pull request #655 from SSmale/mgr/ux-187-scroll
- UX-187 scrolls the Gazette, from the human's report

## 0.176.1 (2026-12-31)

### Other
- Merge pull request #654 from SSmale/mgr/fa-144-qa-fa-179
- FA-144 back to doing, criteria 4 and 5 open
- Merge branch 'qa/fa-144' into mgr/fa-179
- Merge branch 'ba/stale-node-mirror' into mgr/fa-179
- FA-144 criteria 4 and 5 fail, 7 passes
- add the 2026-12-31 interrupted trace to FA-179

## 0.176.0 (2026-12-31)

### Features
- agent-git acts as <floor>-<role> from AGENT_ROLE, bot fallback with a notice (FA-144)
- agents act as their own Gitea account on the node: docs, plan and tests (FA-144)

### Fixes
- FA-144 the demo Gitea counts forks against the repo limit, so role accounts cannot fork
- FA-144 the token job writes the empty write token under its token folder
- FA-144 no role tokens with replies off; a refused account limit or team add fails the token job
- FA-144 role accounts cannot create repos or orgs; provisioned node agents act as their role account

### Other
- Merge pull request #653 from SSmale/dev/fa-144
- FA-144 in review; criterion 2 moves to FA-194
- FA-144 criterion 3 re-run passes
- Merge branch 'qa/fa-144' into dev/fa-144
- FA-144 re-run, criterion 1 passes, criterion 3 fails on forks
- FA-144 live check, criterion 3 fails
- Merge remote-tracking branch 'origin/main' into dev/fa-144
- FA-144 in review

## 0.175.36 (2026-12-31)

### Other
- Merge pull request #652 from SSmale/ba/ux-187
- Merge branch 'main' into ba/ux-187
- Merge remote-tracking branch 'origin/main' into HEAD
- add UX-187, the Gazette's columns overlap The Building

## 0.175.35 (2026-12-31)

### Other
- Merge pull request #651 from SSmale/ba/stale-node-mirror
- Merge branch 'main' into ba/stale-node-mirror
- Merge remote-tracking branch 'origin/main' into HEAD
- add FA-211, a stale node ticket copy is shown and not counted as ready

## 0.175.34 (2026-12-31)

### Fixes
- FA-145 setup-all.sh keeps the Claude token out of compose and child environments

### Other
- Merge pull request #650 from SSmale/dev/fa-145
- FA-145 checked on a test stack, the real-token run is left to try
- FA-145 demo setup-all.sh writes a supplied Claude token to each node; restart steps

## 0.175.33 (2026-12-31)

### Other
- Merge pull request #649 from SSmale/ba/refine-idle
- Merge remote-tracking branch 'origin/main' into HEAD
- add FA-210, a node reply counts in the building
- Merge branch 'main' into ba/refine-idle

## 0.175.32 (2026-12-31)

### Other
- Merge pull request #648 from SSmale/ba/refine-idle
- Merge branch 'main' into ba/refine-idle
- refile CLI version drift as FA-209, drop done tickets from the roadmap

## 0.175.31 (2026-12-31)

### Other
- Merge pull request #647 from SSmale/ba/refine-idle
- add FA-208, send a message that names a deploy command

## 0.175.30 (2026-12-31)

### Other
- Merge pull request #646 from SSmale/ba/refine-idle
- Merge branch 'main' into ba/refine-idle
- drop done FA-180 from the roadmap's Next

## 0.175.29 (2026-12-31)

### Other
- Merge pull request #645 from SSmale/sync/2026-12-31
- publish factory/guard.py, factory/test_rules.py, factory/roles/caretaker.md, docs/running-agents.md

## 0.175.28 (2026-12-31)

### Other
- Merge pull request #644 from SSmale/ba/refine-idle
- add FA-206, notice an agent stopped on a pop-up
- Merge branch 'main' into ba/refine-idle
- FA-203 leaves the clipboard alone
- list FA-205 on the roadmap

## 0.175.27 (2026-12-31)

### Other
- Merge pull request #643 from SSmale/docs/plans-fa-198-201
- Merge branches 'fix/fa-198-node-answers' and 'fix/fa-201-timer-steps' into docs/plans-fa-198-201
- plan for isolating the timer's steps (FA-201)
- plan for keeping a node floor's answered question closed (FA-198)

## 0.175.26 (2026-12-31)

### Other
- Merge pull request #642 from SSmale/docs/fa-205-roadmap
- list FA-205 on the roadmap

## 0.175.25 (2026-12-31)

### Other
- Merge pull request #641 from SSmale/manager/fa-180-done
- Merge branch 'main' into manager/fa-180-done
- FA-180 is done

## 0.175.24 (2026-12-31)

### Other
- Merge pull request #640 from SSmale/docs/fa-180-docs-pass
- Merge branch 'main' into docs/fa-180-docs-pass
- Merge branch 'main' into docs/fa-180-docs-pass
- rejoin a broken sentence in using.md (FA-180)
- files.md, using.md and safety.md checked against the code (FA-180)

## 0.175.23 (2026-12-31)

### Other
- Merge pull request #639 from SSmale/ba/refine-idle
- Merge branch 'main' into ba/refine-idle
- FA-205 follows the merge script's current rule
- add FA-205, one setting for the human merge approval
- add FA-204, a review send-back is not blocked

## 0.175.22 (2026-12-31)

### Other
- Merge pull request #638 from SSmale/ba/refine-idle
- Merge branch 'main' into ba/refine-idle
- add the floors.json read refusal ask to FA-149
- refine UX-116, UX-117 and UX-118 to ready

## 0.175.21 (2026-12-31)

### Other
- Merge pull request #637 from SSmale/ba/refine-idle
- refine UX-186, UX-171 and FA-142 to ready

## 0.175.20 (2026-12-31)

### Other
- Merge pull request #636 from SSmale/docs/land-ux-133-plan
- Merge branch 'feat/ux-133-art-mockup' into docs/land-ux-133-plan
- plan for the art demo mockup (UX-133)

## 0.175.19 (2026-12-31)

### Other
- Merge pull request #635 from SSmale/docs/land-plans
- Merge branches 'docs/fa-195-196-plans', 'docs/fa-203-plan' and 'dev/fa-202' into docs/land-plans
- plan for FA-203
- plans for FA-195 and FA-196
- plan for FA-202, compare node start flags

## 0.175.18 (2026-12-31)

### Other
- Merge pull request #634 from SSmale/ba/fa-195-sshkey
- FA-195 carries sshkey.py to the nodes

## 0.175.17 (2026-12-31)

### Other
- Merge pull request #633 from SSmale/ba/fa-203-flaky-e2e
- add FA-203, flaky panel e2e tests

## 0.175.16 (2026-12-31)

### Other
- Merge pull request #632 from SSmale/docs/fa201-fa202
- Merge branch 'main' into docs/fa201-fa202
- Merge branch 'ba/fa-202-start-floor' into docs/fa201-fa202
- Merge remote-tracking branch 'origin/main' into docs/fa201-fa202
- one roadmap line for FA-199
- Merge branch 'ba/fa-202-start-floor' into docs/fa201-fa202
- add FA-202, the sync check compares node start flags; split from FA-200
- add FA-201 (timer survives a bad file); FA-199 covers gt pr merge

## 0.175.15 (2026-12-31)

### Other
- Merge pull request #631 from SSmale/sync/2026-12-31
- Merge branch 'main' into sync/2026-12-31
- publish factory/guard.py, factory/test_rules.py, factory/roles/caretaker.md, docs/running-agents.md, factory/remote.py, factory/test_remote.py

## 0.175.14 (2026-12-31)

### Other
- Merge pull request #630 from SSmale/docs/plans-fa187-fa199
- plan for holding Gitea merges to the gh rules (FA-199)
- plan for FA-187, nodes get only public keys

## 0.175.13 (2026-12-31)

### Other
- Merge pull request #629 from SSmale/ba/fa-199-gitea-guard
- Merge branch 'main' into ba/fa-199-gitea-guard
- hold FA-199 at refine until the guard change is approved
- add FA-199 (guard Gitea merges) and FA-200 (node start flags)

## 0.175.12 (2026-12-31)

### Other
- Merge pull request #628 from SSmale/ba/fa-195-guard-config
- Merge branch 'main' into ba/fa-195-guard-config
- FA-195 covers the data a node's guard needs, found on three nodes

## 0.175.11 (2026-12-31)

### Other
- Merge pull request #627 from SSmale/feat/fa-197-stop-ping
- Merge branch 'main' into feat/fa-197-stop-ping
- plan for the stop-hook ping filter (FA-197)

## 0.175.10 (2026-12-31)

### Other
- Merge pull request #626 from SSmale/ba/fa-198-node-answers
- add FA-198, a node floor's answered question stays closed

## 0.175.9 (2026-12-31)

### Other
- Merge pull request #625 from SSmale/manager/ux-144-done
- UX-144 done, the human's mouse check passed

## 0.175.8 (2026-12-31)

### Other
- Merge pull request #624 from SSmale/manager/fa-186-handover
- fold the node floors hand steps into FA-186; add FA-197

## 0.175.7 (2026-12-31)

### Other
- Merge pull request #623 from SSmale/manager/fa-186-grid
- drop the stale later line for UX-167
- refine UX-167, the editable floor rules table, as FA-186's last step

## 0.175.6 (2026-12-31)

### Other
- Merge pull request #622 from SSmale/manager/fa-186-stacks
- Merge branch 'main' into manager/fa-186-stacks
- Merge branch 'ba/fa-186-stacks' into manager/fa-186-stacks
- FA-186 gains FA-195 (files a start needs) and FA-196 (real floors apart from the demo)

## 0.175.5 (2026-12-31)

### Fixes
- the remote floor's age lines up with the first line of its bar (UX-144)
- the demo bar keeps its height and a remote floor's ticking age is outside the selectable text (UX-144)

### Other
- Merge pull request #621 from SSmale/manager/ux-144
- UX-144 passed QA, mouse check left for the human
- Merge branch 'ux/ux-144-audit' into manager/ux-144

## 0.175.4 (2026-12-31)

### Other
- Merge pull request #620 from SSmale/manager/fa-186-decided
- record the FA-186 decisions: stack password step FA-193, enforcement later as FA-194

## 0.175.3 (2026-12-31)

### Other
- Merge pull request #619 from SSmale/manager/node-floors
- FA-186 epic and steps FA-187 to FA-192 from the node floors retro

## 0.175.2 (2026-12-31)

### Other
- Merge pull request #618 from SSmale/manager/docs-backlog
- Merge remote-tracking branch 'origin/main' into manager/docs-backlog
- list FA-183, FA-184 and FA-185

## 0.175.1 (2026-12-31)

### Other
- Merge pull request #617 from SSmale/manager/fa183-fa184-done
- Merge remote-tracking branch 'origin/main' into manager/fa183-fa184-done
- FA-183 and FA-184 done

## 0.175.0 (2026-12-30)

### Features
- keep node floors in step with the building's guard, hooks and budget (FA-184)

### Fixes
- copy no other floor's id in a node's budget (FA-184)
- compare every repeated start flag and keep a timed-out kill for recovery (FA-184)
- sync node containers only, restart through start-floor.sh, never weaker (FA-184)

### Other
- Merge pull request #616 from SSmale/dev/fa-184
- Merge branch 'main' into dev/fa-184
- Merge remote-tracking branch 'origin/main' into HEAD
- Merge remote-tracking branch 'origin/main' into dev/fa-184

## 0.174.3 (2026-12-30)

### Fixes
- node setup warns about a guard file it cannot write and goes on (FA-183)
- node setup updates only the guard on a running floor and goes past a dead web page (FA-183)

### Other
- Merge pull request #615 from SSmale/dev/fa-183
- Merge remote-tracking branch 'origin/main' into HEAD
- FA-183 ticket and plan

## 0.174.2 (2026-12-30)

### Other
- Merge pull request #614 from SSmale/ba/roadmap-drift
- drop FA-138 from Next; list FA-182 and UX-186 in options

## 0.174.1 (2026-12-30)

### Other
- Merge pull request #613 from SSmale/manager/docs-backlog
- UX-147 done
- Merge branches 'ux/ux-147-check', 'qa/ux-144-check', 'ba/ux-133-rescope' and 'dev/fa-182' into manager/docs-backlog
- UX-147 UX check says aligned; file UX-186 for the clipped roof tip
- UX-144 check fails on bar height, back to ready
- re-scope UX-133 to the art not yet in the building
- FA-182 to the backlog
- FA-182 ticket and plan

## 0.174.0 (2026-12-30)

### Features
- offline mode holds all agents and says when it is safe to disconnect (FA-181)

### Other
- Merge pull request #611 from SSmale/dev/fa-181
- FA-181 status
- merge main into FA-181
- name the offline ticket FA-181 in code and docs

## 0.173.8 (2026-12-30)

### Other
- Merge pull request #610 from SSmale/mgr/fa-181-ticket
- FA-181 offline mode ticket, first in Now
- FA-175 stays in review on the roadmap

## 0.173.7 (2026-12-30)

### Other
- Merge pull request #609 from SSmale/mgr/roadmap-tidy
- roadmap drops done UX-185; FA-179 listed in options as withdrawn

## 0.173.6 (2026-12-30)

### Other
- Merge pull request #608 from SSmale/ba/roadmap-now
- merge main into roadmap branch
- roadmap Done lines match ticket status
- roadmap accepts the cached-tokens block; fixes and safety is Now
- roadmap lists FA-180
- FA-180 docs pass ticket; FA-139 gates 1 and 4 decided
- roadmap shows UX-185 done
- FA-142 glab and wait for FA-140 and FA-141 recorded
- FA-142 is fake-tested plus a docs note, no container

## 0.173.5 (2026-12-29)

### Other
- Merge pull request #607 from SSmale/qa/ux-184-checked
- UX-184 checked, done

## 0.173.4 (2026-12-29)

### Other
- Merge pull request #606 from SSmale/sync/2026-12-29
- publish factory/roles/_floor-rules.md

## 0.173.3 (2026-12-29)

### Other
- Merge pull request #599 from SSmale/ba/roadmap-now
- Merge branch 'main' into ba/roadmap-now
- Merge branch 'ba/roadmap-now' into mgr/roadmap-push
- FA-179 withdrawn, status later
- FA-179 is ours to fix, the app included
- FA-179 reopened at priority 1, find the cause of the interrupted banner
- Merge remote-tracking branch 'origin/main' into ba/roadmap-now
- FA-175 has a plan file, no plan: none
- FA-175 built, in review; roadmap Now
- FA-175 built, in review; roadmap Now

## 0.173.2 (2026-12-29)

### Other
- Merge pull request #605 from SSmale/qa/fa-176-batch
- Merge branch 'main' into qa/fa-176-batch
- FA-176, FA-011, FA-178, FA-175 checked, done; FA-161 to human

## 0.173.1 (2026-12-29)

### Other
- Merge pull request #604 from SSmale/qa/ux-185-checked
- Merge branch 'main' into qa/ux-185-checked
- UX-185 checked, done

## 0.173.0 (2026-12-29)

### Features
- each cabinet shows if its agent runs, with Open terminal, Start and Stop (UX-185)

### Fixes
- Title Case for the cabinet's Open Terminal button (UX-185)

### Other
- Merge pull request #603 from SSmale/dev/ux-185

## 0.172.1 (2026-12-29)

### Other
- Merge pull request #602 from SSmale/ba/ticket-cabinet-link
- Merge branch 'main' into ba/ticket-cabinet-link
- UX-185 adds the running state and Stop
- UX-185 open a cabinet agent's terminal from the store room

## 0.172.0 (2026-12-29)

### Features
- the break room Settings label opens Settings at once (UX-184)

### Other
- Merge pull request #601 from SSmale/dev/ux-184
- Merge branch 'main' into dev/ux-184
- plan for UX-184

## 0.171.1 (2026-12-29)

### Other
- Merge pull request #600 from SSmale/ba/roadmap-fa175
- roadmap Now takes FA-175, built and in review

## 0.171.0 (2026-12-29)

### Features
- the timer parks a floor that reports idle twice on an unchanged board (FA-175)

### Other
- Merge pull request #598 from SSmale/dev/fa-175
- Merge branch 'main' into dev/fa-175

## 0.170.1 (2026-12-29)

### Other
- Merge pull request #597 from SSmale/ba/roadmap-now
- FA-176, FA-011, FA-178 plan none (built before the plan rule)
- FA-176, FA-011, FA-178 status review
- FA-176, FA-011, FA-178 back to review (qa moves them on)
- FA-173 done, FA-176/011/178 in check; roadmap Now is the cached-token increment
- UX-184 Settings label opens Settings at once, UX-134 on hold
- FA-179 on hold, the red banner is the app's own error
- FA-161 covers every test instance and goes first, FA-179 limits the reload banner
- FA-171 names gt and waits on the Gitea upgrade (BL-195 folded in)

## 0.170.0 (2026-12-29)

### Features
- sandbox opens in the background; focus-check proves the front app is unchanged (FA-161)

### Other
- Merge pull request #596 from SSmale/dev/fa-161
- Merge branch 'main' into dev/fa-161
- Merge branch 'main' into dev/fa-161
- focus-check in files.md and plan; FA-161 in review
- FA-161 sandbox work in progress

## 0.169.0 (2026-12-29)

### Features
- startup_weight.py reports what each role loads at start, heaviest first, on the Usage screen (FA-178)

### Other
- Merge pull request #595 from SSmale/dev/fa-178
- Merge branch 'main' into dev/fa-178

## 0.168.0 (2026-12-29)

### Features
- old state and inbox files move to a per-floor archive, never deleted (FA-011)

### Other
- Merge pull request #594 from SSmale/dev/fa-011
- Merge branch 'main' into dev/fa-011

## 0.167.0 (2026-12-29)

### Features
- per-agent token report (turns, context, cached, fresh) worst first in tokens.json and the Usage screen (FA-176)

### Other
- Merge pull request #593 from SSmale/dev/fa-176

## 0.166.1 (2026-12-29)

### Other
- Merge pull request #592 from SSmale/qa/fa-174
- merge main into qa/fa-174
- FA-174 status done
- FA-174 checked, done

## 0.166.0 (2026-12-29)

### Features
- sweep --commands prints label removals for the community manager (FA-174)
- roles run the conventions check; community manager drafts fixed-text findings; sweep count on the drafts screen (FA-174)

### Fixes
- Title Case for the convention findings line (FA-174)

### Other
- Merge pull request #591 from SSmale/ux/fa-174-audit
- Merge branch 'main' into ux/fa-174-audit

## 0.165.3 (2026-12-29)

### Other
- Merge pull request #590 from SSmale/qa/fa-173
- FA-173 checked, done

## 0.165.2 (2026-12-29)

### Other
- Merge pull request #589 from SSmale/sync/2026-12-29
- publish factory/guard.py, factory/test_nogh.py

## 0.165.1 (2026-12-29)

### Other
- Merge pull request #588 from SSmale/ba/roadmap-now
- roadmap Now is done (store room and break room), issues and pull requests become Now
- ticket index for FA-011
- age-off archive is FA-011 (30 days, priority 1), FA-177 removed
- tickets FA-176 to FA-178 cut cached tokens (per-agent report, age-off archive, startup diet)
- ticket FA-175 park an idle floor
- fold BL-191 into FA-173 and FA-174 (label sync lines, floor values location)

## 0.165.0 (2026-12-29)

### Features
- issue and pull request conventions per forge and floor, with a checker (FA-173)

### Other
- Merge pull request #587 from SSmale/dev/fa-173

## 0.164.0 (2026-12-29)

### Features
- demo commands for the break room and store room checks, small window preset (UX-154)

### Fixes
- UX-164 store room scroll-end command, scroll offsets reported; starred list scroll is not a bug

### Other
- Merge pull request #586 from SSmale/mgr/ux-154-land
- UX-154 UX-159 UX-164 done
- QA retest evidence, UX-154 UX-159 UX-164 done
- merge dev/ux-154-fix for QA retest
- store room body keeps its scroll handle
- QA evidence for UX-154, UX-159, UX-164 (dev/ux-154-fix)
- merge dev/ux-154-fix for QA
- QA evidence for UX-154, UX-164

## 0.163.6 (2026-12-29)

### Other
- Merge pull request #585 from SSmale/ba/triage-messages
- Merge branch 'main' into ba/triage-messages
- tickets FA-173 and FA-174 issue and pull request conventions checker

## 0.163.5 (2026-12-29)

### Other
- Merge pull request #584 from SSmale/ba/triage-messages
- Merge branch 'main' into ba/triage-messages
- FA-161 (sandbox no focus steal) is a v1.0.0 gate

## 0.163.4 (2026-12-29)

### Other
- Merge pull request #583 from SSmale/ba/triage-messages
- Merge branch 'main' into ba/triage-messages
- apply the human's FA-139 triage: FA-078, UX-157, UX-133, UX-134 to priority 2

## 0.163.3 (2026-12-29)

### Other
- Merge pull request #581 from SSmale/sync/2026-12-29
- guard: merge refusal wording matches guard.py
- publish factory/guard.py, factory/test_guard_holes.py
- Merge branch 'main' of github.com:SSmale/Herdr-Office
- publish factory/guard.py, factory/test_nogh.py

## 0.163.2 (2026-12-29)

### Other
- Merge pull request #582 from SSmale/ba/triage-messages
- Merge branch 'main' into ba/triage-messages
- EC2 is not a 1.0 gate, the Windows node is (FA-139, FA-078)

## 0.163.1 (2026-12-29)

### Other
- Merge pull request #580 from SSmale/ba/triage-messages
- Merge branch 'main' into ba/triage-messages
- FA-139 triage of open priority-1 tickets, GitLab and date decisions

## 0.163.0 (2026-12-29)

### Features
- the break room is a floor of furniture with labels and scrolling lists (UX-159, UX-164)

### Fixes
- break room labels in Title Case; plans for UX-159 and UX-164

### Other
- Merge pull request #579 from SSmale/qa/ux-159
- UX-159 checked by QA, UX-164 wheel scroll left to the human
- Merge ux/ux-159-audit
- plans for UX-159 and UX-164
- UX-159 and UX-164 in review

## 0.162.0 (2026-12-29)

### Features
- hover commands for the floor doors, plan for UX-154
- floor-wall doors get labels and a hover label; the header Break room button goes (UX-154)

### Fixes
- door labels in Title Case (UX-154)

### Other
- Merge pull request #578 from SSmale/feat/ux-154
- Merge ux/ux-154-audit; hover commands for the floor doors (UX-154)
- UX-154 door labels in using.md and a plan
- UX-154 in review

## 0.161.0 (2026-12-29)

### Features
- the store room is a basement floor with labelled cabinets and racks (UX-158)

### Fixes
- the store room floor scales to fill the room, no side-column deduction (UX-158)
- store room front-row cabinets clear the bin; New cabinet label green as in the mockup (UX-158)

### Other
- Merge pull request #577 from SSmale/mgr/ux-158-land
- UX-158 checked, done
- plan for UX-158 store room floor

## 0.160.4 (2026-12-28)

### Other
- Merge pull request #576 from SSmale/ba/triage-messages
- ticket FA-172 triage items as messages

## 0.160.3 (2026-12-28)

### Other
- Merge pull request #575 from SSmale/ba/pace-actual
- tickets UX-182 pace against actuals, UX-183 layout button flag

## 0.160.2 (2026-12-28)

### Other
- Merge pull request #574 from SSmale/ba/mockups-signed-off
- store room and break room mockups accepted, UX-154 158 159 164 ready

## 0.160.1 (2026-12-28)

### Fixes
- no panel reload without the 30 second banner except the Reload button (FA-162)

### Other
- Merge pull request #573 from SSmale/feat/fa-162
- FA-162 shots note
- FA-162 plan

## 0.160.0 (2026-12-28)

### Features
- forge comments wake a role only on an @-mention or in a review thread on its merge request (FA-141)

### Other
- Merge pull request #572 from SSmale/feat/fa-141
- FA-141 plan

## 0.159.10 (2026-12-28)

### Fixes
- a test run of the demo gets its own compose project and ports; the default stack is never recreated (FA-158)

### Other
- Merge pull request #571 from SSmale/fix/fa-158-demo-project
- FA-158 checked by QA, login criterion left to the human

## 0.159.9 (2026-12-28)

### Other
- Merge pull request #570 from SSmale/ba/gitea-cli
- FA-171 move to the current Gitea CLI

## 0.159.8 (2026-12-28)

### Other
- Merge pull request #569 from SSmale/ba/escalate-message
- FA-170 escalate makes a message

## 0.159.7 (2026-12-28)

### Other
- Merge pull request #568 from SSmale/qa/fa-115-done
- FA-115 live check passed, done

## 0.159.6 (2026-12-28)

### Other
- Merge pull request #567 from SSmale/ba/remote-control
- FA-169 remote control for all node agents

## 0.159.5 (2026-12-28)

### Other
- Merge pull request #566 from SSmale/ba/drift-ahead
- FA-167 and FA-168 drift from the private tree, Future ideas

## 0.159.4 (2026-12-28)

### Fixes
- remote: read a Gitea floor's issues from the REST API, not tea (the mirror was empty)

### Other
- Merge pull request #565 from SSmale/fix/gitea-issues-rest
- drop a home folder path from UX-174 and UX-176 evidence
- gitea: the Board reads issues from the REST API, not tea

## 0.159.3 (2026-12-28)

### Other
- Merge pull request #564 from SSmale/ba/status-lint
- Merge branch 'main' into ba/status-lint
- FA-166 ticket status check

## 0.159.2 (2026-12-28)

### Fixes
- each gate run gets its own panel test sandbox home (FA-154)

### Other
- Merge pull request #563 from SSmale/dev/fa-154

## 0.159.1 (2026-12-28)

### Fixes
- restart a dead demo poller, no GC limit (FA-157)
- drop last login literal (FA-157)
- no demo login literal in comments (FA-157)
- FA-157 plan, demo login from env not a literal
- demo setup seeds a pull request and README links it (FA-157)

### Other
- Merge pull request #561 from SSmale/dev/fa-157
- Merge branch 'main' into dev/fa-157
- poller entrypoint has no GOMEMLIMIT (FA-157)
- merge main into dev/fa-157
- FA-157 seed and test scripts

## 0.159.0 (2026-12-28)

### Features
- per-agent Gitea accounts <floor>-<role>, role rights, merge by mode, role-account approvals (FA-144)

### Other
- Merge pull request #531 from SSmale/dev/fa-140
- Merge branch 'main' into dev/fa-140

## 0.158.14 (2026-12-28)

### Other
- Merge pull request #562 from SSmale/ba/poller-gc
- FA-165 epic and doc line
- FA-165 demo poller crashes under qemu

## 0.158.13 (2026-12-27)

### Other
- Merge pull request #560 from SSmale/ba/epic-blocks
- FA-164 and UX-181 epic blocks

## 0.158.12 (2026-12-27)

### Other
- Merge pull request #559 from SSmale/ba/fa163-prio1
- merge main into ba/fa163-prio1
- FA-163 to priority 1

## 0.158.11 (2026-12-27)

### Other
- Merge pull request #558 from SSmale/ba/escalation-comment
- UX-180 comment on escalate

## 0.158.10 (2026-12-27)

### Other
- Merge pull request #557 from SSmale/ba/draft-close
- FA-163 draft close in the community manager

## 0.158.9 (2026-12-27)

### Other
- Merge pull request #556 from SSmale/ba/reload-banner
- FA-162 no panel reload without the banner

## 0.158.8 (2026-12-27)

### Other
- Merge pull request #555 from SSmale/ba/treasurer-list
- UX-179 treasurer budget list not truncated

## 0.158.7 (2026-12-27)

### Other
- Merge pull request #554 from SSmale/ba/boss-desk
- UX-178 manager desk position

## 0.158.6 (2026-12-27)

### Other
- Merge pull request #553 from SSmale/ba/needs-you-collapse
- UX-177 fold the Needs you section

## 0.158.5 (2026-12-27)

### Other
- Merge pull request #552 from SSmale/ba/sandbox-focus
- FA-161 design sandbox opens without taking focus

## 0.158.4 (2026-12-27)

### Other
- Merge pull request #551 from SSmale/ba/windows-guard
- Merge branch 'main' into ba/windows-guard
- FA-160 ready, human OK for guard and hooks on Windows

## 0.158.3 (2026-12-27)

### Other
- Merge pull request #550 from SSmale/ba/windows-guard
- FA-160 guard and hooks on a Windows node

## 0.158.2 (2026-12-27)

### Other
- Merge pull request #549 from SSmale/qa/fa-146
- UX-174 and UX-176 checked by QA

## 0.158.1 (2026-12-27)

### Other
- Merge pull request #548 from SSmale/mgr/drift-roadmap
- remove merge markers from roadmap
- Merge ba/toolcheck-auto
- FA-159 tool check runs by itself and fixes what it safely can
- Merge branch 'ba/demo-compose' into mgr/drift-roadmap
- roadmap drops done tickets, lists FA-157 and UX-176
- FA-158 demo nodes safe from compose runs

## 0.158.0 (2026-12-27)

### Features
- do commands for the reader's Back and Escalate (UX-176)
- the escalate dialog uses the to-do section's buttons (UX-176)

### Other
- Merge pull request #547 from SSmale/dev/ux-176
- Merge branch 'main' into dev/ux-176
- Merge branch 'ux/ux-176-audit' into dev/ux-176
- UX-176 plan
- using.md escalate button wording (UX-176)

## 0.157.4 (2026-12-27)

### Other
- Merge pull request #546 from SSmale/ux/ux-164-scroll
- Merge branch 'main' into ux/ux-164-scroll
- UX-164 break room scroll report and how to reproduce

## 0.157.3 (2026-12-27)

### Other
- Merge pull request #545 from SSmale/mgr/fa-157-notes
- FA-157 findings from the demo Gitea

## 0.157.2 (2026-12-27)

### Other
- Merge pull request #544 from SSmale/mgr/fa-demo-404
- FA-157 Gitea demo PR 404 and reply in Gitea

## 0.157.1 (2026-12-27)

### Other
- Merge pull request #543 from SSmale/mgr/ux-176
- UX-176 escalate dialog uses the to-do buttons

## 0.157.0 (2026-12-27)

### Features
- the tower's manager storey uses the manager's floor sprite, squashed 8% in width (UX-175)

### Other
- Merge pull request #542 from SSmale/dev/ux-175

## 0.156.1 (2026-12-27)

### Other
- Merge pull request #541 from SSmale/ba/sweep-sprite
- UX-175 manager storey sprite

## 0.156.0 (2026-12-27)

### Features
- message reader buttons: Back, quiet message actions, one solid Send Reply, End Message asks once (UX-174)

### Fixes
- reader is wider so the new button row fits on a waiting message (UX-174)

### Other
- Merge pull request #540 from SSmale/ux/ux-174-audit
- Merge branch 'main' into ux/ux-174-audit
- reader Back wording in using.md (UX-174)
- reader says Back and Send Reply (UX-174)

## 0.155.3 (2026-12-27)

### Other
- Merge pull request #539 from SSmale/ba/ux-174
- UX-174 message reader buttons ready, in Now

## 0.155.2 (2026-12-27)

### Other
- Merge pull request #538 from SSmale/qa/fa-146
- FA-146 checked by QA

## 0.155.1 (2026-12-27)

### Other
- Merge pull request #537 from SSmale/ba/question-id
- UX-172 question id, UX-173 more clickable paths

## 0.155.0 (2026-12-27)

### Features
- front-desk box can escalate or close a moot question; next lists each id once (FA-146)

### Other
- Merge pull request #536 from SSmale/dev/fa-146
- Merge branch 'main' into dev/fa-146
- FA-146 plan and status

## 0.154.2 (2026-12-27)

### Other
- Merge pull request #535 from SSmale/ba/no-attribution
- FA-156 no attribution lines

## 0.154.1 (2026-12-27)

### Other
- Merge pull request #533 from SSmale/ba/hook-on-floor-start
- FA-155 hook installed on floor start

## 0.154.0 (2026-12-27)

### Features
- pre-commit hook refuses conflict markers, installed by setup.sh (FA-148)

### Other
- Merge pull request #532 from SSmale/dev/fa-148

## 0.153.2 (2026-12-27)

### Other
- Merge pull request #530 from SSmale/qa/fa-140
- Merge branch 'main' into qa/fa-140
- FA-140 done
- FA-140 checked by QA

## 0.153.1 (2026-12-27)

### Other
- Merge pull request #529 from SSmale/ba/gate-sandbox
- FA-154 gate sandbox clash

## 0.153.0 (2026-12-27)

### Features
- Gitea floor loop end to end in the demo, approved-by rule, tea 0.9.2 findings (FA-140)

### Fixes
- panel PR check state asked by REST on the node, not tea api; remote.py ci command (FA-140)
- panel PR check state asked by REST on the node, not tea api; remote.py ci command (FA-140)

### Other
- Merge pull request #528 from SSmale/dev/fa-140
- FA-115 stays in check: the e2e script does not exercise the poller (FA-140)

## 0.152.6 (2026-12-27)

### Other
- Merge pull request #527 from SSmale/ba/fa140-141-ready
- FA-140 and FA-141 ready with assumptions

## 0.152.5 (2026-12-27)

### Other
- Merge pull request #526 from SSmale/mgr/role-permissions
- list role-permissions in files.md
- role permissions page, linked from the README safety row

## 0.152.4 (2026-12-27)

### Other
- Merge pull request #525 from SSmale/qa/fa-138
- Merge branch 'main' into qa/fa-138
- FA-138 checked, done

## 0.152.3 (2026-12-27)

### Other
- Merge pull request #524 from SSmale/dev/fa-138
- README shows the current screenshots only (FA-138)
- README is one page, detail moved to running-agents, README check (FA-138)

## 0.152.2 (2026-12-27)

### Fixes
- Settings page drew nothing (one paren short in settingsView); render check and scroll-settings command (UX-166)

### Other
- Merge pull request #523 from SSmale/dev/ux-166-fix
- Merge branch 'main' into dev/ux-166-fix

## 0.152.1 (2026-12-27)

### Other
- Merge pull request #522 from SSmale/ba/roadmap-drift
- roadmap drops done FA-027 and FA-137

## 0.152.0 (2026-12-27)

### Features
- Settings shows a read-only table of every floor's rules and tools (UX-166)

### Fixes
- floor rules table keeps its columns inside a narrow panel and lines up its header (UX-166)

### Other
- Merge pull request #521 from SSmale/mgr/ux-166

## 0.151.5 (2026-12-27)

### Other
- Merge pull request #520 from SSmale/qa/fa-136-027
- FA-136, FA-027 checked, done

## 0.151.4 (2026-12-26)

### Other
- Merge pull request #519 from SSmale/ba/script-repeats
- FA-149 to FA-153 script the repeats

## 0.151.3 (2026-12-26)

### Other
- Merge pull request #518 from SSmale/ba/conflict-marker-hook
- FA-148 conflict marker pre-commit hook

## 0.151.2 (2026-12-26)

### Other
- Merge pull request #516 from SSmale/ba/front-desk-escalate
- remove conflict markers from the roadmap
- merge main
- retrigger CI
- FA-146 front-desk box escalate

## 0.151.1 (2026-12-26)

### Other
- Merge pull request #517 from SSmale/ba/on-stop-triage
- FA-147 stop hook false triage

## 0.151.0 (2026-12-26)

### Features
- the UX role reads the human's UI foundation file when it exists (FA-136)

### Other
- Merge pull request #514 from SSmale/dev/fa-136
- Merge branch 'main' into dev/fa-136
- FA-136 plan
- FA-136 in review

## 0.150.11 (2026-12-26)

### Other
- Merge pull request #515 from SSmale/ba/fa143-answers
- FA-143 ready with the manager's answers

## 0.150.10 (2026-12-26)

### Other
- Merge pull request #513 from SSmale/ba/fa-143-baseline
- Merge branch 'main' into ba/fa-143-baseline
- roadmap line for FA-143
- FA-143 rewritten as a host baseline and provision

## 0.150.9 (2026-12-26)

### Other
- Merge pull request #512 from SSmale/ba/alpha-findings
- Merge branch 'main' into ba/alpha-findings
- alpha findings folded into FA-140 and FA-144

## 0.150.8 (2026-12-26)

### Other
- Merge pull request #511 from SSmale/ba/fa-144-gitea-accounts
- Merge branch 'main' into ba/fa-144-gitea-accounts
- FA-145 demo restart steps
- FA-144 ready, agreed by the human
- FA-144 account names are floor-role
- FA-144 per-agent Gitea accounts

## 0.150.7 (2026-12-26)

### Other
- Merge pull request #510 from SSmale/ba/fa-143-windows-node
- Merge branch 'main' into ba/fa-143-windows-node
- FA-143 agents on a Windows node

## 0.150.6 (2026-12-26)

### Other
- Merge pull request #509 from SSmale/ba/ux-171-door-sprites
- Merge branch 'main' into ba/ux-171-door-sprites
- UX-171 new door sprites

## 0.150.5 (2026-12-26)

### Other
- Merge pull request #508 from SSmale/ba/ux-170-open-in-forge
- Merge branch 'main' into ba/ux-170-open-in-forge
- UX-170 open a ticket in its forge

## 0.150.4 (2026-12-26)

### Other
- Merge pull request #507 from SSmale/ba/ux-169-todo-message
- Merge branch 'main' into ba/ux-169-todo-message
- UX-169 message box in the to-do dialog

## 0.150.3 (2026-12-26)

### Other
- Merge pull request #506 from SSmale/ba/ux-168-send-later
- Merge branch 'main' into ba/ux-168-send-later
- UX-168 send later icon button
- FA-140 to FA-142 Gitea and GitLab increment drafted
- roadmap records the forge comment and proof rules
- roadmap records the forge approval rule
- FA-138 README tidy and FA-139 v1.0.0 checklist

## 0.150.2 (2026-12-26)

### Other
- Merge pull request #505 from SSmale/qa/fa-137
- FA-137 checked, done

## 0.150.1 (2026-12-26)

### Fixes
- list every file path and link in a question, to-do and reading window (UX-165)

### Other
- Merge pull request #504 from SSmale/qa/ux-165
- Merge branch 'main' into qa/ux-165
- UX-165 checked, done

## 0.150.0 (2026-12-26)

### Features
- a read-only permissions report per floor and role (FA-137)

### Other
- Merge pull request #503 from SSmale/dev/fa-137

## 0.149.5 (2026-12-26)

### Other
- Merge pull request #502 from SSmale/ba/roadmap-now-done
- Merge branch 'main' into ba/roadmap-now-done
- roadmap and options list UX-165, UX-166, FA-136, UX-167

## 0.149.4 (2026-12-26)

### Other
- Merge pull request #501 from SSmale/mgr/ba-tickets-fa137
- Merge branch 'main' into mgr/ba-tickets-fa137
- FA-137 permissions report, ready

## 0.149.3 (2026-12-26)

### Other
- Merge pull request #500 from SSmale/ba/roadmap-now-done
- Merge branch 'main' into ba/roadmap-now-done
- UX-166 floor rules table, UX-167 editing it
- roadmap drops FA-054, FA-058, FA-062, which are done
- UX-165 every link in a question is clickable
- FA-136 the UX role reads the UI foundation

## 0.149.2 (2026-12-26)

### Other
- Merge pull request #499 from SSmale/ba/roadmap-now-done
- Merge branch 'main' into ba/roadmap-now-done
- set the held room tickets to refine
- hold UX-154, UX-158, UX-159, UX-164 until the room mockups are accepted
- UX-164 scrolling in the store room and break room

## 0.149.1 (2026-12-26)

### Other
- Merge pull request #498 from SSmale/ba/roadmap-now-done
- Merge branch 'main' into ba/roadmap-now-done
- UX-154, UX-158, UX-159 follow the human's floor-with-sprites clarification
- UX-154, UX-158, UX-159 fold in the UX audit and are ready
- reopen UX-154, UX-158, UX-159 as a priority 1 fix in Now
- roadmap Next holds the Gitea and GitLab increment's assumptions
- UX-118 assumptions for source, viewer and size cap
- UX-118 assumes a unified colored diff

## 0.149.0 (2026-12-26)

### Features
- floors keep moving when the human cannot answer (FA-027)

### Other
- Merge pull request #497 from SSmale/dev/fa-027

## 0.148.4 (2026-12-26)

### Fixes
- the guard refuses the desk script's subcommands only when the script is run (FA-135)

### Other
- Merge pull request #496 from SSmale/dev/fa-135
- Merge branch 'main' into dev/fa-135
- FA-135 plan
- FA-135 in review
- desk.py subcommands are refused only when the script is run (FA-135)

## 0.148.3 (2026-12-26)

### Other
- Merge pull request #495 from SSmale/ba/roadmap-now-done
- FA-135 is ready
- roadmap Now is fixes and safety (FA-027, FA-135)
- FA-135 narrow the guard's desk script GRANTS pattern
- roadmap moves UX-101 to Done; Now is empty
- UX-073 assumptions from the manager's answer

## 0.148.2 (2026-12-26)

### Other
- Merge pull request #494 from SSmale/qa/ux-101
- origin/main into qa/ux-101
- UX-101 checked, done
- UX-101 checked, done

## 0.148.1 (2026-12-26)

### Other
- Merge pull request #493 from SSmale/qa/fa-050
- FA-050 done, criteria ticked
- FA-050 checked, done

## 0.148.0 (2026-12-26)

### Features
- review a plan in the panel before the dev builds (FA-050)

### Other
- Merge pull request #492 from SSmale/dev/fa-050

## 0.147.0 (2026-12-25)

### Features
- setup and start check the tools and skills the roles expect (UX-101)

### Other
- Merge pull request #491 from SSmale/dev/ux-101

## 0.146.1 (2026-12-25)

### Other
- Merge pull request #490 from SSmale/ba/roadmap-now-done
- roadmap Now is UX-101
- roadmap moves FA-134, UX-154, UX-158, UX-159 to Done; Now is empty

## 0.146.0 (2026-12-25)

### Features
- ux: break room shows the agents resting (UX-159)

### Fixes
- ux: the resting list is one line per floor, not a comma wall (UX-159)

### Other
- Merge pull request #489 from SSmale/ux/ux-159-resting
- Merge branch 'main' into ux/ux-159-resting

## 0.145.0 (2026-12-25)

### Features
- ux: break room door on the floor wall, room built from furniture sprites (UX-154)

### Fixes
- FA-134 landing commit carries no Co-Authored-By line

### Other
- Merge pull request #488 from SSmale/dev/fa-134
- FA-134 done

## 0.144.2 (2026-12-25)

### Fixes
- factory.close also closes the agent terminal popup (overlay.close)

### Other
- Merge pull request #487 from SSmale/dev/ux-158-popup
- Merge branch 'main' into dev/ux-158-popup

## 0.144.1 (2026-12-25)

### Fixes
- UX-158 cabinets.py runs under python3 -I; factory.close repaints

### Other
- Merge pull request #486 from SSmale/dev/ux-158-fix

## 0.144.0 (2026-12-25)

### Features
- UX-158 the store room is a basement of filing cabinets (cabinets.py, panel screen, commands)

### Fixes
- UX-158 basement art, cabinet sprites, light buttons, plural, status cleared per screen
- UX-158 sample cabinets literal had real newlines

### Other
- Merge pull request #485 from SSmale/mgr/ux-158-done
- UX-158 checked, done

## 0.143.6 (2026-12-25)

### Other
- Merge pull request #484 from SSmale/ba/remote-gitea-workflow
- origin/main into ba/remote-gitea-workflow; FA-134 in Now
- roadmap lists FA-134
- FA-134 landing commit without Claude attribution
- FA-078 steps and EC2 cost estimate, assumptions recorded

## 0.143.5 (2026-12-25)

### Other
- Merge pull request #483 from SSmale/mgr/fa-134
- FA-134 landing commit without Claude attribution

## 0.143.4 (2026-12-25)

### Other
- Merge pull request #482 from SSmale/dev/fa-078-steps
- FA-078 steps and scripts for a second machine and an EC2 node (written, not run)

## 0.143.3 (2026-12-25)

### Other
- Merge pull request #473 from SSmale/mgr/drift-roadmap
- roadmap Now is done, Next moves up
- Merge branch 'main' into mgr/drift-roadmap
- roadmap drops UX-094, done
- roadmap drops UX-093 and FA-113, both done

## 0.143.2 (2026-12-25)

### Other
- Merge pull request #481 from SSmale/qa/ux-094
- FA-132 and FA-133 status done
- FA-132 and FA-133 checked, done

## 0.143.1 (2026-12-25)

### Other
- Merge pull request #480 from SSmale/fix/fa-132-own-statuses
- Merge branch 'main' into fix/fa-132-own-statuses
- FA-132 a floor's own ticket statuses win over the role text's list

## 0.143.0 (2026-12-25)

### Features
- FA-133 a local-merge floor's manager runs its one merge command without asking

### Other
- Merge pull request #479 from SSmale/feat/fa-133-local-merge
- Merge remote-tracking branch 'origin/main' into HEAD

## 0.142.4 (2026-12-25)

### Other
- Merge pull request #478 from SSmale/ba/remote-gitea-workflow
- Merge branch 'main' into ba/remote-gitea-workflow
- roadmap lists FA-132

## 0.142.3 (2026-12-25)

### Other
- Merge pull request #477 from SSmale/ba/remote-gitea-workflow
- Merge branch 'main' into ba/remote-gitea-workflow
- FA-133 ready and in Now

## 0.142.2 (2026-12-25)

### Other
- Merge pull request #475 from SSmale/qa/ux-094
- Merge branch 'main' into qa/ux-094
- merge main into qa/ux-094
- UX-094 checked, done
- UX-094 marks-restart command and e2e: marks do not return after a restart
- UX-094 marks-restart command and e2e: marks do not return after a restart

## 0.142.1 (2026-12-25)

### Other
- Merge pull request #476 from SSmale/ba/remote-gitea-workflow
- Merge branch 'main' into ba/remote-gitea-workflow
- UX-158, UX-159, UX-154 decided and ready; UX-153 superseded; roadmap
- FA-133 local-merge manager can run its merge command

## 0.142.0 (2026-12-25)

### Features
- UX-094 NEW and UPDATED marks on NEEDS YOU questions and to-dos, count on the header button; e2e test

### Fixes
- UX-094 allow seen.json in the remote-access check; document the marks
- FA-115 poller no longer dies under qemu on arm64 (GC off, restart loop)

### Other
- Merge pull request #471 from SSmale/feat/ux-094-new-marks
- Merge branch 'main' into feat/ux-094-new-marks

## 0.141.1 (2026-12-25)

### Other
- Merge pull request #472 from SSmale/ba/remote-gitea-workflow
- Merge branch 'main' into ba/remote-gitea-workflow
- FA-132 a floor's own ticket statuses win
- roadmap Future no longer lists UX-093 and UX-094
- roadmap Now is UX-093 and UX-094, each with an e2e test

## 0.141.0 (2026-12-25)

### Features
- UX-093 a click outside the answer dialog closes it, typed text kept; e2e test

### Other
- Merge pull request #470 from SSmale/feat/ux-093-click-off
- Merge branch 'main' into feat/ux-093-click-off
- UX-093 checked, done

## 0.140.3 (2026-12-25)

### Other
- Merge pull request #469 from SSmale/qa/check-113
- Merge branch 'main' into qa/check-113
- FA-119 pop-up accepted, upstream mute request drafted

## 0.140.2 (2026-12-25)

### Other
- Merge pull request #468 from SSmale/qa/check-113
- FA-113 checked live, FA-115 FA-119 retested

## 0.140.1 (2026-12-25)

### Other
- Merge pull request #467 from SSmale/ba/remote-gitea-workflow
- roadmap drops FA-131, done
- Merge branch 'main' into ba/remote-gitea-workflow
- UX-158 and UX-159 decided
- UX-158 answers 1-4 recorded
- UX-094 decided, ready
- UX-093 decided, ready
- UX-160 decided drop only, no paste

## 0.140.0 (2026-12-25)

### Features
- FA-056 Stop hook makes an agent continue once with a message unanswered or blocked with nothing asked

### Other
- Merge pull request #466 from SSmale/feat/fa-056-stop-check

## 0.139.3 (2026-12-25)

### Other
- Merge pull request #465 from SSmale/qa/close-fa-052
- FA-052 FA-053 FA-131 checked on main

## 0.139.2 (2026-12-25)

### Other
- Merge pull request #464 from SSmale/ba/remote-gitea-workflow
- Merge branch 'main' into ba/remote-gitea-workflow
- roadmap Next lists only unfinished tickets

## 0.139.1 (2026-12-25)

### Other
- Merge pull request #463 from SSmale/qa/close-fa-061
- Merge branch 'main' into qa/close-fa-061
- FA-061 checked on main

## 0.139.0 (2026-12-25)

### Features
- FA-061 report.py refuses a to-do or question already open on any floor; workers' asks go to their manager

### Other
- Merge pull request #462 from SSmale/feat/fa-061-no-duplicate-asks
- Merge branch 'main' into feat/fa-061-no-duplicate-asks

## 0.138.0 (2026-12-25)

### Features
- FA-053 the timer names what to start, or has the BA find work

### Other
- Merge pull request #461 from SSmale/feat/fa-053-timer-names-work
- Merge branch 'main' into feat/fa-053-timer-names-work

## 0.137.0 (2026-12-25)

### Features
- FA-052 a merge that needs the human is one permit question

### Other
- Merge pull request #460 from SSmale/feat/fa-052-one-click-merge
- Merge branch 'main' into feat/fa-052-one-click-merge

## 0.136.5 (2026-12-25)

### Other
- Merge pull request #459 from SSmale/ba/remote-gitea-workflow
- Merge branch 'main' into ba/remote-gitea-workflow
- roadmap Now is the flow fixes (FA-052, FA-053, FA-061); old Now block moves to Next

## 0.136.4 (2026-12-25)

### Other
- Merge pull request #458 from SSmale/mgr/fa-131-check
- Merge branch 'main' into mgr/fa-131-check
- FA-131 merged, now check

## 0.136.3 (2026-12-25)

### Other
- Merge pull request #457 from SSmale/qa/close-e
- check tickets FA-033 to FA-124 on main
- FA-125 and FA-129 checked
- FA-125..129 checked on the Windows node

## 0.136.2 (2026-12-25)

### Other
- Merge pull request #456 from SSmale/mgr/fa-129-roadmap
- FA-129 in review on the roadmap

## 0.136.1 (2026-12-25)

### Other
- Merge pull request #454 from SSmale/mgr/roadmap-ux033
- Merge branch 'main' into mgr/roadmap-ux033
- dev role never reads tokens
- roadmap lists UX-033 as done

## 0.136.0 (2026-12-25)

### Features
- FA-129 Windows node pull, live, git and History without sh

### Other
- Merge pull request #453 from SSmale/feat/fa-129-windows-git-gitea-history
- Merge branch 'main' into feat/fa-129-windows-git-gitea-history

## 0.135.0 (2026-12-25)

### Features
- FA-128 Windows node state and ready without sh, with the reason on the card

### Other
- Merge pull request #452 from SSmale/feat/fa-128-windows-state-ready
- Merge branch 'main' into feat/fa-128-windows-state-ready

## 0.134.14 (2026-12-25)

### Fixes
- FA-127 discover tolerates Windows line endings; test Windows paths in add

### Other
- Merge pull request #451 from SSmale/feat/fa-127-windows-discover
- FA-127 discover and add checked against the Windows node
- Merge branch 'main' into feat/fa-127-windows-discover

## 0.134.13 (2026-12-25)

### Other
- Merge pull request #450 from SSmale/docs/fa-126-windows-node-list
- Merge branch 'main' into docs/fa-126-windows-node-list
- FA-126 what does not work on a Windows node

## 0.134.12 (2026-12-25)

### Other
- Merge pull request #449 from SSmale/fix/fa-125-windows-hc-missing
- Merge branch 'main' into fix/fa-125-windows-hc-missing
- FA-125 why hc reports hc_missing on a Windows node (cmd.exe has no command -v)

## 0.134.11 (2026-12-25)

### Other
- Merge pull request #448 from SSmale/ba/remote-gitea-workflow
- Merge branch 'main' into ba/remote-gitea-workflow
- roadmap links FA-125 to FA-129, options lists FA-130

## 0.134.10 (2026-12-25)

### Other
- Merge pull request #447 from SSmale/mgr/qa-no-tokens
- Merge branch 'main' into mgr/qa-no-tokens
- qa role never reads tokens

## 0.134.9 (2026-12-25)

### Other
- Merge pull request #446 from SSmale/qa/close-e
- Merge branch 'main' into qa/close-e
- Merge branch 'main' into qa/close-e
- epic E checked, rest
- epic E checked

## 0.134.8 (2026-12-25)

### Other
- Merge pull request #445 from SSmale/qa/close-d
- Merge branch 'main' into qa/close-d
- Merge branch 'main' into qa/close-d
- epic D checked

## 0.134.7 (2026-12-25)

### Other
- Merge pull request #444 from SSmale/qa/close-c
- Merge branch 'main' into qa/close-c
- UX-102 checked note corrected
- epic C checked: FA-111, UX-102, UX-161, UX-082 done

## 0.134.6 (2026-12-25)

### Other
- Merge pull request #443 from SSmale/qa/close-b
- Merge branch 'main' into qa/close-b
- epic B checked: FA-110, FA-012 done

## 0.134.5 (2026-12-25)

### Other
- Merge pull request #442 from SSmale/qa/close-a
- Merge branch 'main' into qa/close-a
- epic A checked: UX-150 done; UX-151, UX-097 partly human

## 0.134.4 (2026-12-25)

### Other
- Merge pull request #441 from SSmale/mgr/ux-033-done
- Merge branch 'main' into mgr/ux-033-done
- UX-033 done, checked by QA and ticked by the human

## 0.134.3 (2026-12-25)

### Other
- Merge pull request #440 from SSmale/mgr/fa-118-done
- FA-118 done, live presses checked
- FA-118 three live presses per node checked
- FA-118 checked without ssh; live presses human-gated

## 0.134.2 (2026-12-25)

### Fixes
- FA-118 a remote Terminal press checks the attach opened, retries once and says why (FA-118)

### Other
- Merge pull request #439 from SSmale/fix/fa-118-remote-terminal

## 0.134.1 (2026-12-25)

### Other
- Merge pull request #438 from SSmale/docs/ba-statuses-fa-118
- ticket statuses brought in line with main, roadmap Now state
- merge main
- FA-118 rewritten from the human's answer, ready
- FA-025 answers 3 to 5 recorded
- FA-025 answers 1 and 2 recorded
- FA-131 guard refuses reading the app token file
- FA-130 host idea, ignore-detection label for the attach shell
- FA-125 to FA-128 use the Windows node facts
- FA-125 to FA-129 Windows test node
- FA-124 herdr accepts alpha pull requests before merge

## 0.134.0 (2026-12-25)

### Features
- guard refuses agents reading a floor's app token file (FA-131)

### Other
- Merge pull request #437 from SSmale/feat/fa-131-app-token-guard
- FA-131 guard refuses reading the app token file

## 0.133.2 (2026-12-25)

### Other
- Merge pull request #436 from SSmale/docs/fa-060-check-main
- FA-060 already covered by prune_branches, ready to check

## 0.133.1 (2026-12-25)

### Other
- Merge pull request #435 from SSmale/docs/fa-111-check
- Merge branch 'main' into docs/fa-111-check
- FA-111 built, ready to check
- dev, QA and UX use the design sandbox for visual checks (FA-111)

## 0.133.0 (2026-12-25)

### Features
- chat messages show sender and time (UX-019)

### Fixes
- chat sender and time in the live panel, not the public copy (UX-019)

### Other
- Merge pull request #434 from SSmale/feat/ux-019-chat-sender
- Merge branch 'main' into feat/ux-019-chat-sender
- UX-019 in review

## 0.132.1 (2026-12-25)

### Other
- Merge pull request #433 from SSmale/docs/dev-panel-source
- dev role says where the panel source lives

## 0.132.0 (2026-12-25)

### Features
- Shuffle desks setting, off by default so agents keep their desk (UX-061)

### Fixes
- Shuffle desks setting in the live panel, not the public copy (UX-061)

### Other
- Merge pull request #432 from SSmale/feat/ux-061-shuffle-desks
- Merge branch 'main' into feat/ux-061-shuffle-desks
- allow the panel to read its own budget.json (UX-061)

## 0.131.0 (2026-12-25)

### Features
- Escalate on questions, to-dos and messages, and Close on a waiting message (UX-095)

### Other
- Merge pull request #431 from SSmale/feat/ux-095-escalate
- Merge branch 'main' into feat/ux-095-escalate

## 0.130.0 (2026-12-25)

### Features
- a to-do is one title line and a click opens it in the dialog (UX-096)

### Other
- Merge pull request #430 from SSmale/feat/ux-096-todo-click

## 0.129.0 (2026-12-25)

### Features
- one script makes every floor credential in the keychain and 1Password; agents may not run op (FA-063)

### Other
- Merge pull request #429 from SSmale/feat/fa-063-make-token
- Merge branch 'main' into feat/fa-063-make-token

## 0.128.0 (2026-12-25)

### Features
- the community app token is cached 50 minutes and minted with only the rights the post needs (FA-035)

### Other
- Merge pull request #428 from SSmale/feat/fa-035-app-token-cache
- Merge branch 'main' into feat/fa-035-app-token-cache

## 0.127.0 (2026-12-25)

### Features
- the manager parks the human's checkout on wip/<date> and returns it to main (FA-036)

### Other
- Merge pull request #427 from SSmale/feat/fa-036-checkout-parking
- merge origin/main into feat/fa-036-checkout-parking

## 0.126.0 (2026-12-25)

### Features
- factory/my/ ignores itself; the gate fails on tracked my/ files in a public clone (FA-038)

### Fixes
- the clip ignore test makes my/ the way the factory does (FA-038)

### Other
- Merge pull request #426 from SSmale/feat/fa-038-my-self-ignores
- Merge branch 'main' into feat/fa-038-my-self-ignores

## 0.125.5 (2026-12-25)

### Other
- Merge pull request #425 from SSmale/docs/fa-057-done
- Merge branch 'main' into docs/fa-057-done
- FA-057 built by the building manager: status check

## 0.125.4 (2026-12-25)

### Other
- Merge pull request #424 from SSmale/docs/status-fa-119-121
- FA-119, FA-120, FA-121 are built and merged: status check

## 0.125.3 (2026-12-25)

### Other
- Merge pull request #423 from SSmale/docs/drift-fa-124
- Merge branch 'main' into docs/drift-fa-124
- list FA-124 on the roadmap

## 0.125.2 (2026-12-25)

### Fixes
- keep the REPORT blocked bullet whole, push rule bullet after it (FA-120)
- a dev whose push is refused reports done, the manager never tells it to push and tells it when unblocked (FA-120)

### Other
- Merge pull request #422 from SSmale/fix/fa-119-attach-popup
- Merge branch 'main' into fix/fa-119-attach-popup
- a message to a remote floor's manager is listed; findings (FA-121)
- findings for the attach shell pop-up, host detection reads the mirrored screen (FA-119)

## 0.125.1 (2026-12-25)

### Fixes
- the gate puts the newest nvm node first and skips node tests below 18 (FA-124)

### Other
- Merge pull request #421 from SSmale/fix/fa-124-gate-node
- Merge branch 'main' into fix/fa-124-gate-node

## 0.125.0 (2026-12-25)

### Features
- tickets open with the verbatim ask, claims are cited, merges run the gate themselves (FA-117)

### Other
- Merge pull request #420 from SSmale/feat/fa-117-verbatim-asks

## 0.124.0 (2026-12-25)

### Features
- a blocked agent's desk says whether it was flagged and who is acting (UX-163)

### Fixes
- ux: the flagged line has sample data for shots and a short form in the bubble (UX-163)

### Other
- Merge pull request #419 from SSmale/ux/163-audit
- Merge branch 'main' into ux/163-audit

## 0.123.0 (2026-12-25)

### Features
- the timer chases a blocked agent with nothing open, and an unanswered message twice (FA-055)

### Other
- Merge pull request #418 from SSmale/feat/fa-055-chase-blocked
- Merge branch 'main' into feat/fa-055-chase-blocked

## 0.122.0 (2026-12-25)

### Features
- a rebuilt demo node keeps the human's key; readd-machines.sh and per-cause machine reasons (FA-116)

### Other
- Merge pull request #417 from SSmale/feat/fa-116-rebuild-keeps

## 0.121.0 (2026-12-25)

### Features
- demo floors' poller announces new issues, pull requests and comments by number and link (FA-115)

### Other
- Merge pull request #416 from SSmale/feat/fa-114-first-run
- Merge branch 'main' into feat/fa-114-first-run

## 0.120.0 (2026-12-25)

### Features
- node first-run screens pre-answered, theme included (FA-114)

### Other
- Merge pull request #415 from SSmale/feat/fa-114-first-run
- Merge branch 'main' into feat/fa-114-first-run

## 0.119.2 (2026-12-25)

### Other
- Merge pull request #398 from SSmale/mgr/ux-156
- merge main
- Merge branch 'main' into mgr/ux-156
- UX-155 on the roadmap

## 0.119.1 (2026-12-24)

### Other
- Merge pull request #414 from SSmale/qa/ux-162-findings
- UX-162 done, checked evidence
- Merge branch 'main' into qa/ux-162-findings
- UX-162 retest 6 passes
- UX-162 retest 5 findings
- UX-162 retest 4 findings
- UX-162 retest 3 findings
- UX-162 retest findings
- UX-162 QA findings
- note the ok reply proves nothing
- why the UX-162 live checks were blocked

## 0.119.0 (2026-12-24)

### Features
- the panel stacks and wraps below 900 px wide (UX-162)

### Fixes
- scroll-building bottom reveals a last child, so it moves the pane (UX-162)
- the narrow building drawing keeps its full height so the pane scrolls (UX-162)
- the stacked inbox is one scrolling list; scroll-<pane> command (UX-162)
- floor cards stay readable in the narrow building pane, which scrolls (UX-162)
- ux: the stacked building pane is tall enough to read the floor cards (UX-162)

### Other
- Merge pull request #413 from SSmale/ux/162-audit
- Merge branch 'fix/ux-162-cards' into mgr/ux-162
- Merge branch 'main' into ux/162-audit

## 0.118.0 (2026-12-24)

### Features
- the health check flags a manager who says work waits on the owner with nothing open for them

### Other
- Merge pull request #412 from SSmale/feat/fa-123-waits-unseen
- Merge branch 'main' into feat/fa-123-waits-unseen
- Merge branch 'main' into feat/fa-123-waits-unseen
- FA-123 item 3 dropped

## 0.117.5 (2026-12-24)

### Fixes
- History on a node floor is read from the node when it opens

### Other
- Merge pull request #409 from SSmale/fix/fa-122-remote-history
- Merge branch 'main' into fix/fa-122-remote-history
- merge main into fix/fa-122-remote-history

## 0.117.4 (2026-12-24)

### Other
- Merge pull request #411 from SSmale/ba/remote-gitea-workflow
- Merge branch 'main' into ba/remote-gitea-workflow
- UX-163 a blocked agent shows it was flagged and who acts

## 0.117.3 (2026-12-24)

### Other
- Merge pull request #410 from SSmale/docs/gitea-floor-brief
- brief for a floor manager on a Gitea floor

## 0.117.2 (2026-12-24)

### Other
- Merge pull request #408 from SSmale/ba/remote-gitea-workflow
- Merge branch 'main' into ba/remote-gitea-workflow
- FA-123 work never waits on the owner unseen

## 0.117.1 (2026-12-24)

### Other
- Merge pull request #407 from SSmale/ba/remote-gitea-workflow
- Merge branch 'main' into ba/remote-gitea-workflow
- FA-122 history works on a remote floor
- UX-162 the panel works in a small window

## 0.117.0 (2026-12-24)

### Features
- ux: gazette page as three columns plus Waiting For You, small paper summary (UX-161)

### Fixes
- ux: gazette column headings on one line, small paper card sized to its text (UX-161)

### Other
- Merge pull request #406 from SSmale/feat/ux-161-gazette-columns
- Merge branch 'main' into feat/ux-161-gazette-columns
- sprites test fix
- UX-161 gazette columns

## 0.116.3 (2026-12-24)

### Fixes
- the desk-draw test accepts the artOf draw with one or two closing parens

### Other
- Merge pull request #405 from SSmale/fix/sprites-desk-regex

## 0.116.2 (2026-12-24)

### Fixes
- sprites desk test follows the office desks drawn via artOf

### Other
- Merge pull request #404 from SSmale/fix/sprites-desk-test
- Merge branch 'main' into fix/sprites-desk-test

## 0.116.1 (2026-12-24)

### Other
- Merge pull request #403 from SSmale/ba/remote-gitea-workflow
- Merge branch 'main' into ba/remote-gitea-workflow
- UX-161 the picked gazette layout, mockup kept in docs, block notes
- FA-121 direct messages to a remote manager show in the messages pane
- FA-120 dev that cannot push reports done; FA-119 and FA-120 in Now
- UX-160 drop or paste images into the chat bar and inbox
- FA-119 no finished pop-up for the attach shell
- audit of terminal, store room and break room asks; fix tickets FA-118, UX-158, UX-159; hold UX-153 and UX-154
- FA-117 order 5, top of Now with FA-114 to FA-116
- Merge remote-tracking branch 'origin/main' into ba/remote-gitea-workflow
- Merge branch 'ba/fa-node-first-run' into ba/remote-gitea-workflow
- FA-117 fewer made-up features
- FA-115 and FA-116 remote demo floors watch Gitea and survive a rebuild
- FA-114 wording, the fix by hand was the building manager's

## 0.116.0 (2026-12-24)

### Features
- ux: the office at the human's fixed layout, boss desk mirrored, layout mode kept (UX-157)

### Fixes
- ux: office layout mode no longer crashes (no structuredClone in the shell); the Layout button and treasurer label read (UX-157)

### Other
- Merge pull request #402 from SSmale/feat/ux-157-office-layout
- Merge branch 'main' into feat/ux-157-office-layout

## 0.115.0 (2026-12-24)

### Features
- ux: layout mode for the manager's office sprites, entry button and docs (UX-157)
- ux: layout mode for the manager's office sprites (UX-157, wip)

### Fixes
- ux: office-layout opens the building manager's office itself (UX-157)
- ux: Title Case on the layout mode's labels, its panel scrolls (UX-157)

### Other
- Merge pull request #401 from SSmale/feat/ux-157-office-layout
- Merge branch 'main' into feat/ux-157-office-layout
- Merge branch 'ux/157-audit' into feat/ux-157-office-layout

## 0.114.9 (2026-12-24)

### Fixes
- the desk-draw test counts the office branch as 3 draws, with no floor minimum

### Other
- Merge pull request #400 from SSmale/fix/ci-desk-draw-test

## 0.114.8 (2026-12-24)

### Fixes
- the desk-size test follows the office's deskBox definition (UX-155)

### Other
- Merge pull request #399 from SSmale/fix/ux-155-test-hit
- Merge branch 'main' into fix/ux-155-test-hit

## 0.114.7 (2026-12-24)

### Fixes
- ux: the manager's office desks, the treasurer's too, stand on the floor (UX-155)

### Other
- Merge pull request #397 from SSmale/fix/ux-155-office
- Merge branch 'main' into fix/ux-155-office

## 0.114.6 (2026-12-24)

### Other
- Merge pull request #396 from SSmale/mgr/ux-156
- the office layout controls ticket is UX-157
- UX-156 office sprite layout controls, UX-155 to check

## 0.114.5 (2026-12-24)

### Other
- Merge pull request #394 from SSmale/ba/fa-node-first-run
- Merge branch 'main' into ba/fa-node-first-run
- FA-114 node agents skip Claude first-run screens

## 0.114.4 (2026-12-24)

### Other
- Merge pull request #393 from SSmale/mgr/ux-155
- Merge branch 'main' into mgr/ux-155
- UX-155 the manager's office fix

## 0.114.3 (2026-12-24)

### Other
- Merge pull request #392 from SSmale/qa/ux-152-checked
- UX-152 checked

## 0.114.2 (2026-12-24)

### Other
- Merge pull request #391 from SSmale/ba/breakroom-door
- Merge branch 'main' into ba/breakroom-door
- UX-154 break room door on the floor wall, room from furniture sprites

## 0.114.1 (2026-12-24)

### Fixes
- the store room door fits the gap on the wall and stays clickable beside a corner desk (UX-152)
- ux: the store room door is on the floor wall, not the rail (UX-152)

### Other
- Merge pull request #390 from SSmale/ux/ux-152-audit
- Merge branch 'main' into ux/ux-152-audit

## 0.114.0 (2026-12-24)

### Features
- demo nodes run real Claude with the keychain token, kept in a private file for hc run agents (FA-113)

### Other
- Merge pull request #389 from SSmale/feat/nd-claude-token
- Merge branch 'main' into feat/nd-claude-token

## 0.113.3 (2026-12-24)

### Other
- Merge pull request #388 from SSmale/qa/ux-126-checked
- UX-126 checked, the human tried the real Add press

## 0.113.2 (2026-12-24)

### Other
- Merge pull request #384 from SSmale/ba/grill-ux082
- Merge branch 'main' into ba/grill-ux082
- Merge branch 'ba/grill-ux082' of github.com:SSmale/Herdr-Office into ba/grill-ux082
- UX-153 basement store room with project cabinets
- UX-152 store room door on the floor wall
- Merge branch 'main' into ba/grill-ux082
- FA-111 roles use the design sandbox for visual checks

## 0.113.1 (2026-12-24)

### Other
- Merge pull request #386 from SSmale/qa/ux-149-checked
- Merge branch 'main' into qa/ux-149-checked
- Merge branch 'main' into qa/ux-149-checked
- UX-149 checked live and in the sandbox, done

## 0.113.0 (2026-12-24)

### Features
- prune_branches is a dry run by default and counts squash and rebase merges, --remote for merged pull requests (FA-032)

### Other
- Merge pull request #387 from SSmale/feat/fa-032-prune-branches
- Merge branch 'main' into feat/fa-032-prune-branches

## 0.112.0 (2026-12-24)

### Features
- a release carries up to 3 screenshots in its GitHub notes (FA-012)

### Other
- Merge pull request #377 from SSmale/feat/fa-012-release-shots
- Merge branch 'main' into feat/fa-012-release-shots

## 0.111.1 (2026-12-24)

### Other
- Merge pull request #385 from SSmale/qa/ux-135-083-checked
- UX-083 criteria ticked
- UX-135 and UX-083 checked in the design sandbox, UX-135 done

## 0.111.0 (2026-12-24)

### Features
- an unread gazette edition shows as a newspaper on the building view, factory.press-gazette and gazette-unread (UX-083)

### Fixes
- UX-083 belongs in factory/mods/factory, the panel the tests and the factory use

### Other
- Merge pull request #383 from SSmale/feat/ux-083-gazette-item

## 0.110.0 (2026-12-24)

### Features
- floors drop a markdown item in state/<floor>/gazette/ and it shows once in the next edition (UX-082)

### Other
- Merge pull request #382 from SSmale/feat/ux-082-floor-section
- Merge branch 'main' into feat/ux-082-floor-section

## 0.109.1 (2026-12-24)

### Other
- Merge pull request #381 from SSmale/qa/fa-013-checked
- Merge branch 'main' into qa/fa-013-checked
- FA-013 checked, done

## 0.109.0 (2026-12-24)

### Features
- the gazette digest defaults to 09:00 and 17:30, the start and end of the work day (UX-102)

### Other
- Merge pull request #380 from SSmale/feat/ux-102-gazette-times
- Merge branch 'main' into feat/ux-102-gazette-times

## 0.108.1 (2026-12-24)

### Other
- Merge pull request #379 from SSmale/ba/grill-ux082
- UX-082 and UX-083 settled and ready (assumed lines, named checks)

## 0.108.0 (2026-12-24)

### Features
- factory/clip.sh records a short screen clip into the ignored clips folder (FA-013)

### Other
- Merge pull request #378 from SSmale/feat/fa-013-clips

## 0.107.2 (2026-12-24)

### Fixes
- shots show demo floors, a remote floor and no update toast (FA-110)

### Other
- Merge pull request #376 from SSmale/feat/fa-110-shots-v2
- Merge branch 'main' into feat/fa-110-shots-v2
- the README shows today's panel, with remote-floor and settings shots (FA-110)

## 0.107.1 (2026-12-24)

### Fixes
- the desk sprite test counts the office desks drawn in an OFFICE box (UX-035)

### Other
- Merge pull request #375 from SSmale/fix/ux-035-sprite-test

## 0.107.0 (2026-12-24)

### Features
- the building manager's office has no labels, floor-sized desks and the manager's up and right (UX-035)

### Fixes
- the treasurer no longer sits under the front desk (UX-035)

### Other
- Merge pull request #374 from SSmale/feat/ux-035-office-art
- Merge branch 'main' into feat/ux-035-office-art

## 0.106.0 (2026-12-24)

### Features
- an animated typing developer at a working developer's desk (UX-097)

### Other
- Merge pull request #373 from SSmale/feat/ux-097-typing-dev
- Merge branch 'main' into feat/ux-097-typing-dev

## 0.105.1 (2026-12-24)

### Other
- Merge pull request #372 from SSmale/ba/ux090-done
- UX-090 done, delivered by UX-142; roadmap Now fixed

## 0.105.0 (2026-12-24)

### Features
- a break room picture beside the break room list (UX-150)

### Other
- Merge pull request #370 from SSmale/feat/ux-150-break-room
- Merge branch 'main' into feat/ux-150-break-room

## 0.104.3 (2026-12-24)

### Fixes
- the store room content sits at the top, not centred (UX-149)

### Other
- Merge pull request #371 from SSmale/fix/ux-149-top-align

## 0.104.2 (2026-12-24)

### Fixes
- store room art keyed out and beside the list, panel uses cx.timer, empty vs unread archive (UX-149)
- the store room reads archive.py with a 5 s limit and shows a plain note (UX-151)

### Other
- Merge pull request #369 from SSmale/fix/ux-149-store-room-art

## 0.104.1 (2026-12-24)

### Other
- Merge pull request #368 from SSmale/ba/ux-151
- Merge branch 'main' into ba/ux-151
- UX-151 store room archive.py failure never freezes the panel

## 0.104.0 (2026-12-24)

### Features
- a store room screen behind the iron door (UX-149)

### Fixes
- draw the store room art behind the archive list (UX-149)

### Other
- Merge pull request #367 from SSmale/feat/ux-149-store-room
- Merge branch 'main' into feat/ux-149-store-room
- UX-149 in review

## 0.103.7 (2026-12-24)

### Other
- Merge pull request #366 from SSmale/ba/epics-audit
- Merge branch 'main' into ba/epics-audit
- epics audit, soften unchecked claim
- epics audit of all open tickets

## 0.103.6 (2026-12-24)

### Fixes
- only remote reads get the short timeout, start keeps 60 s (FA-108)
- a lost remote connection no longer freezes the panel (FA-108)

### Other
- Merge pull request #365 from SSmale/fix/fa-108
- Merge origin/main into fix/fa-108

## 0.103.5 (2026-12-24)

### Other
- Merge pull request #364 from SSmale/ba/now-block-2
- Merge branch 'main' into ba/now-block-2
- new Now block (store room, release media, newspaper, hygiene, polish), remote floors to Done

## 0.103.4 (2026-12-24)

### Other
- Merge pull request #363 from SSmale/qa/signoff
- Merge branch 'main' into qa/signoff
- QA signoff of epics 1 and 2 tickets

## 0.103.3 (2026-12-24)

### Fixes
- remote demo commands show the building view with the slab's panes (UX-148)
- remote slabs draw a pane per seat and a node's lower-case role label finds its desk (UX-148)

### Other
- Merge pull request #362 from SSmale/fix/ux-148

## 0.103.2 (2026-12-24)

### Fixes
- manager-agent merges into .claude.json so the login survives a restart (FA-109)
- demo nodes keep their Claude login across container recreate (FA-109)

### Other
- Merge pull request #361 from SSmale/fix/fa-109
- Merge branch 'main' into fix/fa-109

## 0.103.1 (2026-12-24)

### Fixes
- a remote agent's Terminal reuses one labelled attach tab and leaves no shell behind (FA-107)

### Other
- Merge pull request #360 from SSmale/fix/fa-107
- Merge branch 'main' into fix/fa-107
- merge main into fix/fa-107
- FA-107 remote Terminal shows over the panel and leaks no shells

## 0.103.0 (2026-12-24)

### Features
- setup-all.sh makes the three demo nodes remote floors of this building in one repeatable command (FA-106)

### Other
- Merge pull request #359 from SSmale/feat/fa-106
- Merge branch 'main' into feat/fa-106
- FA-106 status check
- merge main into feat/fa-106

## 0.102.3 (2026-12-24)

### Other
- Merge pull request #358 from SSmale/docs/fa-100-104-done
- Merge branch 'main' into docs/fa-100-104-done
- roadmap marks FA-080 and FA-100 to FA-104 merged

## 0.102.2 (2026-12-24)

### Fixes
- the roof takes the human's fit (up 12, scale 1.03) in towerPlan, live and demo the same (UX-147)

### Other
- Merge pull request #357 from SSmale/feat/ux-147
- Merge branch 'main' into feat/ux-147
- UX-147 checked numbers

## 0.102.1 (2026-12-24)

### Other
- Merge pull request #356 from SSmale/ba/roadmap-drift-3
- roadmap drift, UX-142 done, Next empty, stale statuses

## 0.102.0 (2026-12-24)

### Features
- Check for updates, Undo update and Changelog move into Settings (UX-137)

### Other
- Merge pull request #354 from SSmale/feat/ux-137
- Merge branch 'main' into feat/ux-137
- Merge branch 'main' into feat/ux-137

## 0.101.4 (2026-12-24)

### Fixes
- the demo bar above the floor is selectable text, one NOTE a line, and copies with Cmd+C (UX-144)

### Other
- Merge pull request #355 from SSmale/feat/ux-144
- Merge branch 'main' into feat/ux-144

## 0.101.3 (2026-12-24)

### Other
- Merge pull request #353 from SSmale/ba/roadmap-drift-2
- Merge branch 'main' into ba/roadmap-drift-2
- UX-144 rewritten for the panel bar, UX-147 roof, UX-148 remote windows and desk

## 0.101.2 (2026-12-24)

### Fixes
- a node agent's first start is pre-trusted: checkout trust and autocompact set at provisioning (FA-085)

### Other
- Merge pull request #352 from SSmale/feat/fa-085

## 0.101.1 (2026-12-24)

### Other
- Merge pull request #351 from SSmale/ba/roadmap-drift-2
- roadmap drift, UX-142 done and FA-097 listed

## 0.101.0 (2026-12-24)

### Features
- a floor whose machine is not added or not connected says why, with the fix, on the card, Terminal and the chat (FA-105)

### Fixes
- read the machines from hc machine ls --json, not hc ls (FA-105)

### Other
- Merge pull request #350 from SSmale/feat/fa-105
- Merge branch 'main' into feat/fa-105
- QA FA-105 retest checked
- merge feat/fa-105
- QA FA-105 checked, blocked

## 0.100.4 (2026-12-24)

### Other
- Merge pull request #349 from SSmale/ba/roadmap-drift-fixes
- Merge branch 'main' into ba/roadmap-drift-fixes
- FA-106 one command sets up the demo remote instances

## 0.100.3 (2026-12-24)

### Other
- Merge pull request #348 from SSmale/ba/roadmap-drift-fixes
- Merge branch 'main' into ba/roadmap-drift-fixes
- FA-105 a remote floor whose machine is missing says why

## 0.100.2 (2026-12-24)

### Other
- Merge pull request #347 from SSmale/qa-check
- QA FA-084 done
- QA recheck UX-108 door command, done
- Merge remote-tracking branch 'origin/main' into qa-check
- QA evidence for FA-079, FA-054, FA-062, UX-132, UX-138, UX-139, UX-141, UX-142, UX-146
- QA evidence for FA-080, FA-100..104

## 0.100.1 (2026-12-24)

### Fixes
- the break room door command opens the room, and the rail doors are shorter so none is clipped (UX-108)

### Other
- Merge pull request #346 from SSmale/fix/ux-108-door-command
- Merge branch 'main' into fix/ux-108-door-command
- name the press-break-room-door command (UX-108)

## 0.100.0 (2026-12-24)

### Features
- three more meeting-room characters, picked by role (UX-138)

### Other
- Merge pull request #345 from SSmale/feat/ux-138-meeting-chars

## 0.99.0 (2026-12-24)

### Features
- a node floor's tickets and docs are copied from its main branch, and the card says which commit (FA-104)

### Fixes
- resolve the remote-nodes.md merge (FA-104)

### Other
- Merge pull request #344 from SSmale/feat/fa-104
- merge main into feat/fa-104 (FA-104)

## 0.98.0 (2026-12-24)

### Features
- a node floor's spend is counted from its session logs without tokens.py on the node (FA-103)

### Other
- Merge pull request #343 from SSmale/feat/fa-102
- Merge branch 'main' into feat/fa-102

## 0.97.1 (2026-12-24)

### Fixes
- allow the live.json read in the remote-access test (FA-102)

### Other
- Merge pull request #342 from SSmale/feat/fa-102
- Merge branch 'main' into feat/fa-102
- live read of a node floor's state (FA-102)

## 0.97.0 (2026-12-24)

### Features
- remote floors draw as fine or broken slabs (UX-132)

### Other
- Merge pull request #337 from SSmale/feat/ux-132-remote-slabs
- Merge branch 'main' into feat/ux-132-remote-slabs
- Merge remote-tracking branch 'origin/main' into feat/ux-132-remote-slabs
- Merge branch 'main' into feat/ux-132-remote-slabs-check

## 0.96.1 (2026-12-24)

### Fixes
- judge a pull request of 100 or more files on every path (guard)

### Other
- Merge pull request #341 from SSmale/fix/fa-guard-100-files

## 0.96.0 (2026-12-24)

### Features
- Start floor, Product page, Pace and CI buttons work on a remote floor (FA-101)

### Other
- Merge pull request #340 from SSmale/feat/fa-101
- merge main into feat/fa-101 (FA-101)

## 0.95.0 (2026-12-24)

### Features
- Up, Down, Park and Comment on a node floor's ticket edit the node's file (FA-080)

### Other
- Merge pull request #339 from SSmale/feat/fa-080
- Merge remote-tracking branch 'origin/feat/fa-080' into feat/fa-080
- remote.py may name the node checkout for a ticket edit (FA-080)
- Merge branch 'main' into feat/fa-080
- Merge branch 'main' into feat/fa-080

## 0.94.2 (2026-12-24)

### Other
- Merge pull request #338 from SSmale/feat/fa-100
- Merge branch 'main' into feat/fa-100
- a Python script reading a floor's path directly fails the gate (FA-100)

## 0.94.1 (2026-12-24)

### Other
- Merge pull request #336 from SSmale/ba/roadmap-drift-fixes
- Merge branch 'main' into ba/roadmap-drift-fixes
- parity tickets FA-080 and FA-100..104 for remote floors

## 0.94.0 (2026-12-24)

### Features
- design sandbox, a second Herdr window with sample floors (UX-135)

### Fixes
- the sandbox node floors name a machine (UX-135)

### Other
- Merge pull request #328 from SSmale/feat/ux-135-sandbox
- Merge branch 'main' into feat/ux-135-sandbox
- Merge branch 'main' into feat/ux-135-sandbox

## 0.93.2 (2026-12-24)

### Other
- Merge pull request #332 from SSmale/qa/fa-087
- Merge branch 'main' into qa/fa-087
- FA-087 checked, done

## 0.93.1 (2026-12-24)

### Fixes
- a command toggles the slim FLOORS rail (UX-108)

### Other
- Merge pull request #335 from SSmale/fix/ux-108-rail-toggle

## 0.93.0 (2026-12-24)

### Features
- a command presses the rail's Break room door (UX-108)
- break room and store room doors on the floors rail (UX-108)

### Fixes
- the inert store room door card is dimmed (UX-108)

### Other
- Merge pull request #334 from SSmale/feat/ux-108-break-room-door
- Merge branch 'main' into feat/ux-108-break-room-door

## 0.92.4 (2026-12-24)

### Fixes
- a Terminal press that cannot open anything says why, and a command presses it (FA-097)

### Other
- Merge pull request #333 from SSmale/fix/fa-097
- Merge branch 'main' into fix/fa-097

## 0.92.3 (2026-12-24)

### Other
- Merge pull request #331 from SSmale/ba/roadmap-drift-fixes
- FA-087 and UX-146 on the roadmap

## 0.92.2 (2026-12-24)

### Fixes
- paint the red storey picture ahead of need so a red floor never shows bare foundation (UX-146)

### Other
- Merge pull request #330 from SSmale/fix/ux-146-red
- Merge branch 'main' into fix/ux-146-red

## 0.92.1 (2026-12-24)

### Fixes
- tuck the first floor up under the ornate storey so no sky shows (UX-146)

### Other
- Merge pull request #329 from SSmale/fix/ux-146-roof-gap
- Merge branch 'main' into fix/ux-146-roof-gap

## 0.92.0 (2026-12-24)

### Features
- new art for the BA, floor manager and dev desks (UX-142)

### Fixes
- floor manager desks fitted in the cell, not cut at the left edge (UX-142)

### Other
- Merge pull request #326 from SSmale/feat/ux-142-new-art
- Merge origin/main into feat/ux-142-new-art

## 0.91.10 (2026-12-24)

### Other
- Merge pull request #327 from SSmale/docs/remote-floor-rule
- Merge branch 'main' into docs/remote-floor-rule
- every feature must work on a remote floor via its via

## 0.91.9 (2026-12-24)

### Fixes
- demo web view pauses its refresh while text is selected (UX-144)

### Other
- Merge pull request #325 from SSmale/fix/ux-144-selectable-details
- Merge branch 'main' into fix/ux-144-selectable-details

## 0.91.8 (2026-12-24)

### Fixes
- chat, typing and Terminal on a machine floor find docker and ssh without the shell PATH (FA-087)

### Other
- Merge pull request #324 from SSmale/fix/fa-087-machine-chat

## 0.91.7 (2026-12-24)

### Other
- Merge pull request #323 from SSmale/qa/ux-113-checked
- Merge branch 'main' into qa/ux-113-checked
- Merge branch 'main' into qa/ux-113-checked
- UX-113 scroll commands seen working by screenshot (building manager)
- UX-113 rechecked on 842d2b9, chat-add works, scroll commands still do not move the list
- UX-113 rechecked on 5c1519f, scroll commands still do not move the list
- UX-113 checked, scroll commands not proven

## 0.91.6 (2026-12-24)

### Other
- Merge pull request #322 from SSmale/ba/roadmap-ux144
- UX-144 on the roadmap

## 0.91.5 (2026-12-24)

### Other
- Merge pull request #321 from SSmale/ba/remote-order
- Merge branch 'main' into ba/remote-order
- Merge branch 'main' into ba/remote-order
- remote-floor work in the human's order, art needs noted

## 0.91.4 (2026-12-24)

### Fixes
- roof sits 8 units up, click rows documented (UX-143)
- building click boxes sit on the windows, the roof and Building storey open the Building, the ornate storey keeps one scale (UX-143)

### Other
- Merge pull request #320 from SSmale/fix/ux-143-hitbox
- Merge branch 'main' into fix/ux-143-hitbox
- merge ux/hit-fit

## 0.91.3 (2026-12-24)

### Other
- Merge pull request #319 from SSmale/ux/hit-fit
- Merge branch 'main' into ux/hit-fit
- UX-143 roof moves up, narrow part matches the floor width
- ticket UX-143, building click boxes sit 39 units below the windows

## 0.91.2 (2026-12-24)

### Other
- Merge pull request #318 from SSmale/ba/ux-demo-copy
- renumber demo-copy ticket UX-143 to UX-144
- UX-143 fix, demo web view details cannot be copied

## 0.91.1 (2026-12-24)

### Other
- Merge pull request #317 from SSmale/ba/roadmap-fa086
- FA-086 on the roadmap, status check after merge

## 0.91.0 (2026-12-24)

### Features
- the community manager may post its own replies and close answered issues on floors that switch it on (FA-086)

### Other
- Merge pull request #316 from SSmale/feat/fa-086-cm-autopost

## 0.90.0 (2026-12-24)

### Features
- the community manager sets labels through one audited command (FA-059)

### Other
- Merge pull request #315 from SSmale/feat/fa-059-cm-labels
- Merge branch 'main' into feat/fa-059-cm-labels

## 0.89.4 (2026-12-24)

### Fixes
- Terminal on a machine floor's agent opens a live attach (FA-084)

### Other
- Merge pull request #314 from SSmale/fix/fa-084-terminal-attach
- FA-051 and UX-115 are built, set done

## 0.89.3 (2026-12-24)

### Fixes
- draw the Building's ornate storey under the roof again (UX-120)

### Other
- Merge pull request #312 from SSmale/fix/ux-120-boss-storey
- UX-120 audit table with the sha256 of each tower sprite

## 0.89.2 (2026-12-24)

### Fixes
- the reload banner is an overlay drawn over every view (UX-115)

### Other
- Merge pull request #311 from SSmale/fix/fa-051
- Merge branch 'main' into fix/fa-051
- Merge main into fix/fa-051

## 0.89.1 (2026-12-24)

### Fixes
- drop the unused header Pace code and stale Board/Pace doc lines (UX-128)
- one button per thing in the floor header; Tickets, Break room and Settings in the top bar (UX-128)

### Other
- Merge pull request #310 from SSmale/fix/ux-128-one-button
- Merge branch 'main' into fix/ux-128-one-button

## 0.89.0 (2026-12-24)

### Features
- triage also reads items closed or merged in the last 14 days (FA-051)

### Other
- Merge pull request #309 from SSmale/fix/fa-051
- Merge branch 'main' into fix/fa-051

## 0.88.0 (2026-12-24)

### Features
- consolidate.py checks a node floor is safe to leave and prints the plan to move it (FA-079)

### Fixes
- Send now says why it did not send, and error notes wrap (UX-141)
- Check for updates uses the task's own cx after the await (UX-139)

### Other
- Merge pull request #308 from SSmale/fix/ux-139-141
- Merge branch 'main' into fix/ux-139-141
- README lists consolidate.py and the shrink procedure (FA-079)
- UX-139 and UX-140 are on main
- merge main
- FA-079 ready, check and plan script, procedure in remote-nodes
- sprites overnight at priority 1: UX-131 roof (build on PR 264), UX-108 doors, UX-138 characters, UX-142 desk characters
- UX-141 fix, Send now on a queued message errors unreadably
- UX-140 fix, hover on a machine floor's sprite errors
- UX-139 fix, Check for updates shows cx is no longer valid
- UX-138 three more meeting-room characters, parked with the other art
- UX-137 update buttons and change log move to Settings; UX-132 listed under Now
- UX-132 remote-floor slabs moved into the FA-064 epic, ready, priority 1
- FA-081 machine floors: readiness per forge, full set-up on add, reason on the card

## 0.87.11 (2026-12-24)

### Other
- Merge pull request #306 from SSmale/feat/ux-127-floor-picker
- one floor picker for Tickets, History and Notes (UX-127)

## 0.87.10 (2026-12-24)

### Other
- Merge pull request #305 from SSmale/qa/ux-126
- Merge branch 'main' into qa/ux-126
- UX-126 status human
- UX-126 checked live, Add press left to the human

## 0.87.9 (2026-12-24)

### Fixes
- the Start now tick goes off when Add floor is cancelled or Add succeeds (UX-126)
- do commands to fill the Add floor form (UX-126)
- Add Floor has one Add with a Start now tick (UX-126)

### Other
- Merge pull request #304 from SSmale/feat/ux-126-one-add
- Merge branch 'main' into feat/ux-126-one-add
- Merge branch 'main' into feat/ux-126-one-add
- Merge branch 'main' into feat/ux-126-one-add

## 0.87.8 (2026-12-24)

### Other
- Merge pull request #303 from SSmale/mgr/ux-120-done
- Merge remote-tracking branch 'origin/mgr/ux-120-done' into mgr/ux-120-done
- merge main into mgr/ux-120-done
- Merge branch 'main' into mgr/ux-120-done
- UX-120 done, the Building storey criterion superseded by UX-131
- UX-136 status done
- UX-136 done, UX-120 shots checked (Building storey open)

## 0.87.7 (2026-12-24)

### Other
- Merge pull request #302 from SSmale/fix/ux-120-shots
- Merge branch 'main' into fix/ux-120-shots
- UX-120 to check, what landed and the shots still owed

## 0.87.6 (2026-12-24)

### Other
- Merge pull request #301 from SSmale/qa/ux-125-checked
- Merge branch 'main' into qa/ux-125-checked
- UX-125 checked, rail and tower, labels shot

## 0.87.5 (2026-12-24)

### Other
- Merge pull request #300 from SSmale/qa/ux-124-checked
- Merge branch 'main' into qa/ux-124-checked
- UX-124 done
- UX-124 checked, card and dialog shot

## 0.87.4 (2026-12-24)

### Fixes
- one word for one thing: To-Do, Newer/Older Editions, Close, and the same state badges on rail and tower (UX-125)

### Other
- Merge pull request #299 from SSmale/feat/ux-125-one-word
- merge origin/main into feat/ux-125-one-word

## 0.87.3 (2026-12-24)

### Fixes
- a Needs You card keeps Later, Dismiss and Terminal; Copy and Out of date live in the answer dialog (UX-124)

### Other
- Merge pull request #298 from SSmale/feat/ux-124-card-actions

## 0.87.2 (2026-12-24)

### Fixes
- chat-add adds an entry the chat view can draw (UX-113)
- the chat-up/chat-new readout waits for the scroll to be laid out (UX-113)
- chat-up, chat-new and chat-add report the list's place using only real ScrollHandle methods (UX-113)
- the chat pane no longer stops drawing on a missing scroll method (UX-113)
- a new chat message does not make the list jump (UX-113)

### Other
- Merge pull request #297 from SSmale/fix/ux-113-chat-no-jump
- Merge branch 'main' into fix/ux-113-chat-no-jump

## 0.87.1 (2026-12-24)

### Fixes
- the chat screen has one Terminal button (UX-123)

### Other
- Merge pull request #296 from SSmale/fix/ux-123-one-terminal

## 0.87.0 (2026-12-24)

### Features
- safety: no agent can use the human's gh or glab login (FA-058)
- safety: no agent can use the human's gh or glab login (FA-058)

### Fixes
- the guard refuses glab's macOS login folder, ~/Library/Application Support/glab-cli (FA-058)
- safety: the guard refuses env -u/-i, cd/globs/editors on the gh login, git credential and Read of it (FA-058)

### Other
- Merge pull request #252 from SSmale/feat/fa-058-no-human-login
- Merge branch 'main' into feat/fa-058-no-human-login
- safety.md names glab's macOS login folder (FA-058)
- FA-058 checked, not met
- merge the old pre-rebase branch head (FA-058)
- Merge remote-tracking branch 'origin/main' into feat/fa-058-no-human-login

## 0.86.0 (2026-12-24)

### Features
- a new feature must work on a remote floor; a test fails on a direct read of a floor's files (FA-074)

### Other
- Merge pull request #295 from SSmale/fix/fa-074-remote-rule
- Merge branch 'main' into fix/fa-074-remote-rule

## 0.85.3 (2026-12-24)

### Other
- Merge pull request #294 from SSmale/qa/checked-066-074
- FA-066..071, 073, 082, 083 checked, done; FA-074 gaps noted

## 0.85.2 (2026-12-24)

### Fixes
- UX-131 roof is roof.png exactly and sits on the top storey; navy Building storey behind a flag

### Other
- Merge pull request #293 from SSmale/feat/ux-131-roof
- Merge branch 'main' into feat/ux-131-roof
- UX-131 roof on the top storey

## 0.85.1 (2026-12-24)

### Other
- Merge pull request #292 from SSmale/qa/bundle-checked
- Merge branch 'main' into qa/bundle-checked
- FA-081 checked, done

## 0.85.0 (2026-12-24)

### Features
- art: new roof for the tower, cut15 art folder (UX-131)

### Other
- Merge pull request #264 from SSmale/feat/ux-131-roof
- Merge remote-tracking branch 'origin/feat/ux-131-roof' into feat/ux-131-roof
- merge origin/main into feat/ux-131-roof
- Merge origin/main into feat/ux-131-roof
- UX-131 checked, done (QA)

## 0.84.8 (2026-12-24)

### Other
- Merge pull request #291 from SSmale/ba/fa-083-roadmap
- FA-083 on the roadmap beside FA-081

## 0.84.7 (2026-12-24)

### Fixes
- the seat test knows an agent with no listed desk gets its own (UX-140)
- an agent its floor lists no desk for still gets a seat, so every live agent shows (UX-140)
- a machine floor's agents get a role from their name, so desks and chats render (UX-140)

### Other
- Merge pull request #290 from SSmale/fix/ux-140-machine-seat-role
- merge origin/main into fix/ux-140-machine-seat-role

## 0.84.6 (2026-12-23)

### Fixes
- Check for updates no longer shows the stale cx error (UX-139)

### Other
- Merge pull request #289 from SSmale/fix/ux-139-update-cx
- Merge branch 'main' into fix/ux-139-update-cx

## 0.84.5 (2026-12-23)

### Fixes
- the Terminal button opens a machine floor's agent through its via (FA-083)

### Other
- Merge pull request #288 from SSmale/fix/fa-082-machine-floor-agents
- Merge branch 'main' into fix/fa-082-machine-floor-agents
- Merge remote-tracking branch 'origin/main' into fix/fa-082-machine-floor-agents

## 0.84.4 (2026-12-23)

### Other
- Merge pull request #287 from SSmale/ba/fa-082-roadmap
- FA-082 on the roadmap beside FA-081

## 0.84.3 (2026-12-23)

### Fixes
- the panel reads a machine floor's agents through its via, not the host hc (FA-082)

### Other
- Merge pull request #285 from SSmale/fix/fa-082-machine-floor-agents
- Merge remote-tracking branch 'origin/main' into HEAD
- Merge branch 'main' into fix/fa-082-machine-floor-agents

## 0.84.2 (2026-12-23)

### Other
- Merge pull request #286 from SSmale/docs/no-attribution
- no session links or co-author lines in commits or PR bodies

## 0.84.1 (2026-12-23)

### Other
- Merge pull request #284 from SSmale/qa/fa-075-077-checked
- Merge branch 'main' into qa/fa-075-077-checked
- FA-075, FA-076, FA-077 checked, done

## 0.84.0 (2026-12-23)

### Features
- merge rules: human approval, green CI and role approvals, with a per-floor option to drop the human (FA-077)

### Other
- Merge pull request #283 from SSmale/feat/fa-077-merge-rules
- Merge branch 'main' into feat/fa-077-merge-rules

## 0.83.0 (2026-12-23)

### Features
- Gitea PR review: line comments plus summary, human comments reach the dev, tag routing, no self-approval (FA-076)

### Fixes
- the timer polls every Gitea floor for human PR comments (FA-076)

### Other
- Merge pull request #282 from SSmale/feat/fa-076-gitea-review
- Merge branch 'main' into feat/fa-076-gitea-review
- files.md names poll-all (FA-076)

## 0.82.1 (2026-12-23)

### Fixes
- machine floors check only their forge's CLIs, get the local set-up, and say why they are not ready (FA-081)

### Other
- Merge pull request #281 from SSmale/feat/fa-081-machine-floor-ready
- merge main into feat/fa-081-machine-floor-ready
- FA-081 machine floors: readiness per forge, full set-up on add, reason on the card

## 0.82.0 (2026-12-23)

### Features
- Gitea floors keep tickets as issues the Board reads (FA-075)

### Other
- Merge pull request #280 from SSmale/feat/fa-075-gitea
- Merge branch 'main' into feat/fa-075-gitea

## 0.81.0 (2026-12-23)

### Features
- the three-node Docker demo under demo/nodes-demo/ (FA-073)

### Fixes
- demo node floor entry has a path and gitea:true; demo.sh downloads missing tarballs; tea download documented (FA-073)
- demo provisioning works without a gateway and makes its own Gitea token (FA-073)
- fetch-binaries downloads the Linux tarballs and checks sha256; QA evidence (FA-073)
- token check before any copy, README points to the demo, go test output shown (FA-073)
- demo provisioning refuses an admin token, README covers it, Go tests in the gate (FA-073)

### Other
- Merge pull request #279 from SSmale/qa/fa-073-nogateway-checked
- Merge branch 'main' into qa/fa-073-nogateway-checked
- FA-073 no-gateway provisioning checked, round trip proven (QA)
- README points to the demo (FA-073)

## 0.80.4 (2026-12-23)

### Other
- Merge pull request #278 from SSmale/ba/triage-closed
- Merge main into ba/triage-closed
- FA-080 in options V
- UX-136 fix: reload selects the lowest floor instead of the Building inbox

## 0.80.3 (2026-12-23)

### Fixes
- after a reload the inbox sends to the Building, not the lowest floor (UX-136)

### Other
- Merge pull request #277 from SSmale/fix/ux-136

## 0.80.2 (2026-12-23)

### Other
- Merge pull request #276 from SSmale/ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- merge main; renumber the node-floor ticket idea to FA-080 (FA-075 is Gitea tickets)
- FA-075 to FA-079 from the human's epic acceptance criteria; folded into FA-064, FA-073, FA-074

## 0.80.1 (2026-12-23)

### Other
- Merge pull request #275 from SSmale/feat/fa-072
- Merge branch 'main' into feat/fa-072
- ADR 0004, its screenshots, UPSTREAM-PROMPTS.md (FA-072)

## 0.80.0 (2026-12-23)

### Features
- a node floor shows tickets, roadmap, docs, meetings and spend like a local one (FA-074)

### Other
- Merge pull request #274 from SSmale/feat/fa-074
- Merge branch 'main' into feat/fa-074

## 0.79.0 (2026-12-23)

### Features
- auto-update from upstream, opt in, check/tell/apply (FA-071)

### Fixes
- update safety: no fetch when off, pinned commit, worktree merge, guarded list, undo checks (FA-071)

### Other
- Merge pull request #273 from SSmale/feat/fa-071
- Merge branch 'main' into feat/fa-071
- Merge branch 'main' into feat/fa-071

## 0.78.0 (2026-12-23)

### Features
- Codex agents as an option: CXR, CXS, CXT with their own sandbox (FA-070)

### Other
- Merge pull request #272 from SSmale/feat/fa-070
- Merge branch 'main' into feat/fa-070

## 0.77.0 (2026-12-23)

### Features
- small fixes: dropped-connection retry, notification, digest push false (FA-069)

### Other
- Merge pull request #271 from SSmale/feat/fa-069

## 0.76.0 (2026-12-23)

### Features
- Gitea and GitLab floors and local merge, opt in (FA-068)

### Other
- Merge pull request #270 from SSmale/feat/fa-068
- Merge branch 'main' into feat/fa-068

## 0.75.1 (2026-12-23)

### Other
- Merge pull request #269 from SSmale/ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- Next no longer names done tickets
- roadmap Now heading, UX-134 in options
- four backlog ideas in Future and options T

## 0.75.0 (2026-12-23)

### Features
- remote floors through hc and any number of devs (DEV, DEV2, DEV3, ...) (FA-067)

### Fixes
- quote node values, model lookup for DEV<n>, own desk per dev, wording (FA-067)

### Other
- Merge pull request #268 from SSmale/feat/fa-067-remote-floors
- Merge branch 'main' into feat/fa-067-remote-floors

## 0.74.1 (2026-12-23)

### Other
- Merge pull request #267 from SSmale/ba/comment-rule
- Merge branch 'main' into ba/comment-rule
- comment rule matches the building's wording and place
- comment rule for every floor: only essential comments
- park the new sprite tickets UX-129 to UX-133 until the sprite audit

## 0.74.0 (2026-12-23)

### Features
- model gateway option (gateway-env.sh, gateway_usage.py, no-remote-control) (FA-066)

### Other
- Merge pull request #266 from SSmale/feat/fa-066-gateway

## 0.73.2 (2026-12-23)

### Other
- Merge pull request #265 from SSmale/ba/triage-closed
- Merge main into ba/triage-closed
- FA-064 epic is P0: priority 1 on FA-064 to FA-074, first in Now
- roadmap drops UX-026 and UX-106 (done)

## 0.73.1 (2026-12-23)

### Other
- Merge pull request #263 from SSmale/mgr/land-ba-2
- Merge main into the art tickets
- UX-135 design sandbox window with dummy floors
- UX-131 roof used as is
- UX-134 dropped; art tickets read from the inbox, lanterns replace the sign lamp, roof as is
- tickets UX-133 art demo state and UX-134 sprite ids and names
- renumber the art tickets to UX-129 to UX-132 (UX-123 to UX-126 were taken)
- tickets UX-123 to UX-126 for the four new building art sheets

## 0.73.0 (2026-12-23)

### Features
- the Floor dropdown goes; the usage pane opens a Usage screen with tokens today (UX-122)

### Other
- Merge pull request #262 from SSmale/feat/ux-122-drop-floor-dropdown
- Merge branch 'main' into feat/ux-122-drop-floor-dropdown
- Merge branch 'main' into feat/ux-122-drop-floor-dropdown

## 0.72.7 (2026-12-23)

### Other
- Merge pull request #261 from SSmale/mgr/art-fit
- Merge branch 'main' into mgr/art-fit
- Merge branch 'main' into mgr/art-fit
- what does not fit in the new building art sheets

## 0.72.6 (2026-12-23)

### Other
- Merge pull request #260 from SSmale/mgr/land-art-tickets
- Merge branch 'main' into mgr/land-art-tickets
- art tickets UX-129 to UX-132

## 0.72.5 (2026-12-23)

### Other
- Merge pull request #259 from SSmale/mgr/ux121-done
- rerun CI (timing test flaked)
- Merge branch 'qa/ux-121-done' into mgr/ux121-done
- UX-121 status done
- UX-121 checked, done

## 0.72.4 (2026-12-23)

### Other
- Merge pull request #258 from SSmale/mgr/land-ui-audit
- UI audit tickets on the roadmap
- UI audit and cleanup tickets UX-123 to UX-128
- audit of duplicated panel buttons, with six cleanup tickets (UX-122 to UX-127)

## 0.72.3 (2026-12-23)

### Other
- Merge pull request #257 from SSmale/mgr/land-fa064-ready
- Merge branch 'ba/triage-closed' into mgr/land-fa064-ready
- FA-071 refined: check, tell, apply on a click, undo
- Merge branch 'ba/triage-closed' into mgr/land-fa064-ready
- bundle tickets ready after the human's OK on the safety files

## 0.72.2 (2026-12-23)

### Other
- Merge pull request #256 from SSmale/mgr/land-fa064
- Merge branch 'ba/triage-closed' into mgr/land-fa064
- FA-067 covers any number of devs, not only DEV2
- Merge main into the bundle tickets
- draft of the three safety files to show before the bundle is built; FA-066 ready
- tickets FA-066 to FA-074 land the remote floor bundle
- remote floors plan updated after reading the bundle
- plan for remote floors FA-064
- roadmap, UX-107 and FA-046 accepted and moved to Done
- draft ticket UX-122 drop the floor dropdown, tokens open the metrics
- draft ticket UX-121 the board is over 1 MB
- UX-120 covers the roof still off, with zoomed corner crops

## 0.72.1 (2026-12-23)

### Other
- Merge pull request #255 from SSmale/mgr/drift-ux121
- list UX-121 on the roadmap

## 0.72.0 (2026-12-23)

### Features
- reorder.py --demo moves and parks scratch tickets for QA (UX-121)

### Other
- Merge pull request #254 from SSmale/fix/ux-121-board-size
- Merge branch 'main' into fix/ux-121-board-size

## 0.71.2 (2026-12-23)

### Fixes
- the Board opens again, one small tickets file per floor (UX-121)

### Other
- Merge pull request #253 from SSmale/fix/ux-121-board-size
- Merge branch 'main' into fix/ux-121-board-size
- Merge branch 'main' into fix/ux-121-board-size

## 0.71.1 (2026-12-23)

### Other
- Merge pull request #249 from SSmale/ba/ux-120-ticket
- merge main into ba/ux-120-ticket
- UX-120 remove the CI red-pane override, panes keep agent status
- draft ticket UX-120 and the building view retro
- roadmap lists UX-119 next to UX-107
- UX-119 cut art is committed in the package
- UX-119 rewrite: state shown by the human's window panes, not tags
- UX-119 second round: roof band, marker offsets, squashed labels
- UX-119 name the fit faults from the screenshot
- UX-119 roof and base art are right, fix only the fit
- draft ticket UX-119 building view misaligned

## 0.71.0 (2026-12-23)

### Features
- report: --re takes any own-floor inbox file, blocked needs a way out, report lists what is unanswered

### Other
- Merge pull request #248 from SSmale/fix/fa-054-report-replies
- Merge branch 'main' into fix/fa-054-report-replies

## 0.70.3 (2026-12-23)

### Fixes
- panel: fit tower roof, panes, foundation and Building storey to the art (UX-119 round 2)

### Other
- Merge pull request #251 from SSmale/mgr/ux-119-merge
- Merge branch 'main' into mgr/ux-119-merge
- UX-119 round 2 checked, done
- one retro for the building view
- Merge remote-tracking branch 'origin/main' into mgr/ux-119-merge

## 0.70.2 (2026-12-23)

### Other
- Merge pull request #250 from SSmale/mgr/ux-119-round2
- retro on why the building view shipped wrong, and the drawn-work definition of done
- reopen UX-119 for round 2

## 0.70.1 (2026-12-23)

### Fixes
- panel: the building manager gets its own storey with window panes, roof above it, so cards and storeys line up (UX-119 round 5)

### Other
- Merge pull request #247 from SSmale/mgr/ux-119
- Merge branch 'main' into mgr/ux-119
- UX-119 round 5 checked

## 0.70.0 (2026-12-23)

### Features
- panel: window panes show a seat's state on its painted window; cut building art and panes ship in the package

### Fixes
- panel: a CI-red floor's wall is the red storey picture, with red panes
- panel: count badges sit on the sign's second line so the floor name keeps its full width
- panel: the building manager's lamp sits beside the Building name, not over the text
- panel: tower roof is the top, windows use the painted centres, red only on windows, labels clear
- panel: building tower pieces share one width and corner line

### Other
- Merge pull request #246 from SSmale/mgr/ux-119
- merge main into UX-119

## 0.69.2 (2026-12-23)

### Other
- Merge pull request #243 from SSmale/mgr/ux-107-done
- Merge branch 'main' into mgr/ux-107-done
- Merge branch 'main' into mgr/ux-107-done
- Merge branch 'main' into mgr/ux-107-done
- roadmap Next no longer lists done UX-026 and UX-106

## 0.69.1 (2026-12-23)

### Fixes
- panel: a reply typed in a message's reading box is kept through a reload

### Other
- Merge pull request #244 from SSmale/fix/ux-114
- Merge branch 'main' into fix/ux-114

## 0.69.0 (2026-12-23)

### Features
- report: --re takes any own-floor inbox file, blocked needs a way out, report lists what is unanswered

### Other
- Merge pull request #245 from SSmale/mgr/fa-054

## 0.68.0 (2026-12-23)

### Features
- panel: place the larger storey flush and use measured window centres
- panel: draw the larger storey when its pictures are on disk, else the original

### Other
- Merge pull request #242 from SSmale/mgr/ux-107-done
- Merge branch 'main' into mgr/ux-107-done
- UX-107 done (ux audit passed; art checked on the running checkout)
- list the larger storey pictures in files.md
- UX-107 built notes

## 0.67.0 (2026-12-23)

### Features
- gazette: each edition carries a fixed one-page summary; the phone digest reuses it

### Fixes
- gazette: shipped comes from tickets whose status became done in git, not from report text

### Other
- Merge pull request #241 from SSmale/mgr/fa-046-done
- FA-046 done (qa passed)
- FA-046 QA evidence

## 0.66.1 (2026-12-23)

### Other
- Merge pull request #240 from SSmale/ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- roadmap Now is UX-107 and FA-046

## 0.66.0 (2026-12-23)

### Features
- UX-026 manager notes page with a floor switch, a per-floor cap and starred notes

### Fixes
- manager notes page labels in Title Case

### Other
- Merge pull request #239 from SSmale/ux/UX-026-audit
- clean using.md (stray conflict markers on main, all features kept)
- resolve using.md merge
- Merge origin/main into ux/UX-026-audit
- UX-026 done (qa and ux passed)

## 0.65.0 (2026-12-23)

### Features
- UX-106 copy button for a command in a question or to-do

### Fixes
- a long command wraps in its row so Copy stays on screen

### Other
- Merge pull request #238 from SSmale/ux/UX-106-audit
- Merge branch 'main' into ux/UX-106-audit
- UX-106 done (qa and ux passed)

## 0.64.1 (2026-12-23)

### Other
- Merge pull request #237 from SSmale/ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- roadmap BL-166 done, Now is UX-106 and UX-026

## 0.64.0 (2026-12-23)

### Features
- guard: a manager may update its own pull request branches; prune_branches removes merged ones

### Other
- Merge pull request #236 from SSmale/mgr/update-branch
- Merge branch 'main' into mgr/update-branch

## 0.63.4 (2026-12-23)

### Other
- Merge pull request #235 from SSmale/ba/triage-closed-2
- Merge branch 'main' into ba/triage-closed-2
- FA-065 is not ready, status later

## 0.63.3 (2026-12-23)

### Other
- Merge pull request #234 from SSmale/ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- draft ticket FA-065 merge requests and issues as communication

## 0.63.2 (2026-12-23)

### Other
- Merge pull request #233 from SSmale/ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- draft tickets UX-116 to UX-118 from the powertools idea
- FA-064 not to be refined again

## 0.63.1 (2026-12-23)

### Other
- Merge pull request #232 from SSmale/qa/BL-166-checked
- Merge origin/main into qa/BL-166-checked
- BL-166 checked, done

## 0.63.0 (2026-12-23)

### Features
- BL-166 week-full banner demo command, desk answer/release tests
- BL-166 a full week holds every message and stops the timer

### Fixes
- week-full banner wraps in the narrow column, Title Case

### Other
- Merge pull request #231 from SSmale/feat/bl-166-week-full
- Merge branch 'main' into feat/bl-166-week-full

## 0.62.4 (2026-12-23)

### Other
- Merge pull request #230 from SSmale/ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- roadmap Now is BL-166
- FA-064 is being built elsewhere
- FA-064 remote trust question parked

## 0.62.3 (2026-12-23)

### Other
- Merge pull request #229 from SSmale/ba/triage-closed
- roadmap Now labels match the tickets
- Merge remote-tracking branch 'origin/main' into ba/triage-closed
- FA-064 on the roadmap under Future
- FA-064 floors on a remote machine (later)

## 0.62.2 (2026-12-22)

### Other
- Merge pull request #228 from SSmale/qa/UX-110-111-109
- UX-109, UX-110, UX-111 checked; fix conflict markers in UX-110

## 0.62.1 (2026-12-22)

### Other
- Merge pull request #227 from SSmale/ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- FA-059 also creates labels (BL-173 merged in)

## 0.62.0 (2026-12-22)

### Features
- FA-062 a GitLab floor's manager opens its own merge requests (open_mr), one guarded form

### Other
- Merge pull request #225 from SSmale/dev/FA-062
- merge main into dev/FA-062

## 0.61.0 (2026-12-22)

### Features
- UX-110 starring an answer keeps its reply; the break room item shows message and reply; breakroom-fit prints reply: yes|no

### Other
- Merge pull request #226 from SSmale/dev/UX-110
- Merge branch 'main' into dev/UX-110
- UX-110 criteria ticked with evidence
- merge main into dev/UX-110

## 0.60.13 (2026-12-22)

### Other
- Merge pull request #224 from SSmale/ba/triage-closed
- resolve roadmap merge
- merge main into ba/triage-closed
- FA-063 one shared token-making script
- FA-063 floor credentials also in 1Password
- FA-062 GitLab managers open their own merge request
- FA-061 refuse a duplicate to-do or question across floors
- FA-060 prune_branches removes ancestors of main
- FA-058 one GitLab token per floor
- FA-058 one bot GitLab user for all floors
- FA-059 ready, human OK'd the guard rule
- FA-059 community manager labels command
- FA-058 widened to every agent, priority 1, guard rules
- FA-058 glab token isolation for GitLab floors
- FA-057 public.py one-file publish guard
- UX-114 reply box saves, UX-115 reload banner on top

## 0.60.12 (2026-12-22)

### Other
- Merge pull request #223 from SSmale/ba/FA-062-glab-mr
- FA-062 GitLab managers open their own merge request

## 0.60.11 (2026-12-22)

### Other
- Merge pull request #222 from SSmale/mgr/tickets-fa060
- Merge branch 'main' into mgr/tickets-fa060
- FA-060 prune_branches removes ancestors of main

## 0.60.10 (2026-12-22)

### Other
- Merge pull request #221 from SSmale/qa/UX-112
- Merge branch 'main' into qa/UX-112
- UX-112 checked

## 0.60.9 (2026-12-22)

### Other
- Merge pull request #220 from SSmale/mgr/tickets-fa058b
- FA-058 one GitLab token per floor

## 0.60.8 (2026-12-22)

### Other
- Merge pull request #219 from SSmale/mgr/tickets-fa059
- FA-058 one bot GitLab user for all floors
- FA-059 ready, human OK'd the guard rule
- FA-059 community manager labels command

## 0.60.7 (2026-12-22)

### Other
- Merge pull request #218 from SSmale/mgr/tickets-fa058
- Merge branch 'main' into mgr/tickets-fa058
- FA-058 widened to every agent, priority 1, guard rules
- Merge branch 'main' into mgr/tickets-fa058
- FA-058 glab token isolation for GitLab floors

## 0.60.6 (2026-12-22)

### Fixes
- roles: local-only floors merge reviewed branches themselves

### Other
- Merge pull request #217 from SSmale/docs/local-only-merge

## 0.60.5 (2026-12-22)

### Other
- Merge pull request #216 from SSmale/mgr/tickets-ux114
- Merge branch 'main' into mgr/tickets-ux114
- FA-057 public.py one-file publish guard
- UX-114 reply box saves, UX-115 reload banner on top

## 0.60.4 (2026-12-22)

### Other
- Merge pull request #215 from SSmale/ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- UX-113 chat jump fix; FA-056 Stop hook ready with the human's OK
- FA-054, FA-055 and idea FA-056 for unanswered messages and unflagged blockers

## 0.60.3 (2026-12-22)

### Other
- Merge pull request #214 from SSmale/mgr/wording-leaks
- remove wording that names a personal tool

## 0.60.2 (2026-12-22)

### Other
- Merge pull request #213 from SSmale/res/unanswered-research
- Merge branch 'main' into res/unanswered-research
- research on preventing unanswered messages and unflagged blockers
- research on alerting for community drafts

## 0.60.1 (2026-12-22)

### Other
- Merge pull request #212 from SSmale/ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- UX-095 Close removes the waiting message from the list
- refine FA-053 idle floor nudge
- UX-095 covers Escalate and Close on a waiting message

## 0.60.0 (2026-12-22)

### Features
- UX-112 waiting drafts alert on their own: a badge on the floor, a count on Drafts, a line in the digest

### Other
- Merge pull request #211 from SSmale/dev/UX-112
- merge main into dev/UX-112

## 0.59.3 (2026-12-22)

### Other
- Merge pull request #210 from SSmale/ba/triage-closed
- Merge remote-tracking branch 'origin/ba/triage-closed' into mgr/m210
- UX-096 to-do as a title line, no Read button
- Merge branch 'main' into ba/triage-closed
- refine FA-052, one permit answer is the whole merge approval

## 0.59.2 (2026-12-22)

### Other
- Merge pull request #208 from SSmale/ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- Merge branch 'main' into ba/triage-closed
- draft FA-052 one click to allow a merge
- refine FA-051 triage of closed items

## 0.59.1 (2026-12-22)

### Other
- Merge pull request #209 from SSmale/ba/roadmap-roll
- Merge branch 'main' into ba/roadmap-roll
- roadmap rolls on, quieter inbox accepted

## 0.59.0 (2026-12-22)

### Features
- UX-111 the Drafts screen shows the issue or pull request as a link you can open

### Other
- Merge pull request #207 from SSmale/dev/UX-111
- merge main into dev/UX-111

## 0.58.2 (2026-12-22)

### Other
- Merge pull request #206 from SSmale/ba/backlog-audit
- backlog audit, ticket statuses and roadmap match main

## 0.58.1 (2026-12-22)

### Other
- Merge pull request #205 from SSmale/ba/refine-tickets
- merge main into ba/refine-tickets
- refine UX-112 draft alerting
- refine UX-111 drafts show the issue as a link
- refine UX-110 star keeps the reply
- FA-050 plan review ready, folding in the manager's suggestions
- draft FA-050 plan review, our own version
- refine UX-109 break room item opens whole
- UX-107 note the support webp is static
- refine UX-107 larger floor and UX-108 break room door
- refine UX-106 copy command from panel
- refine BL-166 week-full stops everything

## 0.58.0 (2026-12-22)

### Features
- UX-105 failure notes stay until closed (red, with a x button); success notes clear after 5 seconds

### Fixes
- UX-105 restarted note template had a stray bracket

### Other
- Merge pull request #204 from SSmale/dev/UX-105

## 0.57.0 (2026-12-22)

### Features
- UX-109 a break room item opens whole, with Back; breakroom-back and breakroom-fit commands

### Fixes
- break room reference links get full paths and linkTo guards a null path

### Other
- Merge pull request #203 from SSmale/dev/UX-109
- Merge branch 'main' into dev/UX-109

## 0.56.1 (2026-12-22)

### Other
- Merge pull request #202 from SSmale/qa/check-ux-098-fa-042
- Merge branch 'main' into qa/check-ux-098-fa-042
- UX-098, UX-099, UX-100 status done
- UX-098, UX-099, UX-100 tried by hand and done
- QA checks for UX-092, UX-098, UX-099, UX-100, FA-042

## 0.56.0 (2026-12-22)

### Features
- ages-sample command and tests for the age and first-seen time
- questions and to-dos show how long they have waited

### Fixes
- darker amber age for contrast, ageOf comment placed with its helper

### Other
- Merge pull request #201 from SSmale/ux/UX-104-audit
- Merge branch 'main' into ux/UX-104-audit

## 0.55.1 (2026-12-22)

### Other
- Merge pull request #199 from SSmale/ba/public-layout-refresh
- Merge branch 'main' into ba/public-layout-refresh
- Merge branch 'main' into ba/public-layout-refresh
- refresh the public herdr-layout mod (break room, COMM sprites) and add the break room props

## 0.55.0 (2026-12-22)

### Features
- add the gazette shot to shots.py
- draw a gazette edition as one fixed page

### Fixes
- gazette page labels in Title Case, larger section heads

### Other
- Merge pull request #200 from SSmale/ux/one-page-gazette
- Merge branch 'main' into ux/one-page-gazette
- Merge branch 'main' into ux/one-page-gazette

## 0.54.2 (2026-12-22)

### Other
- Merge pull request #198 from SSmale/ba/stuck-escalation
- Merge branch 'main' into ba/stuck-escalation
- Merge branch 'main' into ba/stuck-escalation
- a stuck agent asks its floor manager, a stuck floor manager the building manager

## 0.54.1 (2026-12-22)

### Other
- Merge pull request #197 from SSmale/ba/FA-043-gazette-page
- ticket FA-046, the gazette edition as one fixed page

## 0.54.0 (2026-12-22)

### Features
- chat-type reads its text back from the box and chat-height draws the panel short (UX-100)
- chat-type fills the chat box without sending and chat-below shows New messages (UX-100)

### Fixes
- chat-height and chat-type are documented as one quoted word, a bare one says so, the box shrinks on a short panel and the sizes refresh (UX-100)
- drop a test line that the generic chat- pattern contradicts (UX-100)
- the chat is a column bounded by the window, and chat-fit proves it (UX-100)
- the chat panel keeps its header and Send on screen at any pane height (UX-100)

### Other
- Merge pull request #196 from SSmale/dev/UX-100
- Merge branch 'main' into dev/UX-100
- the chat-type, chat-below and chat-height commands in using.md (UX-100)

## 0.53.3 (2026-12-22)

### Fixes
- the chat jump no longer leaves a dangling else, and a test parses the panel scripts (UX-099)
- opening a chat keeps asking for the jump to the newest message until the view is there (UX-099)

### Other
- Merge pull request #195 from SSmale/dev/UX-099
- Merge branch 'main' into dev/UX-099

## 0.53.2 (2026-12-22)

### Fixes
- a press on a button inside a clickable row no longer fires the row (UX-092)

### Other
- Merge pull request #194 from SSmale/dev/UX-092
- Merge branch 'main' into dev/UX-092

## 0.53.1 (2026-12-21)

### Fixes
- the Reload button saves drafts, writes by:button and reloads the panel itself (UX-098)

### Other
- Merge pull request #193 from SSmale/dev/UX-098

## 0.53.0 (2026-12-21)

### Features
- tickets, manager notes and tokens move into one folded Floor section (UX-052)

### Other
- Merge pull request #192 from SSmale/qa/ux-052
- merge main into qa/ux-052
- QA moves UX-052 to done

## 0.52.0 (2026-12-21)

### Features
- your own answers leave the Messages list once their reply says nothing new; History keeps them (UX-051)

### Fixes
- the reply badge counts only listed messages (UX-051)

### Other
- Merge pull request #191 from SSmale/qa/ux-051
- Merge branch 'main' into qa/ux-051
- QA moves UX-051 to done

## 0.51.2 (2026-12-21)

### Other
- Merge pull request #190 from SSmale/ba/roadmap-now-quiet-inbox
- Merge branch 'ba/roadmap-now-quiet-inbox' into mgr/roadmap-e
- Merge remote-tracking branch 'origin/main' into ba/roadmap-now-quiet-inbox
- UX-104 and UX-105 ready
- Merge branch 'main' into ba/roadmap-now-quiet-inbox
- Next is not lose or miss things (UX-104, UX-105)
- roadmap moves the quieter inbox to Now; settings and break room done

## 0.51.1 (2026-12-21)

### Other
- Merge pull request #189 from SSmale/qa/ux-049
- UX-049 status done
- QA moves UX-049 to done

## 0.51.0 (2026-12-21)

### Features
- herdr-app do commands for the Messages fold and lines (UX-049)
- Messages is one line each and folds, Needs support shows only when it has something (UX-049)

### Other
- Merge pull request #188 from SSmale/dev/UX-049
- Merge branch 'main' into dev/UX-049
- messages line, fold and side order; UX-049 to review

## 0.50.3 (2026-12-21)

### Other
- Merge pull request #187 from SSmale/qa/ux-041-066-091
- QA moves UX-041, UX-066, UX-091 to done

## 0.50.2 (2026-12-21)

### Other
- Merge pull request #186 from SSmale/ba/ux-desk-sprites
- Merge branch 'main' into ba/ux-desk-sprites
- list UX-093 to UX-098 and FA-042 on the roadmap and options

## 0.50.1 (2026-12-21)

### Other
- Merge pull request #185 from SSmale/ba/ux-desk-sprites
- gateway wrapper is FA-045 in FA-043 and the roadmap
- merge origin/main; gateway wrapper ticket becomes FA-045 (FA-042 taken on main)
- UX-098 reported again, header Reload still does nothing
- plan review before build as a Future idea
- remote herdr instances as a Future idea
- UX-019 ready, UX-101 tool check, UX-102 gazette times, gazette rethink as idea
- UX-098 panel reloads itself, by:button as fallback
- UX-099 chat scroll on open, UX-100 chat taller than the pane
- UX-098 Reload button must write by button
- UX-097 animated typing dev at a working desk
- UX-095 escalate button, UX-096 to-do opens the dialog
- FA-042, FA-043, FA-044 gateway launcher, usage and remote-control opt-out
- GitLab as default forge, idea only, in options and Future
- UX-094 new and updated marks on needs you and to-do
- UX-093 click off a dialog to close it and open what was clicked
- Merge branch 'main' into ba/ux-desk-sprites
- UX-092 Send now must not open the dialog

## 0.50.0 (2026-12-21)

### Features
- mint the community GitHub App token from the app's key so Send never meets an expired one (FA-042)

### Other
- Merge pull request #184 from SSmale/dev/FA-042
- Merge branch 'main' into dev/FA-042
- put the mint tests above the main guard and let _fetch survive a non-object reply (FA-042)

## 0.49.1 (2026-12-21)

### Other
- Merge pull request #183 from SSmale/chore/nvmrc-node-26
- Merge branch 'main' into chore/nvmrc-node-26
- pin Node 26.15.1 in .nvmrc, needed by the tests

## 0.49.0 (2026-12-21)

### Features
- break room with Settings door, reference links and starred answers and reports kept on this machine (UX-066)

### Fixes
- load pins at start so the Star button shows the true state; pin Open/Shorten no longer reads as the room's Close (UX-066 audit)

### Other
- Merge pull request #182 from SSmale/ux/UX-066-audit

## 0.48.0 (2026-12-21)

### Features
- Settings page edits pace, weight, weekly max, head start and a timed weekly ignore (UX-041)

### Other
- Merge pull request #181 from SSmale/dev/UX-041
- Merge origin/main into dev/UX-041
- put historyView's comment back above it (UX-041 audit)

## 0.47.3 (2026-12-21)

### Other
- Merge pull request #180 from SSmale/ba/ux-desk-sprites
- UX-049, UX-051, UX-052 ready with the human's answers
- refine UX-049, UX-051, UX-052 as Next: a quieter inbox
- Merge branch 'main' into ba/ux-desk-sprites
- option B is already built
- accept messages increment, break room with settings is Now
- list UX-091 on the roadmap
- UX-091 squashed send button
- refine UX-026 manager notes with the human's six answers

## 0.47.2 (2026-12-21)

### Other
- Merge pull request #179 from SSmale/chore/nvmrc
- Merge branch 'main' into chore/nvmrc
- add .nvmrc pinning Node 22

## 0.47.1 (2026-12-21)

### Fixes
- send button label uses truncate, an API the panel already uses, so a narrow panel ends it in an ellipsis (UX-091 audit)

### Other
- Merge pull request #178 from SSmale/ux/UX-091-audit
- Merge branch 'main' into ux/UX-091-audit

## 0.47.0 (2026-12-21)

### Features
- factory.send-button-<floor> reports the send button's label and fit (UX-091)

### Fixes
- send button keeps its label on one line with padding (UX-091)

### Other
- Merge pull request #177 from SSmale/dev/UX-091

## 0.46.1 (2026-12-21)

### Other
- Merge pull request #176 from SSmale/qa/done-batch
- QA moves UX-069, UX-064, UX-068, UX-065, FA-031, FA-034, FA-037 to done

## 0.46.0 (2026-12-21)

### Features
- factory.answer-outdated presses the answer box's Out of date (UX-065)
- mark a question out of date, logged with its age (UX-065)

### Fixes
- answer dialog buttons wrap now that Out of date joined them (UX-065 audit)

### Other
- Merge pull request #175 from SSmale/dev/UX-065

## 0.45.0 (2026-12-21)

### Features
- cancel or follow up on a queued message, with 10-second Undo (UX-068)

### Fixes
- held-message buttons on their own row, Follow up keeps typed text, count skips cancelled (UX-068 audit)

### Other
- Merge pull request #174 from SSmale/ux/UX-068-audit

## 0.44.0 (2026-12-21)

### Features
- send as snailmail from the floor box and answer dialog (UX-064)

### Fixes
- Send later toggle under the button, answer dialog reachable by command (UX-064)
- snailmail note in the answer dialog; one mailbox tag, not HELD on every queued message (UX-064 audit)

### Other
- Merge pull request #173 from SSmale/dev/UX-064

## 0.43.19 (2026-12-20)

### Other
- Merge pull request #171 from SSmale/ba/ux-desk-sprites
- Merge remote-tracking branch 'origin/main' into HEAD
- every Claude-specific piece with what it does, why and what replaces it
- install guide, providers, models and extending pages

## 0.43.18 (2026-12-20)

### Other
- Merge pull request #170 from SSmale/ba/ux-desk-sprites
- Merge branch 'main' into ba/ux-desk-sprites
- FA-041 usage tracker seam and where to change things

## 0.43.17 (2026-12-20)

### Other
- Merge pull request #169 from SSmale/ba/ux-desk-sprites
- Merge branch 'main' into ba/ux-desk-sprites
- options L and FA-039, FA-040 for provider-neutral docs

## 0.43.16 (2026-12-20)

### Other
- Merge pull request #168 from SSmale/dev/FA-037
- Merge branch 'main' into dev/FA-037
- fix what the install trial tripped on; FA-037 in review
- install guide for an agent, and docs match where files live

## 0.43.15 (2026-12-20)

### Other
- Merge pull request #167 from SSmale/ba/ux-desk-sprites
- Merge branch 'main' into ba/ux-desk-sprites
- FA-038 self-ignoring my folder (option C picked)

## 0.43.14 (2026-12-20)

### Other
- Merge pull request #166 from SSmale/ba/ux-desk-sprites
- Merge branch 'main' into ba/ux-desk-sprites
- FA-037 install guide for an agent
- options for where an instance's own files live

## 0.43.13 (2026-12-20)

### Other
- Merge pull request #165 from SSmale/ba/ux-desk-sprites
- Merge branch 'main' into ba/ux-desk-sprites
- UX-090 check new files are not already in the repo

## 0.43.12 (2026-12-20)

### Other
- Merge pull request #164 from SSmale/ba/ux-desk-sprites
- Merge branch 'main' into ba/ux-desk-sprites
- FA-036 manager keeps the human's checkout clean

## 0.43.11 (2026-12-20)

### Other
- Merge pull request #163 from SSmale/ba/ux-desk-sprites
- roadmap date
- UX-090 new manager, BA and developer desk sprites

## 0.43.10 (2026-12-20)

### Fixes
- sprite test finds the mod in either folder and reads hit.js

### Other
- Merge pull request #162 from SSmale/fix/ux-089-sprite-fix2
- Merge branch 'main' into fix/ux-089-sprite-fix2

## 0.43.9 (2026-12-20)

### Other
- Merge pull request #161 from SSmale/fix/ux-089-sprite-sizes
- Merge branch 'main' into fix/ux-089-sprite-sizes
- desk sprite sizes are consistent; UX-089 findings

## 0.43.8 (2026-12-20)

### Fixes
- store the app token from the clipboard; check warns on a 128-character token

### Other
- Merge pull request #160 from SSmale/fix/FA-034-token-128
- Merge branch 'main' into fix/FA-034-token-128

## 0.43.7 (2026-12-20)

### Fixes
- a relative path that is no file is refused once and shown as plain text

### Other
- Merge pull request #159 from SSmale/dev/FA-033

## 0.43.6 (2026-12-19)

### Other
- Merge pull request #158 from SSmale/ba/ux-sprite-sizes
- UX-089 investigate sprite sizes

## 0.43.5 (2026-12-19)

### Other
- Merge pull request #157 from SSmale/ba/fa-app-token-mint
- FA-035 mint the community manager app token at Send time

## 0.43.4 (2026-12-19)

### Other
- Merge pull request #156 from SSmale/ba/fa-token-128
- Merge branch 'main' into ba/fa-token-128
- FA-034 app token saved whole, not cut at 128 characters

## 0.43.3 (2026-12-19)

### Other
- Merge pull request #155 from SSmale/ba/fa-path-link
- FA-033 unresolvable paths are plain text, not a null link

## 0.43.2 (2026-12-19)

### Other
- Merge pull request #154 from SSmale/ba/roadmap-cm-done
- community manager accepted, FA-020, 022, 028, 029 done

## 0.43.1 (2026-12-19)

### Other
- Merge pull request #153 from SSmale/docs/app-token
- Merge branch 'main' into docs/app-token
- how to make the GitHub App installation token

## 0.43.0 (2026-12-19)

### Features
- NEEDS YOU count opens the questions as a stack with previous and next

### Fixes
- dismissing in the answer stack opens the next question

### Other
- Merge pull request #152 from SSmale/dev/UX-069
- Merge branch 'main' into dev/UX-069

## 0.42.3 (2026-12-19)

### Other
- Merge pull request #151 from SSmale/ba/roadmap-demo
- Next is the break room with settings, UX-041 and UX-066 ready
- roadmap Now is the messages cluster; small-wins demo accepted

## 0.42.2 (2026-12-19)

### Other
- Merge pull request #150 from SSmale/ba/roadmap-fa032
- roadmap lists FA-032 under Future

## 0.42.1 (2026-12-19)

### Other
- Merge pull request #149 from SSmale/ba/roadmap-next-now
- FA-032 branch prune script ticket
- roadmap lists FA-031, UX-088 done
- merge origin/main into ba/roadmap-next-now
- FA-030 ready, the human approved the wording change
- FA-030 clearer glab merge refusal, waits for the human's OK

## 0.42.0 (2026-12-19)

### Features
- FA-031 interviewer may edit the floor's product page without asking (permission change, needs the human's OK)
- FA-031 proxy product owner, a product page and decisions log per floor

### Other
- Merge pull request #148 from SSmale/feat/fa-031-proxy-po
- Merge remote-tracking branch 'origin/main' into mgr/fa-031-update
- FA-031 adds a no-re-ask check
- FA-031 proxy product owner ticket

## 0.41.5 (2026-12-19)

### Other
- Merge pull request #147 from SSmale/qa/ux-088
- UX-088 checked, done

## 0.41.4 (2026-12-19)

### Other
- Merge pull request #146 from SSmale/qa/fa-028
- Merge branch 'main' into qa/fa-028
- QA FA-029 checked, real post to human
- FA-028 status human
- QA FA-028 checked, real post to human

## 0.41.3 (2026-12-19)

### Fixes
- FA-030 the merge refusal names no pipe or redirect and no --yes/-y

### Other
- Merge pull request #145 from SSmale/fix/fa-030-merge-message
- merge main into fix/fa-030-merge-message

## 0.41.2 (2026-12-19)

### Other
- Merge pull request #144 from SSmale/ba/roadmap-next-now
- merge origin/main into ba/roadmap-next-now
- roadmap Now lists UX-088
- messages cluster ready in Next, UX-066 answers recorded
- UX-088 priority 1, fix bugs rank high
- UX-088 fix ticket, gazette cannot be marked read

## 0.41.1 (2026-12-19)

### Fixes
- UX-088 Mark as read did nothing: a second markRead method replaced the gazette one; rename it markSeen, show a failed mark
- UX-088 a gazette marked read stays read when a slower refresh lands, and a failed mark shows

### Other
- Merge pull request #143 from SSmale/ux/ux-088-audit

## 0.41.0 (2026-12-19)

### Features
- FA-029 community.py check, GitHub App setup steps, ticket in review

### Other
- Merge pull request #142 from SSmale/feat/fa-029-app-token
- Merge branch 'main' into feat/fa-029-app-token
- FA-029 rights say comment and labels; token wording says what the guard really does
- FA-029 the app may comment and add labels, not merge, close or change code

## 0.40.0 (2026-12-19)

### Features
- FA-028 Drafts screen and Send button for community manager drafts

### Fixes
- FA-028 merge ux audit, community.py runs under python3 -I
- FA-028 send only the reply shown, move before posting, never follow redirects
- FA-028 Send asks to confirm, only the sent draft shows Sending, Posted note survives reload

### Other
- Merge pull request #141 from SSmale/feat/fa-028-send-button
- Merge branch 'main' into feat/fa-028-send-button

## 0.39.2 (2026-12-19)

### Other
- Merge pull request #140 from SSmale/ba/roadmap-next-now
- roadmap Now lists FA-028 and FA-029; FA-029 rights match the decision

## 0.39.1 (2026-12-19)

### Other
- Merge pull request #139 from SSmale/qa/fa-020-022
- QA FA-020, FA-022 checked, rest to human

## 0.39.0 (2026-12-19)

### Features
- FA-022 community manager sprites, ticket in review
- FA-022 draw the community manager (CM) with the COMM sprites
- FA-020 Community manager role, opt-in per floor, drafts only

### Fixes
- FA-020 drafts only without labels, valid status, follow-up tickets FA-028 and FA-029

### Other
- Merge pull request #138 from SSmale/feat/fa-022-community-sprites

## 0.38.3 (2026-12-19)

### Other
- Merge pull request #136 from SSmale/ba/roadmap-next-now
- roadmap Now = community manager; Future and options list the missing tickets

## 0.38.2 (2026-12-19)

### Other
- Merge pull request #135 from SSmale/qa/index-fix-ux-023-059-060-072
- ticket files UX-023, UX-059, UX-060, UX-072 status done
- ticket index shows UX-023, UX-059, UX-060, UX-072 done

## 0.38.1 (2026-12-19)

### Other
- Merge pull request #134 from SSmale/qa/close-ux-072-023-059-060
- QA UX-072, UX-023, UX-059, UX-060 checked, done

## 0.38.0 (2026-12-19)

### Features
- UX-060 Comment on a ticket opens the message box to the floor's analyst

### Other
- Merge pull request #133 from SSmale/feat/ux-060-ticket-comment
- Merge branch 'main' into feat/ux-060-ticket-comment

## 0.37.0 (2026-12-19)

### Features
- UX-008 factory.reader-seen presses Mark as read in the reading dialog
- panel: reply to an agent's reply from the reading dialog (UX-008)

### Fixes
- UX-008 keep the old message listed until the reply is sent, restore the docs link handler

### Other
- Merge pull request #132 from SSmale/feat/ux-008-reply-dialog
- Merge branch 'main' into feat/ux-008-reply-dialog
- QA UX-008 checked, two defects

## 0.36.0 (2026-12-19)

### Features
- UX-059 show the panel's version in the header with a Changelog button

### Other
- Merge pull request #131 from SSmale/feat/ux-059-version
- Merge branch 'main' into feat/ux-059-version

## 0.35.0 (2026-12-19)

### Features
- UX-023 keep an agent's chat on this machine so it survives /clear

### Other
- Merge pull request #130 from SSmale/feat/ux-023-chat-keep

## 0.34.0 (2026-12-18)

### Features
- UX-072 show full role names wherever a person reads a role

### Fixes
- UX-072 widen the desk and meeting-room name tags so full role names fit on one line
- UX-072 capitalise full role names at the start of a label, name the building staff codes

### Other
- Merge pull request #129 from SSmale/feat/ux-072-role-names

## 0.33.4 (2026-12-18)

### Other
- Merge pull request #127 from SSmale/ba/ux-081-gazette-sections
- Merge branch 'main' into ba/ux-081-gazette-sections
- UX-072 full role names ready at the top of Now; buttons split to UX-087
- ideas UX-084 to UX-086, track button joins UX-066
- FA-020 scope matches the decided label right
- FA-020 and FA-022 ready from the human's earlier answers

## 0.33.3 (2026-12-18)

### Other
- Merge pull request #126 from SSmale/ba/ux-081-gazette-sections
- Merge branch 'main' into ba/ux-081-gazette-sections
- Merge branch 'main' into ba/ux-081-gazette-sections
- FA-027 approved, taken answers reviewed in the newspaper
- UX-083 newspaper on the building view
- UX-050 setting and clock recorded
- UX-050 nudge rules recorded
- UX-050 what counts as a reply
- UX-048 build bar and UX-050 check-first recorded
- UX-082 floors feed a section into the newspaper (BL-162)

## 0.33.2 (2026-12-18)

### Other
- Merge pull request #125 from SSmale/qa/checked-tickets
- Merge branch 'main' into qa/checked-tickets
- QA UX-070 live test-button evidence
- QA UX-070 test-button run, panel needs reload
- Merge branch 'main' into qa/checked-tickets
- QA UX-070 live button-state run

## 0.33.1 (2026-12-18)

### Other
- Merge pull request #124 from SSmale/ba/roadmap-increment
- roadmap no longer lists done tickets
- ticket priorities and refine status for the new increment
- roadmap Now = UX-023, 059, 008, 060; Next = FA-020, FA-022

## 0.33.0 (2026-12-18)

### Features
- UX-070 test-only slow and failing buttons for herdr-app do

### Other
- Merge pull request #123 from SSmale/feat/ux-070-test-buttons
- Merge branch 'main' into feat/ux-070-test-buttons

## 0.32.7 (2026-12-18)

### Other
- Merge pull request #121 from SSmale/qa/checked-tickets
- Merge branch 'main' into qa/checked-tickets
- Merge remote-tracking branch 'origin/main' into sync-qa
- Merge branch 'main' into qa/checked-tickets
- QA checked UX-075 live (park, down); done
- QA checked UX-078 live; done
- merge main
- QA checked UX-033 live; mock-up match to human
- UX-075 to human
- QA checked UX-075 live; Park and Up/Down presses to human
- UX-033 to human
- QA checked UX-046, UX-028, FA-021, UX-080; UX-033 to human

## 0.32.6 (2026-12-18)

### Other
- Merge pull request #116 from SSmale/feat/ux-033-newspaper
- Merge branch 'main' into feat/ux-033-newspaper
- Merge branch 'main' into feat/ux-033-newspaper
- Merge remote-tracking branch 'origin/main' into sync-feat-ux-033-newspaper
- UX-033 tick mock-up criterion

## 0.32.5 (2026-12-18)

### Other
- Merge pull request #114 from SSmale/ba/roadmap-drift
- Merge branch 'main' into ba/roadmap-drift
- Merge remote-tracking branch 'origin/main' into sync-ba-roadmap-drift
- roadmap drops done tickets, refreshes Now status

## 0.32.4 (2026-12-18)

### Other
- Merge pull request #100 from SSmale/docs/theming
- Merge remote-tracking branch 'origin/main' into sync-docs-theming
- link theming.md from README and files.md
- how to theme the panel (not pluggable yet)

## 0.32.3 (2026-12-18)

### Fixes
- UX-078 show each ticket's status in Title Case

### Other
- Merge pull request #122 from SSmale/fix/ux-078-title-case

## 0.32.2 (2026-12-18)

### Fixes
- UX-075 show Docs as plain text with headings kept

### Other
- Merge pull request #120 from SSmale/fix/ux-075-docs-plain

## 0.32.1 (2026-12-18)

### Fixes
- UX-075 give the Docs view's markdown a fixed height so a long document is drawn

### Other
- Merge pull request #119 from SSmale/fix/ux-075-docs-blank

## 0.32.0 (2026-12-18)

### Features
- UX-075 one tickets screen per floor with Workflow, Backlog and Docs, and Park as later

### Other
- Merge pull request #118 from SSmale/feat/ux-075-tickets-screen

## 0.31.2 (2026-12-18)

### Fixes
- UX-033 equal-width gazette columns, strip list markers and cap long headlines and asks

### Other
- Merge pull request #117 from SSmale/fix/ux-033-real-data

## 0.31.1 (2026-12-18)

### Fixes
- UX-033 keep the gazette's fold visible when another view covers the paper, add a Later edition button

### Other
- Merge pull request #115 from SSmale/ux/ux-033-audit
- Merge remote-tracking branch 'origin/main' into HEAD
- UX-033 name the later-edition command and test it

## 0.31.0 (2026-12-18)

### Features
- UX-033 digests become newspaper editions kept until marked read, with minimise

### Fixes
- UX-033 top-align the paper's columns, read the edition day in local time and name the date
- UX-033 gazette columns match the mock-up: no rule above a column's first story, middle column holds three

### Other
- Merge pull request #113 from SSmale/feat/ux-033-newspaper

## 0.30.0 (2026-12-18)

### Features
- UX-080 log permission prompts with a read-only Notification hook and count them

### Other
- Merge pull request #112 from SSmale/feat/ux-080-prompts
- Merge remote-tracking branch 'origin/main' into mgr/ux-080-sync

## 0.29.5 (2026-12-18)

### Other
- Merge pull request #111 from SSmale/qa/ux-063-checked
- UX-063 checked live, status done

## 0.29.4 (2026-12-18)

### Fixes
- UX-063 Show tool calls opens the newest 5 runs and 150 rows at most, a call line is cut before any regex

### Other
- Merge pull request #110 from SSmale/fix/ux-063-bound

## 0.29.3 (2026-12-18)

### Fixes
- UX-063 a chat draws at most 20 open results and 200 lines of one, folding never splits a long result

### Other
- Merge pull request #109 from SSmale/fix/ux-063-rows

## 0.29.2 (2026-12-18)

### Fixes
- UX-063 an open run draws one plain line per call, results only on Show, 30 calls until Show more

### Other
- Merge pull request #108 from SSmale/fix/ux-063-cheap

## 0.29.1 (2026-12-18)

### Fixes
- UX-063 open runs of tool calls are rows of the chat list, not a column inside a row

### Other
- Merge pull request #107 from SSmale/fix/ux-063-render
- Merge remote-tracking branch 'origin/main' into mgr/ux-063-sync

## 0.29.0 (2026-12-18)

### Features
- UX-063 tool calls fold into one row per run in the chat

### Other
- Merge pull request #106 from SSmale/feat/ux-063-fold-tools
- FA-026 point docs at docs/tickets/ and say the floor merges its own branch

## 0.28.2 (2026-12-18)

### Fixes
- UX-070 the send do commands press through the shared button handler

### Other
- Merge pull request #103 from SSmale/fix/ux-070-button-state
- merge main into fix/ux-070-button-state

## 0.28.1 (2026-12-18)

### Other
- Merge pull request #102 from SSmale/qa/ux-062-checked
- Merge remote-tracking branch 'origin/main' into HEAD
- UX-062 tester run: criteria checked, live panel check pending

## 0.28.0 (2026-12-18)

### Features
- UX-062 the chat shows every session of an agent in one history, with Load earlier

### Fixes
- UX-062 Load earlier shows the working state while it loads

### Other
- Merge pull request #99 from SSmale/feat/ux-062-chat-history
- merge main into feat/ux-062-chat-history

## 0.27.5 (2026-12-18)

### Other
- Merge pull request #87 from SSmale/fix/ux-046-move-result
- Merge remote-tracking branch 'origin/main' into HEAD
- Merge remote-tracking branch 'origin/main' into HEAD
- Merge remote-tracking branch 'origin/main' into HEAD
- herdr-app command-reply issue is posted

## 0.27.4 (2026-12-18)

### Other
- Merge pull request #98 from SSmale/qa/ux-070-076-check
- Merge remote-tracking branch 'origin/main' into HEAD
- Merge remote-tracking branch 'origin/main' into HEAD
- UX-070 re-checked on v0.27.1, criterion 4 now passes; needs human eyes
- merge main into qa/ux-070-076-check
- UX-076 checked and done; UX-070 criterion 4 (30 s no reply) missing

## 0.27.3 (2026-12-18)

### Other
- Merge pull request #96 from SSmale/ba/fa-026-roadmap
- Merge remote-tracking branch 'origin/main' into HEAD
- roadmap matches what is merged
- Merge branch 'main' into ba/fa-026-roadmap
- roadmap lists FA-026

## 0.27.2 (2026-12-18)

### Fixes
- UX-070 button-state command is parsed and copies only the look
- UX-070 factory.button-state-<id> reports a button's look (idle, pressed, working, failed)

### Other
- Merge pull request #101 from SSmale/fix/ux-070-button-state

## 0.27.1 (2026-12-16)

### Fixes
- UX-070 a button still working after 30 s shows no reply in red and unlocks

### Other
- Merge pull request #97 from SSmale/fix/ux-070-unlock
- merge main into fix/ux-070-unlock

## 0.27.0 (2026-12-16)

### Features
- UX-076 panel messages are queued by default and delivered as one batch per agent

### Other
- Merge pull request #95 from SSmale/feat/ux-076-queue-panel
- merge main into feat/ux-076-queue-panel

## 0.26.2 (2026-12-16)

### Other
- Merge pull request #94 from SSmale/ba/b-now
- UX-057 done (demo accepted)
- roadmap, Now is undo, button feedback and queued messages; UX-057 done
- merge main
- roadmap, UX-079 line corrected
- merge main, roadmap status after v0.25.0
- roadmap, trust 2 of 4 is Now
- UX-070 failure and timeout behaviour recorded
- UX-071, UX-070 answers recorded
- roadmap, time savers UX-062, UX-063, UX-033 after trust
- UX-076 batch format confirmed
- UX-076 next-sweep-only confirmed
- UX-076 queue includes answers, confirmed
- UX-076 queue-by-default confirmed
- UX-075 Docs subview shows file text in the panel
- UX-075 adds a Park as later button
- UX-075 shows all 8 workflow lanes, confirmed
- UX-075 adds an All floors choice in the picker
- UX-075 waits for UX-028 and UX-046, confirmed
- FA-026 stale backlog links and merge step
- UX-080 refined, result also goes in a short doc
- UX-080 threshold is 3 stops of the same shape
- UX-080 period is 2 weeks
- UX-080 logging hook approved by the human
- UX-050 order kept, naming messages costs little
- UX-050 shows a countdown in the last two hours
- UX-050 wait is a budget.json setting, 24h running
- UX-050 nudges the agent with 'still open?' first
- UX-080 counts prompt stops before UX-048
- UX-048 applies to all floors and roles
- UX-048 offers Yes once and No only; manager spots repeats
- UX-048 only the tool permission menu is answerable
- UX-048 stale check is a screen-text fingerprint
- UX-050 flags stale messages to the manager instead of dropping
- UX-050 flags stale messages to the manager instead of dropping
- UX-048 decision, read the screen and press the key
- UX-079 merged into BL-092 (filing cabinet)
- UX-046 orders by priority
- UX-079 file room, batched with UX-026 and UX-073

## 0.26.1 (2026-12-16)

### Fixes
- UX-070 a failed dark send button turns red, so the failure shows
- UX-070 inbox SEND, answer send and Send now use the pressed/working helper, with do commands

### Other
- Merge pull request #91 from SSmale/fix/ux-070-send-buttons
- Merge remote-tracking branch 'origin/fix/ux-070-send-buttons' into fix/ux-070-merge
- merge main into fix/ux-070-send-buttons
- UX-070 checked on branch, live panel not yet on it

## 0.26.0 (2026-12-15)

### Features
- ticket list sections read Doing, Now, Next, Backlog, Review, Done

### Other
- Merge pull request #93 from SSmale/work/tickets-order

## 0.25.1 (2026-12-15)

### Other
- Merge pull request #92 from SSmale/qa/ux-071-079
- UX-071 and UX-079 checked, done

## 0.25.0 (2026-12-15)

### Features
- UX-079 opening a replied message marks it read, no Mark as read button

### Fixes
- UX-079 read rule extracted and tested; open-message-<n> do command

### Other
- Merge pull request #90 from SSmale/feat/ux-079-open-marks-read

## 0.24.0 (2026-12-15)

### Features
- UX-071 the recommended answer is ticked when a question opens

### Other
- Merge pull request #89 from SSmale/feat/ux-071-recommended-preselected

## 0.23.0 (2026-12-15)

### Features
- UX-070 buttons show pressed and working states from one helper

### Fixes
- UX-070 docs, tickets, file and history buttons show the working state

### Other
- Merge pull request #88 from SSmale/feat/ux-070-button-state

## 0.22.1 (2026-12-14)

### Other
- Merge pull request #86 from SSmale/docs/ba-fewer-questions
- Merge origin/main into docs/ba-fewer-questions
- BA asks at most 2 questions per sitting; add UX-079 read-on-open

## 0.22.0 (2026-12-14)

### Features
- UX-046 Up/Down leaves its outcome in state/ticket-move.json for herdr-app do callers

### Other
- Merge pull request #85 from SSmale/fix/ux-046-move-result
- Merge remote-tracking branch 'origin/main' into HEAD
- files.md lists ticket-move.json and docs/issues

## 0.21.1 (2026-12-14)

### Other
- Merge pull request #84 from SSmale/docs/ux-077-checked
- UX-077 checked, live click-through left to a person

## 0.21.0 (2026-12-14)

### Features
- UX-077 Undo replaces the pressed buttons, inline on the card

### Fixes
- UX-077 dismiss-n, done-n, read-todo-n count cards as drawn, held ones included

### Other
- Merge pull request #82 from SSmale/feat/ux-077-undo-inline
- Merge remote-tracking branch 'origin/main' into feat/ux-077-undo-inline
- UX-077 status check

## 0.20.1 (2026-12-14)

### Other
- Merge pull request #83 from SSmale/docs/pr-per-ticket
- one pull request per ticket by default

## 0.20.0 (2026-12-14)

### Features
- UX-024 a to-do opens whole in the reading window (Read button, read-todo-<n> command)
- UX-058 one click area per desk, never over another's, the same code on every floor
- UX-057 Reload button and reload-now command, drafts round-trip test
- UX-057 panel reload is announced with a countdown, can be refused, and keeps typed drafts

### Fixes
- UX-024 to-do reader text gets a todo- id, test for the Read button
- panel: the reload countdown can be skipped with Reload now (UX-057)
- panel: reload popup says '1 second' not '1 seconds' (UX-057)

### Other
- Merge pull request #81 from SSmale/merge/ux-057-058
- Merge branch 'feat/ux-024-long-text-in-full' into merge/ux-057-058
- UX-024 ticket done
- UX-058 done after qa and ux audit
- Merge branch 'fix/ux-058-hit-areas' into merge/ux-057-058
- UX-057 recheck after Reload now, UX-067 done
- Merge branch 'ux/ux-057-audit' into qa/ux-057
- UX-057 checked, live drive left to a person

## 0.19.7 (2026-12-13)

### Fixes
- UX-046 reorder.py finds board.py when run with python3 -I from another folder, as the panel runs it

### Other
- Merge pull request #80 from SSmale/fix/ux-046-path

## 0.19.6 (2026-12-13)

### Fixes
- UX-046 Up/Down work in Now, Next, Doing and Review by swapping priority; a press that cannot move says why

### Other
- Merge pull request #79 from SSmale/fix/ux-046-now-next

## 0.19.5 (2026-12-13)

### Fixes
- UX-046 ticket list draws 25 rows a section until Show all, so the render no longer runs out of time

### Other
- Merge pull request #78 from SSmale/fix/ux-046-render

## 0.19.4 (2026-12-13)

### Fixes
- UX-046 herdr-app do factory.backlog opens the ticket list at Backlog

### Other
- Merge pull request #76 from SSmale/fix/ux-046-commands
- Merge remote-tracking branch 'origin/main' into mgr/c76
- Merge remote-tracking branch 'origin/main' into mgr/c76
- Merge origin/main into fix/ux-046-commands

## 0.19.3 (2026-12-13)

### Fixes
- desk: a held message the manager already received or answered is no longer held (UX-067)

### Other
- Merge pull request #77 from SSmale/fix/ux-067-held-replied
- Merge origin/main into UX-067

## 0.19.2 (2026-12-13)

### Fixes
- panel: ticket list section names are title case: Backlog, Doing, Review, Done (UX-028)

### Other
- Merge pull request #75 from SSmale/fix/ux-028-title-case
- Merge remote-tracking branch 'origin/main' into mgr/tc-sync

## 0.19.1 (2026-12-13)

### Fixes
- UX-046 list-order test no longer reads the building's own tickets

### Other
- Merge pull request #74 from SSmale/fix/ux-046-hermetic

## 0.19.0 (2026-12-13)

### Features
- panel: Backlog section grouped by epic with Up/Down that rewrite the order line (UX-046)

### Fixes
- panel: Up/Down in the ticket list ignores a press while a move runs (UX-046)

### Other
- Merge pull request #73 from SSmale/feat/ux-046-backlog-order
- Merge origin/main into UX-046

## 0.18.1 (2026-12-13)

### Other
- Merge pull request #72 from SSmale/ba/b-now
- order every open ticket by the human's priorities; Now is trust 1 of 4

## 0.18.0 (2026-12-13)

### Features
- FA-017 demo timelapse video of the office from building history

### Other
- Merge pull request #71 from SSmale/feat/fa-017-demo
- Merge remote-tracking branch 'origin/main' into mgr/fa-017-sync

## 0.17.3 (2026-12-13)

### Other
- Merge pull request #70 from SSmale/ba/b-now
- Merge remote-tracking branch 'origin/main' into mgr/b-now-sync2
- UX-077 inline undo, UX-078 title case labels

## 0.17.2 (2026-12-13)

### Other
- Merge pull request #69 from SSmale/ba/b-now
- Merge branch 'ba/b-now' into mgr/b-now-sync
- UX-076 batches queued messages per agent
- Merge remote-tracking branch 'origin/main' into mgr/b-now-sync
- UX-076 panel messages queued by default

## 0.17.1 (2026-12-13)

### Other
- Merge pull request #68 from SSmale/ba/b-now
- UX-075 one tickets screen per floor with a workflow view

## 0.17.0 (2026-12-13)

### Features
- guard: a floor may open pull requests on its own repository (open_pr), clearer merge refusal

### Other
- Merge pull request #67 from SSmale/feat/guard-open-pr

## 0.16.0 (2026-12-13)

### Features
- guard: an agent's hc send is held while usage is over the setting (FA-021)

### Fixes
- guard: restore the space in the TASK budget pattern and test it (FA-021)

### Other
- Merge pull request #66 from SSmale/feat/fa-021-agent-holds
- guard: held agent sends, mailbox part and tests; guard.py rule still to add (FA-021)

## 0.15.1 (2026-12-13)

### Fixes
- test: the ticket list test no longer reads the building's own tickets

### Other
- Merge pull request #65 from SSmale/fix/ticket-list-hermetic

## 0.15.0 (2026-12-13)

### Features
- panel: a Tickets list of every floor's tickets in foldable sections (UX-028)

### Fixes
- panel: balance the parentheses after merging the ux fixes (UX-028)
- panel: the ticket list no longer shadows the tickets() method; a test catches such clashes (UX-028)
- panel: ticket list caps a long status and says when a section is empty (UX-028)

### Other
- Merge pull request #64 from SSmale/feat/ux-028-ticket-list
- Merge origin/main into feat/ux-028-ticket-list
- Merge branch 'ux/ux-028-audit' into feat/ux-028-ticket-list
- tickets list

## 0.14.2 (2026-12-13)

### Other
- Merge pull request #62 from SSmale/docs/ba-roadmap-now
- Now is the ticket list and backlog order
- Merge remote-tracking branch 'origin/main' into ba/b-now
- FA-021 ready, guard change approved
- FA-021 plan, one rule in the guard
- FA-025 release-notes digest in the newspaper
- nine ideas from the inbox as tickets, Next in the human's order
- FA-021 priority 1, first in Next
- UX-067 answered message shown as held
- FA-021 hold agent messages to a held floor
- Merge remote-tracking branch 'origin/main' into ba/b-now
- UX-066 break room idea
- FA-020 community manager idea

## 0.14.1 (2026-12-13)

### Other
- Merge pull request #61 from SSmale/qa/ux-015-020-checked
- QA checked UX-015, 016, 017, 018, 020, now done

## 0.14.0 (2026-12-13)

### Features
- panel: the terminal opens only by its button, a permission prompt or the interview (UX-056)

### Other
- Merge pull request #60 from SSmale/merge/ux-056
- UX-056 done
- Merge feat/ux-056-terminal-last (UX-056)

## 0.13.7 (2026-12-13)

### Other
- Merge pull request #59 from SSmale/docs/roadmap-drift
- roadmap lists four idea tickets, drops done UX-021 from Next

## 0.13.6 (2026-12-12)

### Other
- Merge pull request #58 from SSmale/docs/fa-019-floor-ideas
- Merge branch 'main' into docs/fa-019-floor-ideas
- FA-019 scope from the human's answer

## 0.13.5 (2026-12-12)

### Other
- Merge pull request #57 from SSmale/docs/b-now-roadmap-ideas
- Merge remote-tracking branch 'origin/docs/b-now-roadmap-ideas' into ba/b-now
- merge main into ba/b-now
- panel design for UX-064 and UX-065
- Merge branch 'main' into docs/b-now-roadmap-ideas
- UX-064, UX-065, FA-019 as Future ideas

## 0.13.4 (2026-12-12)

### Other
- Merge pull request #56 from SSmale/docs/ba-roadmap-open-tickets
- merge main into ba/b-now
- every open ticket is on the roadmap
- UX-063 ready with the ux pattern

## 0.13.3 (2026-12-12)

### Other
- Merge pull request #55 from SSmale/docs/ba-ux-062-063
- Merge remote-tracking branch 'origin/main' into HEAD
- UX-063 records the tool-call fold pattern, ready
- UX-062 chat history across sessions, UX-063 tool commands collapsed

## 0.13.2 (2026-12-12)

### Other
- Merge pull request #54 from SSmale/docs/ba-ux-057-061
- Merge remote-tracking branch 'origin/main' into HEAD
- seven panel requests as tickets UX-057 to UX-061, UX-028, UX-046, UX-035 ready

## 0.13.1 (2026-12-12)

### Other
- Merge pull request #53 from SSmale/docs/ba-ux-056-ready
- Merge remote-tracking branch 'origin/main' into HEAD
- UX-056 the terminal is the last view reached

## 0.13.0 (2026-12-12)

### Features
- panel: messages to an off floor or over the usage limit are held and sent later (UX-020)

### Other
- Merge pull request #52 from SSmale/feat/ux-020-mailbox
- Merge remote-tracking branch 'origin/main' into HEAD

## 0.12.0 (2026-12-12)

### Features
- panel: chat-copy-<n> command copies a chat message (UX-021)
- panel: chat text can be selected and copied, file names open, nothing cut off (UX-021)

### Other
- Merge pull request #51 from SSmale/feat/ux-021-chat-copy
- Merge remote-tracking branch 'origin/main' into HEAD

## 0.11.4 (2026-12-12)

### Other
- Merge pull request #50 from SSmale/docs/review-command-check
- Merge remote-tracking branch 'origin/main' into HEAD
- qa reports a missing command as blocked, not to the human
- criteria must be exercisable by command before qa; no-command blocks go back to dev

## 0.11.3 (2026-12-12)

### Other
- Merge pull request #48 from SSmale/research/herdr-layout-repos
- Merge remote-tracking branch 'origin/main' into HEAD
- Merge remote-tracking branch 'origin/main' into HEAD
- research: compare herdr layout repositories

## 0.11.2 (2026-12-12)

### Other
- Merge pull request #49 from SSmale/docs/ba-ux-020-ready
- Merge remote-tracking branch 'origin/main' into HEAD
- roadmap numbering
- UX-020 mailbox ready and first in Now

## 0.11.1 (2026-12-12)

### Other
- Merge pull request #46 from SSmale/docs/ba-b-now-tickets
- Merge remote-tracking branch 'origin/main' into ba/b-now
- package backlog ideas written as tickets (UX-023 to UX-055, FA-010 to FA-018)

## 0.11.0 (2026-12-12)

### Features
- panel: chat opens at the newest message; New messages button when scrolled up (UX-022)
- panel: answer box Cancel is called Close (UX-018)
- panel: a desk's bubble opens its reported question, also at a permission prompt (UX-017)
- panel: floor sign lists every state, for you first; header total opens the top question (UX-016)
- panel: Dismiss and Done can be undone for 10 seconds (UX-015)

### Fixes
- panel: readable Undo button on the undo bar (UX-015)

### Other
- Merge pull request #47 from SSmale/feat/ux-015-022-panel-chain
- tidy UX-016 comment and test order
- merge ba/b-now
- roadmap Now is B plus chat polish
- UX-022 chat opens at the newest message
- panel: undo window applies once after 10s, nothing after Undo (UX-015)
- a restart inside the undo window drops the action (UX-015)
- UX-021 select, copy and links in the chat
- roadmap wording
- B tickets follow the human's answers (undo toast, header total, bubble to answer box)
- roadmap Now is option B; tickets UX-015 to UX-020
- UX-009, UX-010, UX-011 all criteria proven live by command
- UX-011 re-test after prompt fix
- tick UX-009 Terminal and UX-011 draft criteria
- UX-009, UX-011 live evidence for Terminal button and drafts
- live evidence and ticked criteria for UX-009, UX-010, UX-011
- Merge branch 'main' into merge/ux-011
- ticket index shows UX-009..011 done
- UX-009, UX-010, UX-011 done (accepted), released on main 76f7eda
- live evidence for UX-009, UX-010

## 0.10.4 (2026-12-12)

### Other
- Merge pull request #45 from SSmale/docs/ux-009-011-done
- ticket index shows UX-009..011 done
- UX-009, UX-010, UX-011 done (accepted), released on main 76f7eda
- live evidence for UX-009, UX-010

## 0.10.3 (2026-12-12)

### Other
- Merge pull request #44 from SSmale/sync/2026-12-12
- bring GitHub's main home

## 0.10.2 (2026-12-12)

### Other
- Merge pull request #43 from SSmale/sync/2026-12-12
- bring GitHub's main home

## 0.10.1 (2026-12-12)

### Other
- Merge pull request #42 from SSmale/sync/2026-12-12
- bring GitHub's main home

## 0.10.0 (2026-12-12)

### Features
- type to an agent from its chat (UX-011)

### Fixes
- panel: an extra paren in the chat rows (UX-011)
- panel: chat-<agent> and chat-send panel commands for QA (UX-011)
- panel: a second Send while one goes no longer types twice (UX-011)

### Other
- Merge pull request #41 from SSmale/sync/2026-12-12
- pull Herdr 76f7eda (UX-011 evidence docs)
- UX-011 live evidence, chat-send is one quoted argument
- QA evidence for UX-009, UX-010, UX-011; live checks wait for merge
- Merge branch 'feat/ux-011-audit'

## 0.9.1 (2026-12-12)

### Other
- Merge pull request #40 from SSmale/sync/2026-12-12
- bring GitHub's main home (v0.9.0) and the floor sign decision
- record the floor sign decision (for you first)

## 0.9.0 (2026-12-12)

### Features
- panel: a Now bar over the chat (UX-010)
- a Now bar over the chat (UX-010)

### Fixes
- panel: Now bar finds the open question, hides a stale tool, readable Idle chip (UX-010)

### Other
- Merge pull request #39 from SSmale/feat/bl-133-panel-commands
- Merge branch 'feat/ux-010-audit'
- roadmap Now is the chat increment

## 0.8.0 (2026-12-12)

### Features
- panel: chat view of an agent's conversation, multi-line answers (UX-007, UX-009)
- read an agent's conversation as a chat (UX-009)
- panel: write messages and answers over several lines (UX-007)

### Fixes
- panel: Enter adds no stray line in indented text or a restored draft (UX-007)

### Other
- Merge pull request #38 from SSmale/feat/bl-133-panel-commands
- Merge branch 'chore/ux-007-done'
- UX-007 done
- merge main into feat/ux-007-multiline-answers
- Merge branch 'main' into feat/ux-007-multiline-answers

## 0.7.2 (2026-12-11)

### Other
- Merge pull request #37 from SSmale/feat/bl-133-panel-commands
- bring GitHub's main home

## 0.7.1 (2026-12-11)

### Fixes
- factory: the building manager clears even after another turn, and its role says what it answers for

### Other
- Merge pull request #36 from SSmale/feat/bl-133-panel-commands

## 0.7.0 (2026-12-11)

### Features
- roles: one ticket flow, and agents test built work instead of the human

### Other
- Merge pull request #35 from SSmale/feat/bl-133-panel-commands

## 0.6.1 (2026-12-11)

### Fixes
- roles: a read-only reference repository is left alone

### Other
- Merge pull request #34 from SSmale/feat/bl-133-panel-commands

## 0.6.0 (2026-12-11)

### Features
- panel: raised hand for open questions, and commands that open screens

### Other
- Merge pull request #33 from SSmale/feat/bl-133-panel-commands

## 0.5.0 (2026-12-11)

### Features
- board: the backlog is one ticket per item, shown in priority order

### Other
- Merge pull request #32 from SSmale/feat/bl-111-file-links

## 0.4.17 (2026-12-11)

### Other
- Merge pull request #31 from SSmale/feat/bl-111-file-links
- bring GitHub's main home

## 0.4.16 (2026-12-11)

### Other
- Merge pull request #30 from SSmale/feat/bl-110-reply-format
- bring GitHub's main home

## 0.4.15 (2026-12-11)

### Other
- Merge pull request #29 from SSmale/docs/bl-109-public-claude-md
- bring GitHub's main home

## 0.4.14 (2026-12-11)

### Other
- Merge pull request #28 from SSmale/feat/bl-109-claude-md
- bring GitHub's main home

## 0.4.13 (2026-12-11)

### Other
- Merge pull request #27 from SSmale/feat/bl-85-demo-button
- bring GitHub's main home

## 0.4.12 (2026-12-11)

### Fixes
- panel: chase waiting messages and make replies readable

### Other
- Merge pull request #26 from SSmale/fix/bl-104-chase-waiting

## 0.4.11 (2026-12-11)

### Fixes
- panel: long messages and questions scroll in their dialogs

### Other
- Merge pull request #25 from SSmale/fix/bl-66-scroll-dialogs

## 0.4.10 (2026-12-11)

### Other
- Merge pull request #24 from SSmale/fix/push-refusal
- bring GitHub's main home

## 0.4.9 (2026-12-10)

### Other
- Merge pull request #23 from SSmale/feat/light-boxes
- bring GitHub's main home

## 0.4.8 (2026-12-10)

### Other
- Merge pull request #22 from SSmale/feat/ux-007-multiline-answers-home
- bring GitHub's main home

## 0.4.7 (2026-12-10)

### Other
- Merge pull request #21 from SSmale/fix/manager-sends-fix
- bring GitHub's main home

## 0.4.6 (2026-12-10)

### Other
- Merge pull request #20 from SSmale/feat/recommended-answer-colour
- bring GitHub's main home

## 0.4.5 (2026-12-10)

### Other
- Merge pull request #19 from SSmale/feat/ci-fixes-skip-pacing
- bring GitHub's main home

## 0.4.4 (2026-12-10)

### Other
- Merge pull request #18 from SSmale/fix/board-button-and-replies
- bring GitHub's main home

## 0.4.3 (2026-12-10)

### Other
- Merge pull request #17 from SSmale/docs/roadmap-updated-date
- Merge branch 'main' of github.com:SSmale/Herdr-Office
- date the roadmap

## 0.4.2 (2026-12-10)

### Other
- Merge pull request #16 from SSmale/feat/bl-64-doc-drift
- bring GitHub's main home

## 0.4.1 (2026-12-10)

### Other
- Merge pull request #15 from SSmale/feat/bl-63-panel-documents
- bring GitHub's main home

## 0.4.0 (2026-12-10)

### Features
- factory: keep your checkouts on main, and let a merge-token manager merge (BL-62, BL-49)
- factory: floors can plan one increment at a time (BL-58)
- panel: mark all messages as read (BL-55)
- factory: repeated refusals reach the building manager (BL-52)
- factory: floors settle ticket detail themselves (BL-51)
- factory: a package extractor role (BL-50)
- panel: keep drafts with their question (UX-006)
- panel: keep drafts with their question, and the recipient with a typed message (UX-006)
- panel: questions you can decide from (UX-005, BL-24)
- report: questions you can decide from (UX-005)
- floors: managers take staffing to the building manager, not the human
- report: remind an agent once to name the message it replies to (UX-004)

### Fixes
- factory: bring GitHub's main home before publishing, so the pull request can merge
- guard: a public floor's manager can merge with its merge token (BL-49)
- factory: refuse a to-do that clashes with an open one (BL-57)
- factory: a manager passes an ungrilled epic to the BA (BL-54)
- panel: do not send a bare "Other" as an answer (UX-005)

### Other
- Merge pull request #14 from SSmale/bl-49-guard-merge
- Merge remote-tracking branch 'origin/main'
- add the herdr-world options as J
- accept UX-002..006 and turn the roadmap into pickable options
- tickets: message box in UX-007, all ideas on one roadmap
- roadmap in the increment format
- config: add the Umbraco package floor
- config: the disk watch is done
- Merge branch 'ux/ux-006-audit'
- tickets: UX-006 is in review
- tickets: UX-006, keep drafts with their question
- Merge branch 'ux/ux-005-audit'
- Merge branch 'ba/ux-005-refine'
- tickets: UX-005 ready, all questions answered
- tickets: UX-005, recommendation and answering decided
- tickets: UX-005, draft of questions you can decide from (BL-24)
- Merge branch 'feat/ux-004-remind-re'

## 0.3.0 (2026-12-10)

### Features
- guard: a floor manager can merge its own pull requests with a merge token (BL-49)
- panel: open a message in a dialog and dismiss it (UX-003)
- panel: read messages in a dialog, mark them read there and show waiting ones (UX-003)
- panel: keep NEEDS YOU in view while the side panel scrolls (UX-002)
- panel: mark your messages an agent has replied to (UX-001)
- panel: keep NEEDS YOU in view while the rest of the side panel scrolls (UX-002)
- panel: mark your messages an agent has replied to (UX-001)
- triage: daily read-only look for new GitHub issues and pull requests

### Fixes
- panel: list only your own answers, and read a reply to an open message (UX-001)
- triage: keep strangers' text quoted and away from the manager
- history: cut the entries of a long digest, not the last floors

### Other
- Merge pull request #12 from SSmale/feat/bl-49-manager-merges-prs
- Merge branch 'feat/ux-003-read-dialog'
- Merge branch 'bl-48-retry-main-runner'
- tickets: UX-003, read messages in a dialog and show waiting ones
- Merge branch 'feat/ux-002-needs-you-in-view'
- tickets: UX-002, keep needs-you in view in the side panel
- Merge branch 'feat/ux-001-reply-badge'
- Merge branch 'bl-47-retry-once'
- Merge branch 'feat/46-daily-triage'
- tickets: UX-001, a reply is a report that names the message
- tickets: UX-001 ready, badge placement and clearing agreed
- tickets: UX-001 idea, reply indicator in the panel

## 0.2.4 (2026-12-09)

### Fixes
- budget: spread the week like the 5 hours; a flag, off, to ignore the weekly limit

### Other
- Merge pull request #11 from SSmale/feat/weekly-pace-and-desk-grid

## 0.2.3 (2026-12-09)

### Other
- Merge pull request #10 from SSmale/feat/fa-002-token-redaction
- Merge branch 'feat/fa-002-token-redaction'

## 0.2.2 (2026-12-09)

### Other
- Merge pull request #9 from SSmale/docs/my-config-backup
- sync: pull the public repository's v0.2.1

## 0.2.1 (2026-12-09)

### Other
- Merge pull request #8 from SSmale/feat/bl-45-hourly-log
- public: the pull request branch name

## 0.2.0 (2026-12-09)

### Features
- release: every merge to main cuts a version, updates the changelog and makes the GitHub release
- resolve a floor's GitHub token from a reference, for that floor only
- public: push sends a branch and opens a pull request; tags go after the merge
- share: herdr-layout folder with recipe, demo layout, mod and preview in the public copy

### Fixes
- release: push as a GitHub App, which can bypass the main ruleset
- run a floor's agent through gh-env.sh so its token reaches it
- panel: demo mode uses made-up floors, so screenshots hold no real projects

### Other
- Merge pull request #7 from SSmale/fix/release-app-token
- Merge pull request #6 from SSmale/feat/release-on-merge
- Merge pull request #5 from SSmale/docs/branch-naming
- Merge branch 'main' into docs/branch-naming
- Merge pull request #4 from SSmale/docs/fa-004-ssh-adr
- Merge branch 'main' into docs/fa-004-ssh-adr
- Merge pull request #3 from SSmale/feat/fa-001-gh-token
- Merge branch 'main' into feat/fa-001-gh-token
- Merge pull request #2 from SSmale/docs/ways-of-working-2
- branch naming rule
- accept ADR 0002, FA-004 ready (public floors require a scoped key)
- index ADR 0002 and FA-004 title
- tickets: refine FA-004 and propose ADR 0002 for SSH deploy key per floor
- how we work and ADRs
- tickets: GitHub token per floor, refined into four tickets
- Merge pull request #1 from SSmale/sync/2026-12-09-9745f98

## 0.1.0 (2026-12-09)

First tagged version.

### The building
- An office block in Herdr: one floor per project, painted rooms, desks lit by agent state, hover name tags, a slim list view.
- Add a floor from the panel, or hand it to the building manager; floors start from `factory/my/floors.json`.
- The building manager's office: caretaker (disk and load, caches), front desk (ranks and names your questions) and treasurer.
- Floor meetings, the factory's own floor, and a public copy of the repository kept in step (`export.py`, `public.py`).

### Agents
- A full team per floor: manager, analyst, developers, tester, designer, writer, security, support. Model and effort per role and per ticket; fresh context for each task.
- A safety guard judges commands: no pushes to `main`, merges only where a floor allows them, one-time permissions only you grant.
- Reports come back as `done`, `needs-you` or `blocked`; stalled floors are nudged, questioned and given a backup.

### You
- Needs you, Needs support and a To-do list in the inbox: answer from the panel or the phone, open the file or picture a question names, copy text or links.
- Your profile, from an interview in Herdr; tickets and a board per floor; messages scheduled for later.
- History: every manager report kept per floor, searchable, with building-manager summaries and a phone digest at the times you set (06:00 and 16:00 here).

### Budget
- Tokens counted per floor; 5-hour and week meters; pace per floor (off, manual, slow, steady, fast) and a treasurer who shares the limit.
- Disk and Go cache limits, measured the way macOS does.

### Project
- `factory/check.sh` gate, GitHub Actions running it on pull requests and `main`, and a QA review and token audit with their findings fixed.
- Versions: `factory/release.py` cuts a tag and this changelog; the README is split into `docs/`.
- Apache-2.0 for the code, CC0 for the art.
