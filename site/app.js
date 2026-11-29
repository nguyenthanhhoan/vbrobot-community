"use strict";
const $ = s => document.querySelector(s);
if(document.body.dataset.root === "yes" && !sessionStorage.getItem("language") && /^en/i.test(navigator.language)) location.replace("en/");
document.querySelectorAll("[data-lang]").forEach(a=>a.addEventListener("click",()=>sessionStorage.setItem("language",a.dataset.lang)));
document.querySelectorAll("[data-copy]").forEach(b=>b.addEventListener("click",async()=>{try{await navigator.clipboard.writeText(b.parentElement.querySelector("code").textContent);b.textContent="✓";}catch{b.textContent="Select & copy";}}));
document.querySelectorAll("[data-os]").forEach(b=>b.addEventListener("click",()=>{document.querySelectorAll("[data-os]").forEach(x=>x.setAttribute("aria-pressed",String(x===b)));document.querySelectorAll("[data-platform]").forEach(x=>x.hidden=x.dataset.platform!==b.dataset.os);}));
function filter(){const q=$("#search").value.toLowerCase(), c=$("#capability").value;document.querySelectorAll("[data-plugin]").forEach(x=>x.hidden=!(x.textContent.toLowerCase().includes(q)&&(!c||x.dataset.plugin.split(",").includes(c))));}
if($("#search")){ $("#search").addEventListener("input",filter);$("#capability").addEventListener("change",filter);}
const canvas=$("#robot");
if(canvas){
 const ctx=canvas.getContext("2d");
 const points=[[0,0,0,0,0,0],[.4,-.5,.6,0,.2,-.2],[-.5,.6,-.4,.3,0,.2],[0,0,0,0,0,0]];
 let stopped=false,running=false,elapsed=0,last=null;
 function draw(now){
  if(running&&!stopped&&last!==null)elapsed=Math.min(6000,elapsed+Math.min(now-last,50));
  last=now;
  const segment=Math.min(2,Math.floor(elapsed/2000)), u=Math.min(1,(elapsed-segment*2000)/2000);
  ctx.clearRect(0,0,640,300);let x=320,y=265,a=-Math.PI/2;
  ctx.lineWidth=9;ctx.strokeStyle="#368bc1";
  for(let i=0;i<6;i++){a+=points[segment][i]*(1-u)+points[segment+1][i]*u;const nx=x+36*Math.cos(a),ny=y+36*Math.sin(a);ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(nx,ny);ctx.stroke();ctx.fillStyle="#16a394";ctx.beginPath();ctx.arc(x,y,7,0,7);ctx.fill();x=nx;y=ny;}
  if(running&&elapsed===6000){running=false;$("#demo-status").textContent="COMPLETE";$("#start-demo").disabled=true;}
  if(!stopped)requestAnimationFrame(draw);
 }
 requestAnimationFrame(draw);
 $("#start-demo").addEventListener("click",()=>{if(!stopped&&!running&&elapsed<6000){running=true;$("#demo-status").textContent="RUNNING";$("#start-demo").disabled=true;}});
 $("#stop-demo").addEventListener("click",()=>{stopped=true;running=false;$("#start-demo").disabled=true;$("#stop-demo").disabled=true;$("#demo-status").textContent="STOP LATCHED";});
}
