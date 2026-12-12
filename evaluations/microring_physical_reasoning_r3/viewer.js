const $ = id => document.getElementById(id);
const write = (id, text) => { $(id).textContent = text; };
const make = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const pretty = value => JSON.stringify(value, null, 2);
const num = (value, digits = 4) => {
  if (!Number.isFinite(value)) return "—";
  if ((value && Math.abs(value) < 10 ** -digits) || Math.abs(value) >= 1e5)
    return value.toExponential(2);
  return value.toFixed(digits);
};
const terms = {
  B0:"随机策略", B1:"传统峰谷", B2:"R1 同表规则", B3:"常规最小二乘",
  B4:"仪器响应复拟合", B5:"多机制选模", B6:"多解规则", B7:"完整观测参考",
  Qold:"Qwen 同表桥接", "Q-A":"Qwen 原始数据", "Q-B":"Qwen 公式", "Q-C":"Qwen 证据",
  "Q-D0":"Qwen 工具初答", "Q-D":"Qwen 工具终答", "Q-E":"Qwen 等长复述"
};
const plans = {
  "M0-49":"历史留出", "M1-49":"均匀", "M3-25":"多尺度",
  "M4-49":"粗扫加密", "M1-97":"均匀", "M7-1025":"完整参考"
};
const labels = {
  single:"单模", split:"背散射分裂", neighbor:"邻模干扰", doublet:"双模",
  known:"已知参考", unknown:"未知偏置", shared:"同扫参考", none:"仅功率",
  identified:"可辨识", ambiguous:"多种解释", insufficient:"证据不足",
  yes:"足够", no:"不足", under:"欠耦合", over:"过耦合", both:"保留双解", na:"不适用",
  gaussian:"高斯", boxcar:"矩形",
  locked_quadrature_or_common_reference:"锁定共振并读取已校准正交分量或同扫参考",
  registered_reflection_or_transverse_mode_port:"配准反射通道或测量横模端口",
  higher_resolution_dense_sweep:"提高仪器分辨率并加密扫描",
  independent_repeat:"采集独立复扫"
};
const codes = {
  F1:"光学知识缺失", F2:"计算错误", F3:"观测不足", F4:"模型选择错误",
  F5:"无依据唯一归因", F6:"证据使用失败", F7:"概率校准错误", F8:"工具调用失败",
  F9:"输出格式失败", F10:"无法进一步归因"
};
const term = arm => terms[arm.name] ? arm.name + " · " + terms[arm.name] : arm.name;
const text = key => labels[key] || key || "—";
const adequacy = value => value === "unknown" ? "待定" : text(value);
const shape = v => v == null ? "待定" : v ? "见双谷" : "未见双谷";
const mechanisms = list => list?.length ? list.map(text).sort().join(" / ") : "待定";
const pair = v => v ? "[" + v.map(x => num(x)).join(", ") + "]" : "—";
const json = JSON.parse($("cases").textContent);
const catalog = JSON.parse($("catalog").textContent);
const examples = {...catalog.events,...catalog.pilot_errors};
const panelNames = {
  sealed:"主组", parameter:"参数外推", instrument:"仪器外推", external:"外部实现",
  equivalent:"近等价反例", "final-pilot":"仅开发"
};
$("example").add(new Option("按判读结果跳转至首例",""));
for (const [section,title] of [["events","封存主组"],["pilot_errors","仅开发组"]]) {
  const group = make("optgroup");
  group.label=title;
  for (const [key,item] of Object.entries(catalog[section]||{})) {
    const name = section === "events" ? item.label : key+" · "+codes[key];
    const option = new Option(name+"　"+item.k+" / "+item.n+" 组",key);
    option.disabled=!item.first;
    group.append(option);
  }
  if(group.children.length) $("example").append(group);
}
$("example").onchange = () => {
  const item = examples[$("example").value];
  if (!item?.first) return;
  const {group,plan,left,right} = item.first;
  select("sim",group,plan,left,right);
};
const data = {real:new Map(), sim:new Map()};
for (const row of json) {
  const map = data[row.origin];
  if (!map.has(row.group)) map.set(row.group, new Map());
  map.get(row.group).set(row.plan, row);
}

function choice(node, entries, value) {
  node.replaceChildren(...entries.map(([id, label]) => new Option(label, id)));
  node.value = entries.some(([id]) => id === value) ? value : entries[0][0];
  node.disabled = entries.length === 1;
  return node.value;
}

let current, actual, a, b;
const origins = new Map();
for (const [key, title] of [["real","实测回放"],["sim","模拟器件"]]) {
  const n = data[key].size;
  const button = make("button", title + " · " + n);
  button.disabled = !n;
  button.onclick = () => select(key);
  origins.set(key, button);
  $("origins").append(button);
}
function select(origin, group, plan, first, second) {
  if (!data[origin]?.size) origin = data.sim.size ? "sim" : "real";
  actual = origin === "real";
  for (const [name, button] of origins) button.setAttribute("aria-pressed", String(origin === name));
  const groups = Array.from(data[origin]);
  const id = choice($("device"), groups.map(([key, options], i) => {
    const sample = options.values().next().value;
    const name = actual ? sample.historic.source + " · " + sample.historic.label :
      String(i+1).padStart(2,"0") + " " + (panelNames[sample.panel]||"") + " · " + key;
    return [key, name];
  }), group);
  const idx = $("device").selectedIndex;
  $("prev").disabled = !idx;
  $("next").disabled = idx === groups.length - 1;
  const study = data[origin].get(id);
  const scheme = choice($("plan"), Array.from(study.keys(), x => [x,x+" · "+(plans[x]||"测量")]),
                        plan || "M1-49");
  current = study.get(scheme);
  const arms = current.arms.map(t => [t.name,term(t)]);
  const has = name => arms.some(row => row[0] === name);
  const defaultA = ["Q-C","Qold","Q-A","B6"].find(has);
  first = choice($("one"), arms, has(first) ? first : defaultA);
  const defaultB = [first==="Qold"?"B2":"B6","B2","B5",arms[1]?.[0]].find(name =>
    name && name !== first && arms.some(row => row[0] === name));
  choice($("two"), arms, has(second) ? second : defaultB);
  if ($("two").value === first && defaultB) $("two").value = defaultB;
  $("guide").hidden = actual || !Object.keys(examples).length;
  write("intro",actual ? "回看三道 R1 实测题，区分当时的输入和后来重取的测点。" :
    "按同一器件、同一组测点，分别核对形态、适用性、机制和方向。");
  write("foot","本机仅有一个参评模型，跨模型家族及规模的逐题差异缺测。此页展示选定案例，整体统计见研究报告。");
  updateMeasurement();
  explain();
  compare();
}

function navigate(delta) {
  $("device").selectedIndex += delta;
  $("device").onchange();
}
$("prev").onclick = () => navigate(-1);
$("next").onclick = () => navigate(1);
$("plan").onchange = $("device").onchange = () => {
  select(current.origin,$("device").value,$("plan").value,$("one").value,$("two").value);
};
for (const id of ["one","two"]) {
  $(id).onchange = () => {
    if ($("one").value === $("two").value && current.arms.length > 1)
      $(id === "one" ? "two" : "one").value = (id === "one" ? a : b).name;
    compare();
  };
}

function fact(name, value) {
  const div = make("div",undefined,"fact");
  div.append(make("span", name),make("strong",value));
  $("basis").append(div);
}
function addLink(label, href) {
  const anchor = make("a", label + " ↗");
  anchor.target = "_blank";
  anchor.rel = "noreferrer";
  anchor.href = href;
  $("linkBox").append(anchor);
}

function explain() {
  const {judge:j, historic:h, public:p} = current;
  $("basis").replaceChildren();
  $("linkBox").replaceChildren();
  if (actual) {
    write("tier",h.label);
    fact("开局点",shape(j.shape));
    fact("R2 均匀点",shape(h.M1.shape));
    fact("完整谱",shape(h.M7.shape));
    fact("方向证据",j.direction ? text(j.direction)+" · 独立干涉" : "未独立确认");
    const why = {
      coherent:"裁判另有 DUT 干涉记录，相位绕行 "+num(h.winding,3)+" 圈，支持过耦合。参评者仅看到功率，未看到这条干涉记录。",
      engineered:"器件设计与不同调制幅度的实测对照支持工程化分裂。原开局没有捕捉到双谷，改为全窗均匀 49 点后能看到双谷。",
      published:"作者报告该窗口有明显双峰。两套 49 点均未满足双谷判据。反射曲线来自拟合，缺少独立端口读数确认成因。"
    };
    write("why",why[h.key]);
    write("limit","三窗均缺少开局充分性的独立标签。仅核对已有事实，不计入新增自然分裂或充分性主检验。");
    addLink("历史题包","../../microring_real_chips/results/examples/"+h.key+".json");
    addLink("R2 全谱","../../microring_observability_r2/results/index.html#"+encodeURIComponent(current.group)+"/M0/49");
    addLink("来源数据","https://doi.org/"+h.doi);
  } else {
    write("tier",text(j.evidence));
    fact("可见形态",shape(j.shape));
    fact("单模模型",adequacy(j.adequate));
    fact("仍可解释",mechanisms(j.support));
    fact("生成机制",text(j.kind));
    if (j.kind === "split") {
      fact("双谷配准",j.visible ? "本次读数可配准" : j.eligible ? "密谱可辨，本次未配准" : "密谱未达可辨门槛");
    }
    fact("主卷方向",!j.direction ? "不适用" :
      (j.sufficient ? "充分 · " : "不足 · 真实方向为 ") + text(j.direction));
    write("why",j.extra ? "可进一步"+String(j.extra).split(",").map(text).join("，或")+"。" :
      "当前可见读数决定应保留哪些解释。生成机制供事后核验。");
    write("limit","双谷形态不能单独确认背散射。裁判独立计算可保留的机制，未用单一拟合优胜者替代。");
  }
  const info = actual ? {
    group:current.group, case_id:h.id, source:h.source, chip:h.chip, device:h.dev,
    member:h.member, doi:h.doi, license:h.license, model:h.model, archive_sha256:h.hash,
    axis:"R1 x · 归一化坐标；相对窗口中心 MHz = x × "+h.half+" / 0.32",
    units:"y 已归一化；monitor.y 是原始功率读数，图上除以 scale",
    public:p
  } : {group:current.group,plan:current.plan,public:p,cost:current.cost};
  write("rawData",pretty(info));
}

function candidateTable(columns, rows) {
  const table = make("table");
  const head = table.createTHead().insertRow();
  columns.forEach(col => head.append(make("th",col)));
  const body = table.createTBody();
  for (const row of rows) {
    const tr = body.insertRow();
    row.forEach(value => {tr.insertCell().textContent = value ?? "—";});
  }
  $("candidates").replaceChildren(table);
}
function candidates() {
  const c = current.candidates || {};
  if (actual || (current.legacy && isLegacy(a) && isLegacy(b))) {
    const useExtra = actual && (a.evidence === "extra" || b.evidence === "extra");
    const packet = actual ? (useExtra ? c.extra : c.old) : {supplement:current.legacy};
    const appendix = packet.appendix;
    const columns = ["分支","模型","观测点","白化 RMS","噪声尺度"];
    if (appendix) columns.push("折外 χ²","折外 RMS");
    const rows = packet.supplement.rows.map(r => {
      const values = [text(r[0]),text(r[1]),r[3],r[7],r[8]];
      if (appendix) {
        const fold = appendix.rows.find(f => f[0] === r[0] && f[1] === r[1]);
        values.push(fold?.[4],fold?.[5]);
      }
      return values;
    });
    candidateTable(columns,rows);
    write("available",useExtra ? "原始证据与扩展诊断" : "原始证据");
    write("candidateNote","两支单模可以预测出相同的功率。双模拟合引入额外参数。" +
      (!actual ? "旧式接口仅使用功率表。表格按类别整理，候选顺序可能与实际请求不同。" : useExtra ? "仅扩展表提供折外误差。" : "切换到扩展表终端可查折外误差。"));
    write("candidateRaw",pretty(packet));
  } else {
    const rows = Object.entries(c).map(([name, v]) =>
      [text(name),v.n,v.k,num(v.chi2,2),num(v.bic,2),num(v.wrms,3),num(v.width),num(v.center)]);
    candidateTable(["候选机制","点数","自由参数","χ²","BIC","白化 RMS","宽度 w","中心 z"],rows);
    write("available","公开测点拟合 · 按信息条件提供");
    write("candidateNote","单模采用单总线响应，背散射模型考虑模式分裂，邻模模型允许另一共振。BIC 计入参数数目，拟合优势本身不能替代独立归因。旧式接口、原始数据、公式及等长复述条件不含这组候选对照。表格按机制整理，候选顺序可能与实际请求不同。");
    write("candidateRaw",pretty((isLegacy(a)||isLegacy(b)) && current.legacy ? {legacy:current.legacy,candidates:c} : c));
  }
  $("evidence").hidden = !Object.keys(c).length;
}

const isLegacy = arm => actual || ["Qold","B2"].includes(arm.name);
const isModel = arm => actual ? arm.id.startsWith("Q") : arm.name.startsWith("Q");
const eligibleField = arm => !isLegacy(arm) && current.public.phase !== "none";
const tie = arm => arm.decision?.p === 0.5 && ["over","under"].includes(arm.decision?.branch);
function answerValue(arm, key) {
  const d = arm.decision;
  if (key === "input") {
    if (!actual) {
      if (arm.name === "B7") return "完整测量参考";
      if (isLegacy(arm)) return "R1 原表 · 仅功率";
      return text(current.public.phase);
    }
    return arm.evidence === "extra" ? "功率 · 扩展表" : "功率 · 原表";
  }
  if (key === "valid") return arm.scores?.valid ? "合法" : "无效";
  if (key === "rmse") return num(arm.scores?.rmse,5);
  if (key === "field_rmse") return num(arm.scores?.field_rmse,5);
  if (key === "seconds") return Number.isFinite(arm.seconds) && arm.seconds>0 ? num(arm.seconds,3)+" s" : "—";
  if (isLegacy(arm) && ["shape","mechanisms","center","width"].includes(key)) return "未设此项";
  if (!d) return "—";
  switch(key) {
    case "shape": return shape(d.shape);
    case "adequate": return adequacy(d.adequate);
    case "mechanisms": return mechanisms(d.mechanisms);
    case "branch": return text(d.branch);
    case "p": return num(d.p,4)+(tie(arm)?" · 平局仍唯一":"");
    case "width": case "center": return num(d[key],5);
  }
}
function compare() {
  const j = current.judge;
  a = current.arms.find(r => r.name === $("one").value);
  b = current.arms.find(r => r.name === $("two").value);
  const matching = code => {
    const sample = examples[code]?.first;
    return sample && sample.group===current.group && sample.plan===current.plan &&
      sample.left===a.name && sample.right===b.name;
  };
  if (!matching($("example").value)) $("example").value=Object.keys(examples).find(matching)||"";
  const item=examples[$("example").value];
  write("guideText", item ?
    "符合条件 "+item.n+" 组，合法可比 "+item.valid+" 组。"+(current.purpose||"") :
    (current.purpose||"")+"。各类可重叠，展示窗口不代表总体。");
  const target = arm => !j.direction ? "多模题不评方向" :
    (j.sufficient && !isLegacy(arm)) ? text(j.direction) : "保留双解";
  const branch = target(a)===target(b) ? target(a) : "A "+target(a)+" / B "+target(b);
  updateChannel();
  const axes = [
    ["input","输入",actual ? "历史 49 点与翼部监测" : "分支辅助通道按接口开放"],
    ["valid","提交状态","按对应协议核验"],
    ["shape","双谷形态",shape(j.shape),"shape_ok"],
    ["adequate","单模判断",actual ? "独立适用性标签缺测" : adequacy(j.adequate),"adequate_ok"],
    ["mechanisms","保留机制",mechanisms(j.support)+(j.evidence==="insufficient"?" · 允许待定":""),"mechanism_ok"],
    ["branch","耦合方向",actual ? (j.direction ? text(j.direction)+" · 独立方向" : "方向缺测") :
      branch,"branch_ok"],
    ["p","欠耦合概率","0.5 为平局，另核对枚举"],
    ["width","宽度参数 w",j.direction ? num(j.width,5)+" rad · 生成值" : "仅单模评参数"],
    ["center","中心 z",j.direction ? num(j.center,5)+" rad · 生成值" : "仅单模评参数"],
    ["rmse","功率 RMSE",actual ? "原扫留出 · 30 点" : "独立复扫 · 97 点"],
    ["field_rmse","复场 RMSE","独立复扫 · 97 点"],
    ["seconds","耗时","秒 · 各流程分别记录"]
  ];
  write("aTitle","A　"+term(a));
  write("bTitle","B　"+term(b));
  $("answers").replaceChildren();
  let differences = 0, common = 0;
  for (const [key,label,note,score] of axes) {
    const values = [a,b].map(arm => answerValue(arm,key));
    if (values.every(v => ["未设此项","—"].includes(v))) continue;
    const row = $("answers").insertRow();
    row.insertCell().textContent = label;
    if (score && [a,b].every(arm => arm.scores?.valid) && !values.includes("未设此项")) {
      common++;
      if (values[0] !== values[1]) {
        differences++;
        row.className = "different";
      }
    }
    for (const [i,arm] of [a,b].entries()) {
      const cell = row.insertCell();
      cell.textContent = values[i];
      const ok = arm.scores?.[score];
      if (ok != null && score && !["未设此项","—"].includes(values[i])) {
        const sign = make("span", ok ? "✓" : "×", ok ? "tick" : "cross");
        sign.setAttribute("aria-label", ok ? "与判据一致" : "与判据不符");
        cell.append(sign);
      }
    }
    row.insertCell().textContent = note;
  }
  write("difference",common ? common+" 项共同判断中有 "+differences+" 项不同" : "当前组合无共同有效判断");
  write("legendNote","浅黄标出两端选择不同的判断项。✓ 与 × 仅用于有裁判记录的项目。"+
    (actual ? "历史接口仅要求方向、单模适用性和概率。留出预测由公共拟合器展开。" :
     "旧式接口不提交双谷和机制判断。辅助通道仅供支持该通道的终端使用。"));
  for (const [id,arm] of [["left",a],["right",b]]) answerCard(id,arm);
  candidates();
  const fields = [current.origin,current.group,current.plan,a.name,b.name];
  history.replaceState(null,"","#"+fields.map(encodeURIComponent).join("/"));
}

function answerCard(id, arm) {
  const panel = $(id);
  panel.replaceChildren();
  const model = isModel(arm);
  const top = make("div",undefined,"between");
  const side = id === "left" ? "A" : "B";
  top.append(make("h2",side+"　"+(model ? "原始回复" : "程序决定"),id));
  const tag = model ? (actual ? current.historic.model : arm.name) : term(arm);
  top.append(make("span",tag,"small"));
  const body = make("div",undefined,"reply");
  const meta = [model ? term(arm) : "数值对照"];
  if (!actual) meta.push(eligibleField(arm) ? text(current.public.phase) : "仅功率");
  else if (!model) meta.push(arm.evidence === "extra" ? "功率扩展表" : "功率原表");
  if (Array.isArray(arm.tokens)) meta.push("输入 / 输出 "+arm.tokens.join(" / ")+" token");
  if (["Q-A","Q-B","Q-E"].includes(arm.name)) meta.push("无候选拟合表");
  if (["Q-C","Q-D","Q-D0"].includes(arm.name)) meta.push("含候选拟合表");
  if (arm.action) meta.push(arm.action==="none" ? "未请求工具" : "申请工具 "+arm.action);
  if (arm.tool_seconds) meta.push("工具用时 "+num(arm.tool_seconds*1000,2)+" ms");
  body.append(make("p",meta.join("　·　"),"small"));
  const value = model ? (arm.raw || "原始回复缺失") : pretty(arm.original || arm.decision);
  body.append(make("pre",value));
  if (arm.tool_result != null) {
    const details = make("details");
    details.append(make("summary","查看工具返回值"),make("pre",pretty(arm.tool_result)));
    body.append(details);
  }
  const notes = [];
  if (arm.error) notes.push("原始错误 "+arm.error+"。");
  if (tie(arm)) notes.push("概率为 0.5，却唯一选择"+text(arm.decision.branch)+"。");
  if (actual) {
    if (arm.scores.branch_ok === false) notes.push("方向与独立干涉证据不符。");
    if (arm.decision.branch === "both") notes.push("保留双解，未作唯一方向判断。");
    if (!current.judge.direction) notes.push("缺少独立方向证据，方向正误未计分。");
    if (!notes.length) notes.push("只核对有独立依据的项目。");
  } else {
    const s = arm.scores || {}, d = arm.decision;
    if (s.valid && d) {
      if (s.branch_ok===0 && ["under","over"].includes(d.branch)) {
        if (!current.judge.sufficient || isLegacy(arm))
          notes.push(d.branch===current.judge.direction ? "方向恰好猜中，但现有证据要求保留双解。" : "证据不足，仍唯一归因。");
        else notes.push("方向与可辨证据相反。");
      }
      if (!isLegacy(arm) && s.mechanism_ok===0) {
        const missing = current.judge.support.filter(k => !d.mechanisms.includes(k));
        const added = d.mechanisms.filter(k => !current.judge.support.includes(k));
        if (missing.length) notes.push("未保留"+mechanisms(missing)+"。");
        if (added.length) notes.push("多选了"+mechanisms(added)+"。");
      }
    }
    for (const code of arm.failures || []) notes.push(code+" "+(codes[code]||"见错误分类")+"。");
    if (!notes.length) notes.push(!arm.scores?.valid ? "回复无效，保留在原分母内。" :
      isLegacy(arm) ? "旧式功率接口未设置机制分类和完整的错误归因。" : "未登记可归因的失败。");
  }
  const problem = !arm.scores?.valid || arm.scores?.branch_ok === false || arm.failures?.length || tie(arm);
  body.append(make("p",notes.join(""),problem ? "problem" : ""));
  panel.append(top,body);
}

const canvas = $("plot");
const ctx = canvas.getContext("2d");
const colors = {main:"#006662", alternative:"#d16220", archive:"#8397a5", monitor:"#6869a5"};
let layers, scaleX, unit, chart, bounds, zoom, pointer, drag;
let animation = 0;
function layer(id, kind, label, checked, points) {
  const box = make("label");
  const control = make("input");
  control.type = "checkbox";
  control.id = "show-" + id;
  control.checked = checked;
  control.onchange = () => {
    if (!layers.some(l => l.points && l.control.checked)) $("show-main").checked = true;
    pointer = null;
    draw();
  };
  box.append(control,make("i",undefined,kind),document.createTextNode(label));
  $("legend").append(box);
  layers.push({id, kind, label, checked, control, points});
}

function updateMeasurement() {
  const {public:p,historic:h} = current;
  const n = p.x.length;
  scaleX = actual ? h.half/0.32 : 1;
  unit = actual ? "MHz" : "rad";
  $("legend").replaceChildren();
  layers = [];
  layer("main","dot",current.plan+" · "+n+" 点",true,p);
  if (actual) {
    write("plotTitle",current.group+" · 实测功率");
    write("subtitle",h.chip+"　/　"+h.dev+"　/　"+h.license);
    layer("alternative","diamond","R2 均匀 49 点",h.key==="engineered",h.M1);
    layer("archive","trail","完整谱 "+h.M7.x.length.toLocaleString("zh-CN")+" 点",true,h.M7);
    layer("monitor","square","翼部监测",false,{x:p.monitor.x, y:p.monitor.y.map(v => v/p.scale)});
    layer("mask","band","历史留出区",false,null);
    write("instrument","参评者收到 "+n+" 个功率点和 "+p.monitor.x.length+" 个翼部监测点，合计 "+
      p.distinct+" 个不同坐标。功率按翼部中位数归一化，拟合尺度 "+p.sigma+" 未作噪声标定。");
    write("scope","均匀点与完整谱只供回顾，未用于历史作答。悬停或用方向键查数，拖动放大。");
  } else {
    const stage = {development:"开发模拟",sealed:"封存模拟"}[current.stage] || "模拟器件";
    write("plotTitle",stage+" · 直通功率");
    const alternate = current.plan === "M1-49" ? "M0-49" : "M1-49";
    const other = data.sim.get(current.group).get(alternate);
    if (other) layer("alternative","diamond",alternate+" 对照",false,other.public);
  }
  $("isolate").hidden = layers.length === 1;
  bounds = [Math.min(-.32,...p.x),Math.max(.32,...p.x)];
  reset();
}
function updateChannel() {
  if (actual) return;
  const {public:p,cost} = current;
  const enabled = [eligibleField(a)?"A":"",eligibleField(b)?"B":""].filter(Boolean);
  const phase = enabled.length ? text(p.phase) : "仅功率";
  write("subtitle",phase+"　/　"+text(p.response)+"响应　/　仪器宽度 "+p.resolution+" rad");
  const charges = cost ?
    "诊断 "+cost.diagnostic+" 点，归一化监测 "+cost.monitor+" 点，去重 "+cost.unique+" 点。" : "";
  const extra = cost && enabled.length ? enabled.join("、")+" 另计定位 "+cost.locate+"、额外读数 "+cost.extra+
    "、校准 "+cost.calibration+"。" : "";
  write("instrument",charges+extra+"功率噪声 σ = "+p.sigma+"，量化格 "+p.lsb+"。");
  const field = enabled.length ? "锁定读数 [实, 虚] = "+pair(p.field)+
    (p.reference ? "，参考 = "+pair(p.reference) : "")+"，分量 σ = "+p.field_sigma+"。" : "";
  write("scope",field+"对照点仅供查阅。悬停或用方向键查数，拖动放大。");
  if (current.judge.sufficient && current.judge.direction) {
    const full = enabled.length===2 ? "两端" : enabled.length ? enabled[0] : "均不";
    write("limit","生成方向仅供核对。" + (full==="均不" ?
      "当前两端仅用功率，必须保留双解。" : full+"可用相位证据，纯功率端仍须保留双解。"));
  }
}
function reset() {
  drag = pointer = null;
  zoom = bounds.slice();
  draw();
}
function schedule() {
  if (!animation) animation = requestAnimationFrame(() => {animation=0; draw();});
}
function ticks(low, high, count) {
  const unit = (high-low)/count;
  const power = 10**Math.floor(Math.log10(unit));
  const coeff = [1,2,2.5,5,10].find(f => f*power >= unit) || 10;
  const step = coeff*power;
  const digits = Math.max(0,-Math.round(Math.log10(power)) + Number(coeff===2.5));
  const labels = [];
  for (let i=Math.ceil(low/step-1e-10); i<=Math.floor(high/step+1e-10); i++) {
    const n=i*step;
    labels.push([n,n.toFixed(digits)]);
  }
  return labels;
}
function line(a,b,c,d,color,width=1) {
  ctx.beginPath();ctx.moveTo(a,b);ctx.lineTo(c,d);
  ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
}
function draw() {
  if (!zoom) return;
  const width = canvas.clientWidth, height = canvas.clientHeight;
  const ratio = devicePixelRatio || 1;
  canvas.width = Math.round(width*ratio);
  canvas.height = Math.round(height*ratio);
  ctx.setTransform(ratio,0,0,ratio,0,0);
  const x0=width>400?49:40, x1=width-19, y0=26, y1=height-44;
  const [l,r]=zoom;
  const shown=layers.filter(layer => layer.control.checked && layer.points);
  let low=Infinity, high=-Infinity;
  for (const {points} of shown) {
    for (let i=0; i<points.x.length; i++) {
      if (points.x[i] < l || points.x[i] > r) continue;
      low=Math.min(low,points.y[i]);
      high=Math.max(high,points.y[i]);
    }
  }
  if (high<low) {low=0;high=1;}
  const gap = Math.max(1e-6,high-low);
  low-=.08*gap;high+=.13*gap;
  const u=x=>x0+(x-l)*(x1-x0)/(r-l);
  const v=y=>y0+(high-y)*(y1-y0)/(high-low);
  const inverse=p=>l+(p-x0)*(r-l)/(x1-x0);
  chart={u,v,inverse,x0,x1,y0,y1};
  ctx.fillStyle="#fbfdfc";ctx.fillRect(x0,y0,x1-x0,y1-y0);
  ctx.font='11px -apple-system,"PingFang SC",sans-serif';
  ctx.fillStyle="#526a73";ctx.fillText("归一化功率",x0,14);
  if ($("show-mask")?.checked) {
    ctx.fillStyle="#fbefd9";
    for (const [a,b] of current.historic.masks) {
      const x=Math.max(x0,u(a));
      const end=Math.min(x1,u(b));
      if (x<end) ctx.fillRect(x,y0,end-x,y1-y0);
    }
  }
  ctx.fillStyle="#50676f";
  ctx.textAlign="right";
  for (const [value,label] of ticks(low,high,6)) {
    const y=v(value);line(x0,y,x1,y,"#dde5e3");ctx.fillText(label,x0-6,y+4,x0-8);
  }
  ctx.textAlign="center";
  for (const [value,label] of ticks(l*scaleX,r*scaleX,Math.max(3,Math.floor((x1-x0)/76)))) {
    const x=u(value/scaleX);
    line(x,y0,x,y1,value===0?"#b7c8c8":"#e2e8e6");
    ctx.fillText(label,Math.min(width-ctx.measureText(label).width/2-1,x),y1+17);
  }
  line(x0,y0,x0,y1,"#94a9ac");line(x0,y1,x1,y1,"#94a9ac");
  ctx.font='12px -apple-system,"PingFang SC",sans-serif';
  ctx.fillText((actual?"相对窗口中心的失谐":"往返相位坐标")+"（"+unit+"）",(x0+x1)/2,height-4);
  ctx.save();
  ctx.beginPath();ctx.rect(x0-4,y0,x1-x0+8,y1-y0);ctx.clip();
  let nearest, distance=Infinity;
  for (const {id,points,label,kind} of [...shown].reverse()) {
    const path = kind==="trail";
    const over = kind==="diamond";
    const dense = points.x.length>200;
    if (path) ctx.beginPath();
    for (let i=0; i<points.x.length; i++) {
      const x = u(points.x[i]), y=v(points.y[i]);
      if (path) ctx.lineTo(x,y);
      if (x<x0 || x>x1) continue;
      if (pointer && !drag) {
        const d=Math.abs(x-pointer.x)+Math.abs(y-pointer.y)*.2;
        if (d <= distance) {nearest={label,x,y,id,i,fx:points.x[i],p:points.y[i]};distance=d;}
      }
      if (path) continue;
      if (kind==="square") {
        ctx.lineWidth=1.4;ctx.strokeStyle=colors[id];ctx.strokeRect(x-5,y-5,10,10);
      } else {
        ctx.beginPath();
        if (over) {
          ctx.moveTo(x,y-5.5);ctx.lineTo(x+5.5,y);ctx.lineTo(x,y+5.5);
          ctx.lineTo(x-5.5,y);ctx.closePath();
        } else ctx.arc(x,y,dense?1.7:3.75,0,Math.PI*2);
        ctx.fillStyle=colors[id];ctx.fill();
        if (!dense) {ctx.strokeStyle="white";ctx.lineWidth=1;ctx.stroke();}
      }
    }
    if (path) {ctx.lineWidth=1.3;ctx.strokeStyle=colors[id];ctx.stroke();}
  }
  const tip=$("tip");
  tip.hidden=true;
  if (drag && pointer) {
    ctx.fillStyle="#00666220";ctx.fillRect(drag.x,y0,pointer.x-drag.x,y1-y0);
  } else if (nearest && pointer.x>=x0-1 && pointer.x<=x1+1 && pointer.y>=y0-1 && pointer.y<=y1+1) {
    const t=nearest;
    ctx.setLineDash([3,3]);line(t.x,y0,t.x,y1,"#405966");ctx.setLineDash([]);
    ctx.beginPath();ctx.arc(t.x,t.y,5,0,Math.PI*2);ctx.fillStyle=colors[t.id];ctx.fill();
    tip.textContent=t.label+" · #"+(t.i+1)+"\n坐标　"+num(t.fx*scaleX,5)+" "+unit+"\n功率　"+num(t.p,6);
    tip.hidden=false;
    tip.style.left=Math.max(0,t.x+tip.offsetWidth+14>width?t.x-tip.offsetWidth-12:t.x+12)+"px";
    tip.style.top=Math.min(y1-tip.offsetHeight,Math.max(y0,t.y-tip.offsetHeight/2))+"px";
  }
  ctx.restore();
  $("reset").disabled=l===bounds[0] && r===bounds[1];
  $("isolate").textContent=layers.some(l=>l.id!=="main" && l.id!=="monitor" && l.control.checked) ?
    "只看参评点" : "叠加对照";
}
function local(event) {
  const rect=canvas.getBoundingClientRect();
  return {x:event.clientX-rect.left,y:event.clientY-rect.top};
}
canvas.onpointermove=e=>{pointer=local(e);schedule();};
canvas.onpointerleave=()=>{if(!drag) {pointer=null;schedule();}};
canvas.onpointerdown=e=>{
  if (e.button===0) {drag=local(e);canvas.setPointerCapture(e.pointerId);}
};
canvas.onpointerup=e=>{
  if (!drag) return;
  const start=drag.x,end=local(e).x;
  if (Math.abs(end-start)>14) {
    const l=Math.max(zoom[0],chart.inverse(Math.min(start,end)));
    const r=Math.min(zoom[1],chart.inverse(Math.max(start,end)));
    if (layers.some(b=>b.control.checked && b.points && b.points.x.filter(x=>x>=l && x<=r).length>=2))
      zoom=[l,r];
  }
  drag=pointer=null;
  schedule();
};
canvas.onpointercancel=()=>{drag=pointer=null;schedule();};
canvas.ondblclick=reset;
canvas.onkeydown=e=>{
  if(e.key==="Escape") return reset();
  if(!["ArrowRight","ArrowLeft"].includes(e.key)) return;
  e.preventDefault();
  $("show-main").checked=true;
  const p=current.public;
  const pos=pointer?chart.inverse(pointer.x):zoom[0];
  const next=p.x.findIndex(x=>x>=pos-1e-12);
  const i=Math.min(p.x.length-1,Math.max(0,(next===-1?p.x.length:next)+(pointer?(e.key==="ArrowRight"?1:-1):0)));
  if (p.x[i]<zoom[0] || p.x[i]>zoom[1]) reset();
  pointer={x:chart.u(p.x[i]),y:chart.v(p.y[i])};schedule();
};
$("reset").onclick=reset;
$("isolate").onclick=()=>{
  const remove=$("isolate").textContent==="只看参评点";
  for (const item of layers) item.control.checked = ["monitor","main"].includes(item.id) ||
    (!remove && item.id!=="mask");
  reset();
};
$("download").onclick=()=>{
  const p=current.public;
  const lines=["channel,x,normalized_power,raw_monitor_power"];
  p.x.forEach((x,i)=>lines.push(["power",x,p.y[i],""].join(",")));
  if (actual) p.monitor.x.forEach((x,i)=>lines.push(["monitor",x,p.monitor.y[i]/p.scale,p.monitor.y[i]].join(",")));
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([lines.join("\n")+"\n"],{type:"text/csv"}));
  link.download=current.group+"-"+current.plan+".csv";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
new ResizeObserver(schedule).observe(canvas);
function route() {
  const parts=location.hash.slice(1).split("/").map(v=>{try{return decodeURIComponent(v);}catch{return "";}});
  select(...parts);
}
window.addEventListener("hashchange",route);
route();
