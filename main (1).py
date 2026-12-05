import sys, math, time, random, heapq, itertools, os
from dataclasses import dataclass

@dataclass(frozen=True)
class Instance:
    minutes: float
    limit: float
    weights: tuple
    values: tuple
    cities: tuple
    villages: tuple
    helicopters: tuple

def read(path):
    with open(path) as f:
        tokens = iter(f.read().split())
    get_float = lambda: float(next(tokens))
    get_int = lambda: int(next(tokens))
    minutes, limit = get_float(), get_float()
    pairs = [(get_float(), get_float()) for _ in range(3)]
    cities = tuple((get_float(), get_float()) for _ in range(get_int()))
    villages = tuple((get_float(), get_float(), get_int()) for _ in range(get_int()))
    helicopters = tuple((get_int()-1, get_float(), get_float(), get_float(), get_float()) for _ in range(get_int()))
    return Instance(
        minutes, limit,
        tuple(x[0] for x in pairs),
        tuple(x[1] for x in pairs),
        cities,
        villages,
        helicopters
    )

def distance(I, h, route):
    home = I.cities[I.helicopters[h][0]]
    stops = [home] + [I.villages[v][:2] for v in route] + [home]
    return sum(math.dist(a, b) for a, b in zip(stops, stops[1:]))

def reward(I, v, counts):
    dry, wet, other = counts
    n = I.villages[v][2]
    wet = min(wet, 9*n)
    dry = min(dry, 9*n-wet)
    other = min(other, n)
    return sum(x*y for x, y in zip((dry, wet, other), I.values))

def initial(I):
    return (), tuple((0,0,0) for _ in I.villages), tuple(0. for _ in I.helicopters), 0.

def upper(I, s):
    return s[3] + sum(
        n*(9*max(I.values[:2]) + I.values[2]) - reward(I, v, s[1][v])
        for v, (_, _, n) in enumerate(I.villages)
    )

def successors(I, s, deadline, rng=None):
    plan, counts, used, score = s

    for h, (_, cap, dc, F, alpha) in enumerate(I.helicopters):
        if time.monotonic() >= deadline:
            return

        max_limit = min(dc, I.limit - used[h])
        options = []

        for v, (_, _, n) in enumerate(I.villages):
            if time.monotonic() >= deadline:
                return
            d, p, o = counts[v]
            if p < 9*n or o < n:
                dist = distance(I, h, [v])
                if dist <= max_limit + 1e-9:
                    options.append((dist, v))

        options.sort()
        if rng:
            rng.shuffle(options)

        for i, (_, v) in enumerate(options):
            if time.monotonic() >= deadline:
                return

            route_choices = [(v,)]
            route_choices += [
                (v, u) for _, u in options[max(0, i-3):i+4] if u != v
            ]

            for route in route_choices:
                dist = distance(I, h, route)
                if dist > max_limit + 1e-9:
                    continue

                wet_orders = [False, True]

                for wetfirst in wet_orders:
                    if time.monotonic() >= deadline:
                        return

                    remaining = cap
                    updated_counts = list(counts)
                    delivered = []

                    for u in route:
                        n = I.villages[u][2]
                        prev = counts[u]
                        added = [0, 0, 0]

                        while True:
                            d, p, o = [prev[t] + added[t] for t in range(3)]
                            free = max(0, 9*n - d - p)

                            choices = [
                                (0, free, I.values[0]),
                                (1, free, I.values[1]),
                                (1, max(0, 9*n - p - free), I.values[1] - I.values[0]),
                                (2, max(0, n - o), I.values[2])
                            ]

                            choices = [
                                (t, k, val) for t, k, val in choices
                                if k > 0 and val > 0 and I.weights[t] <= remaining + 1e-10
                            ]

                            if not choices:
                                break

                            t, k, val = max(
                                choices,
                                key=lambda z: (wetfirst and z[0] == 1, z[2]/I.weights[z[0]])
                            )

                            q = min(k, max(0, math.floor(
                                (remaining + 1e-10) / I.weights[t]
                            )))

                            if not q:
                                break

                            added[t] += q
                            remaining -= q * I.weights[t]

                        if any(added):
                            delivered.append((u, *added))
                            updated_counts[u] = tuple(prev[t] + added[t] for t in range(3))

                    if not delivered:
                        continue

                    actual_distance = distance(I, h, [x[0] for x in delivered])

                    gain = sum(
                        reward(I, u, updated_counts[u]) - reward(I, u, counts[u])
                        for u, *_ in delivered
                    ) - F - alpha * actual_distance

                    if gain <= 1e-9:
                        continue

                    flown = list(used)
                    flown[h] += actual_distance

                    yield (
                        plan + ((h, tuple(delivered)),),
                        tuple(updated_counts),
                        tuple(flown),
                        score + gain
                    )

def write(I, s, path):
    tmp = path + '.tmp'

    with open(tmp, 'w') as f:
        for h in range(len(I.helicopters)):
            trips = [d for j, d in s[0] if j == h]
            print(h+1, len(trips), file=f)

            for drops in trips:
                load = [sum(d[t+1] for d in drops) for t in range(3)]
                print(*load, len(drops),
                      *(x for d in drops for x in (d[0]+1, *d[1:])),
                      file=f)

            print(-1, file=f)

    os.replace(tmp, path)

def local_search(I, deadline, save):
    rng = random.Random(42)
    best = initial(I)
    current = best

    while time.monotonic() < deadline:
        prefix = current[0][:rng.randrange(len(current[0]) + 1)] if current[0] else ()
        s = replay(I, prefix)

        while time.monotonic() < deadline:
            candidates = heapq.nlargest(
                4, successors(I, s, deadline, rng), key=lambda x: x[3]
            )

            if not candidates:
                break

            s = candidates[0] if rng.random() < 0.75 else rng.choice(candidates)

            if s[3] > best[3]:
                best = s
                save(best)

        current = s if s[3] >= current[3] or rng.random() < 0.15 else current

        if not best[0]:
            break

    return best

def replay(I, plan):
    s = initial(I)
    counts = [list(x) for x in s[1]]
    used = list(s[2])
    cost = 0.

    for h, drops in plan:
        dist = distance(I, h, [d[0] for d in drops])
        used[h] += dist

        F, alpha = I.helicopters[h][3:]
        cost += F + alpha * dist

        for v, *q in drops:
            for t in range(3):
                counts[v][t] += q[t]

    return (
        tuple(plan),
        tuple(tuple(x) for x in counts),
        tuple(used),
        sum(reward(I, v, x) for v, x in enumerate(counts)) - cost
    )

def heuristic_search(I, deadline, save, best):
    serial = itertools.count()
    root = initial(I)
    q = [(-upper(I, root), 0, next(serial), root)]

    while q and time.monotonic() < deadline:
        bound, _, _, s = heapq.heappop(q)

        if -bound <= best[3] + 1e-9:
            continue

        for child in successors(I, s, deadline):
            if child[3] > best[3]:
                best = child
                save(best)

            b = upper(I, child)

            if b > best[3] + 1e-9:
                heapq.heappush(
                    q, (-b, -child[3], next(serial), child)
                )

        if len(q) > 512:
            q = heapq.nsmallest(256, q)
            heapq.heapify(q)

    return best

def branch_and_bound(I, deadline, save, best):
    stack = [iter((initial(I),))]

    while stack and time.monotonic() < deadline:
        s = next(stack[-1], None)

        if s is None:
            stack.pop()
            continue

        if s[3] > best[3]:
            best = s
            save(best)

        if upper(I, s) <= best[3] + 1e-9:
            continue

        children = sorted(
            successors(I, s, deadline),
            key=lambda x: x[3],
            reverse=True
        )

        if children:
            stack.append(iter(children))

    return best

def main():
    start = time.monotonic()

    if len(sys.argv) not in (3, 4):
        raise SystemExit(
            'Usage: python3 main.py INPUT OUTPUT [local|heuristic|bnb|all]'
        )

    I = read(sys.argv[1])
    path = sys.argv[2]
    mode = sys.argv[3] if len(sys.argv) == 4 else 'all'

    if mode not in ('local', 'heuristic', 'bnb', 'all'):
        raise SystemExit('Unknown strategy')

    if any(w <= 0 for w in I.weights):
        raise SystemExit('Packet weights must be positive')

    deadline = start + max(0, I.minutes * 60 - min(1., I.minutes * 6))

    best = initial(I)
    write(I, best, path)

    def save(s):
        nonlocal best
        if s[3] > best[3] + 1e-9:
            best = s
            write(I, best, path)

    if mode == 'all':
        local_search(
            I, time.monotonic() + max(0, deadline - time.monotonic()) * .5,
            save
        )

        heuristic_search(
            I, time.monotonic() + max(0, deadline - time.monotonic()) * .6,
            save, best
        )

        branch_and_bound(I, deadline, save, best)

    elif mode == 'local':
        local_search(I, deadline, save)

    elif mode == 'heuristic':
        heuristic_search(I, deadline, save, best)

    else:
        branch_and_bound(I, deadline, save, best)

    print(f'{best[3]:.6f}', file=sys.stderr)

if __name__ == '__main__':
    main()
