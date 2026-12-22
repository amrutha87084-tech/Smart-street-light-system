const paths = {
  car:'<path d="M4 16v-3l2-1 2-5h8l2 5 2 1v5m-16 0v2m16-2v2M4 18h16M7 15h2m6 0h2M6 12h12"/>',
  walk:'<circle cx="13" cy="5" r="2"/><path d="m6 23 3-8m6 8-2-8-3-2 1-5m-1 2-4 3m6-3 3 4h4"/>',
  bars:'<path d="M5 21v-5m6 5V11m6 10V5" stroke-width="3"/>',
  sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19m0-14-1.5 1.5m-11 11L5 19"/>',
  moon:'<path d="M19.5 15A8 8 0 0 1 9 4.5 8 8 0 1 0 19.5 15Z"/>',
  play:'<path d="m8 5 12 7-12 7Z" fill="currentColor"/>',
};

const icon=(name,css="")=>'<svg class="'+css+'" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'+paths[name]+'</svg>';
const logo=`<svg viewBox="0 0 44 48" aria-hidden="true">
  <path class="logo-beam" d="M24 15h11l6 24H17Z"/>
  <path class="stroke" d="M8 43V23C8 14 14 9 23 9" fill="none" stroke="currentColor" stroke-width="4.2" stroke-linecap="round"/>
  <g class="logo-head">
    <path d="M20 7c6-2 13-2 18 1l2 2-2 3c-5 3-11 3-17 1l-4-3Z" fill="currentColor"/>
    <path class="lip" d="M22 11c4-1 10-1 15-1l-2 2c-4 1-9 1-13-1Z"/>
  </g>
</svg>`;
const fixture=(css="")=>'<svg class="fixture '+css+'" viewBox="0 0 56 45" aria-hidden="true"><path class="beam" d="M27 12h17l10 31H18Z" fill="#f2df76" fill-opacity=".48"/><path d="M15 43V21q0-8 11-11l13-4q5-1 6 2T40 12l-13 2" stroke="currentColor" stroke-width="2.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path class="core" d="m28 13 14-3" stroke="#f2df76" stroke-width="2.8" stroke-linecap="round"/></svg>';
const bush='<svg class="bush" viewBox="0 0 50 18" aria-hidden="true"><path d="M0 18c1-6 7-8 14-8 3-6 10-10 17-8 6 1 9 4 11 8 5-1 8 2 8 8Z" fill="currentColor"/></svg>';
const landscape=(night)=>'<svg class="scene" viewBox="0 0 100 59" aria-hidden="true">'
  +'<rect width="100" height="59" rx="7" fill="'+(night?'#142250':'#c9e5fa')+'"/>'
  + (night
    ? '<g class="nightDisc"><path d="M68 31a9 9 0 0 1-11-10 9 9 0 1 0 11 10Z" fill="#f9e984"/></g><g class="sceneStars" fill="#f7f0ba"><circle cx="27" cy="21" r="1.1"/><circle cx="72" cy="14" r="1.3"/><path d="M41 13v7m-3.5-3.5h7" stroke="#f7f0ba" stroke-width=".7"/></g>'
    : '<g class="sunDisc"><circle cx="50" cy="22" r="8" fill="#ffda61"/><g class="rays" style="transform-box:fill-box;transform-origin:center" stroke="#f1bb39" stroke-width="1.2" stroke-linecap="round"><path d="M50 9v3m0 20v3M37 22h3m20 0h3m-22-9 2 2m14 14 2 2m0-18-2 2m-14 14-2 2"/></g></g><path class="sceneCloud" d="M13 20h14c0-3-5-5-7-4-1-2-6 0-7 4Z" fill="#fff" fill-opacity=".73"/>')
  +'<path d="M0 52c18-13 28-14 45-2 16-15 29-18 55-1v10H0Z" fill="'+(night?'#22366f':'#68a7d2')+'"/><path d="M0 57c28-8 40-8 63-2 11-4 22-7 37-2v6H0Z" fill="'+(night?'#111d49':'#356b9d')+'"/>'
  +'<path d="M18 56v-9q0-3 5-4m53 13v-9q0-3 5-4" stroke="'+(night?'#b0bddb':'#2f5374')+'" stroke-width="1.35" fill="none"/>'
  +(night?'<path class="previewBeams" d="m23 43 7 10H20Zm58 0 7 10H78Z" fill="#ffec79" fill-opacity=".60"/>':'')+'</svg>';

const encode=(value)=>String(value??"—").replace(/[&<>"']/g, ch=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
const title=(s)=>String(s??"—").toLowerCase().replace(/\b[a-z]/g, c=>c.toUpperCase());
const percent=(value)=>value==null?"—":Number(value).toLocaleString("en-US",{maximumFractionDigits:2})+"%";
const routes=["Monitor","Analytics","Reports"];
const subroutes=["Streetlight status","Energy","Fault history"];
const reduce=()=>matchMedia("(prefers-reduced-motion:reduce)").matches;
const storage={
  get(key){try{return localStorage.getItem(key);}catch{return null;}},
  put(key,value){try{localStorage.setItem(key,value);}catch{}},
};

function skeleton(review) {
  return '<div class="workspace'+(review?' review':'')+'" data-theme="light"><div class="frame">'
    +'<header class="topbar"><div class="wordmark">'+logo+'<span>Streetlight</span></div>'
    +'<nav class="nav" role="tablist" aria-label="Workspace sections"><span class="indicator"></span>'
    +routes.map((name,index)=>'<button type="button" role="tab" id="route-'+index+'" data-route="'+index+'" aria-controls="view-'+index+'">'+name+'</button>').join("")
    +'</nav><button class="theme" aria-label="Switch to dark appearance" type="button">'+icon("sun","sun")+icon("moon","moon")+'</button></header>'
    +'<div class="layout"><aside class="controls" aria-label="Monitoring controls"><fieldset class="field operating"><legend>Operating mode</legend>'
    +'<div class="mode" role="radiogroup" aria-label="Operating mode">'
    +[["day","Day"],["night","Night"]].map(([mode,label])=>'<button type="button" class="choice" role="radio" data-mode="'+mode+'" aria-checked="false">'+landscape(mode==="night")+'<span>'+label+'</span></button>').join("")
    +'</div><label class="simulation" hidden><input type="checkbox"> Simulate Daytime Light ON</label></fieldset>'
    +'<div class="field"><label for="source">Video source</label><select id="source"><option value="demo">Built-in demo</option><option value="upload">Upload video</option></select><input type="file" class="video-file" aria-label="Choose a local video" accept="video/*" hidden></div>'
    +'<div class="field demo-select"><label for="demo">Demonstration</label><select id="demo"></select></div>'
    +'<div class="field"><label for="calibration">Streetlight calibration</label><select id="calibration"></select></div>'
    +'<button type="button" class="action">'+icon("play")+'Start analysis</button><p class="controls-note" role="status">Recorded review fixture. Analysis is disabled in the prototype.</p>'
    +'</aside>'
    +'<main class="content"><section class="view" id="view-0" role="tabpanel" aria-labelledby="route-0"><div class="page-heading"><h1>Road monitor</h1><span class="slash" aria-hidden="true"></span><p>Traffic and streetlight operation</p></div>'
    +'<div class="metrics" aria-label="Recorded frame metrics"></div><figure class="camera"><img alt="Annotated frame from the selected recorded demonstration" decoding="async"><video controls playsinline preload="metadata" aria-label="Streetlight video preview" hidden></video><figcaption>Recorded preview</figcaption></figure>'
    +'<div class="event-player" hidden><div><strong class="event-now" tabindex="-1" aria-live="polite"></strong><p class="event-note"></p></div><button class="event-button snapshot-button" type="button">Back to snapshot</button></div>'
    +'<div class="road-panel" aria-label="Inspectable six-streetlight road network"><div class="roadway"></div>'+bush.repeat(4)+'</div><div class="inspect" hidden></div>'
    +'<div class="tabs" role="tablist" aria-label="Monitor detail views">'+subroutes.map((name,index)=>'<button type="button" role="tab" id="detail-tab-'+index+'" data-detail="'+index+'" aria-controls="monitor-details">'+name+'</button>').join("")+'</div><div id="monitor-details" class="detail" role="tabpanel"></div></section>'
    +'<section class="view" id="view-1" role="tabpanel" aria-labelledby="route-1" hidden><div class="page-heading"><h1>Analytics</h1><span class="slash" aria-hidden="true"></span></div><div class="analytics detail"></div></section>'
    +'<section class="view" id="view-2" role="tabpanel" aria-labelledby="route-2" hidden><div class="page-heading"><h1>Reports</h1><span class="slash" aria-hidden="true"></span></div><div class="reports detail"></div></section></main></div></div>'
    +'<div class="splash" hidden role="status" aria-live="polite"><div class="stage"><div class="wordmark">'+logo+'<span>Streetlight</span></div><p>'+ (review?'Startup animation preview':'Preparing your workspace…')+'</p><div class="run-lamps">'
    +[0,1,2].map(i=>'<div style="--i:'+i+'">'+fixture("startup-fixture")+'</div>').join("")+'<span class="wave"></span></div>'
    +'<div class="progress" aria-label="Preparing workspace" role="progressbar"></div>'+(review?'<button class="replay" type="button">Replay animation</button>':'')+'</div></div></div>';
}

export default function ({parentElement,data}) {
  if(parentElement.querySelector(".workspace")) return;
  const style=document.createElement("style");
  style.textContent=data.styles;
  parentElement.append(style);
  const container=document.createElement("div");
  container.innerHTML=skeleton(data.review_startup);
  const el=container.firstElementChild;
  parentElement.append(el);
  const $=(query)=>el.querySelector(query);
  const all=(query)=>[...el.querySelectorAll(query)];
  let mode="night", source="demo", fixtureKey="night", route=0, subroute=0, selectedLamp=null;
  let uploadUrl=null;
  let playback=null, pendingSeek=null;
  const video=$(".camera video");
  const currentSample=()=>source==="demo"?data.recordings[fixtureKey]:null;
  const calibration={"night":"automatic","day":"saved"};
  let theme=storage.get("streetlight-preview-theme")==="dark"?"dark":"light";
  const applyTheme=()=>{
    el.dataset.theme=theme;
    document.documentElement.dataset.premiumTheme=theme;
    $(".theme").setAttribute("aria-label",theme==="light"?"Switch to dark appearance":"Switch to light appearance");
  };
  applyTheme();
  $(".theme").onclick=(event)=>{
    const origin = event.currentTarget.getBoundingClientRect();
    const x = origin.left+origin.width/2, y = origin.top+origin.height/2;
    function commit(){
      theme=theme==="light"?"dark":"light";
      storage.put("streetlight-preview-theme",theme);
      applyTheme();
    }
    if(reduce() || !document.startViewTransition){commit();return;}
    const transition=document.startViewTransition(commit);
    transition.ready.then(()=>{
      const radius=Math.hypot(Math.max(x,innerWidth-x),Math.max(y,innerHeight-y));
      document.documentElement.animate({clipPath:["circle(0px at "+x+"px "+y+"px)","circle("+radius+"px at "+x+"px "+y+"px)"]},{duration:390,easing:"ease-out",pseudoElement:"::view-transition-new(root)"});
    }).catch(()=>{});
  };

  const splash=$(".splash");
  splash.style.setProperty("--level","1");
  if(data.review_startup){
    $(".frame").inert=true;
    splash.hidden=false;
    $(".replay").onclick=()=>{
      for(const a of splash.getAnimations({subtree:true})){a.cancel();a.play();}
    };
    return;
  }
  const showStartup=!document.documentElement.hasAttribute("data-streetlight-started");
  const frame=$(".frame");
  if(showStartup){
    document.documentElement.setAttribute("data-streetlight-started","");
    splash.hidden=false;
    frame.inert=true;
  }

  function activate(items,index,onSelect,attribute) {
    items.forEach((button,itemIndex)=>{
      button.tabIndex=itemIndex===index?0:-1;
      button.setAttribute(attribute,String(itemIndex===index));
      button.onclick=()=>onSelect(itemIndex);
      button.onkeydown=event=>{
        const key=event.key;
        if(!["ArrowLeft","ArrowRight","Home","End"].includes(key)) return;
        event.preventDefault();
        const next=key==="Home"?0:key==="End"?items.length-1:(itemIndex+(key==="ArrowLeft"?-1:1)+items.length)%items.length;
        onSelect(next);
        items[next].focus();
      };
    });
  }

  function setMode(index){
    mode=index===0?"day":"night";
    fixtureKey=mode==="night"?"night":"day";
    selectedLamp=null;
    clearPlayback();
    $(".simulation input").checked=false;
    draw();
  }
  function navigate(index){
    route=index;
    $(".nav").style.setProperty("--tab",index);
    all(".view").forEach((view,i)=>{view.hidden=i!==index;});
    activate(all("[data-route]"),index,navigate,"aria-selected");
  }
  function details(index){
    subroute=index;
    const panel=$("#monitor-details");
    panel.setAttribute("aria-labelledby","detail-tab-"+index);
    const sample=currentSample();
    panel.innerHTML=index===0?lampTable(sample,false):index===1?energy(sample,playback?.event):faultReport(sample,sample===data.recordings.night);
    activate(all("[data-detail]"),index,details,"aria-selected");
  }

  $("#source").onchange=(event)=>{
    source=event.target.value;
    selectedLamp=null;
    clearPlayback();
    draw();
  };
  $(".video-file").onchange=(event)=>{
    if(uploadUrl)URL.revokeObjectURL(uploadUrl);
    const file=event.target.files[0];
    uploadUrl=file?URL.createObjectURL(file):null;
    draw();
  };
  $("#demo").onchange=(event)=>{
    fixtureKey=event.target.value;
    $(".simulation input").checked=fixtureKey==="day_fault";
    selectedLamp=null;
    clearPlayback();
    draw();
  };
  $("#calibration").onchange=event=>{calibration[mode]=event.target.value;};
  $(".simulation input").onchange=(event)=>{
    fixtureKey=event.target.checked?"day_fault":"day";
    selectedLamp=null;
    clearPlayback();
    draw();
  };
  $(".action").onclick=()=>{
    if(source==="upload"){
      if(uploadUrl) $(".camera video").play().catch(()=>{});
      return;
    }
    navigate(0);
    $(".controls-note").textContent=playback?"Reviewing a recorded event. The prototype does not start analysis.":"Showing a saved inference frame. The prototype does not start analysis.";
  };

  function clearPlayback(){
    if(playback) video.pause();
    playback=null;
    pendingSeek=null;
  }

  function eventNote(message){
    $(".event-note").textContent=message;
  }

  function seekPending(){
    if(!pendingSeek || video.readyState<1) return;
    const {seconds,sample}=pendingSeek;
    if(video.getAttribute("src")!==sample.video) return;
    pendingSeek=null;
    const position=Math.min(seconds,video.duration);
    if(Math.abs(video.currentTime-position)<.001){
      eventNote("Traffic and lamp readings reflect saved frame "+sample.frame+".");
      return;
    }
    video.currentTime=position;
  }

  video.addEventListener("loadedmetadata",seekPending);
  video.addEventListener("seeked",()=>{
    if(playback) eventNote("Traffic and lamp readings reflect saved frame "+playback.sample.frame+".");
  });
  video.addEventListener("error",()=>{
    if(playback) eventNote("The event video could not be loaded. Return to the saved snapshot.");
  });
  video.addEventListener("timeupdate",()=>{
    if(!playback) return;
    for(const line of all(".event-playhead")){
      const x=chartX(video.currentTime,playback.sample);
      line.setAttribute("x1",x);
      line.setAttribute("x2",x);
    }
  });

  function showEvent(id){
    const sample=currentSample();
    const event=sample?.events?.find(item=>String(item.event_id)===id);
    if(!event || !sample.video) return;
    selectedLamp=event.light_id;
    playback={sample,event};
    // Seek inside the recorded frame to avoid rounding onto the previous frame.
    pendingSeek={sample,seconds:(event.frame_number+.5)/sample.fps};
    navigate(0);
    draw();
    video.pause();
    seekPending();
    $(".event-now").focus({preventScroll:true});
    $(".camera").scrollIntoView({block:"start",behavior:reduce()?"instant":"smooth"});
  }

  $(".snapshot-button").onclick=()=>{
    clearPlayback();
    draw();
    all(".road-lamp").find(button=>button.querySelector(".id").textContent===selectedLamp)?.focus();
  };

  el.addEventListener("click",({target})=>{
    const eventButton=target.closest("button[data-event]");
    if(eventButton){
      showEvent(eventButton.dataset.event);
      return;
    }
    if(target.closest("button[data-incident-demo]")){
      fixtureKey="night_incident";
      selectedLamp="SL2";
      clearPlayback();
      navigate(0);
      draw();
      $(".inspect").scrollIntoView({block:"nearest"});
    }
  });

  function draw(){
    const src=data.recordings[fixtureKey], sample=currentSample();
    activate(all(".choice"),mode==="day"?0:1,setMode,"aria-checked");
    $(".simulation").hidden=mode!=="day" || source==="upload";
    $(".video-file").hidden=source!=="upload";
    $(".demo-select").hidden=source!=="demo";
    $("#demo").innerHTML=(mode==="night"?["night","night_incident"]:["day","day_fault"]).map(k=>'<option value="'+k+'">'+encode(data.recordings[k].title)+'</option>').join("");
    $("#demo").value=fixtureKey;
    $("#calibration").innerHTML=mode==="night"?'<option value="automatic">Automatic</option>':'<option value="saved">Saved daytime profile</option><option value="manual">Upload calibration JSON</option><option value="off">Without visual monitoring</option>';
    $("#calibration").value=calibration[mode];
    $(".action").disabled=source==="upload"&&!uploadUrl;
    $(".action").innerHTML=icon("play")+(source==="upload"?"Play local preview":"Start analysis");
    const img=$(".camera img");
    img.hidden=source!=="demo" || Boolean(playback);
    if(img.getAttribute("src")!==src.image)img.src=src.image;
    video.hidden=source==="demo" && !playback;
    const media=playback?.sample.video ?? (source==="upload"?uploadUrl:null);
    if(media && video.getAttribute("src")!==media){video.src=media;}
    else if(!media && video.hasAttribute("src")){video.removeAttribute("src");video.load();}
    $(".event-player").hidden=!playback;
    if(playback){
      $(".event-now").textContent=eventLabel(playback.event)+" · "+eventTime(playback.event);
      eventNote("Opening recorded event…");
    }
    $(".camera figcaption").hidden=Boolean(playback);
    $(".camera figcaption").textContent=sample?"Recorded frame "+src.frame:"Local preview only";
    $(".metrics").innerHTML=[
      ["vehicles","car","Vehicles",sample?.vehicles],["people","walk","Pedestrians",sample?.people],
      ["density","bars","Traffic",sample?.density],["brightness","sun","Simulated brightness",sample?percent(sample.brightness):null]
    ].map(([name,symbol,label,value])=>'<div class="metric" data-name="'+name+'">'+icon(symbol)+'<div><b class="value">'+encode(value)+'</b><small>'+label+'</small></div></div>').join("");
    const road=$(".road-panel");
    const lamps=all(".road-lamp");
    for(const [index,lamp] of (sample?.lamps ?? ["SL1","SL2","SL3","SR1","SR2","SR3"].map(id=>({id}))).entries()){
      const button=lamps[index]??document.createElement("button");
      button.type="button";button.className="road-lamp "+(index>=3?"bottom":"top");
      button.style.gridArea=(index<3?1:3)+" / "+(index%3+1);
      button.style.setProperty("--level",Math.min(100,Math.max(0,lamp.actual??0))/100);
      button.dataset.status=(lamp.severity??"").toLowerCase();
      button.setAttribute("aria-label","Inspect "+lamp.id+", simulated brightness "+percent(lamp.actual));
      button.setAttribute("aria-pressed",String(selectedLamp===lamp.id));
      if(!lamps[index]){
        button.innerHTML='<span class="id"></span>'+fixture("graphic")+'<b></b>';
        road.append(button);
      }
      button.querySelector(".id").textContent=lamp.id;
      button.querySelector("b").textContent=percent(lamp.actual);
      button.onclick=()=>{
        selectedLamp=selectedLamp===lamp.id?null:lamp.id;
        all(".road-lamp").forEach(node=>node.setAttribute("aria-pressed",String(node===button&&Boolean(selectedLamp))));
        inspect(sample);
      };
    }
    inspect(sample);
    details(subroute);
    $(".analytics").innerHTML=energy(sample,playback?.event);
    $(".reports").innerHTML=faultReport(sample,sample===data.recordings.night)+'<h2>Recorded streetlight status</h2>'+lampTable(sample,true)+'<p class="note">MP4 and CSV exports stay in the working application during design review.</p>';
  }

  function inspect(sample){
    const box=$(".inspect");
    if(!selectedLamp){box.hidden=true;return;}
    const lamp=sample?.lamps.find(item=>item.id===selectedLamp);
    box.innerHTML='<header><h2>'+encode(selectedLamp)+'</h2><button type="button" aria-label="Close lamp details">Close</button></header>'
      +(lamp?'<p>Target '+percent(lamp.target)+' · Simulated '+percent(lamp.actual)+' ('+encode(title(lamp.simulated))+') · Observed '+encode(title(lamp.observed))+'</p><p>Visual '+encode(title(lamp.visual))+' · Communication '+encode(title(lamp.link))+' · Severity '+encode(title(lamp.severity))+'</p>':'<p>No analyzed readings are available for this source.</p>')
      +(sample?.events?.some(event=>event.light_id===selectedLamp)
        ? eventHistory(sample,selectedLamp)
        : sample===data.recordings.night && selectedLamp==="SL2"
          ? '<p>No recorded events for this lamp in the low-traffic clip.</p><button class="event-button" type="button" data-incident-demo>Open SL2 fault and recovery demo</button>'
          : "");
    box.hidden=false;
    box.querySelector('button[aria-label="Close lamp details"]').onclick=()=>{const previous=selectedLamp;selectedLamp=null;box.hidden=true;all(".road-lamp").find(node=>node.querySelector(".id").textContent===previous)?.focus();all(".road-lamp").forEach(node=>node.setAttribute("aria-pressed","false"));};
  }

  navigate(0);
  draw();
  if(showStartup){
    const lastLamp=$(".run-lamps > div:last-of-type .core");
    const lighting=lastLamp.getAnimations().find(animation=>animation.animationName==="lamp");
    const allLampsLit=lighting?.finished.catch(()=>{}) ?? Promise.resolve();
    const hold=allLampsLit.then(()=>new Promise(resolve=>setTimeout(resolve,2000)));
    const previewReady=$(".camera img").decode().catch(()=>{});
    Promise.all([hold,previewReady]).then(async()=>{
      splash.classList.add("hide");
      const fade=splash.getAnimations().find(animation=>animation.transitionProperty==="opacity");
      await fade?.finished.catch(()=>{});
      splash.hidden=true;
      frame.inert=false;
    });
  }
}

function lampTable(sample,full){
  const columns=full?["ID","Target","Simulated","Simulated status","Observed","Visual","Communication","Severity","Active faults"]:["ID","Target","Brightness","Status"];
  if(!sample)return '<p class="note">No processed readings for this source.</p>';
  return '<div class="table-scroll"><table aria-label="Recorded streetlight status"><thead><tr>'
    +columns.map(name=>'<th scope="col">'+name+'</th>').join("")+'</tr></thead><tbody>'
    +sample.lamps.map(lamp=>{
      const status='<span class="status-dot '+encode(lamp.severity.toLowerCase())+'"></span>'+encode(title(lamp.visual));
      const values=[encode(lamp.id),percent(lamp.target),percent(lamp.actual)];
      if(full) values.push(encode(title(lamp.simulated)),encode(title(lamp.observed)),status,encode(title(lamp.link)),encode(title(lamp.severity)),encode(lamp.fault));
      else values.push(status);
      return '<tr>'+values.map(value=>'<td>'+value+'</td>').join("")+'</tr>';
    }).join("")+'</tbody></table></div>';
}

const eventTime=event=>Number(event.time_seconds).toFixed(3)+" s";
const eventFault=event=>event.event_type==="RECOVERY"?event.previous_status:event.status;
const eventLabel=event=>event.light_id+" · "+title(eventFault(event))+" · "+title(event.event_type);
const chartDuration=sample=>sample.duration ?? sample.trend.at(-1)[0];
const chartX=(time,sample)=>45+Math.max(0,Math.min(1,time/chartDuration(sample)))*505;

function eventButton(event,withLamp=false){
  const type=event.event_type==="RECOVERY"?"recovery":"fault";
  const label="Watch "+type;
  return '<button type="button" class="event-button" data-event="'+encode(event.event_id)+'" data-kind="'+type+'" aria-label="'
    +encode(label+" for "+event.light_id+": "+title(eventFault(event))+" at "+eventTime(event))+'">'
    +encode((withLamp?event.light_id+" · ":"")+label)+' <time>'+eventTime(event)+'</time></button>';
}

function eventHistory(sample,lightId){
  if(!sample?.video || !sample.events?.length) return "";
  const incidents=[];
  for(const event of sample.events){
    if(lightId && event.light_id!==lightId) continue;
    if(event.event_type==="FAULT"){
      incidents.push({label:eventLabel(event).replace(/ · Fault$/,""),events:[event]});
      continue;
    }
    if(event.event_type==="RECOVERY"){
      const open=[...incidents].reverse().find(({events})=>
        events.length===1 && events[0].event_type==="FAULT" &&
        events[0].light_id===event.light_id && events[0].category===event.category &&
        events[0].status===event.previous_status);
      if(open) open.events.push(event);
      else incidents.push({label:event.light_id+" · "+title(eventFault(event)),events:[event]});
    }
  }
  if(!incidents.length) return "";
  return '<section class="incident-list"><h3>Recorded events</h3>'+incidents.map(({label,events})=>
    '<div class="incident"><strong>'+encode(label)+'</strong><div class="event-actions">'
      +events.map(event=>eventButton(event)).join("")+'</div></div>').join("")+'</section>';
}

function eventTimeline(sample){
  if(!sample.video || !sample.events?.length) return "";
  return '<div class="timeline-events" aria-label="Recorded event markers"><strong>Video event markers</strong><div class="event-actions">'
    +sample.events.map(event=>eventButton(event,true)).join("")+'</div></div>';
}

function energy(sample,activeEvent){
  if(!sample)return '<p class="note">No recorded energy data for this source.</p>';
  const x=(value)=>chartX(value,sample);
  const y=(value)=>135-value*1.13;
  const series=(offset)=>sample.trend.map((point,i)=>(i===0?"M":"L")+x(point[0]).toFixed(1)+" "+y(point[offset]).toFixed(1)).join(" ");
  const eventLines=(sample.events??[]).map(event=>'<path d="M'+x(event.time_seconds)+' 21V135" class="event-marker" data-kind="'+(event.event_type==="RECOVERY"?"recovery":"fault")+'"/>').join("");
  const cursor=activeEvent?'<line class="event-playhead" x1="'+x(activeEvent.time_seconds)+'" x2="'+x(activeEvent.time_seconds)+'" y1="19" y2="135"/>':"";
  return '<div class="summary"><div><small>Recorded simulated energy</small><strong>'+sample.energy.toFixed(6)+' kWh</strong></div><div><small>Frame commanded brightness</small><strong>'+percent(sample.lamps[0].target)+'</strong></div><div><small>Frame simulated brightness</small><strong>'+percent(sample.brightness)+'</strong></div></div>'
    +'<div class="chart"><h2>Brightness over time</h2><svg viewBox="0 0 570 162" role="img" aria-label="Recorded target and simulated brightness against video time">'
    +[0,25,50,75,100].map(n=>'<text x="4" y="'+(y(n)+3)+'">'+n+'%</text><path d="M40 '+y(n)+'h510" stroke="var(--line)"/>').join("")
    +eventLines+'<path d="'+series(2)+'" fill="none" stroke="var(--muted)" stroke-dasharray="5 4"/><path d="'+series(1)+'" fill="none" stroke="var(--blue)" stroke-width="2.3"/>'+cursor+'<text x="42" y="153">Video time (s)</text><text x="528" y="153">'+chartDuration(sample).toFixed(1)+'</text></svg><p class="note">Solid: simulated brightness · Dashed: target brightness</p>'+eventTimeline(sample)+'</div>'
    +'<h2>Per-streetlight energy</h2><div class="table-scroll"><table><thead><tr><th scope="col">Streetlight</th><th scope="col">Simulated energy (kWh)</th></tr></thead><tbody>'
    +sample.lamps.map(lamp=>'<tr><td>'+encode(lamp.id)+'</td><td>'+lamp.energy.toFixed(8)+'</td></tr>').join("")+'</tbody></table></div>';
}

function faultReport(sample,offerDemo){
  if(!sample)return '<p class="note">No analyzed fault records for this source.</p>';
  const history=eventHistory(sample);
  if(sample.faults===0)return history+'<div class="report-block"><strong>No active faults in recorded frame</strong><p>Review frame '+sample.frame+' · '+encode(sample.title)+'</p>'+
    (offerDemo? '<button class="event-button" type="button" data-incident-demo>Open SL2 fault and recovery demo</button>' : '')+'</div>';
  return history+'<h2>Active faults in recorded frame</h2><div class="table-scroll"><table><thead><tr><th scope="col">Streetlight</th><th scope="col">Fault</th><th scope="col">Observed</th><th scope="col">Simulated</th><th scope="col">Communication</th></tr></thead><tbody>'
    +sample.lamps.filter(lamp=>lamp.fault).map(lamp=>'<tr><td>'+encode(lamp.id)+'</td><td>'+encode(title(lamp.fault))+'</td><td>'+encode(title(lamp.observed))+'</td><td>'+percent(lamp.actual)+'</td><td>'+encode(title(lamp.link))+'</td></tr>').join("")+'</tbody></table></div>';
}
