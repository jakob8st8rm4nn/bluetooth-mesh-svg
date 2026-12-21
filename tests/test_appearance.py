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
