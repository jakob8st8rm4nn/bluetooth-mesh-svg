"""The public preview must be reproducible from the current renderer."""
from pathlib import Path
from runpy import run_path
import unittest
import re
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class DemoAssetTests(unittest.TestCase):
    def test_readme_preview_is_current(self):
        demo = run_path(str(ROOT / 'examples' / 'demo.py'))
        svg = demo['demo_svg']()
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        self.assertIn('](mesh-preview.svg)', readme)
        self.assertEqual((ROOT / 'mesh-preview.svg').read_text(encoding='utf-8'), svg + '\n')
        # The HTML is generated on demand and ignored by Git. If present in a
        # checkout or distribution ZIP, it must also be up to date.
        from mesh_svg import viewer_javascript
        html = demo['demo_html'](svg)
        self.assertIn(svg, html)
        self.assertIn(viewer_javascript(), html)
        explorer = ROOT / 'examples' / 'explorer.html'
        if explorer.exists():
            self.assertEqual(explorer.read_text(encoding='utf-8'), html)

    def test_rssi_preview_serialization_precision(self):
        svg = ET.fromstring(run_path(str(ROOT / 'examples' / 'demo.py'))['demo_svg']())
        ns = {'s': 'http://www.w3.org/2000/svg'}
        ble_edges = [edge for edge in svg.findall('.//s:g[@class="edge"]', ns)
                     if edge.get('data-a', '').startswith('a')]
        self.assertTrue(ble_edges)
        for edge in ble_edges:
            with self.subTest(edge=edge.get('data-a'), gateway=edge.get('data-b')):
                path = edge.find('s:path', ns)
                total = path.get('pathLength')
                self.assertRegex(total, r'^\d+\.\d{6}$')
                dash = path.get('stroke-dasharray').split()
                self.assertEqual(len(dash), 3)
                for value in dash:
                    self.assertRegex(value, r'^\d+\.\d{6}$')
                self.assertEqual(dash[-1], total)
                text = edge.find('s:text[@class="rssi-label"]', ns)
                for key in ('x', 'y'):
                    self.assertRegex(text.get(key), r'^-?\d+(?:\.\d{1,6})?$')

    def test_version_matches_documentation(self):
        project = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
        current = re.search(r'^version = "([^\"]+)"', project, re.M).group(1)
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        if '.dev' in current:
            self.assertIn(f'Development preview **{current}**', readme)
        else:
            self.assertIn(f'Bluetooth Mesh SVG **{current}**', readme)
            self.assertIn(f'/releases/download/v{current}/bluetooth_mesh_svg-{current}-py3-none-any.whl', readme)
        self.assertIn(f'## [{current}]', (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8'))
