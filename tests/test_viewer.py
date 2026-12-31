import os
from pathlib import Path
from runpy import run_path
from mesh_svg import generate_mesh_svg, viewer_javascript
from fixtures import CASES, german_svg

def load(page, svg):
    page.goto("about:blank")
    page.set_content(svg + '<div id="info"></div><script>' + viewer_javascript() +
                     "\nconst svg=document.querySelector('svg'); const viewer=mountMesh(svg,document.getElementById('info')); </script>")

def main():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'), args=['--no-sandbox'])
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        for case, args in CASES.items():
            load(page, generate_mesh_svg(*args))
            result = page.evaluate('''() => {
              const result={tested:0,bad:0,missing:0,labels:0,labelMissing:0,labelOverlap:0,otherBLE:0,otherMesh:0};
              const ns=[...svg.querySelectorAll('.node')];
              const hit=(p,b,pad=0)=>p.x>b.x-pad&&p.x<b.x+b.width+pad&&p.y>b.y-pad&&p.y<b.y+b.height+pad;
              const overlap=(a,b)=>a.x<b.x+b.width&&a.x+a.width>b.x&&a.y<b.y+b.height&&a.y+a.height>b.y;
              for(const n of [null,...(ns.length>60?ns.filter((_,i)=>i%17===0):ns)]){
                const r=viewer.focus(n?.dataset.id||null);result.tested++;result.missing+=r.missing;result.labels+=r.unlabelled;
                const visible=ns.filter(n=>n.style.opacity==='1').map(n=>[n.dataset.id,n.querySelector('rect').getBBox()]);
                const shown=[...svg.querySelectorAll('.edge')].filter(e=>e.style.display!=='none').map(e=>{
                  const path=e.querySelector('path'),len=path.getTotalLength();
                  return {e,points:Array.from({length:Math.ceil(len/5)+1},(_,i)=>path.getPointAtLength(Math.min(len,i*5)))};
                });
                const labelBoxes=[];
                for(const {e,points} of shown){
                  const obstacles=visible.filter(([id])=>![e.dataset.a,e.dataset.b].includes(id));
                  if(points.some(p=>obstacles.some(([,b])=>hit(p,b,12))))result.bad++;
                  if(!e.dataset.a.startsWith('a'))continue;
                  const text=e.querySelector('text');
                  if(e.querySelector('rect')||!text||text.textContent!==e.dataset.label){result.labelMissing++;continue}
                  const b={x:+text.getAttribute('x')-45,y:+text.getAttribute('y')-19,width:90,height:28};
                  if(labelBoxes.some(a=>overlap(a,b)))result.labelOverlap++;
                  labelBoxes.push(b);
                  for(const other of shown){
                    if(other.e!==e&&other.points.some(p=>hit(p,b)))result[other.e.dataset.a.startsWith('a')?'otherBLE':'otherMesh']++;
                  }
                }
              }
              viewer.reset();return result;
            }''')
            print(case, result, flush=True)
            assert not any(result[k] for k in ('bad','missing','labels','labelMissing','labelOverlap','otherBLE','otherMesh'))
        # Theme inheritance must survive label reconstruction by the viewer.
        from copy import deepcopy
        themed = deepcopy(CASES['mixed'])
        themed[1][8]['disabled'] = True
        themed[1][3]['appearance'] = {'status_color': '#123456'}
        themed_svg = generate_mesh_svg(*themed)
        theme = {'--mesh-svg-background': '#f5f5f5', '--mesh-svg-card': '#ffffff',
                 '--mesh-svg-text': '#212121', '--mesh-svg-secondary-text': '#616161',
                 '--mesh-svg-blue-text': '#195b92', '--mesh-svg-green-text': '#186c52',
                 '--mesh-svg-red-text': '#9e343e', '--mesh-svg-disabled-text': '#616161'}
        apply_theme = "colors => Object.entries(colors).forEach(([k,v])=>document.body.style.setProperty(k,v))"
        page.goto('about:blank')
        page.set_content(themed_svg)
        assert page.locator('svg').get_attribute('role') == 'img'
        page.evaluate(apply_theme, theme)
        fill = lambda selector: page.locator(selector).first.evaluate('node => getComputedStyle(node).fill')
        assert fill('.rssi-label') == 'rgb(25, 91, 146)'
        load(page, themed_svg)
        assert page.locator('svg').get_attribute('role') == 'group'
        page.evaluate(apply_theme, theme)
        assert fill('.mesh-background') == 'rgb(245, 245, 245)'
        assert fill('.mesh-card') == 'rgb(255, 255, 255)'
        assert fill('.status-blue') == 'rgb(25, 91, 146)'
        assert fill('.status-green') == 'rgb(24, 108, 82)'
        assert fill('.status-red') == 'rgb(158, 52, 62)'
        assert fill('.status-disabled') == 'rgb(97, 97, 97)'
        assert page.locator('[data-id="d2"] > text').last.evaluate('node => getComputedStyle(node).fill') == 'rgb(18, 52, 86)'
        assert fill('.rssi-label') == 'rgb(25, 91, 146)'
        page.evaluate("viewer.focus('d3')")
        assert fill('.edge[style*="inline"] .rssi-label') == 'rgb(25, 91, 146)'
        page.evaluate('viewer.reset()')
        assert fill('.rssi-label') == 'rgb(25, 91, 146)'
        print('Static and interactive theme colors, overrides and accessible roles: OK', flush=True)
        # Logical groups do not change the physical topology or label placement.
        load(page, generate_mesh_svg(*CASES['mixed']))
        result = page.evaluate("""() => {
          const nodes=[...svg.querySelectorAll('.node')], edges=[...svg.querySelectorAll('.edge')];
          const regions=[...svg.querySelectorAll('.region')];
          const key=id=>nodes.find(n=>n.dataset.id===id).dataset.key;
          const emphasized=()=>nodes.filter(n=>n.style.opacity==='1').map(n=>n.dataset.id).sort();
          const topology=()=>JSON.stringify([svg.getAttribute('viewBox'),
            ...edges.filter(e=>e.dataset.alt==='0').map(e=>[e.style.display,e.innerHTML])]);
          const baseline=topology();
          const dimmed=()=>edges.every(e=>Number(e.style.opacity)===0.12) &&
            regions.every(r=>Number(r.style.opacity)===0.15);
          // d0 is the physical gateway for d2. They may also be logical group members.
          viewer.highlightKeys([key('d0'),key('d2')]);
          const both=emphasized().join(',')==='d0,d2' && dimmed() && topology()===baseline;
          viewer.highlightKeys([key('d2')]);
          const single=emphasized().join(',')==='d2' && dimmed() && topology()===baseline;
          // Even a node that is not a group member retains normal route focus.
          viewer.selectKey(key('d3'));
          const focus=viewer.selectedKey===key('d3') && emphasized().includes('d0') &&
            emphasized().includes('a0') && edges.every(e=>e.style.opacity==='1');
          viewer.reset();
          const restored=emphasized().join(',')==='d2' && dimmed() && topology()===baseline;
          viewer.highlightKeys([]);
          const empty=emphasized().length===0 && dimmed() && topology()===baseline;
          viewer.highlightKeys(null);
          const cleared=emphasized().length===nodes.length && topology()===baseline &&
            edges.every(e=>e.style.opacity==='1') && regions.every(r=>r.style.opacity==='1');
          return {both,single,focus,restored,empty,cleared};
        }""")
        assert all(result.values()), result
        print('Logical group opacity, unchanged geometry and independent device focus: OK', flush=True)
        # Verify both caller-provided translations and the default viewer strings.
        load(page, generate_mesh_svg(*CASES['mixed']))
        assert page.locator('#info').inner_text() == 'Tap or hover over a device'
        load(page, german_svg(CASES['mixed']))
        assert page.locator('#info').inner_text() == 'Gerät antippen oder mit der Maus darüberfahren'
        assert page.locator('[data-id="d2"] text').last.text_content() == 'Erreichbar'
        assert page.locator('[data-id="a0"] text').first.text_content() == 'LOKALER BLUETOOTH-ADAPTER'
        page.evaluate("viewer.focus('d4')")
        assert page.locator('#info').inner_text() == page.locator('[data-id="d4"]').get_attribute('aria-label')
        page.evaluate("viewer.focus('d2')")
        assert page.locator('#info').inner_text() == page.locator('[data-id="d2"]').get_attribute('aria-label')
        page.evaluate('viewer.reset()')
        load(page, generate_mesh_svg(*CASES['mixed']))
        assert page.locator('#info').inner_text() == 'Tap or hover over a device'
        assert page.locator('[data-id="d2"] text').last.text_content() == 'Reachable'
        a,d,b,m,pref,last=CASES['mixed']
        d={k:dict(v) for k,v in d.items()}
        d[1]['name']='EGLO Zigbee RGB+TW'; d[3]['name']='W'*80
        load(page, generate_mesh_svg(a,d,b,m,pref,last))
        assert page.locator('[data-id="d0"] .device-name').text_content() == d[1]['name']
        long=page.locator('[data-id="d2"] .device-name')
        assert long.text_content().endswith('…')
        assert long.evaluate('e => e.getComputedTextLength() <= +e.dataset.maxWidth')
        assert long.get_attribute('textLength') is None
        assert page.locator('[data-id="d2"] title').text_content() == d[3]['name']
        # Hover is transient; a pinned key survives a changed index and can be cleared.
        load(page, generate_mesh_svg({'a':{'name':'Adapter','online':False, "disabled": False}}, {}, [], []))
        page.locator('.node').hover()
        assert page.evaluate('viewer.selectedKey') is None
        assert page.locator('.node').get_attribute('aria-pressed') == 'false'
        assert not page.locator('.selection-tint').is_visible()
        page.locator('.node').click()
        assert page.locator('.node').get_attribute('aria-pressed') == 'true'
        assert page.locator('.selection-tint').is_visible()
        assert page.locator('.selection-tint rect').evaluate('e=>getComputedStyle(e).fillOpacity') == '0.1'
        key=page.evaluate('viewer.selectedKey')
        assert key is not None
        load(page, generate_mesh_svg({'new':{'name':'New','online':False, "disabled": False},'a':{'name':'Renamed','online':False, "disabled": False}}, {}, [], []))
        page.evaluate('key=>viewer.selectKey(key)',key)
        assert page.locator('#info').inner_text()=='Renamed'
        assert page.evaluate('viewer.selectedKey')==key
        page.locator('[aria-label="Renamed"]').click()
        assert page.evaluate('viewer.selectedKey') is None
        page.evaluate('()=>viewer.selectKey("missing")')
        assert page.evaluate('viewer.selectedKey') is None
        # Selecting a faded node moves it to another SVG layer.
        first = page.locator('[aria-label="New"]')
        second = page.locator('[aria-label="Renamed"]')
        first.focus()
        page.keyboard.press('Enter')
        assert page.locator('#info').inner_text() == 'New'
        second.focus()
        page.keyboard.press('Enter')
        assert page.locator('#info').inner_text() == 'Renamed'
        assert second.evaluate('node => node === document.activeElement')
        page.keyboard.press('Enter')
        assert page.evaluate('viewer.selectedKey') is None
        assert second.evaluate('node => node === document.activeElement')
        print('English/German labels, name measurement and tooltip: OK', flush=True)
        demo = run_path(str(Path(__file__).resolve().parents[1] / 'examples' / 'demo.py'))
        # Isolate the demo from the preceding pointer interactions.
        page.close()
        page = browser.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.set_content(demo['demo_html'](demo['demo_svg']()))
        node = page.locator('[data-id="d3"]')
        node.click()
        assert node.evaluate("e => e.style.opacity") == '1'
        assert page.locator('#info').inner_text().startswith('Hallway')
        assert page.locator('.edge[data-alt="1"]').evaluate("e => e.style.display") == 'inline'
        # Verify keyboard deselection independently of a mouse hover.
        page.mouse.move(0, 0)
        node.press('Enter')
        assert page.locator('#info').inner_text() == 'Tap or hover over a device'
        initial = page.locator('svg').get_attribute('viewBox')
        page.click('#plus')
        assert page.locator('svg').get_attribute('viewBox') != initial
        page.click('#fit')
        assert page.locator('svg').get_attribute('viewBox') == initial
        print('Public demo: click, keyboard, zoom and fit OK', flush=True)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
