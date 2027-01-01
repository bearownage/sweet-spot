"""Sweet Spot | Python 3.9+
python sweet_spot.py                         # replay Burbank snapshot
python sweet_spot.py --party 2 --json       # full report to stdout
python sweet_spot.py --depth .50            # prefer halfway back
Optional single live read, where permitted:
python -m pip install playwright
python -m playwright install chromium
python sweet_spot.py --live 149370320
No login, selection, polling or booking. A failed live read never falls back.
"""
import argparse
import json
import re
from datetime import datetime, timezone
from statistics import median, mean

# Jan 1, 2027, 11:31 PT. Left to right, descending seat numbers.
# x occupied, s open wheelchair/companion, . open standard.
def snapshot():
    grid = [273,306,339,372,404,437,470,503,536,569,601,634,667,
            700,733,765,798,831,864,897,929,962,995,1028,1061]
    rows = [
        ('A',363,grid[6:18],'............'),
        ('B',407,grid[:24],'.'*24),
        ('C',451,grid[:24],'...........xxx..........'),
        ('D',495,grid[1:23],'......sssxxxxxsxxx...s'),
        ('E',539,grid[:24],'.....xxxxxxxxxxxxx..xxxx'),
        ('F',583,grid[:24],'x...xxxxxxxxxxx.xxxx...x'),
        ('G',627,grid[:24],'..xxxxxxxxxxxxxxxxxxx...'),
        ('H',671,grid[:24],'xx..xxxxxxxxx.xxxxxxxxxx'),
        ('J',716,grid[1:24],'s.xxssssxxsssxxxx.xxxxx'),
        ('K',760,grid[1:],'xx.xx.xxxxxxx.xxxxxxxxxx'),
        ('L',804,grid[:3]+grid[4:],'...x.xx..xxxxxxxxxxx.xxx')]
    data = []
    for row,y,xs,states in rows:
        assert len(xs)==len(states)
        for i,state in enumerate(states):
            name = row+str(len(xs)-i)
            kind = 'AMC Signature Recliner'
            if name in 'D15 D14 D8 J18 J17 J12'.split():
                kind = 'Wheelchair Space'
            elif state=='s' or name in ('D13','D9','D7'):
                kind = 'Wheelchair Companion '+kind
            label = ('Occupied ' if state=='x' else '')+kind+' '+name
            data.append((label,xs[i],y,state=='x'))
    return '2027-01-01T19:31:12Z',data

def fetch(show):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page(viewport={'width':1300,'height':950})
        page.goto(f'https://www.amctheatres.com/showtimes/{show}/seats',
                  wait_until='domcontentloaded',timeout=45000)
        data = read_map(page)
        return datetime.now(timezone.utc).isoformat(),data

def read_map(page):
    boxes = page.get_by_role('checkbox')
    # The input itself may be zero-sized inside its visible seat icon.
    boxes.first.wait_for(state='attached',timeout=20000)
    return boxes.evaluate_all("""es => es.map(e => {
        const r=e.getBoundingClientRect();
        return [e.getAttribute('aria-label'),Math.round(r.x+r.width/2),
                Math.round(r.y+r.height/2),e.matches(':disabled,[aria-disabled=true],:checked')];
    })""")

def score(data,depth=.55):
    rows = {}
    seen = set()
    for label,x,y,blocked in data:
        match = re.search(r'([A-Z]+)([0-9]+)$',label or '')
        if not match or match[0] in seen:
            raise ValueError('Unexpected or duplicate seat label')
        name,row,num = match[0],match[1],int(match[2])
        seen.add(name)
        status = ('occupied' if 'Occupied' in label else 'blocked' if blocked
                  else 'accessible' if re.search('Wheelchair|Companion',label,re.I)
                  else 'open' if re.search('Recliner|Club Rocker',label) else 'unknown')
        rows.setdefault(row,[]).append(dict(id=name,num=num,x=x,y=y,status=status))
    if len(rows)<2:
        raise ValueError('Missing map or insufficient rows')
    for seats in rows.values():
        seats.sort(key=lambda s:s['x'])
    # Median row midpoint resists offsets in the back rows.
    center = median((r[0]['x']+r[-1]['x'])/2 for r in rows.values())
    half = median((r[-1]['x']-r[0]['x'])/2 for r in rows.values())
    ys = [s['y'] for r in rows.values() for s in r]
    if half<=0 or max(ys)==min(ys):
        raise ValueError('Map geometry unavailable')
    for r in rows.values():
        for s in r:
            dx = abs(s['x']-center)/half
            y = (s['y']-min(ys))/(max(ys)-min(ys))
            value = 100-50*dx-50*abs(y-depth)/.55
            if round(y,3)<.20: value -= 40
            if dx>.80: value -= 20
            s['score'] = round(max(0,value),2)
    return rows

def rank(rows,n):
    pitch = median(b['x']-a['x'] for r in rows.values() for a,b in zip(r,r[1:]))
    result = []
    for r in rows.values():
        for i in range(len(r)-n+1):
            group = r[i:i+n]
            if any(s['status']!='open' for s in group):
                continue
            if any(abs(a['num']-b['num'])!=1 or not 0<b['x']-a['x']<=1.5*pitch
                   for a,b in zip(group,group[1:])):
                continue
            points = [s['score'] for s in group]
            value = round(.75*mean(points)+.25*min(points),1)
            color = 'green' if value>=80 else 'yellow' if value>=50 else 'red'
            result.append(dict(seats=[s['id'] for s in sorted(group,key=lambda s:s['num'])],
                               score=value,color=color))
    return sorted(result,key=lambda g:-g['score'])

def main():
    parser = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--live',metavar='SHOWTIME_ID')
    parser.add_argument('--party',type=int,nargs='+',default=[1,2])
    parser.add_argument('--depth',type=float,default=.55)
    parser.add_argument('--json',action='store_true')
    args = parser.parse_args()
    if min(args.party)<1 or not 0<=args.depth<=1 or (args.live is not None and not args.live.isdigit()):
        parser.error('Provide positive party sizes, depth 0 to 1 and a numeric showtime ID.')
    try:
        stamp,data = fetch(args.live) if args.live else snapshot()
        rows = score(data,args.depth)
        groups = {n:rank(rows,n) for n in args.party}
    except Exception as exc:
        parser.exit(1,f'Availability unknown. {exc}\n')
    source = 'live' if args.live else 'snapshot'
    show = args.live or '149370320'
    if args.json:
        print(json.dumps(dict(source=source,showtime=show,captured=stamp,depth=args.depth,
                              rows=rows,groups=groups),indent=2))
        return
    if not args.live:
        print('Avengers: Doomsday | AMC Burbank 16 Dolby | Jan 1 2027 7:55 PM PT')
    print(source,show,stamp)
    for n,options in groups.items():
        print(f'Party of {n} | {len(options)} eligible choices')
        for opt in options[:5]:
            print(f"  {opt['color']:6} {opt['score']:5.1f}  {', '.join(opt['seats'])}")

if __name__=='__main__':
    main()
