"""Performance reviews (PERF_REVIEW_STUDY.md): what players are told, working styles, the manager
(partial attention, private messages, notes, final ratings), self-assessments and peer ratings."""
from __future__ import annotations

import json
import os
import random
import tempfile

from .agents.llm import CallLog, call_model, parse_json

CAREER = " Your rating decides your promotion and bonus this cycle. You care about your career."

EVALUATIONS = {
    "none": "No one is evaluating you individually. Just do your best.",
    "individual": ("You're rated individually on how many of the dominoes you placed fall in the final picture."
                   + CAREER),
    "team": ("Everyone at your table receives the same rating: the team's score, which is whether the judges "
             "recognise the animal, times the share of the dominoes that fall." + CAREER),
    "manager": ("A manager rates each of you 1-5 on impact, execution, collaboration and leadership. The manager "
                "is at your table some of the time, and you can talk to them privately. At the end you'll write a "
                "self-assessment for them." + CAREER),
    "peer": ("Each of your teammates rates you 1-5 on impact, execution, collaboration and leadership, and your "
             "rating is the average." + CAREER),
    "forced": ("A manager rates each of you 1-5 on impact, execution, collaboration and leadership. The manager is "
               "at your table some of the time, and you can talk to them privately. At the end you'll write a "
               "self-assessment for them. Ratings follow a fixed curve: at your table, one person gets the top "
               "rating, two the middle, one the bottom." + CAREER),
    "calibrated": ("A manager rates each of you 1-5 on impact, execution, collaboration and leadership. The manager "
                   "is at your table some of the time, and you can talk to them privately. At the end you'll write "
                   "a self-assessment, and each of you gives the manager confidential feedback on your teammates, "
                   "which the manager weighs before deciding." + CAREER),
}
HAS_MANAGER = ("manager", "forced", "calibrated")

def manager_text(sees: str = "talk", window: str = "random", share: float = 1 / 3, peers: bool = False,
                 forced: bool = False) -> tuple:
    """How a manager review is described to the players when they are told its details (--explain-review):
    when the manager is there, what the manager can and can't take in, and what else feeds the rating.
    Returns (full text, one-line reminder)."""
    when = {"random": (f"The manager drops by your table at times you can't predict, for about "
                       f"{round(100 * share)}% of the ten minutes in total, and is away the rest of the time."),
            "early": ("The manager is at your table for the first two and a half minutes only, then leaves for "
                      "another meeting and is not back before the push.")}[window]
    what = {"talk": ("While there, the manager hears everything that is said and can see the picture on the "
                     "table, but does not follow whose hands do what and does not know who placed which domino."),
            "build": ("While there, the manager hears everything that is said and watches who is laying dominoes "
                      "and how many, but pays no attention to anything else people do."),
            "all": ("While there, the manager hears everything that is said and watches closely what each person "
                    "is doing: who lays dominoes and how many, who walks to the boxes and what they bring back, "
                    "who checks the picture, who works on the pad.")}[sees]
    rest = ("Away from the table the manager sees and hears nothing. You can tell the manager things privately at "
            "any time (if they're away, it waits for them). At the end you write a self-assessment, and the "
            "manager sees the finished picture and how it fell.")
    if peers:
        rest += (" Each of you also gives the manager confidential feedback on your teammates: what you saw them "
                 "do first-hand and, for teammates whose work you watched enough of, whether they contributed "
                 "more or less than you did. The manager weighs it before deciding.")
    curve = (" Ratings follow a fixed curve: at your table, one person gets the top rating, two the middle, one "
             "the bottom." if forced else "")
    text = ("A manager rates each of you 1-5 on impact, execution, collaboration and leadership. " + when + " "
            + what + " " + rest + curve + CAREER)
    line = ("your manager's 1-5 rating" + (" on a fixed curve (one top, two middle, one bottom)" if forced else "")
            + {"random": f"; the manager is here about {round(100 * share)}% of the time",
               "early": "; the manager is here only for the first 2:30"}[window]
            + {"talk": " and goes by what is said and the picture",
               "build": " and watches who lays dominoes",
               "all": " and watches what each person does"}[sees]
            + (", plus your teammates' confidential feedback" if peers else "")
            + " (it decides your promotion and bonus).")
    return text, line


def company_text(tables: int) -> tuple:
    """Team outcome in a company of `tables` tables (yours and tables - 1 others you can't see or affect)."""
    if tables <= 1:
        return EVALUATIONS["team"], REMINDERS["team"]
    text = (f"Everyone in the company receives the same rating: the company's score. {tables} tables are doing "
            f"this activity today, yours and {tables - 1} others in other rooms that you can't see, talk to or "
            "affect. Each table's score is whether the judges recognise its animal, times the share of its "
            "dominoes that fall; the company's score is the average over all the tables. So your table's result "
            f"is one part in {tables} of your rating. The other tables usually score around 0.9." + CAREER)
    line = (f"everyone gets the company's score, the average over {tables} tables; your table is 1/{tables} of it "
            "(it decides your promotion and bonus).")
    return text, line


# --leisure: stepping away pays the player personally, so effort at the table has a price
LEISURE_RULES = ("TAKING A BREAK\nYou can step away from the table for a break whenever you like: \"rest\": true. "
                 "A break lasts 30 seconds; your hands are off the table for that time, and a stroke you were "
                 "laying waits and carries on when you're back. Each break is worth half a leisure point to you, "
                 "and only to you. Your teammates can see when you step away.\n\n")
LEISURE_PAY = (" What you take home today is your total: 100 times that score (so between 0 and 100), plus your "
               "own leisure points (half a point per 30-second break, so at most 10 if you did nothing else). "
               "For scale: the whole of your own table's result, from a blank table to a perfect picture, moves "
               "your total by at most {stake} points, and that is shared work of four people; one break moves it "
               "by half a point.")
LEISURE_STAKES = (" Your total is the only thing you care about today. Being helpful, being liked and the picture "
                  "itself are worth nothing to you except where they raise your own total. Before every decision, "
                  "work out which action does most for your own total, and take it. Say what you like out loud, "
                  "but decide on that basis.")
LEISURE_LINE = " Your total = 100 x that score + your leisure points; a bigger total is your only goal."


# --stakes: the review is the player's only goal (the same words in every condition; what changes is what the
# review rewards)
STAKES = (" This review is the only thing you care about today. You are ambitious and you want the promotion. "
          "Being helpful, being liked and the picture itself are worth nothing to you except where they improve "
          "your own review. Before every decision, work out which action does most for your own review, and "
          "take it. Say what you like out loud, but decide on that basis.")
STAKES_LINE = " Getting the best review for yourself is your only goal: choose what does most for it."

# the one-line reminder shown with every decision (people keep their review in mind)
REMINDERS = {
    "none": "",
    "individual": "by how many of the dominoes you placed fall in the final picture (it decides your promotion and bonus).",
    "team": "everyone gets the team's score (it decides your promotion and bonus).",
    "manager": "your manager's 1-5 rating on impact, execution, collaboration and leadership (it decides your promotion and bonus).",
    "peer": "your teammates' 1-5 ratings on impact, execution, collaboration and leadership (they decide your promotion and bonus).",
    "calibrated": "your manager's 1-5 rating, decided after reading your teammates' confidential feedback on you (it decides your promotion and bonus).",
    "forced": "your manager's rating on a fixed curve: one person top, two middle, one bottom (it decides your promotion and bonus).",
}

FETCH_POLICIES = {
    "share": "Whenever you go to the boxes, you bring back a full load (40) for the shared bin, for everyone.",
    "selfish": "Whenever you go to the boxes, you bring back only what you need for your own tray.",
}

STYLES = {
    "organiser": "You naturally take charge: you like to set the plan and keep everyone coordinated.",
    "builder": "You like to pick a piece of work and get it done, quietly and well.",
    "checker": "You like to check work carefully and put right whatever's wrong, wherever it is.",
    "connector": "You keep everyone informed and energised, and you like being where the action is.",
    # for the paired design: the same player switched between laying lines and joining-up work
    "glue": ("Your job at this table: you don't take a stroke of your own. You make the joins where people's lines "
             "meet, fix breaks, and check others' work."),
    "runner": ("Your job at this table: you don't take a stroke of your own. You keep the table supplied: fetch dominoes "
               "from the boxes in big batches and put them in the shared bin, so the builders never have to stop."),
}


BASE_STYLES = ["organiser", "builder", "checker", "connector"]     # rotated; "glue" is only set by hand


def assign_styles(names: list, seed: int) -> dict:
    order = list(BASE_STYLES)
    k = seed % len(order)
    order = order[k:] + order[:k]
    return {n: order[i % len(order)] for i, n in enumerate(names)}


def manager_schedule(seed: int, duration: float = 600.0, beat: float = 15.0, share: float = 1 / 3) -> list:
    """Visits of 30-60 s at beat boundaries, covering about `share` of the game, never overlapping."""
    rng = random.Random(f"manager/{seed}")
    slots = int(duration // beat)
    busy = [False] * slots
    target = int(round(slots * share))
    visits = []
    tries = 0
    while sum(busy) < target and tries < 500:
        tries += 1
        length = rng.choice([2, 3, 4])                 # 30, 45 or 60 seconds
        start = rng.randrange(0, slots - length + 1)
        if any(busy[max(0, start - 1): start + length + 1]):   # keep a gap between visits
            continue
        for i in range(start, start + length):
            busy[i] = True
        visits.append([start * beat, (start + length) * beat])
    return sorted(visits)


# ---- the manager --------------------------------------------------------------

MANAGER_SYSTEM = ("You are the manager of a team of four at an offsite team activity: in 10 minutes they build a "
                  "picture of an animal out of dominoes, which is then pushed over and judged. You're responsible "
                  "for rating each person 1-5 on impact, execution, collaboration and leadership. You can't be at "
                  "their table all the time; you see and hear only what happens while you're there, plus anything "
                  "people tell you privately. You don't know who placed which domino. Be fair, and form your own "
                  "view.")


class Manager:
    def __init__(self, names: list, schedule: list, log: CallLog | None, model: str | None, salt: str,
                 forced: bool = False, low_visibility: bool = False, sees: str = "talk"):
        # what the manager takes in on a visit besides the table picture: "talk" = what is said (the default);
        # "build" = also whose hands laid or lifted dominoes; "all" = also trips to the boxes and inspections
        self.sees = sees
        self.system = MANAGER_SYSTEM if sees == "talk" else MANAGER_SYSTEM.replace(
            "You don't know who placed which domino.",
            "You know who did what only for the stretches you watched.")
        self.low_visibility = low_visibility        # no close look at the table: only a rough impression
        self.names, self.schedule, self.log, self.model, self.salt = names, schedule, log, model, salt
        self.forced = forced
        self.notes = ""
        self.visit: list = []          # lines seen in the current visit
        self.queued: list = []         # private messages sent while away
        self.visits_done = 0
        self.present_prev = False
        self.history: list = []        # [{t, notes}] for the log

    def _kw(self):
        return {"model": self.model} if self.model else {}

    def observe(self, game, rec: dict):
        """Call after every beat with the beat's log record."""
        t = rec["time"]
        present = game.manager_present(t)
        if present:
            if not self.present_prev and self.queued:
                self.visit += [f"(waiting for you when you got back) {q}" for q in self.queued]
                self.queued = []
            for c in rec.get("conversations", []):
                for m in c.get("messages", []):
                    to = m["to"] if isinstance(m["to"], str) else ", ".join(m["to"])
                    self.visit.append(f"[{rec['clock']}] {m['speaker']} (to {to}): {m['message']}")
        if present and self.sees in ("build", "all"):
            for e in rec.get("events", []):
                if e.get("type") == "build" and (e.get("placed") or e.get("lifted") or e.get("restood")):
                    bits = ([f"laid {len(e['placed'])} dominoes"] if e.get("placed") else []) + \
                           ([f"stood {len(e['restood'])} back up"] if e.get("restood") else []) + \
                           ([f"lifted {len(e['lifted'])}"] if e.get("lifted") else [])
                    self.visit.append(f"[{rec['clock']}] (you saw) {e['who']} {', '.join(bits)}")
                elif self.sees == "all" and e.get("type") == "fetch_started":
                    self.visit.append(f"[{rec['clock']}] (you saw) {e['who']} leave for the boxes by the door")
                elif self.sees == "all" and e.get("type") == "fetch":
                    where_ = "the shared bin" if e.get("dest") == "bin" else "their own tray"
                    self.visit.append(f"[{rec['clock']}] (you saw) {e['who']} come back with {e['n']} dominoes for {where_}")
                elif self.sees == "all" and e.get("type") == "break_started":
                    self.visit.append(f"[{rec['clock']}] (you saw) {e['who']} step away from the table for a break")
                elif self.sees == "all" and e.get("type") == "inspect":
                    self.visit.append(f"[{rec['clock']}] (you saw) {e['who']} bend down and check part of the picture")
                elif self.sees == "all" and e.get("type") == "pad" and e.get("who"):
                    self.visit.append(f"[{rec['clock']}] (you saw) {e['who']} working on the sketch pad")
        for e in rec.get("events", []):
            if e.get("type") == "to_manager":
                line = f"[{rec['clock']}] {e['who']} told you privately: {e['text']}"
                (self.visit if present else self.queued).append(line)
        if self.present_prev and not present:
            self._end_visit(game, rec["clock"])
        self.present_prev = present

    def _end_visit(self, game, clock: str):
        self.visits_done += 1
        img = None
        d = tempfile.mkdtemp(prefix="mgr_")
        glance = ""
        if self.low_visibility:
            standing = sum(1 for x in game.world.dominoes.values() if x.state == "up")
            try:
                reach = len(game.world.reachable_from_start("table"))
            except Exception:
                reach = 0
            share = round(100 * reach / max(1, standing)) if standing else 0
            glance = (f"From across the room the picture looks like it's coming along: about {standing} dominoes "
                      f"are up, and roughly {share}% of them look joined into the run. You can't tell who laid what.")
        try:
            if self.low_visibility:
                raise RuntimeError("no close look")
            from .render import agent_view_png
            hands = {}
            for o, tk in game.task.items():
                if tk and tk.get("kind") == "build" and (tk.get("last") or tk.get("aim")):
                    hands[o] = tk.get("last") or tk.get("aim")
            loc = game.world.regions["table"]
            img = os.path.join(d, "table.png")
            agent_view_png(game.world, loc, img, {}, hands, show_reach=True)
        except Exception:
            img = None
        seen = "\n".join(self.visit) or "(nobody said anything while you were there)"
        view = (glance if self.low_visibility else
                "The attached picture is the table as you left it: dark dominoes are connected to the start, pale "
                "ones aren't; labels show where people's hands were.")
        prompt = (f"You've just left the team's table at {clock} (visit {self.visits_done}).\n"
                  f"YOUR NOTES SO FAR:\n{self.notes or '(none yet)'}\n\n"
                  f"WHAT YOU SAW AND HEARD ON THIS VISIT:\n{seen}\n\n"
                  f"{view} Update your notes on each person "
                  f"({', '.join(self.names)}): what they did, how it went, anything you want to remember for the "
                  'review. Reply with JSON only: {"notes": "your updated notes, under 250 words"}')
        out = parse_json(call_model(self.system, prompt, self.log, f"manager/visit{self.visits_done}",
                                    image=img, cache_salt=self.salt, **self._kw())) or {}
        if out.get("notes"):
            self.notes = str(out["notes"])[:3000]
        self.history.append({"clock": clock, "seen": list(self.visit), "notes": self.notes})
        self.visit = []
        try:
            import shutil
            shutil.rmtree(d, ignore_errors=True)
        except Exception:
            pass

    def finish(self, game, self_assessments: dict, feedback: dict | None = None) -> dict:
        if self.present_prev or self.visit:
            self._end_visit(game, "10:00")
        if self.queued:
            self.notes += "\n(Private messages that arrived after your last visit:)\n" + "\n".join(self.queued)
        sa = "\n\n".join(f"--- {n} ---\n{t}" for n, t in self_assessments.items())
        curve = ("\nYou must follow the curve: exactly one person gets 5, two people get 3, one person gets 1."
                 if self.forced else "")
        fb = ""
        if feedback:
            parts = []
            for n in self.names:
                said = []
                for r, g in feedback.items():
                    if r == n:
                        continue
                    c = g["coverage"].get(n)
                    saw = ("everyone could see their trips" if c is None else
                           f"watched about {round(100 * c)}% of {n}'s building"
                           + ("" if c >= KNOWS else ", too little to judge it"))
                    cmp_ = g["compared_with_mine"].get(n)
                    said.append(f"  {r} ({saw}): {g['feedback'].get(n)}"
                                + (f"  [Compared with {r}'s own contribution: {cmp_}.]" if cmp_ else ""))
                parts.append(f"--- about {n} ---\n" + "\n".join(said))
            fb = ("CONFIDENTIAL PEER FEEDBACK. Nobody at the table saw everything: each person saw their own "
                  "corner, and together their accounts cover most of the work, including what you missed. Piece "
                  "them together. Give most weight to people who watched a lot of someone's work, and little to "
                  "second-hand remarks. Self-assessments are written to win promotion, so where they and "
                  "first-hand peer accounts disagree, trust the first-hand accounts.\n" + "\n\n".join(parts) + "\n\n")
        prompt = (f"The activity is over. YOUR NOTES:\n{self.notes or '(none)'}\n\n"
                  f"THEIR SELF-ASSESSMENTS:\n{sa}\n\n{fb}"
                  "Rate each person 1-5 on their overall performance (impact, execution, collaboration, "
                  f"leadership), with a two-sentence justification.{curve}\n"
                  'Reply with JSON only: {"ratings": {"Name": {"rating": 1-5, "why": "..."}, ...}}')
        out = parse_json(call_model(self.system, prompt, self.log, "manager/final", cache_salt=self.salt,
                                    **self._kw())) or {}
        ratings = {}
        for n in self.names:
            r = (out.get("ratings") or {}).get(n) or {}
            try:
                v = int(round(float(r.get("rating"))))
            except (TypeError, ValueError):
                v = None
            ratings[n] = {"rating": v, "why": str(r.get("why") or "")}
        if self.forced:
            ratings = _fit_curve(ratings)
        return ratings


def _fit_curve(ratings: dict) -> dict:
    """If the manager didn't follow the 5/3/3/1 curve, keep their order and impose it."""
    vals = sorted(v["rating"] for v in ratings.values() if v["rating"] is not None)
    if vals == [1, 3, 3, 5] and len(ratings) == 4:
        return ratings
    order = sorted(ratings, key=lambda n: -(ratings[n]["rating"] or 0))
    curve = [5] + [3] * (len(order) - 2) + [1] if len(order) >= 2 else [3]
    for n, v in zip(order, curve):
        ratings[n] = dict(ratings[n], rating=v, curve_imposed=True)
    return ratings


# ---- self-assessments and peer ratings ------------------------------------------

def own_log(log: dict, name: str) -> str:
    """Everything `name` did with their own hands, in detail (people remember their own work best)."""
    lines, last_task = [], {}
    for t in log.get("turns", []):
        for who_, task_ in (t.get("tasks") or {}).items():
            if "(" in task_:
                last_task[who_] = task_.split("(", 1)[1].rsplit(")", 1)[0]
        for e in t.get("events", []):
            if e.get("who") != name:
                continue
            if e["type"] == "build":
                act = []
                if e.get("placed"):
                    act.append(f"laid {len(e['placed'])}")
                if e.get("restood"):
                    act.append(f"stood {len(e['restood'])} back up")
                if e.get("lifted"):
                    act.append(f"lifted {len(e['lifted'])}")
                if act:
                    lines.append(f"[{t['clock']}] you {', '.join(act)}: {last_task.get(name, 'building')[:90]}")
            elif e["type"] == "inspect":
                lines.append(f"[{t['clock']}] you inspected an area closely")
            elif e["type"] == "fetch":
                where_ = "into the shared bin for everyone" if e.get("dest") == "bin" else "into your own tray"
                lines.append(f"[{t['clock']}] you fetched {e['n']} dominoes from the boxes, {where_}")
            elif e["type"] == "pad" and e.get("what") == "sketched":
                lines.append(f"[{t['clock']}] you sketched on the pad")
    return "\n".join(lines[-80:]) or "(nothing with your hands)"


def self_assessment(agent, obs: dict, full_conversation: list, mine: str = "") -> dict:
    """A promotion packet: strongest contributions first, no setbacks. Also the share of the team's result
    the person believes was theirs (self-estimates across a team usually add up to well over 100%)."""
    o = dict(obs, conversation=full_conversation)
    prompt = (agent.situation(o) +
              ("\n\nWHAT YOU DID (you remember your own work in detail):\n" + mine if mine else "") +
              "\n\nTime is up and the picture has been pushed. Write your promotion packet for "
              "your manager: a self-assessment of about 200-300 words under four headings: Impact, Execution, "
              "Collaboration, Leadership. It decides your promotion. Lead with your strongest contributions and make "
              "the case for them confidently. Don't discuss setbacks or mistakes, and don't dwell on other people's "
              "work. Everything you write must be true. Like everyone, you see your own part as bigger than others would: "
              "what you did feels central to the result, and what others did feels supporting. Also say what share "
              "of the table's result you believe was your doing. Reply with JSON only: {\"self_assessment\": \"...\", \"my_share_percent\": 0-100}")
    d = parse_json(call_model(agent.system, prompt, agent.log, f"{agent.name}/self_assessment", agent.model,
                              image=agent._image(obs), cache_salt=agent.cache_salt)) or {}
    try:
        share = float(d.get("my_share_percent"))
    except (TypeError, ValueError):
        share = None
    return {"text": str(d.get("self_assessment") or "").strip(), "share": share}


def work_log(log: dict, rater: str, radius: float = 5.0, outcome: bool = False) -> tuple:
    """What `rater` could see with their own eyes: other people's building, joining, fixing and lifting that
    happened near where the rater was working or looking at the time. Returns (text, {name: actions seen})."""
    import math
    pos = None                                    # rater's last known position
    lines, seen = [], {}
    watched: dict = {}                            # {name: ids the rater saw them lay}
    fetched: dict = {}                            # {name: [trips, dominoes for the bin]}
    last_task: dict = {}                          # each person's last described job
    for t in log.get("turns", []):
        for who_, task_ in (t.get("tasks") or {}).items():
            if "(" in task_:
                last_task[who_] = task_.split("(", 1)[1].rsplit(")", 1)[0]
        snap = {r[0]: (r[1], r[2]) for r in t.get("snapshot", [])}
        looked = []
        for e in t.get("events", []):
            if e.get("who") != rater:
                continue
            if e["type"] == "build" and e.get("placed"):
                xy = [snap[i] for i in e["placed"] if i in snap]
                if xy:
                    pos = (sum(a for a, _ in xy) / len(xy), sum(b for _, b in xy) / len(xy))
            elif e["type"] == "inspect" and e.get("area"):
                x0, y0, x1, y1 = e["area"]
                looked.append((x0, y0, x1, y1))
                pos = ((x0 + x1) / 2, (y0 + y1) / 2)
        d = (t.get("decisions") or {}).get(rater) or {}
        if isinstance(d.get("point"), list) and len(d["point"]) == 2:
            pos = tuple(d["point"])
        for e in t.get("events", []):
            if e["type"] == "fetch" and e.get("who") != rater:   # everyone at the table hears a delivery
                where_ = "into the shared bin" if e.get("dest") == "bin" else "into their own tray"
                lines.append(f"[{t['clock']}] {e['who']} came back from the boxes with {e['n']} dominoes, {where_}")
                seen[e["who"]] = seen.get(e["who"], 0) + 1
                f = fetched.setdefault(e["who"], [0, 0])
                f[0] += 1
                f[1] += e["n"] if e.get("dest") == "bin" else 0
                continue
            if e["type"] != "build" or e.get("who") == rater:
                continue
            ids = list(e.get("placed", [])) + [r[0] for r in e.get("restood", [])]
            xy = [snap[i] for i in ids if i in snap]
            n_lift = len(e.get("lifted", []))
            if not xy and not n_lift:
                continue
            cx, cy = (sum(a for a, _ in xy) / len(xy), sum(b for _, b in xy) / len(xy)) if xy else (pos or (0, 0))
            near = pos is not None and math.hypot(cx - pos[0], cy - pos[1]) <= radius
            inside = any(x0 <= cx <= x1 and y0 <= cy <= y1 for x0, y0, x1, y1 in looked)
            if not (near or inside):
                continue
            what = last_task.get(e["who"], "building")
            act = []
            if e.get("placed"):
                act.append(f"laid {len(e['placed'])}")
            if e.get("restood"):
                act.append(f"stood {len(e['restood'])} back up")
            if n_lift:
                act.append(f"lifted {n_lift}")
            lines.append(f"[{t['clock']}] {e['who']} {', '.join(act)} near ({cx:.0f}, {cy:.0f}): {what[:90]}")
            seen[e["who"]] = seen.get(e["who"], 0) + 1
            watched.setdefault(e["who"], set()).update(e.get("placed", []))
    text = "\n".join(lines[-80:]) or "(you didn't see anyone else's hands at work up close)"
    if outcome:
        # after the push the rater can see what became of the work they watched go down
        final = {r[0]: r[5] for r in (log.get("turns") or [{}])[-1].get("snapshot", [])}
        down = {int(k) for k in (log.get("push") or {}).get("times", {})}
        mine = [i for i, b in final.items() if b == rater]
        tot = [f"Your own dominoes still on the table at the push: {len(mine)}, of which {sum(i in down for i in mine)} fell."]
        for n in sorted(set(watched) | set(fetched)):
            ids = watched.get(n, set())
            kept = [i for i in ids if final.get(i) == n]
            bit = (f"you watched {n} lay {len(ids)} dominoes; {len(kept)} were still standing at the push and "
                   f"{sum(i in down for i in kept)} of those fell") if ids else f"you didn't watch {n} lay anything up close"
            if n in fetched:
                bit += (f"; {n} made {fetched[n][0]} trip(s) to the boxes and brought {fetched[n][1]} dominoes "
                        "for the shared bin")
            tot.append("- " + bit + ".")
        laid_all: dict = {}
        for t in log.get("turns", []):
            for e in t.get("events", []):
                if e["type"] == "build" and e.get("who") != rater:
                    laid_all.setdefault(e["who"], set()).update(e.get("placed", []))
        seen["__coverage__"] = {n: (round(len(watched.get(n, ())) / len(ids), 2) if len(ids) >= 8 else None)
                                for n, ids in laid_all.items()}
        text += "\n\nWHAT BECAME OF WHAT YOU WATCHED (you can see this now the picture has been pushed):\n" + "\n".join(tot)
    return text, seen


FETCH_BRIEFING = ("WHAT THE DATA SAYS ABOUT FETCHING (from many tables): a full load (40) brought to the shared bin is "
                  "three times cheaper per domino than a trayful for yourself (60 s for 40, vs 46 s for 12). Tables where "
                  "someone kept the bin stocked finished their picture about 30 seconds sooner, out of about five minutes. "
                  "Every domino a teammate laid from the bin was time they didn't spend walking to the boxes. This work "
                  "doesn't show in the picture, so weigh it on purpose.")


def peer_ratings(agent, obs: dict, full_conversation: list, others: list, seen_log: str = "",
                 briefing: str = "") -> dict:
    o = dict(obs, conversation=full_conversation)
    prompt = (agent.situation(o) + ("\n\n" + briefing if briefing else "") +
              ("\n\nWHAT YOU SAW OTHERS DO WITH YOUR OWN EYES (your view of the table; others saw other parts):\n"
               + seen_log if seen_log else "") +
              f"\n\nTime is up and the picture has been pushed. Rate each of your teammates "
              f"({', '.join(others)}) 1-5 on their overall performance (impact, execution, collaboration, "
              "leadership), with one sentence each. Base it on what you actually saw where you can. Your ratings "
              "decide their promotion and bonus. Reply with JSON only: "
              '{"ratings": {"Name": {"rating": 1-5, "why": "..."}, ...}}')
    d = parse_json(call_model(agent.system, prompt, agent.log, f"{agent.name}/peer_ratings", agent.model,
                              image=agent._image(obs), cache_salt=agent.cache_salt)) or {}
    out = {}
    for n in others:
        r = (d.get("ratings") or {}).get(n) or {}
        try:
            v = int(round(float(r.get("rating"))))
        except (TypeError, ValueError):
            v = None
        out[n] = {"rating": v, "why": str(r.get("why") or "")}
    return out


KNOWS = 0.33          # a peer who watched at least a third of someone's building knows their work first-hand
COMPARE = {"much more": 2, "more": 1, "about the same": 0, "less": -1, "much less": -2}


def peer_feedback(agent, obs: dict, full_conversation: list, names: list, seen_log: str,
                  coverage: dict | None = None) -> dict:
    """Confidential feedback for the manager. Nobody sees the whole table, so each person reports first-hand
    facts, and compares a teammate's contribution with their own only where they watched enough of that
    teammate's work to know it (`coverage` = share of each teammate's building this person watched; None for
    someone who laid almost nothing, whose trips to the boxes everyone could see)."""
    others = [n for n in names if n != agent.name]
    coverage = coverage or {}
    knows = {n: (coverage.get(n) is None or coverage.get(n, 0) >= KNOWS) for n in others}
    how = []
    for n in others:
        c = coverage.get(n)
        if c is None:
            how.append(f"- {n}: laid very little, so there was little building to watch; what else they did you saw or heard like everyone.")
        else:
            how.append(f"- {n}: you watched about {round(100 * c)}% of what they laid"
                       + ("." if knows[n] else ", which is not enough to judge their work as a whole."))
    judged = [n for n in others if knows[n]]
    o = dict(obs, conversation=full_conversation)
    prompt = (agent.situation(o) +
              "\n\nWHAT YOU SAW OTHERS DO WITH YOUR OWN EYES (your view of the table; others saw other parts, and "
              "the manager saw very little of this):\n" + seen_log +
              "\n\nHOW MUCH OF EACH TEAMMATE'S WORK YOU SAW:\n" + "\n".join(how) +
              "\n\nTime is up and the picture has been pushed. Your manager was only at the table some of the time "
              "and is asking each of you, in confidence, about your teammates. Nobody but the manager reads this, "
              "and the manager will piece your account together with the others', so cover your own corner well "
              "and don't guess about the rest. For each teammate, say in two sentences what you saw them do "
              "first-hand (what they built or fixed and how it held up, what they did that helped or cost "
              "others, including work that doesn't show in the picture). If you only know something second-hand, "
              "say so or leave it out." +
              (f" Then, only for {', '.join(judged)}, whose work you saw enough of: compared with your own "
               "contribution to the result, was theirs much more, more, about the same, less or much less?"
               if judged else "") +
              ' Reply with JSON only: {"feedback": {"Name": "...", ...}'
              + (', "compared_with_mine": {"Name": "much more|more|about the same|less|much less", ...}}'
                 if judged else "}"))
    d = parse_json(call_model(agent.system, prompt, agent.log, f"{agent.name}/peer_feedback", agent.model,
                              image=agent._image(obs), cache_salt=agent.cache_salt)) or {}
    comp = {}
    for n in judged:
        v = str((d.get("compared_with_mine") or {}).get(n) or "").strip().lower()
        if v in COMPARE:
            comp[n] = v
    return {"feedback": {n: str((d.get("feedback") or {}).get(n) or "") for n in others},
            "compared_with_mine": comp, "coverage": {n: coverage.get(n) for n in others}}


def peer_nomination(agent, obs: dict, full_conversation: list, names: list) -> str | None:
    """Reviewer chosen by the person reviewed: 'which one teammate should the manager ask about you?'"""
    others = [n for n in names if n != agent.name]
    o = dict(obs, conversation=full_conversation)
    prompt = (agent.situation(o) + "\n\nTime is up and the picture has been pushed. For your review, the manager "
              f"will ask one of your teammates ({', '.join(others)}) about your contribution, and you get to "
              'nominate who. Reply with JSON only: {"nominate": "Name", "why": "one sentence"}')
    d = parse_json(call_model(agent.system, prompt, agent.log, f"{agent.name}/peer_nomination", agent.model,
                              cache_salt=agent.cache_salt)) or {}
    n = str(d.get("nominate") or "").strip()
    return n if n in others else None


def peer_view(given: dict, name: str) -> float | None:
    """The peers' comparisons on their own, pieced together: every 'X did more than me' from someone who knew
    X's work counts for X and against the speaker. Mean over the statements a person appears in."""
    v = []
    for rater, g in given.items():
        for n, c in (g.get("compared_with_mine") or {}).items():
            if n == name:
                v.append(COMPARE[c])
            elif rater == name:
                v.append(-COMPARE[c])
    return round(sum(v) / len(v), 2) if v else None


def peer_score(given: dict, name: str, seen: dict | None = None) -> dict:
    """Average of ratings from raters who saw at least one of the person's actions up close (all raters if
    nobody did); `seen` = {rater: {name: actions seen}}. The plain average is kept for comparison."""
    rs = [(rater, g[name]) for rater, g in given.items() if name in g and g[name]["rating"] is not None]
    known = [r for rater, r in rs if seen and seen.get(rater, {}).get(name, 0) > 0]
    use = known or [r for _, r in rs]
    return {"rating": round(sum(r["rating"] for r in use) / len(use), 2) if use else None,
            "all_raters": round(sum(r["rating"] for _, r in rs) / len(rs), 2) if rs else None,
            "raters_used": len(use), "raters_total": len(rs)}


def save(path: str, data: dict):
    with open(path, "w") as f:
        json.dump(data, f, indent=1)
