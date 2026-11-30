"""A fixed, elaborate design for the elaborateness study: an octopus.

Stroke 1 starts at START and draws the whole head: along the underside from left to right, then up and over the
top and back down the left side. Two eyes and eight tentacles branch off the underside at about 35 degrees; the
tentacles fan out and curl at the tips. Every free end stays at least 1.6 units clear of other lines, and
neighbouring lines at least 1 unit apart (DRAWING WITH DOMINOES in the players' rules)."""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.."))

HERE = os.path.dirname(__file__)


def walk(x, y, heading, plan, step=0.45):
    """plan: [(length, turn in degrees spread over that length), ...] -> points."""
    pts, h = [(x, y)], math.radians(heading)
    for length, turn in plan:
        n = max(1, int(round(length / step)))
        for _ in range(n):
            h += math.radians(turn) / n
            x, y = x + step * math.cos(h), y + step * math.sin(h)
            pts.append((x, y))
    return pts


def thin(pts, every=3):
    out = pts[::every]
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return [[round(a, 2), round(b, 2)] for a, b in out]


def curve(pts, keep=()):
    """Thin the points, but keep the ones at the given distances along the line (the start rule measures
    how lines leave START at the first sketch point more than 1.6 units out)."""
    out = thin(pts)
    for d in keep:
        k = int(round(d / 0.45))
        if 0 < k < len(pts):
            q = [round(pts[k][0], 2), round(pts[k][1], 2)]
            if q not in out:
                i = next(i for i, p in enumerate(out) if math.dist(p, pts[0]) > math.dist(q, pts[0]))
                out.insert(i, q)
    return out and {"type": "curve", "points": out}


# START sits at the bottom centre of the head. Two head lines leave it (left and right) and two tentacles go
# straight down; every line leaving START heads within 100 degrees of the others.
def seg_dist(p, a, b):
    (ax, ay), (bx, by), (px, py) = a, b, p
    dx, dy = bx - ax, by - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def dist_to(p, pts):
    return min(seg_dist(p, pts[j], pts[j + 1]) for j in range(len(pts) - 1))


SX, SY = 15.0, 10.0
L = 4.2                                                                  # straight part under the head


def at(line, i):
    (x0, y0), (x1, y1) = line[i], line[i + 1]
    return x0, y0, math.degrees(math.atan2(y1 - y0, x1 - x0))


def tentacle_plan(start, final, length, hook, curl=110):
    return [(1.4, (final - start) * 0.6), (length, (final - start) * 0.4), (2.0, hook * 25),
            (2.4 * curl / 110, hook * curl)]


def tentacle(x, y, start, final, length, hook, curl=110):
    return curve(walk(x, y, start, tentacle_plan(start, final, length, hook, curl)))


# strokes 1-2: from START, down and out under the head, then on as the two outer arms
left = walk(SX, SY, 134, [(1.8, 0), (1.4, 46), (L + 0.8, 0)] + tentacle_plan(180, 168, 2.2, 1, 80))
right = walk(SX, SY, 46, [(1.8, 0), (1.4, -46), (L + 0.8, 0)] + tentacle_plan(0, 12, 2.2, -1, 80))
strokes = [curve(left, keep=(1.8,)), curve(right, keep=(1.8,))]
# strokes 4-5: eyes, branching up off the bottom lines inside the mantle
x, y, h = at(left, 8)
eye_l = (curve(walk(x, y, h + 32, [(3.8, 40), (6.2, 270)])))
x, y, h = at(right, 8)
eye_r = (curve(walk(x, y, h - 32, [(3.8, -40), (6.2, -270)])))
# stroke 3: the mantle, branching up off the left side and arching over to the right
bx, by, bh = at(left, 16)
lead = walk(bx, by, bh + 35, [(1.6, 55)])
xl, yl = lead[-1]
rx, ry = SX - xl, 7.4
cx = xl + rx
arc = []
for t in range(183, 420, 3):
    q = (cx + rx * math.cos(math.radians(t)), yl + ry * math.sin(math.radians(t)))
    if t > 300 and (min(math.dist(q, r) for r in right) < 2.0 or dist_to(q, eye_r["points"]) < 1.65):
        break
    arc.append(q)
strokes.append(curve(lead + arc))
strokes += [eye_l, eye_r]
# strokes 6-11: two arms from START, two more off each bottom line
# strokes 6-11: three arms off each bottom line, fanning out (nothing else leaves START)
ARMS = json.load(open(os.path.join(HERE, "octopus_arms.json"))) if os.path.exists(os.path.join(HERE, "octopus_arms.json")) \
    else [[5, 18, 4.8, 1, 110], [11, 40, 4.2, 1, 90], [17, 62, 3.0, 1, 90]]   # index, outward angle, length, hook, curl
for i, out, length, hook, curl in ARMS:                                      # mirror images on the two sides
    x, y, h = at(left, i)
    strokes.append(tentacle(x, y, h - 35, 90 + out, length, hook, curl))
    x, y, h = at(right, i)
    strokes.append(tentacle(x, y, h + 35, 90 - out, length, -hook, curl))


def dense(pts, step=0.25):
    out = []
    for k in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[k], pts[k + 1]
        n = max(1, int(math.dist(pts[k], pts[k + 1]) / step))
        out += [(x0 + (x1 - x0) * t / n, y0 + (y1 - y0) * t / n) for t in range(n)]
    return out + [tuple(pts[-1])]


def check(strokes):
    """Free ends at least 1.6 from (the engine joins anything closer as a junction) every other line (and from their own line's start); lines at least 1.0 apart
    except within 2 units of where one branches off another."""
    probs = []
    for i, s in enumerate(strokes):
        end = s["points"][-1]
        for j, o in enumerate(strokes):
            pts = o["points"] if i != j else [p for p in dense(o["points"]) if math.dist(p, end) > 3.0][:-1]
            if len(pts) >= 2 and dist_to(end, pts) < 1.6:
                probs.append(f"stroke {i + 1} ends {dist_to(end, pts):.2f} from stroke {j + 1}")
    for i in range(len(strokes)):
        for j in range(i + 1, len(strokes)):
            a, b = strokes[i]["points"], strokes[j]["points"]
            joints = [tuple(a[0]), tuple(b[0])]
            far = [p for p in dense(b) if min(math.dist(p, q) for q in joints) > 2.0]
            if far and min(dist_to(p, a) for p in far) < 1.0:
                probs.append(f"strokes {i + 1} and {j + 1} come within {min(dist_to(p, a) for p in far):.2f}")
    xs = [p[0] for s in strokes for p in s["points"]]
    ys = [p[1] for s in strokes for p in s["points"]]
    if min(xs) < 0.5 or max(xs) > 29.5 or min(ys) < 0.5 or max(ys) > 19.5:
        probs.append(f"off the table: x {min(xs):.1f}-{max(xs):.1f}, y {min(ys):.1f}-{max(ys):.1f}")
    return probs


if __name__ == "__main__":
    json.dump(strokes, open(os.path.join(HERE, "octopus.json"), "w"), indent=1)
    units = sum(sum(math.dist(s["points"][k], s["points"][k + 1]) for k in range(len(s["points"]) - 1)) for s in strokes)
    from orgsim.handwork import sketch_flow
    from orgsim.render import sketch_points
    origin, _ = sketch_flow(strokes, sketch_points)
    print("run starts at", [round(v, 2) for v in origin], "(START is", [SX, SY], ")")
    print(len(strokes), "strokes, about", round(2 * units), "dominoes; problems:", check(strokes) or "none")
