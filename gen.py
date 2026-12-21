import json, urllib.request, datetime
def get(u):
    req=urllib.request.Request(u,headers={'User-Agent':'sea-sync/1.0'})
    return json.load(urllib.request.urlopen(req,timeout=30))
def mins(t):
    p=t.split(':');return int(p[0])*60+int(p[1])
DIRS=['N','NE','E','SE','S','SW','W','NW']
def dn(d): return '--' if d is None else DIRS[round(d/45)%8]
now=datetime.datetime.now(datetime.timezone.utc)
# Morocco = UTC+0 permanent per user context; use Africa/Casablanca via zoneinfo if avail
try:
    from zoneinfo import ZoneInfo; now=datetime.datetime.now(ZoneInfo('Africa/Casablanca'))
except Exception: pass
prayer=[]
for off in (0,1):
    d=now.date()+datetime.timedelta(days=off)
    j=get(f"https://api.aladhan.com/v1/timings/{d.strftime('%d-%m-%Y')}?latitude=31.00087&longitude=-9.67802&method=21&school=0")
    t=j['data']['timings']
    prayer.append({"date":f"{d.year}-{d.month}-{d.day}","times":[["FAJR",mins(t['Fajr'])],["DHUHR",mins(t['Dhuhr'])],["ASR",mins(t['Asr'])],["MAGHRIB",mins(t['Maghrib'])],["ISHA",mins(t['Isha'])]],"sunrise":t['Sunrise']})
surf=[]
for name,lat,lon in [('IMESSOUANE',30.84,-9.82),('IHAHAN',31.00,-9.75)]:
    m=get(f"https://marine-api.open-meteo.com/v1/marine?latitude={lat}&longitude={lon}&current=wave_height,swell_wave_height,swell_wave_period,swell_wave_direction,sea_surface_temperature&hourly=sea_level_height_msl,swell_wave_height&forecast_days=2&timezone=Africa%2FCasablanca")
    f=get(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=wind_speed_10m,wind_direction_10m,wind_gusts_10m&timezone=Africa%2FCasablanca")
    times=m['hourly']['time'];lvl=m['hourly']['sea_level_height_msl'];sw=m['hourly'].get('swell_wave_height') or []
    cur=0
    for i,ts in enumerate(times):
        if datetime.datetime.fromisoformat(ts).replace(tzinfo=now.tzinfo)<=now:cur=i
    swell_hours=[None if cur+i>=len(sw) or sw[cur+i] is None else round(sw[cur+i]*10)/10 for i in range(24)]
    pts=[0 if cur+i<0 or cur+i>=len(lvl) or lvl[cur+i] is None else lvl[cur+i] for i in range(-12,13)]
    mn,mx=min(pts),max(pts)
    curve=[round((v-mn)/(mx-mn)*100)/100 if mx>mn else 0.5 for v in pts]
    tide=None;tide_pct=None;tide_dir=None;prev=None
    for i in range(1,len(lvl)-1):
        if lvl[i] is None or lvl[i-1] is None or lvl[i+1] is None:continue
        is_max=lvl[i]>=lvl[i-1] and lvl[i]>=lvl[i+1];is_min=lvl[i]<=lvl[i-1] and lvl[i]<=lvl[i+1]
        if not(is_max or is_min):continue
        ts=datetime.datetime.fromisoformat(times[i]).replace(tzinfo=now.tzinfo)
        if ts<=now:prev=lvl[i]
        elif tide is None:
            tide={"kind":'HIGH' if is_max else 'LOW',"at":times[i][11:16],"height":round(lvl[i]*10)/10}
            tide_dir='up' if is_max else 'down'
            if prev is not None and lvl[cur] is not None and lvl[i]!=prev:
                tide_pct=max(0,min(100,round((lvl[cur]-prev)/(lvl[i]-prev)*100)))
    c=m.get('current') or {};w=f.get('current') or {}
    swell=c.get('swell_wave_height')
    if swell is None:swell=c.get('wave_height')
    if swell is None and swell_hours and swell_hours[0] is not None:swell=swell_hours[0]
    surf.append({"name":name,"swell":swell,"period":c.get('swell_wave_period'),"swellDir":dn(c.get('swell_wave_direction')),"water":c.get('sea_surface_temperature'),"wind":w.get('wind_speed_10m'),"gust":w.get('wind_gusts_10m'),"windDir":dn(w.get('wind_direction_10m')),"tide":tide,"tideCurve":curve,"tidePct":tide_pct,"tideDir":tide_dir,"swellHours":swell_hours})
out={"ts":int(now.timestamp()*1000),"seaTs":int(now.timestamp()*1000),"prayer":prayer,"surf":surf,"diag":"proxy ok "+now.isoformat()}
open('sea.json','w').write(json.dumps(out,separators=(',',':')))
print(out['diag'],'swell',surf[0]['swell'],'bytes',len(json.dumps(out)))
