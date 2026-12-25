import base64,json,subprocess as sp,time,urllib.request,os
BASE='https://msc-bellissima-guide.alanlee0209.workers.dev/'
os.makedirs('shots',exist_ok=True)
def run(*a): return sp.run(a,capture_output=True,text=True).stdout
d=json.loads(run('xcrun','simctl','list','devices','available','-j'))['devices']
rt=sorted([k for k in d if '.iOS-' in k],key=lambda k:[int(x) for x in k.split('.iOS-')[1].split('-')])[-1]
dev=next(x for x in d[rt] if x['name'].startswith('iPhone'))
U=dev['udid']; R={'device':dev['name'],'ios':rt.split('.iOS-')[1].replace('-','.')}
run('xcrun','simctl','boot',U); run('xcrun','simctl','bootstatus',U,'-b'); time.sleep(60)
run('xcrun','simctl','openurl',U,BASE); time.sleep(45); run('xcrun','simctl','terminate',U,'com.apple.mobilesafari'); time.sleep(5)
sp.Popen(['safaridriver','-p','4444']); time.sleep(3)
def req(m,p,b=None):
    r=urllib.request.Request('http://localhost:4444'+p,None if b is None else json.dumps(b).encode(),{'Content-Type':'application/json'},method=m)
    try: return json.load(urllib.request.urlopen(r,timeout=180))['value']
    except urllib.error.HTTPError as e: raise RuntimeError(e.read().decode()[:300])
cap={'capabilities':{'alwaysMatch':{'browserName':'safari','platformName':'iOS','safari:useSimulator':True,'safari:deviceUDID':U}}}
for i in range(8):
    try: S='/session/'+req('POST','/session',cap)['sessionId']; break
    except Exception as e: err=str(e); print('session retry',i,err[:150],flush=True); time.sleep(30)
else: raise SystemExit(err)
js=lambda s:req('POST',S+'/execute/sync',{'script':s,'args':[]})
def el(css):
    e=req('POST',S+'/element',{'using':'css selector','value':css}); return list(e.values())[0]
def tap(css,w=1.5):
    q=json.dumps(css); e=el(css)
    js("const n=document.querySelector(%s);n.scrollIntoView({block:'center'});window.__t=[];window.__n=n"%q); time.sleep(.5)
    r=js("const r=window.__n.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]")
    req('POST',S+'/actions',{'actions':[{'type':'pointer','id':'t','parameters':{'pointerType':'touch'},'actions':[
      {'type':'pointerMove','duration':0,'x':int(r[0]),'y':int(r[1])},{'type':'pointerDown','button':0},{'type':'pause','duration':60},{'type':'pointerUp','button':0}]}]}); time.sleep(w)
    hit=js("if(!window.__t) return 'page-changed'; return __t.some(x=>x.on)?'ok':JSON.stringify({got:__t,rect:__n.getBoundingClientRect(),vh:[innerHeight,visualViewport.height,visualViewport.offsetTop]})")
    if hit not in ('ok','page-changed'):
        R.setdefault('missed',[]).append([css,hit]); print('MISSED',css,hit,flush=True); shot('miss_%d'%len(R['missed']))
        js("window.__n.click()"); time.sleep(w)
def typ(css,t):
    req('POST',S+'/element/%s/value'%el(css),{'text':t}); time.sleep(1)
def shot(n): run('xcrun','simctl','io',U,'screenshot','shots/%s.png'%n)
def step(name,fn):
    try: R[name]=fn()
    except Exception as e: R[name]='FAIL: '+str(e)[:200]; shot('fail_'+name)
    print(name,R[name],flush=True)

def home():
    req('POST',S+'/url',{'url':BASE}); time.sleep(8); js("localStorage.clear();window.__e=[];addEventListener('error',e=>__e.push(e.message))"); shot('01_home')
    js("for(const t of ['touchstart','click'])addEventListener(t,e=>{window.__t&&__t.push({t,el:e.target.tagName+'#'+e.target.id+' '+(e.target.textContent||'').slice(0,8),x:(e.touches?e.touches[0]:e).clientX|0,y:(e.touches?e.touches[0]:e).clientY|0,on:window.__n&&(__n===e.target||__n.contains(e.target))})},true)")
    for i in range(2):
        try: req('POST',S+'/element/%s/click'%el('header'),{})
        except Exception as ex: print('dismiss',ex)
        time.sleep(1.5)
    shot('01b_home')
    return js("return document.querySelector('#view').innerText.slice(0,60)")
def cabin():
    tap('#tabs a[href="#cabin"]'); tap('#no'); shot('02_keyboard'); typ('#no','11057'); v=js("return document.querySelector('#no').value"); tap('#go',2); shot('03_cabin')
    return [v,js("return document.querySelector('#res').innerText.slice(0,60)")]
def fav(): tap('#fv'); return js("return localStorage.getItem('bl_fav')")
def deck():
    tap('#tabs a[href="#deck"]',2); shot('04_deck2d'); tap('#zoom'); tap('#find'); typ('#find','9001'); return [js("return document.querySelector('#zoom').textContent"),js("return document.querySelector('#find').value")]
def three():
    tap('#mode [data-m="3d"]',3); png="return document.querySelector('#three').toDataURL().slice(-200)"; a=js(png)
    r=js("const c=document.querySelector('#three');c.scrollIntoView({block:'center'});const r=c.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]")
    x,y=int(r[0]),int(r[1])
    req('POST',S+'/actions',{'actions':[{'type':'pointer','id':'f','parameters':{'pointerType':'touch'},'actions':[
      {'type':'pointerMove','duration':0,'x':x-100,'y':y},{'type':'pointerDown','button':0},{'type':'pointerMove','duration':600,'x':x+100,'y':y+40},{'type':'pointerUp','button':0}]}]}); time.sleep(1.5)
    shot('05_deck3d'); return a!=js(png)
def lst(): tap('#mode [data-m="list"]'); tap('#vc [data-c="dine"]'); shot('06_list'); return js("return document.querySelectorAll('#ls .card').length")
def guide():
    tap('#tabs a[href="#home"]'); tap('.tiles a[href="#guide"]'); shot('07_guide'); tap('#view a[href="#port-naha"]'); shot('08_port')
    tap('#tabs a[href="#home"]'); tap('.tiles a[href="#guide"]'); tap('#view a[href="guide/prices.html"]',4); shot('09_prices'); t=js("return document.title"); req('POST',S+'/back',{}); time.sleep(3); return t
def calc():
    tap('#view a[href="#calc"]'); e=el('[data-k="nights"]'); req('POST',S+'/element/%s/clear'%e,{}); typ('[data-k="nights"]','5'); shot('10_calc')
    return js("return document.querySelector('#sum').innerText")
def check():
    tap('#tabs a[href="#home"]'); tap('#ck input'); return js("return localStorage.getItem('bl_done')")
def offline():
    return js("return navigator.serviceWorker.controller?'sw':'no-sw'")+' '+str(req('POST',S+'/execute/async',{'script':"const cb=arguments[0];caches.keys().then(async k=>cb(k.length?(await (await caches.open(k[0])).keys()).length:0))",'args':[]}))
def themes():
    tap('#tabs a[href="#home"]'); out=[]
    for n in ('night','white'):
        tap('#theme',2); out.append(js("return document.documentElement.dataset.theme+':'+localStorage.getItem('bl_theme')")); shot('13_theme_'+n)
    return out
def errors(): return js("return window.__e||[]")
def share():
    tap('#tabs a[href="#more"]'); shot('11_more'); has=js("return !!navigator.share"); tap('#sh',4); shot('12_share'); return has
for n,f in [('home',home),('cabin',cabin),('fav',fav),('deck',deck),('three',three),('list',lst),('guide',guide),('calc',calc),('check',check),('themes',themes),('cache',offline),('errors',errors),('share',share)]:
    step(n,f)
json.dump(R,open('result.json','w'),ensure_ascii=False,indent=1)
