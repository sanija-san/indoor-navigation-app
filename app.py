"""
Indoor Navigation System - Flask Backend
Role-Based Access: Visitor (limited), Exam Candidate (exam hall), Admin (full + dashboard).
Session-based auth; only Admin uses username/password.
"""
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import os
import secrets

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(16))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Indoor map: nodes (locations) and edges (paths with distance in meters)
# ---------------------------------------------------------------------------
FLOOR_NODES = {
    "entrance": "Main Entrance",
    "lobby": "Lobby",
    "corridor_a": "Corridor A",
    "room_101": "Room 101",
    "room_102": "Room 102",
    "exam_hall": "Exam Hall",
    "staircase": "Staircase",
    "cafeteria": "Cafeteria",
}

# Visitor sees friendly labels for common campus places (library, office, canteen)
VISITOR_LABELS = {
    "entrance": "Main Entrance",
    "lobby": "Lobby",
    "corridor_a": "Main Corridor",
    
    "room_102": "Office",
    
    "cafeteria": "Canteen",
}

FLOOR_EDGES = {
    ("entrance", "lobby"): 10,
    ("lobby", "corridor_a"): 15,
    ("corridor_a", "room_101"): 8,
    ("corridor_a", "room_102"): 12,
    ("corridor_a", "exam_hall"): 6,
    ("lobby", "staircase"): 7,
    ("staircase", "cafeteria"): 20,
}

# RBAC: which node IDs each role can use for navigation
ROLE_NODES = {
    "visitor": ["entrance", "lobby", "corridor_a", "room_102", "cafeteria"],  # general campus (library, office, canteen)
    "exam_candidate": ["entrance", "lobby", "corridor_a", "exam_hall"],                               # exam hall only
    "admin": list(FLOOR_NODES.keys()),                                                               # full access
}
VALID_ROLES = set(ROLE_NODES.keys())

# Admin credentials (single admin for demo; in production use proper auth/database)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "1234"


def build_adjacency(edges):
    graph = {node: [] for node in FLOOR_NODES.keys()}
    for (a, b), d in edges.items():
        graph[a].append((b, d))
        graph[b].append((a, d))
    return graph


GRAPH = build_adjacency(FLOOR_EDGES)


def shortest_path(start, end):
    """Dijkstra's algorithm for shortest path on the indoor graph."""
    if start not in GRAPH or end not in GRAPH:
        return None
    import heapq
    dist = {node: float("inf") for node in GRAPH}
    prev = {node: None for node in GRAPH}
    dist[start] = 0
    heap = [(0, start)]
    while heap:
        current_dist, node = heapq.heappop(heap)
        if node == end:
            break
        if current_dist > dist[node]:
            continue
        for neighbor, weight in GRAPH[node]:
            nd = current_dist + weight
            if nd < dist[neighbor]:
                dist[neighbor] = nd
                prev[neighbor] = node
                heapq.heappush(heap, (nd, neighbor))
    if dist[end] == float("inf"):
        return None
    path_nodes = []
    node = end
    while node is not None:
        path_nodes.append(node)
        node = prev[node]
    path_nodes.reverse()
    steps = []
    total_distance = 0
    for i in range(len(path_nodes) - 1):
        a, b = path_nodes[i], path_nodes[i + 1]
        segment_distance = FLOOR_EDGES.get((a, b)) or FLOOR_EDGES.get((b, a)) or 0
        total_distance += segment_distance
        steps.append({
            "from": a, "to": b,
            "from_label": FLOOR_NODES[a], "to_label": FLOOR_NODES[b],
            "distance": segment_distance,
            "instruction": f"Walk from {FLOOR_NODES[a]} to {FLOOR_NODES[b]} for {segment_distance} meters.",
        })
    return {"nodes": path_nodes, "total_distance": total_distance, "steps": steps}


def get_role():
    """Current user role from session (visitor, exam_candidate, admin)."""
    return session.get("role")


def is_admin():
    """True if session has admin role and admin authentication."""
    return (
        session.get("role") == "admin"
        and session.get("admin_authenticated") is True
    )


# ---------------------------------------------------------------------------
# Home & role selection (Visitors and Exam Candidates do NOT see admin login)
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    """Home page: three options — Continue as Visitor, Continue as Exam Candidate, Admin Login."""
    return render_template("home.html")


@app.route("/set-role", methods=["POST"])
def set_role():
    """Set session role for Visitor or Exam Candidate and redirect to navigation."""
    role = request.form.get("role") or (request.get_json(silent=True) or {}).get("role")
    role = (role or "").strip().lower()
    if role not in ("visitor", "exam_candidate"):
        return redirect(url_for("home"))
    session["role"] = role
    session["admin_authenticated"] = False
    return redirect(url_for("app_navigate"))


# ---------------------------------------------------------------------------
# Admin login (only Admin is asked for username/password)
# ---------------------------------------------------------------------------
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    """Admin login page. GET: show form. POST: validate credentials and set session."""
    if request.method == "GET":
        if is_admin():
            return redirect(url_for("admin_dashboard"))
        return render_template("admin_login.html")
    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""
    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        session["role"] = "admin"
        session["admin_authenticated"] = True
        return redirect(url_for("admin_dashboard"))
    return render_template("admin_login.html", error="Invalid username or password.")


# ---------------------------------------------------------------------------
# Navigation app (Visitor / Exam Candidate / Admin — role-based view)
# ---------------------------------------------------------------------------
@app.route("/app")
def app_navigate():
    """Navigation page. Requires session role; otherwise redirect to home (prevents direct URL access)."""
    role = get_role()
    if not role or role not in VALID_ROLES:
        return redirect(url_for("home"))
    # Visitor sees friendly labels (library, office, canteen); others see FLOOR_NODES
    node_labels = VISITOR_LABELS if role == "visitor" else FLOOR_NODES
    allowed = ROLE_NODES.get(role, [])
    # Only pass nodes that this role can access (for dropdowns)
    nodes_for_role = {k: node_labels.get(k, FLOOR_NODES.get(k, k)) for k in allowed if k in (node_labels or FLOOR_NODES)}
    return render_template(
        "app.html",
        nodes=nodes_for_role,
        role=role,
        all_nodes=FLOOR_NODES,
    )


# ---------------------------------------------------------------------------
# Admin dashboard (protected: only Admin; redirect non-admin to home)
# ---------------------------------------------------------------------------
@app.route("/admin")
def admin_dashboard():
    """Admin dashboard: full map + management. Non-admin accessing via URL is redirected to home."""
    if not is_admin():
        return redirect(url_for("home"))
    return render_template("admin.html", nodes=FLOOR_NODES)


# ---------------------------------------------------------------------------
# Logout (clear session, back to home)
# ---------------------------------------------------------------------------
@app.route("/logout")
def logout():
    """Clear session and redirect to home."""
    session.clear()
    return redirect(url_for("home"))


# ---------------------------------------------------------------------------
# API: current user role (for frontend)
# ---------------------------------------------------------------------------
@app.route("/api/me")
def api_me():
    """Return current session role for the navigation app."""
    role = get_role()
    if not role or role not in VALID_ROLES:
        return jsonify({"error": "Not authenticated"}), 401
    return jsonify({"role": role})


@app.route("/api/allowed-nodes")
def allowed_nodes():
    """Return list of node IDs allowed for the current session role (or query param for same-origin use)."""
    role = request.args.get("role", "").strip() or get_role()
    if not role or role not in VALID_ROLES:
        return jsonify({"error": "Invalid role"}), 400
    return jsonify({"nodes": ROLE_NODES[role]})


# ---------------------------------------------------------------------------
# Route calculation (uses session role; rejects if no/invalid role)
# ---------------------------------------------------------------------------
@app.route("/route", methods=["POST"])
def route():
    """Compute shortest path. Role taken from session; start/end must be in role's allowed nodes."""
    role = get_role()
    if not role or role not in VALID_ROLES:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json(force=True) or {}
    start = (data.get("start") or "").strip()
    end = (data.get("end") or "").strip()
    if not start or not end:
        return jsonify({"error": "Missing start or end"}), 400
    if start == end:
        return jsonify({"error": "Start and destination are the same"}), 400
    allowed = set(ROLE_NODES[role])
    if start not in allowed or end not in allowed:
        return jsonify({"error": "You do not have access to one or both of these locations"}), 403
    result = shortest_path(start, end)
    if result is None:
        return jsonify({"error": "No path found"}), 404
    return jsonify(result)


# ---------------------------------------------------------------------------
# Legacy / index redirect to home
# ---------------------------------------------------------------------------
@app.route("/index.html")
def index_redirect():
    """Redirect old index URL to home."""
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)
