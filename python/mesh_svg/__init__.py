from importlib.resources import files
from .generator import generate_mesh_svg, node_key


def viewer_javascript():
    """Return the bundled interactive SVG viewer JavaScript."""
    return files(__package__).joinpath('viewer.js').read_text(encoding='utf-8')
