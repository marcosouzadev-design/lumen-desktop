const fs=require("fs"),vm=require("vm"),assert=require("assert");
const root=process.argv[2]+"/overlay";
const layout=fs.readFileSync(root+"/usr/share/lumen/layout.js","utf8");
const first=fs.readFileSync(root+"/usr/share/plasma/look-and-feel/org.lumen.signature.desktop/contents/layouts/org.kde.plasma.desktop-layout.js","utf8");
const ensure=fs.readFileSync(root+"/usr/share/lumen/fusion2/ensure-displays.js","utf8");
const rescue=fs.readFileSync(root+"/usr/share/lumen/fusion2/first-login-repair.js","utf8");
const want=["panelspacer","kickoff","icontasks","panelspacer","systemtray","digitalclock"];
function desktop(){
    return {wallpaperPlugin:"org.kde.image",entries:{},currentConfigGroup:[],
        writeConfig(k,v){this.entries[this.currentConfigGroup.join("/")+"/"+k]=v;},
        readConfig(k,def){const key=this.currentConfigGroup.join("/")+"/"+k;return Object.hasOwn(this.entries,key)?this.entries[key]:def;}};
}
function fixture(screens=1,existing=false,fail=""){
    const ps=[],ds=Array.from({length:screens},desktop),cfg={},logs=[];
    const known=["panelspacer","kickoff","icontasks","systemtray","digitalclock"].map(n=>"org.kde.plasma."+n);
    let error=fail;
    class Panel{
        constructor(){this.widgets=[];ps.push(this);}
        get widgetIds(){return this.widgets.map((_,i)=>i);}
        widgetById(id){return this.widgets[id];}
        remove(){ps.splice(ps.indexOf(this),1);}
        addWidget(type){if(type.endsWith("."+error))throw Error("injected");
            const w={type,writeConfig(k,v){this[k]=v;},readConfig(k,def){return Object.hasOwn(this,k)?this[k]:def;}};this.widgets.push(w);return w;}
    }
    if(existing)new Panel();
    const old=ps[0];
    const ctx={screenCount:screens,knownWidgetTypes:known,panels:()=>ps,Panel,applicationExists:()=>true,
        desktopForScreen:i=>ds[i],print:x=>logs.push(x),loadTemplate:()=>new Panel(),
        ConfigFile:(file,group)=>({readEntry:k=>cfg[file+"/"+group+"/"+k],writeEntry:(k,v)=>{cfg[file+"/"+group+"/"+k]=v;}})};
    cfg["kdeglobals/KDE/LookAndFeelPackage"]="org.lumen.signature.desktop";
    return {ps,ds,old,ctx,cfg,logs,addScreen(){ds.push(desktop());ctx.screenCount++;},failWith(v){error=v;}};
}
function checkPanel(p,screen){
    assert.equal(p.location,"bottom");assert.equal(p.height,48);assert.equal(p.lengthMode,"fill");assert.equal(p.screen,screen);
    assert.deepEqual(p.widgets.map(w=>w.type.split(".").pop()),screen===0?want:want.filter(x=>x!=="systemtray"));
    const superMenu=p.widgets[1],expected={icon:"lumen-desktop",menuLabel:"",appNameFormat:0,
        favoritesDisplay:0,applicationsDisplay:1,alphaSort:true,primaryActions:3,showActionButtonCaptions:true,
        compactMode:false,switchCategoryOnHover:false,pin:false};
    for(const [key,value] of Object.entries(expected))assert.strictEqual(superMenu[key],value,key);
    for(const key of ["favorites","favoritesPortedToKAstats","systemFavorites"]) assert(!Object.hasOwn(superMenu,key));
    assert(p.widgets[2].launchers.includes("applications:lumen-center.desktop"));
}
const image="Wallpaper/org.kde.image/General/Image";
const mark="LumenFusion2/PanelProvisioned";
for(const screens of [1,2,3]){
    const f=fixture(screens);vm.runInNewContext(first,f.ctx);
    assert.equal(f.ps.length,screens);
    f.ps.forEach((p,i)=>checkPanel(p,i));
    for(const d of f.ds){assert.equal(d.entries[image],"file:///usr/share/lumen/branding/aurora-dark.svg");assert.strictEqual(d.entries[mark],true);}
    assert.strictEqual(f.cfg["lumen-fusion2rc/General/AutoSecondaryPanels"],true);
    vm.runInNewContext(ensure,f.ctx);assert.equal(f.ps.length,screens);
}
// Existing profiles are not migrated or automatically re-written.
let f=fixture(1,true);vm.runInNewContext(first,f.ctx);assert.strictEqual(f.ps[0],f.old);assert(!f.ds[0].entries[image]);
f.addScreen();vm.runInNewContext(ensure,f.ctx);assert.equal(f.ps.length,1);
f=fixture(2,true,"systemtray");assert.throws(()=>vm.runInNewContext(layout,f.ctx));assert.equal(f.ps.length,1);assert.strictEqual(f.ps[0],f.old);
f=fixture(2,true,"digitalclock");assert.throws(()=>vm.runInNewContext(layout,f.ctx));assert.equal(f.ps.length,1);assert.strictEqual(f.ps[0],f.old);
f=fixture(1,true);f.ctx.knownWidgetTypes.pop();assert.throws(()=>vm.runInNewContext(layout,f.ctx));assert.strictEqual(f.ps[0],f.old);
// Late output, then repeated event, user removal, another screen, and opt-out.
f=fixture();vm.runInNewContext(first,f.ctx);f.addScreen();
f.ds[1].entries[image]="file:///user/custom.png";
vm.runInNewContext(ensure,f.ctx);assert.equal(f.ps.length,2);checkPanel(f.ps[1],1);assert.equal(f.ds[1].entries[image],"file:///user/custom.png");
vm.runInNewContext(ensure,f.ctx);assert.equal(f.ps.length,2);
f.ps[1].remove();vm.runInNewContext(ensure,f.ctx);assert.equal(f.ps.length,1);
f.addScreen();f.cfg["kdeglobals/KDE/LookAndFeelPackage"]="org.kde.breeze.desktop";
vm.runInNewContext(ensure,f.ctx);assert.equal(f.ps.length,1);
f.cfg["kdeglobals/KDE/LookAndFeelPackage"]="org.lumen.fusion2.light.desktop";
vm.runInNewContext(ensure,f.ctx);assert.equal(f.ps.length,2);checkPanel(f.ps[1],2);
assert.equal(f.ds[2].entries[image],"file:///usr/share/lumen/branding/aurora-dark.svg");
f.addScreen();f.cfg["lumen-fusion2rc/General/AutoSecondaryPanels"]=false;
vm.runInNewContext(ensure,f.ctx);assert.equal(f.ps.length,2);
// A transient missing containment must be retryable without making a duplicate.
f=fixture();vm.runInNewContext(first,f.ctx);f.ctx.screenCount=2;
vm.runInNewContext(ensure,f.ctx);assert(f.logs.includes("LUMEN_DISPLAYS=deferred"));assert.equal(f.ps.length,1);
f.ds.push(desktop());vm.runInNewContext(ensure,f.ctx);assert.equal(f.ps.length,2);
console.log("FUSION2_LAYOUT_MOCK=pass (1/2/3 screens, rollback, late output, preservation, opt-out)");
console.log("FUSION2_SUPER_NATIVE_CONFIG=pass; runtime pending");

// R4: model a newly created installed account following the standard KDE
// panel fallback (not an actual OOBE session). Test the shipped expanded code.
const pendingKey="lumen-fusion2rc/General/FirstLoginPending";
const autoKey="lumen-fusion2rc/General/AutoSecondaryPanels";
const aurora="file:///usr/share/lumen/branding/aurora-dark.svg";
const stockImage="file:///usr/share/wallpapers/FedoraDefault/contents/images/1920x1080.png";
function stockFixture(screens=1,{pending=true,pager=true,ime=false,separator=true}={}){
    const f=fixture(screens);
    if(pending)f.cfg[pendingKey]=true;
    const panel=new f.ctx.Panel();
    panel.screen=0;panel.location="bottom";panel.height=44;panel.lengthMode="fill";
    for(const n of ["kickoff",...(pager?["pager"]:[]),"icontasks",...(separator?["marginsseparator"]:[]),
                  ...(ime?["kimpanel"]:[]),"systemtray","digitalclock","showdesktop"])
        panel.addWidget("org.kde.plasma."+n);
    panel.widgets[0].icon="start-here-kde";
    for(const d of f.ds)d.entries[image]=stockImage;
    return f;
}
for(const screens of [1,2,3]){
    f=stockFixture(screens);
    const original=f.ps[0];
    vm.runInNewContext(rescue,f.ctx);
    assert.equal(f.ps.length,screens);assert(!f.ps.includes(original));
    f.ps.forEach(checkPanel);
    assert(f.ds.every(d=>d.entries[image]===aurora&&d.entries[mark]===true));
    assert.strictEqual(f.cfg[pendingKey],false);assert.strictEqual(f.cfg[autoKey],true);
    assert(f.logs.includes("LUMEN_FIRST_LOGIN=recovered"));
    const before=f.ps.slice();
    vm.runInNewContext(rescue,f.ctx);
    assert.deepEqual(f.ps,before);
    f.ps[0].remove();vm.runInNewContext(ensure,f.ctx);
    assert.equal(f.ps.length,screens-1);
}
for(const opts of [{pager:false},{separator:false},{ime:true}]){
    f=stockFixture(1,opts);vm.runInNewContext(rescue,f.ctx);checkPanel(f.ps[0],0);
}
f=stockFixture(1,{pending:false});
const original=f.ps[0];vm.runInNewContext(rescue,f.ctx);
assert.strictEqual(f.ps[0],original);assert.equal(f.ds[0].entries[image],stockImage);
assert(!Object.hasOwn(f.cfg,autoKey));
for(const customize of [
  f=>{f.ps[0].addWidget("org.kde.plasma.notes");},
  f=>{f.ps[0].location="top";},
  f=>{f.ps[0].widgets[0].icon="my-custom-logo";},
  f=>{f.ds[0].entries[image]="file:///home/user/custom.png";},
  f=>{f.ds[0].wallpaperPlugin="org.kde.slideshow";},
  f=>{f.cfg["kdeglobals/KDE/LookAndFeelPackage"]="org.kde.breeze.desktop";},
  f=>{f.cfg[autoKey]=false;},
  f=>{f.ds[0].entries[mark]=true;},
  f=>{new f.ctx.Panel();}
]){
    f=stockFixture();customize(f);
    const before=f.ps.slice(),desks=f.ds.map(d=>({...d.entries}));
    vm.runInNewContext(rescue,f.ctx);
    assert.deepEqual(f.ps,before);assert.deepEqual(f.ds.map(d=>d.entries),desks);
    assert.strictEqual(f.cfg[pendingKey],false);
    assert(f.logs.includes("LUMEN_FIRST_LOGIN=preserved"));
}
f=stockFixture(2);f.failWith("digitalclock");const before=f.ps[0];
vm.runInNewContext(rescue,f.ctx);
assert.deepEqual(f.ps,[before]);assert.strictEqual(f.cfg[pendingKey],true);
assert(f.ds.every(d=>d.entries[image]===stockImage));
f.failWith("");vm.runInNewContext(rescue,f.ctx);assert.equal(f.ps.length,2);
assert.strictEqual(f.cfg[pendingKey],false);
f=stockFixture(1);f.ctx.screenCount=2;vm.runInNewContext(rescue,f.ctx);
assert.strictEqual(f.cfg[pendingKey],true);assert.equal(f.ps.length,1);
f.ds.push(desktop());vm.runInNewContext(rescue,f.ctx);assert.equal(f.ps.length,2);
f=fixture(2);f.cfg[pendingKey]=true;vm.runInNewContext(first,f.ctx);
const native=f.ps.slice();vm.runInNewContext(rescue,f.ctx);
assert.deepEqual(f.ps,native);assert.strictEqual(f.cfg[pendingKey],false);
assert(f.logs.includes("LUMEN_FIRST_LOGIN=native-ready"));
f=fixture(1);f.cfg[pendingKey]=true;vm.runInNewContext(rescue,f.ctx);
checkPanel(f.ps[0],0);assert.equal(f.ds[0].entries[image],aurora);
f=stockFixture();f.cfg["kdeglobals/KDE/LookAndFeelPackage"]="org.lumen.fusion2.light.desktop";
vm.runInNewContext(rescue,f.ctx);checkPanel(f.ps[0],0);
assert.strictEqual(f.cfg[pendingKey],false);
console.log("FUSION2_R4_FIRST_LOGIN_MOCK=pass (fresh stock, native, preservation, failure/retry, multiscreen, light)");
