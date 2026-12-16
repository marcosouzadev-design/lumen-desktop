const fs=require("fs"),vm=require("vm"),assert=require("assert");
const root=process.argv[2]+"/overlay";
const layout=fs.readFileSync(root+"/usr/share/lumen/layout.js","utf8");
const first=fs.readFileSync(root+"/usr/share/plasma/look-and-feel/org.lumen.signature.desktop/contents/layouts/org.kde.plasma.desktop-layout.js","utf8");
function fixture(screens=1,existing=false,fail=""){
 const ps=[],ds=Array.from({length:screens},()=>({writeConfig(k,v){this[k]=v;}}));
 const known=["panelspacer","kickoff","icontasks","systemtray","digitalclock"].map(n=>"org.kde.plasma."+n);
 class Panel{constructor(){this.widgets=[];ps.push(this);}remove(){ps.splice(ps.indexOf(this),1);}addWidget(type){if(type.endsWith("."+fail))throw Error("injected");const w={type,writeConfig(k,v){this[k]=v;}};this.widgets.push(w);return w;}}
 if(existing)new Panel();
 const old=ps[0];
 const ctx={screenCount:screens,knownWidgetTypes:known,panels:()=>ps,Panel,applicationExists:()=>true,desktopForScreen:i=>ds[i],print:()=>{},loadTemplate:()=>new Panel()};
 return {ps,ds,old,ctx};
}
for(const screens of [1,2]){
 const f=fixture(screens);vm.runInNewContext(first,f.ctx);
 assert.equal(f.ps.length,1);
 const p=f.ps[0];assert.equal(p.location,"bottom");assert.equal(p.height,48);assert.equal(p.lengthMode,"fill");assert.equal(p.screen,0);
 assert.equal(p.widgets.map(w=>w.type.split(".").pop()).join(","),"panelspacer,kickoff,icontasks,panelspacer,systemtray,digitalclock");
 const superMenu=p.widgets[1];
 const expected={icon:"lumen-desktop",menuLabel:"",appNameFormat:0,
   favoritesDisplay:0,applicationsDisplay:1,alphaSort:true,primaryActions:3,
   showActionButtonCaptions:true,compactMode:false,switchCategoryOnHover:false,pin:false};
 for(const [key,value] of Object.entries(expected))assert.strictEqual(superMenu[key],value,key);
 assert(!Object.hasOwn(superMenu,"favorites"));
 assert(!Object.hasOwn(superMenu,"favoritesPortedToKAstats"));
 assert(!Object.hasOwn(superMenu,"systemFavorites"));
 assert(p.widgets[2].launchers.includes("applications:lumen-center.desktop"));
 for(const d of f.ds)assert.equal(d.Image,"file:///usr/share/lumen/branding/aurora-dark.svg");
}
let f=fixture(1,true);vm.runInNewContext(first,f.ctx);assert.strictEqual(f.ps[0],f.old);assert.equal(f.ps.length,1);assert(!f.ds[0].Image);
f=fixture(1,true,"systemtray");assert.throws(()=>vm.runInNewContext(layout,f.ctx));assert.equal(f.ps.length,1);assert.strictEqual(f.ps[0],f.old);
f=fixture(1,true);f.ctx.knownWidgetTypes.pop();assert.throws(()=>vm.runInNewContext(layout,f.ctx));assert.strictEqual(f.ps[0],f.old);
console.log("FUSION2_LAYOUT_MOCK=pass (5 scenarios)");
console.log("FUSION2_SUPER_NATIVE_CONFIG=pass; runtime pending");
