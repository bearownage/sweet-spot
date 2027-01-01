"""Run python burbank.py for the Jan 1 replay, or python burbank.py --live for today's schedule."""
import argparse, json, re
from datetime import datetime,timezone
from pathlib import Path
from sweet_spot import score,rank,read_map

SCHEDULE='https://www.amctheatres.com/movie-theatres/los-angeles/amc-burbank-16/showtimes'
MOVIE='Avengers: Doomsday'

def report(meta,data):
    rows=score(data)
    choices={str(n):rank(rows,n) for n in [1,2]}
    if 'expected' in meta:
        assert len(choices['1'])==meta['expected']
    return dict(**meta,rows=rows,choices=choices)

def today(movie,channel):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=False,channel=channel)
        page=browser.new_page(viewport={'width':1300,'height':950},timezone_id='America/Los_Angeles')
        page.goto(SCHEDULE,wait_until='domcontentloaded')
        section=page.get_by_role('list',name=re.compile(re.escape('AMC Burbank 16, '+movie+' Showtimes by'),re.I))
        links=section.get_by_role('link')
        links.first.wait_for(state='attached',timeout=30000)
        info=links.evaluate_all('es=>es.map(e=>[e.href,e.innerText])')
        seen=set()
        for url,label in info:
            found=re.match(r'https://www\.amctheatres\.com/showtimes/(\d+)',url)
            if not found or found[1] in seen:
                continue
            sid=found[1]
            seen.add(sid)
            meta=dict(id=sid,time=label.splitlines()[0],movie=movie,format='Unknown')
            try:
                page.goto(f'https://www.amctheatres.com/showtimes/{sid}/seats',wait_until='domcontentloaded')
                data=read_map(page)
                body=page.locator('body').inner_text()
                if movie.lower() not in body.lower() or 'AMC BURBANK 16' not in body.upper():
                    raise ValueError('Screening identity unconfirmed')
                meta.update(at=datetime.now(timezone.utc).isoformat(),
                            format=next((x for x in ['Dolby Cinema','ScreenX','RealD 3D','XL at AMC','IMAX','Laser at AMC'] if x.upper() in body.upper()),'Other'))
                result=report(meta,data)
            except Exception as exc:
                yield dict(**meta,error=str(exc))
                break  # stop on failed map, no repeated requests
            yield result
        if not seen:
            raise ValueError('No screening links found')

def replay():
    for item in json.loads(Path(__file__).with_name('maps.json').read_text()):
        data=item.pop('data')
        yield report(item,data)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--movie',default=MOVIE)
    parser.add_argument('--channel',choices=['chrome','msedge'])
    parser.add_argument('--json',action='store_true')
    args=parser.parse_args()
    if args.movie!=MOVIE and not args.live:
        parser.error('--movie requires --live')
    results=[]
    for r in today(args.movie,args.channel) if args.live else replay():
        results.append(r)
        if not args.json:
            print(r['format'],r['time'],r.get('at',''),flush=True)
            if 'error' in r:
                print('Unknown, scan stopped.',r['error'])
            for n,groups in r.get('choices',{}).items():
                print(' ',n,groups[0] if groups else 'No eligible group')
    if args.json:
        print(json.dumps(results,indent=2))
