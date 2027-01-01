"""Build replay or update all eligible Burbank shows on demand or hourly."""
import argparse, json, re, time
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from burbank import replay, report, SCHEDULE, MOVIE
from sweet_spot import read_map

def eligible(date,minutes):
    return minutes > (720 if date.weekday()>=5 else 1020)

def collect(channel):
    from playwright.sync_api import sync_playwright
    now=datetime.now(ZoneInfo("America/Los_Angeles"))
    date=now.date()
    with sync_playwright() as p:
        browser=p.chromium.launch(channel=channel,headless=False)
        page=browser.new_page(timezone_id="America/Los_Angeles",viewport={"width":1300,"height":950})
        page.goto(SCHEDULE,wait_until="domcontentloaded")
        sections=page.get_by_role("list",name=re.compile("AMC Burbank 16, .* Showtimes by",re.I))
        sections.first.wait_for(state="attached",timeout=30000)
        links=sections.evaluate_all("""els=>els.flatMap(el=>Array.from(el.querySelectorAll('a[href*="/showtimes/"]'),a=>[a.href,a.innerText]))""")
        records=[]
        seen=set()
        for url,label in links:
            sid=re.search(r'/showtimes/(\d+)',url)
            match=re.search(r'(\d+:\d\d)\s*([ap]m)',label,re.I)
            if not sid or not match or sid[1] in seen: continue
            seen.add(sid[1])
            stamp=''.join(match.groups()).lower()
            t=datetime.strptime(stamp,'%I:%M%p')
            if not eligible(date,t.hour*60+t.minute) or (t.hour,t.minute)<=(now.hour,now.minute): continue
            page.goto('https://www.amctheatres.com/showtimes/'+sid[1]+'/seats',wait_until='domcontentloaded')
            data=read_map(page)
            body=page.locator('body').inner_text().upper()
            if 'AMC BURBANK 16' not in body or f"{date:%B} {date.day}, {date.year}".upper() not in body:
                raise ValueError("Wrong date or theater")
            title=page.get_by_role('heading',level=3).first.inner_text()
            fmt=next((f for f in ['Dolby Cinema','ScreenX','RealD 3D','XL at AMC','IMAX','PRIME','Laser at AMC'] if f.upper() in body),'Other')
            records.append(report(dict(movie=title,id=sid[1],time=stamp,format=fmt,at=datetime.now(timezone.utc).isoformat()),data))
        if not seen: raise ValueError('Schedule unavailable')
        return date.isoformat(),records

def save(date,records,mode):
    for r in records:
        r.setdefault('movie',MOVIE)
        r['count']=len(r['choices']['1'])
        r['choices']={k:v[:3] for k,v in r['choices'].items()}
    path=Path(__file__).parent/'dist'/'data.js'
    temp=path.with_suffix('.tmp')
    temp.write_text('window.feed='+json.dumps(dict(date=date,mode=mode,shows=records),separators=(',',':'))+';',encoding='utf8')
    temp.replace(path)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--channel',choices=['chrome','msedge'])
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--once',action='store_true')
    mode.add_argument('--hourly',action='store_true')
    args=parser.parse_args()
    if not args.once and not args.hourly:
        save('2027-01-01',list(replay()),'Snapshot')
    else:
        while True:
            started=time.monotonic()
            save(*collect(args.channel),'Last scan')
            if args.once: break
            time.sleep(max(1,3600-(time.monotonic()-started)))
