"""Adds the read-only public view. Run from the helpdesk folder:  python patch_public.py"""
import os

def read(p):
    with open(p, encoding="utf-8") as f:
        t = f.read()
        return t if t.endswith("\n") else t + "\n"

def write(p, s):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)

def rep(s, old, new):
    if s.count(old) != 1:
        raise SystemExit("Could not patch: expected text not found once -> " + old[:70])
    return s.replace(old, new)

if "PUBLIC_VIEW" in read("app/__init__.py"):
    raise SystemExit("Already patched.")

# ---- dashboard.py ----
p = "app/routes/dashboard.py"; s = read(p)
s = rep(s, '@bp.get("")\n@roles_required("admin", "agent")\ndef dashboard():\n    by_status', 'def compute_dashboard():\n    by_status')
s = rep(s, '    return jsonify({\n        "total": sum(by_status.values()),', '    return {\n        "total": sum(by_status.values()),')
s = rep(s, '        "unassigned_open": unassigned,\n    })\n', '        "unassigned_open": unassigned,\n    }\n\n\n@bp.get("")\n@roles_required("admin", "agent")\ndef dashboard():\n    return jsonify(compute_dashboard())\n')
write(p, s)

# ---- __init__.py ----
p = "app/__init__.py"; s = read(p)
s = rep(s, "        TOKEN_HOURS=8,\n", '        TOKEN_HOURS=8,\n        PUBLIC_VIEW=os.environ.get("PUBLIC_VIEW", "1").lower() not in ("0", "false", "no"),\n')
s = rep(s, "from .routes import ai, auth_routes, dashboard, teams, tickets, users", "from .routes import ai, auth_routes, dashboard, public, teams, tickets, users")
s = rep(s, "(auth_routes, users, teams, tickets, dashboard, ai)", "(auth_routes, users, teams, tickets, dashboard, public, ai)")
write(p, s)

# ---- public.py ----
write("app/routes/public.py", '''"""Read-only public view: lets visitors browse without signing in.

Exposes no requester names, emails, comments or history. Disable it
completely with the environment variable PUBLIC_VIEW=0.
"""
from flask import Blueprint, current_app, jsonify, request

from .. import db
from ..constants import PRIORITIES, STATUSES
from ..sla import sla_info
from ..util import ApiError, iso, one_of
from .dashboard import compute_dashboard
from .tickets import BASE_SELECT

bp = Blueprint("public", __name__, url_prefix="/api/public")


@bp.before_request
def _gate():
    if not current_app.config.get("PUBLIC_VIEW"):
        raise ApiError(404, "Public view is disabled")


def public_ticket(t):
    return {
        "id": t["id"],
        "title": t["title"],
        "description": t["description"],
        "status": t["status"],
        "priority": t["priority"],
        "category": t["category"],
        "assignee_name": t["assignee_name"],
        "team_name": t["team_name"],
        "resolution": t["resolution"],
        "created_at": iso(t["created_at"]),
        "updated_at": iso(t["updated_at"]),
        "sla": sla_info(t),
        "comments": [],
    }


@bp.get("/tickets")
def list_tickets():
    where, params = [], []
    if request.args.get("status"):
        where.append("t.status = ?")
        params.append(one_of(request.args["status"], STATUSES, "status"))
    if request.args.get("priority"):
        where.append("t.priority = ?")
        params.append(one_of(request.args["priority"], PRIORITIES, "priority"))
    if request.args.get("q"):
        where.append("(t.title LIKE ? OR t.description LIKE ?)")
        like = f"%{request.args['q']}%"
        params += [like, like]
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    rows = db.query(BASE_SELECT + clause + " ORDER BY t.updated_at DESC, t.id DESC LIMIT 100", params)
    return jsonify({"items": [public_ticket(r) for r in rows], "total": len(rows)})


@bp.get("/tickets/<int:ticket_id>")
def get_ticket(ticket_id):
    t = db.query(BASE_SELECT + " WHERE t.id = ?", (ticket_id,), one=True)
    if t is None:
        raise ApiError(404, "Ticket not found")
    return jsonify(public_ticket(t))


@bp.get("/dashboard")
def dashboard():
    return jsonify(compute_dashboard())
''')

# ---- index.html ----
p = "app/static/index.html"; s = read(p)
s = rep(s, ".auth{min-height:100%;display:grid;place-items:center;padding:24px}\n", "")
s = rep(s, ".auth-card{width:min(400px,100%);background:var(--raised);border:1px solid var(--line);border-radius:10px;padding:32px}",
        ".auth-card{width:100%}\n#authDlg{width:min(420px,94vw);padding:28px}")
s = rep(s, ".main{overflow:hidden;display:flex;flex-direction:column;min-width:0}",
        ".mainwrap{overflow:hidden;display:flex;flex-direction:column;min-width:0;min-height:0}\n.main{flex:1;min-height:0;overflow:hidden;display:flex;flex-direction:column;min-width:0}\n.topbar{display:flex;gap:12px;align-items:center;justify-content:space-between;padding:8px 18px;background:var(--accent-soft);border-bottom:1px solid var(--line);font-size:13.5px}")
a = s.index('<div id="auth" class="auth">'); b = s.index('<div id="app"')
s = s[:a] + '''<dialog id="authDlg">
  <form class="auth-card" id="authForm">
    <h1>Helpdesk</h1>
    <p id="authLead">Sign in to log and follow your support tickets.</p>
    <div class="field hidden" id="nameField"><label for="name">Full name</label><input id="name" autocomplete="name"></div>
    <div class="field"><label for="email">Email</label><input id="email" type="email" autocomplete="username" required></div>
    <div class="field"><label for="password">Password</label><input id="password" type="password" autocomplete="current-password" required minlength="8"></div>
    <p class="error" id="authError" role="alert"></p>
    <button class="btn" id="authSubmit" style="width:100%">Sign in</button>
    <p style="margin:14px 0 0;font-size:14px"><span id="authSwap">No account?</span> <button type="button" class="link" id="authToggle">Create one</button>
      <button type="button" class="link" id="authClose" style="float:right;color:var(--muted)">Close</button></p>
    <div class="demo">Demo data loaded? Try <b>admin@helpdesk.local</b>, <b>thabo@helpdesk.local</b> or <b>naledi@helpdesk.local</b> with <b>Passw0rd!</b></div>
  </form>
</dialog>

''' + s[b:]
s = rep(s, '<div id="app" class="shell hidden">', '<div id="app" class="shell">')
s = rep(s, '<div class="who"><b id="whoName">', '<div class="who hidden" id="who"><b id="whoName">')
s = rep(s, '<main class="main" id="main"></main>', '''<div class="mainwrap">
    <div class="topbar hidden" id="topbar"><span id="topMsg"></span><button class="btn small" id="signinBtn">Sign in</button></div>
    <main class="main" id="main"></main>
  </div>''')
s = rep(s, 'S.token=r.token;localStorage.setItem("hd_token",r.token);S.user=r.user;await boot();',
        'S.token=r.token;localStorage.setItem("hd_token",r.token);S.user=r.user;$("#authDlg").close();await boot();')
s = rep(s, '''function logout(){S.token=null;S.user=null;localStorage.removeItem("hd_token");$("#app").classList.add("hidden");$("#auth").classList.remove("hidden");$("#password").value=""}
$("#logout").onclick=logout;''', '''function openAuth(msg){setAuthMode(false);$("#password").value="";if(msg)$("#authLead").textContent=msg;$("#authDlg").showModal();$("#email").focus()}
$("#signinBtn").onclick=()=>openAuth();
$("#authClose").onclick=()=>$("#authDlg").close();
function logout(){S.token=null;S.user=null;localStorage.removeItem("hd_token");enterGuest()}
$("#logout").onclick=logout;
async function enterGuest(){
  S.user=null;S.agents=[];S.teams=[];S.sel=null;S.detail=null;
  $("#who").classList.add("hidden");
  document.querySelectorAll(".staff").forEach(b=>b.classList.remove("hidden"));
  try{await api("/public/dashboard")}
  catch{$("#topbar").classList.add("hidden");$("#main").innerHTML=`<div class="empty">Please sign in to continue.</div>`;openAuth();return}
  $("#topbar").classList.remove("hidden");
  $("#topMsg").textContent="You are viewing a read-only demo. Sign in to open or manage tickets.";
  show("tickets");
}''')
s = rep(s, '''  $("#auth").classList.add("hidden");$("#app").classList.remove("hidden");''', '''  $("#topbar").classList.add("hidden");$("#who").classList.remove("hidden");''')
s = rep(s, 'try{S.tickets=(await api("/tickets?"+p)).items}', 'try{S.tickets=(await api((S.user?"/tickets?":"/public/tickets?")+p)).items}')
s = rep(s, 'try{S.detail=await api("/tickets/"+id)}', 'try{S.detail=await api((S.user?"/tickets/":"/public/tickets/")+id)}')
s = rep(s, 'let d;try{d=await api("/dashboard")}', 'let d;try{d=await api(S.user?"/dashboard":"/public/dashboard")}')
s = rep(s, '$("#newBtn").onclick=()=>{$("#newForm").reset();', '$("#newBtn").onclick=()=>{if(!S.user)return openAuth("Sign in to open a support ticket.");$("#newForm").reset();')
s = rep(s, "  const nexts=TRANSITIONS[t.status].filter(", "  const guest=!S.user;\n  const nexts=guest?[]:TRANSITIONS[t.status].filter(")
s = rep(s, '<span class="chip">From ${esc(t.requester_name)}</span>', '${t.requester_name?`<span class="chip">From ${esc(t.requester_name)}</span>`:""}')
a = s.index('    <div class="controls" style="align-items:center">${nexts.map')
b = s.index('    ${staff()&&t.history?')
s = s[:a] + '    ${guest?"":`' + s[a:b].rstrip() + '`}\n    ${guest?`<p style="color:var(--muted);margin-top:18px">This is a read-only demo view. Sign in to reply to tickets or open your own.</p>`:""}\n' + s[b:]
s = rep(s, '  d.querySelectorAll("[data-next]").forEach(b=>b.onclick=()=>{', '  if(guest)return;\n  d.querySelectorAll("[data-next]").forEach(b=>b.onclick=()=>{')
s = rep(s, "if(S.token)boot();", "S.token?boot():enterGuest();")
write(p, s)

print("Done. Public read-only view added.")