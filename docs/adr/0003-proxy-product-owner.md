# 0003: Proxy product owner: a product page and a decisions log per floor

Status: Accepted (human, 2026-12-19)

## Context and problem
The BA and manager ask the human the same thing in new words (a budget split asked three times), because nothing
holds what the human already decided or what the product is for. Each answer costs the human attention.

## Options
1. **A product page and a decisions log per floor, read by the existing agents** (recommended). Two private files,
   a small tool (`proxy.py`), and a check in `report.py` that refuses a near-repeat of a question.
2. **A new "product owner" agent** that answers on the human's behalf. More cost and one more thing to run and trust.
3. **Do nothing**: rely on each agent remembering. It has not worked.

## Decision
Option 1. The manager and BA read the page and recent decisions before any `--ask` and answer from them what they settle.
Questions about money, security, privacy or anything hard to undo are never answered from the page (`proxy.py gate`
leans to `human`). The page is written in an interview and edited by hand; the log is append-only, one line per answer.

## Consequences
- Good: fewer repeated questions; a decision, once made, is found again; no new agent.
- Cost: "same topic" is a word-overlap rule (4+ letter words, three shared and half of the longer question), so it can
  miss a rewording or catch a different question; `--reword-of` is the way out.
- Both files live in `factory/my/` and are never committed or sent.
