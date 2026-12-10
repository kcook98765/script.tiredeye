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

