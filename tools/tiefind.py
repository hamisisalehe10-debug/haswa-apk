import re,urllib.request as r
from urllib.parse import urlparse,urljoin
UA={'User-Agent':'Mozilla/5.0'}
def _get(url):
    return r.urlopen(r.Request(url,headers=UA),timeout=30)
def discover(hosts):
    for seed in hosts:
        try:
            q=_get(seed.rstrip('/')+'/portal/'); final=q.geturl(); html=q.read().decode('utf8','ignore')
        except Exception as e:
            print('  discover',seed,type(e).__name__,flush=True); continue
        u=urlparse(final); host=u.scheme+'://'+u.netloc
        texts=[html]
        for s in re.findall(r'(?:src|href)="([^"]+\.js)"',html)[:15]:
            try: texts.append(_get(urljoin(final,s)).read().decode('utf8','ignore'))
            except Exception: pass
        blob='\n'.join(texts)
        m=re.search(r'(https?://[\w.-]+)?((?:/[\w-]+)*/api/backend/v\d+)',blob)
        api=((m.group(1) or host)+m.group(2)) if m else host+'/portal/api/backend/v1'
        extra=[]
        for x in re.findall(r'["\'`](/api/[\w/-]*video[\w/-]*)["\'`]',blob):
            x=x.rstrip('/')+'/'
            if x not in extra: extra.append(x)
        return host,api,extra[:6]
    return None
def video_path(host,tok,vid,extra):
    for c in ['/api/video/']+extra+['/api/videos/']:
        try:
            q=r.Request(host+c+vid,headers=dict(UA,Authorization='Bearer '+tok,Range='bytes=0-0'))
            if r.urlopen(q,timeout=30).status in (200,206): return c
        except Exception: pass
    return None
