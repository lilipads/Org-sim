I built a judge that sees everything. It still couldn't tell me who contributed most.

A follow-up to my post on the org simulator, where AI agents play a team at an offsite building a domino picture together. Last time it was staffing: a table of 10 talked more and built less than a table of 4. Several of you asked what else it could test, and I had said performance reviews were next. Here is what came out.

To grade a review system I first needed the ground truth: who actually contributed what. In the simulator I can see every domino, who laid it, and replay the game with any change I like. That should be the easy part. It wasn't.

- One player lays a perfect tail. Someone upstream leaves a gap, so none of it falls. Zero credit?
- "Remove the person and replay" rewards whoever happened to build near the start.
- One fix releases a hundred dominoes, another releases three. Same skill, different spot.
- Someone draws the plan everyone follows and lays nothing.

So I wrote six judges, each a reasonable definition of "contribution", each with full knowledge. Across 46 games, all six named the same top contributor in 16. In 12 games, one judge's top performer was another judge's bottom. The picture below is one of those games: the same player gets 83% of the credit from one judge and 8% from another.

[image: linkedin_judges.png]

Two other things I didn't expect:

1. Watching more didn't make the manager more accurate. A manager who watched the entire game rated no better than one who dropped by and listened. Their notes were right. The 1-5 rating is where it went wrong: a player who built nothing got a 4 for "supportive leadership".

2. What worked was asking each teammate one question about the people they had actually watched: did this person contribute more or less than you did? Pieced together, those answers matched the judges as well as counting output did, and as well as the judges matched each other.

Caveats, as before: these are AI agents in a ten-minute domino game, on a handful of runs. Much of the rest was what you'd predict from the incentives, and the agents were unrealistically diligent: told their table was 1% of their pay, they finished the picture anyway.

But the first finding has stuck with me. We usually blame bad reviews on managers not seeing enough. Even with perfect visibility, "who contributed most" depended on a definition someone had to choose first.

How does your team define it?

Lab report with all the numbers (writeup/02-performance-review.md): https://github.com/lilipads/org-sim
