import json, urllib.request, urllib.parse, datetime as dt, xml.etree.ElementTree as ET, gzip, re
from pathlib import Path
UTC=dt.timezone.utc
def feed(view, **kw):
    params=dict(feed="modulekit",view=view,key="ccb91f29d6744675",client_code="ahl",fmt="json",lang="en",**kw)
    url="https://lscluster.hockeytech.com/feed/index.php?"+urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=90) as r:
        raw=r.read().decode().strip()
    if not raw.startswith(("{","[")): raw=raw[raw.index("(")+1:raw.rindex(")")]
    data=json.loads(raw)["SiteKit"]
    return next(v for k,v in data.items() if k.lower()==view.lower() and isinstance(v,list))
def get(g,*keys):
    normalized={re.sub(r"[^a-z0-9]","",k.lower()):v for k,v in g.items()}
    return next((normalized[k] for key in keys if (k:=re.sub(r"[^a-z0-9]","",key.lower())) in normalized and normalized[k] not in (None,"")),None)
def stamp(t): return t.strftime("%Y%m%d%H%M%S +0000")
now=dt.datetime.now(UTC)
start=now.replace(hour=0,minute=0,second=0,microsecond=0)-dt.timedelta(days=1)
end=start+dt.timedelta(days=16)
seasons=feed("seasons")
eligible=[s for s in seasons if str(s.get("career"))=="1" and str(s.get("playoff"))!="1" and s.get("start_date","9999")<=now.date().isoformat() and not re.search("preseason|pre-season|all.star",str(s.get("season_name","")),re.I)]
season=max(eligible,key=lambda s:s["start_date"])
games=feed("schedule",season_id=season["season_id"])
teams={}
events={}
for g in games:
    ids=[]; names=[]
    for side in ("home","away"):
        prefix="visiting" if side=="away" else "home"
        tid=get(g,side+"_team_id",prefix+"_team_id",prefix+"_id",prefix+"_team")
        name=get(g,side+"_team_name",prefix+"_team_name",side+"_team_name_full",prefix+"_team_name_full",prefix+"_long_name",prefix+"_team")
        if not tid or not name: raise ValueError("Unknown team fields: "+str(list(g)))
        cid="AHL."+str(tid)
        teams[cid]=(str(name),"https://assets.leaguestat.com/ahl/logos/"+str(tid)+".png")
        ids.append(cid); names.append(str(name))
    if re.search("cancel|postpon|tbd",str(get(g,"game_status","status") or ""),re.I): continue
    raw=get(g,"GameDateISO8601","game_date_iso8601","date_played_iso8601","game_date_time","scheduled_time")
    if not raw:
        # Only use a timezone-aware scorebar timestamp, never guess local time.
        continue
    try: t=dt.datetime.fromisoformat(str(raw).replace("Z","+00:00"))
    except ValueError: continue
    if t.tzinfo is None: continue
    t=t.astimezone(UTC)
    if start<=t<end:
        for cid in ids: events.setdefault(cid,[]).append((t,names[1]+" at "+names[0],get(g,"venue_name","venue")))
if len(teams)!=32: raise ValueError(f"Expected 32 teams, got {len(teams)}")
if not events:
    # Scorebar supplies timezone-aware game timestamps.
    for g in feed("scorebar",numberofdaysback=2,numberofdaysahead=16):
        if re.search("cancel|postpon|tbd",str(get(g,"game_status","status","game_status_string") or ""),re.I): continue
        raw=get(g,"GameDateISO8601","game_date_iso8601")
        if not raw: continue
        t=dt.datetime.fromisoformat(str(raw).replace("Z","+00:00"))
        if t.tzinfo is None: continue
        t=t.astimezone(UTC)
        if not start<=t<end: continue
        ids=["AHL."+str(get(g,"HomeID","home_team_id")),"AHL."+str(get(g,"VisitorID","visiting_team_id","away_team_id"))]
        if not all(cid in teams for cid in ids): raise ValueError("Unknown scorebar teams: "+str(list(g)))
        title=teams[ids[1]][0]+" at "+teams[ids[0]][0]
        for cid in ids: events.setdefault(cid,[]).append((t,title,get(g,"venue_name","venue")))
if not events: raise ValueError("No timed games found; refusing to overwrite guide")
tv=ET.Element("tv",{"generator-info-name":"AHL EPG"})
for cid,(name,logo) in sorted(teams.items(),key=lambda x:x[1][0]):
    ch=ET.SubElement(tv,"channel",id=cid)
    ET.SubElement(ch,"display-name").text=name
    ET.SubElement(ch,"icon",src=logo)
def programme(cid,a,b,title,desc):
    p=ET.SubElement(tv,"programme",channel=cid,start=stamp(a),stop=stamp(b))
    ET.SubElement(p,"title",lang="en").text=title
    ET.SubElement(p,"desc",lang="en").text=desc
    ET.SubElement(p,"category",lang="en").text="Sports"
for cid in sorted(teams):
    cursor=start
    for t,title,venue in sorted(events.get(cid,[]),key=lambda x:x[0]):
        if t<cursor: continue
        if t>cursor: programme(cid,cursor,t,"No Game Scheduled","AHL Hockey")
        stop=min(t+dt.timedelta(hours=3),end)
        programme(cid,t,stop,title,"AHL Hockey"+(" | "+str(venue) if venue else ""))
        cursor=stop
    if cursor<end: programme(cid,cursor,end,"No Game Scheduled","AHL Hockey")
ET.indent(tv)
data=ET.tostring(tv,encoding="utf-8",xml_declaration=True)
Path("epg.xml").write_bytes(data)
Path("epg.xml.gz").write_bytes(gzip.compress(data,mtime=0))
print(f"Generated {len(teams)} channels and {sum(map(len,events.values()))} game entries")
