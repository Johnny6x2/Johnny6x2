"""Draws the Commit Metro images from live GitHub data. Standard library only."""
import json, math, os, random, sys, urllib.request, datetime as dt
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape

# ---- edit these -------------------------------------------------
USER = os.environ.get("GH_USER", "Johnny6x2")
NAME = "Johnny Johnny"
BIO = ["Data science student in Portugal. I work on data analytics,",
       "forecasting and building predictive models."]
TOOLS = "Python · Streamlit"
MAIN_PROJECT = "PathMaker"
# -----------------------------------------------------------------

QUERY = """query($login:String!){user(login:$login){
 contributionsCollection{totalPullRequestContributions
  contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
 repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){
  totalCount nodes{name description pushedAt primaryLanguage{name color}}}}}"""

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if out.get("errors"):
        sys.exit(f"GitHub API error: {out['errors']}")
    return out["data"]["user"]

U = fetch()
CAL = U["contributionsCollection"]["contributionCalendar"]
DAYS = [d for w in CAL["weeks"] for d in w["contributionDays"]]
C = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in CAL["weeks"]][-52:]
C = [0] * (52 - len(C)) + C
TOTAL = CAL["totalContributions"]
PRS = U["contributionsCollection"]["totalPullRequestContributions"]
REPOS = U["repositories"]
TODAY = dt.date.fromisoformat(DAYS[-1]["date"])
best = run = 0
for d in DAYS:
    run = run + 1 if d["contributionCount"] else 0
    best = max(best, run)

MONTHS = []
for back in range(11, -1, -1):
    y, m = divmod(TODAY.year * 12 + TODAY.month - 1 - back, 12)
    key = f"{y}-{m + 1:02d}"
    MONTHS.append((dt.date(y, m + 1, 1).strftime("%b").upper(),
                   sum(d["contributionCount"] for d in DAYS if d["date"].startswith(key))))

random.seed(6)  # same stars and houses every day, so only data changes
os.makedirs("assets", exist_ok=True)
FONT="ui-monospace,SFMono-Regular,Consolas,monospace"
def t(x,y,s,sz=14,f="#fff",a="start",w=400,extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{sz}" fill="{f}" text-anchor="{a}" font-weight="{w}" {extra}>{s}</text>'
def R(x,y,w,h,f,r=0,extra=""): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{f}" {extra}/>'
def Ci(x,y,r,f,extra=""): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{f}" {extra}/>'
def P(d,s,w=2,f="none",extra=""): return f'<path d="{d}" stroke="{s}" stroke-width="{w}" fill="{f}" {extra}/>'
def save(n,bg,body,css="",label="",h=420):
    open(f"assets/{n}.svg","w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" width="900" height="{h}" font-family="{FONT}" role="img" aria-label="{label}"><style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{R(0,0,900,h,bg,16)}{body}</svg>')
BL="@keyframes bl{50%{opacity:.25}}"

def lisbon_phase(now):
    """dawn / day / sunset / night from the approximate sunrise and sunset in Lisbon."""
    n = now.timetuple().tm_yday
    decl = math.radians(-23.44) * math.cos(2 * math.pi * (n + 10) / 365)
    lat = math.radians(38.72)
    half = math.degrees(math.acos((math.sin(math.radians(-0.833)) - math.sin(lat) * math.sin(decl))
                                  / (math.cos(lat) * math.cos(decl)))) / 15
    g = 2 * math.pi * (n - 81) / 364
    eot = 9.87 * math.sin(2 * g) - 7.53 * math.cos(g) - 1.5 * math.sin(g)
    noon = 12 + 9.14 / 15 - eot / 60  # UTC hours
    u = now.astimezone(dt.timezone.utc)
    hour = u.hour + u.minute / 60
    rise, sett = noon - half, noon + half
    if rise - 0.75 <= hour < rise + 1: return "dawn"
    if rise + 1 <= hour < sett - 1: return "day"
    if sett - 1 <= hour < sett + 0.75: return "sunset"
    return "night"

PHASE = os.environ.get("PHASE", "")
if PHASE not in ("dawn", "day", "sunset", "night"):
    PHASE = lisbon_phase(dt.datetime.now(ZoneInfo("Europe/Lisbon")))
PHASE = os.environ.get("PHASE", "")
if PHASE not in ("dawn", "day", "sunset", "night"):
    PHASE = lisbon_phase(dt.datetime.now(ZoneInfo("Europe/Lisbon")))

# ---------- look: light by day, dark otherwise (Lisbon time) ----------
if PHASE in ("day", "dawn"):
    BG, CARD, FG, MUT, GRID, HOLE = "#f4f1e8", "#ffffff", "#14213d", "#5b6478", "#e4dfd0", "#ffffff"
else:
    BG, CARD, FG, MUT, GRID, HOLE = "#0d1220", "#151c2f", "#f5f7ff", "#9aa6c4", "#1d263d", "#0d1220"
ACT = "#f2b705"

def short(s, n): return s if len(s) <= n else s[:n-1] + "…"
LINES = {}
for r in REPOS["nodes"]:
    lang = r["primaryLanguage"] or {"name": "Other", "color": "#8b93a7"}
    LINES.setdefault(lang["name"], {"color": lang["color"] or "#8b93a7", "repos": []})["repos"].append(r)
ORDER = sorted(LINES, key=lambda k: -len(LINES[k]["repos"]))[:4]

def train(d, color, dur, begin=0):
    car = R(-15,-9,30,18,"#ffffff",6,f'stroke="{color}" stroke-width="4"') + R(-8,-4,6,7,color,1) + R(3,-4,6,7,color,1)
    return (f'<g opacity="0">{car}<set attributeName="opacity" to="1" begin="{begin}s"/>'
            f'<animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" rotate="auto" path="{d}" '
            'keyPoints="0;1;0" keyTimes="0;0.5;1" calcMode="linear"/></g>')

def station(x, y, color, r=9):
    return Ci(x,y,r,HOLE,f'stroke="{color}" stroke-width="5"')

# ---------- map ----------
b = ""
for x in range(0, 900, 45): b += P(f"M{x},0 V480", GRID, 1)
for y in range(0, 480, 45): b += P(f"M0,{y} H900", GRID, 1)
b += P("M-10,430 C160,395 300,470 470,438 S760,400 910,442", "#3b82c4", 26, extra='opacity=".25" stroke-linecap="round"')
b += t(30,44,"COMMIT METRO",13,ACT,w=700,extra='letter-spacing="4"') + t(30,78,escape(NAME),30,FG,w=700)
b += t(30,100,"every line is a language · every stop a project",12,MUT)

# activity line: the last six months
act = "M70,250 H830"
b += P(act, ACT, 11, extra='stroke-linecap="round"')
top = max(1, max(v for _,v in MONTHS[-6:]))
for x,(m,v) in zip((90,205,320,580,695,810), MONTHS[-6:]):
    b += station(x,250,ACT,7+math.sqrt(v/top)*9) + t(x,286,m,12,FG,"middle",700) + t(x,302,v,11,MUT,"middle")

slots = [(150, 1), (360, -1), (150, -1), (360, 1)]  # height, direction
paths = []
for n,name in enumerate(ORDER):
    y, side = slots[n]; col = LINES[name]["color"]
    k = 1 if y < 250 else -1
    x1, end = 450 + side*(abs(250-y)), 450 + side*410
    d = f"M450,250 L{x1},{y} H{end}"
    paths.append((d, col))
    b += P(d, col, 11, extra='stroke-linecap="round" stroke-linejoin="round"')
    repos = LINES[name]["repos"][:3]
    stops = repos + [None]
    lo, hi = x1 + side*45, end - side*25
    for i,r in enumerate(stops):
        x = lo + (hi - lo) * i / max(1, len(stops) - 1)
        if r:
            b += station(x,y,col) + t(x,y-20,escape(short(r["name"],14)),13,FG,"middle",700)
        else:
            b += Ci(x,y,9,HOLE,f'stroke="{col}" stroke-width="3" stroke-dasharray="4 3"') + t(x,y-20,"next stop",11,MUT,"middle")
    tag = 450 + side*300
    b += R(tag-48, y+18, 96, 22, col, 11) + t(tag, y+33, escape(short(name,11).upper()), 11, "#fff", "middle", 700)

if len(ORDER) < 2:
    b += P("M450,250 L340,360 H40", MUT, 6, extra='stroke-dasharray="12 10" opacity=".7"')
    for x in (230, 110): b += Ci(x,360,9,HOLE,f'stroke="{MUT}" stroke-width="3" stroke-dasharray="4 3"')
    b += t(170,336,"under construction: next language",12,MUT,"middle")
b += train(act, ACT, 16)
for i,(d,col) in enumerate(paths): b += train(d, col, 9 + i*2, i)
b += Ci(450,250,26,HOLE,f'stroke="{FG}" stroke-width="6"') + Ci(450,250,36,"none",f'stroke="{ACT}" stroke-width="2" class="pu"')
b += t(450,257,escape("".join(w[0] for w in NAME.split())),18,FG,"middle",800)
b += t(870,464,f"updated {TODAY:%d %b %Y}",10,MUT,"end")
save("m-map",BG,b,".pu{animation:bl 1.8s infinite}"+BL,"Metro map of projects and monthly activity",h=480)

# ---------- passenger card ----------
b = R(0,0,900,8,ACT,4) + Ci(48,50,15,ACT) + t(48,56,"M",16,"#111","middle",800) + t(74,56,"Interchange",15,FG,w=700)
b += t(36,100,escape(NAME),28,FG,w=700) + t(36,132,escape(BIO[0]),14,MUT) + t(36,154,escape(BIO[1]),14,MUT)
for i,(v,l) in enumerate([(TOTAL,"contributions"),(PRS,"pull requests"),(best,"day best streak"),(REPOS["totalCount"],"repositories")]):
    b += t(36+i*210,208,v,30,FG,w=700) + t(36+i*210,230,l,12,MUT)
save("m-about",CARD,b,label="About "+escape(NAME),h=252)

# ---------- stations ----------
nodes = sorted(REPOS["nodes"], key=lambda r: r["name"] != MAIN_PROJECT)[:4]
rows = (len(nodes) + 1) // 2
b = t(36,40,"STATIONS",13,ACT,w=700,extra='letter-spacing="3"')
for i,r in enumerate(nodes):
    x, y = 24 + (i%2)*432, 58 + (i//2)*122
    lang = r["primaryLanguage"] or {"name": "Other", "color": "#8b93a7"}
    col = lang["color"] or "#8b93a7"
    age = (TODAY - dt.date.fromisoformat(r["pushedAt"][:10])).days
    ago = "today" if age <= 0 else f"{age} day{'s' if age != 1 else ''} ago"
    b += R(x,y,420,108,CARD,10) + R(x,y,8,108,col,4) + t(x+26,y+32,escape(short(r["name"],30)),17,FG,w=700)
    b += t(x+26,y+58,escape(short(r["description"] or "No description yet", 46)),12,MUT)
    b += Ci(x+32,y+85,6,col) + t(x+46,y+89,escape(lang["name"]),12,FG) + t(x+398,y+89,"last train: "+ago,11,MUT,"end")
save("m-stations",BG,b,label="Project stations",h=66+rows*122)

# ---------- timetable ----------
weeks = CAL["weeks"][-26:]
peak = max(1, max(d["contributionCount"] for w in weeks for d in w["contributionDays"]))
b = t(36,40,"TIMETABLE · LAST 26 WEEKS",13,ACT,w=700,extra='letter-spacing="3"') + t(864,40,"brighter = busier day",11,MUT,"end")
for i,w in enumerate(weeks):
    for d in w["contributionDays"]:
        row = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7
        v = d["contributionCount"]; x, y = 36+i*32, 62+row*22
        b += R(x,y,26,17,GRID,4)
        if v: b += R(x,y,26,17,ACT,4,f'opacity="{0.35+0.65*math.sqrt(v/peak):.2f}"')
save("m-time",CARD,b,label="Daily activity for the last 26 weeks",h=236)
