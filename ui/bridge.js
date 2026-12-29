const sendNV = (type,extra={})=>parent.postMessage({isStreamlitMessage:true,type:'streamlit:'+type,...extra},'*');
let queueNV=Promise.resolve(), pendingNV;
window.addEventListener('message',e=>{
 if(e.source!==parent||e.data.type!=='streamlit:render')return;
 const r=e.data.args.response;
 if(r&&pendingNV&&pendingNV.id===r.id){
   pendingNV.resolve({status:r.status,json:async()=>r.body});pendingNV=null;
 }
});
function nvRequest(url,opts={}){
 const run=async()=>{
  let data=null;
  if(opts.body instanceof FormData){
    const file=opts.body.get('image');
    if(file?.size>10000000)return {status:413};
    if(file)data=await new Promise((ok,fail)=>{
      const reader=new FileReader();reader.onload=()=>ok(reader.result.split(',')[1]);reader.onerror=fail;reader.readAsDataURL(file);
    });
  }else if(opts.body)data=JSON.parse(opts.body);
  return new Promise(resolve=>{
    const id=crypto.randomUUID(); pendingNV={id,resolve};
    sendNV('setComponentValue',{value:{id,url,data},dataType:'json'});
  });
 };
 queueNV=queueNV.then(run,run);return queueNV;
}
sendNV('componentReady',{apiVersion:1});
new ResizeObserver(()=>sendNV('setFrameHeight',{height:Math.ceil(document.body.getBoundingClientRect().height)+12})).observe(document.body);
