import pandas as pd,numpy as np,json,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(ROOT,'data'))
S=2026
fix=lambda t:'LAR' if t=='LA' else t
g=pd.read_csv('games.csv',low_memory=False);g=g[(g.season==S)&(g.game_type=='REG')].copy()
# Board week: first week with fewer than half its games finished
open_wk=[k for k,v in g.groupby('week') if v.home_score.notna().mean()<.5]
if not open_wk:raise SystemExit(0)  # regular season over: keep the last board
WK=int(min(open_wk));LAST=WK-1
w=pd.read_csv('stats_player_week_2026.csv',low_memory=False)
w=w[w.season_type=='REG'].copy()
t=pd.read_csv('stats_team_week_2026.csv',low_memory=False);t=t[t.season_type=='REG'].copy()
ro=pd.read_csv('roster_2026.csv',low_memory=False)
sn=pd.read_csv('snap_counts_2026.csv')
p=pd.read_parquet('play_by_play_2026.parquet');p=p[p.season_type=='REG'].copy()
inj=pd.read_csv('injuries_2026.csv')
for d,cs in ((g,['home_team','away_team']),(w,['team','opponent_team']),(t,['team','opponent_team']),(ro,['team']),(sn,['team','opponent']),(p,['posteam','defteam']),(inj,['team'])):
    for c in cs:d[c]=d[c].map(lambda x:fix(x) if isinstance(x,str) else x)
w['position']=w.position.replace({'FB':'RB','HB':'RB'})
sn=sn[sn.offense_snaps>0].merge(ro[['pfr_id','gsis_id']].dropna().drop_duplicates('pfr_id'),left_on='pfr_player_id',right_on='pfr_id',how='left')
print('unmatched skill snaps',sn[sn.position.isin(['WR','TE','RB'])].gsis_id.isna().mean())
# WR roles: active WRs ordered by targets per game for that team to date (full season)
wr=w[w.position=='WR'];tot=wr.groupby(['team','player_id']).agg(tg=('targets','sum'),n=('week','nunique'));tot['tpg']=tot.tg/np.maximum(tot.n,3)
wr=wr.merge(tot[['tpg']],left_on=['team','player_id'],right_index=True)
wr=wr.sort_values(['team','week','tpg'],ascending=[1,1,0]);wr['o']=wr.groupby(['team','week']).cumcount()+1
w['role']=w.position.where(w.position.isin(['QB','RB','TE']))
w.loc[wr.index if wr.index.isin(w.index).all() else [],'role']=None
key=dict(zip(zip(wr.player_id,wr.week),wr.o))
w['role']=[('WR1' if key[(a,b)]==1 else 'WR2' if key[(a,b)]==2 else 'WR3') if (a,b) in key else r for a,b,r in zip(w.player_id,w.week,w.role)]
base=t[['team','week','opponent_team']].copy()
def add(name,df,col):
    s=df.groupby(['team','week'])[col].sum();base[name]=[s.get((a,b),0) for a,b in zip(base.team,base.week)]
base['run']=t.rushing_yards.values;base['car']=t.carries.values
base['pass']=(t.passing_yards-t.sack_yards_lost.abs()).values;base['att']=t.attempts.values;base['sk']=t.sacks_suffered.values
base['db']=base.att+base.sk
base['repa']=t.rushing_epa.values;base['pepa']=t.passing_epa.values
for r in ['WR1','WR2','WR3','TE','RB']:
    q=w[w.role==r]
    for a,c in (('','receiving_yards'),('_t','targets'),('_c','receptions'),('_d','receiving_tds')):add(('RBrec' if r=='RB' else r)+a,q,c)
add('RBrun',w[w.role=='RB'],'rushing_yards');add('RBrun_t',w[w.role=='RB'],'carries');add('RBrun_d',w[w.role=='RB'],'rushing_tds')
add('QBrun',w[w.role=='QB'],'rushing_yards');add('QBrun_t',w[w.role=='QB'],'carries');add('QBrun_d',w[w.role=='QB'],'rushing_tds')
add('ptd',w,'passing_tds')
p2=p.rename(columns={'posteam':'team'});dp=p2[(p2.pass_attempt==1)&(p2.sack!=1)&(p2.air_yards>=20)&(p2.two_point_attempt!=1)]
add('deep',dp,'passing_yards');add('deep_t',dp.assign(x=1),'x')
rz=p2[p2.drive.notna()&p2.team.notna()&(p2.yardline_100<=20)&p2.play_type.isin(['run','pass','field_goal','qb_kneel','no_play'])&(p2.two_point_attempt!=1)]
rz=rz.groupby(['team','week','drive']).fixed_drive_result.first().reset_index();rz['td']=(rz.fixed_drive_result=='Touchdown')*1;rz['n']=1
add('rztd',rz,'td');add('rzn',rz,'n')
sc={}
for r in g[g.home_score.notna()].itertuples():sc[(r.home_team,r.week)]=r.home_score;sc[(r.away_team,r.week)]=r.away_score
base['pts']=[sc.get((a,b),np.nan) for a,b in zip(base.team,base.week)];assert base.pts.notna().all()
base=base.sort_values('week').reset_index(drop=True)
CATS=[('run','car'),('pass','db'),('RBrun','RBrun_t'),('WR1','WR1_t'),('WR2','WR2_t'),('WR3','WR3_t'),('TE','TE_t'),('RBrec','RBrec_t'),('QBrun','QBrun_t'),('deep','deep_t'),('sack','db'),('rz','rzn'),('pts',None)]
def raw(b,side,n=None):
    k='team' if side=='o' else 'opponent_team'
    if n:b=b.groupby(k).tail(n)
    x=b.groupby(k);m=x.mean(numeric_only=True);s=x.sum(numeric_only=True);o=pd.DataFrame(index=m.index);per=pd.DataFrame(index=m.index);td=pd.DataFrame(index=m.index);ct=pd.DataFrame(index=m.index)
    for c,v in CATS:
        o[c]=s.sk/s.db*100 if c=='sack' else s.rztd/s.rzn*100 if c=='rz' else m[c]
        per[c]=(s[c]/s[v]) if v and c not in('sack','rz') else np.nan
        td[c]=m[c+'_d'] if c+'_d' in m else np.nan
        ct[c]=m[v] if v and c not in('sack','rz') else np.nan
    per['repa']=s.repa/s.car;per['pepa']=s.pepa/s.db
    rk=o.rank(ascending=(side=='d'),method='min').astype(int)
    # offence sacks taken: fewer is better; defence sacks: more is better
    rk['sack']=o['sack'].rank(ascending=(side=='o'),method='min').astype(int)
    return o,per,td,ct,rk
def gm(b,c):
    if c=='sack':return b.sk/b.db*100,b.db
    if c=='rz':return b.rztd/b.rzn.replace(0,np.nan)*100,b.rzn
    return b[c].astype(float),pd.Series(1.0,index=b.index)
def agg(b,side,n=None,lam=4):
    '''Opponent-adjusted: each game is compared with what that opponent usually gives up / produces.
    Opponent strengths come from a ridge fit y = mean + offence + defence on all games in b.'''
    o,per,td,ct,rk=raw(b,side,n);o=o.copy();rk=rk.copy()
    T=sorted(set(b.team));ix={t:i for i,t in enumerate(T)};N=len(T)
    me,op=('team','opponent_team') if side=='o' else ('opponent_team','team')
    for c,_ in CATS:
        y,wt=gm(b,c);k=(wt>0)&y.notna();q=b[k];y=y[k];wt=wt[k];mu=np.average(y,weights=wt)
        X=np.zeros((len(q),2*N));r=np.arange(len(q));X[r,q.team.map(ix)]=1;X[r,N+q.opponent_team.map(ix)]=1
        V=(wt/wt.mean()).values;e=np.linalg.solve(X.T@(X*V[:,None])+lam*np.eye(2*N),X.T@(V*(y-mu).values))
        opp=q[op].map(ix).values+(N if side=='o' else 0)
        z=pd.DataFrame({'t':q[me].values,'w':wt.values,'v':(y.values-e[opp])*wt.values})
        if n:z=z.groupby('t').tail(n)
        h=z.groupby('t')[['w','v']].sum();o[c]=h.v/h.w
        rk[c]=o[c].rank(ascending=((side=='d') if c!='sack' else (side=='o')),method='min').astype(int)
    return o,per,td,ct,rk
if __name__=='__main__':
    # sanity
    o,per,td,ct,rk=agg(base,'d');print(pd.concat([o[['run','pass','WR1','TE','RBrec','sack','rz','pts']].round(1),rk[['run','pass','WR1','TE']].add_suffix('#')],axis=1).to_string())
    print(base.groupby('team').size().value_counts())
    # role usage rows per player-game
    M={'RB':[('RBrun','rushing_yards'),('RBrec','receiving_yards')],'TE':[('TE','receiving_yards')],'WR1':[('WR1','receiving_yards')],'WR2':[('WR2','receiving_yards')],'QB':[('pass','passing_yards')]}
    out=[]
    for n in (None,5):
      for wk in range(7,WK):
        b=base[base.week<wk];hw=w[w.week<wk];do=agg(b,'d',n)[4];oo=agg(b,'o',n)[4]
        for tm,opp in base[base.week==wk][['team','opponent_team']].values:
            act=set(w[(w.week==wk)&(w.team==tm)].player_id);h=hw[(hw.team==tm)&hw.player_id.isin(act)]
            for pos,use in (('QB','attempts'),('RB','carries'),('TE','targets'),('WR','targets')):
                q=h[h.position==pos];lw=sorted(b[b.team==tm].week)[-5:]
                u=q[q.week.isin(lw)].groupby('player_id')[use].sum().sort_values(ascending=False)
                for i,pid in enumerate(u.index[:2 if pos=='WR' else 1]):
                    for cat,st in M[pos+str(i+1) if pos=='WR' else pos]:
                        z=q[q.player_id==pid]
                        if len(z)<4:continue
                        a=w[(w.week==wk)&(w.player_id==pid)][st].iloc[0]
                        out.append((n or 0,wk,cat,oo.loc[tm,cat],do.loc[opp,cat],z[st].median(),z[st].mean(),a))
    B=pd.DataFrame(out,columns='win wk cat o d med mean act'.split());B['over']=(B.act>B['med'])*1.0;B['diff']=B.act-B['mean']
    B['db']=pd.cut(B.d,[0,8,24,32],labels=['tough','mid','soft'])
    print(B.groupby(['win','db'],observed=True)[['over','diff']].agg(['mean','count']))
    e=B[(B.o<=10)&(B.d>=23)];print('EDGE',e.groupby('win')[['over','diff']].agg(['mean','count']));print(e.groupby(['win','cat'])[['over','diff']].agg(['mean','count']))
    f=B[(B.o<=10)&(B.d<=10)];print('goodO toughD',f.groupby('win')[['over','diff']].agg(['mean','count']))
    x=B[B.d>=25];print(x.groupby(['win','cat'])[['over','diff']].agg(['mean','count']))
    B.to_pickle('bt.pkl')
    print((raw(base,'d')[4]-agg(base,'d')[4])[['run','pass','WR1','TE']].abs().describe());print(agg(base,'o')[0].describe().round(1).to_string());print(raw(base,'o')[0].describe().round(1).to_string())
