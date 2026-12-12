const el = id => document.getElementById(id);
const {windows, masks, pages} = JSON.parse(el("index").textContent);
const methods = {
  M0: ["原始 49 点", "按 R1 的三个留出块和两侧隔离带排除测点，从许可区等秩抽取至多 49 点。"],
  M1: ["全窗均匀", "沿频率轴等距分配读数，就近选取不同的原生点。"],
  M2: ["中心加密", "按固定钟形密度向中心加密，在两翼保留较少测点。"],
  M3: ["多尺度固定", "按预设的内、中、外三个频率区间分配不同的采样密度。"],
  M4: ["粗扫后加密", "约一半预算用于均匀粗扫。根据粗扫已经看到的功率下降，在其附近增加读数。"],
  M5: ["R1 许可区加密", "固定 R1 留出及隔离带，在剩余点中等秩抽取。选“全部”时显示全部可用点。"],
  M7: ["完整原生谱", "显示全窗原生读数，包含定位点。此项只提供回顾性分析参照。"]
};
const tests = {
  loo:"逐点删除", adjacent:"邻点替换", grid:"起点偏移", center:"中心偏移", axis:"频轴扰动",
  quantization:"量化扰动", coarsen:"降低精度", noise:"附加噪声", wings:"翼噪阈值",
  random_missing:"随机缺点", block_missing:"连续缺点"
};
const bookmarks = [
  ["Wang-049","Wang 49"], ["Ulanov-00-000","工程目标"], ["Chen-Caltech-780","Chen 780 nm"],
  ["Chen-Caltech-1064","Chen 1064 nm"], ["Xu-cold","Xu 关泵"]
];
const fields = [
  ["trough_mhz","主谷失谐",3], ["power_min","主谷功率",4], ["width_mhz","半深宽",3],
  ["spacing_mhz","点距中位数",3], ["wing_sigma","翼部噪声 σ",5],
  ["separation_mhz","两谷间距",3], ["max_gap_mhz","谷间最大空隙",3],
  ["peak_gap_fraction","空隙占谷距",1,"%"], ["rise_sigma","中间回升",2,"σ"]
];
const format = (value, decimals=3) => {
  if (!Number.isFinite(value)) return "—";
  const v = Math.abs(value);
  return v >= 1e5 || (v && v < 10**(-decimals)) ? value.toExponential(2) : value.toFixed(decimals);
};
const displayPower = v => format(v,5);
const label = (id, text) => {el(id).textContent = text;};
const canvas = el("plot");
const ctx = canvas.getContext("2d");
const byID = new Map(windows.map((w,i) => [w.id,i]));
const bySource = new Map();
for (const w of windows) {
  if (!bySource.has(w.source)) bySource.set(w.source,[]);
  bySource.get(w.source).push(w);
}
let win, full, selected, samples, chart, pointer, capture, pending = 0;
let wish = {method:"M0", budget:"49"};
let left = -0.32, right = 0.32;
const option = (text,value) => new Option(text,value);
const budgetValues = ["25","49","97","193","385","all"];
for (const [name, group] of bySource) {
  el("source").add(option(name+" · "+group.length,name));
}
for (const [name,[title]] of Object.entries(methods)) {
  el("method").add(option(name+"　"+title,name));
}
for (const size of budgetValues) {
  const button = document.createElement("button");
  button.textContent = size === "all" ? "全部" : size;
  button.dataset.budget = size;
  button.onclick = () => {
    wish.budget = size;
    if (wish.method === "M0" && size !== "49") wish.method = "M5";
    choosePlan();
  };
  el("budgets").append(button);
}
for (const [id,name] of bookmarks) {
  if (!byID.has(id)) continue;
  const button = document.createElement("button");
  button.textContent = name;
  button.dataset.id = id;
  button.onclick = () => openWindow(id, {method:"M0",budget:"49"});
  el("cases").append(button);
}
const nOriginal = windows.filter(w=>w.shapes["M0/49"] !== undefined).length;
const scope=pages.length?"含历史预留和 A/B 整扫":"含 R1、Wang 与发表图例";
label("intro","回看 "+nOriginal.toLocaleString("zh-CN")+" 个实测窗口，"+scope+"。同片多窗共享器件。");

function setScope(current) {
  const group = bySource.get(current.source);
  if (el("window").dataset.source !== current.source) {
    el("source").value = current.source;
    el("window").dataset.source = current.source;
    el("window").replaceChildren(...group.map(w=>option(w.id,w.id)));
  }
  const i = group.indexOf(current);
  el("window").value = current.id;
  el("prev").disabled = i === 0;
  el("next").disabled = i === group.length-1;
  for (const b of el("cases").children) b.setAttribute("aria-pressed",String(b.dataset.id === current.id));
}

let cachedPage, pageRequest;
function getStream(pos) {
  if (!pages.length) return el("w"+pos).textContent;
  const {page, id} = windows[pos];
  if (page !== cachedPage) {
    cachedPage = page;
    pageRequest = new Promise((resolve,reject)=>{
      const script = document.createElement("script");
      script.src=pages[page];
      script.onload=()=>{resolve(script.records);script.remove();};
      script.onerror=()=>{cachedPage=null;reject(new Error("找不到本地分卷 "+pages[page]));script.remove();};
      document.body.append(script);
    });
  }
  return pageRequest.then(records=>records[id]);
}

async function openWindow(id, plan = wish) {
  const token = ++pending;
  const pos = byID.get(id);
  setScope(windows[pos]);
  el("failure").hidden = true;
  try {
    const binary = atob(await getStream(pos));
    const bytes = Uint8Array.from(binary, ch=>ch.charCodeAt(0));
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    const obj = await new Response(stream).json();
    if (token !== pending) return;
    win = obj;
    win.full_x ??= win.x;
    win.full_p ??= win.p;
    if (win.scout) {
      const scouts = new Set(win.scout);
      win.x = win.full_x.filter((_, i)=>!scouts.has(i));
      win.p = win.full_p.filter((_, i)=>!scouts.has(i));
    }
    full = win.plans.find(p=>p.method === "M7");
    wish = {...plan};
    for (const o of el("method").options) o.disabled = !win.plans.some(p=>p.method===o.value);
    if (!win.plans.some(p=>p.method===wish.method)) wish.method = "M0";
    const cohorts={"Wang":"整扫","R1":"历史 R1","publication":"发表图例","AB-fig":"历史 A/B 图例",
                   "reserve":"历史预留窗","AB-scan":"历史 A/B 整扫"};
    label("subtitle", [cohorts[win.cohort],win.chip,win.dev].filter((v,i,a)=>v && a.indexOf(v)===i).join("　/　"));
    label("fullLegend", "完整谱 "+win.full_x.length.toLocaleString("zh-CN")+" 点");
    updateTests();
    showEvidence();
    resetZoom(false);
    choosePlan();
  } catch(error) {
    label("failure","未能读取窗口 "+id+"。请使用支持 DecompressionStream 的近期浏览器打开本地文件。"+error.message);
    el("failure").hidden = false;
    console.error(error);
  }
}

function choosePlan() {
  if (!win) return;
  const plans=win.plans.filter(p=>p.method===wish.method);
  selected=plans.find(p=>String(p.budget)===wish.budget) || plans.find(p=>p.budget===49) || plans[0];
  wish.method=selected.method;
  wish.budget=String(selected.budget);
  el("method").value=wish.method;
  for (const b of el("budgets").children) {
    const size = b.dataset.budget;
    const target = wish.method === "M0" && size !== "49" ? "M5" : wish.method;
    b.disabled = !win.plans.some(p=>p.method===target && String(p.budget)===size);
    b.setAttribute("aria-pressed",String(size===wish.budget));
    b.title = b.disabled ? "该方案的可用点数不足或预算不适用" :
      (target !== wish.method ? "切换到 M5，在原许可区改变预算" : "");
  }
  const raw = selected.method==="M7";
  samples = raw ? {x:win.full_x,p:win.full_p} :
    {x:selected.indices.map(i=>win.x[i]), p:selected.indices.map(i=>win.p[i])};
  label("title",win.id+" · 直通功率谱");
  label("sampleLegend",selected.method+" 采样 "+samples.x.length.toLocaleString("zh-CN")+" 点");
  label("col",selected.method+" · "+samples.x.length.toLocaleString("zh-CN")+" 点");
  const note = ["M0","M5"].includes(selected.method)
    ? "留出块和隔离带均不可见。"
    : "阴影标记历史留出位置，供跨方案对照。";
  const second = selected.method==="M0" ? "更改预算会自动切换至 M5。" : note;
  const monitor=selected.method==="M0" ? "功率归一化另用 "+win.monitor_indices.length+" 个翼部读数，合并去重共 "+
    new Set([...selected.indices,...win.monitor_indices]).size+" 点。":"";
  label("scheme",wish.method+"　"+methods[wish.method][1]+second+monitor);
  updateMetrics();
  updateSource();
  pointer = null;
  draw();
  const fragment = [win.id,wish.method,wish.budget].map(encodeURIComponent).join("/");
  window.history.replaceState(null,"","#"+fragment);
}

function updateMetrics() {
  const [ref,now]=[full.two_valleys,selected.two_valleys];
  const status=el("status");
  const unscored=ref===null || now===null;
  const state = unscored ? "判据不足" : ref ? (now ? "保留" : "丢失") : (now ? "新增" : "均未检出");
  status.classList.toggle("changed",unscored || ref!==now);
  status.textContent=state;
  const describe=v=>v===null?"无法评价":v?"有双谷":"未见双谷";
  let note = "完整谱"+describe(ref)+"，"+selected.method+" "+describe(now)+"。";
  if (now) note+="可见谷对位于 "+format(selected.left_mhz)+" 和 "+format(selected.right_mhz)+" MHz。";
  else if (ref) note+="完整谱谷对位于 "+format(full.left_mhz)+" 和 "+format(full.right_mhz)+" MHz。";
  if (now && ref && Math.max(Math.abs(full.left_mhz-selected.left_mhz),Math.abs(full.right_mhz-selected.right_mhz))>=full.separation_mhz/2)
    note+="谷位偏差达到完整谱谷距的一半。";
  label("verdict",note);
  const table=el("metrics");
  table.replaceChildren();
  for (const [key,name,decimals,unit] of fields) {
    const row = table.insertRow();
    row.insertCell().textContent=name;
    for (const plan of [full,selected]) {
      const val=plan[key];
      row.insertCell().textContent=Number.isFinite(val)
        ? format(unit==="%" ? val*100 : val,decimals)+(unit||"")
        : "—";
    }
  }
}

function showEvidence() {
  let heading="实测形态 · 自然归属待核";
  let detail="缺少同模式独立证据。双谷只描述当前采样点的外形。";
  if (win.engineered) {
    heading="工程化正对照";
    detail="周期性内壁调制产生的目标分裂有独立设计依据。两处工程目标属于同一器件。";
  } else if (win.source==="Wang") {
    detail=win.laser2_covers ? "有另一波段的名义覆盖，缺少同模注册误差界。" :
      "异扫未覆盖本窗口，同模反射与相位参考仍待标定。";
  } else if (win.source==="Xu") {
    detail="关泵冷腔。作者解释为单洛伦兹主谷，量化后的远翼浅谷可能触发形态判据。";
  } else if (win.source==="Chen-Caltech") {
    detail=(win.author||"作者发表例")+"。缺少同一模式的独立复扫。";
  } else if (win.cohort==="AB-fig") {
    const explanation={"under-coupled":"作者解释为欠耦合","over-coupled":"作者解释为过耦合"};
    detail=(explanation[win.author]||win.author)+"。图例仅用于回顾，缺少同模独立确认。";
  } else if (win.kind==="published_duplicate") {
    detail="该图例与同源整扫存在重复风险。方向记录不另计入 R1 的独立方向统计。";
  } else if (win.direction==="over") {
    detail="该窗有独立相位绕行支持过耦合。分裂归属及公开功率的充分性仍待核实。";
  }
  const node=el("evidence");
  const bold=document.createElement("strong");
  bold.textContent=heading;
  node.replaceChildren(bold,document.createTextNode(detail));
  if (win.doi && /^10\.\d+\//.test(win.doi)) {
    const link=document.createElement("a");
    link.href="https://doi.org/"+win.doi;
    link.textContent=" 原档 ↗";
    link.target="_blank";
    link.rel="noreferrer";
    node.append(link);
  }
  const archive=document.createElement("details");
  const summary=document.createElement("summary");
  summary.textContent="来源、许可及原始文件";
  const origin=document.createElement("p");
  origin.textContent=[win.source,win.lab,win.license,win.doi].filter(Boolean).join(" · ");
  const file=document.createElement("p");
  file.textContent=win.member;
  archive.append(summary,origin,file);
  node.append(archive);
}

function updateSource() {
  const key=wish.method+"/"+wish.budget;
  const cohort=bySource.get(win.source);
  let n=0, present=0, retained=0, added=0;
  for (const {shapes} of cohort) {
    const base=shapes["M7/all"], sparse=shapes[key];
    if (base==null || sparse==null) continue;
    n++;
    if (base) {
      present++;
      if (sparse) retained++;
    } else if (sparse) added++;
  }
  label("sourceName",win.source+" · "+key.replace("/all","/全部"));
  const counts=el("counts");
  counts.replaceChildren();
  for (const [name,k,denom] of [["保留",retained,present],["丢失",present-retained,present],["新增",added,n-present]]) {
    const div=document.createElement("div");
    div.className="count";
    const value=document.createElement("strong");
    value.textContent=denom ? (100*k/denom).toFixed(1)+"%" : "—";
    const fraction=document.createElement("small");
    fraction.textContent=k+" / "+denom+" 窗";
    div.append(name,value,fraction);
    counts.append(div);
  }
  label("funnel", "当前方案可比较 "+n+" / "+cohort.length+" 窗，其中 "+present+" 窗在完整谱上满足双谷形态判据。");
}

function updateTests() {
  const node=el("tests");
  node.replaceChildren();
  let unknown=0;
  for (const [id,title] of Object.entries(tests)) {
    const stat=win.sensitivity[id];
    if (!stat) continue;
    const [flip,valid,n]=stat;
    unknown+=n-valid;
    const box=document.createElement("div");
    box.className="check";
    box.title=title+" · "+flip+" 次翻转，"+valid+" 次可评，共 "+n+" 次";
    const track=document.createElement("div");
    track.className="track";
    const bar=document.createElement("span");
    bar.style.width=(valid ? 100*flip/valid : 0)+"%";
    track.append(bar);
    const num=document.createElement("span");
    num.textContent=valid ? flip+"/"+valid : "—";
    box.append(title,track,num);
    node.append(box);
  }
  label("testHint","条长为判定翻转次数 / 可评次数。扰动为敏感性假设，同窗试验共享测点。"+(unknown ? "另有 "+unknown+" 次不可评。" : ""));
  const toggler=el("highlight").parentElement;
  toggler.hidden=!win.flip_indices?.length;
}

function resetZoom(redraw=true) {
  pointer = capture = null;
  left=-.32;
  right=.32;
  if (redraw) draw();
}

function ticks(lo,hi,count) {
  const base=(hi-lo)/count;
  const factor=10**Math.floor(Math.log10(base));
  const step=[1,2,2.5,5,10].find(t=>t*factor>=base)*factor;
  const parts=Math.max(0,-Math.floor(Math.log10(step))+(Math.round(step/factor)===step/factor?0:1));
  const marks=[];
  for(let i=Math.ceil(lo/step-1e-9);i<=Math.floor(hi/step+1e-9);i++){
    const value=i*step;
    marks.push([value,value.toFixed(parts)]);
  }
  return marks;
}

function firstAt(xs,coord) {
  let a=0,b=xs.length;
  while (a<b) {
    const mid=Math.floor((a+b)/2);
    if(xs[mid]<coord) a=mid+1;
    else b=mid;
  }
  return a;
}

function line(x1,y1,x2,y2,color,width=1) {
  ctx.strokeStyle=color;
  ctx.lineWidth=width;
  ctx.beginPath();
  ctx.moveTo(x1,y1);
  ctx.lineTo(x2,y2);
  ctx.stroke();
}

function draw() {
  if (!selected) return;
  const width=canvas.clientWidth, height=canvas.clientHeight;
  const ratio=window.devicePixelRatio||1;
  if (canvas.width!==Math.round(width*ratio)||canvas.height!==Math.round(height*ratio)) {
    canvas.width=Math.round(width*ratio);
    canvas.height=Math.round(height*ratio);
  }
  ctx.setTransform(ratio,0,0,ratio,0,0);
  ctx.clearRect(0,0,width,height);
  const x0=width<420?42:51, x1=width-20, y0=30,y1=height-47;
  const factor=win.half/.32, scale=selected.scale;
  const minIndex=firstAt(win.full_x,left), maxIndex=firstAt(win.full_x,right+1e-14);
  let min=Infinity,max=-Infinity;
  for (let i=minIndex;i<maxIndex;i++) {
    min=Math.min(min,win.full_p[i]/scale);
    max=Math.max(max,win.full_p[i]/scale);
  }
  if (max<min) {min=0;max=1;}
  const gap=Math.max(1e-5,max-min);
  const lo=min-.08*gap, hi=max+.09*gap;
  const toX=x=>x0+(x-left)*(x1-x0)/(right-left);
  const toY=y=>y0+(hi-y)*(y1-y0)/(hi-lo);
  const invX=px=>left+(right-left)*(px-x0)/(x1-x0);
  chart={x0,x1,y0,y1,invX,toX,toY};
  ctx.font='11px -apple-system, "PingFang SC", sans-serif';
  ctx.textAlign="left";
  ctx.fillStyle="#52696e";
  ctx.fillText("归一化直通功率",x0,16);
  ctx.fillStyle="#fcfdfc";
  ctx.fillRect(x0,y0,x1-x0,y1-y0);
  ctx.save();
  ctx.beginPath();
  ctx.rect(x0,y0,x1-x0,y1-y0);
  ctx.clip();
  function band(a,b,isGuard) {
    const l=Math.max(x0,toX(a)),r=Math.min(x1,toX(b));
    if(l>=r) return;
    ctx.fillStyle=isGuard?"#fff9ef":"#f9ead0";
    ctx.fillRect(l,y0,r-l,y1-y0);
    if (isGuard) {
      ctx.save();ctx.beginPath();ctx.rect(l,y0,r-l,y1-y0);ctx.clip();
      for(let x=l-y1;x<r;x+=5)line(x,y1,x+y1-y0,y0,"#eadac0",.75);
      ctx.restore();
    }
  }
  for (const [a,b] of masks) {
    if (el("showGuard").checked) {
      band(a-win.guard,a,true);
      band(b,b+win.guard,true);
    }
    if (el("showMask").checked) band(a,b,false);
  }
  ctx.restore();
  ctx.textAlign="right";
  ctx.fillStyle="#52696e";
  for (const [y,text] of ticks(lo,hi,6)) {
    const v=toY(y);
    line(x0,v,x1,v,"#d2dede",.8);
    ctx.fillText(text,x0-7,v+4,x0-8);
  }
  ctx.textAlign="center";
  for (const [val,text] of ticks(left*factor,right*factor,Math.max(3,Math.floor((x1-x0)/83)))) {
    const u=toX(val/factor);
    line(u,y0,u,y1,val===0?"#afc2bf":"#dce5e3",.8);
    ctx.fillText(text,Math.max(x0,Math.min(width-ctx.measureText(text).width/2-1,u)),y1+17);
  }
  ctx.font='12px -apple-system, "PingFang SC", sans-serif';
  ctx.fillText("相对窗口中心的失谐（MHz）",(x0+x1)/2,height-6);
  line(x0,y0,x0,y1,"#91a8a7");
  line(x0,y1,x1,y1,"#91a8a7");
  ctx.save();
  ctx.beginPath();ctx.rect(x0-3,y0,x1-x0+6,y1-y0);ctx.clip();
  if (el("showFull").checked) {
    ctx.lineWidth=1.3;ctx.strokeStyle="#497c8a";ctx.lineJoin="round";
    ctx.beginPath();
    for(let i=Math.max(0,minIndex-1);i<Math.min(win.full_x.length,maxIndex+1);i++) {
      ctx.lineTo(toX(win.full_x[i]),toY(win.full_p[i]/scale));
    }
    ctx.stroke();
  }
  const pxStart=firstAt(samples.x,left),pxEnd=firstAt(samples.x,right+1e-14);
  const n=pxEnd-pxStart;
  const rad=n>=500?1.25:n>160?2.3:3.65;
  if(el("showSample").checked) {
    ctx.lineWidth=n>160?.5:1.1;ctx.strokeStyle="#ffffff";
    ctx.fillStyle="#c24912";
    for(let i=pxStart;i<pxEnd;i++) {
      const u=toX(samples.x[i]),v=toY(samples.p[i]/scale);
      ctx.beginPath();ctx.arc(u,v,rad,0,Math.PI*2);ctx.fill();
      if(n<=500)ctx.stroke();
      if (selected.method==="M0" && el("highlight").checked && win.flip_indices?.includes(i)) {
        ctx.beginPath();ctx.arc(u,v,rad+2.9,0,Math.PI*2);ctx.strokeStyle="#7b2787";ctx.lineWidth=1.6;
        ctx.stroke();ctx.strokeStyle="#fff";ctx.lineWidth=1.1;
      }
    }
  }
  for (const [coord,letter] of [[selected.left_mhz,"A"],[selected.right_mhz,"B"]]) {
    if (!el("showSample").checked || coord==null || coord<left*factor || coord>right*factor) continue;
    const x=coord/factor;
    const pos=firstAt(samples.x,x-1e-12);
    const u=toX(x),v=toY(samples.p[pos]/scale);
    ctx.fillStyle="#9a3b12";ctx.font="bold 12px -apple-system, sans-serif";
    ctx.fillText(letter,u+(letter==="A"?-8:8),v>y1-18?v-11:v+16);
  }
  if(capture && pointer) {
    ctx.fillStyle="rgba(20,103,97,.14)";
    ctx.fillRect(capture.x,y0,pointer.x-capture.x,y1-y0);
  }
  ctx.restore();
  const tip=el("tooltip");
  tip.hidden=true;
  if(pointer && !capture) showTip(pointer,scale,factor);
  el("reset").disabled=left===-.32 && right===.32;
  el("highlight").parentElement.hidden=selected.method!=="M0" || !win.flip_indices?.length;
}

function showTip(pt, scale, factor) {
  const {x0,x1,y0,y1,invX,toX,toY}=chart;
  if (pt.x<x0-1 || pt.x>x1+1 || pt.y<y0 || pt.y>y1) return;
  const closest = (xs,powers,visible) => {
    const i=firstAt(xs,invX(pt.x));
    const k=i===xs.length || (i>0 && Math.abs(pt.x-toX(xs[i-1]))<Math.abs(pt.x-toX(xs[i]))) ? i-1:i;
    return {u:toX(xs[k]),v:toY(powers[k]/scale),f:xs[k]*factor,p:powers[k]/scale,k,visible};
  };
  let point = el("showSample").checked ? closest(samples.x,samples.p,true) : null;
  if(el("showFull").checked && (!point || Math.abs(point.u-pt.x)>8))
    point=closest(win.full_x,win.full_p,false);
  if(!point||point.u<x0||point.u>x1)return;
  ctx.setLineDash([3,3]);line(point.u,y0,point.u,y1,"#466164",1);ctx.setLineDash([]);
  ctx.beginPath();ctx.arc(point.u,point.v,5,0,Math.PI*2);ctx.fillStyle=point.visible?"#a63b0a":"#315d68";ctx.fill();
  const tip=el("tooltip");
  tip.innerHTML=(point.visible?"采样点":"原生点")+" "+(point.k+1)+"<br>失谐　<b>"+format(point.f,5)+"</b> MHz<br>功率　<b>"+displayPower(point.p)+"</b>";
  tip.hidden=false;
  const lx=point.u+15+tip.offsetWidth>canvas.clientWidth ? point.u-tip.offsetWidth-15 : point.u+15;
  tip.style.left=Math.max(0,lx)+"px";
  tip.style.top=Math.min(y1-tip.offsetHeight,Math.max(y0,point.v-tip.offsetHeight/2))+"px";
}

function localPoint(e) {
  const box=canvas.getBoundingClientRect();
  return {x:e.clientX-box.left,y:e.clientY-box.top};
}
let frame = 0;
function requestDraw() {
  if (!frame) frame=requestAnimationFrame(()=>{frame=0;draw();});
}
canvas.onpointermove=e=>{ pointer=localPoint(e); requestDraw(); };
canvas.onpointerleave=()=>{ if(!capture){pointer=null;requestDraw();} };
canvas.onpointerdown=e=>{
  if(!chart || e.button!==0) return;
  capture=localPoint(e); canvas.setPointerCapture(e.pointerId);
};
canvas.onpointerup=e=>{
  if(!capture) return;
  const start=capture.x, end=localPoint(e).x;
  capture=null;
  if (Math.abs(end-start)>14) {
    const a=Math.max(left,chart.invX(Math.min(start,end))),b=Math.min(right,chart.invX(Math.max(start,end)));
    if(firstAt(win.full_x,b)-firstAt(win.full_x,a)>=3) {left=a; right=b;}
    pointer=null;
  }
  requestDraw();
};
canvas.onpointercancel=()=>{capture=pointer=null;requestDraw();};
canvas.ondblclick=()=>resetZoom();
canvas.onkeydown=e=>{
  if(e.key==="Escape") return resetZoom();
  if(!chart||!["ArrowRight","ArrowLeft"].includes(e.key)) return;
  e.preventDefault();
  el("showSample").checked=true;
  const i=pointer ? firstAt(samples.x,chart.invX(pointer.x)-1e-12)+(e.key==="ArrowRight"?1:-1) :
    firstAt(samples.x,left);
  const k=Math.max(0,Math.min(samples.x.length-1,i));
  if(samples.x[k]<left || samples.x[k]>right)resetZoom();
  pointer={x:chart.toX(samples.x[k]),y:chart.y0+1};
  requestDraw();
};
el("source").onchange=()=>openWindow(bySource.get(el("source").value)[0].id);
el("window").onchange=()=>openWindow(el("window").value);
el("prev").onclick=()=>{el("window").selectedIndex--;el("window").onchange();};
el("next").onclick=()=>{el("window").selectedIndex++;el("window").onchange();};
el("method").onchange=()=>{
  wish.method=el("method").value;
  choosePlan();
};
el("reset").onclick=()=>resetZoom();
for (const id of ["showFull","showSample","showMask","showGuard","highlight"]) {
  el(id).onchange=()=>{
    if (!el("showFull").checked && !el("showSample").checked)
      el(id==="showFull"?"showSample":"showFull").checked=true;
    draw();
  };
}
el("download").onclick=()=>{
  if (!selected) return;
  const lines=["offset_mhz,normalized_power,source_index,within_r1_holdout"];
  for(let i=0;i<samples.x.length;i++){
    const x=samples.x[i];
    lines.push([x*win.half/.32,samples.p[i]/selected.scale,selected.indices?.[i]??i,
      Number(masks.some(([a,b])=>a<=x && x<=b))].join(","));
  }
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([lines.join("\n")+"\n"],{type:"text/csv;charset=utf-8"}));
  link.download=[win.id,wish.method,wish.budget].join("-")+".csv";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
new ResizeObserver(requestDraw).observe(canvas);
function route() {
  const [id,method,budget]=location.hash.slice(1).split("/");
  const start=byID.has(id)?id:byID.has("Wang-049")?"Wang-049":windows[0].id;
  openWindow(start,{method:methods[method]?method:"M0",budget:budgetValues.includes(budget)?budget:"49"});
}
window.addEventListener("hashchange",route);
route();
