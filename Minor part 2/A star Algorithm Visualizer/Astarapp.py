"""
╔══════════════════════════════════════════════════════════╗
║   A* PATHFINDING VISUALIZER  —  Python + Flask           ║
║                                                          ║
║   HOW TO RUN:                                            ║
║     1.  pip install flask                                ║
║     2.  python app.py                                    ║
║     3.  Open  http://127.0.0.1:5000                      ║
║                                                          ║
║   NO TEMPLATES FOLDER NEEDED — everything is in here.    ║
╚══════════════════════════════════════════════════════════╝
"""

import heapq
import math
import random
from flask import Flask, jsonify, request

app = Flask(__name__)


# ══════════════════════════════════════════════════════════════
#  GRAPH
# ══════════════════════════════════════════════════════════════

class Graph:
    LAYOUTS = ['random', 'circle', 'grid', 'tree',
               'star', 'spiral', 'ladder', 'bipartite']

    def __init__(self, n, layout, src, dst):
        self.n         = n
        self.layout    = layout
        self.src       = max(0, min(src, n - 1))
        self.dst       = max(0, min(dst, n - 1))
        self.positions = []
        self.adj       = [[] for _ in range(n)]
        self.edges     = []
        self._place_nodes()
        self._build_edges()

    def _place_nodes(self):
        CX, CY = 400, 280
        n = self.n

        if self.layout == 'circle':
            R = 210
            for i in range(n):
                a = 2 * math.pi * i / n - math.pi / 2
                self.positions.append((CX + R * math.cos(a), CY + R * math.sin(a)))

        elif self.layout == 'grid':
            cols = math.ceil(math.sqrt(n))
            gx = 560 / (cols + 1)
            gy = 440 / (math.ceil(n / cols) + 1)
            for i in range(n):
                self.positions.append((120 + gx * (i % cols + 1),
                                        70 + gy * (i // cols + 1)))

        elif self.layout == 'tree':
            depth  = math.floor(math.log2(max(n, 2))) + 1
            y_step = 440 / depth
            queue  = [(0, 80, 720, 0)]
            pos    = [None] * n
            qi     = 0
            while qi < len(queue):
                idx, lx, rx, d = queue[qi]; qi += 1
                if idx >= n: continue
                mx = (lx + rx) / 2
                pos[idx] = (mx, 70 + d * y_step)
                if 2*idx+1 < n: queue.append((2*idx+1, lx, mx, d+1))
                if 2*idx+2 < n: queue.append((2*idx+2, mx, rx, d+1))
            self.positions = [p if p else (CX, CY) for p in pos]

        elif self.layout == 'star':
            self.positions.append((CX, CY))
            R = 210
            for i in range(1, n):
                a = 2 * math.pi * (i-1) / max(n-1, 1) - math.pi / 2
                self.positions.append((CX + R*math.cos(a), CY + R*math.sin(a)))

        elif self.layout == 'spiral':
            for i in range(n):
                t = i / max(n-1, 1)
                r = 55 + t * 195
                a = t * 3.5 * math.pi
                self.positions.append((CX + r*math.cos(a), CY + r*math.sin(a)))

        elif self.layout == 'ladder':
            half   = math.ceil(n / 2)
            x_step = 560 / (half + 1)
            for i in range(n):
                self.positions.append((120 + x_step*(i%half+1), CY - 90 + (i//half)*180))

        elif self.layout == 'bipartite':
            h1 = n // 2; h2 = n - h1
            y1 = 480 / (h1 + 1); y2 = 480 / (h2 + 1)
            for i in range(h1): self.positions.append((210, 60 + y1*(i+1)))
            for i in range(h2): self.positions.append((590, 60 + y2*(i+1)))

        else:  # random
            for _ in range(n):
                placed = False
                for _ in range(2000):
                    x = random.uniform(80, 720)
                    y = random.uniform(60, 500)
                    if all(math.hypot(x-px, y-py) > 88 for px, py in self.positions):
                        self.positions.append((x, y)); placed = True; break
                if not placed:
                    self.positions.append((random.uniform(80,720), random.uniform(60,500)))

    def _build_edges(self):
        n = self.n
        adj = [[] for _ in range(n)]
        edge_set = set()

        def deg(u): return len(adj[u])

        def dist_w(u, v):
            px, py = self.positions[u]; qx, qy = self.positions[v]
            return max(1, round(math.hypot(px-qx, py-qy)/40, 1))

        def add(u, v, force=False):
            if u == v: return
            key = (min(u,v), max(u,v))
            if key in edge_set: return
            if not force and (deg(u) >= 3 or deg(v) >= 3): return
            w = dist_w(u, v)
            edge_set.add(key)
            self.edges.append((u, v, w))
            adj[u].append((v, w)); adj[v].append((u, w))

        if self.layout == 'circle':
            for i in range(n): add(i, (i+1)%n, force=True)
            for i in range(n): add(i, (i+2)%n)
        elif self.layout == 'grid':
            cols = math.ceil(math.sqrt(n))
            for i in range(n):
                if i%cols+1 < cols and i+1 < n: add(i, i+1, force=True)
                if i+cols < n: add(i, i+cols, force=True)
        elif self.layout == 'tree':
            for i in range(n):
                if 2*i+1 < n: add(i, 2*i+1, force=True)
                if 2*i+2 < n: add(i, 2*i+2, force=True)
        elif self.layout == 'star':
            for i in range(1, n): add(0, i, force=True)
            extra = 0
            for i in range(1, n-1):
                if extra >= 2: break
                if random.random() > 0.5: add(i, i+1); extra += 1
        elif self.layout == 'spiral':
            for i in range(n-1): add(i, i+1, force=True)
            for i in range(n):
                if i+2 < n: add(i, i+2)
        elif self.layout == 'ladder':
            half = math.ceil(n/2)
            for i in range(half-1): add(i, i+1, force=True)
            for i in range(half, n-1): add(i, i+1, force=True)
            for i in range(min(half, n-half)): add(i, i+half, force=True)
        elif self.layout == 'bipartite':
            h1 = n//2
            for i in range(h1):
                for j in random.sample(range(h1,n), k=min(2,n-h1)): add(i, j)
            for i in range(h1):
                if deg(i)==0: add(i, h1, force=True)
            for j in range(h1, n):
                if deg(j)==0: add(0, j, force=True)
        else:
            perm = list(range(n)); random.shuffle(perm)
            for i in range(1, n): add(perm[i-1], perm[i], force=True)
            for _ in range(500): add(random.randrange(n), random.randrange(n))

        for i in range(n):
            if deg(i) == 0: add(i, (i+1)%n, force=True)

        self.adj = adj

    def to_dict(self):
        return {
            "n": self.n, "layout": self.layout, "src": self.src, "dst": self.dst,
            "positions": [{"x": round(x,2), "y": round(y,2)} for x,y in self.positions],
            "edges": [{"u":u,"v":v,"w":w} for u,v,w in self.edges],
        }


# ══════════════════════════════════════════════════════════════
#  HEURISTIC
# ══════════════════════════════════════════════════════════════

def heuristic(graph, u, goal):
    px, py = graph.positions[u]; gx, gy = graph.positions[goal]
    return round(math.hypot(px-gx, py-gy)/40, 3)


# ══════════════════════════════════════════════════════════════
#  A* ALGORITHM  —  f(n) = g(n) + h(n)
# ══════════════════════════════════════════════════════════════

def astar(graph):
    n   = graph.n
    src = graph.src
    dst = graph.dst
    INF = math.inf

    g_score = [INF] * n
    f_score = [INF] * n
    parent  = [-1]  * n

    g_score[src] = 0.0
    f_score[src] = heuristic(graph, src, dst)

    counter   = 0
    open_heap = [(f_score[src], counter, 0.0, src)]
    open_set  = {src}
    closed_set = set()

    steps         = []
    visited_order = []
    iteration     = 0

    while open_heap:
        f, _, g, current = heapq.heappop(open_heap)

        if current in closed_set: continue
        open_set.discard(current)
        closed_set.add(current)
        visited_order.append(current)
        iteration += 1

        # Snapshot of open list sorted by f
        open_snap = sorted(
            [{"node":v, "g":round(g_score[v],3),
              "h":round(heuristic(graph,v,dst),3),
              "f":round(f_score[v],3)}
             for v in open_set if g_score[v] < INF],
            key=lambda x: x["f"]
        )

        steps.append({
            "iteration": iteration,
            "current":   current,
            "g":         round(g, 3),
            "h":         round(heuristic(graph, current, dst), 3),
            "f":         round(f, 3),
            "open_list": open_snap,
            "closed_set": sorted(list(closed_set)),
            "parent":    list(parent),
        })

        if current == dst: break

        for neighbour, w in graph.adj[current]:
            if neighbour in closed_set: continue
            tentative_g = g_score[current] + w
            if tentative_g < g_score[neighbour]:
                parent[neighbour]  = current
                g_score[neighbour] = tentative_g
                f_score[neighbour] = tentative_g + heuristic(graph, neighbour, dst)
                counter += 1
                heapq.heappush(open_heap, (f_score[neighbour], counter, tentative_g, neighbour))
                open_set.add(neighbour)

    path = _reconstruct(parent, src, dst)

    # Print result to terminal
    print("\n" + "="*55)
    print("  A* RESULT")
    print("="*55)
    if path:
        print(f"  Path   : {' -> '.join(str(v) for v in path)}")
        print(f"  Cost   : {round(g_score[dst],3) if g_score[dst]!=INF else 'inf'}")
        print(f"  Length : {len(path)} nodes")
    else:
        print(f"  No path from {src} to {dst}")
    print(f"  Expanded: {len(visited_order)} nodes")
    print("="*55 + "\n")

    g_out = [round(v,3) if v!=INF else -1 for v in g_score]
    f_out = [round(v,3) if v!=INF else -1 for v in f_score]

    return {
        "g_score": g_out, "f_score": f_out, "parent": parent,
        "visited_order": visited_order, "steps": steps, "path": path,
        "path_cost": round(g_score[dst],3) if g_score[dst]!=INF else -1,
        "path_length": len(path), "total_iters": iteration,
        "src": src, "dst": dst,
    }


def _reconstruct(parent, src, dst):
    path = []; cur = dst
    while cur != -1:
        path.append(cur)
        if cur == src: break
        cur = parent[cur]
    path.reverse()
    return path if path and path[0] == src else []


# ══════════════════════════════════════════════════════════════
#  SESSION
# ══════════════════════════════════════════════════════════════
_session = {"graph": None}


# ══════════════════════════════════════════════════════════════
#  FLASK ROUTES
# ══════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return HTML_PAGE   # no templates folder needed


@app.route("/api/generate", methods=["POST"])
def api_generate():
    data   = request.get_json(force=True)
    n      = max(4, min(18, int(data.get("n", 10))))
    layout = data.get("layout", "random")
    src    = int(data.get("src", 0))
    dst    = int(data.get("dst", n - 1))
    if layout not in Graph.LAYOUTS: layout = "random"
    g = Graph(n, layout, src, dst)
    _session["graph"] = g
    return jsonify({"status": "ok", "graph": g.to_dict()})


@app.route("/api/run", methods=["POST"])
def api_run():
    g = _session.get("graph")
    if not g: return jsonify({"status": "error", "msg": "No graph"}), 400
    return jsonify({"status": "ok", "result": astar(g)})


# ══════════════════════════════════════════════════════════════
#  INLINE HTML PAGE  (self-contained, no /templates needed)
# ══════════════════════════════════════════════════════════════

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>A* Pathfinding Visualizer</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#0d1117;--panel:#161b22;--card:#1c2433;--hover:#212c3d;
  --border:#253045;--border2:#2d3f5a;
  --teal:#2dd4bf;--blue:#60a5fa;--purple:#a78bfa;
  --amber:#fbbf24;--green:#34d399;--red:#f87171;
  --text:#e2e8f0;--text2:#94a3b8;--text3:#475569;--r:6px;
}
*{margin:0;padding:0;box-sizing:border-box;}
html,body{height:100%;overflow:hidden;}
body{background:var(--bg);color:var(--text);font-family:'DM Sans',system-ui,sans-serif;font-size:13px;display:flex;flex-direction:column;}
.hdr{flex-shrink:0;height:52px;display:flex;align-items:center;justify-content:space-between;padding:0 20px;background:var(--panel);border-bottom:1px solid var(--border);position:relative;z-index:10;}
.hdr::after{content:'';position:absolute;bottom:0;left:0;right:0;height:1px;background:linear-gradient(90deg,transparent,var(--teal),transparent);opacity:.22;}
.brand{display:flex;align-items:center;gap:12px;}
.brand-icon{width:32px;height:32px;border-radius:8px;background:linear-gradient(135deg,rgba(45,212,191,.2),rgba(96,165,250,.1));border:1px solid rgba(45,212,191,.3);display:flex;align-items:center;justify-content:center;font-size:15px;}
.brand-text{font-size:15px;font-weight:600;letter-spacing:-.2px;}
.brand-text span{color:var(--teal);}
.brand-sub{font-size:10px;color:var(--text3);margin-top:1px;font-family:'DM Mono',monospace;}
.hdr-badges{display:flex;gap:6px;}
.badge{font-family:'DM Mono',monospace;font-size:10px;padding:3px 10px;border-radius:20px;background:var(--card);border:1px solid var(--border2);color:var(--text2);}
.badge.hi{background:rgba(45,212,191,.1);border-color:rgba(45,212,191,.3);color:var(--teal);}

.bar{flex-shrink:0;height:48px;display:flex;align-items:center;gap:8px;padding:0 16px;background:var(--panel);border-bottom:1px solid var(--border);overflow-x:auto;}
.tg{display:flex;align-items:center;gap:6px;flex-shrink:0;}
.tlbl{font-size:10px;color:var(--text3);font-weight:500;white-space:nowrap;}
.tsep{width:1px;height:24px;background:var(--border);flex-shrink:0;margin:0 4px;}
select,input[type=number]{background:var(--card);border:1px solid var(--border2);color:var(--text);font-family:'DM Sans',sans-serif;font-size:12px;padding:5px 8px;border-radius:var(--r);outline:none;cursor:pointer;transition:border-color .2s;}
select:hover,input[type=number]:hover,select:focus,input[type=number]:focus{border-color:var(--teal);}
input[type=number]{width:56px;}
.btn{font-family:'DM Sans',sans-serif;font-size:11px;font-weight:600;padding:6px 14px;border:1px solid transparent;border-radius:var(--r);cursor:pointer;transition:all .15s;flex-shrink:0;white-space:nowrap;}
.btn:disabled{opacity:.3;cursor:not-allowed;}
.b-gen{background:rgba(45,212,191,.1);border-color:rgba(45,212,191,.35);color:var(--teal);}
.b-gen:not(:disabled):hover{background:rgba(45,212,191,.2);}
.b-run{background:rgba(52,211,153,.1);border-color:rgba(52,211,153,.35);color:var(--green);}
.b-run:not(:disabled):hover{background:rgba(52,211,153,.2);}
.b-stp{background:rgba(251,191,36,.1);border-color:rgba(251,191,36,.35);color:var(--amber);}
.b-stp:not(:disabled):hover{background:rgba(251,191,36,.2);}
.b-rst{background:rgba(248,113,113,.07);border-color:rgba(248,113,113,.3);color:var(--red);}
.b-rst:not(:disabled):hover{background:rgba(248,113,113,.14);}
input[type=range]{-webkit-appearance:none;height:3px;width:88px;background:var(--border);border-radius:2px;outline:none;cursor:pointer;}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:11px;height:11px;border-radius:50%;background:var(--teal);cursor:pointer;}

.prog-wrap{height:2px;background:var(--border);flex-shrink:0;}
.prog-bar{height:100%;background:linear-gradient(90deg,var(--purple),var(--teal));width:0%;transition:width .1s;}

.main{flex:1;display:grid;grid-template-columns:1fr 340px;overflow:hidden;min-height:0;}
.carea{position:relative;overflow:hidden;background:radial-gradient(ellipse 50% 60% at 35% 45%,rgba(45,212,191,.03) 0%,transparent 60%);}
.carea::before{content:'';position:absolute;inset:0;pointer-events:none;background-image:radial-gradient(circle,rgba(255,255,255,.03) 1px,transparent 1px);background-size:28px 28px;}
#cv{width:100%;height:100%;display:block;position:relative;z-index:1;}

.iter-ov{position:absolute;top:14px;left:16px;z-index:5;background:rgba(13,17,23,.9);backdrop-filter:blur(8px);border:1px solid var(--border2);border-radius:var(--r);padding:8px 14px;display:flex;align-items:center;gap:14px;}
.iov-item{display:flex;flex-direction:column;align-items:center;gap:1px;}
.iov-val{font-family:'DM Mono',monospace;font-size:16px;font-weight:500;color:var(--teal);}
.iov-lbl{font-size:9px;color:var(--text3);letter-spacing:.5px;text-transform:uppercase;}
.iov-div{width:1px;height:28px;background:var(--border);}
.formula{position:absolute;bottom:14px;left:16px;z-index:5;background:rgba(13,17,23,.9);backdrop-filter:blur(8px);border:1px solid var(--border2);border-radius:var(--r);padding:6px 14px;font-family:'DM Mono',monospace;font-size:10px;color:var(--text3);}
.formula b{color:var(--teal);}

.rp{display:flex;flex-direction:column;background:var(--panel);border-left:1px solid var(--border);overflow:hidden;}
.sec{padding:12px 14px;border-bottom:1px solid var(--border);flex-shrink:0;}
.sec.grow{flex:1;overflow:hidden;display:flex;flex-direction:column;min-height:0;}
.sec-hdr{display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;}
.sec-title{font-size:10px;font-weight:600;color:var(--text2);letter-spacing:.8px;text-transform:uppercase;}
.sec-cnt{font-family:'DM Mono',monospace;font-size:9px;background:var(--card);border:1px solid var(--border2);color:var(--text3);padding:1px 7px;border-radius:10px;}

.stats-row{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;}
.stat-card{background:var(--card);border:1px solid var(--border2);border-radius:var(--r);padding:8px 10px;}
.stat-v{font-family:'DM Mono',monospace;font-size:18px;font-weight:500;color:var(--teal);line-height:1;}
.stat-l{font-size:9px;color:var(--text3);margin-top:3px;letter-spacing:.4px;text-transform:uppercase;}
.path-box{margin-top:8px;background:rgba(251,191,36,.06);border:1px solid rgba(251,191,36,.2);border-radius:var(--r);padding:8px 11px;display:none;}
.path-box.on{display:block;}
.path-lbl{font-size:9px;color:var(--text3);text-transform:uppercase;letter-spacing:.5px;margin-bottom:4px;}
.path-val{font-family:'DM Mono',monospace;font-size:9px;color:var(--amber);word-break:break-all;line-height:1.7;}
.path-cost{font-size:10px;color:var(--green);margin-top:4px;font-weight:500;}

.leg-grid{display:grid;grid-template-columns:1fr 1fr;gap:5px;}
.leg-row{display:flex;align-items:center;gap:8px;font-size:10px;color:var(--text2);}
.leg-dot{width:12px;height:12px;border-radius:50%;flex-shrink:0;border:2px solid transparent;}

.tabs{display:flex;gap:2px;}
.tab{font-size:10px;font-weight:500;padding:4px 11px;border-radius:4px;cursor:pointer;color:var(--text3);background:transparent;border:1px solid transparent;transition:all .15s;}
.tab.on{background:var(--card);color:var(--teal);border-color:var(--border2);}
.tab:not(.on):hover{color:var(--text2);}
.tab-pane{display:none;flex:1;overflow:hidden;flex-direction:column;min-height:0;}
.tab-pane.on{display:flex;}
.scroll{overflow-y:auto;flex:1;min-height:0;}

.ol-hdr{display:grid;grid-template-columns:24px 40px 52px 52px 52px;gap:4px;padding:0 8px 5px;font-size:8px;color:var(--text3);letter-spacing:.5px;text-transform:uppercase;}
.ol-row{display:grid;grid-template-columns:24px 40px 52px 52px 52px;gap:4px;align-items:center;padding:5px 8px;margin-bottom:2px;background:var(--card);border:1px solid var(--border2);border-radius:4px;font-family:'DM Mono',monospace;font-size:9px;animation:fi .18s ease;}
.ol-row.best{border-color:rgba(45,212,191,.45);background:rgba(45,212,191,.07);}
.r-rank{color:var(--text3);font-size:8px;}.r-node{color:var(--text);font-weight:500;}
.r-g{color:var(--blue);}.r-h{color:var(--purple);}.r-f{color:var(--teal);font-weight:500;}

.chips{display:flex;flex-wrap:wrap;gap:5px;padding:4px 0;}
.chip{font-family:'DM Mono',monospace;font-size:10px;font-weight:500;padding:3px 10px;border-radius:4px;background:var(--card);border:1px solid var(--border2);color:var(--text2);animation:fi .18s ease;}
.chip.src{border-color:rgba(52,211,153,.45);color:var(--green);}
.chip.dst{border-color:rgba(248,113,113,.45);color:var(--red);}
.chip.path{border-color:rgba(251,191,36,.4);color:var(--amber);}

.log-row{padding:5px 8px;margin-bottom:2px;background:var(--card);border-left:2px solid var(--border2);border-radius:0 4px 4px 0;font-size:10px;line-height:1.55;animation:fi .18s ease;}
.log-row.cur{border-left-color:var(--teal);}
.l-i{font-family:'DM Mono',monospace;font-size:9px;color:var(--purple);font-weight:500;}
.l-n{color:var(--amber);}.l-g{color:var(--blue);}.l-h{color:var(--purple);}.l-f{color:var(--teal);font-weight:500;}

@keyframes fi{from{opacity:0;transform:translateY(3px)}to{opacity:1;transform:none}}
::-webkit-scrollbar{width:3px;}::-webkit-scrollbar-track{background:transparent;}::-webkit-scrollbar-thumb{background:var(--border);border-radius:2px;}
.toast{position:fixed;bottom:18px;left:50%;transform:translateX(-50%) translateY(55px);background:var(--card);border:1px solid var(--border2);border-left:3px solid var(--teal);padding:7px 18px;border-radius:var(--r);font-size:11px;transition:transform .25s;z-index:10000;white-space:nowrap;box-shadow:0 4px 20px rgba(0,0,0,.4);}
.toast.on{transform:translateX(-50%) translateY(0);}
</style>
</head>
<body>
<header class="hdr">
  <div class="brand">
    <div class="brand-icon">&#10022;</div>
    <div>
      <div class="brand-text">A<span>*</span> Pathfinding Visualizer</div>
      <div class="brand-sub">8-connected graph &nbsp;|&nbsp; Euclidean heuristic &nbsp;|&nbsp; Python backend</div>
    </div>
  </div>
  <div class="hdr-badges">
    <div class="badge hi">f(n) = g(n) + h(n)</div>
    <div class="badge">h = Euclidean</div>
    <div class="badge">8-connected</div>
  </div>
</header>
<div class="bar">
  <div class="tg"><span class="tlbl">Layout</span>
    <select id="iL"><option value="random">Random</option><option value="circle">Circle</option><option value="grid">Grid</option><option value="tree">Binary Tree</option><option value="star">Star</option><option value="spiral">Spiral</option><option value="ladder">Ladder</option><option value="bipartite">Bipartite</option></select>
  </div>
  <div class="tg"><span class="tlbl">Nodes</span><input type="number" id="iN" value="10" min="4" max="18"></div>
  <div class="tg"><span class="tlbl">Source</span><input type="number" id="iS" value="0" min="0"></div>
  <div class="tg"><span class="tlbl">Goal</span><input type="number" id="iG" value="9" min="0"></div>
  <div class="tsep"></div>
  <button class="btn b-gen" id="bG">&#8862; New Graph</button>
  <button class="btn b-run" id="bR" disabled>&#9654; Run A*</button>
  <button class="btn b-stp" id="bS" disabled>&#8594; Step</button>
  <button class="btn b-rst" id="bX">&#8634; Reset</button>
  <div class="tsep"></div>
  <div class="tg"><span class="tlbl">Speed</span><input type="range" id="iSp" min="50" max="1400" value="700"></div>
</div>
<div class="prog-wrap"><div class="prog-bar" id="prog"></div></div>
<div class="main">
  <div class="carea">
    <canvas id="cv"></canvas>
    <div class="iter-ov">
      <div class="iov-item"><div class="iov-val" id="ovI">&#8212;</div><div class="iov-lbl">Iteration</div></div>
      <div class="iov-div"></div>
      <div class="iov-item"><div class="iov-val" id="ovO" style="color:var(--blue)">&#8212;</div><div class="iov-lbl">Open</div></div>
      <div class="iov-div"></div>
      <div class="iov-item"><div class="iov-val" id="ovC" style="color:var(--text2)">&#8212;</div><div class="iov-lbl">Closed</div></div>
      <div class="iov-div"></div>
      <div class="iov-item"><div class="iov-val" id="ovF" style="color:var(--amber)">&#8212;</div><div class="iov-lbl">f(n)</div></div>
    </div>
    <div class="formula"><b>f</b> = g + h &nbsp;|&nbsp; <b>g</b> = actual cost &nbsp;|&nbsp; <b>h</b> = Euclidean to goal</div>
  </div>
  <div class="rp">
    <div class="sec">
      <div class="sec-hdr"><span class="sec-title">Statistics</span></div>
      <div class="stats-row">
        <div class="stat-card"><div class="stat-v" id="sN">&#8212;</div><div class="stat-l">Nodes</div></div>
        <div class="stat-card"><div class="stat-v" id="sE">&#8212;</div><div class="stat-l">Edges</div></div>
        <div class="stat-card"><div class="stat-v" id="sI">&#8212;</div><div class="stat-l">Iters</div></div>
        <div class="stat-card"><div class="stat-v" id="sC" style="font-size:13px">&#8212;</div><div class="stat-l">Cost</div></div>
      </div>
      <div class="path-box" id="pathBox">
        <div class="path-lbl">Shortest Path Found</div>
        <div class="path-val" id="pathVal">&#8212;</div>
        <div class="path-cost" id="pathCost">&#8212;</div>
      </div>
    </div>
    <div class="sec">
      <div class="sec-hdr"><span class="sec-title">Legend</span></div>
      <div class="leg-grid">
        <div class="leg-row"><div class="leg-dot" style="background:#1a2e50;border-color:#60a5fa"></div>Unvisited node</div>
        <div class="leg-row"><div class="leg-dot" style="background:#0d3326;border-color:#34d399"></div>Source (S)</div>
        <div class="leg-row"><div class="leg-dot" style="background:#2d1515;border-color:#f87171"></div>Goal (D)</div>
        <div class="leg-row"><div class="leg-dot" style="background:#0e2438;border-color:#2dd4bf"></div>Processing now</div>
        <div class="leg-row"><div class="leg-dot" style="background:#1a1030;border-color:#a78bfa"></div>In open list</div>
        <div class="leg-row"><div class="leg-dot" style="background:#141c14;border-color:#374151"></div>Closed (settled)</div>
        <div class="leg-row"><div class="leg-dot" style="background:#2e1e00;border-color:#fbbf24"></div>Shortest path &#10003;</div>
      </div>
    </div>
    <div class="sec grow">
      <div class="sec-hdr">
        <div class="tabs">
          <button class="tab on"  id="tabOpen"  >Open List</button>
          <button class="tab"     id="tabClosed">Closed Set</button>
          <button class="tab"     id="tabLog"   >Iter Log</button>
        </div>
        <span class="sec-cnt" id="tabCnt">0</span>
      </div>
      <div class="tab-pane on" id="paneOpen">
        <div class="ol-hdr"><span>#</span><span>Node</span><span class="r-g">g(n)</span><span class="r-h">h(n)</span><span class="r-f">f(n)</span></div>
        <div class="scroll" id="openEl"><div style="color:var(--text3);font-size:10px;padding:4px 8px">Run A* to see open list</div></div>
      </div>
      <div class="tab-pane" id="paneClosed">
        <div class="scroll" id="closedEl"><div style="color:var(--text3);font-size:10px;padding:4px 8px">Closed set appears here</div></div>
      </div>
      <div class="tab-pane" id="paneLog">
        <div class="scroll" id="logEl"><div style="color:var(--text3);font-size:10px;padding:4px 8px">Log appears here...</div></div>
      </div>
    </div>
  </div>
</div>
<div class="toast" id="toast"></div>
<script>
'use strict';
let gData=null,rData=null,stepIdx=0,animating=false,animDone=false;
let animTimer=null,rafId=null,glowT=0,logLines=[],curTab='open';
let dClosed=new Set(),dOpen=new Set(),dCur=-1,dPath=new Set();

const cv=document.getElementById('cv'),ctx=cv.getContext('2d'),DPR=window.devicePixelRatio||1;

function resize(){
  const w=cv.parentElement.clientWidth,h=cv.parentElement.clientHeight;
  cv.width=w*DPR;cv.height=h*DPR;cv.style.width=w+'px';cv.style.height=h+'px';
  ctx.setTransform(1,0,0,1,0,0);ctx.scale(DPR,DPR);
  if(gData)draw();
}
window.addEventListener('resize',resize);

function tc(px,py){
  const w=cv.parentElement.clientWidth,h=cv.parentElement.clientHeight;
  const sc=Math.min(w/800,h/560)*.88;
  return [(w-800*sc)/2+px*sc,(h-560*sc)/2+py*sc];
}

async function api(url,body){
  const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  return r.json();
}

async function doGen(){
  if(animating)return;
  stop();
  const n=cl(+g('iN').value||10,4,18);
  const src=cl(+g('iS').value||0,0,n-1);
  const dst=cl(+g('iG').value||n-1,0,n-1);
  const res=await api('/api/generate',{n,layout:g('iL').value,src,dst});
  if(res.status!=='ok'){toast('Server error');return;}
  gData=res.graph;rData=null;rds();logLines=[];
  g('sN').textContent=gData.n;g('sE').textContent=gData.edges.length;
  g('sI').textContent='—';g('sC').textContent='—';
  g('pathBox').classList.remove('on');g('prog').style.width='0%';
  clearOv();clearPanes();resize();setBtns();draw();
  toast('Graph ready — '+gData.layout+', '+gData.n+' nodes');
}

async function doRun(){
  if(animating||!gData)return;
  stop();
  const res=await api('/api/run',{});
  if(res.status!=='ok'){toast('Server error');return;}
  rData=res.result;stepIdx=0;animDone=false;logLines=[];rds();
  g('pathBox').classList.remove('on');g('prog').style.width='0%';
  g('sI').textContent=rData.total_iters;clearPanes();setBtns();
  rafId=requestAnimationFrame(gloop);schedA();
}

async function doStep(){
  if(animating)return;
  if(!rData){
    const res=await api('/api/run',{});
    if(res.status!=='ok')return;
    rData=res.result;stepIdx=0;animDone=false;logLines=[];rds();
    g('pathBox').classList.remove('on');g('sI').textContent=rData.total_iters;
    clearPanes();setBtns();rafId=requestAnimationFrame(gloop);
  }
  if(stepIdx>=rData.steps.length){toast('Complete!');return;}
  applyS(stepIdx);stepIdx++;draw();
  if(stepIdx>=rData.steps.length)finishA();
}

function schedA(){
  animating=true;
  const d=Math.max(10,1420-+g('iSp').value);
  animTimer=setTimeout(()=>{
    if(stepIdx>=rData.steps.length){finishA();return;}
    applyS(stepIdx);stepIdx++;draw();schedA();
  },d);
}

function applyS(i){
  const s=rData.steps[i];
  dClosed.add(s.current);
  dCur=i<rData.steps.length-1?rData.steps[i+1].current:-1;
  dOpen=new Set(s.open_list.map(e=>e.node));
  g('ovI').textContent=s.iteration;g('ovO').textContent=s.open_list.length;
  g('ovC').textContent=s.closed_set.length;g('ovF').textContent=s.f;
  g('prog').style.width=((i+1)/rData.steps.length*100)+'%';
  g('sI').textContent=i+1;
  renderOpen(s);renderClosed(s);addLog(s,i);updateCnt(s);
}

function finishA(){
  animating=false;animDone=true;dCur=-1;
  clearTimeout(animTimer);cancelAnimationFrame(rafId);
  g('prog').style.width='100%';dPath=new Set(rData.path);
  g('pathBox').classList.add('on');
  if(rData.path.length){
    g('pathVal').textContent=rData.path.join(' \u2192 ');
    g('pathCost').textContent='Cost: '+rData.path_cost+' \u00b7 '+rData.path_length+' nodes';
    g('sC').textContent=rData.path_cost;
  }else{
    g('pathVal').textContent='No path found';g('pathCost').textContent='Goal unreachable';g('sC').textContent='\u221e';
  }
  setBtns();draw();rafId=requestAnimationFrame(gloop);
  toast(rData.path.length?'\u2713 Path found \u2014 cost '+rData.path_cost:'\u26a0 No path to goal');
}

function gloop(ts){
  glowT=ts*.001;if(gData)draw();
  if(animating||animDone)rafId=requestAnimationFrame(gloop);
}

function draw(){
  const w=cv.parentElement.clientWidth,h=cv.parentElement.clientHeight;
  ctx.clearRect(0,0,w,h);if(!gData)return;
  const pos=gData.positions,src=gData.src,dst=gData.dst;
  const pe=new Set();
  if(animDone&&rData&&rData.path.length){
    const p=rData.path;
    for(let i=0;i<p.length-1;i++){const a=Math.min(p[i],p[i+1]),b=Math.max(p[i],p[i+1]);pe.add(a+'_'+b);}
  }
  // edges
  for(const e of gData.edges){
    const[ax,ay]=tc(pos[e.u].x,pos[e.u].y);const[bx,by]=tc(pos[e.v].x,pos[e.v].y);
    const ek=Math.min(e.u,e.v)+'_'+Math.max(e.u,e.v),ip=pe.has(ek);
    ctx.beginPath();ctx.moveTo(ax,ay);ctx.lineTo(bx,by);
    if(ip){const p=Math.sin(glowT*4)*.5+.5;ctx.strokeStyle='rgba(251,191,36,'+(0.8+p*.2)+')';ctx.lineWidth=4+p*2;ctx.shadowBlur=12;ctx.shadowColor='#fbbf24';}
    else{ctx.strokeStyle='rgba(96,165,250,.16)';ctx.lineWidth=1.8;ctx.shadowBlur=0;}
    ctx.stroke();ctx.shadowBlur=0;
    const mx=(ax+bx)/2,my=(ay+by)/2;
    ctx.beginPath();ctx.arc(mx,my,11,0,Math.PI*2);
    ctx.fillStyle=ip?'rgba(251,191,36,.2)':'rgba(13,17,23,.9)';ctx.fill();
    ctx.strokeStyle=ip?'#fbbf24':'#2d3f5a';ctx.lineWidth=1;ctx.stroke();
    ctx.font='bold 9px DM Mono';ctx.fillStyle=ip?'#fbbf24':'#64748b';
    ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(e.w,mx,my);
  }
  // nodes
  for(let i=0;i<gData.n;i++){
    const[cx,cy]=tc(pos[i].x,pos[i].y);
    const isCl=dClosed.has(i),isOp=dOpen.has(i),iP=dPath.has(i),iC=dCur===i;
    const r=iC?22+Math.sin(glowT*6)*2:20;
    let fill='#111e38',stroke='#60a5fa',glow=null;
    if(i===src){fill='#0d3326';stroke='#34d399';glow='#34d399';}
    if(i===dst){fill='#2d1515';stroke='#f87171';glow='#f87171';}
    if(isCl&&i!==src&&i!==dst){fill='#141c14';stroke='#374151';}
    if(isOp&&!isCl&&i!==src&&i!==dst){stroke='#a78bfa';}
    if(iP&&i!==src&&i!==dst){fill='#2e1e00';stroke='#fbbf24';glow='#fbbf24';}
    if(iC){fill='#0e2438';stroke='#2dd4bf';glow='#2dd4bf';}
    if(glow){const p=Math.abs(Math.sin(glowT*3.5));ctx.beginPath();ctx.arc(cx,cy,r+8+p*4,0,Math.PI*2);ctx.strokeStyle=glow+'25';ctx.lineWidth=3;ctx.stroke();}
    ctx.beginPath();ctx.arc(cx,cy,r,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();ctx.strokeStyle=stroke;ctx.lineWidth=2.2;ctx.stroke();
    ctx.font='600 12px DM Sans';ctx.fillStyle=(iC||glow)?'#fff':'#94a3b8';
    ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.fillText(i===src?'S':i===dst?'D':i,cx,cy);
    if(rData&&rData.f_score[i]>=0){
      ctx.font='500 9px DM Mono';
      ctx.fillStyle=iP?'#fbbf24':iC?'#2dd4bf':isCl?'#475569':'#60a5fa';
      ctx.textAlign='center';ctx.textBaseline='bottom';
      ctx.fillText('f='+rData.f_score[i],cx,cy-r-4);
    }
  }
}

function renderOpen(s){
  const el=g('openEl');
  if(!s.open_list.length){el.innerHTML='<div style="color:var(--text3);font-size:10px;padding:4px 8px">Open list empty</div>';return;}
  el.innerHTML=s.open_list.slice(0,20).map((e,i)=>
    '<div class="ol-row '+(i===0?'best':'')+'"><span class="r-rank">'+(i===0?'&#9654;':i+1)+'</span><span class="r-node">n'+e.node+'</span><span class="r-g">'+e.g+'</span><span class="r-h">'+e.h+'</span><span class="r-f">'+e.f+'</span></div>'
  ).join('');
  if(s.open_list.length>20)el.innerHTML+='<div style="color:var(--text3);font-size:9px;padding:3px 8px">...+'+(s.open_list.length-20)+' more</div>';
}

function renderClosed(s){
  const el=g('closedEl');
  if(!s.closed_set.length){el.innerHTML='<div style="color:var(--text3);font-size:10px;padding:4px 8px">Empty</div>';return;}
  const ps=new Set(rData.path||[]);
  el.innerHTML='<div class="chips">'+s.closed_set.map(n=>{
    const cls=n===gData.src?'src':n===gData.dst?'dst':ps.has(n)&&animDone?'path':'';
    return '<div class="chip '+cls+'">'+(n===gData.src?'S':n===gData.dst?'D':n)+'</div>';
  }).join('')+'</div>';
}

function addLog(s,i){
  logLines.unshift('<div class="log-row '+(i===stepIdx-1?'cur':'')+'"><span class="l-i">#'+s.iteration+'</span> Expand <span class="l-n">node '+s.current+'</span> <span class="l-g">g='+s.g+'</span> <span class="l-h">h='+s.h+'</span> <span class="l-f">f='+s.f+'</span> \u2192 open:'+s.open_list.length+' closed:'+s.closed_set.length+'</div>');
  g('logEl').innerHTML=logLines.slice(0,80).join('');
}

function updateCnt(s){
  const m={open:s.open_list.length,closed:s.closed_set.length,log:logLines.length};
  g('tabCnt').textContent=m[curTab]||0;
}

function switchTab(t){
  curTab=t;
  ['Open','Closed','Log'].forEach(x=>{
    g('tab'+x).classList.toggle('on',x.toLowerCase()===t);
    g('pane'+x).classList.toggle('on',x.toLowerCase()===t);
  });
  if(rData&&stepIdx>0){
    const s=rData.steps[Math.min(stepIdx-1,rData.steps.length-1)];
    const m={open:s.open_list.length,closed:s.closed_set.length,log:logLines.length};
    g('tabCnt').textContent=m[t]||0;
  }
}

function clearPanes(){
  g('openEl').innerHTML='<div style="color:var(--text3);font-size:10px;padding:4px 8px">Run A* to see open list</div>';
  g('closedEl').innerHTML='<div style="color:var(--text3);font-size:10px;padding:4px 8px">Closed set appears here</div>';
  g('logEl').innerHTML='<div style="color:var(--text3);font-size:10px;padding:4px 8px">Log appears here...</div>';
  g('tabCnt').textContent='0';
}
function clearOv(){g('ovI').textContent='\u2014';g('ovO').textContent='\u2014';g('ovC').textContent='\u2014';g('ovF').textContent='\u2014';}
function g(id){return document.getElementById(id);}
function cl(v,lo,hi){return Math.max(lo,Math.min(hi,v));}
function stop(){clearTimeout(animTimer);cancelAnimationFrame(rafId);animating=false;animDone=false;}
function rds(){dClosed=new Set();dOpen=new Set();dCur=-1;dPath=new Set();stepIdx=0;}
function setBtns(){
  const busy=animating;
  g('bG').disabled=busy;g('bR').disabled=busy||!gData;
  g('bS').disabled=busy||!gData||animDone;g('bX').disabled=busy;
}
function doReset(){
  stop();gData=null;rData=null;logLines=[];rds();
  ['sN','sE','sI','sC'].forEach(id=>g(id).textContent='\u2014');
  g('pathBox').classList.remove('on');g('prog').style.width='0%';
  clearOv();clearPanes();setBtns();
  ctx.clearRect(0,0,cv.parentElement.clientWidth,cv.parentElement.clientHeight);
}
function toast(msg){const el=g('toast');el.textContent=msg;el.classList.add('on');setTimeout(()=>el.classList.remove('on'),3200);}

g('bG').addEventListener('click',doGen);
g('bR').addEventListener('click',doRun);
g('bS').addEventListener('click',doStep);
g('bX').addEventListener('click',doReset);
g('tabOpen').addEventListener('click',()=>switchTab('open'));
g('tabClosed').addEventListener('click',()=>switchTab('closed'));
g('tabLog').addEventListener('click',()=>switchTab('log'));
window.addEventListener('load',()=>{resize();setBtns();doGen();});
</script>
</body>
</html>"""


if __name__ == "__main__":
    print()
    print("╔══════════════════════════════════════════╗")
    print("║   A* Pathfinding Visualizer              ║")
    print("║   http://127.0.0.1:5001                  ║")
    print("╚══════════════════════════════════════════╝")
    print()
    app.run(debug=True, port=5001)
