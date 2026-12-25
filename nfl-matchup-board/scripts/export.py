from calc import *
R=[];nz=lambda x,d=1:None if pd.isna(x) else round(float(x),d)
RW={'s':{x:raw(base,x) for x in 'od'},'l':{x:raw(base,x,5) for x in 'od'}}
W={'s':{x:agg(base,x) for x in 'od'},'l':{x:agg(base,x,5) for x in 'od'}}
C=[c for c,_ in CATS]
NM=dict(ARI='Cardinals',ATL='Falcons',BAL='Ravens',BUF='Bills',CAR='Panthers',CHI='Bears',CIN='Bengals',CLE='Browns',DAL='Cowboys',DEN='Broncos',DET='Lions',GB='Packers',HOU='Texans',IND='Colts',JAX='Jaguars',KC='Chiefs',LAC='Chargers',LAR='Rams',LV='Raiders',MIA='Dolphins',MIN='Vikings',NE='Patriots',NO='Saints',NYG='Giants',NYJ='Jets',PHI='Eagles',PIT='Steelers',SEA='Seahawks',SF='49ers',TB='Buccaneers',TEN='Titans',WAS='Commanders')
bt=pd.read_pickle('bt.pkl');bt=bt[bt.win==0]
h=lambda q:{'n':len(q),'p':round(q.over.mean()*100)}
R.append({'k':'meta','inj':True,'week':WK,'asof':'Games through '+pd.Timestamp(g[g.home_score.notna()].gameday.max()).strftime('%A, %B %d, %Y').replace(' 0',' '),'bt':{'soft':h(bt[bt.d>=25]),'mid':h(bt[(bt.d>8)&(bt.d<25)]),'tough':h(bt[bt.d<=8]),'edge':h(bt[(bt.o<=10)&(bt.d>=23)]),'trap':h(bt[(bt.o<=10)&(bt.d<=10)])}})
up=g[g.home_score.isna()&(g.week<=WK)].sort_values(['gameday','gametime']);qb={}
for r in up.itertuples():
    qb[r.home_team]=r.home_qb_name if r.week==WK or r.home_team not in qb else qb[r.home_team];qb[r.away_team]=r.away_qb_name if r.week==WK or r.away_team not in qb else qb[r.away_team]
    d=pd.Timestamp(r.gameday+' '+r.gametime)
    R.append({'k':'game','id':f'{r.away_team}-{r.home_team}','wk':int(r.week),'day':d.strftime('%a %b ')+str(d.day),'time':d.strftime('%I:%M %p').lstrip('0')+' ET','a':r.away_team,'h':r.home_team,'spread':r.spread_line,'total':r.total_line,'aml':r.away_moneyline,'hml':r.home_moneyline,'roof':'' if pd.isna(r.roof) else r.roof})
# teams that already played this week have no upcoming game: use their last starter
for r in g[g.home_score.notna()].sort_values('gameday',ascending=False).itertuples():
    qb.setdefault(r.home_team,r.home_qb_name);qb.setdefault(r.away_team,r.away_qb_name)
for T in sorted(NM):
    o={'k':'team','t':T,'n':NM[T]}
    for win in 'sl':
        for sd in 'od':
            v,per,td,ct,rk=W[win][sd];o[win+sd]={c:[nz(v.loc[T,c]),int(rk.loc[T,c]),nz(per.loc[T,c]),nz(td.loc[T,c],2),nz(ct.loc[T,c]),nz(RW[win][sd][0].loc[T,c]),int(RW[win][sd][4].loc[T,c])] for c in C}
            o[win+sd]['epa']=[nz(per.loc[T,'repa'],2),nz(per.loc[T,'pepa'],2)]
    gm=g[(g.home_score.notna())&((g.home_team==T)|(g.away_team==T))]
    a=[(x.home_score-x.away_score)*(1 if x.home_team==T else -1) for x in gm.itertuples()]
    o['rec']=f"{sum(i>0 for i in a)}-{sum(i<0 for i in a)}"+(f"-{sum(i==0 for i in a)}" if 0 in a else '')
    R.append(o)
st=ro.sort_values('week').drop_duplicates('gsis_id',keep='last').set_index('gsis_id')
ij=inj[inj.week==LAST].drop_duplicates('gsis_id',keep='last').set_index('gsis_id')
snk=set(zip(sn.gsis_id,sn.week))
# Injury status from the report for each team's next game (empty until that report is out)
status={}
for T in NM:
    n=up[(up.home_team==T)|(up.away_team==T)].week
    if len(n):
        for x in inj[(inj.week==n.min())&(inj.team==T)].itertuples():
            if x.report_status in('Out','Doubtful','Questionable'):status[x.gsis_id]=x.report_status
def pick(T,pos,use,n):
    wks=sorted(base[base.team==T].week)[-5:]
    q=w[(w.team==T)&(w.position==pos)&w.week.isin(wks)]
    u=q.groupby('player_id').agg(u=(use,'sum'),n=('week','nunique'),last=('week','max'),name=('player_display_name','first'))
    u['pg']=u.u/np.maximum(u.n,2)
    ok=[(i in st.index and st.status[i] in('ACT','INA') and st.team[i]==T) for i in u.index]
    return u[np.array(ok,bool)].sort_values('pg',ascending=False),wks
flags=[]
for T in sorted(NM):
    L=[]
    wks=sorted(base[base.team==T].week)
    q=w[(w.team==T)&(w.player_display_name==qb[T])]
    if len(q):L.append((q.player_id.iloc[0],qb[T],'QB'))
    else:flags.append((T,'no stats',qb[T]))
    starts=int(((q.attempts>=10)&q.week.isin(wks[-5:])).sum())
    for r in R:
        if r.get('k')=='team' and r['t']==T:r['qb']=qb[T];r['qbs']=starts
    for pos,use,n in(('RB','carries',2),('WR','targets',3),('TE','targets',1)):
        u,_=pick(T,pos,use,n)
        # ruled-out players stay listed, but the next healthy player moves up into their spot
        k=0
        for pid,x in u.iterrows():
            if k==n:break
            L.append((pid,x['name'],pos if pos=='TE' else pos+str(k+1)))
            if status.get(pid)!='Out':k+=1
    for pid,name,role in L:
        z=w[(w.player_id==pid)].sort_values('week')
        lg=[[int(x.week),x.opponent_team]+[int(0 if pd.isna(v) else v) for v in (x.passing_yards,x.passing_tds,x.completions,x.attempts,x.passing_interceptions,x.rushing_yards,x.carries,x.receptions,x.targets,x.receiving_yards,x.rushing_tds+x.receiving_tds)] for x in z.itertuples()]
        last=wks[-1];note=''
        if last not in set(z.week) and (pid,last) not in snk:
            s=ij.report_primary_injury.get(pid) if pid in ij.index and ij.report_status.get(pid) in('Out','Doubtful') else None
            note=f'Did not play Week {last}'+(f' ({str(s).lower()})' if isinstance(s,str) else '')
        R.append({'k':'player','id':pid,'n':name,'t':T,'r':role,'note':note,'st':status.get(pid,''),'log':lg})
open(os.path.join(ROOT,'site','data.json'),'w').write('[\n'+',\n'.join(json.dumps(x,separators=(',',':'),allow_nan=False) for x in R)+'\n]')
P=[x for x in R if x['k']=='player']
print(flags,len(P),R[0]);print([(r['t'],r['qb'],r['qbs']) for r in R if r['k']=='team' and r['qbs']<4])
for T in NM:print(T,[x['r']+':'+x['n']+('*' if x['note'] else '') for x in P if x['t']==T])
