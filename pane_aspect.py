# Keep every pane from getting too wide. The limit is 16:9, where 16 is the
# width of the pane (split) and 9 is the full height of the OS window. A pane
# wider than that gets blank bars on its left and right, so its text sits in
# the middle instead of stretching across an ultrawide monitor. So on a 32:9
# screen a single pane has bars, as do two panes stacked one above the other,
# while two side-by-side panes have none.
#
# Loaded as a global watcher (`watcher pane_aspect.py` in kitty.conf). kitty
# has no option for this, so it wraps Window.set_geometry: the layout still
# hands each pane its full area, and the cells are narrowed and centred inside
# it just before the geometry is applied. The removed width is reported as
# padding, so borders stay on the pane's real edges and the bars are filled
# with the pane's background. kitty loads this once, so changes need a restart.

from kitty.fast_data_types import viewport_for_window
from kitty.types import Edges
from kitty.utils import log_error
from kitty.window import Window

MAX_ASPECT = 16 / 9  # widest allowed pane, as pane width / OS window height


def limit_aspect(g, window_height: int):
    """Return geometry `g` with its columns cut down to fit MAX_ASPECT."""
    if g.xnum < 2 or g.ynum < 1:
        return g
    cell_width = (g.right - g.left) // g.xnum
    if cell_width < 1:
        return g
    # the pane is its cells plus everything around them (padding, border, margin)
    side_space = g.spaces.left + g.spaces.right
    pane_width = g.right - g.left + side_space
    max_width = int(window_height * MAX_ASPECT)
    if pane_width <= max_width:
        return g
    xnum = max(1, (max_width - side_space) // cell_width)
    cut = (g.xnum - xnum) * cell_width
    if cut <= 0:
        return g
    left = cut // 2
    right = cut - left
    s, c = g.spaces, g.compensatory
    return g._replace(
        left=g.left + left,
        right=g.right - right,
        xnum=xnum,
        spaces=Edges(s.left + left, s.top, s.right + right, s.bottom),
        compensatory=Edges(c.left + left, c.top, c.right + right, c.bottom),
    )


def _install() -> None:
    original = Window.set_geometry
    if getattr(original, 'limits_aspect', False):
        return

    def set_geometry(self, new_geometry):
        try:
            window_height = viewport_for_window(self.os_window_id)[3]
            new_geometry = limit_aspect(new_geometry, window_height)
        except Exception as err:
            log_error(f'pane_aspect.py: could not limit pane width: {err}')
        original(self, new_geometry)

    set_geometry.limits_aspect = True
    Window.set_geometry = set_geometry


_install()
