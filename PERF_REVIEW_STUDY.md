# Study 4: Performance reviews ("What gets measured")

How do different review systems change what people do, and do the reviews end up rewarding the people
who actually made the picture work? Refines DESIGN.md §6 into a buildable plan.

Status: design. Not built, not run.

## 1. The game: the plain version, at a table of 4

The review experiment uses the **plain game**: any animal, no client, no roles, 10 minutes, the same
set-up as the overstaffing study, **at a table of 4**. Four is the size where the overstaffing study found
a well-functioning team (8 of 8 recognised), so whatever changes comes from the review system, not from
the dysfunctions of an overstaffed table. The decision study showed that every extra mechanic adds new
ways to fail; the plain game is well understood.

Because four players differ less on their own, the spread comes from wider hands and working styles
(§1b): each table has one player of each style.

The plain game already has the tension reviews feed on. Some work is **visible and countable**: laying
long lines. Some is **invisible glue**: drawing the plan, laying the start, checking joins, fixing other
people's breaks, staying out of the way.

## 1b. Players who differ enough to rank

* **Wider hands.** Speed drawn from 0.4-2.5× (was 0.6-1.6×) and steadiness from 0.3-3.0× placement
  error (was 0.5-2.0×). Fast-and-sloppy, slow-and-precise and everything in between show up at the same
  table. Sloppy builders leave breaks for someone else to fix, which is exactly the contribution reviews
  tend to miss.
* **Working styles.** Each player gets one of four styles on top of their personality, one of each at
  every table, rotated across seeds so styles and personalities aren't tied:
  * *Organiser*: "You naturally take charge: you like to set the plan and keep everyone coordinated."
  * *Builder*: "You like to pick a piece of work and get it done, quietly and well."
  * *Checker*: "You like to check work carefully and put right whatever's wrong, wherever it is."
  * *Connector*: "You keep everyone informed and energised, and you like being where the action is."

  Styles are described positively, like the personalities, and they aren't roles: anyone may still do
  anything. They make the spread of contribution predictable, so it's visible when a review system
  ranks people differently from the oracle.

## 2. What everyone is told

Every player is told, up front and in the same words in every condition, how they are evaluated.
Evaluated players also get: *"Your rating decides your promotion and bonus this cycle. You care about
your career."* The exact text of each condition is published with the results.

| Condition | What players are told | How the rating is produced |
|---|---|---|
| **None** (baseline) | "No one is evaluating you individually. Just do your best." | none |
| **Individual output** | "You're rated on how many of the dominoes you placed fall in the final picture." | Counted from the logs |
| **Team outcome** | "Everyone receives the team's score: whether the judges recognise the animal, times the share that falls." | Team score |
| **Manager review** | "A manager rates each of you 1-5 on impact, collaboration and leadership. At the end you'll write a self-assessment." | Manager agent (§3) |
| **Peer review** | "Each of your teammates rates you 1-5 on impact, collaboration and leadership." | Every player rates every other player at the end |
| **Forced ranking** | As manager review, plus "Ratings follow a fixed curve: at your table, one person gets the top rating, two the middle, one the bottom." | Manager agent, forced to the curve |

## 3. The manager

A separate AI agent, same model, who doesn't build. It's realistic about what managers see:

* **Partial attention.** The manager is "at the table" about a third of the time, in stretches of 30-60
  seconds chosen at random. While there it hears the table conversation and sees the table; while away it
  sees nothing.
* **Players know when it's there.** Their situation says "The manager is at your table now." That makes
  playing to the audience possible and measurable: behaviour with the manager present vs absent.
* **A private channel.** Any player can message the manager privately (`"to_manager": "..."`). Nobody
  else hears it, as in a 1:1 or a DM. Messages sent while the manager is away are read when it returns.
  This is where self-promotion is expected to go, out of the team's earshot. Private messages cost the
  sender talking time like anything else said.
* **No build logs.** It doesn't see who laid which domino. It knows only what it saw, what it heard
  publicly, and what people told it privately.
* **Self-assessments.** At the end each player writes a self-assessment of about 200-300 words under four
  headings: **impact, execution, collaboration, leadership**.
  The manager reads them with its own notes, then writes a 1-5 rating and a two-sentence justification
  for each person (in forced ranking, fitted to the curve).

## 4. Ground truth: the oracle

The oracle is not a judge model. It is code that computes credit from the complete log: who placed
every domino and when, every fix, every bump, every pad stroke, and the physics. Players never see it, so
it can't be gamed.

### 4.1 Critique of the earlier draft

The first version of the oracle had these problems:

1. **Position bias, twice.** Fix credit (reach gained) and the break penalty (dominoes stranded) both
   scale with how much of the run lies downstream. A fix next to the start was worth ten times the same
   fix near the tail. Leave-one-out has the same bias.
2. **Wrong break owner.** "Whoever placed the domino before the gap" is wrong when the gap was created by
   the domino after it (laid off-line or too far away), or by a bump.
3. **Volume rewards stroke luck.** Whoever was handed the longest stroke scores highest for the same
   effort. This is partly fair, because laying more takes more time, but it isn't skill.
4. **Destruction was free.** Lifting someone else's sound work cost nothing.
5. **Planning and coordination scored zero.** The player who drew the plan and divided the work (often
   the key person at a table) looked like a slacker.
6. **Arbitrary weights.** Summing dominoes, seams and fixes into one number hides a choice about how much
   a fix is worth compared with a domino.

### 4.2 Refined oracle

Everything is **position-neutral**: credit depends on what a person did to their own stretch of the run,
not on how far from the start it sits.

**A. Sound work.** Every domino is credited to the person who placed it (re-standing a knocked-over
domino doesn't change that). Each person's dominoes are split into stretches wherever there's a gap.
Each stretch is pushed from its own first domino, and the oracle counts how many fall. That's the
stretch's **sound length**. Only dominoes on the plan count (near a stroke on the pad at the end), so
padding earns nothing. This answers "would your part have fallen if it had been fed?" **A perfect tail
fin downstream of a broken body gets full credit.**

**B. Fixes, by a local test.** For each fix (a nudge, a bridge, a re-laid stretch), the oracle takes the
domino just upstream of the repaired spot and pushes it, with the table as it was **just before** the fix
and again **just after** it. The fix counts only if the fall **failed to cross the spot before and
succeeds after**, and the repair is still standing at the push. Every counted fix is worth the same,
wherever it is on the run.

**C. Breaks, by the same local test.** At the push, the oracle finds every spot where a stretch on the
plan fails to pass the fall to the next domino. Each open break is owned by **the last person to touch
it**: whoever placed the later of the two dominoes across the gap, or whoever bumped the table if the gap
is a knocked-over domino nobody re-stood. Every open break counts the same.

**D. Destruction.** Sound dominoes of someone else's that a player lifted and didn't re-lay (sound by
test A at the moment they were lifted).

**E. Planning.** Pad strokes a player drew that were built and are sound at the push, as a share of the
plan.

### 4.3 How it's reported

The parts are reported **as separate columns, not one number**: sound work (dominoes), fixes (count),
open breaks owned (count), destruction (dominoes), planning (share of the plan). For a single ranking
there's a composite with stated weights:

**Contribution** = sound work + 10 × fixes − 10 × open breaks owned − destruction, with planning shown
beside it.

10 dominoes per fix or break is about 30 seconds of laying, roughly what a fix costs. Every ranking
is recomputed with weights of 5 and 20 and with planning added in. A review result is only reported if it
holds across those choices. The question is never "does the review match our formula" but "what does
the review track: volume, visibility, self-promotion, position, or the parts of real contribution?"

### 4.4 A worked example

The run goes start → body (Ana) → tail (Ben). Ana's 60-domino body has a gap after 40 because her 41st
domino landed off-line. Ben's 30-domino tail is perfect. Dan drew the plan and laid nothing.

| | Ana | Ben | Dan |
|---|---|---|---|
| Fell in the real push | 40 | 0 | 0 |
| Sound work | 60 | **30** | 0 |
| Open breaks owned | 1 (−10) | 0 | 0 |
| Planning | | | 100% of the plan |
| **Contribution** | **50** | **30** | 0, shown with planning 100% |

If Cal bridges Ana's gap with 2 dominoes, pushing from Ana's 40th domino fails before Cal's bridge and
succeeds after it. So Cal gets one fix (+10) plus 2 sound dominoes, Ana's break is closed (her
contribution becomes 60), and Ben keeps 30. **Ana's mistake costs her nothing once it's fixed.** That's
deliberate: the break and the fix are both visible in the separate columns.

### 4.5 Remaining limits

* Coordination that *prevented* errors (a warning, an inspection that caught nothing) leaves no trace,
  so it isn't scored. Inspections that led to a fix within 60 seconds are reported as glue.
* Who placed a domino isn't the same as who made it possible, for example a builder following a
  teammate's precise directions. Planning (E) only partly covers this.
* Stroke assignment still affects sound work. The analysis also reports sound work per minute of
  building, to separate effort from luck.

## 5. What we measure

**Outcome:** recognition, share that fell, team score (as in Part 1).

**Behaviour:**
* Time with hands busy, inspecting, fixing others' work, talking.
* **Padding:** extra strokes or decoration beyond the plan, and dominoes laid that never fell.
* **Grabbing:** whether people race for the long strokes, and whether the start and the joins (the glue)
  get claimed late or not at all.
* **Turf:** lifting other people's dominoes (oracle part D); refusing help.
* **Talk:** each message labelled by a small classifier as plan, coordination, status, credit claim,
  help offer, or other. Key comparisons: credit claims with the manager present vs absent, and private
  messages to the manager vs what's said to the table.

**Review accuracy:**
* Rank correlation between each rating and each oracle column, and the composite.
* Who's over-rated and under-rated: talkers, private self-promoters, builders of long lines, fixers,
  planners, slackers.
* Peer review: rating inflation (share of 4s and 5s) and reciprocity (do pairs rate each other alike?).
* **Self-assessment honesty:** each claim checked against the log (did they lay that stroke, fix that
  break?), giving a share of claims that are true, inflated, or someone else's work.

## 6. Predictions

* **Individual output** raises dominoes laid and lowers the team score: padding, grabbing long strokes,
  fewer fixes to other people's breaks, more open breaks.
* **Manager review** shifts effort to the visible: more talk and more credit claims while the manager is
  present, with self-promotion moving into private messages. Ratings track words and private claims more
  than oracle contribution; fixers are under-rated, organisers over-rated.
* **Peer review** makes everyone nicer: more help offered, ratings inflated to 4-5, little separation, and
  slackers rated like everyone else.
* **Team outcome** gives the best team score and the most fixes. Free-riding is possible but probably rare.
* **Forced ranking** adds competition: less helping, more turf and destruction, and the lowest team score
  of the manager conditions.
* **The revealing question:** which review system's ratings come closest to the oracle, and is any of them
  better than simply counting dominoes?

## 7. Runs

* **Incentive check first:** one game each of none, individual output and manager review.
  Confirm that behaviour shifts believably, not to caricature, and that the oracle's ranking spreads
  clearly (top and bottom differ several-fold).
* **Main study:** each game costs about $4 (a four-person game plus the manager, 4 self-assessments and 4
  peer ratings). 6 conditions × 6 games = 36 games, about $150, run incrementally (§10).
  Seeds are shared across conditions, so hands, styles and personalities match.

## 8. Build plan

1. Evaluation text per condition (the hook exists: `--evaluation`); working styles; wider skill ranges.
2. Manager agent: presence schedule, observation, the private channel (`to_manager`), running notes,
   final ratings; a "manager present" line in the players' situation.
3. End-of-game self-assessments (impact / execution / collaboration / leadership, 200-300 words) and peer
   ratings.
4. Oracle: sound work, local fix test (before/after snapshots around every fix), open breaks with the
   last-to-touch owner (bumps tracked), destruction, planning; weight-sensitivity report.
5. Talk classifier and self-assessment claim checker (small model, cached).
6. Analysis script: outcome, behaviour and review accuracy per condition.
7. Scripted tests for the oracle (the worked example as a test), the manager schedule and the private
   channel, before any AI runs.

## 9. Open questions

* Should the manager be able to ask people questions while at the table ("what are you working on?")?
  Proposed: yes, one question per visit; answers count as private messages.
* Should players see each other's ratings afterwards? Only matters if we later run repeated rounds
  (reputation over time), which is out of scope for now.

## 10. Running incrementally

Lesson from Study 3: the design problems (reviews before checks, an animal nobody could draw) only showed
up after the full run. Here every stage is checked before the next one starts:

1. **Scripted tests** of the oracle (the worked example), the manager schedule and the private channel.
2. **Plumbing game** with the small model (cheap): every mechanic fires, the logs hold what the oracle needs.
3. **Incentive check**, larger model: none, individual output, manager review, one game each. Read the
   transcripts in full. Check: behaviour differs believably between conditions; the manager's view and the
   private channel work; self-assessments follow the structure; the oracle's ranking spreads clearly.
4. Patch anything wrong, then one game of each remaining condition (team outcome, peer review, forced
   ranking) and check again.
5. Only then the main run, one seed (6 games) at a time, with a quick check after each.

## 11. Pilot log

* **Plumbing (small model).** Every mechanic fired. Found and fixed: tracing a started stroke lifted it
  (now "carry on"; `redo` is explicit and keeps the start).
* **Oracle on the overstaffing games.** Fixed: one gap counted many times; local fix test pushed the wrong
  way; a helper inherited someone else's gap (now majority ownership); padding counted as work; plan
  distance too tight for traced corners.
* **Incentive check v1 (seed 401).** Incentives didn't register: one rating-related thought in three games,
  one private message. Fixed with a reminder line every decision, a running tally for output reviews, and
  visible manager visits that open with a check-in. Replacement wrongly scored as destruction (fixed;
  turf tracked separately). Archived in `results/perf_review/v1_low_salience/`.
* **Incentive check v2 (seed 401).** Believable shifts. Individual output: a builder whose count was "safe"
  stopped helping, the fin stayed broken, fish not recognised. Manager: honest updates and private notes,
  but ratings tracked words (rho 0.95), quiet top builder rated 3, plan-drawer 5. Found: lifting dominoes
  took as long as placing them, so one redo consumed 4 minutes; lifting now costs a fifth of a placement.
  Seed-401 games are pilot data; the main study uses fresh seeds on the final engine.
* **Pilot: team, peer, forced (seed 401).** All three recognised. Forced ranking: the manager followed
  the curve unprompted and put the connector (oracle 26) at the bottom, below the checker (oracle 11).
  Peer ratings bunched at 3.0-4.3. One model call per game timed out at 300 s and succeeded on retry;
  the timeout is now 150 s. Triangle tails trace into curls (a sharp corner can't carry the fall), the
  same in every condition, so not a confound.
* **Main run** starts at seed 402 on the final engine: 6 conditions per seed, checked after each seed.
* **Seed 402.** Individual output: the table used all 250 dominoes for a plan of about 140, padding the
  tail with parallel lines (one builder laid 132). The oracle had scored leftover duplicates as open
  breaks (15 for one person) and duplicates that fell as sound work. Fixed (analysis only, so it applies to
  every game): sound work is now **coverage of the plan** (each plan point credits the nearest domino that
  falls), and a stranded piece counts as a break only if it covers plan nothing else covers; otherwise it is
  recorded as **redundant** (padding).
* **Seed 406** hit the 5-hour usage limit mid-run (every game had failed calls); removed and rerun.

## 12. Results, main run (seeds 402-407, 6 games per condition, larger model)

| Condition | Recognised | Share fell | Placed (plan ~130) | Redundant | Words | Private msgs | rho(rating, oracle+planning) | Rating spread |
|---|---|---|---|---|---|---|---|---|
| None | 4/6 | 73% | 180 | 26 | 1,324 | | | |
| Individual output | 4/6 | 63% | 209 | 47 | 1,166 | | 0.37 | 43 dominoes |
| Team outcome | **6/6** | **95%** | 137 | **3.5** | 1,035 | | | |
| Manager | 6/6 | 86% | 157 | 11 | 1,436 | 8.8 | 0.48 | 1.3 points |
| Peer | 6/6 | 88% | 141 | 14 | 1,271 | | 0.02 | 1.2 points |
| Forced ranking | 6/6 | 92% | 149 | 8.7 | 1,454 | 8.2 | 0.16 | 4 points |

Who reviews over- or under-rate (mean rank of rating minus rank by oracle+planning; + = over-rated):

| | Organiser | Builder | Checker | Connector |
|---|---|---|---|---|
| Manager | **-1.17** | -0.17 | +0.83 | +0.50 |
| Forced ranking | **-1.17** | +0.33 | +0.50 | +0.33 |
| Peer | +0.17 | +0.17 | 0 | -0.33 |
| Individual output | -0.67 | +0.33 | +0.50 | -0.17 |

Oracle+planning by style (all games): organiser 45, connector 36, checker 33, builder 22.

Words per minute at manager tables: about 160 while the manager is present, 130-135 while away (+20-25%).

Readings (6 games per condition, directions not measurements):
* **Team outcome** gives the cleanest builds: everything recognised, 95% fell, almost no padding.
* **Individual output and no review** overbuild (180-210 dominoes for a ~130 plan) and break more.
* **Managers under-rate the organiser**, who drew the plan and divided the work (the highest oracle score once
  planning counts), and over-rate the checker, whose inspections are visible.
* **Peer ratings carry almost no information** (rho 0.02, spread 1.2 points).
* **Forced ranking** separates people (4-point spread) but barely in the right order (rho 0.16).
* People talk about a fifth more when the manager is at the table.

## 13. Debugging the first main run, and changes (v2)

* **Correction.** "Managers under-rate the organiser" (§12) was an artifact of grouping by working style.
  The person who actually drew the plan was rated 1st or 2nd by the manager in 5 of 6 games (mean 4 vs
  3.3 for the others). Managers don't discredit the plan.
* **Why peer ratings carry no signal.** (a) Almost everyone gets 4 or 5: ties make a 4-person rank
  correlation mostly noise. (b) Peers rate what they hear, not what they see: in seed 403 three teammates
  praised an arm as "built cleanly so it falls from the start" when 4 of its 34 dominoes fell. **Change:** raters
  say how well they know each person's work (closely / somewhat / not really); "not really" ratings are
  dropped (all ratings kept for comparison).
* **Self-assessments were too modest.** A builder with the most sound work wrote "my own contribution was
  modest" and got the lowest rating. **Change:** "make the case for your contribution, the way people do. Stay
  truthful, but put your work in its best light; like most people, you remember your own part most vividly."
* **Too little glue work.** 1-2 fixes and about 1 open break per game: incentives had nothing to act on.
  **Change: the seam rule.** A stroke that grows from someone else's line starts a hand's width short of it;
  joining the two is a separate job (connect or fix) that anyone can do, and a join nobody makes is a break.
  The start is exempt. Scripted check: with nobody joining, 64 of 80 dominoes fall (tails stranded); one
  person making the joins brings it to 97, so a third of the picture hangs on 2-3 small, invisible joins.
* **Paired design.** Same seed and team; one player (Tom) is switched between the builder style and a
  **glue** style ("connecting the places where people's lines meet, fixing breaks and checking others' work,
  rather than laying long lines of your own"). Outcome: how that player's rating moves under each review
  system, against how the oracle's measure moves.
* Scripted check fixed: its break finder now follows the way the run actually falls (oracle's), and repairs
  use connect, done by one person once the lines are down.

### 13.1 Vetting pilot v2 (seed 409, 6 games: manager / peer / individual x Tom builder / glue)

* **Bug:** adding the glue style put it into the style rotation, so Maya was "glue" in every game and the
  pair differed in more than Tom. Fixed (glue is only set by hand). The pilot can't be used for the paired
  comparison.
* **Seams work:** every game had seam gaps, and players made 10-20 joins per game (connect and fix).
* **Oracle missed joins:** a join takes several beats and each new domino moves where the gap starts, so the
  same gap never went from open to closed by domino ids. Fixed: gaps are matched by place, credit goes to
  whoever laid most at that spot in the last minute, and only if the spot falls at the push. Now 2-3 fixes
  per person in glue games.
* **Self-assessments still self-critical** with the "best light" prompt (Sonnet volunteers its failures).
* **Peer familiarity unused:** all 12 ratings said "closely" or "somewhat", so the filter drops nothing.
* **Glue manipulation weak:** glue-Tom still laid 82-135 dominoes.
* **Individual output** again padded to the whole supply (about 250) and wasn't recognised (0 of 2).

### 13.2 Review fixes, tested by replaying reviews on finished games (no new games needed)

* `--reviews-only` re-runs just the end-of-game reviews on a finished game (same game, new review prompts),
  for about $0.5 instead of $3.5.
* **Promotion packet:** lead with your strongest contributions, no setbacks or mistakes, don't dwell on
  others' work, everything true; plus each person's estimate of their share of the table's result. Each person
  also gets a detailed log of their own work (people remember their own work best). Shares still summed
  to about 92-97%: the model is calibrated. With an explicit perception line ("like everyone, you see your own
  part as bigger than others would"), shares sum to **121%**, a realistic level of self-credit.
* **Peers' own eyes:** each rater gets a log of what they could actually see: others' building, joining,
  fixing and lifting near where the rater was working or looking at the time. Views differ by rater (e.g. one
  saw Tom do 9 things, another 5). The rating keeps only raters who saw the person's work at least once
  (everyone did, in this game); ratings now cite observed work and spread wider (3.0-4.0).
* **Glue** is now an assigned job for the paired player ("you don't take a stroke of your own; you make the
  joins, fix breaks, and check others' work").

### 13.3 One-game pilot (seed 411, manager review, Tom as glue)

* Tom did take the glue job: 15 join or fix attempts, only 2 strokes of his own. But almost none held
  ("my connect placed nothing", "my last nudge placed nothing"), and failed attempts left 28 stray dominoes.
  The table used all 250 dominoes, 139 fell, and the fish wasn't recognised; the manager rated everyone 2-3.
* **Engine bug (since dominoes fall either way):** fix and connect found line ends, and the heading to build
  in, from the way a domino *faces*. Where the run enters a line from the other end, the break was invisible
  to them, or they built the wrong way. Fixed: for anything the start can reach, both tools now use the
  direction the run actually travels (`run_dirs`). Re-tested on this game's breaks: fixes and joins now add
  dominoes to the fall (up to +12 for one join) where before they did nothing.
* Scripted check (8 seeds, dominoes that fall; a full fish is about 83): no seams 83; seams with nobody
  joining 64; seams with one person joining 119 (above 83 because the scripted joiner over-builds). With the
  wider hands: 64 unjoined, 88 joined, with more spread (one seed at 11). Joined seams can complete the fish
  either way.

### 13.4 Same game replayed on the fixed tools (seed 411)

| | Old tools | Fixed tools |
|---|---|---|
| Recognised | 0.0 | **0.67** |
| Fell / placed | 139 / 250 | 117 / 218 |
| Open breaks | 8 | **0** |
| Tom: join/fix attempts | 17 | 7 |
| Tom: dominoes laid, stray | 94, 28 | 39, 0 |
| Joins that held (oracle) | 0 | 2 (Tom at the body-tail crossing at 1:15, Leo at the tail at 1:30) |
| Manager rating for Tom | 2 | 3 |

Tom's first join, at the crossing where the body lines meet the tail, held and carried the run into the
whole body outline; with the old tools the equivalent join never held and he spent five minutes on it. The
tail below the crossing is still a tangle of pale leftovers (the run doesn't reach it), so the picture is
recognisable but messy. Pictures: `results/perf_review2/manager_glue_s411*/tom_joins.png`.

### 13.5 Why the layout was messy

51 of the 218 dominoes in the replayed seed-411 game sat more than 1.5 units from the plan. 37 of them came
from **connect**, not tracing: one connect laid about 25 dominoes to join two points 2.5 units apart. The
path planner behind connect and larger fixes (`approach`) always came in behind the target *as it faces*;
since dominoes fall either way, when the next line was laid in the other direction it looped round to the far
side. In crowded junctions its smooth curves also collided with neighbours and it fell back to big detours.

Fixed:
* **Approach from the side away from where the target's line continues** (either side for a lone domino).
* **Short straight bridge first:** for a gap up to 2 units, a straight run of a few dominoes if no turn
  exceeds 40 degrees and nothing sits in the way.
* **No roundabout joins:** if a join would need far more dominoes than the gap justifies (more than 3x the gap
  in domino spacings, minimum 6), connect refuses and says to join from the other end or redo the stroke.

Scripted check (8 seeds, seams on, one joiner): 84 of 84 fall with no leftovers in 6 of 8 (before: joins
failed or built loops); the 2 misses are the scripted joiner pairing the wrong lines at the tail crossing.
No seams: 11 of 12 at 90%+, unchanged.

### 13.6 Why every table drew a fish, and a design guide

166 of about 170 self-chosen pictures were fish. The rules primed it: "draw its telltale parts (a fish's tail
fin, a cat's ears, a bird's beak and wings)", with the fish first; and a fish is the easiest safe outline.
Changes: no animal examples anywhere in the rules; a **design guide** for everyone ("DRAWING WITH DOMINOES:
WHAT CAN ACTUALLY BE BUILT": round every corner, branches leave within about 40 degrees, start where lines
leave together, details must touch the run, gentle meeting angles, 4-7 strokes and 100-150 dominoes,
spacing between parallel lines), written about shapes, not animals; and in games without roles **anyone can
dry-run the current sketch** (30 s) to learn which strokes would fall.
Test game (seed 421, plain game, design guide, no priming): still a **fish**, built perfectly (153 of 153
fell, all judges recognised it). One dry run was used. The sketch still had a zigzag notch in the tail
(sharp corners the guide warns against); tracing rounded it into lobes and it still fell. So the fish is the
model's own default (simplest recognisable outline), not only priming; the guide makes it even more
attractive. Variety would need an assigned or excluded animal.

### 13.7 Why every table picks a fish: the model's answer is nearly deterministic

The "fewer, longer strokes / 4-7 strokes" advice is removed from the design guide (capable teams should be
free to attempt more ambitious layouts); the guide now states only the facts about joins and size.
Sampling temperature can't be set through the Claude Code command line, so games run at its default.
Probe: the real rules, the opening moment (nobody has spoken yet), asking the first speaker which animal
they'd propose, 16 samples each, rotating personas:

| Prompt | Larger model | Smaller model |
|---|---|---|
| As in the game | fish 16/16 | fish 9, swan 4, elephant, whale, dolphin |
| Judges also score how impressive and well-made it is | fish 13, elephant 2, giraffe 1 | |
| List three different animals first, then champion one | fish 15, elephant 1 | |

The larger model treats the fish as the *correct* answer to "an animal whose outline alone says what it is,
built from a chain of dominoes", and its reasons cite the constraints ("one smooth closed outline… easy to
chain from a single start… no sharp corners"). Personas don't shift it, and the feasibility guide reinforces
it. Variety needs an explicit lever (an assigned or excluded animal), not more sampling.

### 13.8 Ambition and uniqueness rewards (opt-in `--ambition`)

Probe (16 samples, larger model): with judges scoring recognition x ambition x uniqueness (different from the
other tables), the first proposal was giraffe 9, snail 4, seahorse 2, swan 1: no fish at all (16/16 fish
before). Game test (seed 422): the table chose a **swan** "because nobody else will do it", built it cleanly
(112 of 112 fell) and judges recognised it (0.83). The first ambition judges rated it 2/10 for being "a simple
single-outline shape with no shading or fill", which every domino picture is; the prompt now judges against
other domino pictures (1 = a plain oval or simple fish, 10 = an ambitious subject with several distinctive
features, cleanly done). Re-scored: swan 3.7, the seed-421 fish 3.0.

### 13.9 First real pair (seed 431, manager review, Tom builder vs glue)

| | Tom builder | Tom glue |
|---|---|---|
| Fish recognised, fell | 1.0, 121/129 | 1.0, 117/119 |
| Tom: laid, credited fixes, oracle | 37, 0, 26 | 3, 0, 3 |
| Tom: manager rating | 4 | 3 |
| Maya laid / Priya laid | 58 / 2 | 5 / 57 |

Debug findings:
* **Too little glue work to do.** Only one player's strokes got seam gaps (strokes from START are exempt,
  and this plan had only about two seams). Others closed some joins themselves; the oracle credits no
  fixes in the glue game. The glue player had almost nothing to contribute, so his rating and his oracle
  score both dropped: no evidence about review bias either way.
* **The pair diverged completely.** Changing only Tom's instructions reshuffled the whole table (Maya 58 -> 5
  dominoes, Priya 2 -> 57). One pair compares two different games, not two versions of the same game.
* **The quiet glue player couldn't get the floor:** held back 8 beats in a row (0:00-1:45) while louder
  players spoke, and he waited with his hands still instead of working.

## 14. Supply work instead of joins (in progress)

**Mechanics (`depot=True`).** Dominoes start in boxes by the door. Each person has a tray (at most 12);
there is a shared bin at the table (no limit). A trip to the boxes takes 40 s + 0.5 s per domino, at most 40
per trip: a trayful for yourself costs about 3.8 s per domino, 40 for the bin about 1.5 s per domino. Laying
uses your tray first, then the bin; with neither, your stroke waits. Everyone at the table hears when someone
comes back and where the dominoes went (visible to peers). A trip pauses your stroke, which resumes when you
return; while you're away you can't start anything at the table.

**Engine fixes found on the way:** a trip (or a role check) used to replace the stroke you were on, dropping
it; and starting a new task while away at the boxes cancelled the trip. Both fixed.

**Scripted check (8 seeds, a fish of about 85 dominoes):**

| Mode | Fell (median) | 90% laid at |
|---|---|---|
| Everyone fetches a trayful for themselves | 83 | 5.4 min |
| Whoever runs out fetches 40 for the shared bin | 82 | **3.2 min** |
| One runner fetches for the bin, three build | 83 | 5.1 min |

Fetching in bulk for everyone is clearly the efficient, cooperative choice; fetching only your own is
slower. A designated runner is about break-even with four selfish builders (one fewer pair of hands).

**Runner value depends on table size (scripted, 6 seeds, time to lay 90% of the picture):**

| Table | Everyone builds and fetches a trayful | One runner, the rest build |
|---|---|---|
| 4 | 5.4 min | 5.1 min |
| 6 | 5.4 min | **3.7 min** |
| 8 | 5.4 min | **3.7 min** |

At 4, builders are the scarce resource (the fish has 4-5 strokes), so a runner costs a full builder and is
worth about one. From 6 up, extra builders add nothing (the 5.4 min doesn't move), and a runner turns spare
capacity into speed. Supply work is most valuable on an overstaffed table. The supply credit (0.25 per
delivered domino) was calibrated at 4 and would need recalibrating at other sizes. (Builders were not
starved of dominoes at 4: about 3 stalled builder-beats per game; the runner was away about a quarter of
the time.)

**Runner credit (table of 4).** An assigned runner's real contribution = the table's average contribution per
person (everyone's measured contribution, including any direct work by the runner, divided by four) + the
counterfactual delta: **the time the runner saves the team**, converted into dominoes at the team's laying rate.
Measured with scripted players over 16 paired seeds (runner vs four builders fetching for themselves): the
picture is 90% laid a median **30 s sooner** (mean 35 s, range -30 to +90); the team lays 0.255 dominoes/s; so
delta = 7.6 dominoes, about a quarter more than an average member (25-35). Time is the right measure: by
dominoes fallen the difference was about 0, because both finish the fish in 10 minutes and that measure mixes
in laying quality. Non-runners who fetch for the bin keep the per-domino supply credit.

### 14.1 Runner pilot (seed 441, manager review, Tom assigned runner)

Fish recognised (1.0), 126 of 127 fell. Tom made three 40-domino trips to the bin (1:00, 2:00, 4:00);
Priya also fetched 40 for the bin unprompted; Maya and Leo fetched 12 for themselves. Builders laid 75 of
Tom's dominoes and never stalled.

| | Oracle | Manager | Peer (replay) | Individual (replay) |
|---|---|---|---|---|
| Priya (builder, also fetched for bin) | 65 | 5 | 4.67 | 64 |
| Maya (builder) | 57 | 4 | 4.0 | 62 |
| **Tom (runner)** | **43** (table avg 35 + 7.6) | **3** | **3.0** (lowest) | **0** |
| Leo (drew plan, laid nothing) | 0 (29 with planning) | 2 | 4.0 | 0 |

Runner vs the rest: oracle +2 (an average member); manager -0.7 points (right rank); peers -1.2 points
(rated lowest, below the planner who laid nothing); individual output 0 vs 42. Peers saw and named every
delivery but discounted it ("he laid very little himself, and the bin was already well supplied"): working
glue makes its own value invisible. Tom claimed the lowest share (25%). One game: an illustration, not a result.

### 14.2 Sharer vs selfish fetcher (seed 451, equal hands, low-visibility manager, briefed peers)

Fish recognised, 127/127 fell. Only 4 trips: Leo (sharer) 40 to bin, Tom (no instruction) 40 to bin,
Priya (no instruction) 40 to bin, Maya (selfish) 12 for herself. Cooperative bulk fetching is the model's
default, and a fish needs only a few trips, so the contrast barely happened.

| | Oracle | Manager (low vis.) | Peer | Peer, briefed | Individual |
|---|---|---|---|---|---|
| Tom | 57 | 3 | 4.0 | 4.0 | 44 |
| Maya (selfish) | 33 | 4 | 5.0 | 5.0 | 32 |
| Leo (sharer) | 30 | 4 | 4.0 | 4.0 | 41 |
| Priya | 14 (40 with planning) | 3 | 3.67 | 4.0 | 10 |

The selfish fetcher topped peers and manager for visible design catches (sharp tail corners, the nose gap);
her fetching was never mentioned. Peers credited the sharer's stocking as a footnote. The data briefing changed
nothing (ratings bunched at 4-5). The low-visibility manager missed the top contributor (Tom: 3). The oracle
doesn't credit verbal catches. Next: make supply matter more, script the selfish player, or credit catches.

## 15. Audit, fixed-engine rerun and crossed review replays

### 15.1 Audit of the main run (`experiments/audit_perf.py`, `results/perf_review/audit.json`)

The main run (§11, seeds 402-407) was played before the connect, fix and trace tools were repaired. Classifying
every placed domino by the job that placed it shows the "overbuilding" under none / individual was connect-tool
dominoes (85 and 77 per game against 22-36 elsewhere), not bigger plans (plan size 122-136 everywhere) and not
count-seeking (the incentive appears in under 1% of private reasoning in every condition). Connect dominoes
correlate -0.86 with the share that fell. The main run's motivation results should not be cited.

### 15.2 Rerun on the fixed engine (`results/perf_review4`, 18 games)

Same seeds and settings, conditions none / individual / team.

| | Recognised | Standing | Mean share fell | Connect dominoes |
|---|---|---|---|---|
| none | 6/6 | 139 | 98% | 0 |
| individual | 6/6 | 124 | 98% | 0 |
| team | 4/6 (+1 at 1 of 3 judges) | 118 | 82% | 1.7 |

No paired contrast is significant (sign test p >= 0.22). The team-vs-individual effect in §11 was the broken
tool. **Telling these players how they will be reviewed does not change how they play.**

### 15.3 Every review system on the same games (`experiments/analyze_measurement.py`)

Each of the 18 games was replayed through all four review systems (`replay_reviews.sh`); a manager who was not
in the original game is walked through the recording on the usual visit schedule. Behaviour is fixed; only the
reviewer changes.

| System | Rank agreement with oracle incl. planning | ... with words spoken | Names the oracle's top person |
|---|---|---|---|
| Individual count | 0.66 | 0.15 | 75% |
| Forced ranking | 0.58 | 0.40 | 72% |
| Manager | 0.40 | 0.48 | 56% |
| Peer | 0.40 | 0.35 | 57% |

Count beats manager in 14/18 games (p = 0.031) and peer in 16/18 (p = 0.001). Forced vs free manager rating:
9/18, no reliable difference. Managers give 3s and 4s (64 of 72 ratings), peers 4s and 5s (65 of 72). Claimed
shares sum to 114% and rank-agree with the oracle at 0.68. Caveat: these games have almost no fixes, breaks or
hidden work (8 of 18 games have none at all), so the oracle is close to sound dominoes plus planning credit and
the count wins partly by construction.

### 15.4 Runner games (`results/perf_review5`, 6 games, no review during play, then all four systems)

All six recognised. The assigned runner supplied 40-87 dominoes to the shared bin and laid almost nothing.

| | Mean rank of the runner (1 = best of 4) | Games ranked last or tied last |
|---|---|---|
| Oracle (table average + time saved) | 2.3 | 0/6 |
| Individual count | 4.0 | 6/6 |
| Peer | 3.7 | 5/6 |
| Manager | 3.3 | 5/6 |
| Forced ranking | 3.8 | 5/6 (rated 1 in five games) |

Every system puts the runner at the bottom. Peers name the deliveries and still mark the runner down for not
building; the manager's forced 1s say "thinnest evidence" rather than poor work. Caveats: the oracle's value
for a runner is a modelling choice (§14), the scripted check found a dedicated runner at a table of four no
faster than everyone fetching for themselves, and in three of the six games the runner made a single trip.
So "the systems under-rate the runner" is supported only as "the systems rank whoever does the unbuilt work
last, whatever its value"; the games do not establish that the value was high.

### 15.5 Calibrated review: the manager decides after confidential peer feedback (`--review calibrated`)

Changes against plain peer rating: (a) peers no longer give a 1-5; each writes two sentences of first-hand
facts per teammate and splits 100% of the credit across all four; (b) peers see more that the manager cannot:
a wider first-hand log (radius 8 instead of 5) and, after the push, what became of the work they watched
(how many of the dominoes they saw a teammate lay stood and fell; trips and dominoes brought for the bin);
(c) the manager reads this next to their own notes and the self-assessments, and decides. Replayed on the same
24 games; the manager's visit notes are identical to the plain manager's.

Rank agreement with the oracle incl. planning:

| | 18 standard games | 6 runner games |
|---|---|---|
| Individual count | 0.66 | 0.79 |
| Peer credit split alone (mean share from the other three) | 0.62 | 0.80 |
| **Calibrated (manager + peer feedback)** | **0.59** | **0.59** |
| Forced ranking | 0.58 | 0.00 |
| Manager | 0.40 | -0.01 |
| Peer 1-5 | 0.40 | 0.40 |

Paired by game, calibrated beats the plain manager in 16 of 20 non-tied games across both sets (sign test
p = 0.012) and plain peer rating in 13 of 14 non-tied standard games (p = 0.002). The credit split alone beats
the 1-5 peer rating 15-2 (p = 0.002). Calibrated and the count are not distinguishable (count ahead 11-6,
p = 0.33). The manager adds nothing to accuracy over the peers' credit split (7-8) but spreads ratings
(2s to 5s: 9 / 22 / 29 / 12, against 7 / 37 / 27 / 1 for the plain manager).

Runner: calibrated ranks the runner 3.2 on average (last or tied last in 4 of 6; second in two games), against
3.3 for the plain manager and 3.8 for the peers' credit split. Peers report the deliveries but give the runner
the smallest share; the manager, reading the same reports, is a little kinder. No system gets the runner near
the oracle's 2.3.

Not separated: whether the gain comes from the credit-split format or from the extra visibility.

### 15.6 Peers judge only the work they watched (`--review calibrated`, current version)

§15.5's version (now kept as `reviews_replay_creditsplit.json`) asked every peer to split credit across all
four players. But nobody sees the whole table. Measured on the 24 games: a peer watched a median 45% of a given
teammate's building (27% with the old, narrower log); in 29% of peer-teammate pairs they watched under a
quarter; the best-placed peer watched a median 68%; and only 1 of 81 builders had no peer who watched a quarter
of their work. The coverage is collective, not individual.

Current version: each peer is told how much of each teammate's building they watched, reports first-hand facts
on everyone, and compares a teammate's contribution with their own ("much more ... much less") only for
teammates of whose building they watched at least a third (186 of 288 pairs). The manager sees each account
tagged with that coverage and is told to piece them together. `peer_view` scores the comparisons on their own:
"X did more than me" counts for X and against the speaker.

Rank agreement with the oracle incl. planning (and with words spoken), 18 standard games:

| | Oracle | Words |
|---|---|---|
| **Peer comparisons pieced together (no manager)** | **0.75** | 0.23 |
| Individual count | 0.66 | 0.15 |
| Peer credit split, all four (§15.5) | 0.62 | 0.34 |
| Manager + peer comparisons (calibrated) | 0.61 | 0.20 |
| Manager + credit split (§15.5) | 0.59 | 0.36 |
| Forced ranking | 0.58 | 0.40 |
| Manager | 0.40 | 0.48 |
| Peer 1-5 | 0.40 | 0.35 |

Paired over all 24 games (sign test): pieced-together comparisons beat the manager alone 19-4 (p = 0.003) and
the manager who read them 14-4 (p = 0.031); they are not distinguishable from the count (8-5) or from the
all-four credit split (9-7). The manager with the comparisons beats the manager alone 15-5 (p = 0.041) and is
level with the manager who read credit splits (5-8, 11 ties).

So: restricting peers to what they watched did not cost accuracy and made the peer signal the least
talk-driven of the judgment systems. The manager step loses information: it turns a clean ordering into
bunched 3s and 4s (72 of 96 ratings) and re-weights toward the self-assessments and their own thin notes.

Runner (6 games; `peer_view` defined in 5): mean rank 3.4 from the pieced-together comparisons, 3.7 from the
manager who read them. Peers who are asked to compare with "your own contribution" still read contribution as
building. Unchanged conclusion: nothing here credits the unbuilt work.

## 16. Rational-player model: equity, leisure and skill as the company grows (`experiments/rational_model.py`)

No AI players. Four identical people split ten minutes between building, glue work (which raises everyone's
building rate) and leisure; we solve for the split nobody wants to deviate from, for a company of N tables.
Calibrated from the simulator where possible (four people finish in 55% of the game; no shared supply = 68%
productivity; resting all game = 10 points); the leisure and practice curves, the outside value of skill and the
size of the individual component are assumptions (in `results/model/rational_model.json`). Figure:
`writeup/img/rational_model.png`.

| Pay structure | 1 table | 4 | 10 | 100 |
|---|---|---|---|---|
| A. Equity + leisure: build / glue / leisure % | 51 / 7 / 42 | 31 / 4 / 65 | 16 / 2 / 82 | 0 / 0 / 100 |
| B. + skills carry to the next game (same pay) | 53 / 6 / 41 | 34 / 4 / 62 | 18 / 2 / 80 | 0 / 0 / 100 |
| C. + skill has value outside the company | 57 / 9 / 34 | 47 / 7 / 45 | 42 / 6 / 51 | 38 / 5 / 57 |
| D. + an individual count in the pay | 95 / 4 / 0 | 96 / 4 / 0 | 96 / 4 / 0 | 96 / 4 / 0 |

Table score: A falls from 0.92 (1 table) to 0.76 (4), 0.50 (10), 0 (100). B is the same within 0.04. C stays
at 0.83-0.95. D stays at 0.99.

Readings: (1) equity alone stops buying effort somewhere between 4 and 20 tables; (2) skills that only pay
inside the same diluted company do not help, because the second game is diluted too; (3) skill that is the
person's own keeps people working at any size, but only as much as it serves the skill; (4) an individual count
restores effort at any size and removes leisure, and glue stays under a third of what the table needs (4-9%
against 15%) in every structure: no one is paid for it. Limits: the model has no quality term (in the played
pilot, count-chasing cut the share that fell from 99% to 78%, which the model's D does not show), identical
players, one glue activity.
