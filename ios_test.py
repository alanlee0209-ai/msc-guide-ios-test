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
    try: return json.load(urllib.request.urlopen(r,timeout=150))['value']
    except urllib.error.HTTPError as e: raise RuntimeError(e.read().decode()[:300])
cap={'capabilities':{'alwaysMatch':{'browserName':'safari','platformName':'iOS','safari:useSimulator':True,'safari:deviceUDID':U}}}
for i in range(8):
    try: S='/session/'+req('POST','/session',cap)['sessionId']; break
    except Exception as e: err=str(e); print('session retry',i,err[:150],flush=True); time.sleep(30)
else: raise SystemExit(err)
js=lambda s:req('POST',S+'/execute/sync',{'script':s,'args':[]})
def el(css):
    e=req('POST',S+'/element',{'using':'css selector','value':css}); return list(e.values())[0]
# 這一版用程式點擊與填值：驗證 iOS Safari 上的畫面與功能，不代表手指觸控
def tap(css,w=2):
    js("const n=document.querySelector(%s);if(!n)throw new Error('missing');n.scrollIntoView({block:'center'});n.click()"%json.dumps(css)); time.sleep(w)
def typ(css,t,enter=False):
    js("const n=document.querySelector(%s);n.focus();n.value=%s;n.dispatchEvent(new Event('input',{bubbles:true}));%s"%(json.dumps(css),json.dumps(t),"n.onkeydown({key:'Enter'})" if enter else '')); time.sleep(1.5)
def shot(n): run('xcrun','simctl','io',U,'screenshot','shots/%s.png'%n)
def top(): js("window.scrollTo(0,0)"); time.sleep(.5)
def q(e): return js("return "+e)
def step(name,fn):
    try: R[name]=fn()
    except Exception as e: R[name]='FAIL: '+str(e)[:200]; shot('fail_'+name)
    print(name,R[name],flush=True)
    json.dump(R,open('result.json','w'),ensure_ascii=False,indent=1)
def home():
    req('POST',S+'/url',{'url':BASE}); time.sleep(10); js("localStorage.clear();location.reload()"); time.sleep(8)
    js("window.__e=[];addEventListener('error',e=>__e.push(e.message))"); shot('01_first_white')
    tap('.themes button[data-t="a"]'); top(); shot('02_home_night'); return q("document.documentElement.dataset.theme")
def cabin():
    typ('#hs','11057',True); time.sleep(1); top(); shot('03_cabin_night'); tap('#fv'); return [q("location.hash"),q("localStorage.getItem('bl_fav')"),q("document.querySelector('#res').innerText.slice(0,40)")]
def white():
    tap('#theme'); top(); shot('04_cabin_white'); return q("document.documentElement.dataset.theme")
def deck():
    tap('#tabs a[href="#deck"]'); shot('05_deck2d'); tap('#zoom'); z=q("document.querySelector('#zoom').textContent")
    typ('#find','9001',True); return [z,q("location.hash")]
def three():
    tap('#tabs a[href="#deck"]'); tap('#mode [data-m="3d"]',4); shot('06_deck3d'); return q("document.querySelector('#three').width>0")
def lst():
    tap('#tabs a[href="#deck"]'); tap('#mode [data-m="list"]'); tap('#vc [data-c="dine"]'); shot('07_list'); return q("document.querySelectorAll('#ls .card').length")
def guide():
    tap('#tabs a[href="#home"]'); top(); shot('08_home_white'); tap('.tiles a[href="#guide"]'); shot('09_guide'); tap('#view a[href="#port-naha"]'); shot('10_port')
    tap('#tabs a[href="#home"]'); tap('.tiles a[href="#guide"]'); tap('#view a[href="guide/prices.html"]',5); shot('11_prices'); t=q("document.title"); req('POST',S+'/back',{}); time.sleep(4); return t
def calc():
    tap('#tabs a[href="#home"]'); tap('.tiles a[href="#calc"]'); typ('[data-k="nights"]','5'); top(); shot('12_calc'); return q("document.querySelector('#sum').innerText")
def check():
    tap('#tabs a[href="#home"]'); tap('#ck input'); return q("localStorage.getItem('bl_done')")
def more():
    tap('#tabs a[href="#more"]'); top(); shot('13_more'); return q("!!navigator.share")
def cache():
    return q("navigator.serviceWorker.controller?'sw':'no-sw'")
def errors(): return q("window.__e||[]")
for n,f in [('home',home),('cabin',cabin),('white',white),('deck',deck),('three',three),('list',lst),('guide',guide),('calc',calc),('check',check),('more',more),('cache',cache),('errors',errors)]:
    step(n,f)
