"""Geometry for fixed edge presets in skin coordinates."""

UI_SIZE = (1920, 1080)
SAFE_AREA = (42, 44, 1878, 1036)
# overlay_corner values 0–4 are the existing default and four corners.
EDGE_CENTERS = {
    5: (.5, 0),  # Top center
    6: (0, .5),  # Left center
    7: (1, .5),  # Right center
    8: (.5, 1),  # Bottom center
}


def anchored_rect(rect, anchor, *, area=SAFE_AREA):
    left, top, right, bottom = area
    width = min(max(1, rect[2]), right - left)
    height = min(max(1, rect[3]), bottom - top)
    x, y = anchor
    return (left + round((right - left - width) * x),
            top + round((bottom - top - height) * y), width, height)
