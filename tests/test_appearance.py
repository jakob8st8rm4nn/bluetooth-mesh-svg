"""Card appearance must not affect layout, routes or selection."""
from copy import deepcopy
from types import MappingProxyType
import unittest
from xml.etree import ElementTree as ET

from fixtures import CASES
from mesh_svg import generate_mesh_svg

NS = {"s": "http://www.w3.org/2000/svg"}


class AppearanceTests(unittest.TestCase):
    def test_appearance_changes_only_card_presentation(self):
        args = deepcopy(CASES["mixed"])
        adapters, devices, *_ = args
        devices[8]["disabled"] = True
        base = ET.fromstring(generate_mesh_svg(*args))
        adapters[0]["appearance"] = {"role": "CUSTOM ADAPTER", "status": "Ready",
                                     "stroke": "#abcdef"}
        devices[3]["appearance"] = {"role": "Input & output", "status": "<Ready>",
                                    "fill": "#123", "stroke": "#456789",
                                    "role_color": "#ABC", "status_color": "#fedcba"}
        devices[8]["appearance"] = {"role": "Disabled peripheral", "status": "Ready",
                                    "fill": "#123", "stroke": "#456",
                                    "role_color": "#ABC", "status_color": "#fed"}
        snapshot = deepcopy(args)
        result = ET.fromstring(generate_mesh_svg(*args))
        self.assertEqual(args, snapshot)
        self.assertEqual(base.attrib, result.attrib)
        for selector in ('.//s:g[@class="edge"]', './/s:rect[@class="region"]',
                         './/s:line[@class="divider"]'):
            self.assertEqual([ET.tostring(e) for e in base.findall(selector, NS)],
                             [ET.tostring(e) for e in result.findall(selector, NS)])
        old_nodes = base.findall('.//s:g[@class="node"]', NS)
        new_nodes = result.findall('.//s:g[@class="node"]', NS)
        self.assertEqual(len(old_nodes), len(new_nodes))
        for old, new in zip(old_nodes, new_nodes):
            self.assertEqual(old.attrib, new.attrib)
            self.assertEqual([old.find('s:rect', NS).get(k) for k in ('x', 'y', 'width', 'height')],
                             [new.find('s:rect', NS).get(k) for k in ('x', 'y', 'width', 'height')])
        by_name = {n.get("aria-label"): n for n in new_nodes}
        node = by_name[devices[3]["name"]]
        self.assertEqual(node.find("s:rect", NS).get("fill"), "#123")
        self.assertEqual(node.find("s:rect", NS).get("stroke"), "#456789")
        texts = node.findall("s:text", NS)
        self.assertEqual((texts[0].text, texts[0].get("fill")), ("Input & output", "#ABC"))
        self.assertEqual((texts[-1].text, texts[-1].get("fill")), ("<Ready>", "#fedcba"))
        adapter = by_name[adapters[0]["name"]]
        self.assertEqual(adapter.find("s:rect", NS).get("stroke"), "#abcdef")
        self.assertEqual(adapter.findall("s:text", NS)[-1].text, "Ready")
        disabled = by_name[devices[8]["name"]]
        self.assertEqual(disabled.find("s:rect", NS).get("fill"), "url(#mesh-disabled-stripes)")
        self.assertEqual(disabled.findall("s:text", NS)[0].text, "Disabled peripheral")
        self.assertEqual(disabled.findall("s:text", NS)[-1].text, "Disabled")

    def test_card_metadata_spacing_for_all_node_types(self):
        args = deepcopy(CASES["mixed"])
        args[1][8]["disabled"] = True
        root = ET.fromstring(generate_mesh_svg(*args))
        for node in root.findall('.//s:g[@class="node"]', NS):
            with self.subTest(node=node.get("aria-label")):
                adapter = node.get("data-id").startswith("a")
                base = node.find("s:rect", NS)
                top = float(base.get("y"))
                height = float(base.get("height"))
                self.assertEqual(float(base.get("width")), 340)
                self.assertEqual(height, 162 if adapter else 184)
                line = node.find('s:line[@class="card-divider"]', NS)
                self.assertEqual(float(line.get("y1")) - top, 76)
                icon = node.find('s:g[@class="card-icon"]/s:rect', NS)
                self.assertEqual(float(icon.get("y")) - top, 20)
                self.assertEqual(float(line.get("y1")) - float(icon.get("y")) - float(icon.get("height")), 16)
                texts = node.findall("s:text", NS)
                # Two header texts, one or two metadata pairs, then status.
                baselines = [float(t.get("y"))-top for t in texts]
                self.assertEqual(baselines, [55, 36, 106, 106, 138] if adapter
                                 else [55, 36, 106, 106, 128, 128, 160])
                self.assertEqual(height-baselines[-1], 24)
                self.assertEqual(float(node.find("s:circle", NS).get("cy"))-top, baselines[-1]-4)

    def test_independent_theme_and_link_widths(self):
        args = deepcopy(CASES["mixed"])
        args[1][8]["disabled"] = True
        root = ET.fromstring(generate_mesh_svg(*args))
        css = root.find("s:style", NS).text
        for variable in ("background", "card", "text", "secondary-text", "primary", "divider"):
            self.assertIn(f"var(--mesh-svg-{variable},", css)
        self.assertNotIn("--ha-", css)
        self.assertNotIn("--primary-color", css)
        self.assertEqual(root.find('s:rect[@class="mesh-background"]', NS).get("fill"), "#121212")
        self.assertEqual(root.find('.//s:rect[@class="mesh-card"]', NS).get("fill"), "#1c1c1c")
        self.assertEqual(root.find('.//s:text[@class="card-primary"]', NS).get("fill"), "#e1e1e1")
        self.assertEqual(root.find('.//s:rect[@class="disabled-base"]', NS).get("fill"), "#222429")
        widths = set()
        for edge in root.findall('.//s:g[@class="edge"]', NS):
            path = edge.find("s:path", NS)
            width = path.get("stroke-width")
            self.assertEqual(width, "3.2")
            widths.add(width)
        self.assertEqual(widths, {"3.2"})

    def test_selection_tint_uses_card_border_and_is_pinned_only(self):
        args = deepcopy(CASES["mixed"])
        args[1][8]["disabled"] = True
        args[1][3]["appearance"] = {"stroke": "#abcdef"}
        root = ET.fromstring(generate_mesh_svg(*args))
        css = root.find("s:style", NS).text
        self.assertIn('.node[aria-pressed="true"] .selection-tint{display:inline}', css)
        self.assertIn('.node[aria-pressed="true"] > rect:first-of-type{stroke-width:2.4}', css)
        self.assertIsNone(root.find('.//s:filter', NS))
        for node in root.findall('.//s:g[@class="node"]', NS):
            base = node.find("s:rect", NS)
            tint = node.find('s:g[@class="selection-tint"]', NS)
            self.assertEqual(tint.get("display"), "none")
            self.assertEqual(tint.get("pointer-events"), "none")
            self.assertEqual(tint.get("aria-hidden"), "true")
            overlay = tint.find("s:rect", NS)
            for attr in ("x", "y", "width", "height", "rx"):
                self.assertEqual(overlay.get(attr), base.get(attr))
            self.assertEqual(overlay.get("fill"), base.get("stroke"))
            self.assertEqual(overlay.get("fill-opacity"), ".10")
            self.assertEqual(overlay.get("stroke"), "none")
            self.assertIsNone(overlay.get("filter"))

    def test_default_and_invalid_appearance(self):
        args = deepcopy(CASES["001"])
        _, devices, *_ = args
        default = generate_mesh_svg(*args)
        devices[1]["appearance"] = {}
        self.assertEqual(default, generate_mesh_svg(*args))
        for value in ("url(https://example.com/image)", '" invalid="', None, "#12345"):
            devices[1]["appearance"] = {"fill": value}
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "Card colors"):
                generate_mesh_svg(*args)

    def test_appearance_requires_a_mapping(self):
        args = deepcopy(CASES["001"])
        _, devices, *_ = args
        for value in (None, [], "sensor"):
            devices[1]["appearance"] = value
            with self.subTest(value=value), self.assertRaisesRegex(
                ValueError, r"d:1: appearance must be a mapping"
            ):
                generate_mesh_svg(*args)

    def test_appearance_role_and_status_require_strings(self):
        args = deepcopy(CASES["mixed"])
        adapters, devices, *_ = args
        for node, key in ((adapters[0], "a:0"), (devices[8], "d:8")):
            for disabled in (False, True):
                node["disabled"] = disabled
                for field in ("role", "status"):
                    for value in (None, 5):
                        node["appearance"] = {field: value}
                        with self.subTest(key=key, field=field, value=value, disabled=disabled):
                            with self.assertRaisesRegex(
                                ValueError, rf"{key}: appearance\.{field} must be a string"
                            ):
                                generate_mesh_svg(*args)
                node.pop("appearance")
                node["disabled"] = False

    def test_appearance_accepts_read_only_mappings(self):
        args = deepcopy(CASES["001"])
        _, devices, *_ = args
        devices[1]["appearance"] = {"role": "Sensor", "status": ""}
        expected = generate_mesh_svg(*args)
        devices[1]["appearance"] = MappingProxyType(devices[1]["appearance"])
        self.assertEqual(expected, generate_mesh_svg(*args))


    def test_icon_choice_and_geometry(self):
        args = deepcopy(CASES["001"])
        adapters, devices, *_ = args
        base = ET.fromstring(generate_mesh_svg(*args))
        a = base.find('.//s:g[@class="node"]/s:g[@class="card-icon"]', NS)
        self.assertEqual(a.get("data-icon"), "mdi:bluetooth")
        devices[1]["icon"] = "mdi:motion-sensor"
        altered = ET.fromstring(generate_mesh_svg(*args))
        self.assertEqual(base.attrib, altered.attrib)
        for selector in ('.//s:g[@class="edge"]', './/s:rect[@class="region"]'):
            self.assertEqual([ET.tostring(e) for e in base.findall(selector, NS)],
                             [ET.tostring(e) for e in altered.findall(selector, NS)])
        node = altered.find('.//s:g[@data-id="d0"]', NS)
        self.assertEqual(node.find('s:g[@class="card-icon"]', NS).get("data-icon"), "mdi:motion-sensor")
        self.assertEqual(node.get("aria-pressed"), "false")
        self.assertEqual(node.find('s:g[@class="selection-tint"]', NS).get("display"), "none")
        devices[1]["icon"] = '<path>'
        with self.assertRaisesRegex(ValueError, "unsupported card icon"):
            generate_mesh_svg(*args)

    def test_status_text_theme_and_explicit_override(self):
        args = deepcopy(CASES['mixed'])
        args[1][8]['disabled'] = True
        args[0][1]['online'] = False
        root = ET.fromstring(generate_mesh_svg(*args))
        css = root.find('s:style', NS).text
        for suffix in ('blue', 'green', 'red', 'disabled'):
            self.assertIn(f'var(--mesh-svg-{suffix}-text,', css)
        for selector, status_class, fill in (
            ('d0', 'status-blue', '#65a9e3'),
            ('d2', 'status-green', '#48bc98'),
            ('d4', 'status-red', '#bb656a'),
            ('d7', 'status-disabled', '#989ca4'),
            ('a0', 'status-blue', '#65a9e3'),
            ('a1', 'status-red', '#bb656a'),
        ):
            node = root.find(f'.//s:g[@data-id="{selector}"]', NS)
            status = node.findall('s:text', NS)[-1]
            self.assertEqual(status.get('class'), status_class)
            self.assertEqual(status.get('fill'), fill)
        self.assertEqual(root.find('.//s:g[@data-id="d4"]/s:rect', NS).get('stroke'), '#bb656a')
        self.assertEqual(root.find('.//s:g[@data-id="d4"]/s:circle', NS).get('fill'), '#bb656a')
        self.assertIsNotNone(root.find('.//s:g[@class="edge"]/s:text[@class="rssi-label"]', NS))
        args[1][3]['appearance'] = {'status_color': '#123456'}
        root = ET.fromstring(generate_mesh_svg(*args))
        custom = root.find('.//s:g[@data-id="d2"]', NS)
        self.assertIsNone(custom.findall('s:text', NS)[-1].get('class'))
        self.assertEqual(custom.findall('s:text', NS)[-1].get('fill'), '#123456')
        self.assertEqual(custom.find('s:circle', NS).get('fill'), '#123456')

    def test_default_and_example_light_text_contrast(self):
        from pathlib import Path
        import re
        from mesh_svg.generator import BLUE, GREEN, RED, DISABLED_TEXT

        def luminance(color):
            values = [int(color[n:n+2], 16)/255 for n in (1, 3, 5)]
            linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in values]
            return sum(v*w for v,w in zip(linear, (.2126, .7152, .0722)))

        def contrast(a,b):
            lo,hi = sorted((luminance(a), luminance(b)))
            return (hi+.05)/(lo+.05)

        for c in (BLUE, GREEN, DISABLED_TEXT):
            self.assertGreaterEqual(contrast(c, '#1c1c1c'), 4.5, c)
        # The approved original red is intentionally retained rather than
        # introducing a separate default text shade.
        self.assertAlmostEqual(contrast(RED, '#1c1c1c'), 4.21, places=2)
        self.assertGreaterEqual(contrast(DISABLED_TEXT, '#2c2e33'), 4.5)
        readme = (Path(__file__).resolve().parents[1] / 'README.md').read_text(encoding='utf-8')
        light = dict(re.findall(r'--mesh-svg-([a-z-]+): (#[0-9a-f]{6});', readme))
        for key in ('blue-text','green-text','red-text','disabled-text'):
            self.assertGreaterEqual(contrast(light[key], light['card']), 4.5, key)
        self.assertGreaterEqual(contrast(light['blue-text'], light['background']), 4.5)
