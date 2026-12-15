"""Observe Kodi focus and metadata; never intercept input."""
import json
import re
import xbmc
import xbmcgui
from .policy import media_context
from .settings import ADDON, SCROLL, size

PLOT_IDS={138,139}

def snapshot():
    # Only observe Kodi UI state; never consume or register an input action.
    return (xbmcgui.getCurrentWindowId(),xbmcgui.getCurrentWindowDialogId(),
            xbmc.getInfoLabel('Container.CurrentItem'),
            xbmc.getInfoLabel('System.CurrentControl'),
            xbmc.getInfoLabel('ListItem.Title'),
            xbmc.getInfoLabel('ListItem.DBID'))


def clean(s):
    s=re.sub(r'\[(?:/?(?:B|I|UPPERCASE|LOWERCASE|COLOR)(?: [^\]]+)?|CR)\]', ' ', s, flags=re.I)
    return ' '.join(s.split())

# Retain Estuary's movie-info focus behavior. Other metadata views use
# Kodi's native focused ListItem labels, without guessing skin control IDs.
INFO_WINDOWS={10135,10146,10600,10601,12001,12003}

def speed(wid):
    setting='info_speed' if wid in INFO_WINDOWS else 'list_speed'
    return SCROLL.get(ADDON.getSettingInt(setting),SCROLL[2])

def first_label(fields):
    for field in fields:
        value=clean(xbmc.getInfoLabel('ListItem.'+field))
        if value:return value
    return ''

def focus():
    active=xbmcgui.getCurrentWindowId()
    dialog=xbmcgui.getCurrentWindowDialogId()
    wid=dialog if dialog>9999 else active
    if xbmc.getCondVisibility('System.ScreenSaverActive') or xbmc.Player().isPlayingVideo():return None
    if dialog>9999 and wid not in INFO_WINDOWS:return None
    estuary=xbmc.getSkinDir()=='skin.estuary'
    kind=first_label(('DBType',))
    label=first_label(('Label',))
    if label in ('..','[..]') or xbmc.getCondVisibility('ListItem.IsParentFolder'):
        return None
    try:
        w=xbmcgui.Window(wid)
        cid=w.getFocusId() if wid==12003 and estuary and kind=='movie' else 0
        # A media window may retain a ListItem label even after focus moves
        # to a menu. Only draw on an actual focused list/grid outside Info.
        if wid not in INFO_WINDOWS and not isinstance(w.getFocus(),xbmcgui.ControlList):
            return None
    except RuntimeError:
        return None
    title=first_label(('Title','AddonName','Label'))
    if not title:return None
    if kind=='episode':
        episode_name=first_label(('EpisodeName',))
        if episode_name:title=episode_name
    detail_line=media_context(kind,title,first_label)
    plot=first_label(('Plot','PlotOutline'))
    if wid==12003 and estuary and kind=='movie' and cid not in PLOT_IDS:
        r=json.loads(xbmc.executeJSONRPC('{"jsonrpc":"2.0","id":1,"method":"GUI.GetProperties","params":{"properties":["currentcontrol"]}}'))
        txt=r.get('result',{}).get('currentcontrol',{}).get('label','')
        txt=clean(txt)
        for suffix in (' ( )', ' ()'):
            if txt.endswith(suffix):
                txt=txt[:-len(suffix)]
        return (wid,cid,'control',txt or 'Movie Info','',speed(wid),size(),'')
    if plot:
        mode='plot' if wid==12003 and estuary else 'generic'
        return (wid,cid,mode,title,plot[:8000],speed(wid),size(),detail_line)
    description=first_label(('AddonDescription','AddonSummary','Comment'))
    if not description and (active in (10500,10502,10503) or wid in (10135,12001)):
        unique=[]
        for field in ('Artist','Album'):
            value=first_label((field,))
            if value and value not in unique and value.casefold()!=title.casefold():
                unique.append(value)
        description=' · '.join(unique)
    if description:
        return (wid,0,'description',title,description[:8000],speed(wid),size(),detail_line)
    return (wid,0,'title',title,'',speed(wid),size(),detail_line)

