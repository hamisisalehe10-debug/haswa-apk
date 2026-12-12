import os,sys,json,time,shutil,subprocess,urllib.request as r,urllib.error
B='https://opschool.tie.go.tz/portal/api/backend/v1'; H='https://opschool.tie.go.tz'
REPO='hamisisalehe10-debug/haswa-apk'; TAG='videos-v1'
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
def gh(*a): return subprocess.run(['gh']+list(a),capture_output=True,text=True)
def assets():
    p=gh('release','view',TAG,'--repo',REPO,'--json','assets')
    try: return {a['name'] for a in json.loads(p.stdout)['assets']}
    except Exception: return set()
def dl(v,dst):
    for i in range(4):
        try:
            q=r.Request(H+'/api/video/'+v,headers=dict(UA,Authorization='Bearer '+tok))
            with r.urlopen(q,timeout=120) as s, open(dst,'wb') as f:
                n=int(s.headers.get('Content-Length',0)); shutil.copyfileobj(s,f,1<<20)
            if not n or os.path.getsize(dst)==n: return True
        except urllib.error.HTTPError as e:
            print('  http',e.code,flush=True)
            if e.code in (401,403): login()
        except Exception as e: print('  err',type(e).__name__,flush=True)
        time.sleep(8)
    return False
lim=int(sys.argv[1] or 0) if len(sys.argv)>1 else 0
Q=json.load(open('tools/queue.json'))
if not login(): sys.exit('LOGIN IMESHINDIKANA (nenosiri si sahihi au TIE inazuia GitHub)')
print('LOGIN OK',flush=True)
gh('release','create',TAG,'--repo',REPO,'--title','Videos','--notes','HaSwa videos (auto)')
have=assets(); done=0
for e in Q:
    if lim and done>=lim: break
    v=e['vid']; name=v+'.mp4'
    if name in have: continue
    src='/tmp/'+v+'.src'; out='/tmp/'+name; t0=time.time()
    print('==',e['key'],e['topic'],flush=True)
    try:
        if not dl(v,src): print('  download imeshindikana',flush=True); continue
        smb=os.path.getsize(src)/1e6
        p=subprocess.run(['ffmpeg','-nostdin','-y','-loglevel','error','-i',src,'-vf','scale=-2:360','-c:v','libx264','-preset','veryfast','-crf','29','-c:a','aac','-b:a','48k','-ac','1','-movflags','+faststart',out])
        if p.returncode!=0: print('  ffmpeg imeshindikana',flush=True); continue
        u=gh('release','upload',TAG,out,'--repo',REPO,'--clobber')
        if u.returncode!=0: print('  upload imeshindikana',u.stderr[:150],flush=True); continue
        have.add(name); done+=1
        print('  sawa %.0f MB -> %.0f MB (dak %.1f)'%(smb,os.path.getsize(out)/1e6,(time.time()-t0)/60),flush=True)
    finally:
        for f in (src,out):
            try: os.remove(f)
            except OSError: pass
M={e['key']:'https://github.com/%s/releases/download/%s/%s.mp4'%(REPO,TAG,e['vid']) for e in Q if e['vid']+'.mp4' in have}
json.dump(M,open('/tmp/videos.json','w'))
gh('release','upload',TAG,'/tmp/videos.json','--repo',REPO,'--clobber')
keep={e['vid']+'.mp4' for e in Q}|{'videos.json'}
for a in sorted(have-keep):
    if a.endswith('.mp4'): gh('release','delete-asset',TAG,a,'--repo',REPO,'-y'); print('futwa',a,flush=True)
print('MWISHO: video',len(M),'kati ya',len(Q),flush=True)
