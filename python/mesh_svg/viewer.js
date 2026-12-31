/* Dependency-free viewer for Python-generated inline SVG. */
function mountMesh(svg, info) {
  const nodes=[...svg.querySelectorAll('.node')], edges=[...svg.querySelectorAll('.edge')], regions=[...svg.querySelectorAll('.region')];
  const ns=svg.namespaceURI, parent=nodes[0]?.parentNode || svg;
  // The static image becomes a group of interactive, accessible buttons.
  svg.setAttribute('role','group');
  const layer=()=>{const g=document.createElementNS(ns,'g');parent.append(g);return g};
  const faded=layer(), lines=layer(), activeNodes=layer();
  const boxes=new Map(nodes.map(n=>[n.dataset.id,n.querySelector('rect').getBBox()]));
  // Measure device names in the actual font; never stretch or squeeze glyphs.
  nodes.forEach(n=>{
    const text=n.querySelector('.device-name');if(!text)return;
    const full=n.getAttribute('aria-label'),max=+text.getAttribute('data-max-width') || boxes.get(n.dataset.id).width-16;
    text.textContent=full;
    if(text.getComputedTextLength()>max){
      const chars=Array.from(full);let lo=0,hi=chars.length;
      while(lo<hi){const mid=Math.ceil((lo+hi)/2);text.textContent=chars.slice(0,mid).join('')+'…';
        if(text.getComputedTextLength()<=max)lo=mid;else hi=mid-1;}
      text.textContent=chars.slice(0,lo).join('')+'…';
    }
  });
  const base=new Map(edges.map(e=>[e,e.querySelector('path').getAttribute('d')]));
  const adapters=new Set(nodes.filter(n=>n.dataset.id.startsWith('a')).map(n=>n.dataset.id));
  const byKey=new Map(nodes.map(n=>[n.dataset.key,n.dataset.id]));
  const byId=new Map(nodes.map(n=>[n.dataset.id,n]));
  const primary=edges.filter(e=>e.dataset.alt==='0');
  let locked=null, expandedView=null, highlighted=null, groupVisible=null, lastFocus, lastResult;
  function port(b,u){return [b.x+b.width/2+u[0]*b.width/2,b.y+b.height/2+u[1]*b.height/2]}
  function sample(p,step=5){const len=p.getTotalLength();return Array.from({length:Math.ceil(len/step)+1},(_,i)=>p.getPointAtLength(Math.min(len,i*step)))}
  function hit(p,b,pad){return p.x>b.x-pad&&p.x<b.x+b.width+pad&&p.y>b.y-pad&&p.y<b.y+b.height+pad}
  function route(e,visible){
    const path=e.querySelector('path'), a=boxes.get(e.dataset.a), b=boxes.get(e.dataset.b);
    const obstacles=[...visible].filter(k=>k!==e.dataset.a&&k!==e.dataset.b).map(k=>boxes.get(k));
    const safe=()=>{const ps=sample(path);return !ps.some((p,i)=>obstacles.some(b=>hit(p,b,15))||(i>0&&i<ps.length-1&&(hit(p,a,-1)||hit(p,b,-1))))};
    path.setAttribute('d',base.get(e));if(safe())return true;
    const dirs=[[1,0],[-1,0],[0,1],[0,-1]], bounds=baseBounds;
    let best=null;
    for(const extra of [0,400]){
    for(const u of dirs)for(const v of dirs){const p=port(a,u),q=port(b,v),dist=Math.hypot(q[0]-p[0],q[1]-p[1]);
      for(const f of [.28,.5,.75,1,1.35]){const k=Math.max(55,dist*f),d=`M${p.join(' ')} C${p[0]+u[0]*k} ${p[1]+u[1]*k} ${q[0]+v[0]*k} ${q[1]+v[1]*k} ${q.join(' ')}`;
        path.setAttribute('d',d);const len=path.getTotalLength();if(best&&len>=best.len)continue;
        const r=path.getBBox();if(r.x<bounds.x-extra||r.y<bounds.y-extra||r.x+r.width>bounds.x+bounds.width+extra||r.y+r.height>bounds.y+bounds.height+extra)continue;
        if(safe())best={d,len};
      }
    }
    if(best)break;
    }
    if(best){path.setAttribute('d',best.d);return true}return false;
  }
  const originalView=svg.getAttribute('viewBox');
  const [vx,vy,vw,vh]=originalView.split(/\s+/).map(Number),baseBounds={x:vx,y:vy,width:vw,height:vh};
  function focus(id, groupChanged=false){
    nodes.forEach(n=>n.setAttribute('aria-pressed',String(n.dataset.id===locked)));
    const sameFocus=id===lastFocus && lastResult;
    if(sameFocus && !groupChanged) return lastResult;
    lastFocus=id;
    // Keep logical highlights independent of the physical route layout.
    const groupView=!id && groupVisible!==null;
    const visible=new Set(id?[id]:byId.keys()), active=new Set();
    const include=e=>{active.add(e);visible.add(e.dataset.a);visible.add(e.dataset.b)};

    if(id){edges.filter(e=>e.dataset.a===id||e.dataset.b===id).forEach(include);
      if(adapters.has(id))primary.filter(e=>visible.has(e.dataset.a)&&!adapters.has(e.dataset.a)).forEach(include);
      else edges.filter(e=>adapters.has(e.dataset.a)&&visible.has(e.dataset.b)).forEach(include);
    }
    const emphasized=groupView?groupVisible:visible;
    const root=svg.getRootNode(), focused=root.activeElement;
    nodes.forEach(n=>{
      const show=emphasized.has(n.dataset.id), layer=show?activeNodes:faded;
      n.style.opacity=show?'1':'.12';
      if(n.parentNode!==layer) layer.append(n);
    });
    // Moving a focused SVG node between layers can blur it.
    if(nodes.includes(focused) && root.activeElement!==focused) focused.focus({preventScroll:true});
    regions.forEach(r=>r.style.opacity=!groupView&&visible.has(r.dataset.group)?'1':'.15');
    edges.forEach(e=>e.style.opacity=groupView?'.12':'1');
    // If only the group changed, the existing paths, labels and viewBox are still valid.
    if(sameFocus) return lastResult;
    const shown=[];let missing=0;
    edges.forEach(e=>{if(e.parentNode!==lines)lines.append(e);const want=id?active.has(e):e.dataset.alt==='0';e.style.display=want?'inline':'none';if(!want)return;
      if(!id){e.querySelector('path').setAttribute('d',base.get(e));shown.push(e)}else if(route(e,visible))shown.push(e);else{e.style.display='none';missing++}
    });
    if(expandedView && svg.getAttribute('viewBox')===expandedView)svg.setAttribute('viewBox',originalView);
    expandedView=null;
    if(id){
      let x=vx,y=vy,right=vx+vw,bottom=vy+vh;
      shown.forEach(e=>{const b=e.querySelector('path').getBBox();x=Math.min(x,b.x-16);y=Math.min(y,b.y-16);right=Math.max(right,b.x+b.width+16);bottom=Math.max(bottom,b.y+b.height+16)});
      if(x<vx||y<vy||right>vx+vw||bottom>vy+vh){
        if(svg.getAttribute('viewBox')===originalView){expandedView=[x,y,right-x,bottom-y].join(' ');svg.setAttribute('viewBox',expandedView)}
      }
    }
    const paths=shown.map(e=>sample(e.querySelector('path'))), labels=[];
    // Reserve a point on the curved gateway approach, not a straight segment.
    const slots=new Map(shown.filter(e=>e.dataset.label).map(e=>{const p=e.querySelector('path'),end=p.getPointAtLength(p.getTotalLength()),ps=sample(p,2);return [e,ps.reduce((a,b)=>Math.abs(Math.abs(b.x-end.x)-60)<Math.abs(Math.abs(a.x-end.x)-60)?b:a)]}));
    shown.forEach((e,i)=>{if(!e.dataset.label)return;e.querySelector('text')?.remove();const path=e.querySelector('path'),len=path.getTotalLength();let p;
      for(const t of [.5,...Array.from({length:22},(_,j)=>[.5-(j+1)*.02,.5+(j+1)*.02]).flat()]){const q=path.getPointAtLength(len*t);
        if(labels.some(b=>Math.abs(q.x-b.x)<98&&Math.abs(q.y-b.y)<36))continue;
        if([...slots].some(([other,b])=>other!==e&&Math.abs(q.x-b.x)<98&&Math.abs(q.y-b.y)<36))continue;
        if([...visible].some(k=>{const b=boxes.get(k);return q.x>b.x-51&&q.x<b.x+b.width+51&&q.y>b.y-20&&q.y<b.y+b.height+20}))continue;
        if(paths.some((ps,j)=>j!==i&&ps.some(b=>Math.abs(q.x-b.x)<50&&Math.abs(q.y-b.y)<19)))continue;p=q;break;
      }
      if(!p)p=slots.get(e);labels.push(p);
      const add=(tag,attrs,text)=>{const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));if(text)n.textContent=text;e.append(n)};
      const inside=sample(path,2).map((q,j)=>({q,l:Math.min(len,j*2)})).filter(({q})=>Math.abs(q.x-p.x)<=47&&Math.abs(q.y-p.y)<=16);
      const start=inside.length?Math.max(0,inside[0].l-2):0,end=inside.length?Math.min(len,inside[inside.length-1].l+2):0;
      path.setAttribute('pathLength',len);path.setAttribute('stroke-dasharray',`${start} ${end-start} ${len}`);
      add('text',{x:p.x,y:p.y+5,'font-size':15,fill:'#65a9e3',class:'rssi-label','text-anchor':'middle'},e.dataset.label);
      const text=e.querySelector('text');if(text.getComputedTextLength()>86){text.setAttribute('textLength',86);text.setAttribute('lengthAdjust','spacingAndGlyphs')}
    });
    const n=byId.get(id);info.textContent=(n?n.querySelector('title').textContent:svg.dataset.selectHint)+(missing?' · '+svg.dataset.missingRoutes.replaceAll('{count}',String(missing)):'');
    return lastResult={missing,unlabelled:0};
  }
  nodes.forEach(n=>{const id=n.dataset.id,toggle=()=>{locked=locked===id?null:id;focus(locked)};
    n.addEventListener('pointerenter',e=>{if(!locked&&e.pointerType==='mouse')focus(id)});n.addEventListener('pointerleave',()=>{if(!locked)focus(null)});
    n.addEventListener('click',e=>{e.stopPropagation();toggle()});n.addEventListener('keydown',e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();toggle()}});
  });
  svg.addEventListener('click',()=>{locked=null;focus(null)});focus(null);
  return {focus,reset:()=>{locked=null;focus(null)},originalView,
    highlightKeys(keys){
      const next=keys==null?null:new Set(keys);
      if(next===null&&highlighted===null ||
         next!==null&&highlighted!==null&&next.size===highlighted.size&&[...next].every(key=>highlighted.has(key))) return lastResult;
      highlighted=next;groupVisible=next===null?null:new Set([...next].map(key=>byKey.get(key)).filter(Boolean));
      locked=null;
      return focus(locked,true);
    },
    get selectedKey(){return byId.get(locked)?.dataset.key ?? null},
    selectKey(key){
      const id=byKey.get(key)??null;
      locked=id;
      return focus(locked);
    }
  };
}
