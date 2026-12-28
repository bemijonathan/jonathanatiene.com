import { websites } from "@/data/websites";
import { clusters } from "./clusters";

/**
 * Interactive machine-room controller. Plot rendering and graph geometry are
 * isolated to each mount so client navigation cancels active runs and listeners.
 */
export function mountMachineRoom() {
  var RM = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function(id){ return document.getElementById(id); };
  var controller = new AbortController();
  var flowController = new AbortController();
  var frameIds = new Set();
  var intervalIds = new Set();
  function listen(target, type, callback, options = {}) {
    target.addEventListener(type, callback, { ...options, signal: controller.signal });
  }
  function listenFlow(target, type, callback, options = {}) {
    target.addEventListener(type, callback, { ...options, signal: flowController.signal });
  }
  function requestAnimationFrame(callback) {
    const id = window.requestAnimationFrame((time) => {
      frameIds.delete(id);
      callback(time);
    });
    frameIds.add(id);
    return id;
  }
  function setInterval(callback, delay) {
    const id = window.setInterval(callback, delay);
    intervalIds.add(id);
    return id;
  }
  /* ---------- clusters (label + headline; the panel speaks for itself) ---------- */
  const INTENTS = Object.fromEntries(clusters.map(cluster => [cluster.key, cluster]));
  const ORDER = clusters.map(cluster => cluster.key);
  var STAGES = ["retrieve","rerank","cite","evaluate"];

  /* ---------- GPUs ---------- */
  var gpuGrid = $("gpuGrid"), gpuBtns = {};
  var GPU_LOAD = { agentic:[94,68,286], inference:[97,71,320], training:[98,74,342], pipelines:[91,66,264], evaluation:[88,63,238] };
  var GPU_IDLE = { agentic:[3,36,18], inference:[4,37,21], training:[2,35,16], pipelines:[3,36,19], evaluation:[5,38,23] };
  $("gpuGrid").querySelectorAll(".gpu").forEach(function(b){
    var key = b.getAttribute("data-cluster");
    gpuBtns[key] = b;
    listen(b, "click", function(){ runIntent(key, true); });
  });
  function paintGpus(activeKey){
    ORDER.forEach(function(k){
      var b = gpuBtns[k], on = k === activeKey;
      var v = on ? GPU_LOAD[k] : GPU_IDLE[k];
      b.classList.toggle("active", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.style.setProperty("--util", v[0] + "%");
    });
    $("pillMeta").textContent = "gpu: " + activeKey + " · NVIDIA · " + GPU_LOAD[activeKey][0] + "% util";
  }
  listen(gpuGrid, "keydown", function(e){
    if(e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    var idx = ORDER.indexOf(current);
    var next = ORDER[(idx + (e.key === "ArrowRight" ? 1 : ORDER.length - 1)) % ORDER.length];
    gpuBtns[next].focus(); runIntent(next, false);
    e.preventDefault();
  });

  /* ---------- dot matrix + stage ---------- */
  var dm = $("dotMatrix"), dots = [];
  dm.replaceChildren();
  $("wires").replaceChildren();
  for(var i=0;i<15;i++){ var d=document.createElement("i"); dm.appendChild(d); dots.push(d); }
  var stageIdx = 0;
  function setStage(name){
    stageIdx = STAGES.indexOf(name);
    $("pillStage").textContent = name;
    var lit = [6,10,13,15][stageIdx];
    dots.forEach(function(dot,j){ dot.classList.toggle("on", j < lit); });
  }
  setStage("retrieve");
  if(!RM){
    setInterval(function(){
      if(running) return; /* the run owns the stage while it executes */
      setStage(STAGES[(stageIdx+1)%STAGES.length]);
    }, 1600);
  }

  /* ---------- the run ---------- */
  var current = "agentic", runCount = 0, running = false, timers = [], runToken = 0;
  function later(fn, ms){ timers.push(setTimeout(fn, RM ? 0 : ms)); }
  function clearTimers(){ timers.forEach(clearTimeout); timers = []; }



  /* ---------- plot tooltip: hover / focus / tap a bar or point ---------- */
  function esc(t){ return String(t).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;"); }
  var tooltipEl=$("plotTooltip"), tooltipFor=null, tooltipPinned=false;
  function hideTooltip(){ tooltipFor=null; tooltipPinned=false; tooltipEl.hidden=true; }
  listen(window, "scroll", function(){ if(tooltipFor) hideTooltip(); }, {passive:true});
  listen(window, "resize", function(){ if(tooltipFor) hideTooltip(); });
  listen(document, "keydown", function(e){ if(e.key==="Escape") hideTooltip(); });
  listen(document, "click", function(e){
    if(tooltipFor && !(e.target.closest && e.target.closest("[data-tip],[data-obs]"))) hideTooltip();
  });

  /* ---------- per-cluster content panels + plots ---------- */
  var ELVEX = "https://elvex.ai/blog/context-length-comparison-ai-models-2026";
  /* Plot A data, advertised context windows, makers' docs via Elvex, checked 8–14 Dec 2026 */
  var CTX_ROWS = [
    {label:"Llama 4 Scout", maker:"Meta · open weights", value:10000000, display:"10M", color:"var(--chart-blue)"},
    {label:"GPT-6.3 Astra", maker:"OpenAI", value:1050000, display:"1.05M", color:"#E69F00"},
    {label:"Gemini 4 Carbon", maker:"Google", value:1048576, display:"1,048,576", color:"#009E73"},
    {label:"DeepSeek V4 Pro", maker:"DeepSeek", value:1048576, display:"1,048,576", color:"#CC79A7"},
    {label:"Claude Opus 5.5", maker:"Anthropic", value:1000000, display:"1M", color:"#D55E00"},
    {label:"Grok 4.7", maker:"xAI", value:500000, display:"500K", color:"#56B4E9"}
  ];
  /* Plot B data, Google GraphWalks 256K to 1M, Google-published (vendor-reported) */
  var MEM_ROWS = [
    {label:"Gemini 4 Carbon", maker:"Google", value:96.2, display:"96.2%", color:"#009E73", vendor:true},
    {label:"Gemini 4 Neon", maker:"Google", value:95.2, display:"95.2%", color:"var(--chart-blue)", vendor:true},
    {label:"GPT-6.2 Sol", maker:"OpenAI, in Google's table", value:80.1, display:"80.1%", color:"#E69F00"},
    {label:"Claude Opus 5.5", maker:"Anthropic, in Google's table", value:66.8, display:"66.8%", color:"#D55E00"}
  ];
  /* Plot C, schematic KV-cache size: 32 layers, 8 KV heads, head dim 128, FP16 (2 B), K+V
     bytes/token = 32*8*128*2*2 = 131,072 B. GB below computed from that, not typed in. */
  var KV_BYTES_PER_TOKEN = 32*8*128*2*2;
  var KV_POINTS = [8192,32768,131072,524288,1048576].map(function(t){
    return {tokens:t, label:(t>=1048576?"1M":(t/1024)+"K"), gb:t*KV_BYTES_PER_TOKEN/1e9};
  });
  function barPlot(rows, mode, unit){
    var W=400, rowH=37, top=4, axisH=24, H=top+rows.length*rowH+axisH;
    var x0=2, x1=W-2, plotW=x1-x0;
    function frac(v){ return mode==="log" ? (Math.log10(v)-5)/2 : v/100; }
    var ticks = mode==="log"
      ? [{v:100000,l:"100K"},{v:1000000,l:"1M"},{v:10000000,l:"10M"}]
      : [{v:0,l:"0"},{v:25,l:"25"},{v:50,l:"50"},{v:75,l:"75"},{v:100,l:"100%"}];
    var s='<svg viewBox="0 0 '+W+' '+H+'" role="group" aria-label="'+esc(unit)+'">';
    ticks.forEach(function(t){
      var x=(x0+frac(t.v)*plotW).toFixed(1);
      s+='<line x1="'+x+'" y1="'+top+'" x2="'+x+'" y2="'+(H-axisH+4)+'" stroke="var(--line)" stroke-width="1"/>';
      var anchor = t.v===ticks[0].v ? "start" : (t.v===ticks[ticks.length-1].v ? "end" : "middle");
      s+='<text x="'+x+'" y="'+(H-6)+'" font-size="11.5" fill="var(--grey-2)" text-anchor="'+anchor+'">'+t.l+'</text>';
    });
    rows.forEach(function(r,i){
      var y=top+i*rowH, bw=Math.max(frac(r.value)*plotW,3);
      var tip=r.label+": "+r.display+" "+unit+" ("+r.maker+")";
      s+='<g tabindex="0" data-tip="'+esc(tip)+'" aria-label="'+esc(tip)+'">';
      s+='<text x="'+x0+'" y="'+(y+12)+'" font-size="12.5" font-weight="700" fill="var(--ink)">'+esc(r.label)+'</text>';
      s+='<text x="'+x1+'" y="'+(y+12)+'" font-size="12.5" font-weight="700" fill="var(--ink-2)" text-anchor="end">'+esc(r.display)+'</text>';
      s+='<rect x="'+x0+'" y="'+(y+18)+'" width="'+plotW+'" height="11" rx="5.5" fill="var(--track)"/>';
      s+='<rect class="bar" x="'+x0+'" y="'+(y+18)+'" width="'+bw.toFixed(1)+'" height="11" rx="5.5" fill="'+r.color+'"/>';
      s+='</g>';
    });
    return s+'</svg>';
  }
  function kvPlot(){
    var W=400,H=216,x0=44,x1=388,yTop=26,yBot=182,maxGB=150;
    function X(i){ return x0+i*(x1-x0)/(KV_POINTS.length-1); }
    function Y(gb){ return yBot-(gb/maxGB)*(yBot-yTop); }
    var s='<svg viewBox="0 0 '+W+' '+H+'" role="group" aria-label="Schematic KV-cache memory in gigabytes against context length">';
    [0,50,100,150].forEach(function(g){
      s+='<line x1="'+x0+'" y1="'+Y(g)+'" x2="'+x1+'" y2="'+Y(g)+'" stroke="var(--line)"/>';
      s+='<text x="'+(x0-6)+'" y="'+(Y(g)+3.5)+'" font-size="11.5" fill="var(--grey-2)" text-anchor="end">'+g+'</text>';
    });
    s+='<text x="'+x0+'" y="13" font-size="11.5" fill="var(--grey-2)">KV cache · GB per sequence</text>';
    var pts=KV_POINTS.map(function(p,i){ return X(i).toFixed(1)+","+Y(p.gb).toFixed(1); }).join(" ");
    s+='<polyline points="'+pts+'" fill="none" stroke="#76b900" stroke-width="2.5" stroke-linejoin="round"/>';
    KV_POINTS.forEach(function(p,i){
      var gb=p.gb<10 ? p.gb.toFixed(1) : Math.round(p.gb);
      var tip=p.label+" context, about "+gb+" GB of KV cache per sequence (schematic: 32-layer GQA, 8 KV heads, head dim 128, FP16)";
      s+='<g tabindex="0" data-tip="'+esc(tip)+'" aria-label="'+esc(tip)+'">';
      s+='<circle cx="'+X(i)+'" cy="'+Y(p.gb)+'" r="5" fill="var(--paper)" stroke="var(--active-text)" stroke-width="2.5"/>';
      s+='<text x="'+X(i)+'" y="'+(Y(p.gb)-11)+'" font-size="12.5" font-weight="700" fill="var(--ink)" text-anchor="middle">'+gb+' GB</text>';
      s+='<text x="'+X(i)+'" y="'+(yBot+18)+'" font-size="11.5" fill="var(--grey-2)" text-anchor="middle">'+p.label+'</text>';
      s+='</g>';
    });
    s+='<text x="'+x1+'" y="'+(H-2)+'" font-size="11.5" fill="var(--grey-2)" text-anchor="end">context length (log scale)</text>';
    return s+'</svg>';
  }
  function lossPlot(){
    var W=400,H=204,x0=42,x1=390,yTop=18,yBot=172;
    var pts=[[0,2.9],[60,2.2],[130,1.7],[220,1.38],[330,1.18],[500,1.06],[700,0.99],[900,0.95]];
    function X(v){ return x0+v/900*(x1-x0); }
    function Y(v){ return yBot-(v/3.2)*(yBot-yTop); }
    var s='<svg viewBox="0 0 '+W+' '+H+'" role="group" font-size="10" aria-label="Illustrative training loss curve descending over steps, with checkpoints">';
    [0,1,2,3].forEach(function(g){
      s+='<line x1="'+x0+'" y1="'+Y(g)+'" x2="'+x1+'" y2="'+Y(g)+'" stroke="var(--line)"/>';
      s+='<text x="'+(x0-6)+'" y="'+(Y(g)+3.5)+'" fill="var(--grey-2)" text-anchor="end">'+g.toFixed(1)+'</text>';
    });
    s+='<text x="'+x0+'" y="12" fill="var(--grey-2)">training loss (illustrative)</text>';
    var line=pts.map(function(p){ return X(p[0]).toFixed(1)+","+Y(p[1]).toFixed(1); }).join(" ");
    s+='<polyline points="'+line+'" fill="none" stroke="var(--chart-blue)" stroke-width="2.5" stroke-linejoin="round"/>';
    [[130,"ckpt-130"],[500,"ckpt-500"],[900,"ckpt-900 · eval"]].forEach(function(c){
      var p=pts.filter(function(q){ return q[0]===c[0]; })[0];
      var tip=c[1]+": checkpoint saved, then evaluated before anything ships (illustrative curve)";
      s+='<g tabindex="0" data-tip="'+esc(tip)+'" aria-label="'+esc(tip)+'">';
      s+='<circle cx="'+X(p[0])+'" cy="'+Y(p[1])+'" r="5" fill="var(--paper)" stroke="var(--chart-blue)" stroke-width="2.5"/>';
      s+='<text x="'+X(p[0])+'" y="'+(Y(p[1])-11)+'" font-weight="700" fill="var(--ink)" text-anchor="'+(c[0]===900?"end":"middle")+'">'+c[1]+'</text>';
      s+='</g>';
    });
    s+='<text x="'+x1+'" y="'+(H-4)+'" fill="var(--grey-2)" text-anchor="end">training steps</text>';
    return s+'</svg>';
  }
  function cpHead(title){
    return '<div class="cp-head"><h3><span class="cp-sloth" aria-hidden="true">🦥</span> '+title+'</h3></div>';
  }
  var LEVERS = [
    {id:"kv", name:"KV cache", read:"<b>KV cache</b>: past keys/values are kept, not recomputed, so decode pays for one token at a time. The cost is memory: see plot C. 🦥 keeps the cache warm."},
    {id:"quant", name:"Quantisation", read:"<b>Quantisation</b>: weights (and often the KV cache) at INT8/FP8 instead of FP16: roughly half the memory, more sequences per GPU, quality checked by eval before it ships."},
    {id:"batch", name:"Continuous batching", read:"<b>Continuous batching</b>: sequences join and leave the batch every step instead of waiting for the slowest one. Throughput up, tail latency watched like a hawk. 🦥🦥🦥"},
    {id:"spec", name:"Speculative decoding", read:"<b>Speculative decoding</b>: a small draft model proposes several tokens, the big model verifies them in one pass. Same outputs, fewer expensive steps when the draft is good."},
    {id:"prefix", name:"Prefix caching", read:"<b>Prefix caching</b>: shared system prompts and retrieved context are computed once and reused across requests. The harness's fixed overhead stops being per-request rent."}
  ];
  /* Agentic span run, the ORIGINAL Langfuse-style trace, restored
     as it was before the span runs were removed: full header,
     Tree/Timeline, search, Scores/Metrics toggles, nested foldable
     observations, scan sweep, tooltip detail. Not the trimmed
     rewrite with renamed observations. */
  var OBS = [
    {id:"root", type:"AGENT", name:"agent_run", sloth:"🦥", start:0, dur:688, tokens:"2,332", cost:"$0.0041", score:"0.94",
     input:'{ "intent": "agentic", "query": "Answer with cited evidence" }',
     output:'{ "headline": "Agent harnesses that survive production.", "citations": [1, 2, 3] }', children:[
      {id:"assign", type:"SPAN", name:"assign_swarm", sloth:"🦥🦥", start:0, dur:38, tokens:"·", cost:"·", score:"·",
       input:"task + tool registry", output:"5 sloths assigned · budget set before a token is spent"},
      {id:"retrieve", type:"RETRIEVER", name:"retrieve", sloth:"🦥📄", start:42, dur:192, tokens:"18", cost:"$0.0001", score:"·",
       input:"planned query · top-k 40", output:"40 candidates with provenance attached", children:[
        {id:"embed", type:"EMBEDDING", name:"embed_query", sloth:"🦥🧬", start:46, dur:28, tokens:"18", cost:"$0.0001", score:"·",
         input:"query text", output:"vector · representation is a modelling decision"},
        {id:"search", type:"TOOL", name:"vector_search", sloth:"🦥🔍", start:78, dur:150, tokens:"·", cost:"·", score:"·",
         input:"query vector · hybrid dense + sparse", output:"40 candidates, provenance kept"}
      ]},
      {id:"rerank", type:"SPAN", name:"rerank", sloth:"🦥⚖️", start:238, dur:64, tokens:"·", cost:"·", score:"0.91",
       input:"40 candidates", output:"top 6 · relevance scored, citations attached"},
      {id:"generate", type:"GENERATION", name:"generate", sub:"sloth-70b", sloth:"🦥💬", start:306, dur:262, tokens:"2,314", cost:"$0.0039", score:"·",
       input:"evidence [1–3] + working state · 1,986 tok in", output:"draft with citations kept attached · 328 tok out"},
      {id:"cite", type:"TOOL", name:"cite", sloth:"🦥🔗", start:572, dur:44, tokens:"·", cost:"$0.0001", score:"1.00",
       input:"draft + sources", output:"every claim cited ✓ · nothing uncited ships"},
      {id:"evaluate", type:"EVALUATOR", name:"evaluate", sloth:"🦥🎯", start:620, dur:68, tokens:"·", cost:"·", score:"0.94",
       input:"answer + golden set", output:"faithfulness 0.94 · pass ✓"}
    ]}
  ];
  var OBS_FLAT = [];
  (function flatten(list, depth, ancestors){
    list.forEach(function(o){
      OBS_FLAT.push({o:o, depth:depth, ancestors:ancestors});
      if(o.children) flatten(o.children, depth+1, ancestors.concat(o.id));
    });
  })(OBS, 0, []);
  function obsBadge(type){
    return '<span class="obs-badge b-'+type.toLowerCase()+'">'+type+'</span>';
  }
  function obsMetrics(o){
    function cell(cls, v){ return '<span class="'+cls+(v==="·"?" om-blank":"")+'">'+v+'</span>'; }
    return '<span class="obs-metrics">'+cell("om-dur", o.dur+"ms")+cell("om-tok", o.tokens==="·"?"·":o.tokens+" tok")+
      cell("om-cost", o.cost)+cell("om-score", o.score==="·"?"·":o.score+" ✓")+'</span>';
  }
  function obsLabel(o){
    return (o.sloth?'<span class="obs-sloth" aria-hidden="true">'+o.sloth+'</span> ':'')+esc(o.name)+
      (o.sub?' <span class="obs-sub">· '+esc(o.sub)+'</span>':'');
  }
  function spanTrace(){
    var total = OBS[0].dur, idx = 0;
    var tree = OBS_FLAT.map(function(f){
      var o = f.o, kids = !!(o.children && o.children.length);
      return '<div class="obs-row" data-obs="'+o.id+'" data-ancestors="'+f.ancestors.join(" ")+'" tabindex="0" '+
        'style="--depth:'+f.depth+';animation-delay:'+(idx++*55)+'ms" '+
        'aria-label="'+o.type+' '+esc(o.name)+', '+o.dur+' milliseconds. Activate for detail.">'+
        '<span class="obs-guides" aria-hidden="true"></span>'+
        (kids
          ? '<button type="button" class="obs-chev" data-fold="'+o.id+'" aria-expanded="true" aria-label="Fold '+esc(o.name)+' children">−</button>'
          : '<span class="obs-chev leaf" aria-hidden="true"></span>')+
        obsBadge(o.type)+'<span class="obs-name">'+obsLabel(o)+'</span>'+obsMetrics(o)+'</div>';
    }).join("");
    var timeline = OBS_FLAT.slice().sort(function(a,b){ return a.o.start-b.o.start; }).map(function(f, i){
      var o = f.o;
      var left = (o.start/total*100).toFixed(1), width = Math.max(o.dur/total*100, 1.2).toFixed(1);
      var colors = {AGENT:"#8b5cf6",SPAN:"#64748b",RETRIEVER:"#3b82f6",EMBEDDING:"#06b6d4",TOOL:"#f59e0b",GENERATION:"#d946ef",EVALUATOR:"#f43f5e"};
      return '<div class="obs-row tl-row" data-obs="'+o.id+'" tabindex="0" style="animation-delay:'+(i*55)+'ms" '+
        'aria-label="'+o.type+' '+esc(o.name)+', starts at '+o.start+' milliseconds, lasts '+o.dur+' milliseconds. Activate for detail.">'+
        '<span class="tl-label">'+obsBadge(o.type)+'<span class="obs-name">'+obsLabel(o)+'</span></span>'+
        '<span class="tl-track" aria-hidden="true"><span class="tl-bar" style="left:'+left+'%;width:'+width+'%;background:'+colors[o.type]+'"></span></span>'+
        '<span class="tl-dur">'+o.dur+'ms</span></div>';
    }).join("");
    return '<div class="trace-card" id="spanTrace">'+
      '<div class="trace-head"><span class="trace-title">agent_run.agentic 🦥</span>'+
      '<span class="trace-metrics"><span>latency <b>688ms</b></span><span>tokens <b>2,332</b></span>'+
      '<span>cost <b>$0.0041</b></span><span>score <span class="tm-score">0.94 ✓</span></span></span></div>'+
      '<div class="trace-tools"><span class="view-seg" role="group" aria-label="Trace view">'+
      '<button type="button" data-trace-view="tree" aria-pressed="true">Tree</button>'+
      '<button type="button" data-trace-view="timeline" aria-pressed="false">Timeline</button></span>'+
      '<span class="col-toggles" role="group" aria-label="Observation columns">'+
      '<button type="button" data-trace-toggle="scores" aria-pressed="true">Scores</button>'+
      '<button type="button" data-trace-toggle="metrics" aria-pressed="true">Metrics</button></span>'+
      '<label class="obs-search"><span aria-hidden="true">⌕</span>'+
      '<input type="search" id="obsSearch" placeholder="Search observations…" aria-label="Search observations" autocomplete="off"></label></div>'+
      '<div class="trace-body"><div class="scan-line" aria-hidden="true"><span>🦥</span></div>'+
      '<div class="obs-list" id="obsTree" role="group" aria-label="Observation tree">'+tree+'</div>'+
      '<div class="obs-list" id="obsTimeline" role="group" aria-label="Observation timeline" hidden>'+timeline+'</div></div>'+
      '<div class="trace-foot"><span><b>'+OBS_FLAT.length+' observations</b> · <span id="obsShown">'+OBS_FLAT.length+' shown</span></span>'+
      '</div></div>';
  }
  var PANELS = {
    agentic: function(){
      return spanTrace();
    },
    inference: function(){
      return cpHead("Context and memory, state of the art, Dec 2026")+
      '<div class="plot-grid">'+
        '<div class="plot-card"><h4>A · Advertised context window</h4>'+
        '<p class="plot-sub">tokens · log scale</p>'+
        barPlot(CTX_ROWS,"log","tokens advertised context")+
        '<p class="cp-src">makers’ docs via <a href="'+ELVEX+'">Elvex</a> · Dec 2026</p></div>'+
        '<div class="plot-card"><h4>B · Memory quality at length</h4>'+
        '<p class="plot-sub">GraphWalks 256K to 1M · % correct</p>'+
        barPlot(MEM_ROWS,"linear","percent on GraphWalks 256K to 1M")+
        '<div class="plot-legend"><span><i style="background:#009E73"></i>Google</span><span><i style="background:#E69F00"></i>competitors, Google-scored</span></div>'+
        '<p class="cp-src">Google GraphWalks via <a href="'+ELVEX+'">Elvex</a> · vendor-reported</p></div>'+
        '<div class="plot-card"><h4>C · Why memory is the constraint</h4>'+
        kvPlot()+
        '<p class="cp-src">schematic · 32-layer GQA · 8 KV heads · FP16 KV</p></div>'+
        '<div class="plot-card"><h4>Serving levers 🦥⚙️</h4>'+
        '<div class="lever-grid" style="margin-top:12px;grid-template-columns:1fr 1fr">'+
        LEVERS.map(function(l,i){
          return '<button type="button" class="lever" data-lever="'+l.id+'" data-tip="'+esc(l.read.replace(/<[^>]+>/g,""))+'" aria-pressed="'+(i===0)+'"><span class="lv-name">'+l.name+'</span><span class="lv-state">'+(i===0?"engaged":"standby")+'</span></button>';
        }).join("")+
        '</div></div>'+
      '</div>';
    },
    training: function(){
      return cpHead("Training run: loss, checkpoints, adapters")+
      '<div class="viz-grid">'+
        '<div class="plot-card"><h4>Loss curve &amp; checkpoints</h4>'+
        '<p class="plot-sub">illustrative shape</p>'+lossPlot()+'</div>'+
        '<div class="plot-card"><h4>QLoRA: train the delta</h4>'+
        '<p class="plot-sub">schematic, not to scale</p>'+
        '<div class="adapter-bars">'+
        '<div class="adapter-row">base model · frozen, quantised<div class="ab-track"><div class="ab-fill" style="width:100%;background:#94a3b8"></div></div></div>'+
        '<div class="adapter-row">LoRA adapter · the only trainable part 🦥🏋️<div class="ab-track"><div class="ab-fill" style="width:3%;background:#76b900"></div></div></div>'+
        '</div></div>'+
      '</div>';
    },
    pipelines: function(){
      return cpHead("Pipeline flow: drag the nodes, the sloths ride along")+
      '<div class="flow-canvas" id="flowCanvas">'+
        '<div class="flow-toolbar">'+
          '<span class="ft-dots" aria-hidden="true"><i></i><i></i><i></i></span>'+
          '<span class="ft-title">pipeline.flow</span>'+
          '<span class="ft-live"><i aria-hidden="true"></i>live</span>'+
          '<span class="ft-tools">'+
            '<button type="button" id="flowZoomOut" aria-label="Zoom canvas out">\u2212</button>'+
            '<span class="ft-zoom" id="flowZoomLabel">100%</span>'+
            '<button type="button" id="flowZoomIn" aria-label="Zoom canvas in">+</button>'+
            '<button type="button" id="flowFit" aria-label="Fit whole pipeline in view">fit</button>'+
          '</span>'+
        '</div>'+
        '<div class="flow-viewport" id="flowViewport" role="group" aria-label="Pipeline node canvas. Drag the background to pan, drag a node to move it, or use the stage list below.">'+
          '<div class="flow-world" id="flowWorld">'+
            '<svg class="flow-edges" id="flowEdges" aria-hidden="true" focusable="false">'+
              '<defs><marker id="flowArrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--grey-2)"/></marker></defs>'+
            '</svg>'+
            FLOW_NODES.map(function(n){
              return '<div class="flow-node" data-node="'+n.id+'" tabindex="0" role="button" '+
                'aria-label="'+n.title+' node: '+n.sub+'. '+n.metric+'. Drag, or use arrow keys to move.">'+
                '<span class="fn-port fn-in" aria-hidden="true"></span><span class="fn-port fn-out" aria-hidden="true"></span>'+
                '<div class="fn-head"><span class="fn-sloth" aria-hidden="true">'+n.sloth+'</span>'+
                '<span class="fn-title">'+n.title+'</span>'+
                '<span class="fn-status'+(n.busy?" busy":"")+'" aria-hidden="true"></span></div>'+
                '<p class="fn-metric">'+n.metric+'</p></div>';
            }).join("")+
          '</div>'+
          '<div class="flow-minimap" id="flowMinimap" aria-hidden="true"></div>'+
        '</div>'+
      '</div>'+
      '<details class="canvas-fallback"><summary>Stage list (text version)</summary><ol>'+
        FLOW_NODES.map(function(n){
          return '<li><b>'+n.title+'</b>: '+n.sub+' <span>'+n.metric+'</span></li>';
        }).join("")+
      '</ol></details>'+
      '<p class="cp-note">Axon, <a href="'+websites.neurochecklists+'">NeuroChecklists</a>: <b>70,000+ records</b>, cited answers in under 2.5 seconds. Per-node rates are illustrative.</p>';
    },
    evaluation: function(){
      function mini(title, heights, hot, read){
        return '<div class="mini-card"><h5>'+title+'</h5><div class="mini-bars" aria-hidden="true">'+
          heights.map(function(h,i){ return '<i class="'+(i===hot?"hot":"")+'" style="height:'+h+'%"></i>'; }).join("")+
          '</div><p class="mini-read">'+read+'</p></div>';
      }
      return cpHead("Eval gate: score, latency, cost per run")+
      '<div class="mini-grid">'+
      mini("Score",[42,55,61,74,83,94],5,"faithfulness · citations 🦥🔍")+
      mini("Latency",[88,76,69,58,47,39],5,"ms / request")+
      mini("Cost",[80,71,63,55,46,38],5,"tokens · $ / run")+
      '</div>'+
      '<div class="gate-row"><span class="gate">eval gate · pass ✓</span>'+
      '<span class="gate dim">golden set</span><span class="gate dim">regression check</span>'+
      '<span class="gate dim">observability · traces + scores</span></div>'+
      '';
    }
  };
  function renderPanel(key){
    flowController.abort();
    flowController = new AbortController();
    flowApi = null;
    var el=$("clusterPanel");
    el.innerHTML='<div class="cp-inner">'+PANELS[key]()+'</div>';
    el.scrollTop=0; /* tall panels scroll internally; start at the top */
    el.classList.remove("stream"); void el.offsetWidth; el.classList.add("stream");
    el.setAttribute("aria-label", INTENTS[key].label+" panel");
    tooltipEl.dataset.cluster = key;
    if(key==="pipelines") initCanvas();
  }
  /* plot tooltips + lever controls (delegated; panel re-renders per cluster) */
  var panelEl=$("clusterPanel");
  listen(panelEl, "scroll", function(){ if(tooltipFor) hideTooltip(); }, {passive:true});
  function showPlotTip(el){
    tooltipFor="plot"; tooltipPinned=false;
    tooltipEl.innerHTML='<div class="tt-sum" style="margin-top:0">'+esc(el.getAttribute("data-tip"))+'</div>';
    tooltipEl.hidden=false;
    tooltipEl.style.left="0px"; tooltipEl.style.top="0px";
    var rect=el.getBoundingClientRect(), tw=tooltipEl.offsetWidth, th=tooltipEl.offsetHeight;
    var left=Math.max(12, Math.min(rect.left, window.innerWidth-tw-12));
    var top=rect.bottom+8;
    if(top+th>window.innerHeight-12) top=rect.top-th-8;
    top=Math.max(12, Math.min(top, window.innerHeight-th-12));
    tooltipEl.style.left=left+"px"; tooltipEl.style.top=top+"px";
  }
  listen(panelEl, "mouseover", function(e){
    var t=e.target.closest ? e.target.closest("[data-tip]") : null;
    if(t) showPlotTip(t);
  });
  listen(panelEl, "mouseleave", function(){ if(tooltipFor==="plot") hideTooltip(); });
  listen(panelEl, "focusin", function(e){
    var t=e.target.closest ? e.target.closest("[data-tip]") : null;
    if(t) showPlotTip(t);
  });
  listen(panelEl, "click", function(e){
    var lever=e.target.closest ? e.target.closest("[data-lever]") : null;
    if(lever){
      panelEl.querySelectorAll("[data-lever]").forEach(function(b){
        var on=b===lever;
        b.setAttribute("aria-pressed", on?"true":"false");
        b.querySelector(".lv-state").textContent=on?"engaged":"standby";
      });
      return;
    }
    var t=e.target.closest ? e.target.closest("[data-tip]") : null;
    if(t) showPlotTip(t);
  });

  /* ---------- agentic span trace: fold, views, search, tooltip ----------
     Only the Agentic panel renders #spanTrace; every handler below
     no-ops on the other four clusters, which stay span-free. */
  function obsById(id){
    var found = OBS_FLAT.filter(function(f){ return f.o.id === id; })[0];
    return found ? found.o : null;
  }
  function showObsTip(row, pin){
    var o = obsById(row.getAttribute("data-obs"));
    if(!o) return;
    tooltipFor = "obs:" + o.id; tooltipPinned = !!pin;
    function kv(k, v){ return '<span><span class="tt-k">'+k+'</span><span class="tt-v">'+v+'</span></span>'; }
    tooltipEl.innerHTML =
      '<div class="tt-head">'+obsBadge(o.type)+'<span class="tt-name">'+esc(o.name)+(o.sloth?' '+o.sloth:'')+'</span></div>'+
      '<div class="tt-grid">'+kv("latency", o.dur+"ms")+kv("start", "+"+o.start+"ms")+kv("tokens", o.tokens)+
      kv("cost", o.cost)+kv("score", o.score==="·"?"·":o.score+" ✓")+kv("status", "done")+'</div>'+
      '<div class="tt-io"><span class="tt-k">in&nbsp;&nbsp;</span>'+esc(o.input)+'<br>'+
      '<span class="tt-k">out&nbsp;</span>'+esc(o.output)+'</div>';
    tooltipEl.hidden = false;
    tooltipEl.style.left = "0px"; tooltipEl.style.top = "0px";
    var rect = row.getBoundingClientRect(), tw = tooltipEl.offsetWidth, th = tooltipEl.offsetHeight;
    var left = Math.max(12, Math.min(rect.left + 24, window.innerWidth - tw - 12));
    var top = rect.bottom + 8;
    if(top + th > window.innerHeight - 12) top = rect.top - th - 8;
    top = Math.max(12, Math.min(top, window.innerHeight - th - 12));
    tooltipEl.style.left = left + "px"; tooltipEl.style.top = top + "px";
  }
  listen(panelEl, "mouseover", function(e){
    var row = e.target.closest ? e.target.closest("[data-obs]") : null;
    if(row && !tooltipPinned) showObsTip(row, false);
  });
  listen(panelEl, "mouseleave", function(){
    if(tooltipFor && tooltipFor.indexOf("obs:") === 0 && !tooltipPinned) hideTooltip();
  });
  listen(panelEl, "focusin", function(e){
    var row = e.target.closest ? e.target.closest("[data-obs]") : null;
    if(row && e.target === row) showObsTip(row, false);
  });
  listen(panelEl, "focusout", function(e){
    var row = e.target.closest ? e.target.closest("[data-obs]") : null;
    if(row && !tooltipPinned && !(e.relatedTarget && row.contains(e.relatedTarget))) hideTooltip();
  });
  listen(panelEl, "click", function(e){
    var fold = e.target.closest ? e.target.closest("[data-fold]") : null;
    if(fold){
      var open = fold.getAttribute("aria-expanded") !== "true";
      fold.setAttribute("aria-expanded", open ? "true" : "false");
      fold.textContent = open ? "−" : "+";
      fold.setAttribute("aria-label", (open ? "Fold " : "Unfold ") + fold.getAttribute("aria-label").replace(/^(Fold|Unfold) /, ""));
      var collapsed = {};
      panelEl.querySelectorAll("[data-fold][aria-expanded='false']").forEach(function(b){
        collapsed[b.getAttribute("data-fold")] = true;
      });
      panelEl.querySelectorAll("#obsTree [data-obs]").forEach(function(row){
        var anc = (row.getAttribute("data-ancestors") || "").split(" ").filter(Boolean);
        row.classList.toggle("folded", anc.some(function(a){ return collapsed[a]; }));
      });
      requestAnimationFrame(drawWires);
      return;
    }
    var colToggle = e.target.closest ? e.target.closest("[data-trace-toggle]") : null;
    if(colToggle){
      var on = colToggle.getAttribute("aria-pressed") !== "true";
      colToggle.setAttribute("aria-pressed", on ? "true" : "false");
      var card = $("spanTrace");
      if(card) card.classList.toggle("hide-" + colToggle.getAttribute("data-trace-toggle"), !on);
      requestAnimationFrame(drawWires);
      return;
    }
    var view = e.target.closest ? e.target.closest("[data-trace-view]") : null;
    if(view){
      var tl = view.getAttribute("data-trace-view") === "timeline";
      panelEl.querySelectorAll("[data-trace-view]").forEach(function(b){
        b.setAttribute("aria-pressed", b === view ? "true" : "false");
      });
      var tree = $("obsTree"), timeline = $("obsTimeline");
      if(tree) tree.hidden = tl;
      if(timeline) timeline.hidden = !tl;
      var scan = panelEl.querySelector(".scan-line");
      if(scan){ scan.style.animation = "none"; void scan.offsetWidth; scan.style.animation = ""; }
      hideTooltip();
      requestAnimationFrame(drawWires);
      return;
    }
    var row = e.target.closest ? e.target.closest("[data-obs]") : null;
    if(row){
      if(tooltipPinned && tooltipFor === "obs:" + row.getAttribute("data-obs")) hideTooltip();
      else showObsTip(row, true);
    }
  });
  listen(panelEl, "keydown", function(e){
    var row = e.target.closest ? e.target.closest("[data-obs]") : null;
    if(row && e.target === row && (e.key === "Enter" || e.key === " ")){
      e.preventDefault();
      if(tooltipPinned && tooltipFor === "obs:" + row.getAttribute("data-obs")) hideTooltip();
      else showObsTip(row, true);
    }
  });
  listen(panelEl, "input", function(e){
    if(e.target.id !== "obsSearch") return;
    var q = e.target.value.trim().toLowerCase(), shown = 0;
    OBS_FLAT.forEach(function(f){
      var o = f.o;
      var hit = !q || (o.type + " " + o.name + " " + (o.sub || "")).toLowerCase().indexOf(q) !== -1;
      if(hit) shown++;
      panelEl.querySelectorAll('[data-obs="' + o.id + '"]').forEach(function(row){
        row.classList.toggle("dim", !hit);
      });
    });
    var label = $("obsShown");
    if(label) label.textContent = q ? shown + " matching" : OBS_FLAT.length + " shown";
  });

  /* ---------- overflowing cables: rack -> active panel ----------
     A messy bundle spills out of the chassis: one cable per cluster
     (the active unit's lights NVIDIA green, pulses travelling along
     it) plus loose cables dangling past the rack edge with plugs.
     Geometry is measured live, so it tracks the sticky rack, resize
     and the stacked mobile layout (cables spill from the rack's
     bottom edge down into the panel instead). */
  var WIRE_COLORS = { agentic:"#64748b", inference:"#d97706", training:"#7c3aed",
                      pipelines:"#0891b2", evaluation:"#e11d48" };
  var WIRE_WIDTHS = { agentic:3.4, inference:4.2, training:3, pipelines:3.8, evaluation:2.8 };
  var WIRE_SAG = [30,-16,42,-26,20];
  var LOOSE = [
    {side:"right", at:.14, dx:58, dy:168, color:"#334155", w:3.6},
    {side:"right", at:.52, dx:36, dy:232, color:"#b45309", w:2.8},
    {side:"right", at:.86, dx:66, dy:118, color:"#0f766e", w:3.2},
    {side:"bottom", at:.24, dx:-34, dy:132, color:"#475569", w:3},
    {side:"bottom", at:.68, dx:52, dy:104, color:"#9f1239", w:2.6}
  ];
  var wirePaths = {}, wirePulses = {}, wirePlugs = {}, loosePaths = [], loosePlugs = [];
  var SVGNS = "http://www.w3.org/2000/svg";
  function svgEl(name, attrs){
    var el = document.createElementNS(SVGNS, name);
    for(var k in attrs) el.setAttribute(k, attrs[k]);
    return el;
  }
  function buildWires(){
    var svg = $("wires");
    if(!svg || svg.childNodes.length) return;
    LOOSE.forEach(function(l){
      var p = svgEl("path", {"class":"wire loose", stroke:l.color, "stroke-width":l.w});
      svg.appendChild(p); loosePaths.push(p);
      var plug = svgEl("circle", {"class":"wire-plug", r:4.6, stroke:l.color});
      svg.appendChild(plug); loosePlugs.push(plug);
    });
    ORDER.forEach(function(k){
      var p = svgEl("path", {"class":"wire", stroke:WIRE_COLORS[k], "stroke-width":WIRE_WIDTHS[k]});
      svg.appendChild(p); wirePaths[k] = p;
      var pulse = svgEl("path", {"class":"wire-pulse"});
      svg.appendChild(pulse); wirePulses[k] = pulse;
      wirePlugs[k] = [svgEl("circle", {"class":"wire-plug", r:4.8, stroke:WIRE_COLORS[k]}),
                      svgEl("circle", {"class":"wire-plug", r:4.8, stroke:WIRE_COLORS[k]})];
      svg.appendChild(wirePlugs[k][0]); svg.appendChild(wirePlugs[k][1]);
    });
  }
  function setActiveWire(key){
    buildWires();
    ORDER.forEach(function(k){
      var on = k === key;
      if(wirePaths[k]) wirePaths[k].classList.toggle("active", on);
      if(wirePulses[k]) wirePulses[k].classList.toggle("on", on && !RM);
      if(wirePlugs[k]) wirePlugs[k].forEach(function(pl){
        pl.setAttribute("stroke", on ? "#76b900" : WIRE_COLORS[k]);
      });
    });
  }
  function drawWires(){
    var svg = $("wires"), grid = $("machineGrid");
    if(!svg || !grid) return;
    buildWires();
    var G = grid.getBoundingClientRect();
    if(G.width < 10) return;
    svg.setAttribute("viewBox", "0 0 " + G.width + " " + G.height);
    var rack = $("cluster").querySelector(".rack").getBoundingClientRect();
    var evidence = $("evidence").getBoundingClientRect();
    var panel = $("clusterPanel").getBoundingClientRect();
    var stacked = evidence.top > rack.bottom - 12;
    ORDER.forEach(function(k, idx){
      var sx, sy, ex, ey, d;
      if(stacked){
        sx = rack.left - G.left + rack.width * (0.15 + idx * 0.175);
        sy = rack.bottom - G.top - 2;
        ex = evidence.left - G.left + evidence.width * (0.13 + idx * 0.185);
        ey = evidence.top - G.top + 3;
        var bow = (idx - 2) * 26;
        d = "M" + sx + " " + sy + " C" + (sx + bow) + " " + (sy + 36) + ", " +
            (ex - bow) + " " + (ey - 36) + ", " + ex + " " + ey;
      } else {
        var gpu = gpuBtns[k].getBoundingClientRect();
        sx = rack.right - G.left - 2;
        sy = gpu.top - G.top + gpu.height / 2;
        ex = evidence.left - G.left + 3;
        ey = panel.top - G.top + 36 + idx * 17;
        var sag = WIRE_SAG[idx];
        d = "M" + sx + " " + sy + " C" + (sx + 44) + " " + (sy + sag) + ", " +
            (ex - 44) + " " + (ey + sag * 0.7) + ", " + ex + " " + ey;
      }
      wirePaths[k].setAttribute("d", d);
      wirePulses[k].setAttribute("d", d);
      wirePlugs[k][0].setAttribute("cx", sx); wirePlugs[k][0].setAttribute("cy", sy);
      wirePlugs[k][1].setAttribute("cx", ex); wirePlugs[k][1].setAttribute("cy", ey);
    });
    LOOSE.forEach(function(l, i){
      var sx, sy, ex, ey, d;
      if(stacked){
        sx = rack.left - G.left + rack.width * (0.08 + i * 0.21);
        sy = rack.bottom - G.top - 2;
        ex = sx + l.dx * 0.7;
        ey = Math.min(sy + 30 + (i % 3) * 9, evidence.top - G.top - 6);
        d = "M" + sx + " " + sy + " C" + (sx + l.dx) + " " + (sy + 26) + ", " +
            (ex - l.dx * 0.6) + " " + (ey - 14) + ", " + ex + " " + ey;
      } else if(l.side === "right"){
        sx = rack.right - G.left - 2;
        sy = rack.top - G.top + rack.height * l.at;
        ex = sx + l.dx; ey = Math.min(sy + l.dy, G.height + 10);
        d = "M" + sx + " " + sy + " C" + (sx + l.dx + 34) + " " + (sy + l.dy * 0.28) + ", " +
            (ex - 46) + " " + (ey - l.dy * 0.3) + ", " + ex + " " + ey;
      } else {
        sx = rack.left - G.left + rack.width * l.at;
        sy = rack.bottom - G.top - 2;
        ex = sx + l.dx; ey = Math.min(sy + l.dy, G.height + 10);
        if(ey < sy + 24) ex = sx + l.dx * 2.2; /* no room below: spill sideways instead */
        d = "M" + sx + " " + sy + " C" + (sx + l.dx - 30) + " " + (sy + l.dy * 0.55) + ", " +
            (ex + 38) + " " + (ey - l.dy * 0.35) + ", " + ex + " " + ey;
      }
      loosePaths[i].setAttribute("d", d);
      loosePlugs[i].setAttribute("cx", ex); loosePlugs[i].setAttribute("cy", ey);
    });
  }
  var wireRaf = false;
  function queueWires(){
    if(wireRaf) return; wireRaf = true;
    requestAnimationFrame(function(){ wireRaf = false; drawWires(); });
  }
  listen(window, "scroll", queueWires, {passive:true});
  listen(window, "resize", function(){ queueWires(); if(flowApi) flowApi.onResize(); });
  listen(window, "load", drawWires);

  /* ---------- data pipelines: node-graph canvas ---------- */
  var FLOW_NODES = [
    {id:"sources", title:"Sources", sloth:"🦥📥", sub:"APIs · files · databases, three feeds on one node",
     metric:"3 feeds · live", wide:[16,44], narrow:[12,14]},
    {id:"ingest", title:"Ingest", sloth:"🦥📦", sub:"Collect every record, keep its provenance attached",
     metric:"1,240 rec/min · 38ms", wide:[204,44], narrow:[186,14]},
    {id:"clean", title:"Clean", sloth:"🦥🧹", sub:"Dedupe, normalise, drop the junk before it spreads",
     metric:"1,198 rec/min · 22ms", wide:[392,44], narrow:[186,114]},
    {id:"chunk", title:"Chunk", sloth:"🦥✂️", sub:"Split for retrieval, boundaries follow meaning",
     metric:"4,860 chunks/min · 41ms", wide:[580,44], narrow:[12,114]},
    {id:"embed", title:"Embed", sloth:"🦥🧬", sub:"Representation is a modelling decision, not a default",
     metric:"4,860 vec/min · 96ms", busy:true, wide:[580,208], narrow:[12,214]},
    {id:"index", title:"Vector index", sloth:"🦥🗄️", sub:"Hybrid dense + sparse, refreshed without downtime",
     metric:"query · 18ms", wide:[392,208], narrow:[186,214]},
    {id:"serve", title:"Serve", sloth:"🦥📄", sub:"Retrieve, rerank, cite, with sources attached",
     metric:"cited · <2.5s end to end", wide:[204,208], narrow:[186,314]}
  ];
  var FLOW_EDGES = [["sources","ingest"],["ingest","clean"],["clean","chunk"],
                    ["chunk","embed"],["embed","index"],["index","serve"]];
  var FLOW_WORLD = { wide:[760,312], narrow:[362,390] };
  var flowApi = null;
  function initCanvas(){
    var vp = $("flowViewport"), world = $("flowWorld"), svg = $("flowEdges"),
        mini = $("flowMinimap"), zoomLabel = $("flowZoomLabel");
    if(!vp || !world) { flowApi = null; return; }
    var nodeEls = {}, pos = {}, edgeEls = [], miniEls = {};
    FLOW_NODES.forEach(function(n){
      nodeEls[n.id] = world.querySelector('[data-node="' + n.id + '"]');
    });
    FLOW_EDGES.forEach(function(e, i){
      var base = svgEl("path", {"class":"flow-edge", "marker-end":"url(#flowArrow)"});
      svg.appendChild(base);
      var pulse = svgEl("path", {"class":"flow-edge-pulse"});
      pulse.style.animationDelay = (i * 0.14) + "s";
      svg.appendChild(pulse);
      edgeEls.push({from:e[0], to:e[1], base:base, pulse:pulse});
    });
    var miniView = document.createElement("div");
    miniView.className = "mm-view";
    FLOW_NODES.forEach(function(n){
      var m = document.createElement("div");
      m.className = "mm-node" + (n.id === "serve" ? " hot" : "");
      mini.appendChild(m); miniEls[n.id] = m;
    });
    mini.appendChild(miniView);

    var layout = vp.clientWidth < 560 ? "narrow" : "wide";
    var scale = 1, tx = 0, ty = 0;
    function worldSize(){ return FLOW_WORLD[layout]; }
    function place(){
      FLOW_NODES.forEach(function(n){
        if(!pos[n.id]) pos[n.id] = {x:n[layout][0], y:n[layout][1]};
        nodeEls[n.id].style.left = pos[n.id].x + "px";
        nodeEls[n.id].style.top = pos[n.id].y + "px";
      });
      var ws = worldSize();
      world.style.width = ws[0] + "px"; world.style.height = ws[1] + "px";
      svg.setAttribute("width", ws[0]); svg.setAttribute("height", ws[1]);
      svg.setAttribute("viewBox", "0 0 " + ws[0] + " " + ws[1]);
    }
    function port(id, side){
      var el = nodeEls[id], p = pos[id], w = el.offsetWidth, h = el.offsetHeight;
      if(side === "right") return [p.x + w, p.y + h / 2];
      if(side === "left") return [p.x, p.y + h / 2];
      if(side === "bottom") return [p.x + w / 2, p.y + h];
      return [p.x + w / 2, p.y];
    }
    function drawEdges(){
      edgeEls.forEach(function(e){
        var a = pos[e.from], b = pos[e.to], fromSide, toSide;
        if(b.x > a.x + 60){ fromSide = "right"; toSide = "left"; }
        else if(b.x < a.x - 60){ fromSide = "left"; toSide = "right"; }
        else if(b.y > a.y){ fromSide = "bottom"; toSide = "top"; }
        else { fromSide = "top"; toSide = "bottom"; }
        var p1 = port(e.from, fromSide), p2 = port(e.to, toSide), d;
        if(fromSide === "right" || fromSide === "left"){
          var dir = fromSide === "right" ? 1 : -1;
          var bend = Math.max(42, Math.abs(p2[0] - p1[0]) * 0.45);
          d = "M" + p1[0] + " " + p1[1] + " C" + (p1[0] + dir * bend) + " " + p1[1] + ", " +
              (p2[0] - dir * bend) + " " + p2[1] + ", " + p2[0] + " " + p2[1];
        } else {
          var vdir = fromSide === "bottom" ? 1 : -1;
          var vbend = Math.max(38, Math.abs(p2[1] - p1[1]) * 0.45);
          d = "M" + p1[0] + " " + p1[1] + " C" + p1[0] + " " + (p1[1] + vdir * vbend) + ", " +
              p2[0] + " " + (p2[1] - vdir * vbend) + ", " + p2[0] + " " + p2[1];
        }
        e.base.setAttribute("d", d);
        e.pulse.setAttribute("d", d);
      });
    }
    function drawMinimap(){
      var ws = worldSize(), ms = Math.min(104 / ws[0], 64 / ws[1]);
      var ox = (108 - ws[0] * ms) / 2, oy = (68 - ws[1] * ms) / 2;
      FLOW_NODES.forEach(function(n){
        var m = miniEls[n.id];
        m.style.left = (ox + pos[n.id].x * ms) + "px";
        m.style.top = (oy + pos[n.id].y * ms) + "px";
        m.style.width = Math.max(6, nodeEls[n.id].offsetWidth * ms) + "px";
        m.style.height = Math.max(4, nodeEls[n.id].offsetHeight * ms) + "px";
      });
      miniView.style.left = (ox + (-tx / scale) * ms) + "px";
      miniView.style.top = (oy + (-ty / scale) * ms) + "px";
      miniView.style.width = (vp.clientWidth / scale * ms) + "px";
      miniView.style.height = (vp.clientHeight / scale * ms) + "px";
    }
    function apply(){
      world.style.transform = "translate(" + tx + "px," + ty + "px) scale(" + scale + ")";
      zoomLabel.textContent = Math.round(scale * 100) + "%";
      drawMinimap();
    }
    function fit(){
      var ws = worldSize();
      scale = Math.min(vp.clientWidth / ws[0], vp.clientHeight / ws[1]) * 0.985;
      tx = (vp.clientWidth - ws[0] * scale) / 2;
      ty = (vp.clientHeight - ws[1] * scale) / 2;
      apply();
    }
    function zoom(factor){
      var cx = vp.clientWidth / 2, cy = vp.clientHeight / 2;
      var next = Math.max(0.3, Math.min(1.7, scale * factor));
      tx = cx - (cx - tx) * (next / scale);
      ty = cy - (cy - ty) * (next / scale);
      scale = next; apply();
    }
    listenFlow($("flowZoomIn"), "click", function(){ zoom(1.22); });
    listenFlow($("flowZoomOut"), "click", function(){ zoom(1 / 1.22); });
    listenFlow($("flowFit"), "click", fit);
    listenFlow(mini, "click", function(e){
      var r = mini.getBoundingClientRect(), ws = worldSize();
      var ms = Math.min(104 / ws[0], 64 / ws[1]);
      var wx = (e.clientX - r.left - (108 - ws[0] * ms) / 2) / ms;
      var wy = (e.clientY - r.top - (68 - ws[1] * ms) / 2) / ms;
      tx = vp.clientWidth / 2 - wx * scale;
      ty = vp.clientHeight / 2 - wy * scale;
      apply();
    });

    /* pan the canvas / drag nodes (touch keeps vertical page scroll) */
    var drag = null;
    listenFlow(vp, "pointerdown", function(e){
      if(e.button != null && e.button !== 0) return;
      var nodeEl = e.target.closest ? e.target.closest(".flow-node") : null;
      var r = vp.getBoundingClientRect();
      if(nodeEl){
        var id = nodeEl.getAttribute("data-node");
        drag = {kind:"node", id:id, el:nodeEl,
                dx:(e.clientX - r.left - tx) / scale - pos[id].x,
                dy:(e.clientY - r.top - ty) / scale - pos[id].y};
        nodeEl.classList.add("dragging");
      } else {
        drag = {kind:"pan", sx:e.clientX - tx, sy:e.clientY - ty};
        vp.classList.add("panning");
      }
      vp.setPointerCapture(e.pointerId);
    });
    listenFlow(vp, "pointermove", function(e){
      if(!drag) return;
      var r = vp.getBoundingClientRect();
      if(drag.kind === "pan"){
        tx = e.clientX - drag.sx; ty = e.clientY - drag.sy; apply();
      } else {
        pos[drag.id].x = (e.clientX - r.left - tx) / scale - drag.dx;
        pos[drag.id].y = (e.clientY - r.top - ty) / scale - drag.dy;
        drag.el.style.left = pos[drag.id].x + "px";
        drag.el.style.top = pos[drag.id].y + "px";
        drawEdges(); drawMinimap();
      }
    });
    function endDrag(){
      if(!drag) return;
      if(drag.el) drag.el.classList.remove("dragging");
      vp.classList.remove("panning");
      drag = null;
    }
    listenFlow(vp, "pointerup", endDrag);
    listenFlow(vp, "pointercancel", endDrag);
    listenFlow(vp, "keydown", function(e){
      var nodeEl = e.target.closest ? e.target.closest(".flow-node") : null;
      if(!nodeEl) return;
      var step = e.shiftKey ? 24 : 8, id = nodeEl.getAttribute("data-node"), used = true;
      if(e.key === "ArrowLeft") pos[id].x -= step;
      else if(e.key === "ArrowRight") pos[id].x += step;
      else if(e.key === "ArrowUp") pos[id].y -= step;
      else if(e.key === "ArrowDown") pos[id].y += step;
      else used = false;
      if(used){
        e.preventDefault();
        nodeEl.style.left = pos[id].x + "px";
        nodeEl.style.top = pos[id].y + "px";
        drawEdges(); drawMinimap();
      }
    });

    place(); drawEdges(); fit();
    flowApi = {
      onResize: function(){
        if(!document.body.contains(vp)){ flowApi = null; return; }
        var next = vp.clientWidth < 560 ? "narrow" : "wide";
        if(next !== layout){
          layout = next; pos = {}; place(); drawEdges(); fit();
        } else { drawMinimap(); }
      }
    };
  }

  function runIntent(key, fromUser){
    clearTimers();
    var token = ++runToken;
    $("tracePill").parentElement.dataset.cluster = key;
    current = key; running = true; runCount++;
    var runId = "run_" + String(runCount).padStart(3,"0");
    var intent = INTENTS[key];
    paintGpus(key);
    setActiveWire(key);
    $("pillRun").textContent = runId;
    $("pillRunId").textContent = runId + ' \u00b7 gpu("' + key + '")';
    $("pillCluster").textContent = intent.label;
    var pillStatus = $("pillStatus");
    pillStatus.textContent = "running \uD83E\uDDA5";
    pillStatus.className = "ps-v";
    $("evHead").textContent = intent.head;
    renderPanel(key);
    $("evStatus").textContent = "Spinning up: " + intent.label;
    hideTooltip();
    requestAnimationFrame(drawWires);
    later(drawWires, 640);
    var evidence = $("evidence");
    evidence.classList.add("working");
    evidence.style.setProperty("--progress","4%");

    /* lightweight run: the unit spins up, sloths work the stages,
       the cluster panel streams in (Agentic replays its span trace; other clusters panel-only) */
    var steps = [["retrieve",14,0],["rerank",48,420],["cite",82,840],["evaluate",96,1180]];
    steps.forEach(function(s){
      later(function(){
        if(token !== runToken) return;
        setStage(s[0]);
        evidence.style.setProperty("--progress", s[1] + "%");
      }, s[2]);
    });
    later(function(){
      if(token !== runToken) return;
      evidence.style.setProperty("--progress","100%");
      evidence.classList.remove("working");
      running = false;
      pillStatus.textContent = "complete \u2713";
      pillStatus.className = "ps-v ok";
      $("evStatus").textContent = intent.label + ": " + intent.head;
    }, 1440);


    if(fromUser){
      var rect = evidence.getBoundingClientRect();
      if(rect.top > window.innerHeight * 0.72){
        later(function(){ evidence.scrollIntoView({block:"nearest"}); }, 120);
      }
    }
  }

  /* depth and research links can spin up the matching cluster */
  document.querySelectorAll("[data-cluster-link]").forEach(function(a){
    listen(a, "click", function(e){
      var key = a.getAttribute("data-cluster-link");
      if(!ORDER.includes(key)) return;
      e.preventDefault();
      runIntent(key, false);
      if(window.location.hash !== "#machine-room") window.location.hash = "machine-room";
      else $("machine-room").scrollIntoView({block:"start"});
    });
  });

  /* replay from the pill */
  listen($("replayBtn"), "click", function(){ runIntent(current, false); });

  // Shared command palette requests use cluster keys, including direct links.
  function selectLinkedCluster(key) {
    if(!ORDER.includes(key)) return;
    runIntent(key, false);
    $("cluster").scrollIntoView({block:"start"});
  }
  listen(document, "machine:run", function(event){ selectLinkedCluster(event.detail); });
  listen(window, "hashchange", function(){
    selectLinkedCluster(window.location.hash.replace(/^#gpu-/, ""));
  });

  var initial = window.location.hash.match(/^#gpu-([a-z]+)$/);
  var initialKey = initial && ORDER.includes(initial[1]) ? initial[1] : "agentic";
  $("evHead").textContent = INTENTS[initialKey].head;
  renderPanel(initialKey);
  later(function(){
    runIntent(initialKey, false);
    if(initial) $("machine-room").scrollIntoView({block:"start"});
  }, RM ? 0 : 420);

  return function unmountMachineRoom() {
    controller.abort();
    flowController.abort();
    clearTimers();
    frameIds.forEach(id => window.cancelAnimationFrame(id));
    intervalIds.forEach(id => window.clearInterval(id));
    hideTooltip();
    $("dotMatrix")?.replaceChildren();
    $("wires")?.replaceChildren();
  };
}
