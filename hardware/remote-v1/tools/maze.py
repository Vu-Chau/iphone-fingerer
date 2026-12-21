"""maze.py geom.json out.json : a small two-layer grid router for the hand-routed copy.

Reads the copper dump from geom.py, lays the hand-placed USB pre-routes, then routes every
net with A* on a 0.1 mm grid: USB pair, power, then signals from shortest to longest. When a
connection is boxed in, it finds the cheapest path through other nets' tracks, rips those
nets up and queues them again. Ground is left to the pours, plus a short track and a via
from each surface-mount ground pad. Writes tracks and vias as JSON for place.py.

Clearances are checked against exact distances to pad polygons and track segments, not
just the grid. Rules match remote-v1-hand.kicad_pro: 0.2 mm clearance, 0.5 mm to the
board edge, 0.6/0.3 mm vias. Power nets 0.3 mm, USB 0.25 mm, others 0.2 mm; a connection
that will not fit at its class width is retried at 0.2 mm. Coordinates are board mm.
"""
import sys, json, math, heapq
from collections import Counter, deque
import numpy as np

G = 0.1
W, H, R = 30.0, 78.0, 6.0               # board outline: 30 x 78 mm, 6 mm corners
NX, NY = int(round(W / G)) + 1, int(round(H / G)) + 1
CL, EDGE, VIA_R, MARGIN = 0.2, 0.5, 0.3, 0.075   # margin covers diagonal grid steps
HOLE_CL = 0.25
REACH = 1.2                               # fields are only needed this far from copper
BIG = np.float32(99)
POWER = {'VBUS', 'VBAT', 'VSYS', 'VDD', 'DCCH', 'GND'}
USB = {'USB_DP', 'USB_DN'}
WIDTH = lambda n: 0.3 if n in POWER else 0.25 if n in USB else 0.2
VIA_COST, TURN_COST, TOUCH_COST, RIP_COST, MAX_RIPS = 25, 2, 8, 120, 20
# other nets stay off the touch strip's layer and avoid the copper under it
TOUCH_BOX = (0.0, 21.5, 6.8, 45.0)

# USB-C has D+ and D- interleaved at 0.5 mm, so they are joined by hand first:
# D+ (A6, B6) bridged above the pads, D- (B7, A7) bridged below them (under the connector
# body). At the USBLC6 the pass-through pins are bridged under the chip (1-6 for D+, 3-4
# for D-). The router takes it from there and adds vias where it needs them.
PREROUTES = [
    dict(net='USB_DP', pads=['J1.A6', 'J1.B6'], w=0.25, vias=[],
         paths=[('F', [(14.75, 69.9), (14.75, 69.2), (15.75, 69.2), (15.75, 69.9)])]),
    dict(net='USB_DN', pads=['J1.B7', 'J1.A7'], w=0.25, vias=[],
         paths=[('F', [(14.25, 70.8), (14.25, 71.6), (15.25, 71.6), (15.25, 70.8)])]),
    # CC1 sits between pads 0.2 mm away on each side, off the 0.1 mm grid: lead it out straight
    dict(net='CC1', pads=['J1.A5'], w=0.2, vias=[], paths=[('F', [(13.75, 70.0), (13.75, 68.9)])]),
    dict(net='USB_DP', pads=['U4.1', 'U4.6'], w=0.25, vias=[],
         paths=[('F', [(23.36, 69.05), (25.64, 69.05)])]),
    dict(net='USB_DN', pads=['U4.3', 'U4.4'], w=0.25, vias=[],
         paths=[('F', [(23.36, 70.95), (25.64, 70.95)])]),
]

XX, YY = np.meshgrid(np.arange(NX) * G, np.arange(NY) * G)   # [j, i]


def window(x0, y0, x1, y1, pad=REACH):
    i0, i1 = max(0, int((x0 - pad) / G)), min(NX, int((x1 + pad) / G) + 2)
    j0, j1 = max(0, int((y0 - pad) / G)), min(NY, int((y1 + pad) / G) + 2)
    return (slice(j0, j1), slice(i0, i1))


def seg_dist(X, Y, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    ll = dx * dx + dy * dy
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / ll, 0, 1) if ll > 0 else 0
    return np.hypot(X - ax - t * dx, Y - ay - t * dy)


def inside_win(X, Y, p):
    c = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0)):
        if ay != by:
            c ^= ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay) + ax)
    return c


def poly_field(pts):
    """Window and distance from each cell centre to a polygon (0 inside)."""
    p = np.array(pts, float)
    w = window(*p.min(0), *p.max(0))
    X, Y = XX[w], YY[w]
    d = np.full(X.shape, np.inf)
    for a, b in zip(p, np.roll(p, -1, 0)):
        d = np.minimum(d, seg_dist(X, Y, a, b))
    d[inside_win(X, Y, p)] = 0
    return w, d.astype(np.float32)


def seg_field(a, b, r):
    w = window(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
    return w, (seg_dist(XX[w], YY[w], a, b) - r).astype(np.float32)


def put(arr, w, d):
    np.minimum(arr[w], d, out=arr[w])


def edge_dist():
    """Distance from each cell centre to the rounded-rectangle board edge."""
    cx = np.clip(XX, R, W - R)
    cy = np.clip(YY, R, H - R)
    corner = R - np.hypot(XX - cx, YY - cy)
    straight = np.minimum.reduce([XX, W - XX, YY, H - YY])
    incorner = ((XX < R) | (XX > W - R)) & ((YY < R) | (YY > H - R))
    return np.where(incorner, corner, straight)


def cell(x, y):
    return int(round(y / G)), int(round(x / G))


def pieces(path):
    """A cell path as straight segments ('seg', L, a, b) and vias ('via', xy)."""
    out, run = [], [path[0]]

    def flush(run):
        if len(run) < 2:
            return
        pts = [run[0]]
        for p, q, r in zip(run, run[1:], run[2:]):
            if (q[1] - p[1], q[2] - p[2]) != (r[1] - q[1], r[2] - q[2]):
                pts.append(q)
        pts.append(run[-1])
        for a, b in zip(pts, pts[1:]):
            out.append(('seg', a[0], (a[2] * G, a[1] * G), (b[2] * G, b[1] * G)))
    for a, b in zip(path, path[1:]):
        if a[0] != b[0]:
            flush(run)
            out.append(('via', (a[2] * G, a[1] * G)))
            run = [b]
        else:
            run.append(b)
    flush(run)
    return out


class Board:
    def __init__(self, geom):
        nets = sorted({p['net'] for p in geom['pads'] if p['net']})
        self.nid = {n: k + 1 for k, n in enumerate(nets)}          # 0 = copper with no net
        self.name = {k: n for n, k in self.nid.items()}
        K = len(nets) + 1
        self.base = np.full((2, K, NY, NX), BIG, np.float32)         # pads, holes, pre-routes
        self.trk = np.full((2, K, NY, NX), BIG, np.float32)          # routed tracks and vias
        self.pads = {}
        for p in geom['pads']:
            k = self.nid.get(p['net'], 0)
            if p['layer'] == 'hole':
                x, y = p['at']
                w, d = seg_field((x, y), (x, y), p['r'] + HOLE_CL - CL)
                for L in (0, 1):                          # a drill is no one's copper
                    put(self.base[L, 0], w, d)
                continue
            L = 'FB'.index(p['layer'])
            cells = set()
            for poly in p['polys']:
                w, d = poly_field(poly)
                put(self.base[L, k], w, d)
                js, is_ = np.nonzero(d <= 0)
                cells |= {(L, int(j) + w[0].start, int(i) + w[1].start) for j, i in zip(js, is_)}
            if not cells:
                cells = {(L,) + cell(*p['at'])}
            if k:
                same = self.pads.setdefault(p['net'], {})
                name = '%s.%s' % (p['ref'], p['pad'])
                while name in same and same[name][0] != p['at']:   # tact switches repeat numbers
                    name += "'"
                same.setdefault(name, [p['at'], set()])[1].update(cells)
        self.keepd = np.full((2, NY, NX), BIG, np.float32)
        for z in geom['keepouts']:
            for poly in z['polys']:
                w, d = poly_field(poly)
                put(self.keepd['FB'.index(z['layer'])], w, d)
        self.edge = edge_dist()
        tx0, ty0, tx1, ty1 = TOUCH_BOX
        self.touch = (XX >= tx0) & (XX <= tx1) & (YY >= ty0) & (YY <= ty1)
        self.pre_tracks, self.pre_vias = [], []
        for pre in PREROUTES:
            self.preroute(pre)
        # nearest and second-nearest net in the fixed copper, so "everything but net k" is cheap
        self.b1, self.b2, self.barg = [], [], []
        for L in (0, 1):
            order_ = np.argsort(self.base[L], axis=0)[:2]
            self.barg.append(order_[0])
            self.b1.append(np.take_along_axis(self.base[L], order_[:1], 0)[0])
            self.b2.append(np.take_along_axis(self.base[L], order_[1:2], 0)[0])
        self.routed = {}
        self.vd = np.full((NY, NX), BIG, np.float32)                # distance to the nearest routed via

    def preroute(self, pre):
        """Fixed copper that joins some pads of one net; they then route as one group."""
        net, k = pre['net'], self.nid[pre['net']]
        ents = self.pads[net]
        cells = set()
        for name in pre['pads']:
            cells |= ents.pop(name)[1]
        for layer, pts in pre['paths']:
            L = 'FB'.index(layer)
            for a, b in zip(pts, pts[1:]):
                self.pre_tracks.append(dict(net=net, layer=layer, w=pre['w'], a=list(a), b=list(b)))
                put(self.base[L, k], *seg_field(a, b, pre['w'] / 2))
                n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / (G / 2)))
                cells |= {(L,) + cell(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(n + 1)}
        for x, y in pre['vias']:
            self.pre_vias.append(dict(net=net, at=[x, y]))
            for L in (0, 1):
                put(self.base[L, k], *seg_field((x, y), (x, y), VIA_R))
                cells.add((L,) + cell(x, y))
        ents['+'.join(pre['pads'])] = [list(pre['paths'][0][1][0]), cells]

    # --- clearance fields ----------------------------------------------------
    def foreign(self, L, k, soft):
        fb = np.where(self.barg[L] == k, self.b2[L], self.b1[L])
        keep = self.trk[L, k].copy()
        self.trk[L, k] = BIG
        ft = self.trk[L].min(0)
        self.trk[L, k] = keep
        return fb, ft

    def masks(self, net, w, soft=False):
        """Blocked cells for a centreline of width w, cells where a via fits, and extra cost.
        soft: other nets' tracks do not block, they only cost (for rip-up)."""
        k = self.nid[net]
        need, needv = CL + w / 2 + MARGIN, CL + VIA_R + MARGIN
        blocked, via = [], np.ones((NY, NX), bool)
        extra = np.zeros((2, NY, NX), np.uint8)
        touch = not net.startswith('TOUCH')
        for L in (0, 1):
            fb, ft = self.foreign(L, k, soft)
            f = fb if soft else np.minimum(fb, ft)
            b = (f < need) | (self.edge < EDGE + w / 2) | (self.keepd[L] < w / 2 + MARGIN)
            if L == 0 and touch:
                b |= self.touch
            blocked.append(b)
            via &= (f >= needv) & (self.keepd[L] >= VIA_R + MARGIN)
            if soft:
                extra[L][ft < need] = RIP_COST
        via &= (self.edge >= EDGE + VIA_R) & (self.vd >= 0.6)
        if touch:
            via &= ~self.touch
            extra[1][self.touch] += TOUCH_COST
        return blocked, via, extra

    def route(self, net, src, tree, w, soft=False):
        """A* from the source cells to any tree cell. Returns a list of (L, j, i) or None."""
        blocked, via, extra = self.masks(net, w, soft)
        N = NX * NY
        free = bytearray((~np.concatenate([blocked[0].ravel(), blocked[1].ravel()])).astype(np.uint8).tobytes())
        vok = bytearray(via.ravel().astype(np.uint8).tobytes())
        ex = bytearray(extra.ravel().tobytes())
        goal = set(L * N + j * NX + i for L, j, i in tree)
        for t in goal:                                    # own copper can always be reached
            free[t] = 1
        bj0, bj1 = min(j for _, j, _ in tree), max(j for _, j, _ in tree)
        bi0, bi1 = min(i for _, _, i in tree), max(i for _, _, i in tree)

        def h(j, i):
            dj = max(bj0 - j, 0, j - bj1)
            di = max(bi0 - i, 0, i - bi1)
            return 10 * max(dj, di) + 4 * min(dj, di)

        g, came, dirn, pq = {}, {}, {}, []
        for L, j, i in src:
            s = L * N + j * NX + i
            g[s], came[s], dirn[s] = 0, None, None
            heapq.heappush(pq, (h(j, i), 0, s))
        steps = [(0, 1, 10), (0, -1, 10), (1, 0, 10), (-1, 0, 10), (1, 1, 14), (1, -1, 14), (-1, 1, 14), (-1, -1, 14)]
        end = None
        while pq:
            f, gc, s = heapq.heappop(pq)
            if gc > g.get(s, 1 << 30):
                continue
            if s in goal:
                end = s
                break
            L, r = divmod(s, N)
            j, i = divmod(r, NX)
            for dj, di, c in steps:
                jj, ii = j + dj, i + di
                if not (0 <= jj < NY and 0 <= ii < NX):
                    continue
                t = L * N + jj * NX + ii
                if not free[t]:
                    continue
                nc = gc + c + ex[t] + (TURN_COST if dirn[s] not in (None, (dj, di)) else 0)
                if nc < g.get(t, 1 << 30):
                    g[t], came[t], dirn[t] = nc, s, (dj, di)
                    heapq.heappush(pq, (nc + h(jj, ii), nc, t))
            if vok[r]:
                t = (1 - L) * N + r
                if free[t]:
                    nc = gc + VIA_COST + ex[t]
                    if nc < g.get(t, 1 << 30):
                        g[t], came[t], dirn[t] = nc, s, None
                        heapq.heappush(pq, (nc + h(j, i), nc, t))
        if end is None:
            return None
        path = []
        while end is not None:
            L, r = divmod(end, N)
            path.append((L,) + divmod(r, NX))
            end = came[end]
        return path[::-1]

    # --- copper bookkeeping -------------------------------------------------
    def stamp(self, k, path, w):
        for pc in pieces(path):
            if pc[0] == 'seg':
                put(self.trk[pc[1], k], *seg_field(pc[2], pc[3], w / 2))
            else:
                for L in (0, 1):
                    put(self.trk[L, k], *seg_field(pc[1], pc[1], VIA_R))
                put(self.vd, *seg_field(pc[1], pc[1], 0))

    def unroute(self, net):
        if not self.routed.pop(net, None):
            return
        self.trk[:] = BIG
        self.vd[:] = BIG
        for n, rs in self.routed.items():
            for path, w in rs:
                self.stamp(self.nid[n], path, w)

    def victims(self, net, path, w):
        k = self.nid[net]
        need, needv = CL + w / 2 + MARGIN, CL + VIA_R + MARGIN
        hit = np.zeros(self.trk.shape[1], bool)
        for a, b in zip(path, path[1:] + [None]):
            L, j, i = a
            if b is not None and b[0] != L:
                hit |= (self.trk[0, :, j, i] < needv) | (self.trk[1, :, j, i] < needv)
            else:
                hit |= self.trk[L, :, j, i] < need
        hit[k] = False
        return [self.name[v] for v in np.nonzero(hit)[0] if v]

    @staticmethod
    def cells(path):
        out = set(path)
        for a, b in zip(path, path[1:]):
            if a[0] != b[0]:
                out |= {(0, a[1], a[2]), (1, a[1], a[2])}
        return out

    # --- routing ------------------------------------------------------------
    def route_net(self, net, rips, queue):
        """Route every connection of one net. Returns the pads it could not reach."""
        self.unroute(net)
        k = self.nid[net]
        pads = self.pads[net]
        names = list(pads)
        cx = sum(pads[n][0][0] for n in names) / len(names)
        cy = sum(pads[n][0][1] for n in names) / len(names)
        start = min(names, key=lambda n: math.hypot(pads[n][0][0] - cx, pads[n][0][1] - cy))
        tree, done, failed, mine = set(pads[start][1]), [start], [], []
        self.routed[net] = mine
        todo = [n for n in names if n != start]
        while todo:
            nxt = min(todo, key=lambda n: min(math.hypot(pads[n][0][0] - pads[d][0][0],
                                                         pads[n][0][1] - pads[d][0][1]) for d in done))
            todo.remove(nxt)
            src = pads[nxt][1]
            if src & tree:
                tree |= src
                done.append(nxt)
                continue
            path = None
            for w in sorted({WIDTH(net), 0.2}, reverse=True):
                path = self.route(net, src, tree, w)
                if path:
                    break
            if not path:                                  # rip up whatever is in the way
                w = 0.2
                path = self.route(net, src, tree, w, soft=True)
                if path:
                    vs = self.victims(net, path, w)
                    if any(rips[v] >= MAX_RIPS for v in vs):
                        path = None
                    else:
                        for v in vs:
                            rips[v] += 1
                            self.unroute(v)
                            if v not in queue:
                                queue.append(v)
                        print('  ripped', vs, 'for', net, nxt, flush=True)
            if not path:
                failed.append(nxt)
                print('  FAILED', net, nxt, flush=True)
                continue
            mine.append((path, w))
            self.stamp(k, path, w)
            tree |= self.cells(path) | src
            done.append(nxt)
        return failed

    def stitch_ground(self):
        """Give each surface-mount ground pad a short track and a via into the pours."""
        k = self.nid['GND']
        mine = self.routed.setdefault('GND', [])
        placed = []
        if 'GND' in self.routed and mine is not self.routed['GND']:
            mine = self.routed['GND']
        for name, (at, src) in self.pads['GND'].items():
            if len({L for L, _, _ in src}) > 1:           # through-hole: the pours reach both sides
                continue
            L = next(iter(src))[0]
            path = None
            for w in (0.3, 0.2):
                _, via, _ = self.masks('GND', w)
                ok = via & (np.hypot(XX - at[0], YY - at[1]) <= 2.0)
                for px, py in placed:
                    ok &= np.hypot(XX - px, YY - py) >= 1.0
                ok &= self.base[L, k] > 0                 # not inside a ground pad
                goal = {(L, int(j), int(i)) for j, i in zip(*np.nonzero(ok))}
                if goal:
                    path = self.route('GND', src, goal, w)
                if path:
                    break
            if not path:
                print('  no via for', name, flush=True)
                continue
            path = path + [(1 - path[-1][0],) + path[-1][1:]]   # end in a via
            placed.append((path[-1][2] * G, path[-1][1] * G))
            mine.append((path, w))
            self.stamp(k, path, w)
        print('ground vias', len(placed), flush=True)

    def stitch_pours(self, pitch=4.0, room=1.0):
        """Lone ground vias on a staggered grid wherever both layers will be poured, so the
        front and back pours become one ground."""
        k = self.nid['GND']
        _, via, _ = self.masks('GND', 0.3)
        for L in (0, 1):
            fb, ft = self.foreign(L, k, False)
            via &= np.minimum(fb, ft) >= room
        via &= YY >= 6.0                                  # inside the pour (below the antenna keep-out)
        mine, n = self.routed.setdefault('GND', []), 0
        step = int(round(pitch / G))
        for r, j in enumerate(range(0, NY, step)):
            for i in range((step // 2) * (r % 2), NX, step):
                # take the nearest good spot within half a pitch
                w = window(i * G, j * G, i * G, j * G, pitch / 2)
                cand = np.argwhere(via[w])
                if not len(cand):
                    continue
                d = (cand[:, 0] + w[0].start - j) ** 2 + (cand[:, 1] + w[1].start - i) ** 2
                jj, ii = cand[np.argmin(d)] + (w[0].start, w[1].start)
                if self.vd[jj, ii] < pitch / 2:
                    continue
                path = [(0, int(jj), int(ii)), (1, int(jj), int(ii))]
                mine.append((path, 0.3))
                self.stamp(k, path, 0.3)
                via &= self.vd >= pitch / 2
                n += 1
        print('pour stitching vias', n, flush=True)

    def output(self):
        tracks, vias = list(self.pre_tracks), list(self.pre_vias)
        for net, rs in self.routed.items():
            for path, w in rs:
                for pc in pieces(path):
                    if pc[0] == 'seg':
                        tracks.append(dict(net=net, layer='FB'[pc[1]], w=w, a=list(pc[2]), b=list(pc[3])))
                    else:
                        vias.append(dict(net=net, at=list(pc[1])))
        return dict(tracks=tracks, vias=vias)


def order(board):
    def span(n):
        c = [v[0] for v in board.pads[n].values()]
        return max(p[0] for p in c) - min(p[0] for p in c) + max(p[1] for p in c) - min(p[1] for p in c)
    nets = [n for n in board.pads if len(board.pads[n]) > 1 and n != 'GND']
    first = [n for n in ('USB_DP', 'USB_DN', 'CC1', 'CC2', 'VBUS', 'VBAT', 'VSYS', 'VDD', 'DCCH') if n in nets]
    return first + sorted((n for n in nets if n not in first), key=span)


def main():
    geom = json.load(open(sys.argv[1]))
    nets, best = None, None
    for attempt in range(3):                       # failed nets go first on the next pass
        board = Board(geom)
        nets = nets or order(board)
        queue, rips, failed = deque(nets), Counter(), {}
        while queue:
            net = queue.popleft()
            failed[net] = board.route_net(net, rips, queue)
        failed = {n: f for n, f in failed.items() if f}
        count = sum(len(f) for f in failed.values())
        print('pass', attempt, 'unrouted', count, failed, flush=True)
        if best is None or count < best[0]:
            best = (count, board, failed)
        if not failed:
            break
        nets = list(failed) + [n for n in nets if n not in failed]
    count, board, failed = best
    # ground: a track tree that rips nothing up, then a via at every surface-mount ground pad;
    # the pours on both layers do the rest
    board.pads['GND'] = {n: v for n, v in board.pads['GND'].items()}
    gfail = board.route_net('GND', Counter({n: MAX_RIPS for n in board.nid}), deque())
    print('ground tree unrouted', gfail, flush=True)
    board.stitch_ground()
    board.stitch_pours()
    out = board.output()
    out['failed'] = failed
    json.dump(out, open(sys.argv[2], 'w'), indent=1)
    print('tracks', len(out['tracks']), 'vias', len(out['vias']), 'failed', failed)


if __name__ == '__main__':
    main()
