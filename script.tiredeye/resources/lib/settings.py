import xbmcaddon

ADDON_ID='script.tiredeye'
SCROLL={0:('Off',0),1:('Slow',2800),2:('Normal',1850),3:('Fast',1050)}
SIZES=(100,125,150,175)
TIMEOUTS=(0,5,10,15,20,25,30)
ADDON=xbmcaddon.Addon(ADDON_ID)

def size():
    selection=ADDON.getSettingInt('text_size')
    return SIZES[selection] if 0<=selection<len(SIZES) else SIZES[0]
