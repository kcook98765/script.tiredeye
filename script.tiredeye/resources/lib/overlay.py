"""Render the reading card and position Kodi image controls."""
import time
from pathlib import Path
from tempfile import TemporaryDirectory
import xbmc
import xbmcgui
from PIL import Image,ImageDraw,ImageFont
from .policy import auto_minimize_due, corner_rect, scroll_offset

BADGE=str(Path(__file__).resolve().parents[2]/"waiting.png")
BADGE_BOUNDS=(1818,44,64,64)
EXPAND_SECONDS=.30

def lens_font(size):
    return ImageFont.truetype(str(Path(__file__).resolve().parents[1]/"fonts/DejaVuSans.ttf"),size)

def bounds(w, rect):
    if xbmc.getSkinDir()=='skin.estuary':
        return rect
    sx=(w.getWidth() or 1920)/1920
    sy=(w.getHeight() or 1080)/1080
    x,y,width,height=rect
    return round(x*sx),round(y*sy),max(1,round(width*sx)),max(1,round(height*sy))

def detach(w,control):
    if control is not None:
        try:w.removeControl(control)
        except RuntimeError:pass  # Kodi may already have closed the window.

def fit(draw,value,font,width):
    if draw.textlength(value,font=font)<=width:return value
    lo,hi=0,len(value)
    while lo<hi:
        n=(lo+hi+1)//2
        if draw.textlength(value[:n]+'…',font=font)<=width:lo=n
        else:hi=n-1
    return value[:lo].rstrip()+'…'

class Panel:
    def __init__(self,w,state,root,animate=False,corner=0):
        self.w=w
        wid,cid,mode,title,plot,(rate,self.ms),scale,detail_line=state
        if mode=='control':
            self.x,self.y,bw,bh=1350,36,534,151
        elif wid==12003 and mode=='plot':
            self.x,self.y,bw,bh=34,165,575,505
        else:
            self.x,self.y,bw,bh=1268,132,610,310 if mode=='title' else 490
        self.bw,self.bh=bw,bh
        self.end=bounds(w,corner_rect((self.x,self.y,bw,bh),corner))
        x,y,iw,ih=bounds(w,corner_rect(BADGE_BOUNDS,corner))
        sw,sh=max(1,self.end[2]//9),max(1,self.end[3]//9)
        # Start centered on the waiting icon, including in lower corners.
        self.start=(x+(iw-sw)//2,y+(ih-sh)//2,sw,sh)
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
                while d.textlength(word,font=font)>bw-44:
                    n=max(1,int(len(word)*(bw-52)/d.textlength(word,font=font)))
                    while n>1 and d.textlength(word[:n],font=font)>bw-44:n-=1
                    words.append(word[:n]);word=word[n:]
                words.append(word)
            for word in words:
                if line and d.textlength(line+' '+word,font=font)>bw-44:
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

