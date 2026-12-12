# Herdr layout repositories: docs, screenshots, badges (backlog 87)

Looked at on 2026-12-10. Sources: each repository's README, file tree and metadata through the GitHub API,
<https://herdr.dev/layouts>, and the listing rules in
[herdrdev/herdr-layout-examples](https://github.com/herdrdev/herdr-layout-examples#share-your-own).

## What to adopt, in order
| # | Change | Why | Effort |
|---|---|---|---|
| 1 | Open the README with one sentence on what you get, then 3 to 5 bullets of benefits. Move setup detail (reboot, checkouts, doc checks, hourly log, issue triage) into `docs/` | Ours spends most of its first screen on how the factory runs. The stronger READMEs sell first, then install | Small |
| 2 | A short GIF (or MP4) under the hero image: a window lights up, a question arrives, it gets answered | Our selling point is motion and status, which stills do not show. [pixel-hq](https://github.com/bnhan2710/pixel-hq) and [kanso](https://github.com/jlopezlira/herdr-kanso) do this | Medium |
| 3 | An "Install" section with the demo first (see the layout without starting any agent), the full factory second | Today the only route is the full setup. kanso offers one line to paste to your agent: `add herdr.dev/layouts/<owner>/<repo>--<name>`. Add that line only once we are listed and it has been tried | Small to medium |
| 4 | Three badges: CI check, latest release, licence | All free, all true today. kanso adds stars; skip that while we have none | Small |
| 5 | "Privacy" / "What it reads and runs" section | Common in the detailed ones (kanso, over9k, michaellandi, brutal-metrics, eva). It matters more for ours, which runs agents that can run commands. Link `docs/safety.md` | Small |
| 6 | "Known limits" lines: macOS only, `hc` needed, uses your Claude subscription budget | frieren, eva and michaellandi do it; saves a failed install | Small |
| 7 | A social preview image (GitHub Settings, General, Social preview). Only the owner can set it | Shown when the link is shared. Only kanso and michaellandi have one | Tiny |
| 8 | Shrink `herdr-layout/preview.png` (3456x1986, 4.3 MB) and crop the dark empty strip at its top, in `factory/shots.py` | It is the gallery card; the strip and size add nothing | Small |

Not worth it now: a separate website (kanso), translations (pixel-hq, frieren), traffic charts (pixel-hq),
issue/PR templates, CONTRIBUTING (wait for a first outside contributor).

## Comparison
Stars are small and young everywhere (repositories mostly under two months old), so "leading" is weak evidence.

| Repository | Stars | README lines | Images | Moving image | Badges | Other |
|---|---|---|---|---|---|---|
| bnhan2710/pixel-hq | 105 | 186 | 14 (incl. video) | GIF | none | 2 languages, credits, releases |
| herunan/herdr-over9k | 58 | 375 | 12 | none | none | a preview per mod, privacy, uninstall |
| herdrdev/herdr-layout-examples | 40 | 51 | 0 in root README | none | none | defines the folder shape |
| jlopezlira/herdr-kanso | 33 | 246 | 4 | GIF | release, CI, licence, stars | website, templates, changelog, privacy |
| tahadx/workspace | 31 | 130 | 2 | none | none | key table, design docs |
| shafiqimtiaz/herdr-omarchy | 30 | 125 | 1 | none | none | highlights, keys |
| DustyPolk/herdr-office | 25 | 34 | 1 | none | none | very short |
| jkuepker/herdr-layouts | 21 | 17 | 0 | none | none | very short |
| CHO-kr/frieren | 16 | 710 | 12 | yes | none | known limits, uninstall |
| coldtatooine/brutal-metrics | 15 | 194 | 1 | none | none | what it reads and runs |
| Dylan0203/herdr-layout-eva | 14 | 112 | 4 | yes | none | privacy, known limits |
| michaellandi/herdr-office-layout | 10 | 133 | 12 | GIF | CI | theme grid, demo, privacy |
| CiprianSpiridon/herdr-mission-control | 9 | 133 | 13 | none | none | access doc, contributing |
| ours | 0 | 64 | 3 | none | none | changelog, releases, docs set |

Image counts are links found in the root README, badges excluded. [awesome-herdr](https://github.com/yigitkonur/awesome-herdr)
(352 stars) is an index, not a layout; it is somewhere to ask to be listed (an outward action, so the owner's call).

## The gallery
- Listing needs a public repository, the topic `herdr-layout`, and a folder with `RECIPE.md`, `preview.png`,
  `layouts/` and `mods/`. We have all of these.
- A card shows the preview image, owner avatar, title, stars and sometimes a description. The "Popular" tab
  appears to order by stars.
- **We were not in the page fetched on 2026-12-10**, two days after the repository was created. Probably a refresh
  delay, but unconfirmed. Check again in a few days.
- Several listed layouts are already called "Office" or "Herdr Office". Our repository name is easy to confuse with
  them; the in-app title "Software Factory" is more distinct. Lead with it.

## Not confirmed
- How often the gallery refreshes, where a card takes its title and description from, and any image size rules:
  not documented on herdr.dev.
- Whether `add herdr.dev/layouts/...` gives a working demo for our layout: not tried.
- Screenshot quality of the other repositories was not judged: images were counted, not viewed.
- Contents of READMEs below the headings were mostly not read for the smaller repositories.
