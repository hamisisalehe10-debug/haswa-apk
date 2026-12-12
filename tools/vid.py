import os,sys,json,time,shutil,subprocess,urllib.request as r,urllib.error
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import tiefind
VP='/api/video/'
EXTRA=[]
H=os.environ.get('TIE_HOST') or 'https://opschool.tie.go.tz'
B=os.environ.get('TIE_API') or H+'/portal/api/backend/v1'
REPO='hamisisalehe10-debug/haswa-apk'; TAG='videos-v1'
BASE='https://github.com/%s/releases/download/%s/'%(REPO,TAG)
HDH=720; BUDGET=17400; T0=time.time()
UA={'User-Agent':'Mozilla/5.0'}
tok=None
def post(url,data):
    q=r.Request(url,data=json.dumps(data).encode(),headers=dict(UA,**{'Content-Type':'application/json','Accept':'application/json'}))
    return json.loads(r.urlopen(q,timeout=30).read().decode())
def login():
    global tok
    u=os.environ['TIE_USER']; p=os.environ['TIE_PASS']
    for k in ('email','username'):
        try:
            tok=post(B+'/auth/login',{k:u,'password':p}).get('accessToken')
            if tok: return True
        except urllib.error.HTTPError as e: print('login',k,e.code,flush=True)
        except Exception as e: print('login',k,type(e).__name__,flush=True)
    return False
def gh(*a):
    try: return subprocess.run(['gh']+list(a),capture_output=True,text=True,timeout=600)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(a,1,'','timeout')
def assets():
    p=gh('release','view',TAG,'--repo',REPO,'--json','assets')
    try: return {a['name'] for a in json.loads(p.stdout)['assets']}
    except Exception: return set()
def dl(v,dst,ext=None):
    for i in range(3):
        t1=time.time()
        try:
            q=r.Request(ext,headers=UA) if ext else r.Request(H+VP+v,headers=dict(UA,Authorization='Bearer '+tok))
            with r.urlopen(q,timeout=60) as s_, open(dst,'wb') as f:
                n=int(s_.headers.get('Content-Length',0))
                while True:
                    b=s_.read(1<<20)
                    if not b: break
                    f.write(b)
                    if time.time()-t1>900: raise TimeoutError('polepole')
            if not n or os.path.getsize(dst)==n: return True
        except urllib.error.HTTPError as e:
            print('  http',e.code,flush=True)
            if e.code in (401,403): login()
        except Exception as e: print('  err',type(e).__name__,flush=True)
        time.sleep(8)
    return False
def height(p):
    o=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=height','-of','csv=p=0',p],capture_output=True,text=True).stdout.strip()
    try: return int(o.split(',')[0])
    except Exception: return 0
def enc(src,out,h,crf,ab,ac):
    try:
        p=subprocess.run(['ffmpeg','-nostdin','-y','-loglevel','error','-i',src,'-vf','scale=-2:%d'%h,'-c:v','libx264','-preset','veryfast','-crf',str(crf),'-c:a','aac','-b:a',ab,'-ac',str(ac),'-movflags','+faststart',out],timeout=1500)
    except subprocess.TimeoutExpired:
        print('  ffmpeg ilichukua muda mrefu',flush=True); return False
    return p.returncode==0 and os.path.exists(out)
def up(path):
    u=gh('release','upload',TAG,path,'--repo',REPO,'--clobber')
    if u.returncode!=0: print('  upload imeshindikana',u.stderr[:150],flush=True)
    return u.returncode==0
def mb(p): return os.path.getsize(p)/1e6 if os.path.exists(p) else 0
lim=int(sys.argv[1] or 0) if len(sys.argv)>1 else 0
Q=json.load(open('tools/queue.json'))
if not os.environ.get('TIE_PASS'):
    print('TIE_PASS haipo, nimeruka',flush=True); sys.exit(0)
ok=login()
if not ok:
    print('  TIE haijibu, natafuta anwani mpya...',flush=True)
    f=tiefind.discover(list(dict.fromkeys([H,'https://opschool.tie.go.tz'])))
    if f:
        H,B,EXTRA=f
        print('  anwani:',H,B,flush=True)
        ok=login()
if not ok: sys.exit('LOGIN IMESHINDIKANA (nenosiri si sahihi, au TIE imebadilika zaidi ya nilivyoweza kugundua)')
print('LOGIN OK',flush=True)
if Q:
    pth=tiefind.video_path(H,tok,Q[0]['vid'],EXTRA)
    if pth: VP=pth
    else: print('  onyo: njia ya video haikupatikana',flush=True)
gh('release','create',TAG,'--repo',REPO,'--title','Videos','--notes','HaSwa videos (auto)')
have=assets(); done=0; left=False
open('/tmp/left','w').write('1')
def pub():
    M={}
    for e in Q:
        v=e['vid']
        if v+'.mp4' in have:
            d={'url':BASE+v+'.mp4'}
            if v+'_hd.mp4' in have: d['hd']=BASE+v+'_hd.mp4'
            M[e['key']]=d
    json.dump(M,open('/tmp/videos.json','w'))
    gh('release','upload',TAG,'/tmp/videos.json','--repo',REPO,'--clobber')
    return M
for e in Q:
    if lim and done>=lim: break
    v=e['vid']; n1=v+'.mp4'; n2=v+'_hd.mp4'; n0=v+'.nohd'
    if n1 in have and (n2 in have or n0 in have): continue
    if time.time()-T0>BUDGET: left=True; print('wakati umeisha, nitaendelea tena',flush=True); break
    src='/tmp/'+v+'.src'; o1='/tmp/'+n1; o2='/tmp/'+n2; mk='/tmp/'+n0
    print('==',e['key'],e['topic'],flush=True)
    try:
        if not dl(v,src,e.get('src')): print('  download imeshindikana',flush=True); continue
        sh=height(src)
        if n1 not in have:
            if enc(src,o1,360,29,'48k',1) and up(o1): have.add(n1)
            else: print('  360p imeshindikana',flush=True); continue
        if n2 not in have and n0 not in have:
            if sh>400:
                if enc(src,o2,min(HDH,sh),25,'96k',2) and up(o2): have.add(n2)
                else: print('  HD imeshindikana',flush=True)
            else:
                open(mk,'w').write('x')
                if up(mk): have.add(n0)
        done+=1
        pub()
        print('  sawa: chanzo %dp %.0f MB -> 360p %.1f MB, HD %.1f MB'%(sh,mb(src),mb(o1),mb(o2)),flush=True)
    finally:
        for f in (src,o1,o2,mk):
            try: os.remove(f)
            except OSError: pass
M=pub()
keep={'videos.json'}
for e in Q: keep|={e['vid']+'.mp4',e['vid']+'_hd.mp4',e['vid']+'.nohd'}
for a in sorted(have-keep):
    if a.endswith(('.mp4','.nohd')): gh('release','delete-asset',TAG,a,'--repo',REPO,'-y'); print('futwa',a,flush=True)
if not left:
    try: os.remove('/tmp/left')
    except OSError: pass
print('MWISHO: video',len(M),'kati ya',len(Q),flush=True)
