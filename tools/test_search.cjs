const vm=require("node:vm"),fs=require("node:fs"),assert=require("node:assert/strict");
const code=fs.readFileSync(process.argv[2] || 'out/decoded/assets/player-bridge.js','utf8')
for(const mode of process.argv.slice(3).length ? process.argv.slice(3) : ['swap','transition','swapAfterOpen','mounted','autoFocus','late','timeout','cancel','back','popstate','submit','outside','phone','vtv','reopen','password','hidden','readonly','form']){
 let now=0, seq=0, timers=new Map, log=[], fired=[], submits=0, h={}, wh={};
 function on(m,k,f){(m[k]??=[]).push(f)}
 function fire(k,target,handlers=h){for(let f of handlers[k]||[])f({target,isTrusted:true})}
 function tick(n){let end=now+n;while(true){let entry=[...timers.entries()].filter(([i,t])=>t.at<=end).sort((a,b)=>a[1].at-b[1].at)[0];if(!entry)break;let [i,t]=entry;timers.delete(i);now=t.at;t.fn()}now=end}
 class Field{
 constructor(){this.type=mode=='password'?'password':'search';this.tagName='INPUT';this.readOnly=mode=='readonly';this.value='';this.isConnected=true;this.form={requestSubmit:()=>submits++}}
 set value(x){this.txt=x}get value(){return this.txt}
 closest(){return null} matches(){return true} contains(x){return x===this}
 click(){this.clicked=true;
 if(mode==='swap' && !this.replaced){this.isConnected=false;input=new Field();input.replaced=true;input.clicked=true;fields=[input]}
 fire('click',this)}
 getBoundingClientRect(){return {width:mode=='hidden'?0:250,height:34,left:20,right:270,top:10,bottom:44}}
 focus(){if(doc.activeElement===this)return;doc.activeElement=this;fire('focusin',this)}
 blur(){doc.activeElement=doc.body}
 dispatchEvent(e){fired.push(e.type);return true}}
 let input=new Field(), fields=[],icon={closest:s=>s.startsWith('button')?button:null},button={closest:s=>s.startsWith('form')&&mode=='form'?{}:null,getAttribute:k=>k==='aria-label'?'Tìm kiếm':null}
 let doc={body:{closest:()=>null},documentElement:{},addEventListener:(k,f)=>on(h,k,f),getElementById:()=>null,querySelector:()=>null,querySelectorAll:s=>s.includes('search_query')?fields:[]}
 let ctx={URL,Event,KeyboardEvent:Event,HTMLInputElement:Field,HTMLTextAreaElement:Field,location:new URL(mode=='vtv'?'https://vtvgo.vn/':'https://m.youtube.com/'),document:doc,innerHeight:600,innerWidth:1200,getComputedStyle:()=>({visibility:'visible'}),MutationObserver:class{observe(){}},Date:{now:()=>now},addEventListener:(k,f)=>on(wh,k,f),setTimeout(fn,ms){timers.set(++seq,{fn,at:now+ms});return seq},clearTimeout:i=>timers.delete(i),__YTCarCarMode:mode!=='phone',YTCarBridge:{postMessage(x){let m=JSON.parse(x);if(m.kind==='input')log.push(m)}}}
 ctx.window=ctx;vm.runInNewContext(code,ctx);let api=ctx.YTCarPlayer;
 function tap(e){fire('pointerdown',e,wh);fire('click',e,wh)}
 tap(icon);
 if(mode==='cancel')tap(doc.body)
 if(mode==='late')tick(480)
 if(mode==='timeout')tick(2000)
 fields=[input];if(mode==='autoFocus')input.focus()
 tick(150)
 if(['timeout','cancel','form','phone','password','hidden','readonly'].includes(mode)){
  input.focus();assert.equal(log.length,0,mode)

 }else{
  assert.equal(log.length,1,mode)
  if(mode!=='autoFocus')assert(input.clicked,mode);
  if(mode==='transition'){fire('yt-navigate-start',doc);tick(310);assert.equal(log.length,1,mode)}
  if(mode==='swapAfterOpen'){input.isConnected=false;input=new Field();fields=[input];input.focus()}
  api.setInput('Đà Nẵng',false);assert.equal(input.value,'Đà Nẵng')
  if(mode==='back')api.cancelSearch()
  else if(mode==='popstate')fire('popstate',null,wh)
  else if(mode==='submit'){api.setInput('test',true);assert.equal(submits,1)}
  else tap(doc.body)
  input.blur();tick(600);input.focus();tick(2000);
  assert.equal(log.filter(e=>!e.dismissInput).length,1,mode)
  tap(input);assert.equal(log.filter(e=>!e.dismissInput).length,2,mode)
 }
 console.log('PASS',mode)
}
