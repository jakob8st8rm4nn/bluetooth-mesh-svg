"""Create one interactive example of a Bluetooth mesh (no hardware required)."""
from pathlib import Path
from mesh_svg import generate_mesh_svg, viewer_javascript


def demo_svg():
    adapters = {
        "local": {"name": "Raspberry Pi · hci0", "mac": "02:00:00:01:00:01",
                  "online": True, "disabled": False, "type": "Local Bluetooth adapter"},
        "proxy": {"name": "ESP32 Proxy", "mac": "02:00:00:01:00:02",
                  "online": True, "disabled": False, "type": "Bluetooth proxy"},
        "disabled": {"name": "Workshop proxy", "mac": "02:00:00:01:00:04",
                     "online": False, "disabled": True, "type": "Bluetooth proxy"},
        "offline": {"name": "Spare proxy", "online": False, "disabled": False, "type": "Bluetooth proxy"},
    }
    names = ["Ceiling light", "Floor lamp", "Kitchen", "Hallway",
             "Dining room", "Bedroom", "Office", "Garage",
             "Study gateway", "Attic light", "Desk lamp", "Reading light", "Bookcase",
             "Window light", "Porch light"]
    devices = {
        i: {"name": name, "mesh_id": i, "disabled": name == "Porch light", "mac": f"02:00:00:02:00:{i:02X}"}
        for i, name in enumerate(names, 1)
    }
    ble_links = [("local", 1, -52), ("proxy", 2, None), ("local", 9, -59), ("proxy", 10, -67)]
    mesh_links = [(1, 3), (1, 4), (2, 4), (2, 5), (9, 11), (9, 12), (9, 13)]
    preferred = {3: 1, 4: 1, 5: 2, 11: 9, 12: 9, 13: 9}
    last = {**preferred, 6: 2, 7: 2, 14: 9}
    return generate_mesh_svg(
        adapters, devices, ble_links, mesh_links, preferred, last,
        labels={"diagram": "Example Bluetooth mesh"},
    )


def demo_html(svg):
    return f'''<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bluetooth Mesh SVG example</title>
<style>
body {{ background: var(--mesh-svg-background, #121212); color: var(--mesh-svg-text, #e1e1e1); font: 14px Arial; margin: 12px; }}
button {{ background: var(--mesh-svg-card, #1c1c1c); color: var(--mesh-svg-text, #e1e1e1); border: 1px solid var(--mesh-svg-divider, #373737);
          padding: 8px; border-radius: 6px; }}
svg {{ width: 100%; height: 75vh; display: block; touch-action: none; }}
#info {{ text-align: center; padding: 12px; }}
</style>
<button id="minus" aria-label="Zoom out">−</button>
<button id="plus" aria-label="Zoom in">+</button>
<button id="fit">Fit</button>
{svg}
<div id="info" aria-live="polite"></div>
<script>
{viewer_javascript()}
const svg = document.querySelector('svg');
const viewer = mountMesh(svg, document.getElementById('info'));
function zoom(factor) {{
    const v = svg.viewBox.baseVal;
    svg.setAttribute('viewBox', [v.x+v.width*(1-factor)/2,
        v.y+v.height*(1-factor)/2, v.width*factor, v.height*factor].join(' '));
}}
document.getElementById('minus').onclick = () => zoom(1.25);
document.getElementById('plus').onclick = () => zoom(.8);
document.getElementById('fit').onclick = () => svg.setAttribute('viewBox', viewer.originalView);
let drag;
svg.addEventListener('pointerdown', e => {{
    if (e.target.closest('.node')) return;
    drag = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse());
    svg.setPointerCapture(e.pointerId);
}});
svg.addEventListener('pointermove', e => {{
    if (!drag) return;
    const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse());
    const v = svg.viewBox.baseVal;
    svg.setAttribute('viewBox', [v.x+drag.x-p.x, v.y+drag.y-p.y, v.width, v.height].join(' '));
}});
svg.addEventListener('pointerup', () => drag = null);
svg.addEventListener('pointercancel', () => drag = null);
</script>
</html>'''


if __name__ == "__main__":
    svg = demo_svg()
    preview = Path(__file__).resolve().parents[1] / "mesh-preview.svg"
    preview.write_text(svg + "\n", encoding="utf-8")
    output = Path(__file__).with_name("explorer.html")
    output.write_text(demo_html(svg), encoding="utf-8")
    print(preview.resolve())
    print(output.resolve())
