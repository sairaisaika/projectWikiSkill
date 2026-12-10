# Does an agent reuse what exists? A replay of real duplicates, 2026-12-10

The maintainer's complaint about agents in their large project is re-implementation: asked to add a piece to a
screen, an agent builds its own although the project already has that piece and its companion components; one
feature ended up implemented three ways across four pages. Earlier trials here asked "where is X" and every arm
answered, which says nothing about this. This report records three steps that got closer to it.

## 1. Bare feature requests on the current code: not informative

Six requests in a product owner's words ("add X to screen Y", no mention of reuse) were given to real headless
sessions that edited a throwaway copy of the current project. Every arm used the existing implementation in all six.
The reason was found afterwards: the "code only" arm still held about 930 Markdown files (including a
`CONTEXT.md` in 39 source directories and a list of single sources of truth), sessions in every arm opened them, and
nearly every source file carries comments in the product's own language. The current code is the result of months of
documentation-driven clean-up, so it no longer contains the situation being tested. Six read-only questions of the
form "how many places implement this behaviour" showed the same: every arm found all or nearly all places, at the
same cost (12 to 13 shell searches per question in each arm). These runs are not counted below.

## 2. Replay on historical commits

A separate agent searched the project's history (6,300 commits; the wiki first appears in the middle of it) for
real cases: a commit C that added a new implementation D of something whose implementation E already existed and was
usable at C's parent, and that a later commit consolidated. About 25 candidates were rejected (E did not exist yet,
D had no name, C was a refactor, E did something different, a documented fork, dead code). Seven were kept: three from
before the wiki existed and four from after. Each request was taken from C's commit message or task card, or
reconstructed, in the owner's words and without naming E.

For each case the tree at C's parent was prepared three ways: **nodocs** (every Markdown file, the docs directory,
task cards and agent entry files removed; code and its comments kept), **asis** (the tree as it was, including the
wiki and documentation of that day; the project's own hooks removed because they cannot run there) and **pws**
(asis plus a manifest written by `wiki.py adopt --write` and a short entry cue naming `query` and `context`). A real
headless session got the request and edited a throwaway copy. A session counts as having **reused** E when E's name
appears in a line it added (an import, a call or a mention); a reuse that adds no line with that name is missed, and
a mere mention is counted. The trees used here contained no symbolic links; the script now also removes any link
that points outside a copy before a session starts and never reads through a link when scoring. The copies are not a
sandbox: sessions could run shell commands. Script: [`evals/reuse_edit_trial.py`](../reuse_edit_trial.py).

| | nodocs | asis | pws |
|---|---|---|---|
| Reused E, 7 cases, one run each | 4 | 4 | 5 |
| Mean cost per session | $1.37 | $1.23 | $1.51 |

In one case the pws tree first lacked its entry cue because of a preparation error; that cell was rerun with the cue
and the rerun is counted.

Two cases were re-duplicated in every arm, and in a third every arm except one ambiguous session wrote its own. The
pattern with the documentation of the day:

- In the two cases where no document of that day named E, no arm reused it.
- In five cases at least one document named E. In four of them every arm reused it, including the arm with no
  documents, so naming correlates with E being easy to find and is not shown to cause reuse.
- In the fifth, 22 documents including five wiki pages named E; the one "asis" session of this round opened them
  and still wrote its own.
- In every session of this round that wrote its own, the agent named E's file in its tool calls at least twice. The
  failure was not that it could not find E but that nothing told it E was the one to use.

## 3. The same three cases with one rule

The three re-duplicated cases were run again with a fourth tree, **rule**: the pws tree plus one hand-written route
for the capability whose rule says that this is the single implementation and is to be reused, and one more line in
the entry cue: before adding a screen piece or a behaviour, run `query` with what you are adding. The rule does not
mention the target screen. Rule and asis were each run twice.

| | nodocs | asis | pws (no rule) | rule |
|---|---|---|---|---|
| Reused E, 3 cases | 0 of 3 | 1 of 6 | 1 of 3 | 5 of 6 |
| The clearest case alone | 0 of 1 | 0 of 2 | 0 of 1 | 2 of 2 |
| Mean cost per session | $1.33 | $1.45 | $1.56 | $1.50 |

In the clearest case (another role's screen had to look like an existing one, and the request said so) both rule
sessions reused the existing panel and its inner component, and all four sessions without the rule wrote a new
panel. In the weakest case (a related tool from another domain) the rule worked once in two runs. In the third case
one rule session timed out, and reuse there is scored from names in added lines, which is ambiguous.

## 4. Can the rules be produced without knowing the answer?

At each parent tree, three signals were measured for whether they would have offered the original implementation:
names imported by three or more other files (3 of 7 cases, but 50 to 1,291 candidates per tree), a doc comment on
the declaration (2 of 7), and the project's own Markdown lines with strong single-source wording that name a symbol
exported once (2 of 7: one of the three re-duplicated cases and one other). Nothing offered the two re-duplicated
cases from before the wiki existed; there the original was used on one page and no document mentioned it.

`adopt --single-sources` then imported every such statement of the day as a derived reuse rule: 0 to 1,093 rules
per tree. With the request of the day as the question, the original's rule was not among the first three `REUSE`
lines in either covered case: it ranked ninth of 128 matching rules in one, and shared no word with the request in
the other. Long statements matched requests by chance and outranked it; normalising by length made it worse. No
sessions were run on these trees. The import was therefore changed to require each candidate to be accepted by
name.

Finally the clearest case was run twice with its hand-written rule marked `"reuse": true`, so that `query` printed
it as the first line, `REUSE ...`. Both sessions reused the existing panel and its inner component, at a mean cost
of $0.58 and 155 seconds, against $0.80 and 308 seconds for the four sessions on that case without a rule.

## 5. A notice when a change adds a copy anyway

`check --base-root` was given one reuse rule per case for the original and run on each case's commit against its
parent. It reports a declaration added by the change whose name shares two words, one of them not generic, with the
original's name, when the file does not use the original.

| | Result |
|---|---|
| The seven commits that wrote a duplicate | A notice in 2, both naming the file that was the duplicate; none in the other 5, whose new names share nothing with the original |
| 200 other commits (331 new exported names), one rule per case | 0 notices |
| 200 later commits (295 new exported names), about 1,080 hypothetical rules | 71 notices on 12 commits, from 45 rules; not checked one by one |
| Time for the check on those trees | 0.2 to 0.5 seconds |
| Synthetic tree of 5,000 source files, 1,000 rules, 2,000 new names, on a Windows laptop | 7 to 9 seconds, almost all of it opening files; an earlier version that tested every rule against every new name took 186 seconds in an independent reviewer's run |

The two cases it catches are the two from before the wiki existed, which no candidate signal in section 4 covered:
there the copy was named after the original. The rule for the two thresholds was chosen before the sample of other
commits was drawn, and the same seven cases were used to choose it, so the recall figure is not independent.

## What this shows and what it does not

- Agents do re-implement existing pieces on this project when the code and documentation of the time do not mark
  the piece as the one to use, as the maintainer said. Wider documentation and a derived manifest without rules did
  not change that.
- One recorded rule that names the single implementation, together with a cue to look before adding, changed the
  outcome in five of six sessions. The rules were written afterwards by someone who knew the answer. That is the mechanism PWS needs to provide, and it is a rule, not a route index.
- The rules were written knowing the answer. That shows what a rule can do once it exists, not that a wiki would have
  had it. Importing the project's own single-source statements did not replace that: the right rule was buried.
  The practical source of such rules is the change that writes the piece, or the review that says to reuse it.
- Seven cases, one or two runs per cell, one model, scoring by names in added lines; several sessions hit the
  40-minute limit, and the seconds reported for those are not reliable. Case quality differs, and the report above
  says which case is weak. Prompts, cases and diffs are private and not kept here.
