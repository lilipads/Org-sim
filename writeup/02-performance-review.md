# Experiment 2: what a performance review can and cannot see

Lab report. The game and engine are those of [experiment 1](01-overstaffing.md): a table of four AI players has
ten minutes to build a domino picture of an animal; the start domino is pushed and blind judges guess the
animal from what fell. Design history, pilots and dead ends are in
[`PERF_REVIEW_STUDY.md`](../PERF_REVIEW_STUDY.md).

## Summary

1. **Judges who see everything still disagree about who contributed.** Six defensible ways of scoring
   contribution, all with full knowledge and the ability to replay the game, name the same top contributor
   in 16 of 46 games.
2. **A manager's rating is limited by the rating step, not by what the manager sees.** A manager who watched
   the whole game was no more accurate than one who dropped by and listened.
3. **Asking peers to compare teammates with themselves was as accurate as counting output.** It looked
   better than a manager's rating, though not reliably so at this sample size.
4. **When promotion was each player's only goal, players moved effort toward what the review rewarded.** The
   review that measured well (peer accounts read by a manager) also produced the best pictures, in three of
   three seeds.
5. **The AI players would not withhold effort.** A rational-player model says equity stops paying for effort
   between 4 and 20 tables; the AI players kept building at 100.

Much of 3 to 5 is what the rules of each review imply, and a rational model reaches it without playing any
games. Result 1 is the one the simulator was needed for.

## Setup

**Review systems.**

| System | What is rated |
|---|---|
| Individual count | Each person's dominoes that fell |
| Team outcome | Everyone gets the table's score |
| Manager | Visits the table part of the time, reads a promotion-style self-assessment from each player, rates 1-5 on impact, execution, collaboration and leadership |
| Forced ranking | The same manager, required to give one 5, two 3s and one 1 |
| Peer rating | Each player rates the other three 1-5 |
| Peer accounts | Each player tells the manager, in confidence, what they saw each teammate do, and says whether that teammate contributed more or less than they did themselves. The manager rates. |

**Two kinds of run.**

- *Replays* hold the game fixed and change only the reviewer. A finished game is scored by every review
  system and every setting, so differences are differences in measurement. 24 games: 18 standard, and 6 in
  which one player was assigned to fetch dominoes for the others.
- *Played games* tell the players how they will be reviewed, in detail, and make that review their only
  goal. Differences include how people adapt. Six review conditions on the same three seeds, plus pilots.

**Players.** Four per table with different hand speeds and accuracy. In played games dominoes have to be
fetched from boxes by the door: a trayful of 12 for yourself takes 46 seconds, a load of 40 for the shared
bin takes 60.

## Result 1: six all-knowing judges, one question, different answers

To score a review system we needed the true contribution of each player. We could see every domino, who laid
it and when, and replay the push under any counterfactual. Settling on a definition still took several
rounds of argument, because each rule we tried was unfair to someone:

- **The tail that never fell.** A player lays a long section perfectly; someone upstream leaves a gap; none
  of it falls. Counting what fell gives that player nothing.
- **Remove the person and replay.** This favours whoever built near the start, since everything downstream
  depends on them, whatever its quality.
- **The repair.** Closing one gap can release a hundred dominoes or three, depending only on where it is.
- **The plan.** One person draws the picture everyone traces and lays nothing.
- **The runner.** A player who fetches for the table lays nothing; their value depends on what you assume
  they would have done otherwise.
- **The catch.** "That corner is too sharp" changes the outcome and leaves no trace on the table.

We turned six of these positions into judges and scored all 46 games played on the current engine.

| Judge | Credits a player with |
|---|---|
| What fell | Their dominoes that fell |
| What was laid right | Their dominoes that fall once every upstream gap is bridged |
| Net of repairs and gaps | The above, plus repairs that released a stranded section, minus gaps they left open |
| Net, plus planning | The above, plus a share for drawing the plan (the reference judge in results 2-3) |
| Remove the person | How many fewer dominoes fall with their dominoes taken off the table |
| Shapley split | Their average marginal contribution over every order of joining the table |

![One game scored by six judges](img/judges_exhibit.png)

In the game above a gap near the start stranded the picture. Sofia laid most of what was laid correctly and
gets 83% from one judge and 8% from another.

| Across 46 games | |
|---|---|
| All six judges name the same top contributor | 16 games |
| All six name the same bottom contributor | 19 games |
| All six give the same full order | 6 games |
| One judge's clear top is another judge's clear bottom | 12 games |
| Mean rank agreement between two different judges | 0.65 (lowest pair 0.48) |
| Gap between the most and least generous judge for one person's share | median 20 percentage points |

![Agreement between judges](img/judges_matrix.png)

The judges fall into two camps: those that ask "what did you lay, and was it sound" and those that ask
"what would be missing without you". Within a camp they agree closely; across camps agreement is about 0.5.

## Result 2: the manager's limit is the rating, not the view

On the same 18 standard games we varied only how much the manager saw.

| Manager | Rank agreement with the reference judge |
|---|---|
| Hears the talk, at the table 15% of the time | 0.24 |
| Hears the talk, 33% | 0.40 |
| Hears the talk, 67% | 0.25 |
| Also watches who does what, 33% | 0.44 |
| Also watches who does what, 67% | 0.25 |
| Watches everything, the whole game | 0.45 |
| Watches everything, the whole game, forced to rank | 0.39 |
| *Individual count, for reference* | *0.66* |

No setting was reliably better than another (paired sign tests, all p > 0.4). The whole-game manager lost to
the count as the others did.

One manager's notes show where the information goes. This manager was at the table two-thirds of the time
and saw the work. The notes identify who built the picture and say of Jack "I only saw the call, not the
work".

| Player | Dominoes laid soundly | Manager's rating | Manager's reason |
|---|---|---|---|
| Hana | 72, and drew the plan | 5 | "strongest on execution and impact" |
| Sofia | 37 | 4 | "careful, reliable and collaborative" |
| Jack | 0 | 4 | "good timekeeping and supportive leadership" |
| Omar | 0 | 3 | "I never saw what he did" |

Ratings bunched: 64 of 72 ratings from the standard manager were a 3 or a 4.

## Result 3: peers who compare, not rate

Peer 1-5 ratings were no better than the manager's (0.40; 65 of 72 were a 4 or a 5). Replacing the rating
with a comparison changed that.

- No player sees the whole table. A peer watched a median 45% of a given teammate's building, and under a
  quarter in 29% of pairs. The best-placed peer watched a median 68%, so together they cover most of it.
- Each player says, for each teammate, whether that teammate contributed much more, more, about the same,
  less or much less than they did themselves. "X did more than me" counts for X and against the speaker.

![Review systems against the judges](img/review_accuracy.png)

| System | Rank agreement with the reference judge | With words spoken |
|---|---|---|
| Individual count | 0.66 | 0.15 |
| Peer comparisons, pieced together | 0.66 | 0.25 |
| Manager who read the peer accounts | 0.48 | 0.13 |
| Manager, forced ranking | 0.58 | 0.40 |
| Manager alone | 0.40 | 0.48 |
| Peer 1-5 rating | 0.40 | 0.35 |

- The count and the peer comparisons agree with the judges about as well as the judges agree with each
  other (0.65). The manager alone is below the lowest pair of judges.
- The peer comparisons beat the manager alone in 16 of 23 games across all 24 (p = 0.09), and the manager
  who read them beat the manager alone in 13 of 20 non-tied games (p = 0.26). Both point the same way;
  neither is reliable at this size. The count beat the manager alone in 14 of 18 (p = 0.03).
- The manager's own rating step lost part of what the peers supplied: 0.48 after the manager, 0.66 before.
- Restricting comparisons to peers who had watched at least a third of a teammate's work did not change
  accuracy (same result in 17 of 23 games).
- Giving peers a summary of how much of the work they had watched actually fell raised the peer figure to
  0.76 and the manager who read them to 0.61 (better than the manager alone in 15 of 20, p = 0.04). That
  summary is computed from the same push the judges score, so the table reports the figures without it.
- In the six games with an assigned supply runner, every system ranked the runner at or near the bottom
  (mean rank 3.2 to 4.0 of 4). In three of those games the runner made one trip, so we do not claim the
  ranking was wrong.

## Result 4: what people did when promotion was the only goal

Announcing a review changed nothing by itself: 18 games under no review, individual count and team outcome
were indistinguishable, and the review appeared in under 1% of private reasoning. We then told players that
promotion was the only thing they cared about and described the review in detail.

![Behaviour under six reviews](img/stakes_behaviour.png)

| Review (3 seeds each) | Pictures recognised | Share fell | Trips for own tray | Words spoken |
|---|---|---|---|---|
| Individual count | 3 | 78%, 96%, 100% | 11, 6, 8 | 1,123 / 1,339 / 957 |
| Team outcome | 2 | 99%, 100%, 59% | 3, 2, 0 | 1,136 / 1,102 / 1,330 |
| Manager, listens | 3 | 95%, 99%, 100% | 1, 0, 1 | 1,803 / 1,838 / 1,472 |
| Manager, watches work | 2 | 79%, 97%, 96% | 1, 2, 2 | 1,688 / 1,675 / 1,780 |
| Manager, first 2:30 only | 1 | 49%, 48%, 98% | 5, 8, 2 | 1,497 / 1,289 / 1,265 |
| Manager + peer accounts | 3 | 100%, 100%, 100% | 0, 0, 1 | 1,183 / 1,798 / 1,222 |

Consistent in all three seeds:

- Under individual count, players fetched for themselves (6 to 11 trips against 0 to 3 under team outcome).
- Under a manager who listens, players talked about 50% more than under count or team outcome.
- Under a manager who reads peer accounts, every picture fell completely, and was 90% laid by 2:30 to 4:00
  against 3:15 to 8:45 elsewhere.

In two of three seeds, a manager who left after the opening was followed by a failed picture. Players said
what they were doing while the manager was there ("fetching 40 for the bin is visible, useful work the
manager sees now").

Three seeds show direction only. No test is possible at this size.

## Result 5: company size, by model and by play

Team outcome is how equity is meant to work. We asked how it holds up when the table is one of many.

**Model.** Four identical rational players split their time between building, shared work and leisure, and
are paid 100 x the company's score plus up to 10 points for leisure. We solve for the split nobody wants to
change.

![Rational-player model](img/rational_model.png)

| Pay | Share of time spent building at 1 / 4 / 10 / 100 tables |
|---|---|
| A. Equity and leisure | 51% / 31% / 16% / 0% |
| B. A, and practice makes you faster in the next game | 53% / 34% / 18% / 0% |
| C. B, and that skill has value outside the company | 57% / 47% / 42% / 38% |
| D. C, and part of the pay is an individual count | 95% / 96% / 96% / 96% |

- Equity alone stops paying for effort between 4 and 20 tables.
- Skill that only pays inside the same company does not help: the next game is diluted too.
- Skill the person keeps does help, at any size, as far as it serves the skill.
- Shared work stays at 4 to 9% of time under every pay structure, against about 15% that the table needs.

The model's leisure and practice curves, the outside value of skill and the size of the individual component
are assumptions. It has no quality term, so structure D looks better than played games suggest.

**Play.** We gave the AI players the same payoff, with a 30-second break worth half a point, and stated the
stake in points.

| | 1 table | 100 tables |
|---|---|---|
| Breaks before the picture was done | 3 | 6 |
| Breaks after | 29 | 49 |
| Picture 90% laid at | 4:45 | 3:15 |

At 100 tables one player reasoned that a break "is more than my marginal effect on the table's result",
took one, and went back to building. The model's player at 100 tables never builds.

## Limits

- **One game, one model family, a fish nearly every time.** Effect sizes do not transfer. The value is in
  the mechanisms made visible.
- **The reference judge is one of six.** Result 3's ordering holds against all six for the count, the peer
  comparisons (figure, bars), and does not for forced ranking, which ranges from 0.20 to 0.58.
- **Few seeds, many comparisons.** Six seeds give a best possible p of 0.03; no correction was made for the
  number of contrasts. Result 4 has three seeds.
- **Replayed managers never spoke to the players.** They could not ask questions or receive private notes,
  which understates a real manager.
- **The selfishness in result 4 is instructed.** The games show what such a player does under each review,
  not that people are like that.
- **The players under-state free-riding** (result 5), so played games are a poor guide to anything that
  depends on people choosing how hard to work.
- **An earlier 36-game run is not used.** It appeared to show count-padding; an audit traced it to a faulty
  tool.

## Reading

The usual account of a bad review is that the reviewer could not see enough. Here the reviewer who saw
everything did no better, and six judges who saw everything disagreed with each other about as much as a
count or a set of peer comparisons disagreed with any of them. Two things follow for this game. The order
of contributors is partly a choice of definition, made before anyone is rated. And the information a team
has about itself is held by its members in pieces; a format that collects comparisons from them appeared to
keep more of it than a 1-5 scale filled in by one observer, and matched a plain count.
