"""Synthetic mesh snapshots used by the regression tests."""
from mesh_svg import generate_mesh_svg

NAMES=['Deckenleuchte','Stehleuchte','Treppenhaus','Flur','Küche','Vitrine','Wohnzimmer','Esstisch','Leselampe','Sideboard','Arbeitsplatte','Kücheninsel','Kinderzimmer','Schlafzimmer','Badezimmer','Garderobe','Eingang','Abstellraum','Terrasse','Garage','Keller','Büro','Gästezimmer','Balkon','Werkstatt','Spiegelleuchte','Nachttisch','Ankleide','Wandleuchte','Hauswirtschaft']

def example(n,a,g):
    adapters={i:dict(name='Raspberry Pi · hci0' if i==0 else f'ESP32 Proxy {i:02}',mac=f'02:00:00:01:{i//256:02X}:{i%256:02X}',type='LOCAL BLUETOOTH ADAPTER' if i==0 else 'BLUETOOTH PROXY',online=True,disabled=False) for i in range(a)}
    devices={i:dict(name=NAMES[(i-1)%len(NAMES)]+(f' {1+(i-1)//len(NAMES)}' if i>len(NAMES) else ''),mac=f'02:00:00:02:{i//256:02X}:{i%256:02X}',mesh_id=i,disabled=False) for i in range(1,n+1)}
    ble=[((i-1)%a,i,-45-(i*7)%34) for i in range(1,g+1)]
    links=[]; preferred={}; last={}
    for i in range(g+1,n+1):
        if not g: continue
        p=1+(i-g-1)%g
        if i%7!=0:
            preferred[i]=p; last[i]=p
            for k in {p,1+p%g,1+(p+2)%g} if i%3==0 else {p,1+p%g} if i%2==0 else {p}: links.append((k,i))
        else: last[i]=p
    return adapters,devices,ble,links,preferred,last

def uneven():
    a,d,b,m,p,l=example(50,5,12)
    for i in a: a[i].update(name=f'ESP32 Proxy {i+1:02}',type='BLUETOOTH PROXY')
    owners=[0]*4+[1]*3+[2]*2+[3]*2+[4]
    b=[(owners[i-1],i,r) for _,i,r in b]
    m=[];p={};l={}; i=13
    for g,count in enumerate([0,1,7,2,5,0,9,1,4,3,6,0],1):
        for _ in range(count):
            if i not in [16,22,29,36,43,49]:
                p[i]=g; l[i]=g; m.append((g,i))
                if i%2==0:m.append((g%12+1,i))
                if i%3==0:m.append(((g+4)%12+1,i))
            else:l[i]=g
            i+=1
    assert i==51
    return a,d,b,m,p,l

CASES={'001':example(1,1,1),'006':example(6,2,2),'020':example(20,3,4),'030':example(30,5,10),'050':uneven(),'100':example(100,20,32),'200':example(200,30,50),'empty':({}, {}, [], [], {}, {}),'no_gateway':example(4,2,0)}
# Mixed: current route, historical active/inactive gateway and never assigned.
a,d,b,m,p,l=example(8,2,2)
b=[b[0]]; m=[(1,3),(1,4)]; p={3:1,4:1}; l={3:1,4:1,5:1,6:2}
CASES['mixed']=(a,d,b,m,p,l)
# Same lamp and retained last gateway through successive independent snapshots.
a,d,b,m,p,l=example(2,1,1)
CASES['transition_online']=(a,d,b,[(1,2)],{2:1},{2:1})
CASES['transition_unreachable']=(a,d,b,[],{},{2:1})
CASES['transition_disconnected']=(a,d,[],[],{},{2:1})
CASES['transition_reconnected']=(a,d,b,[],{},{2:1})

# Five equally sized groups illustrate all color anchors, excluding the gateway.
a,d,b,_,_,_=example(25,2,5)
m=[]; p={}; l={}
for g in range(1,6):
    for j in range(4):
        lamp=6+(g-1)*4+j
        l[lamp]=g
        if j<g-1:
            p[lamp]=g; m.append((g,lamp))
CASES['group_colors']=(a,d,b,m,p,l)

# A caller-owned translation example; the library itself only contains English.
GERMAN_LABELS = {
    'lamp': 'LAMPE', 'gateway': 'GATEWAY', 'adapter': 'BLUETOOTH-ADAPTER',
    'reachable': 'Erreichbar', 'unreachable': 'Nicht erreichbar', 'connected': 'Verbunden',
    'online': 'Online', 'offline': 'Offline', 'unknown': 'Unbekannt',
    'mesh_id': 'Mesh-ID', 'mac': 'MAC', 'rssi': 'RSSI',
    'diagram': 'Bluetooth-Mesh', 'select_hint': 'Gerät antippen oder mit der Maus darüberfahren',
    'missing_routes': '{count} Verbindung(en) ohne freien Kurvenweg',
}

def german_svg(args):
    a,*rest=args
    roles={'LOCAL BLUETOOTH ADAPTER':'LOKALER BLUETOOTH-ADAPTER', 'BLUETOOTH PROXY':'BLUETOOTH-PROXY'}
    a={k:dict(v,type=roles.get(v.get('type'),v.get('type','BLUETOOTH-ADAPTER'))) for k,v in a.items()}
    return generate_mesh_svg(a,*rest,labels=GERMAN_LABELS)

