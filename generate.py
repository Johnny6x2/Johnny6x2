"""Draws the Night Tram profile images from live GitHub data. Standard library only."""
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
  totalCount nodes{name description pushedAt}}}}"""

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

def smooth(p):
    d=f"M{p[0][0]:.1f},{p[0][1]:.1f}"
    for i in range(len(p)-1):
        a,b,c,e=p[max(i-1,0)],p[i],p[i+1],p[min(i+2,len(p)-1)]
        d+=f" C{b[0]+(c[0]-a[0])/6:.1f},{b[1]+(c[1]-a[1])/6:.1f} {c[0]-(e[0]-b[0])/6:.1f},{c[1]-(e[1]-b[1])/6:.1f} {c[0]:.1f},{c[1]:.1f}"
    return d
NB,Y="#0b1030","#ffc81f"; DUR=20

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
#        sky (top, middle, low, horizon)                  river      hill       ground     title      subtitle
SKY = {"dawn":   (["#4a5a9a","#9a86b8","#f2a7a0","#ffd9a0"], "#7d7fae", "#5f6b7a", "#3d3f63", "#ffffff", "#f4ecff"),
       "day":    (["#4aa3e8","#7cc0f0","#aedcf6","#e3f4fb"], "#4f9fd0", "#6f9a5c", "#5b6478", "#0b1f3a", "#17385f"),
       "sunset": (["#2d2a66","#8a4a86","#e8705f","#ffc064"], "#8a5578", "#4d4358", "#33294a", "#ffffff", "#ffe6d6"),
       "night":  (["#060920","#161d4e","#27306e","#4a3f72"], "#20254f", "#252c5c", "#171a3a", "#ffffff", "#c3caf5")}
SK, RIVER, HILL, GROUND, TITLE, SUB = SKY[PHASE]
LIT = PHASE != "day"
sm=[sum(C[max(0,i-2):i+3])/len(C[max(0,i-2):i+3]) for i in range(52)]
pts=[(-160,455)]+[(i*(900/51),462-min(math.sqrt(sm[i])*17,70)) for i in range(0,52,3)]+[(1060,400)]
d=smooth(pts)
def when(x):  # fraction of the loop when the tram is at x
    seg=[math.dist(pts[i],pts[i+1]) for i in range(len(pts)-1)]; acc=0
    for i,l in enumerate(seg):
        if pts[i][0]<=x<=pts[i+1][0]: return (acc+l*(x-pts[i][0])/(pts[i+1][0]-pts[i][0]))/sum(seg)
        acc+=l
    return 1
def win(x,y,w=5,h=8,arch=True):
    off={"dawn":"#4a4f7a","day":"#3f6f96","sunset":"#4a2f55","night":"#232a55"}[PHASE]; dl=when(x)*DUR-DUR
    shape=f'M{x},{y+h} v{-h+w/2} a{w/2},{w/2} 0 0 1 {w},0 v{h-w/2}Z' if arch else f'M{x},{y} h{w} v{h} h{-w}Z'
    return f'<path d="{shape}" fill="{off}" class="{'w' if LIT else 'd'}" style="animation-delay:{dl:.2f}s"/>'
b='<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1">'+"".join(f'<stop offset="{o}" stop-color="{c}"/>' for o,c in zip((0,.3,.55,.75),SK))+'</linearGradient></defs>'+R(0,0,900,520,"url(#s)",16)
for i in range(130):
    x,y,r,dl=random.uniform(0,900),random.uniform(0,170),random.choice([.5,.8,1.2]),random.random()*3
    if PHASE=="night" or (PHASE in ("dawn","sunset") and i%4==0): b+=Ci(x,y,r,"#fff",f'class="tw" style="animation-delay:{dl:.1f}s"')
if PHASE=="night": b+=Ci(800,66,24,"#f6efc9")+Ci(810,59,21,SK[0])
else:
    sx,sy,col={"dawn":(120,150,"#ffe3a3"),"day":(800,66,"#ffd93b"),"sunset":(760,150,"#ffb03a")}[PHASE]
    b+=Ci(sx,sy,44,col,'opacity=".3"')+Ci(sx,sy,28,col)
if PHASE=="day":
    for cx_,cy_ in ((520,70),(690,120),(390,135)):
        b+=f'<g class="cl">{Ci(cx_,cy_,16,"#fff")}{Ci(cx_+20,cy_-8,21,"#fff")}{Ci(cx_+43,cy_,15,"#fff")}{R(cx_,cy_,43,16,"#fff",8)}</g>'
# river + 25 de Abril style bridge + far statue
b+=R(0,290,900,120,RIVER)
for i in range(60): 
    x=random.uniform(0,880); y=random.uniform(294,340); b+=R(x,y,random.uniform(8,26),1.4,"#e8a27d",0,'opacity=".45" class="tw"')
red="#a63d40"
b+=P("M0,268 H420",red,5)
for tx in (110,300): b+=P(f"M{tx-9},300 L{tx-6},170 M{tx+9},300 L{tx+6},170 M{tx-7},200 h14 M{tx-8},235 h16",red,4)
b+=P("M0,262 Q60,250 110,172 Q205,330 300,172 Q360,250 420,264",red,2)
for x in range(16,420,14):
    y = 172+ (1-((x-205)/95)**2)*79 if 110<x<300 else (172+(110-x)/110*88 if x<=110 else 172+(x-300)/120*90)
    b+=P(f"M{x},{y:.0f} V266",red,.8)
b+=P("M40,292 V236 M32,244 H48",  "#8d93c4",3)+Ci(40,231,4,"#8d93c4")+R(34,262,12,30,"#4b5092")
def house(x,base,w,h,wall,roof="#8e3f35"):
    g=R(x,base-h,w,h+90,wall)+P(f"M{x-3},{base-h} L{x+w*.18},{base-h-14} H{x+w*.82} L{x+w+3},{base-h}Z","none",0,roof)
    cols=int((w-6)//12)
    for r in range(int((h-6)//18)):
        for c in range(cols): g+=win(round(x+6+c*12),round(base-h+8+r*18))
    return g
# castle hill
b+=P("M448,400 C510,330 530,214 576,207 L716,207 C762,214 792,310 852,400Z","none",0,HILL)
stone={"dawn":"#b59a92","day":"#c9ac7f","sunset":"#a9707a","night":"#565b94"}[PHASE]
b+=R(588,184,116,28,stone)+"".join(R(x,178,7,7,stone) for x in range(604,694,13))
for x,top in ((578,164),(620,170),(656,170),(694,164)):
    b+=R(x,top,20,212-top,stone)+"".join(R(x+k*7,top-6,5,7,stone) for k in range(3))
b+=win(584,182,6,11)+win(644,193,6,12)+win(700,182,6,11)
for x,r in ((556,11),(570,8),(726,9),(740,12),(530,8),(764,9)):
    y=206 if 570<=x<=726 else 206+(abs(x-646)-70)*1.05
    b+=Ci(x,y,r,"#3f6b45" if PHASE=="day" else "#1d3140")
# dome (pantheon)
b+=R(792,232,76,70,"#b9b6cf")+P("M802,232 Q830,170 858,232Z","none",0,"#d9d6ea")+R(826,180,8,18,"#d9d6ea")+Ci(830,178,4,"#d9d6ea")
for x in (800,816,834,852): b+=win(x,245,7,16)
# cathedral towers
for x in (428,500): 
    b+=R(x,232,36,130,"#a8977f")+"".join(R(x+k*10,225,6,8,"#a8977f") for k in range(4))+win(x+12,245,12,24)+win(x+12,290,12,18)
b+=R(464,270,36,92,"#8f806c")+Ci(482,298,11,"#232a55",f'stroke="#d8c7a8" stroke-width="2" class="w" style="animation-delay:{when(482)*DUR-DUR:.2f}s"')
# Santa Justa style iron lift
ir="#c7b793"; b+=R(236,190,36,190,"#3a3a62",0,f'stroke="{ir}" stroke-width="2"')+R(224,178,60,14,ir)+R(238,160,32,18,"#3a3a62",0,f'stroke="{ir}" stroke-width="2"')
for y in range(198,370,26): b+=P(f"M236,{y} l36,22 M272,{y} l-36,22",ir,.8)+win(243,y+4,8,14)+win(258,y+4,8,14)
# pastel houses, two rows
pal=["#5d5a8f","#7a5478","#8a6a72","#4e6488","#6f5c8c","#94705f"]
x=-6; k=0
while x<900:
    w=random.choice([32,44,56]); hh=random.randint(34,78)
    if not (200<x+w/2<300 or 410<x+w/2<545): b+=house(x,366,w,hh,pal[k%6])
    x+=w+1; k+=1
x=-20; pal2=["#d9a35f","#c96f6b","#7fa1a8","#d8c7a0","#b77f9d","#8fa87c"]
while x<900:
    w=random.choice([44,56,68]); b+=house(x,412,w,random.randint(30,52),pal2[k%6],"#a84a38"); x+=w+2; k+=1
b+=R(0,0,900,520,"none")
b+=P(d+" L1060,540 L-160,540Z","none",0,GROUND)
b+=P(d,"#b9bfd9",2.5)+P(d,"#6b6f90",1.5,extra='transform="translate(0,6)"')
for x in range(10,900,22): b+=R(x,488+(x%3)*4,14,3,"#2b2f55",1)
b+=P("M0,352 Q450,372 900,338","#c9cde6",.8,extra='opacity=".6"')
# realistic remodelado-style tram, wheels sit on y=0
tr=P("M62,-24 L230,-52 L230,8 Z","none",0,"#fff3b0",'opacity=".16"') if LIT else ""
tr+=R(-60,-12,120,6,"#222",2)
for wx in (-38,38):
    tr+=R(wx-17,-12,34,8,"#2f2f35",3)+Ci(wx-9,-4,6,"#15151a",'stroke="#8b8b92" stroke-width="1.5"')+Ci(wx+9,-4,6,"#15151a",'stroke="#8b8b92" stroke-width="1.5"')
tr+=P("M-62,-12 L-66,-24 L-64,-64 Q-62,-72 -52,-72 H52 Q62,-72 64,-64 L66,-24 L62,-12Z","#8a5a00",1.5,Y)
tr+=R(-64,-40,128,3,"#fff0b8")+R(-65,-22,130,3,"#9b6a00")+""
tr+=P("M-60,-72 Q-56,-80 -44,-80 H44 Q56,-80 60,-72Z","#b9b29c",1,"#efe9d8")+R(-34,-87,68,7,"#efe9d8",3,'stroke="#b9b29c"')+R(-20,-85,40,4,"#1a1a1a",1)+t(0,-81.6,escape(MAIN_PROJECT.upper()),4.5,"#ffd45c","middle",700)
for x in (-44,-28,-12,4,20,36):
    pass
for i in range(7):
    x=-47+i*13.5
    tr+=R(x,-66,11.5,23,"#ffe9ae",2,'stroke="#5a3a10" stroke-width="1.6"')+P(f"M{x},-58 h11.5","#5a3a10",1)
    if i in (1,4,5): tr+=Ci(x+6,-52,3,"#6b4a2a")+R(x+2,-49,8,6,"#6b4a2a",2)
for x in (-62.5,50.5): tr+=R(x,-64,11,46,"#c99400",2,'stroke="#5a3a10"')+R(x+2,-61,7,20,"#ffe9ae",1)
tr+=Ci(63,-22,3.5,"#fffbe0",'stroke="#666"')+Ci(-64,-20,2.5,"#ff5a4d")+R(64,-13,6,5,"#333",1)+R(-70,-13,6,5,"#333",1)
tr+=P("M-6,-87 L-58,-122","#cfd3e8",1.6)+P("M-12,-87 h16","#999",2)
b+=f'<g>{tr}<animateMotion dur="{DUR}s" repeatCount="indefinite" rotate="auto" path="{d}"/></g>'
LABEL={"dawn":"MORNING SERVICE","day":"DAY SERVICE","sunset":"SUNSET SERVICE","night":"NIGHT SERVICE"}[PHASE]
b+=t(30,44,"LINHA 28 · "+LABEL,12,TITLE if PHASE!="night" else Y,w=700,extra='letter-spacing="3"')+t(30,86,escape(NAME),36,TITLE,w=700)+t(30,112,f"data science student · Lisbon skyline, {TODAY.year}",13,SUB)
b+=t(30,506,"hills = my weekly activity"+(" · windows wake as the tram passes" if LIT else ""),11,"#ffffff")
css=".tw{animation:bl 3s infinite}.cl{animation:cl 14s ease-in-out infinite alternate}@keyframes cl{to{transform:translateX(30px)}}"
css+=".w{animation:wk %ds linear infinite}@keyframes wk{0%%{fill:#ffd873}22%%{fill:#ffc456}34%%,97%%{fill:%s}100%%{fill:#ffd873}}"%(DUR,{"dawn":"#4a4f7a","day":"#3f6f96","sunset":"#4a2f55","night":"#232a55"}[PHASE])
save("t-hero",GROUND,b,css+BL,"Tram crossing Lisbon",h=520)


# ---------- about ----------
b = t(36,48,"THE PASSENGER",13,Y,w=700,extra='letter-spacing="3"') + t(36,92,escape(NAME),30,w=700)
b += t(36,126,escape(BIO[0]),15,"#c3caf5") + t(36,148,escape(BIO[1]),15,"#c3caf5")
for i,(v,l) in enumerate([(TOTAL,"contributions"),(PRS,"pull requests"),(best,"day best streak"),(REPOS["totalCount"],"repositories")]):
    b += t(36+i*210,205,v,30,Y,w=700) + t(36+i*210,226,l,12,"#c3caf5")
save("t-about","#111740",b,label="About "+escape(NAME),h=250)

# ---------- departures ----------
def short(s, n): return s if len(s) <= n else s[:n-1] + "…"
def status(pushed):
    age = (TODAY - dt.date.fromisoformat(pushed[:10])).days
    return ("IN SERVICE","#4ade80") if age <= 14 else ("BOARDING",Y) if age <= 60 else ("AT DEPOT","#94a3b8")
nodes = sorted(REPOS["nodes"], key=lambda r: r["name"] != MAIN_PROJECT)[:4]
b = t(36,44,"DEPARTURES",13,Y,w=700,extra='letter-spacing="3"') + t(864,44,"LINE · DESTINATION · STATUS",11,"#777","end")
for i,r in enumerate(nodes + [None]):
    y = 66+i*56
    if r:
        label = r["name"] + (" · " + r["description"] if r["description"] else "")
        s_, col = status(r["pushedAt"]); line = 28 if i == 0 else 12+i
    else:
        label, s_, col, line = "Next project", "NOT ANNOUNCED", "#64748b", "??"
    b += R(30,y,840,46,"#161616",6) + R(42,y+9,44,28,Y if r else "#333",5) + t(64,y+29,line,15,"#111","middle",700)
    b += t(106,y+29,escape(short(label,66)),15,"#f5f5f5") + t(852,y+29,s_,13,col,"end",700)
save("t-board","#0a0a0a",b,label="Departures board of projects",h=82+56*(len(nodes)+1))

# ---------- route map ----------
b = t(36,44,"ROUTE MAP · LAST 12 MONTHS",13,Y,w=700,extra='letter-spacing="3"') + t(864,44,"bigger stop = busier month",12,"#aab4e8","end")
b += P("M60,130 H840",Y,8,extra='stroke-linecap="round"')
top_m = max(1, max(v for _,v in MONTHS))
for i,(m,v) in enumerate(MONTHS):
    x = 60+i*(780/11)
    b += Ci(x,130,7+math.sqrt(v/top_m)*18,"#fff",f'stroke="{Y}" stroke-width="4"') + t(x,184,m,12,"#c3caf5","middle") + t(x,92,v,15,"#fff","middle",700)
b += '<circle cx="60" cy="130" r="6" fill="#ef4444"><animate attributeName="cx" values="60;840" dur="9s" repeatCount="indefinite"/></circle>'
b += t(450,230,"Tools on board:  "+escape(TOOLS),14,"#c3caf5","middle")
save("t-route","#111740",b,label="Monthly route map",h=260)
