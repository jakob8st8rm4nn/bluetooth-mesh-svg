import unittest
from itertools import combinations
from xml.etree import ElementTree as ET
from fixtures import CASES, german_svg, example
from mesh_svg import generate_mesh_svg
from mesh_svg.generator import CX
from geometry import samples, rect, overlap
NS={'s':'http://www.w3.org/2000/svg'}
class MeshTests(unittest.TestCase):
 def test_disabled_nodes_are_striped_and_excluded_from_routes(self):
  adapters = {
   'active': {'name':'Active proxy', 'online':True, "disabled": False},
   'disabled': {'name':'Disabled proxy', 'online':True, 'disabled':True},
  }
  devices = {
   key: {'name': name, 'mesh_id': key, 'disabled': disabled}
   for key, name, disabled in (
    (1, 'Gateway', False), (2, 'Disabled lamp', True),
    (3, 'Lamp behind disabled proxy', False), (4, 'Disabled gateway', True),
    (5, 'Lamp behind disabled gateway', False),
   )
  }
  root = ET.fromstring(generate_mesh_svg(
   adapters, devices, [('active',1,-50),('disabled',3,-60),('active',4,-70)],
   [(1,2),(4,5)], {2:1,5:4}, {2:1,5:4}, {'disabled':'Deaktiviert'},
  ))
  nodes = {node.get('aria-label'):node for node in root.findall('.//s:g[@class="node"]',NS)}
  divider = float(root.find('.//s:line[@class="divider"]',NS).get('y1'))
  edges = root.findall('.//s:g[@class="edge"]',NS)
  self.assertEqual(len(edges), 1)
  for name in ('Disabled proxy', 'Disabled lamp', 'Disabled gateway'):
   node = nodes[name]
   self.assertEqual(node.findall('s:text',NS)[-1].text, 'Deaktiviert')
   self.assertEqual(node.find('s:rect',NS).get('fill'), 'url(#mesh-disabled-stripes)')
  for name in ('Disabled lamp', 'Lamp behind disabled proxy', 'Disabled gateway',
               'Lamp behind disabled gateway'):
   self.assertGreater(float(nodes[name].find('s:rect',NS).get('y')), divider)

 def test_disabled_flag_is_required_and_boolean(self):
  for adapters, devices, kind in (
   ({'proxy': {'name':'Proxy', 'online':False}}, {}, 'Adapter'),
   ({}, {1: {'name':'Lamp', 'mesh_id':1}}, 'Device'),
   ({'proxy': {'name':'Proxy', 'online':False, 'disabled':None}}, {}, 'Adapter'),
   ({}, {1: {'name':'Lamp', 'mesh_id':1, 'disabled':0}}, 'Device'),
  ):
   with self.subTest(adapters=adapters, devices=devices):
    with self.assertRaisesRegex(ValueError, rf"{kind} .* Boolean 'disabled' field"):
     generate_mesh_svg(adapters, devices, [], [])

 def test_cases(self):
  for name,args in CASES.items():
   with self.subTest(case=name):
    root=ET.fromstring(generate_mesh_svg(*args)); a,d,*_=args
    nodes={e.attrib['data-id']:rect(e.find('s:rect',NS)) for e in root.findall('.//s:g[@class="node"]',NS)}
    self.assertEqual(len(nodes),len(a)+len(d))
    for x,y in combinations(nodes.values(),2): self.assertFalse(overlap(x,y,12))
    edges=[]
    for e in root.findall('.//s:g[@class="edge"]',NS):
     if e.attrib['data-alt']=='1':continue
     pts=list(samples(e.find('s:path',NS).attrib['d'])); label=e.find('s:text',NS)
     if e.attrib['data-a'].startswith('a'):
      self.assertIsNotNone(label,(name,e.attrib))
      self.assertEqual(e.find('s:text',NS).text,e.attrib['data-label'])
      path=e.find('s:path',NS)
      self.assertEqual(path.attrib['d'].count(' C'),1)
      self.assertEqual(path.attrib['stroke-linecap'],'round')
      start,gap,total=map(float,path.attrib['stroke-dasharray'].split())
      self.assertTrue(0<start<start+gap<total)
      self.assertIsNone(e.find('s:rect',NS))
      cx=float(label.attrib['x']); cy=float(label.attrib['y'])-5
      x,y,u,v=cx-45,cy-14,cx+45,cy+14
      self.assertTrue(any(abs(px-(x+u)/2)<4 and abs(py-(y+v)/2)<4 for px,py in pts))
     edges.append((e.attrib['data-a'],e.attrib['data-b'],pts,None if label is None else (x,y,u,v)))
    for i,(a,b,pts,label) in enumerate(edges):
     for k,(x,y,u,v) in nodes.items():
      if k not in (a,b): self.assertFalse(any(x-12<px<u+12 and y-12<py<v+12 for px,py in pts),(name,a,b,k))
     if label:
      x,y,u,v=label
      for j,(_,_,other,ol) in enumerate(edges):
       if i!=j:
        self.assertFalse(any(x-1<px<u+1 and y-1<py<v+1 for px,py in other),(name,a,b,'RSSI'))
        if ol:self.assertFalse(overlap(label,ol,2))
 def test_selection_keys(self):
  adapters={1:{'name':'Adapter','online':False, "disabled": False}, '1':{'name':'Other','online':False, "disabled": False}}
  devices={1:{'name':'Lamp','mesh_id':1, "disabled": False}, '1':{'name':'Other lamp','mesh_id':2, "disabled": False}}
  def keys(a,d):
   root=ET.fromstring(generate_mesh_svg(a,d,[],[]))
   return {n.get('aria-label'):n.get('data-key') for n in root.findall('.//s:g[@class="node"]',NS)}
  initial=keys(adapters,devices)
  self.assertEqual(len(set(initial.values())),4)
  self.assertEqual(initial,keys(dict(reversed(list(adapters.items()))),dict(reversed(list(devices.items())))))
 def test_unknown_rssi(self):
  a,d,b,m,p,l=CASES['001']; b=[(b[0][0],b[0][1],None)]
  root=ET.fromstring(generate_mesh_svg(a,d,b,m,p,l))
  edge=root.find('.//s:g[@class="edge"]',NS)
  self.assertEqual(edge.find('s:text',NS).text,'RSSI: —')
 def test_group_colors(self):
  # Render the full scale, including endpoints, with the same opacities as the design.
  root=ET.fromstring(generate_mesh_svg(*CASES['group_colors']))
  colors={e.attrib['data-group']:e.attrib['stroke'] for e in root.findall('.//s:rect[@class="region"]',NS)}
  self.assertEqual(colors,dict(zip(('d0','d1','d2','d3','d4'),('#bb656a','#d58a55','#cfb65d','#93b97b','#48bc98'))))
  for e in root.findall('.//s:rect[@class="region"]',NS):
   self.assertEqual(e.attrib['fill'],e.attrib['stroke'])
   self.assertEqual(e.attrib['fill-opacity'],'.055')
   self.assertEqual(e.attrib['stroke-opacity'],'.8')
  # Equivalent ratios produce identical intermediate colors, not rounded percentage buckets.
  for online,total,expected in ((3,5,'#b7b769'),(6,10,'#b7b769'),(1,3,'#d39958')):
   a,d,b,_,_,_=example(total+1,1,1)
   l={i:1 for i in range(2,total+2)}; p={i:1 for i in range(2,online+2)}
   root=ET.fromstring(generate_mesh_svg(a,d,b,[(1,i) for i in p],p,l))
   self.assertEqual(root.find('.//s:rect[@class="region"]',NS).attrib['stroke'],expected)
  # A gateway itself and lamps assigned to a different gateway do not affect its ratio.
  a,d,b,_,_,_=example(4,1,2)
  root=ET.fromstring(generate_mesh_svg(a,d,b,[(1,3),(2,3)],{3:1},{3:1,4:2}))
  self.assertEqual({e.attrib['data-group']:e.attrib['stroke'] for e in root.findall('.//s:rect[@class="region"]',NS)}, {'d0':'#48bc98','d1':'#bb656a'})
  self.assertIsNone(ET.fromstring(generate_mesh_svg(*CASES['001'])).find('.//s:rect[@class="region"]',NS))
 def test_empty_groups(self):
  root=ET.fromstring(generate_mesh_svg(*CASES['050']))
  self.assertEqual(len(root.findall('.//s:rect[@class="region"]',NS)),9)
 def test_unassigned_and_centering(self):
  for name in ('no_gateway','mixed','empty','001','006','050'):
   with self.subTest(case=name):
    root=ET.fromstring(generate_mesh_svg(*CASES[name])); vx,vy,vw,vh=map(float,root.attrib['viewBox'].split())
    nodes={e.attrib['data-id']:e for e in root.findall('.//s:g[@class="node"]',NS)}
    center=vx+vw/2
    for k,e in nodes.items():
     if k.startswith('a'):
      x,y,u,v=rect(e.find('s:rect',NS)); self.assertEqual(v-y,162)
      if name=='no_gateway': self.assertAlmostEqual((x+u)/2,center)
    divider=root.find('.//s:line[@class="divider"]',NS)
    self.assertEqual(divider is not None,name in ('no_gateway','mixed'))
    if divider is not None:
     yy=float(divider.attrib['y1']); bottom=[]
     for k,e in nodes.items():
      x,y,u,v=rect(e.find('s:rect',NS))
      if y>yy: bottom.append((k,x,y,u,v))
      else: self.assertLess(v,yy)
     for row in {item[2] for item in bottom}:
      xs=[(x,u) for _,x,y,u,_ in bottom if y==row]
      self.assertAlmostEqual((min(x for x,u in xs)+max(u for x,u in xs))/2,center)
     self.assertEqual(len(bottom),4)
 def test_bottom_rows_are_centered_with_fixed_gap(self):
  # Cover a narrower row, a wider row, incomplete rows and singletons.
  for name,args in [('mixed',CASES['mixed']),('no_gateway',CASES['no_gateway'])]+[(str(n),example(n,2,0)) for n in (1,2,5,6,7,9,10,11)]+[('two_sides',example(12,2,4))]:
   if name=='two_sides':
    a,d,b,m,p,l=args; args=(a,d,b,[],{},{})
   with self.subTest(case=name):
    root=ET.fromstring(generate_mesh_svg(*args)); vx,vy,vw,vh=map(float,root.attrib['viewBox'].split())
    divider=root.find('.//s:line[@class="divider"]',NS); yy=float(divider.attrib['y1'])
    lower=[rect(e) for e in root.findall('.//s:g[@class="node"]/s:rect',NS) if float(e.attrib['y'])>yy]
    for y in {b[1] for b in lower}:
     row=sorted(b for b in lower if b[1]==y)
     self.assertAlmostEqual((row[0][0]+row[-1][2])/2,vx+vw/2)
     for a,b in zip(row,row[1:]): self.assertAlmostEqual(b[0]-a[2],76)
 def test_vertical_spacing(self):
  for name,args in CASES.items():
   with self.subTest(case=name):
    root=ET.fromstring(generate_mesh_svg(*args))
    nodes={e.attrib['data-id']:rect(e.find('s:rect',NS)) for e in root.findall('.//s:g[@class="node"]',NS)}
    adapters=sorted((b for k,b in nodes.items() if k.startswith('a')),key=lambda b:b[1])
    for a,b in zip(adapters,adapters[1:]): self.assertAlmostEqual(b[1]-a[3],24)
    regions=[rect(e) for e in root.findall('.//s:rect[@class="region"]',NS)]
    for region in regions:
     lamps=sorted((b for k,b in nodes.items() if k.startswith('d') and region[0]<=b[0] and b[2]<=region[2] and region[1]<=b[1] and b[3]<=region[3]),key=lambda b:b[1])
     for actual in (min(b[0] for b in lamps)-region[0],region[2]-max(b[2] for b in lamps),min(b[1] for b in lamps)-region[1],region[3]-max(b[3] for b in lamps)):
      self.assertAlmostEqual(actual,24)
     for x in {b[0] for b in lamps}:
      col=[b for b in lamps if b[0]==x]
      for a,b in zip(col,col[1:]): self.assertAlmostEqual(b[1]-a[3],24)
    grouped={e.attrib['data-group'] for e in root.findall('.//s:rect[@class="region"]',NS)}
    gateways={e.attrib['data-b'] for e in root.findall('.//s:g[@class="edge"]',NS) if e.attrib['data-a'].startswith('a')}
    blocks=regions+[nodes[k] for k in gateways-grouped]
    for side in (-1,1):
     col=sorted((b for b in blocks if ((b[0]+b[2])/2-CX)*side>0),key=lambda b:b[1])
     for a,b in zip(col,col[1:]): self.assertAlmostEqual(b[1]-a[3],32)
    divider=root.find('.//s:line[@class="divider"]',NS)
    if divider is not None:
     y=float(divider.attrib['y1']); upper=[b for b in list(nodes.values())+regions if b[3]<y]; lower=[b for b in nodes.values() if b[1]>y]
     if upper: self.assertAlmostEqual(y-max(b[3] for b in upper),48)
     self.assertAlmostEqual(min(b[1] for b in lower)-y,48)
     rows=sorted({(b[1],b[3]) for b in lower})
     for a,b in zip(rows,rows[1:]): self.assertAlmostEqual(b[0]-a[1],24)
     self.assertNotIn('Keinem Gateway zugeordnet',[e.text for e in root.findall('.//s:text',NS)])
     vx,vy,vw,vh=map(float,root.attrib['viewBox'].split())
     self.assertAlmostEqual(float(divider.attrib['x1'])-vx,48)
     self.assertAlmostEqual(vx+vw-float(divider.attrib['x2']),48)
 def test_compact_bounds(self):
  for name,args in CASES.items():
   with self.subTest(case=name):
    root=ET.fromstring(generate_mesh_svg(*args)); x,y,w,h=map(float,root.attrib['viewBox'].split())
    boxes=[rect(e) for e in root.findall('.//s:g[@class="node"]/s:rect',NS)+root.findall('.//s:rect[@class="region"]',NS)]
    if not boxes: continue
    for actual in (min(b[0] for b in boxes)-x,x+w-max(b[2] for b in boxes),min(b[1] for b in boxes)-y,y+h-max(b[3] for b in boxes)):
     self.assertAlmostEqual(actual,48)
  root=ET.fromstring(generate_mesh_svg(*CASES['001']))
  self.assertLess(float(root.attrib['width']),1100)
  self.assertEqual(float(root.attrib['height']),280)
 def test_availability_semantics(self):
  def status(root,k):
   n=root.find(f'.//s:g[@data-id="{k}"]',NS)
   return n.findall('s:text',NS)[-1].text,n.find('s:rect',NS).attrib['stroke'],n.find('s:rect',NS).attrib['fill']
  a,d,b,m,p,l=CASES['no_gateway']; d={k:dict(v,reachable=True) for k,v in d.items()}
  root=ET.fromstring(generate_mesh_svg(a,d,b,m,p,l))
  self.assertFalse(root.findall('.//s:g[@class="edge"]',NS))
  for i in range(4): self.assertEqual(status(root,f'd{i}'),('Unreachable','#bb656a','#1c1c1c'))
  root=ET.fromstring(generate_mesh_svg(*CASES['mixed']))
  self.assertEqual(status(root,'d0'),('Connected','#65a9e3','#1c1c1c'))
  for i in (2,3): self.assertEqual(status(root,f'd{i}'),('Reachable','#48bc98','#1c1c1c'))
  for i in (4,5): self.assertEqual(status(root,f'd{i}'),('Unreachable','#bb656a','#1c1c1c'))
  for i in (1,6,7): self.assertEqual(status(root,f'd{i}'),('Unreachable','#bb656a','#1c1c1c'))
  self.assertFalse(any('d5' in (e.attrib['data-a'],e.attrib['data-b']) for e in root.findall('.//s:g[@class="edge"]',NS)))
 def test_gateway_transition(self):
  for name,expected,grouped,line in (
      ('transition_online','Reachable',True,'#48bc98'),
      ('transition_unreachable','Unreachable',True,'#bb656a'),
      ('transition_disconnected','Unreachable',False,None),
      ('transition_reconnected','Unreachable',True,'#bb656a')):
   with self.subTest(case=name):
    root=ET.fromstring(generate_mesh_svg(*CASES[name]))
    lamp=root.find('.//s:g[@data-id="d1"]',NS)
    self.assertEqual(lamp.findall('s:text',NS)[-1].text,expected)
    self.assertEqual(lamp.find('s:rect',NS).attrib['fill'],'#1c1c1c')
    self.assertEqual(lamp.find('s:rect',NS).attrib['stroke'],'#48bc98' if expected=='Reachable' else '#bb656a')
    divider=root.find('.//s:line[@class="divider"]',NS)
    self.assertEqual(divider is None,grouped)
    if divider is not None:
     self.assertGreater(float(lamp.find('s:rect',NS).attrib['y']),float(divider.attrib['y1']))
    self.assertEqual(bool(root.findall('.//s:rect[@class="region"]',NS)),grouped)
    links=[e for e in root.findall('.//s:g[@class="edge"]',NS) if e.attrib['data-b']=='d1']
    self.assertEqual(len(links),int(line is not None))
    if line: self.assertEqual(links[0].find('s:path',NS).attrib['stroke'],line)
    self.assertNotIn('Nicht zugeordnet',ET.tostring(root,encoding='unicode'))
 def test_labels(self):
  a,d,b,m,p,l=CASES['mixed']
  root=ET.fromstring(generate_mesh_svg(a,d,b,m,p,l))
  de=ET.fromstring(german_svg(CASES['mixed']))
  self.assertEqual(root.attrib['viewBox'],de.attrib['viewBox'])
  for x,y in zip(root.findall('.//s:rect',NS),de.findall('.//s:rect',NS)):
   self.assertEqual(x.attrib,y.attrib)
  self.assertEqual(root.attrib['data-select-hint'],'Tap or hover over a device')
  self.assertEqual(de.attrib['data-select-hint'],'Gerät antippen oder mit der Maus darüberfahren')
  def texts(r,k): return [e.text for e in r.findall(f'.//s:g[@data-id="{k}"]/s:text',NS)]
  self.assertEqual(texts(root,'d2')[-1],'Reachable')
  self.assertEqual(texts(de,'d2')[-1],'Erreichbar')
  custom={'lamp':'<Node & light>', 'unknown':'?', 'mesh_id':'Node ID', 'diagram':'<Mesh>', 'select_hint':'Tap "here" & select', 'rssi':'Signal'}
  a={k:dict(v) for k,v in a.items()}; a[0].pop('type'); a[0]['mac']=None
  b=[(b[0][0],b[0][1],None)]
  root=ET.fromstring(generate_mesh_svg(a,d,b,m,p,l,labels=custom))
  self.assertEqual(root.attrib['aria-label'],'<Mesh>')
  self.assertEqual(root.attrib['data-select-hint'],custom['select_hint'])
  self.assertEqual(texts(root,'d2')[0],custom['lamp'])
  self.assertEqual(texts(root,'d2')[-1],'Reachable')
  self.assertIn('Node ID',texts(root,'d2'))
  self.assertIn('3',texts(root,'d2'))
  self.assertIn('MAC',texts(root,'a0'))
  self.assertIn('?',texts(root,'a0'))
  self.assertEqual(texts(root,'a0')[0],'Bluetooth adapter')
  self.assertEqual(root.find('.//s:g[@class="edge"]/s:text',NS).text,'Signal: —')
  self.assertNotEqual(custom, {})
  self.assertEqual(ET.fromstring(generate_mesh_svg(*CASES['mixed'])).attrib['aria-label'],'Bluetooth mesh')
 def test_input_contract(self):
  from copy import deepcopy
  a,d,b,m,p,l=CASES['mixed']
  args=(a,d,b,m,p,l)
  original=deepcopy(args)
  generate_mesh_svg(*args)
  self.assertEqual(args,original)
  for invalid in ([(999,1,-50)], [(0,999,-50)], [b[0],b[0]]):
   with self.assertRaises(ValueError): generate_mesh_svg(a,d,invalid,m,p,l)
  offline={k:dict(v,online=False) for k,v in a.items()}
  with self.assertRaises(ValueError): generate_mesh_svg(offline,d,b,m,p,l)
  with self.assertRaises(ValueError): generate_mesh_svg(a,d,b,[(999,3)],p,l)
  with self.assertRaises(ValueError): generate_mesh_svg(a,d,b,[(1,999)],p,l)
 def test_tooltip_names_only(self):
  for case in ('mixed','transition_unreachable','transition_disconnected','050'):
   for make in (lambda args: generate_mesh_svg(*args),german_svg):
    root=ET.fromstring(make(CASES[case]))
    for node in root.findall('.//s:g[@class="node"]',NS):
     self.assertEqual(node.find('s:title',NS).text,node.attrib['aria-label'])
  from mesh_svg.generator import DEFAULT_LABELS
  self.assertNotIn('reachable_via',DEFAULT_LABELS)
  self.assertNotIn('last_gateway',DEFAULT_LABELS)

 def test_no_history_and_wide_name(self):
  a,d,b,m,p,l=example(2,1,1)
  d[2]['name']='W'*60
  root=ET.fromstring(generate_mesh_svg(a,d,b,[],{}, {2:None}))
  n=root.find('.//s:g[@data-id="d1"]',NS)
  self.assertEqual(n.find('s:title',NS).text,d[2]['name'])
  self.assertEqual(n.findall('s:text',NS)[-1].text,'Unreachable')
  name=n.findall('s:text',NS)[1]
  self.assertNotIn('textLength',name.attrib)
  self.assertTrue(name.text.endswith('…'))
if __name__=='__main__':unittest.main()
