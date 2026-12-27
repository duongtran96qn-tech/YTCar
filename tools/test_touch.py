from playwright.sync_api import sync_playwright
from pathlib import Path
js=Path("out/decoded/assets/player-bridge.js").read_text()
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome')
 for mode in ['instant','delay','cancel','back','submit','phone','outside','timeout','vtv','svg','tv360','plain']:
  page=browser.new_page(has_touch=True,is_mobile=True)
  errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.route('**/*',lambda r:r.fulfill(content_type='text/html',body="""<!doctype html><body>
  <button id="open" aria-label="Tìm kiếm"><span>icon</span></button>
  <button id="exit">Back</button>
  <input type="search" hidden id="q" placeholder="Tìm trên YouTube">
  <script>
  window.messages=[];window.YTCarBridge={postMessage:s=>{let m=JSON.parse(s);if(m.kind==='input')messages.push(m)}};
  window.field=document.getElementById('q');
  document.querySelector('#open').onclick=()=>setTimeout(()=>{field.hidden=false;if(!delay)field.focus()},delay);
  document.querySelector('#exit').onclick=()=>{field.blur();setTimeout(()=>field.focus(),30)};
  </script>"""))
  page.goto({'vtv':'https://vtvgo.vn/','tv360':'https://tv360.vn/','plain':'https://example.org/'}.get(mode,'https://m.youtube.com/'))
  page.evaluate('window.__YTCarCarMode='+str(mode!='phone').lower()+';window.delay='+str({'instant':0,'cancel':400,'timeout':2000}.get(mode,80)))
  page.add_script_tag(content=js)
  page.wait_for_timeout(50)
  page.evaluate('''() => {
   field.addEventListener("click",()=>window.tapped=true);
   document.addEventListener("click", e=>e.stopPropagation(),false);
  }''')
  if mode in ['svg','tv360','plain']:
   page.evaluate('''() => {
    const b=document.querySelector("#open");
    b.removeAttribute("aria-label");
    b.innerHTML='<svg width="30" height="30"><circle cx="12" cy="12" r="10"/></svg>';
   }''')
  if mode=='plain':
   page.evaluate("field.type='text';field.removeAttribute('placeholder')")
  if mode=='tv360':
   page.evaluate("field.type='text';field.placeholder='Tìm kiếm chương trình'")
  page.tap('#open svg' if mode in ['svg','tv360','plain'] else '#open')
  if mode=='cancel':page.tap('#exit')
  page.wait_for_timeout(2100 if mode=='timeout' else 500 if mode=='cancel' else 220)
  def msgs():return page.evaluate('messages')
  if mode in ['phone','cancel','timeout']:
   assert not msgs(),(mode,msgs())
  else:
   assert len(msgs())==1,(mode,msgs(),errors)
   if mode!="instant":assert page.evaluate("window.tapped"),mode
   page.evaluate("YTCarPlayer.setInput('Đà Nẵng',false)")
   assert page.input_value('#q')=='Đà Nẵng'
   if mode=='back':page.evaluate('YTCarPlayer.cancelSearch()')
   elif mode=='submit':page.evaluate("YTCarPlayer.setInput('Đà Nẵng',true)")
   else:page.tap('#exit')
   page.evaluate("field.blur();setTimeout(()=>field.focus(),430)")
   page.wait_for_timeout(550)
   assert sum(not x.get('dismissInput') for x in msgs())==1,msgs()
   page.tap('#q')
   assert sum(not x.get('dismissInput') for x in msgs())==2,msgs()
  assert not errors,errors
  print('PASS',mode,flush=True)
  page.close()
 browser.close()
