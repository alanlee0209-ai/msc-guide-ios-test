import base64,json,subprocess as sp,time,urllib.request,os
BASE='https://msc-bellissima-guide.pages.dev/'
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
    js("window.__e=[];addEventListener('error',e=>__e.push(e.message))"); shot('01_home_first'); return q("[document.documentElement.dataset.theme,!!document.querySelector('#lift')]")
def keypad():
    tap('a.keycard'); shot('02_keypad')
    for k in '11057': tap('.pad [data-n="%s"]'%k,0.5)
    time.sleep(2); top(); shot('03_home_room'); return q("[location.hash,localStorage.getItem('bl_room')]")
def layout():
    return q("(()=>{const R=e=>e.getBoundingClientRect(),hit=(a,b)=>a.left<b.right-.5&&b.left<a.right-.5&&a.top<b.bottom-.5&&b.top<a.bottom-.5,bad=[];"
             "for(const g of document.querySelectorAll('.gem')){const s=R(g.querySelector('svg')),r=document.createRange();for(const n of g.childNodes)if(n.nodeName!=='svg'){r.selectNodeContents(n);if(hit(s,r.getBoundingClientRect()))bad.push(n.textContent)}}"
             "const L=R(document.querySelector('#lift'));for(const e of document.querySelectorAll('main a,main button,main input,main p'))if(hit(L,R(e)))bad.push('lift:'+e.textContent);"
             "return [innerWidth,innerHeight,bad]})()")
def eat():
    tap('a[href="#want-eat"]'); shot('04_eat'); n=q("document.querySelectorAll('.spot').length"); tap('.spot',3); shot('05_route'); return [n,q("[...document.querySelectorAll('.step b')].map(e=>e.textContent)")]
def layout_route():
    return q("(()=>{const R=e=>e.getBoundingClientRect(),hit=(a,b)=>a.left<b.right-.5&&b.left<a.right-.5&&a.top<b.bottom-.5&&b.top<a.bottom-.5,bad=[];"
             "for(const f of ['#lift','#back2'])for(const e of document.querySelectorAll('main a,main button,main p,main .step'))if(hit(R(document.querySelector(f)),R(e)))bad.push(f+':'+e.textContent.slice(0,12));"
             "return [location.hash,bad]})()")
def back():
    tap('#back2'); tap('a[href="#go-room"]',3); shot('06_route_room'); return q("document.querySelector('h1.ask').textContent")
def cabin():
    tap('#back2'); tap('a.keycard'); top(); shot('07_cabin'); tap('#fv'); return q("localStorage.getItem('bl_fav')")
def lift():
    tap('#lift'); shot('08_lift'); tap('#panel [data-f="15"]'); n=q("document.querySelectorAll('#panel .spot').length"); tap('#panel a[href="#deck-15"]'); top(); shot('09_deck2d'); return [n,q("location.hash")]
def find():
    tap('#zoom'); z=q("document.querySelector('#zoom').textContent"); typ('#find','9001',True); return [z,q("location.hash")]
def three():
    req('POST',S+'/url',{'url':BASE+'#deck-3d'}); time.sleep(5); shot('10_deck3d')
    out=[q("document.querySelector('#three').width>0"), q("document.querySelectorAll('.hot button').length")]
    for n,code in [('10b_myroom',"[...document.querySelectorAll('.spots button')].find(b=>b.textContent==='我的房間').click()"),('10c_cut11',"document.querySelector('#dk [data-d=\\\"11\\\"]').click()"),('10d_cut6',"document.querySelector('#dk [data-d=\\\"6\\\"]').click()")]:
        js(code+";document.querySelector('.sea3d').scrollIntoView()"); time.sleep(5); shot(n)
    out.append(q("[!document.querySelector('[data-cam=whole]').classList.contains('on'), document.querySelector('#info h3').textContent]"))
    js("document.querySelector('[data-cam=whole]').click(); window.scrollTo(0,0)"); time.sleep(1); return out
def lst():
    tap('#mode [data-m="list"]'); tap('#vc [data-c="dine"]'); shot('11_list'); return q("document.querySelectorAll('#ls .card').length")
def white():
    tap('#back2'); tap('#theme'); top(); shot('12_home_white'); return q("document.documentElement.dataset.theme")
def trip():
    tap('a[href="#trip"]'); top(); shot('13_trip'); tap('#ck input'); return q("localStorage.getItem('bl_done')")
def calc():
    tap('#back2'); tap('.pills a[href="#calc"]'); typ('[data-k="nights"]','5'); top(); shot('14_calc'); return q("document.querySelector('#sum').innerText")
def port():
    tap('#back2'); tap('.pills a[href="#guide"]'); tap('#view a[href="#port-naha"]'); shot('15_port'); return q("document.querySelector('#view h2').textContent")
def doc():
    tap('#back2'); tap('.pills a[href="#pack"]'); tap('#pk input'); shot('16_pack'); n=q("document.querySelector('.bags small').textContent"); tap('.bags [data-k="\u4e0d\u80fd\u5e36"]'); shot('16b_noboard')
    tap('#back2'); tap('.pills a[href="#media"]',5); shot('16c_media'); v=q("[document.querySelectorAll('.vid').length, document.querySelectorAll('.vid img').length]")
    tap('#back2'); tap('.pills a[href="#guide"]'); tap('#view a[href="#port-naha"]'); tap('#prev'); a=q("location.hash"); tap('#prev'); b=q("location.hash"); tap('#back2'); tap('.pills a[href="#guide"]'); tap('#view a[href="#lost"]'); shot('18_lost'); l=q("document.querySelector('.turn')?.innerText"); tap('[data-f="stern"]'); shot('18b_lost_stern'); l2=q("document.querySelector('.turn')?.innerText"); tap('#back2'); return [n,v,a,b,l,l2]
def today():
    js("window.__now=window.__now||Date.now;Date.now=()=>new Date('2027-01-02T10:00:00+08:00').getTime();localStorage.setItem('bl_sail','0')"); tap('.pills a[href="#more"]'); tap('#back2'); top(); shot('19_today'); t=q("document.querySelector('.today').innerText")
    tap('.today a[href="#taxi-miyako"]'); shot('19b_taxi'); tap('.drv'); shot('19c_card'); c=q("document.querySelector('.big-card').innerText"); tap('#say'); tap('#shut'); h=q("document.querySelector('.big-card').hidden")
    js("Date.now=window.__now; localStorage.removeItem('bl_sail')"); tap('#back2'); return [t,c,h]
def more():
    tap('.pills a[href="#more"]'); top(); shot('17_more'); return q("!!navigator.share")
def cache():
    return q("navigator.serviceWorker.controller?'sw':'no-sw'")
def errors(): return q("window.__e||[]")
for n,f in [('home',home),('keypad',keypad),('layout',layout),('eat',eat),('layout_route',layout_route),('back',back),('cabin',cabin),('lift',lift),('find',find),('three',three),('list',lst),('white',white),('trip',trip),('calc',calc),('port',port),('doc',doc),('today',today),('more',more),('cache',cache),('errors',errors)]:
    step(n,f)

# rerun: previous job was not picked up by a runner

# rerun on the final build

# retest: refined ship

# rerun: no runner

# rerun: no runner for the new address test

# 任何一步失敗就讓整次執行失敗，避免被當成通過
if not R.get("home",[None])[0] or any(str(v).startswith("FAIL") for v in R.values()): raise SystemExit(1)

# rerun: today-mode run found no runner
