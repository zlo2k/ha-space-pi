// Space Pi Connect · Lovelace card. Only Home Assistant entities and actions.
// No access to Wi-Fi credentials or to the ESP's panel key.
(() => {
  const name = "space-pi-card";
  if (customElements.get(name)) return;
  const profiles = ["PLA","PETG","ABS","TPU","PA","PC","Свой"];
  const presets = [[50,150],[65,240],[65,240],[55,240],[70,360],[70,300]];
  const sides = ["left","right"];
  const titles = ["Левая камера","Правая камера"];
  const duration = m => [m>=60 ? Math.floor(m/60)+" ч" : "",m%60 ? m%60+" мин" : ""].filter(Boolean).join(" ");
  const left = s => [Math.floor(s/3600), Math.floor(s/60)%60, s%60].map(n=>String(n).padStart(2,"0")).join(":");
  const icon = path => '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+path+'"/></svg>';
  const heat = icon("M9 14V5a3 3 0 0 1 6 0v9a5 5 0 1 1-6 0M12 9v9");
  const drop = icon("M12 2C10 6 5 11 5 15a7 7 0 1 0 14 0C19 11 14 6 12 2M9 15q0 3 3 3");
  const spool = '<svg class="spool" viewBox="0 0 90 90" aria-hidden="true" fill="none" stroke="currentColor">'+
    '<circle cx="45" cy="45" r="41" opacity=".17" stroke-width="4"/>'+
    '<circle class="ring" cx="45" cy="45" r="41" transform="rotate(-90 45 45)" pathLength="100" stroke-width="4" stroke-linecap="round"/>'+
    '<circle cx="45" cy="45" r="31" opacity=".62" stroke-width="8" stroke-dasharray="1.4 3.47"/>'+
    '<circle cx="45" cy="45" r="22.5" stroke-width="1" opacity=".25" fill="currentColor" fill-opacity=".29"/></svg>';
  const css = `
    :host{display:block;--fg:var(--primary-text-color,#f2f6fa);--sub:var(--secondary-text-color,#aab8ca);--surface:var(--ha-card-background,var(--card-background-color,#141d28))}
    *{box-sizing:border-box}[hidden]{display:none!important}
    ha-card{display:block;background:var(--surface);color:var(--fg);border-radius:var(--ha-card-border-radius,21px);padding:16px;container-type:inline-size;font:14px/1.35 var(--primary-font-family,system-ui,sans-serif);font-variant-numeric:tabular-nums}
    header,.row,.reading,.actions,.title,.values,.side{display:flex;align-items:center;gap:8px}
    .row,header,.values{justify-content:space-between}
    header{margin:0 2px 15px;flex-wrap:wrap}
    .title{font-size:19px;font-weight:650;letter-spacing:-.55px}
    .title svg{width:29px;height:29px;background:#67e2c4;color:#0c2821;border-radius:10px;padding:4px}
    .mode{font-weight:550;font-size:12px;padding:4px 10px;border-radius:20px;background:color-mix(in srgb,#ffad69 13%,transparent);color:color-mix(in srgb,#e48a42 55%,var(--fg))}
    .pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:start}
    article{--c:#66e5c4;--ink:color-mix(in srgb,var(--c) 64%,var(--fg));--line:color-mix(in srgb,var(--fg) 11%,transparent);border:1px solid var(--line);border-radius:16px;padding:15px;background:linear-gradient(128deg,color-mix(in srgb,var(--c) 8%,transparent),transparent 80%),color-mix(in srgb,var(--fg) 2%,transparent)}
    article+article{--c:#ffb178}
    .side{font-size:15px;font-weight:600;letter-spacing:-.18px}
    .side i{font-style:normal;font-weight:700;font-size:12px;line-height:24px;width:24px;text-align:center;border-radius:7px;background:color-mix(in srgb,var(--c) 14%,transparent);color:var(--ink)}
    .status,small,.hint{color:var(--sub);font-size:12px}
    .status{white-space:nowrap}.status:before{content:"";display:inline-block;background:currentColor;width:6px;height:6px;border-radius:50%;margin:1px 6px}
    .on .status{color:var(--ink)}
    .values{margin:13px 0}
    .reading{gap:4px;font-size:clamp(23px,8cqw,31px);letter-spacing:-1px;font-weight:600}
    .reading b{font-weight:600}.reading span{font-size:15px;letter-spacing:0;font-weight:450;color:var(--sub)}
    .reading svg{color:var(--ink);width:17px;height:17px}
    .reel{position:relative;width:76px;color:var(--ink);display:grid;place-items:center}
    .reel>*{grid-area:1/1}
    .spool{width:100%;display:block}
    .reel strong{font-size:11px;font-weight:650;letter-spacing:-.3px}
    .info{font-size:13px;margin:2px 0 14px}
    .time{font-size:14px;letter-spacing:.3px;font-weight:600}
    .progress{height:4px;margin:7px 0 0;border-radius:8px;background:var(--line);overflow:hidden}
    .progress div{height:100%;background:var(--c);border-radius:inherit}
    button,select{font:inherit;color:inherit;border:1px solid var(--line);border-radius:11px;min-height:42px;width:100%;cursor:pointer;min-width:0;background:var(--surface);padding:6px}
    button{display:flex;align-items:center;gap:7px;justify-content:center;font-weight:600;font-size:14px}
    button svg{width:16px;height:16px}
    button:hover{filter:brightness(.95)}
    button:disabled{opacity:.55;cursor:default}
    button:focus-visible,select:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
    .primary{background:var(--c);color:#10231f;border-color:transparent}
    .on .main{background:color-mix(in srgb,var(--c) 8%,transparent);color:var(--ink);border-color:color-mix(in srgb,var(--c) 32%,transparent)}
    .fields{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
    label{font-size:12px;color:var(--sub)}
    select{display:block;color:var(--fg);font-size:14px;margin-top:5px}
    .live .fields{grid-template-columns:repeat(2,minmax(0,1fr))}
    .live .confirm{font-size:13px;color:var(--ink);margin:10px 0 0}
    .actions{margin-top:11px}.actions button:first-child{width:40%}
    .hint{margin-top:8px}.hint:empty{display:none}
    .offline .values,.offline .info{opacity:.48}
    @container(max-width:610px){.pair{grid-template-columns:100%}}
    @container(max-width:307px){article{padding:11px}.reel{width:58px}.reel strong{font-size:9px}.side{font-size:14px}.reading svg{display:none}.fields{grid-template-columns:1fr 1fr}.fields label:first-child{grid-column:span 2}.status{font-size:11px}.time{font-size:12px}.title{font-size:17px}}
    @container(max-width:236px){.row,.values{flex-wrap:wrap}.reel{display:none}.reading{font-size:19px}.status{margin-left:auto}}
  `;

  class SpacePiCard extends HTMLElement {
    static getStubConfig(hass) {
      const pairs = new Map();
      for (const [id,state] of Object.entries(hass.states)) {
        const a=state.attributes;
        if(!a.space_pi_device || !sides.includes(a.chamber) || !id.startsWith("binary_sensor."))continue;
        if(!pairs.has(a.space_pi_device))pairs.set(a.space_pi_device,{});
        const pair=pairs.get(a.space_pi_device);
        pair[a.chamber]=id;
        if(pair.left && pair.right)return pair;
      }
      return {left:"binary_sensor.space_pi_left_running",right:"binary_sensor.space_pi_right_running"};
    }
    static getConfigForm() {
      return {schema:sides.map(side=>({name:side,required:true,selector:{entity:{domain:"binary_sensor",integration:"space_pi"}}})),
              computeLabel:field=>titles[sides.indexOf(field.name)]};
    }
    getCardSize(){return 11}
    getGridOptions(){return {columns:12,rows:"auto",min_columns:6}}
    constructor(){
      super();
      this.attachShadow({mode:"open"});
      this.parts=[];
    }
    setConfig(config){
      if(!sides.every(k=>/^binary_sensor\.[a-z0-9_]+$/.test(config[k])) || config.left===config.right)
        throw Error("Выберите разные датчики работы левой и правой камер Space Pi.");
      this.ids=sides.map(k=>config[k]);
      this.shadowRoot.innerHTML=`<style>${css}</style><ha-card>
        <header><span class="title">${icon("M4 12a8 8 0 0 1 14-5M20 12a8 8 0 0 1-14 5M8 9h12M9 9v8m5-8v6q0 2 3 1")}Space Pi Connect</span><span class="mode" hidden>Симуляция · без нагрева</span></header>
        <div class="pair"></div></ha-card>`;
      this.parts=this.ids.map((_,i)=>this.createSide(i));
      this.update();
    }
    set hass(hass){this.ha=hass;this.update()}
    createSide(i){
      const el=document.createElement("article");
      el.setAttribute("aria-label",titles[i]);
      el.innerHTML=`
        <div class="row"><span class="side"><i>${"LR"[i]}</i>${titles[i]}</span><span class="status"></span></div>
        <div class="values">
          <div class="reading" aria-label="Температура">${heat}<b class="temp"></b><span>°C</span></div>
          <div class="reading" aria-label="Влажность">${drop}<b class="rh"></b><span>%</span></div>
          <div class="reel">${spool}<strong></strong></div>
        </div>
        <div class="info"><div class="row"><span class="params"></span><span class="time"></span></div><div class="progress"><div></div></div></div>
        <button class="main primary" disabled></button>
        <form hidden>
          <div class="fields">
            <label>Материал<select name="material"></select></label>
            <label>Цель<select name="target"></select></label>
            <label>Время<select name="minutes"></select></label>
          </div>
          <div class="confirm"></div>
          <div class="actions"><button type="button">Отмена</button><button type="submit" class="primary"></button></div>
        </form>
        <div class="hint" role="status"></div>`;
      this.shadowRoot.querySelector(".pair").append(el);
      const $=q=>el.querySelector(q);
      const form=$("form"), fields=form.elements;
      profiles.forEach((v,j)=>fields.material.add(new Option(v,j)));
      for(let t=45;t<=75;t++)fields.target.add(new Option(t+" °C",t));
      for(let m=30;m<=2880;m+=30)fields.minutes.add(new Option(duration(m),m));
      fields.material.onchange=()=>{
        const pair=presets[+fields.material.value];
        if(pair)[fields.target.value,fields.minutes.value]=pair;
      };
      const part={el,$,form,fields,edit:null,busy:false};
      $(".main").onclick=()=>{
        const a=part.state.attributes;
        part.edit={revision:a.revision,running:part.state.state==="on",live:a.source==="j26-tx1"};
        for(const k of ["material","target","minutes"])fields[k].value=a[k];
        $(".hint").textContent="";
        $(".fields").hidden=part.edit.running;
        fields.material.closest("label").hidden=part.edit.live;
        $(".confirm").textContent=part.edit.running?"Остановить цикл?":
          part.edit.live?"После подтверждения включится нагрев.":"";
        $("button[type=submit]").textContent=part.edit.running?"Остановить":part.edit.live?"Включить нагрев":"Запустить";
        $(".main").hidden=true;form.hidden=false;
        (part.edit.running ? $("button[type=button]") : part.edit.live ? fields.target : fields.material).focus();
      };
      $("button[type=button]").onclick=()=>{this.close(part);$(".main").focus()};
      form.onsubmit=e=>{e.preventDefault();this.send(part,i)};
      return part;
    }
    close(part){
      part.edit=null;part.form.hidden=true;part.$(".main").hidden=false;
    }
    async send(p,i){
      if(!p.edit || p.busy || !p.valid || p.state.attributes.control!==true)return;
      const {revision,running,live}=p.edit;
      if(live && !running && p.state.attributes.can_start!==true)return;
      const data={revision};
      if(!running){
        data.target=+p.fields.target.value;
        data.minutes=+p.fields.minutes.value;
        if(!live)data.material=+p.fields.material.value;
      }
      p.busy=true;this.close(p);p.$(".main").disabled=true;
      p.$(".hint").textContent="Ждём подтверждения…";
      try{
        const service=(running?"stop_":"start_")+(live?"drying":"demo");
        await this.ha.callService("space_pi",service,data,{entity_id:this.ids[i]});
        p.$(".hint").textContent="";
      }catch{
        p.$(".hint").textContent="Нет подтверждения. Проверьте состояние камеры.";
      }finally{p.busy=false;this.update(true)}
    }
    update(force=false){
      if(!this.ha || !this.ids)return;
      const states=this.ids.map(id=>this.ha.states[id]);
      const devices=states.map(s=>s?.attributes?.space_pi_device);
      const mismatch=devices[0]&&devices[1]&&(devices[0]!==devices[1] ||
        states[0].attributes.demo!==states[1].attributes.demo);
      this.shadowRoot.querySelector(".mode").hidden=!states.some(s=>s?.attributes?.demo===true);
      this.parts.forEach((p,i)=>{
        const st=states[i],a=st?.attributes;
        const live=a?.source==="j26-tx1" && a.demo!==true;
        const valid=!!devices[i] && !mismatch && (live || a?.demo===true) && a.chamber===sides[i] &&
          ["on","off","unknown"].includes(st.state) && Number.isInteger(a.revision);
        if(!force && p.state===st && p.valid===valid)return;
        p.state=st;p.valid=valid;
        const running=valid && st.state==="on", $=p.$;
        const known=valid && st.state!=="unknown" &&
          ["target","minutes","remaining"].every(k=>Number.isFinite(a[k]));
        const writable=known && a.control===true && (!live || running || a.can_start===true);
        if(p.edit && (!writable || p.edit.revision!==a.revision || p.edit.running!==running || p.edit.live!==live)){
          this.close(p);$(".hint").textContent="Состояние изменилось. Проверьте камеру.";
        }
        p.el.classList.toggle("live",live);
        p.el.classList.toggle("on",running);p.el.classList.toggle("offline",!valid);
        $(".status").textContent=!valid?"Нет связи":a.faults?"Ошибка":!known?"Нет данных":
          running?"Сушка":live && !Number.isFinite(a.temperature)?"Нет данных":a.auto_rh?"Авто RH":"Готова";
        $(".temp").textContent=valid&&Number.isFinite(a.temperature)?a.temperature.toFixed(1).replace(".",","):"—";
        $(".rh").textContent=valid&&Number.isFinite(a.humidity)?Math.round(a.humidity):"—";
        $(".params").textContent=valid&&a.target&&a.minutes?a.target+" °C · "+duration(a.minutes):"—";
        $(".time").textContent=running&&known?left(a.remaining):"";
        $("strong").textContent=valid?(live?a.material_name:profiles[a.material])||"—":"—";
        const progress=running&&known?Math.min(100,Math.max(0,100-100*a.remaining/(60*a.minutes))):0;
        $(".progress div").style.width=progress+"%";
        $(".ring").setAttribute("stroke-dasharray",progress+" 100");
        $(".main").disabled=!writable || p.busy;
        $(".main").innerHTML=!valid?"Нет данных":a.faults?"Проверьте сушилку":!known?"Нет данных":
          !a.control?"Только чтение":!writable?(a.auto_rh?"Включён авто RH":"Проверьте датчик"):
          running?icon("M6 6h12v12H6z")+"Остановить":icon("M7 4v16l13-8z")+"Настроить сушку";
      });
    }
  }
  customElements.define(name,SpacePiCard);
  (window.customCards ||= []).push({type:name,name:"Space Pi Connect",description:"Температура, влажность, таймер и раздельное управление двумя камерами."});
})();
