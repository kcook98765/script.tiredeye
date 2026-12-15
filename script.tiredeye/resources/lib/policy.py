"""Pure placement and media formatting logic."""
import re

def corner_rect(rect,corner):
    # Choices 1–4 have a consistent TV safe-area margin. Zero preserves
    # the original view-specific placement, including Estuary Movie Info.
    if corner not in (1,2,3,4):
        return rect
    _,_,width,height=rect
    x=1920-42-width if corner in (2,4) else 42
    y=1080-44-height if corner in (3,4) else 44
    return x,y,width,height

def media_context(kind,title, first_label):
    def number(field):
        raw=first_label((field,))
        return int(raw) if re.fullmatch(r'[0-9]{1,4}',raw) else None
    tvshow=first_label(('TVShowTitle',))
    year=number('Year')
    parts=[]
    if kind in ('episode','season') or (tvshow and tvshow.casefold()!=title.casefold()):
        season=number('Season')
        episode=number('Episode') if kind!='season' else None
        if season is not None and episode is not None:
            parts.append(f'S{season:02d}E{episode:02d}')
        elif season is not None:
            parts.append(f'Season {season}')
        elif episode is not None:
            parts.append(f'Episode {episode}')
    if year is not None and 1000<=year<=9999:
        parts.append(str(year))
    if tvshow and tvshow.casefold()!=title.casefold():
        parts.append(tvshow)
    return ' · '.join(parts)


# Preserve the normal scroll pacing and give the last lines their usual dwell.
SCROLL_START_HOLD = 2.5
SCROLL_END_HOLD = 8.0

def scroll_offset(elapsed, maxoffset, line_height, line_ms, once=False):
    if not line_ms or not maxoffset:
        return 0
    speed = line_height * 1000 / line_ms
    travel = maxoffset / speed
    if not once:
        elapsed %= SCROLL_START_HOLD + travel + SCROLL_END_HOLD
    if elapsed >= SCROLL_START_HOLD + travel:
        return maxoffset
    offset = max(0, int((elapsed - SCROLL_START_HOLD) * speed))
    return offset // 6 * 6

def post_scroll_seconds(index):
    return index + 1 if 0 <= index <= 9 else 3

def auto_minimize_due(now, shown_since, timeout, wait_for_scroll, bottom_since, end_hold):
    if not timeout or now - shown_since < timeout:
        return False
    return not wait_for_scroll or (
        bottom_since is not None and now - bottom_since >= end_hold
    )


def text_width(draw, text, font):
    """Measure text through the Pillow API bundled by this Kodi build."""
    measure=getattr(draw, 'textlength', None)
    if measure is not None:
        return measure(text, font=font)
    return draw.textsize(text, font=font)[0]
