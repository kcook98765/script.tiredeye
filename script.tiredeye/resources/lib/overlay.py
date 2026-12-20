"""Render the reading card and position Kodi image controls."""
import time
from math import ceil, floor
from pathlib import Path
from tempfile import TemporaryDirectory
import xbmc
import xbmcgui
from PIL import Image,ImageDraw,ImageFont
from .policy import auto_minimize_due, corner_rect, scroll_offset, text_width
from .placement import EDGE_CENTERS, SAFE_AREA, UI_SIZE, anchored_rect

BADGE=str(Path(__file__).resolve().parents[2]/"waiting.png")
BADGE_BOUNDS=(1818,44,64,64)
EXPAND_SECONDS=.30

def card_rect(wid, mode):
    if mode=='control':
        return (1350,36,534,151)
    if wid==12003 and mode=='plot':
        return (34,165,575,505)
    return (1268,132,610,310 if mode=='title' else 490)

def compact_rect(rect, scale, *, align_left):
    x, y, width, height = rect
    compact_width = round(width * scale / 100)
    compact_height = round(height * scale / 100)
    # Default Movie Info plot sits on the left. Other default cards sit on
    # the right. Fixed presets will position these dimensions separately.
    if not align_left:
        x += width - compact_width
    return x, y, compact_width, compact_height

def badge_bounds(w, corner):
    return bounds(w, corner_rect(BADGE_BOUNDS, corner), anchor=EDGE_CENTERS.get(corner))

def lens_font(size):
    return ImageFont.truetype(str(Path(__file__).resolve().parents[1]/"fonts/DejaVuSans.ttf"),size)

def coordinate_size(w):
    if xbmc.getSkinDir()=='skin.estuary':
        return UI_SIZE
    return w.getWidth() or UI_SIZE[0],w.getHeight() or UI_SIZE[1]

def scaled_safe_area(width,height):
    ui_width,ui_height=UI_SIZE
    left,top,right,bottom=SAFE_AREA
    return (ceil(left*width/ui_width),ceil(top*height/ui_height),
            floor(right*width/ui_width),floor(bottom*height/ui_height))

def bounds(w, rect, *, anchor=None):
    ui_width,ui_height=UI_SIZE
    coord_width,coord_height=coordinate_size(w)
    if (coord_width,coord_height)==UI_SIZE and anchor is None:
        return rect
    sx,sy=coord_width/ui_width,coord_height/ui_height
    x,y,width,height=rect
    x,y=round(x*sx),round(y*sy)
    width,height=max(1,round(width*sx)),max(1,round(height*sy))
    if anchor is not None:
        return anchored_rect((x,y,width,height),anchor,area=scaled_safe_area(coord_width,coord_height))
    return x,y,width,height

def detach(w,control):
    if control is not None:
        try:w.removeControl(control)
        except RuntimeError:pass  # Kodi may already have closed the window.

def fit(draw,value,font,width):
    if text_width(draw,value,font)<=width:return value
    lo,hi=0,len(value)
    while lo<hi:
        n=(lo+hi+1)//2
        if text_width(draw,value[:n]+'…',font)<=width:lo=n
        else:hi=n-1
    return value[:lo].rstrip()+'…'

class Panel:
    def __init__(self,w,state,root,animate=False,corner=0):
        self.w=w
        wid,cid,mode,title,plot,(rate,self.ms),scale,detail_line=state
        original=card_rect(wid,mode)
        _,_,bw,bh=original
        self.anchor=EDGE_CENTERS.get(corner)
        footprint=original
        if scale<100:
            # Scale the finished texture in Kodi so the text, border and
            # padding shrink together without changing wrapping or scroll.
            footprint=compact_rect(original,scale,align_left=wid==12003 and mode=='plot')
            scale=100
        rect=corner_rect(footprint,corner)
        self.end=bounds(w,rect,anchor=self.anchor)
        x,y,iw,ih=badge_bounds(w,corner)
        sw,sh=max(1,self.end[2]//9),max(1,self.end[3]//9)
        if self.anchor is not None:
            sw,sh=min(sw,iw),min(sh,ih)
        if self.anchor is None:
            # Start centered on the waiting icon, including in lower corners.
            self.start=(x+(iw-sw)//2,y+(ih-sh)//2,sw,sh)
        else:
            self.animation_area=scaled_safe_area(*coordinate_size(w))
            self.start=anchored_rect((0,0,sw,sh),self.anchor,area=self.animation_area)
        self.animating=animate
        self.layout=self.start if animate else self.end
        self.path=TemporaryDirectory(prefix='focus-plot-',dir=root)
        self.frame=Image.new('RGB',(bw,bh),'#101921')
        d=ImageDraw.Draw(self.frame)
        d.rectangle((0,0,bw-1,bh-1),outline='#ffe259',width=4)
        header={'control':'MOVIE INFO CONTROL','title':'SELECTED ITEM',
                'description':'DETAILS','plot':'PLOT','generic':'PLOT'}[mode]
        body_mode=mode!='control'
        if body_mode and self.ms:header+='  |  '+rate.upper()
        d.text((22,14),header,font=lens_font(25),fill='#ffe259')
        namefont=lens_font(round(43*scale/100))
        if mode!='title':
            d.text((22,52),fit(d,title,namefont,bw-46),font=namefont,fill='white')
        self.top=62 if mode=='title' else max(121,round(62+48*scale/100))
        if detail_line:
            context_font=lens_font(round(31*scale/100))
            d.text((22,self.top-5),fit(d,detail_line,context_font,bw-46),
                   font=context_font,fill='#e0edfa')
            self.top+=round(37*scale/100)
        self.line=round((56 if mode=='title' else 44)*scale/100)
        self.visible=bh-self.top-22
        self.maxoffset=0
        if body_mode:
            if mode=='title':plot=title[:2000]
            font=namefont if mode=='title' else lens_font(round(34*scale/100))
            lines=[];line=''
            words=[]
            for word in plot.split():
                while text_width(d,word,font)>bw-44:
                    n=max(1,int(len(word)*(bw-52)/text_width(d,word,font)))
                    while n>1 and text_width(d,word[:n],font)>bw-44:n-=1
                    words.append(word[:n]);word=word[n:]
                words.append(word)
            for word in words:
                if line and text_width(d,line+' '+word,font)>bw-44:
                    lines.append(line);line=word
                else:line=(line+' '+word).lstrip()
            if line:lines.append(line)
            self.body=Image.new('RGB',(bw-44,max(self.visible,self.line*len(lines)+8)),'#101921')
            q=ImageDraw.Draw(self.body)
            for i,line in enumerate(lines):q.text((0,i*self.line+4),line,font=font,fill='white')
            self.maxoffset=max(0,self.body.height-self.visible)
        self.can_scroll=bool(self.ms and self.maxoffset)
        self.bottom_since=None
        self.plot=body_mode
        self.ctrl=None; self.prev=None;self.offset=-1;self.n=0
        try:
            self.render(0)
        except Exception:
            self.close()
            raise
        self.since=time.monotonic()+(EXPAND_SECONDS if animate else 0)
    def render(self,offset):
        if self.offset==offset:return
        self.n+=1
        png=Path(self.path.name)/f'{self.n}.png'
        im=self.frame.copy()
        if self.plot:im.paste(self.body.crop((0,offset,self.body.width,offset+self.visible)),(22,self.top))
        im.save(png,compress_level=1)
        if self.ctrl is None:
            self.ctrl=xbmcgui.ControlImage(*self.layout,str(png))
            self.w.addControl(self.ctrl)
        else:
            self.ctrl.setImage(str(png),False)
        # Keep the current and prior file available to Kodi's texture loader.
        if self.prev and self.n>=3:
            (Path(self.path.name)/f'{self.n-2}.png').unlink(missing_ok=True)
        self.prev=png;self.offset=offset
    def auto_minimize_due(self,now,timeout,finish_scroll,end_hold):
        return auto_minimize_due(now,self.since,timeout,
                                 finish_scroll and self.can_scroll,self.bottom_since,end_hold)
    def tick(self,finish_scroll=False):
        if self.animating:
            f=max(0,min(1,(time.monotonic()-self.since+EXPAND_SECONDS)/EXPAND_SECONDS))
            k=1-(1-f)**3
            rect=tuple(round(a+(b-a)*k) for a,b in zip(self.start,self.end))
            if self.anchor is not None:
                # Resize into the anchored edge throughout the animation.
                rect=anchored_rect(rect,self.anchor,area=self.animation_area)
            if rect!=self.layout:
                x,y,w,h=rect
                self.ctrl.setPosition(x,y)
                self.ctrl.setWidth(w)
                self.ctrl.setHeight(h)
                self.layout=rect
            self.animating=f<1
            if self.animating:return
        if self.can_scroll:
            offset=scroll_offset(time.monotonic()-self.since,self.maxoffset,
                                 self.line,self.ms,once=finish_scroll)
            self.render(offset)
            if offset==self.maxoffset:
                if self.bottom_since is None:self.bottom_since=time.monotonic()
            else:
                self.bottom_since=None
    def close(self,detach_control=True):
        try:
            if detach_control:detach(self.w,self.ctrl)
        finally:
            self.path.cleanup()

