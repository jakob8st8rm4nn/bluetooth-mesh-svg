"""The public preview must be reproducible from the current renderer."""
from pathlib import Path
from runpy import run_path
import unittest
import re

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

    def test_development_version_matches_documentation(self):
        project = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
        current = re.search(r'^version = "([^\"]+)"', project, re.M).group(1)
        if '.dev' in current:
            self.assertIn(f'Development preview **{current}**', (ROOT / 'README.md').read_text(encoding='utf-8'))
        self.assertIn(f'## [{current}]', (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8'))
