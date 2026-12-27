import csv,io,subprocess,concurrent.futures as c,urllib.request
rd=lambda ref:{r['id']:r for r in csv.DictReader(io.StringIO(subprocess.check_output(['git','show',ref+':feed/supplementary.csv'],text=True)))}
new,old=rd('origin/main'),rd('f32b667^'); V=['video[0].url','video[1].url']
import time
def h(u):
    x=''
    for n in range(12):
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,method='HEAD',headers={'User-Agent':'Mozilla/5.0'}),timeout=30); time.sleep(.1); return r.status,int(r.headers.get('Content-Length') or 0),r.headers.get('Content-Type')
        except Exception as e:
            x=str(getattr(e,'code',e))
            if x=='404': return x,0,''
            time.sleep(5+5*n)
    return x,0,''
N=[r[k] for r in new.values() for k in V]; O=[(i,old[i][k]) for i in new for k in V if i in old and old[i][k]!=new[i][k]]
for i in '46640 49689 88872 9288 33799 89102 46008 83098'.split():
    for k,n in zip(V,('feed','story')):
        subprocess.run(['curl','-sf','--retry','8','--retry-delay','10','--retry-all-errors','-o',f'{i}-{n}.mp4',new[i][k]])
        for t in ('0','2.5','5.5'): subprocess.run(['ffmpeg','-v','error','-y','-ss',t,'-i',f'{i}-{n}.mp4','-frames:v','1','-vf','scale=-2:640',f'f-{i}-{n}-{t}.jpg'])
with c.ThreadPoolExecutor(3) as p: a=list(p.map(h,N)); b=list(p.map(h,[u for _,u in O]))
bad=[(u,x) for u,x in zip(N,a) if x[0]!=200 or x[1]<50000 or x[2]!='video/mp4']
print('RESULT live',len(N),'bad',len(bad),bad[:10])
import collections; print('RESULT live codes',collections.Counter(str(x[0]) for x in a)); print('RESULT old codes',len(O),collections.Counter(str(x[0]) for x in b)); print('RESULT old gone',sorted({i for (i,_),x in zip(O,b) if x[0]=='404'}))
