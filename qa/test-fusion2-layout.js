const fs=require("fs"),vm=require("vm"),assert=require("assert");
const root=process.argv[2]+"/overlay";
const layout=fs.readFileSync(root+"/usr/share/lumen/layout.js","utf8");
const first=fs.readFileSync(root+"/usr/share/plasma/look-and-feel/org.lumen.signature.desktop/contents/layouts/org.kde.plasma.desktop-layout.js","utf8");
const ensure=fs.readFileSync(root+"/usr/share/lumen/fusion2/ensure-displays.js","utf8");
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
        remove(){ps.splice(ps.indexOf(this),1);}
        addWidget(type){if(type.endsWith("."+error))throw Error("injected");
            const w={type,writeConfig(k,v){this[k]=v;}};this.widgets.push(w);return w;}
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
