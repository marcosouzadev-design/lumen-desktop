const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const root = process.argv[2];
const overlay = path.join(root,"overlay");
const packageRoot = path.join(overlay,"usr/share/plasma/look-and-feel/org.lumen.signature.desktop");
const meta=JSON.parse(fs.readFileSync(path.join(packageRoot,"metadata.json"),"utf8"));
assert.equal(meta.KPackageStructure,"Plasma/LookAndFeel");
assert.equal(meta.KPlugin.Id,"org.lumen.signature.desktop");
assert.match(fs.readFileSync(path.join(overlay,"etc/xdg/kdeglobals"),"utf8"),/\[KDE\]\nLookAndFeelPackage=org\.lumen\.signature\.desktop\n/);
const defaults=fs.readFileSync(path.join(packageRoot,"contents/defaults"),"utf8");
assert.match(defaults,/ColorScheme=LumenFusion/);
assert.match(defaults,/name=breeze-dark/);
assert.match(defaults,/ButtonsOnRight=IAX/);
const script=fs.readFileSync(path.join(packageRoot,"contents/layouts/org.kde.plasma.desktop-layout.js"),"utf8");
function run({existing=false,screens=1,missing=false,fail=false}={}){
    const old={removed:false,remove(){this.removed=true}};
    const all=existing?[old]:[];
    const created=[];
    const log=[];
    let fallback=0;
    const desks=Array.from({length:screens},()=>({config:{},writeConfig(k,v){this.config[k]=v}}));
    class Panel {
        constructor(){this.items=[];this.removed=false;all.push(this);created.push(this)}
        addWidget(type){
            if(fail&&type.endsWith(".trash"))throw Error("mock widget failure");
            const item={type,config:{},writeConfig(key,value){this.config[key]=value}};
            this.items.push(item);return item;
        }
        remove(){this.removed=true}
    }
    const types=["kickoff","appmenu","panelspacer","systemtray","digitalclock","icontasks","trash"].map(x=>"org.kde.plasma."+x);
    if(missing)types.pop();
    vm.runInNewContext(script,{Panel,panels:()=>all.filter(x=>!x.removed),screenCount:screens,desktopForScreen:i=>desks[i],knownWidgetTypes:types,applicationExists:()=>true,print:x=>log.push(x),loadTemplate:name=>{assert.equal(name,"org.kde.plasma.desktop.defaultPanel");fallback++;}});
    return {old,created,fallback,log,desks};
}
let r=run();
assert.equal(r.created.length,2);
assert.equal(r.created[0].location,"top");
assert.equal(r.created[1].location,"bottom");
assert.equal(r.created[1].alignment,"center");
assert.equal(r.created[1].items[0].config.launchers.length,4);
assert.equal(r.fallback,0);
assert.ok(r.log.includes("LUMEN_DEFAULT_LAYOUT=applied"));
assert.ok(r.log.includes("LUMEN_DEFAULT_WALLPAPER=applied"));
assert.ok(r.desks.every(d=>d.config.Image==="file:///usr/share/lumen/branding/aurora-dark.svg"));
for(const screens of [2,3]){
    r=run({screens});assert.equal(r.fallback,0);assert.equal(r.created.length,2);
    assert.ok(r.created.every(p=>p.screen===0));
    assert.equal(r.desks.length,screens);assert.ok(r.desks.every(d=>d.config.Image==="file:///usr/share/lumen/branding/aurora-dark.svg"));
}
r=run({existing:true});
assert.equal(r.old.removed,false);assert.equal(r.created.length,0);assert.equal(r.fallback,0);assert.ok(r.desks.every(d=>!d.config.Image));
for(const opt of [{screens:0},{missing:true},{fail:true}]){
    r=run(opt);assert.equal(r.fallback,1);assert.ok(r.created.every(x=>x.removed));
}
console.log("LUMEN_NATIVE_DEFAULT_SOURCE=pass (7 scenarios; runtime pending)");
