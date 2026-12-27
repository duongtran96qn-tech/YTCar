from playwright.sync_api import sync_playwright
from pathlib import Path
js=Path("out/decoded/assets/player-bridge.js").read_text()
assert 'keyboardState' not in js and 'badgeTimer' not in js
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome')
 for mode in ['instant','delay','cancel','back','submit','phone','outside','timeout','vtv','svg','tv360','plain','swap','lateSwap','transition','swapAfterOpen','leaveYT','googleFirst','youtubeFirst','googleClick','googleCancel','youtubeConsumed','googleReadonly','googleDropped','googleAck','ytShadow','ytHistory','ytUnknownHistory','ytReadonly','ytSwallow']:
  page=browser.new_page(has_touch=True,is_mobile=True)
  errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.route('**/*',lambda r:r.fulfill(content_type='text/html',body="""<!doctype html><meta charset="utf-8"><body>
  <button id="open" aria-label="Tìm kiếm"><span>icon</span></button>
  <button id="exit">Back</button>
  <input type="search" hidden id="q" placeholder="Tìm trên YouTube">
  <script>
  window.messages=[];window.YTCarBridge={postMessage:s=>{let m=JSON.parse(s);if(m.kind==='input')messages.push(m)}};
  window.field=document.getElementById('q');
  document.querySelector('#open').onclick=()=>setTimeout(()=>{field.hidden=false;if(!delay)field.focus()},delay);
  document.querySelector('#exit').onclick=()=>{field.blur();setTimeout(()=>field.focus(),30)};
  </script>"""))
  page.goto('https://www.google.com.vn/' if mode.startswith('google') else {'vtv':'https://vtvgo.vn/','tv360':'https://tv360.vn/','plain':'https://example.org/'}.get(mode,'https://m.youtube.com/'))
  page.evaluate('window.__YTCarCarMode='+str(mode!='phone').lower()+';window.delay='+str({'instant':0,'cancel':400,'timeout':2000}.get(mode,80)))
  if mode in ('googleDropped','googleAck','ytShadow','ytHistory','ytUnknownHistory','ytReadonly','ytSwallow'):
   page.evaluate("""mode=>{
    const b = document.getElementById('open');
    if(mode.startsWith('google')) {
      field.hidden=false;
      field.name='q';
      window.__YTCarPageId='first';
    } else {
      if(mode==='ytUnknownHistory')b.removeAttribute('aria-label');
      b.onclick=()=>{
        if(mode==='ytShadow'){
          const host=document.createElement('ytm-searchbox');
          document.body.appendChild(host);
          host.attachShadow({mode:'open'}).appendChild(field);
        }
        if(mode==='ytHistory'||mode==='ytUnknownHistory')window.dispatchEvent(new PopStateEvent('popstate'));
        if(mode==='ytReadonly') {
          field.readOnly=true;
          field.onclick=()=>{field.readOnly=false;};
        }
        field.hidden=false;
      };
      if(mode==='ytSwallow'){
        b.onpointerdown=()=>{setTimeout(()=>field.hidden=false,70)};
        for(const name of ['click','pointerup'])window.addEventListener(name,e=>e.stopImmediatePropagation(),true);
      }
    }
   }""",mode)
   page.add_script_tag(content=js)
   page.tap('#q' if mode.startswith('google') else '#open')
   page.wait_for_timeout(380)
   assert len(page.evaluate("messages"))==1,(mode,page.evaluate("messages"),errors,page.evaluate("[document.body.innerText,field.hidden,field.readOnly,document.activeElement.tagName]"))
   if mode=='googleDropped':
    page.evaluate("window.__YTCarPageId='second'")
   else:
    page.evaluate("YTCarPlayer.acknowledgeInput()")
   page.wait_for_timeout(710)
   messages=page.evaluate('messages')
   assert len(messages)==(2 if mode=='googleDropped' else 1),(mode,messages)
   if mode=='googleDropped':assert messages[-1]['pageId']=='second'
   page.evaluate("YTCarPlayer.setInput('Đà Nẵng',false)")
   assert page.evaluate('field.value')=='Đà Nẵng',(mode,errors)
   assert not errors,errors
   print('PASS',mode,flush=True)
   page.close()
   continue
  if mode in ('googleFirst','youtubeFirst','googleClick','googleCancel'):
   page.evaluate("""mode => {
    if(mode.startsWith('google')){
      const t=document.createElement('textarea');
      t.name='q';t.id='q';t.setAttribute('role','combobox');
      field.replaceWith(t);window.field=t;
    }
    field.hidden=false;
    if(mode!=='googleClick') window.addEventListener('click',e=>e.stopImmediatePropagation(),true);
   }""",mode)
   page.add_script_tag(content=js)
   page.tap('#q')
   page.wait_for_timeout(140)
   first=page.evaluate('messages')
   assert len(first)==1 and first[0].get('checkSearchFocus'),(mode,first,errors)
   assert page.evaluate("field.inputMode==='none'")
   if mode=='googleCancel':
    page.evaluate("YTCarPlayer.cancelSearch();field.focus()")
    page.wait_for_timeout(350)
    assert len(page.evaluate('messages'))==1
   else:
    page.evaluate("YTCarPlayer.setInput('Đà Nẵng',false)")
    assert page.input_value('#q')=='Đà Nẵng'
   assert not errors,errors
   print('PASS',mode,flush=True)
   page.close()
   continue
  if mode in ['youtubeConsumed','googleReadonly']:
   page.evaluate("""mode=>{
    const b=document.getElementById('open');
    if(mode==='googleReadonly'){
      const r=document.createElement('input');
      r.name='q';r.readOnly=true;r.id='open';b.replaceWith(r);
    }
    window.addEventListener('click',ev=>{
      ev.stopImmediatePropagation();
      setTimeout(()=>{field.hidden=false;field.focus()},120)
    },true);
   }""",mode)
   page.add_script_tag(content=js)
   page.tap('#open')
   page.wait_for_timeout(490)
   assert len(page.evaluate('messages'))==1,(mode,page.evaluate('messages'),errors)
   assert page.evaluate("field.inputMode==='none' && !document.body.innerText.match(/K[0-9]/)")
   page.evaluate("YTCarPlayer.acknowledgeInput()")
   assert page.evaluate("!document.body.innerText.match(/K[0-9]/)")
   page.evaluate("YTCarPlayer.cancelSearch()")
   assert page.evaluate("!field.hasAttribute('inputmode')")
   assert not errors,errors
   print('PASS',mode,flush=True)
   page.close()
   continue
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
  page.evaluate("""mode => {
    window.replaceBox = () => {
      const fresh=field.cloneNode(true);
      field.replaceWith(fresh);
      window.field=fresh;
      fresh.focus();
    };
    if (mode==='swap') field.addEventListener('click', replaceBox);
    if (mode==='lateSwap') field.addEventListener('focus', () => {
      field.remove();
      setTimeout(()=>{document.body.appendChild(field);replaceBox()},100);
    }, {once:true});
  }""",mode)
  page.tap('#open svg' if mode in ['svg','tv360','plain'] else '#open')
  if mode=='cancel':page.tap('#exit')
  page.wait_for_timeout(2100 if mode=='timeout' else 500 if mode=='cancel' else 420)
  def msgs():return page.evaluate('messages')
  if mode in ['phone','cancel','timeout']:
   assert not msgs(),(mode,msgs())
  else:
   assert len(msgs())==1,(mode,msgs(),errors)
   if mode in ['vtv','tv360','plain']:assert not msgs()[0].get('checkSearchFocus')
   if mode in ['instant','delay','svg']:assert msgs()[0].get('checkSearchFocus')
   if mode!="instant":assert page.evaluate("window.tapped"),mode
   if mode=='swapAfterOpen':page.evaluate("replaceBox()")
   if mode in ['transition','leaveYT']:
    page.evaluate("YTCarPlayer.acknowledgeInput()")
    page.evaluate("document.dispatchEvent(new Event('yt-navigate-start'))")
    if mode=='leaveYT':page.evaluate('field.remove()')
    page.wait_for_timeout(320)
    if mode=='leaveYT':
     assert len(msgs())==2 and msgs()[-1].get("dismissInput"),msgs()
     assert not errors,errors
     print("PASS",mode,flush=True)
     page.close()
     continue
    assert len(msgs())==1,msgs()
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
