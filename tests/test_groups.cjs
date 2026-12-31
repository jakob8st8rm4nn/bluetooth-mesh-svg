/* Dependency-free viewer contract test: use a small graph and real viewer.
 * Geometry is covered separately by Python and browser fixture tests. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
function element(dataset={}, attrs={}, children={}) {
  return {dataset, attrs, style:{}, events:{}, parentNode:null,
    append(n){n.parentNode=this;},
    querySelector(sel){return children[sel] ?? null;},
    getAttribute(k){return this.attrs[k] ?? null;},
    setAttribute(k,v){this.attrs[k]=String(v);},
    addEventListener(k,fn){this.events[k]=fn;},
    getRootNode(){return {};},
  };
}
const nodes = ['a0','d0','d1','d2','d3','a1'].map((id,i)=>element(
  {id,key:'key-'+id}, {}, {
    rect:{getBBox:()=>({x:i*300,y:0,width:100,height:50})},
    title:{textContent:id},
  }));
let writes=0;
function edge(a,b,alt='0') {
  const p=element({}, {d:'M0 25 L50 25'});
  p.getTotalLength=()=>50;
  p.getPointAtLength=l=>({x:l,y:25});
  p.getBBox=()=>({x:0,y:25,width:50,height:0});
  p.setAttribute=(k,v)=>{writes++;p.attrs[k]=v;};
  return element({a,b,alt}, {}, {path:p});
}
const edges=[edge('a0','d0'),edge('d0','d1'),edge('d0','d2'),edge('d0','d3','1'),edge('a1','d3')];
const regions=[element({group:'d0'}), element({group:'d3'})];
const svg=element({selectHint:'select',missingRoutes:'missing {count}'},{viewBox:'0 0 2000 200'});
svg.querySelectorAll=sel=>({'.node':nodes,'.edge':edges,'.region':regions}[sel]);
nodes.forEach(n=>svg.append(n));
const ctx={document:{createElementNS:()=>element()}};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(__dirname,'../python/mesh_svg/viewer.js'),'utf8'),ctx);
const viewer=ctx.mountMesh(svg,{textContent:''});
assert.equal(svg.getAttribute("role"), "group", "mounted SVG exposes interactive nodes");
const visible=()=>nodes.filter(n=>n.style.opacity==='1').map(n=>n.dataset.id);
const shown=()=>edges.filter(e=>e.style.display==='inline').map(e=>[e.dataset.a,e.dataset.b].join(':'));
const primaryRoutes=['a0:d0','d0:d1','d0:d2','a1:d3'];
const dimmedTopology=()=> {
  assert.deepEqual(shown(),primaryRoutes);
  assert.ok(edges.every(e=>e.style.opacity==='.12'));
  assert.ok(regions.every(r=>r.style.opacity==='.15'));
};
assert.deepEqual(visible(),nodes.map(n=>n.dataset.id));
assert.deepEqual(shown(),primaryRoutes);
const after=writes;
// Gateway and its lamp belong to the same group, but their route and
// the gateway's physical region must not be emphasized.
viewer.highlightKeys(['key-d0','key-d1']);
assert.deepEqual(visible(),['d0','d1']);
dimmedTopology();
assert.equal(writes,after,'a group change must not rewrite paths');
viewer.highlightKeys(['key-d1']);
assert.deepEqual(visible(),['d1']);
dimmedTopology();
viewer.highlightKeys(['key-d1','key-d1']);
assert.equal(writes,after,'group changes and identical sets must not reroute');
viewer.highlightKeys(null);
assert.deepEqual(visible(),nodes.map(n=>n.dataset.id));
assert.ok(edges.every(e=>e.style.opacity==='1'));
assert.ok(regions.every(r=>r.style.opacity==='1'));
assert.equal(writes,after,'clearing an unpinned group must not reroute');
viewer.highlightKeys(['key-d1']);
assert.equal(writes,after);
nodes[3].events.pointerenter({pointerType:'mouse'});
assert.deepEqual(visible(),['a0','d0','d2']);
assert.equal(viewer.selectedKey,null);
nodes[3].events.pointerleave();
assert.deepEqual(visible(),['d1']);
dimmedTopology();
viewer.selectKey('key-d2');
assert.equal(viewer.selectedKey,'key-d2');
assert.deepEqual(visible(),['a0','d0','d2']);
assert.ok(edges.every(e=>e.style.opacity==='1'));
assert.equal(regions[0].style.opacity,'1');
viewer.highlightKeys(['key-d1','key-d1']);
assert.equal(viewer.selectedKey,'key-d2','identical group keeps the pin');
viewer.selectKey('key-d3');
assert.ok(visible().includes('d0'),'alternative gateway remains in focus');
assert.ok(visible().includes('a0') && visible().includes('a1'));
viewer.reset();
assert.deepEqual(visible(),['d1']);
dimmedTopology();
viewer.selectKey('key-d2');
viewer.highlightKeys(['key-d1','key-d2','missing']);
assert.equal(viewer.selectedKey,null);
assert.deepEqual(visible(),['d1','d2']);
dimmedTopology();
const restored=writes;
viewer.highlightKeys([]);
assert.deepEqual(visible(),[]);
dimmedTopology();
assert.equal(writes,restored);
viewer.highlightKeys(null);
assert.deepEqual(visible(),nodes.map(n=>n.dataset.id));
assert.deepEqual(shown(),primaryRoutes);
assert.ok(edges.every(e=>e.style.opacity==='1'));
assert.ok(regions.every(r=>r.style.opacity==='1'));
assert.equal(writes,restored);
console.log('Group highlighting and independent focus: OK');

// Hovering must never mark a selection; pinning an already-hovered node
// must update the visible tint even when focus does not need rerouting.
viewer.highlightKeys(null);
viewer.reset();
const selected=()=>nodes.filter(n=>n.getAttribute('aria-pressed')==='true').map(n=>n.dataset.id);
nodes[3].events.pointerenter({pointerType:'mouse'});
assert.deepEqual(selected(),[]);
nodes[3].events.click({stopPropagation(){}});
assert.deepEqual(selected(),['d2']);
viewer.selectKey('key-d3');
assert.deepEqual(selected(),['d3']);
viewer.reset();
assert.deepEqual(selected(),[]);
console.log('Pinned selection tint is independent of hover: OK');
