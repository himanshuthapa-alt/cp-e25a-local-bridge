(()=>{
const v=[...document.querySelectorAll('video')].filter(v=>v.videoWidth&&!v.paused);
if(location.origin!=='https://web.ezykam.com'||v.length!==1||document.querySelector('.ant-tree-node-selected')?.innerText.trim()!=='CP-E25A') throw Error('Select CP-E25A alone and start playback first');
window.stopE25?.();
const video=v[0],source=video.srcObject,c=document.createElement('canvas'),ctx=c.getContext('2d');
let active=true,timer,request,failures=0,last=-1;
const stop=document.createElement('button');
stop.textContent='Connecting • Stop local feed';
stop.style.cssText='position:fixed;right:15px;bottom:15px;background:#143342;color:white;border:1px solid teal;border-radius:8px;padding:12px;z-index:2147483647';
document.body.append(stop);
const end=()=>{active=false;clearTimeout(timer);request?.abort();stop.remove()};
stop.onclick=window.stopE25=end;
const valid=()=>active&&video.isConnected&&video.srcObject===source&&document.querySelector('.ant-tree-node-selected')?.innerText.trim()==='CP-E25A';
async function send(){
 if(!valid())return end();
 const start=performance.now();
 let delay=125,timeout;
 try{
  if(video.readyState<2||video.paused||video.currentTime===last){delay=250;return}
  const t=video.currentTime;
  if(c.width!==video.videoWidth)c.width=video.videoWidth;
  if(c.height!==video.videoHeight)c.height=video.videoHeight;
  ctx.drawImage(video,0,0);
  const blob=await new Promise(r=>c.toBlob(r,'image/jpeg',0.83));
  if(!valid())return end();
  request=new AbortController();
  timeout=setTimeout(()=>request.abort(),5000);
  if(!blob)throw Error('No JPEG');
  const response=await fetch('URLHERE',{method:'POST',body:blob,signal:request.signal,credentials:'omit',redirect:'error',referrerPolicy:'no-referrer'});
  if(response.status===403||response.status===404){console.error('Copy the current bridge from the new viewer');return end()}
  if(!response.ok)throw Error('Upload failed '+response.status);
  last=t;failures=0;stop.textContent='Live • Stop local feed';
 }catch(e){
  if(!active)return;
  if(!failures)console.warn('Camera bridge will retry',e);
  delay=Math.min(15000,1000*2**Math.min(failures++,4));
  stop.textContent='Retry in '+delay/1000+'s • Stop local feed';
 }finally{
  clearTimeout(timeout);
  if(active)timer=setTimeout(send,failures?delay:Math.max(20,delay-(performance.now()-start)));
 }
}
send();
})()
