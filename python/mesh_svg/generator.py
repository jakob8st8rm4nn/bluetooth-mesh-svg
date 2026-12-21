"""Dependency-free logical Bluetooth mesh SVG renderer (Python 3.10+)."""
from html import escape
from math import hypot
import re
from collections import defaultdict
from collections.abc import Mapping

BG, TEXT, MUTED = '#15191f', '#edf2f7', '#a6b0bd'
BLUE, GREEN, RED, GRAY = '#65a9e3', '#48bc98', '#bb656a', '#8495a8'
W, H, AW, AH, GAP, PAD = 224, 110, 270, 90, 48, 24
DEVICE_GAP = 24
UNGROUPED_CARD_GAP = 76
GROUP_GAP = 32
# Outer lane / lamp / internal corridor / gateway / BLE corridor / adapter.
LX, LG, CX = 155, 485, 1040
WIDTH = 2*CX

DEFAULT_LABELS = {
    'lamp': 'LIGHT', 'gateway': 'GATEWAY', 'adapter': 'BLUETOOTH ADAPTER',
    'reachable': 'Reachable', 'unreachable': 'Unreachable', 'connected': 'Connected',
    'online': 'Online', 'offline': 'Offline', 'disabled': 'Disabled', 'unknown': 'Unknown',
    'mesh_id': 'Mesh ID', 'mac': 'MAC', 'rssi': 'RSSI',
    'diagram': 'Bluetooth mesh',
    'select_hint': 'Tap or hover over a device',
    'missing_routes': '{count} connection(s) without a clear path',
}


# Interpolate between fixed color anchors, not discrete availability levels.
GROUP_COLORS = (RED, '#d58a55', '#cfb65d', '#93b97b', GREEN)


def _group_color(online, total):
    scaled = 4 * online / total
    i = min(3, int(scaled))
    f = scaled - i
    a, b = GROUP_COLORS[i:i+2]
    return '#' + ''.join(f'{int(int(a[k:k+2],16)*(1-f) + int(b[k:k+2],16)*f + .5):02x}' for k in (1,3,5))


def node_key(kind, key):
    """Stable viewer key for an adapter ('a') or device ('d') input key."""
    if kind not in ('a', 'd'):
        raise ValueError("Invalid node kind")
    return f"{kind}:{key!r}"


def _card_color(value):
    """Only literal hex colors; no external SVG paint references or markup."""
    if not isinstance(value, str) or not re.fullmatch(r'#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})', value):
        raise ValueError("Card colors must be #RGB or #RRGGBB")
    return value


def generate_mesh_svg(adapters, devices, ble_links, mesh_links, preferred=None, last=None, labels=None):
    """Return SVG. IDs are dict keys; BLE=(adapter,gateway,RSSI), mesh=(gateway,lamp).

    preferred and last map lamp IDs to gateway IDs. Missing preferred routes are
    deliberately not guessed: lamps without a confirmed route are unreachable.
    Historical routes to active gateways are drawn in red; lamps without an
    active gateway are placed below the divider.
    Every adapter and device requires a Boolean disabled field. Disabled nodes
    have no routes, and disabled devices appear below the divider.
    Mesh edges describe logical observations, not physical hops.
    labels optionally overrides English display strings, including viewer hints.
    An adapter or device may specify an appearance mapping with optional role,
    status, fill, stroke, role_color and status_color overrides. These affect
    only the card, never reachability, layout, routes or group colors. Disabled
    nodes retain the disabled status and colors; their role may be customized.
    """
    labels = {**DEFAULT_LABELS, **(labels or {})}
    preferred, last = preferred or {}, last or {}
    ble_links, mesh_links = list(ble_links), list(dict.fromkeys(mesh_links))
    for kind, records in (('Adapter', adapters), ('Device', devices)):
        for key, record in records.items():
            if not isinstance(record.get('disabled'), bool):
                raise ValueError(f"{kind} {key!r} must have a Boolean 'disabled' field")
    disabled_adapters = {key for key, adapter in adapters.items() if adapter['disabled']}
    disabled_devices = {key for key, device in devices.items() if device['disabled']}
    source = {g:a for a,g,r in ble_links}
    if len(source)!=len(ble_links) or any(a not in adapters or g not in devices for a,g,r in ble_links):
        raise ValueError('Invalid BLE links')
    if any(g not in source or d not in devices for g,d in mesh_links):
        raise ValueError('Invalid mesh links')
    ble_links = [(a,g,r) for a,g,r in ble_links if a not in disabled_adapters and g not in disabled_devices]
    if any(not adapters[a]['online'] for a,g,r in ble_links):
        raise ValueError('Invalid BLE links')
    source = {g:a for a,g,r in ble_links}
    mesh_links = [(g,d) for g,d in mesh_links if g in source and d not in disabled_devices]
    reach = defaultdict(list)
    for g,d in mesh_links:
        if g != d: reach[d].append(g)
    # Availability follows the confirmed route, never an advertisement or a flag.
    reachable = {d for d,g in preferred.items() if g in reach[d]}
    members = defaultdict(list)
    ungrouped = []
    for d in devices:
        if d in disabled_devices:
            ungrouped.append(d)
            continue
        if d in source: continue
        g = preferred.get(d) if d in reachable else last.get(d)
        if g in source and (d not in reachable or g in reach[d]): members[g].append(d)
        else: ungrouped.append(d)
    pos, group_boxes = {}, {}
    def gh(g): return max(H, len(members[g])*(H+DEVICE_GAP)-DEVICE_GAP)+2*PAD if members[g] else H
    # Evaluate side assignments and tightly packed ordered columns.
    aa=list(adapters); adapter_index={a:i for i,a in enumerate(aa)}
    device_index={d:i for i,d in enumerate(devices)}
    gg=sorted(source,key=lambda g:adapter_index[source[g]])
    step=AH+DEVICE_GAP; stack=(len(aa)-1)*step+AH if aa else 0
    best=None
    # Exhaustive search only for small networks; deterministic greedy fallback.
    masks = range(1 << len(gg)) if len(gg) <= 14 else [sum(1 << i for i in range(len(gg)) if i % 2)]
    for mask in masks:
        if mask&1: continue # mirror symmetry
        cols=[[g for i,g in enumerate(gg) if (mask>>i)&1==j] for j in range(2)]
        heights=[sum(gh(g)+GROUP_GAP for g in c) for c in cols]
        span=max(stack, max(heights)-GROUP_GAP, 0)
        center=80+span/2
        ay={a:center+(i-(len(aa)-1)/2)*step for i,a in enumerate(aa)}
        placements={}
        for j,col in enumerate(cols):
            yy=80+(span-max(0,heights[j]-GROUP_GAP))/2
            for g in col:
                placements[g]=(j,yy); yy+=gh(g)+GROUP_GAP
        cost=sum(abs(yy+gh(g)/2-ay[source[g]]) for g,(j,yy) in placements.items())+span*2
        if best is None or cost<best[0]: best=(cost,span,ay,placements)
    _,span,ay,placements=best
    for a,yy in ay.items(): pos['a',a]=(CX,yy,AW,AH)
    for g,(s,yy) in placements.items():
        h=gh(g); gx=LG if s==0 else WIDTH-LG; lx=LX if s==0 else WIDTH-LX
        pos['d',g]=(gx,yy+h/2,W,H)
        for i,d in enumerate(members[g]): pos['d',d]=(lx,yy+PAD+H/2+i*(H+DEVICE_GAP),W,H)
        left=min(lx,gx)-W/2-PAD if members[g] else gx-W/2-PAD
        right=max(lx,gx)+W/2+PAD if members[g] else gx+W/2+PAD
        if members[g]: group_boxes[g]=(left,yy,right-left,h)
    def bounds():
        boxes=[(x-w/2,y-h/2,x+w/2,y+h/2) for x,y,w,h in pos.values()]
        return boxes+[(x,y,x+w,y+h) for x,y,w,h in group_boxes.values()]
    main=bounds()
    center=(min(b[0] for b in main)+max(b[2] for b in main))/2 if main else CX
    divider=(max(b[3] for b in main)+GAP if main else 80) if ungrouped else None
    if ungrouped:
        y=divider+GAP
        pitch = W + UNGROUPED_CARD_GAP
        for i,d in enumerate(ungrouped):
            col=i%5; count=min(5,len(ungrouped)-i//5*5)
            pos['d',d]=(center+(col-(count-1)/2)*pitch,y+H/2+(i//5)*(H+DEVICE_GAP),W,H)
    boxes=bounds()
    if divider is not None: boxes.append((center,divider,center,divider))
    if not boxes: boxes=[(CX-150,80,CX+150,204)]
    lo=min(b[0] for b in boxes)-GAP; hi=max(b[2] for b in boxes)+GAP
    top=min(b[1] for b in boxes)-GAP; bottom=max(b[3] for b in boxes)+GAP
    height=bottom-top
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{hi-lo}" height="{height}" viewBox="{lo} {top} {hi-lo} {height}" role="img" aria-label="{escape(labels["diagram"], quote=True)}" data-select-hint="{escape(labels["select_hint"], quote=True)}" data-missing-routes="{escape(labels["missing_routes"], quote=True)}">',
         f'<rect x="{lo}" y="{top}" width="{hi-lo}" height="{height}" rx="12" fill="{BG}"/>',
         '<style>svg[data-missing-routes] .node:focus{outline:none} svg[data-missing-routes] .node:focus-visible > rect{stroke-width:3}</style>',
         '<g font-family="Arial,sans-serif" text-anchor="middle">']
    if disabled_adapters or disabled_devices:
        out.insert(1, '<defs><pattern id="mesh-disabled-stripes" width="13" height="13" '
                      'patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                      '<rect width="13" height="13" fill="#222429"/>'
                      '<rect width="5" height="13" fill="#ffffff" opacity=".045"/>'
                      '</pattern></defs>')
    def txt(x,y,t,size=13,color=TEXT,bold=False,max_width=None,extra=""):
        t = str(t)
        # Bound potentially wide strings without changing short text or card geometry.
        fit = (f' textLength="{max_width}" lengthAdjust="spacingAndGlyphs"'
               if max_width is not None and len(t)*size > max_width and
               sum(1.2 if ord(c)>255 else 1 if c in 'MWmw@%&' else .8 if c.isupper() else .65 for c in t)*size > max_width
               else '')
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{600 if bold else 400}"{fit}{extra}>{escape(str(t))}</text>')
    def ident(k): return k[0]+str((adapter_index if k[0]=='a' else device_index)[k[1]])
    if divider is not None:
        out.append(f'<line class="divider" x1="{lo+GAP}" x2="{hi-GAP}" y1="{divider}" y2="{divider}" stroke="{GRAY}" stroke-opacity=".65" stroke-width="1.5"/>')
    for g,(x,yy,w,h) in group_boxes.items():
        color = _group_color(sum(d in reachable for d in members[g]), len(members[g]))
        out.append(f'<rect class="region" data-group="{ident(("d",g))}" x="{x}" y="{yy}" width="{w}" height="{h}" rx="26" fill="{color}" fill-opacity=".055" stroke="{color}" stroke-opacity=".8" stroke-width="1.7" stroke-dasharray="8 7"/>')
    # Normal links use dedicated horizontal corridors. Alternatives are routed
    # by the viewer against the currently highlighted cards, not the faded ones.
    edges=[]
    def path(a,b,color,dash=False,alt=False,label=None):
        x,y,w,h=pos[a]; u,v,ww,hh=pos[b]; s=1 if u>x else -1
        sx,ex=x+s*w/2,u-s*ww/2
        # A single cubic, with a gentler approach to the gateway for RSSI space.
        mid=sx+(ex-sx)*(.12 if label else .5)
        pts=((sx,y),((sx+ex)/2,y),(mid,v),(ex,v))
        edges.append((a,b,color,dash,alt,label,pts))
    for a,g,r in ble_links: path(('a',a),('d',g),BLUE,label=f'{labels["rssi"]}: —' if r is None else f'{r} dBm')
    for g,ds in members.items():
        for d in ds: path(('d',g),('d',d),GREEN if d in reachable else RED,True)
    for d,n in devices.items():
        if d not in reachable and d not in source: continue
        for g in reach[d]:
            if d not in members[g]: path(('d',g),('d',d),GREEN,True,True)
    def samples(p):
        points=[]
        for i in range(0,len(p)-1,3):
            seg=p[i:i+4]
            count=max(2,int(sum(hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(seg,seg[1:]))/3)+1)
            points.extend(tuple(sum(c*q[k] for c,q in zip(((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3),seg)) for k in (0,1)) for t in (j/count for j in range(count+1)))
        return points
    normal={i:samples(e[-1]) for i,e in enumerate(edges) if not e[4]}
    slots={i:min(normal[i],key=lambda q:abs(abs(q[0]-p[-1][0])-60)) for i,(*_,label,p) in enumerate(edges) if label}
    label_positions=[]
    for i,(a,b,color,dash,alt,label,p) in enumerate(edges):
        d='M'+' '.join(map(str,p[0]))+''.join(' C'+' '.join(str(v) for q in p[j:j+3] for v in q) for j in range(1,len(p),3))
        out.append(f'<g class="edge" data-a="{ident(a)}" data-b="{ident(b)}" data-alt="{int(alt)}" data-label="{escape(label or "",quote=True)}" style="display:{"none" if alt else "inline"}" pointer-events="none">')
        path_index=len(out)
        out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{2.5 if dash else 3}" stroke-dasharray="{"8 7" if dash else "none"}" stroke-linecap="round"/>')
        if label:
            pts=normal[i]; lengths=[0.0]
            for u,v in zip(pts,pts[1:]): lengths.append(lengths[-1]+hypot(u[0]-v[0],u[1]-v[1]))
            fractions=[.5]+[.5+s*j*.02 for j in range(1,23) for s in (-1,1)]
            for f in fractions:
                x,y=pts[min(range(len(pts)),key=lambda j:abs(lengths[j]-f*lengths[-1]))]
                if any(abs(x-u)<98 and abs(y-v)<36 for u,v in label_positions): continue
                if any(abs(x-u)<98 and abs(y-v)<36 for j,(u,v) in slots.items() if j!=i): continue
                if any(abs(x-u)<w/2+51 and abs(y-v)<h/2+20 for u,v,w,h in pos.values()): continue
                if any(abs(x-u)<50 and abs(y-v)<19 for j,ps in normal.items() if j!=i for u,v in ps): continue
                break
            else: x,y=slots[i]
            # Interrupt only this stroke, preserving round caps at the label gap.
            inside=[j for j,(u,v) in enumerate(pts) if abs(x-u)<=47 and abs(y-v)<=16]
            start=lengths[max(0,inside[0]-1)]; end=lengths[min(len(pts)-1,inside[-1]+1)]
            out[path_index]=out[path_index].replace('stroke-dasharray="none"',f'pathLength="{lengths[-1]}" stroke-dasharray="{start} {end-start} {lengths[-1]}"')
            label_positions.append((x,y)); txt(x,y+5,label,15,BLUE,max_width=86)
        out.append('</g>')
    for key,(x,yy,w,h) in pos.items():
        typ,k=key; a=typ=='a'; g=not a and k in source; n=adapters[k] if a else devices[k]
        disabled = k in (disabled_adapters if a else disabled_devices)
        active = not disabled and (n['online'] if a else g or k in reachable)
        accent=(BLUE if a or g else GREEN) if active else RED
        fill=('#252b33' if a else '#18344b' if g else '#16392f') if active else '#392326'
        role=n.get('type',labels['adapter']) if a else labels['gateway' if g else 'lamp']
        status=labels[('online' if active else 'offline') if a else 'connected' if g else 'reachable' if active else 'unreachable']
        if disabled:
            status = labels['disabled']
            fill, accent = 'url(#mesh-disabled-stripes)', '#989ca4'
        stroke = '#62666e' if disabled else GRAY if a and active else accent
        appearance = n.get('appearance', {})
        if not isinstance(appearance, Mapping):
            raise ValueError(f"{typ}:{k!r}: appearance must be a mapping")
        for field in ('role', 'status'):
            if field in appearance and not isinstance(appearance[field], str):
                raise ValueError(f"{typ}:{k!r}: appearance.{field} must be a string")
        role = appearance.get('role', role)
        role_color = MUTED if a else accent
        status_color = accent
        if not disabled and appearance:
            status = appearance.get('status', status)
            fill, stroke, role_color, status_color = (
                _card_color(appearance[key]) if key in appearance else default
                for key, default in (('fill', fill), ('stroke', stroke),
                                     ('role_color', role_color), ('status_color', status_color)))
        selection_key = escape(node_key(typ, k), quote=True)
        out.append(f'<g class="node" data-id="{ident(key)}" data-key="{selection_key}" tabindex="0" role="button" aria-label="{escape(n["name"],quote=True)}" style="cursor:pointer"><title>{escape(n["name"])}</title>')
        top=yy-h/2
        out.append(f'<rect x="{x-w/2}" y="{top}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
        txt(x,top+18,role,10,role_color,max_width=w-16)
        name=n['name']
        # Static SVG uses a conservative width estimate; the viewer refines it
        # with actual browser font metrics, without changing glyph proportions.
        def width(c):
            return 16*(1.2 if ord(c)>255 else 1 if c in 'MWmw@%&' else .8 if c.isupper() else .65)
        shown=name
        remaining=w-16-width('…')
        if sum(map(width,name))>w-16:
            for i,c in enumerate(name):
                remaining-=width(c)
                if remaining<0:
                    shown=name[:i]+'…'; break
        txt(x,top+40,shown,16,'#a9adb5' if disabled else TEXT,True,extra=' class="device-name"')
        if not a: txt(x,top+60,labels['mesh_id']+': '+str(n['mesh_id']),13,MUTED,max_width=w-16)
        txt(x,top+(59 if a else 79),labels['mac']+': '+(n.get('mac') or labels['unknown']),12,MUTED,max_width=w-16); txt(x,top+(79 if a else 99),status,13,status_color,max_width=w-16); out.append('</g>')
    out.append('</g></svg>'); return '\n'.join(out)

