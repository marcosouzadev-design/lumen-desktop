// Mock Plasma API: source-level checks, not a substitute for real desktop QA.
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const source = fs.readFileSync(process.argv[2], "utf8");
function run({screens=1,missing=false,fail=false}={}) {
    const old = {removed:false,remove(){this.removed=true}};
    const created=[];
    class Panel {
        constructor(){this.items=[];this.removed=false;created.push(this)}
        addWidget(type){
            if(fail && type.endsWith(".trash")) throw Error("mock failure");
            const w={type,config:{},writeConfig(k,v){this.config[k]=v}};
            this.items.push(w);return w;
        }
        remove(){this.removed=true}
    }
    const types=["kickoff","appmenu","panelspacer","systemtray","digitalclock","icontasks","trash"].map(x=>"org.kde.plasma."+x);
    if(missing)types.pop();
    let error=null;
    try {vm.runInNewContext(source,{Panel,panels:()=>[old],screenCount:screens,knownWidgetTypes:types,applicationExists:()=>true,print:()=>{}})} catch(e){error=e}
    return {old,created,error};
}
let result=run();
assert.equal(result.error,null);
assert.equal(result.old.removed,true);
assert.equal(result.created.length,2);
assert.equal(result.created[0].location,"top");
assert.equal(result.created[0].items.length,5);
assert.equal(result.created[1].location,"bottom");
assert.equal(result.created[1].lengthMode,"fit");
assert.equal(result.created[1].alignment,"center");
assert.equal(result.created[1].items[0].config.launchers.length,4);
for(const screens of [2,3]){
    result=run({screens});assert.equal(result.error,null);assert.equal(result.old.removed,true);
    assert.equal(result.created.length,2);assert.ok(result.created.every(p=>p.screen===0));
}
for(const options of [{screens:0},{missing:true},{fail:true}]){
    result=run(options);
    assert.ok(result.error);
    assert.equal(result.old.removed,false);
    assert.ok(result.created.every(p=>p.removed));
}
console.log("SIGNATURE_LAYOUT_MOCK=pass (6 scenarios)");
