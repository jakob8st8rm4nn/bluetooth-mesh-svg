# Bluetooth Mesh SVG

Bluetooth Mesh SVG **1.5.0** is a dependency-free Python library for visualizing logical Bluetooth mesh networks. It renders caller-supplied reachability data as SVG. The optional JavaScript viewer lets users select devices, inspect alternative routes and highlight groups. The library works independently of Home Assistant and device vendors. It does not implement the Bluetooth Mesh protocol.

![Bluetooth mesh visualization example](mesh-preview.svg)

*Example of a Bluetooth mesh network with multiple
gateways, BLE adapters and availability-based grouping.*

## Installation

Requires Python 3.10 or later. From a repository checkout, install the library in the repository root:

```sh
python -m pip install .
```

Once the v1.5.0 GitHub release is published, the release wheel can also be installed directly:

```sh
python -m pip install https://github.com/jakob8st8rm4nn/bluetooth-mesh-svg/releases/download/v1.5.0/bluetooth_mesh_svg-1.5.0-py3-none-any.whl
```

For development, use `python -m pip install -e .` instead.

## Quick start

```python
from pathlib import Path
from mesh_svg import generate_mesh_svg

adapters = {
    "proxy": {"name": "ESP32 Proxy", "mac": "02:00:00:01:00:01",
              "online": True, "disabled": False, "type": "BLUETOOTH PROXY"},
}
devices = {
    1: {"name": "Ceiling light", "mesh_id": 1, "disabled": False, "mac": "02:00:00:02:00:01"},
    2: {"name": "Kitchen", "mesh_id": 2, "disabled": False, "mac": "02:00:00:02:00:02"},
    3: {"name": "Bedroom", "mesh_id": 3, "disabled": False, "mac": "02:00:00:02:00:03"},
    4: {"name": "Garage", "mesh_id": 4, "disabled": False, "mac": "02:00:00:02:00:04"},
}
ble_links = [("proxy", 1, -56)]
mesh_links = [(1, 2)]
preferred = {2: 1}
last = {2: 1, 3: 1}

svg = generate_mesh_svg(adapters, devices, ble_links, mesh_links, preferred, last)
Path("mesh.svg").write_text(svg, encoding="utf-8")
```

Open `mesh.svg` in a browser to view the diagram. To try the interactive example, install the checkout and run:

```sh
python examples/demo.py
```

The command regenerates the README preview and the interactive explorer from
synthetic data. Both files work locally without hardware or a server. Open `examples/explorer.html` in a browser and select Hallway to see an alternative route. The explorer is generated locally and is not tracked by Git; the README SVG is tracked and checked against the generator by the regression tests.

## Python API

```python
generate_mesh_svg(adapters, devices, ble_links, mesh_links,
                  preferred=None, last=None, labels=None) -> str
```

| Argument | Contents |
| --- | --- |
| `adapters` | Dictionary keyed by stable adapter ID. Each value has `name` (str), `online` (bool), `disabled` (bool), optional `mac` (str or None) and optional `type` (display text). |
| `devices` | Dictionary keyed by stable device ID. Each value has `name` (str), `mesh_id`, `disabled` (bool) and optional `mac` (str or None). Includes gateway devices. |
| `ble_links` | Tuples `(adapter_id, gateway_id, rssi)`; one per active gateway, with a known online adapter. RSSI is a value in dBm or `None` if unknown. |
| `mesh_links` | Tuples `(gateway_id, device_id)` for confirmed logical reachability through active gateways, including alternative routes. |
| `preferred` | Mapping of device IDs to current preferred gateway IDs. Routes must be present in `mesh_links` to mark a non-gateway device reachable. |
| `last` | Mapping of device IDs to last confirmed gateway IDs, or `None` when no history exists. |
| `labels` | Optional dictionary overriding English display text. |

Starting with 1.2.0, include a Boolean `disabled` field in every adapter and device record. Use `False` for enabled or offline hardware. Missing or non-Boolean values raise `ValueError`.

Use unique, hashable IDs (e.g. strings or integers, not `None`) within each dictionary. A gateway is identified by its BLE link, not by an extra role field. Adapter `type` is just a display string; the caller can supply `LOCAL BLUETOOTH ADAPTER`, `BLUETOOTH PROXY` or any other designation. Invalid BLE and mesh links raise `ValueError`. The generator ignores otherwise valid link references that are inactive because an adapter or device is disabled.

The caller supplies network snapshots and retains route history. The generator does not discover devices, select gateways, measure RSSI or infer physical mesh hops. It is stateless and does not change the supplied dictionaries.

### Diagram semantics

- Neutral card surfaces with status-colored borders and dots: blue for an active gateway, green for reachable lights and red for unreachable lights. Blue gateway: active BLE connection; this does not assert a fresh light status for the gateway itself.
- Green border on a light: a confirmed preferred gateway. Red border: no confirmed preferred gateway.
- Set `disabled: True` on an adapter or light to show a striped **Disabled** card. Disabled adapters stay in the adapter column. Disabled lights appear below the divider, including lights previously used as gateways. Routes involving disabled nodes are omitted.
- Red lights remain in their last gateway group while that gateway is active; otherwise they appear below the divider. Retain the last gateway ID even after disconnection. Initially it is `None`.
- Cards below the divider are centered in rows of up to five, with 76 SVG units between neighbors.
- Blue links show BLE connections with RSSI, or `RSSI: —` if unavailable (3.2 SVG units wide). Dashed links show logical current (green) or historical (red) reachability (3.2 SVG units wide), not physical hops.
- Group borders and backgrounds interpolate from red through orange and yellow to green according to the reachable fraction of assigned lights. The gateway itself is excluded; empty groups have no enclosure.

### Card styling

Mesh device cards measure 340 × 184 SVG units and adapter cards measure 340 × 162. Each header contains a 24-unit MDI symbol in a 40-unit tile and an 18-unit title. The first metadata baseline sits 30 units below the header divider. Metadata rows use 22-unit baseline spacing, with separate labels and values for the mesh ID and MAC address. The status baseline sits 24 units above the bottom edge.

Cards use neutral surfaces and status-colored borders and dots. Disabled cards retain their stripe pattern. The renderer adjusts column centers to preserve the space for connections between cards.

#### Theme properties

Pass a theme using CSS custom properties on the inline SVG or an ancestor. For a standalone SVG or renderers without CSS
custom-property support, the presentation attributes supply the dark palette.

| CSS custom property | Default | Purpose |
| --- | --- | --- |
| `--mesh-svg-background` | `#121212` | Diagram background |
| `--mesh-svg-card` | `#1c1c1c` | Neutral card surfaces |
| `--mesh-svg-text` | `#e1e1e1` | Names and metadata values |
| `--mesh-svg-secondary-text` | `#a2a2a2` | Roles, metadata labels and muted text |
| `--mesh-svg-primary` | `#039ac4` | Icon symbols and icon tile tint |
| `--mesh-svg-divider` | `#373737` | Card dividers; when supplied, also the network separator |
| `--mesh-svg-blue-text` | `#65a9e3` | Connected/online status text and BLE RSSI labels |
| `--mesh-svg-green-text` | `#48bc98` | Reachable status text |
| `--mesh-svg-red-text` | `#bb656a` | Offline/unreachable status text |
| `--mesh-svg-disabled-text` | `#989ca4` | Disabled status text |

Example host stylesheet for an inline SVG:

```css
.mesh-container {
  --mesh-svg-background: #f5f5f5;
  --mesh-svg-card: #ffffff;
  --mesh-svg-text: #212121;
  --mesh-svg-secondary-text: #616161;
  --mesh-svg-primary: #006d86;
  --mesh-svg-divider: #dedede;
  --mesh-svg-blue-text: #195b92;
  --mesh-svg-green-text: #186c52;
  --mesh-svg-red-text: #9e343e;
  --mesh-svg-disabled-text: #616161;
}
```

The disabled pattern keeps its standalone base of `#222429` and subtle white
stripes; when a host supplies the card and text colors, it uses those instead.
Disabled names and metadata values have a muted fallback of `#a9adb5`. The
network separator defaults to its existing gray. The four semantic text
properties let light and dark themes keep status and RSSI labels readable
without changing the original status dots, borders, group colors or routes.
The default dark palette uses the original red (`#bb656a`) consistently for
status text, status dots, card borders, red routes and the red endpoint of
the group color gradient. Its text contrast on the default card is about
4.21:1; hosts can optionally adjust text contrast through the theme properties.
Explicit per-card color overrides take precedence over the theme.
When overriding a card fill or status color, the caller is responsible for
contrast. The light theme above is an example, not an automatic theme switch. A host such as
Home Assistant can map its own theme variables to these properties in its own
stylesheet; no host-specific names are used by the library. An SVG loaded
as a separate image does not inherit properties from the embedding page.

Each adapter or device may specify an optional `icon`: `mdi:lightbulb`, `mdi:bluetooth`, `mdi:remote` or `mdi:motion-sensor`. Adapters default to bluetooth; devices default to lightbulb. Icons are embedded as SVG paths, not fetched at runtime. Unsupported names raise ValueError. MDI icons are provided by Pictogrammers under Apache-2.0; see LICENSE-MDI and LICENSE-APACHE-2.0.

## Display labels

English is the default. Override only the labels you need; the library does not detect or manage languages. For example, using the data from Quick start:

```python
svg = generate_mesh_svg(adapters, devices, ble_links, mesh_links, preferred, last,
    labels={"lamp": "LAMPE", "reachable": "Erreichbar",
            "unreachable": "Nicht erreichbar", "connected": "Verbunden",
            "mesh_id": "Mesh-ID"})
```

All supported keys and English defaults:

| Key | Default |
| --- | --- |
| `lamp` | Light |
| `gateway` | Gateway |
| `adapter` | Bluetooth adapter |
| `reachable` | Reachable |
| `unreachable` | Unreachable |
| `connected` | Connected |
| `online` | Online |
| `offline` | Offline |
| `disabled` | Disabled |
| `unknown` | Unknown |
| `mesh_id` | Mesh ID |
| `mac` | MAC |
| `rssi` | RSSI |
| `diagram` | Bluetooth mesh |
| `select_hint` | Tap or hover over a device |
| `missing_routes` | {count} connection(s) without a clear path |

Keep `{count}` in a custom `missing_routes` string to display the number of failed routes. Adapter `type` overrides the `adapter` default. Device names are never stretched or squeezed. Long names are shortened in static SVGs using a width estimate; the interactive viewer measures the actual font and displays as much of the original name as fits. Tooltips always show the complete device name. Other long card labels and metadata may be shortened with an ellipsis using a width estimate; RSSI labels may be fitted to the available space.

### Optional per-card appearance

An adapter or device may include an `appearance` mapping. All fields are
optional, and omitting it preserves the standard appearance. A non-mapping
`appearance` or a non-string `role` or `status` raises `ValueError`, including
on disabled cards.

```python
devices[4]["appearance"] = {
    "role": "SENSOR",
    "status": "Seen nearby",
    "fill": "#18344b",
    "stroke": "#65a9e3",
    "role_color": "#65a9e3",
    "status_color": "#65a9e3",
}
```

`role` and `status` are display text; colors are literal `#RGB` or
`#RRGGBB` values. A disabled node retains its striped fill, disabled status
and colors, but may customize its role. Overrides never alter routing,
availability, grouping, layout or selection keys. The caller chooses the
meaning of these labels and colors; the library has no device-vendor rules.

## Interactive viewer

`viewer_javascript()` returns the bundled JavaScript as a string. Place the SVG inline in your HTML (not in an `<img>` element) and load the script. For example, continuing the Quick start:

```python
from mesh_svg import viewer_javascript

html = f'''<!doctype html><meta charset="utf-8">
{svg}
<div id="info" aria-live="polite"></div>
<script>
{viewer_javascript()}
mountMesh(document.querySelector('svg'), document.getElementById('info'));
</script>'''
Path("mesh.html").write_text(html, encoding="utf-8")
```

`mountMesh(svg, info)` initializes one SVG and returns a viewer with `focus(id)`, `reset()` and `originalView`. It handles hover, click and keyboard selection, highlighting related devices and showing alternative links. A subtle 10% fill overlay in the card’s existing border color and a slightly stronger 2.4-unit border identify a pinned node only. The overlay is drawn on the existing card surface, leaving the foreground, theme-dependent fill and disabled pattern intact. Hover alone does not display the overlay; group highlights do not pin any member. There is no glow or animation, and the overlay never changes the hit box or route geometry. The info element displays the selected device name, or the selection hint when nothing is selected, and any routing warnings. Zoom and pan are host UI features (see `examples/demo.py`). All viewer labels travel with the SVG. A static SVG has an image role; mounting the interactive viewer changes it to a group of keyboard-accessible node buttons.

- `viewer.focus(id)` highlights a node using its current SVG `data-id`. It leaves the pinned selection unchanged. These IDs can change between snapshots.
- `viewer.selectedKey` returns the pinned selection key, or `null` if nothing is pinned. Hover leaves this value unchanged.
- `viewer.selectKey(key)` pins and highlights the node with that key. Use `null` to clear the selection. A key missing from the snapshot also clears the selection.
- `viewer.reset()` clears the pin and returns to the current group view (or the full diagram if no group is selected).

To preserve a pin across snapshots, save `viewer.selectedKey` before replacing the SVG, then pass the saved key to `selectKey()` on the new viewer. Selection keys distinguish adapters from devices and are stable for string and integer IDs. Other hashable IDs require a stable and unique Python `repr()` within their adapter or device dictionary.

The layout and collision avoidance are heuristic, not a guarantee of shortest paths or collision-free results for every network. A route without a clear path is reported in the info element. Dense layouts may still contain overlapping lines or RSSI labels.

### Highlight selected nodes

Call `viewer.highlightKeys(keys)` with the keys of the nodes to highlight.
Use `node_key("d", device_key)` for a device or `node_key("a", adapter_key)`
for a Bluetooth adapter or proxy. The viewer dims all other nodes, primary
connections and logical gateway regions while keeping the layout, paths and
RSSI labels in place.

For example, when a user selects a mesh group, the application can pass the
keys of the group's members. Choosing “All groups” can call
`viewer.highlightKeys(null)` to clear the highlight. An empty array dims
every node. Applying the same set again has no effect.

Hovering over or selecting a node temporarily shows its connections,
including alternative routes. Clearing node focus restores the highlight.
Changing the highlight clears any pinned node selection.

## Development and release

```sh
python -m pip install -e .
python -m unittest discover -s tests -p "test_*.py" -v
```

With Node.js installed, run the viewer contract test locally:

```sh
node tests/test_groups.cjs
```

Browser tests require Playwright and Chromium (development only):

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/test_viewer.py
```

Set `CHROMIUM_PATH` to use an existing Chromium installation. Synthetic regression cases live in `tests/fixtures.py`; they do not generate demo files. Tests cover availability, gateway transitions, geometry, group colors, translations, theme colors, selection and interactive connections, including meshes with up to 200 devices. The tests also check that the committed `mesh-preview.svg` matches the current generator. Regenerate it with `python examples/demo.py` when changing the generator or demo data.

GitHub Actions runs tests on Python 3.10 and 3.13 and browser tests on 3.13.

### GitHub release

From the repository root at the release commit, set the intended version in `pyproject.toml`, update the changelog and installation example, regenerate the README SVG and run all tests. Commit the source files, including `mesh-preview.svg`, but not `examples/explorer.html`, `build/` or `dist/`. Start with an empty `dist/` directory, then build the wheel and source archive and check their metadata:

```sh
python -m pip install build twine
python -m build
python -m twine check --strict dist/*
```

After the release commit passes CI, create a GitHub release with a tag matching the version in `pyproject.toml`.
Use the tag `v1.5.0` for version `1.5.0`. Attach the checked wheel and source archive. Mark development builds as prereleases and use their exact version in the tag.

## License

MIT. See [LICENSE](LICENSE). Bundled Material Design Icons paths are distributed under Apache-2.0; see [LICENSE-MDI](LICENSE-MDI) and [LICENSE-APACHE-2.0](LICENSE-APACHE-2.0).
