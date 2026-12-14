const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const html = fs.readFileSync(process.argv[2], 'utf8');
const code = html.slice(html.indexOf('let speechRequest=0;'), html.indexOf("document.querySelectorAll('.check-answer')"));
assert(code.includes('voiceschanged'), 'speech handler missing');

function harness(initial) {
  let handler, listener, spoken, voices=initial, timers=[];
  const status={textContent:''};
  const button={dataset:{lang:'en', text:'learning'}, closest:()=>({}), addEventListener:(name,fn)=>handler=fn};
  const synth={getVoices:()=>voices, cancel:()=>{}, speak:u=>{spoken=u}, addEventListener:(n,fn)=>listener=fn, removeEventListener:()=>{}};
  const document={querySelectorAll:()=>[button],getElementById:()=>status};
  const window={speechSynthesis:synth,SpeechSynthesisUtterance:function(t){this.text=t}};
  const context={window,document,expandVocab:()=>{},SpeechSynthesisUtterance:window.SpeechSynthesisUtterance,setTimeout:fn=>timers.push(fn)};
  vm.runInNewContext(code,context);
  return {click:()=>handler(), status, setVoices:v=>voices=v, loaded:()=>listener(), spoken:()=>spoken, timers:()=>timers.forEach(f=>f())};
}

let h=harness([]);h.click();assert(h.status.textContent.includes('載入'));h.setVoices([{lang:'en-US',localService:true}]);h.loaded();assert.equal(h.spoken().text,'learning');assert(h.status.textContent.includes('準備'));h.spoken().onstart();assert(h.status.textContent.includes('正在播放'));
h=harness([]);h.click();h.timers();assert(h.status.textContent.includes('沒有可用的英文語音'));
h=harness([{lang:'en-US',localService:false},{lang:'en-GB',localService:true}]);h.click();assert.equal(h.spoken().voice.lang,'en-GB');h.timers();assert(h.status.textContent.includes('未開始'));
console.log('speech runtime tests passed');
