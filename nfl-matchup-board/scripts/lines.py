# Adds sportsbook lines (The Odds API, DraftKings) to site/data.json. Saved in site/lines.json between runs.
import json,os,re,datetime as dt,urllib.request as U
from zoneinfo import ZoneInfo
S=os.path.join(os.path.dirname(__file__),'..','site');P=lambda f:os.path.join(S,f)
D=json.load(open(P('data.json')))
C=json.load(open(P('lines.json'))) if os.path.exists(P('lines.json')) else {'props':{}}
key=os.environ.get('ODDS_KEY');now=dt.datetime.now(dt.timezone.utc);local=now.astimezone(ZoneInfo('America/New_York'))
stamp=local.strftime('%a %b %d, %I:%M %p ET')
G={x['id']:x for x in D if x['k']=='game'};nick={x['n']:x['t'] for x in D if x['k']=='team'}
ab=lambda full:nick.get(full.split()[-1])
norm=lambda s:re.sub(r'(jr|sr|iii|ii|iv)$','',re.sub('[^a-z]','',s.lower()))
def get(path,q):
    url=f'https://api.the-odds-api.com/v4/sports/americanfootball_nfl/{path}?apiKey={key}&bookmakers=draftkings&oddsFormat=american&markets={q}'
    with U.urlopen(url,timeout=30) as r:return json.load(r),float(r.headers.get('x-requests-remaining') or 0)
# evening run (9 pm) skips the pull to save free credits
if key and local.hour<20:
    try:
        with U.urlopen(f'https://api.the-odds-api.com/v4/sports/americanfootball_nfl/events?apiKey={key}',timeout=30) as r:  # free
            events,left=json.load(r),float(r.headers.get('x-requests-remaining') or 0)
        for e in events:
            i=f"{ab(e['away_team'])}-{ab(e['home_team'])}"
            start=dt.datetime.fromisoformat(e['commence_time'].replace('Z','+00:00'));hrs=(start-now).total_seconds()/3600
            if i not in G or not 0<hrs:continue
            if hrs<=23 and left>=3:
                ev,left=get(f"events/{e['id']}/odds",'player_pass_yds,player_rush_yds,player_reception_yds')
                pr={}
                for b in ev['bookmakers'][:1]:
                    for m in b['markets']:
                        for x in m['outcomes']:
                            v=pr.setdefault(norm(x['description']),{}).setdefault(m['key'],[x['point'],None,None])
                            v[1 if x['name']=='Over' else 2]=x['price']
                if pr:C['props'][i]={'at':stamp,'p':pr}
        print('lines ok, credits left',left)
    except Exception as err:print('lines skipped:',type(err).__name__,getattr(err,'code',''))
C={'props':{i:v for i,v in C['props'].items() if i in G}}
for x in D:
    if x['k']!='player':continue
    for i,v in C['props'].items():
        if x['t'] in i.split('-') and norm(x['n']) in v['p']:x['prop']=v['p'][norm(x['n'])];x['propat']=v['at']
json.dump(C,open(P('lines.json'),'w'),separators=(',',':'))
json.dump(D,open(P('data.json'),'w'),separators=(',',':'))
