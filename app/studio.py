"""Compact native Windows controls for BurmaldaMic."""
import ctypes as ct
import math
import tkinter as tk
from pathlib import Path

BG, WELL, EDGE = '#101127', '#1d1f3b', '#333552'
TEXT, DIM, LILAC = '#f6f5ff', '#acaece', '#beaaff'
AQUA = '#72e7f6'

def native_title(root):
    """Use the Windows frame so the system menu, focus and shortcuts stay native."""
    icon = tk.PhotoImage(width=32,height=32)
    for i,h in enumerate((8,18,28,14,8)):
        x=2+6*i
        icon.put(LILAC,to=(x,16-h//2,x+4,16+h//2))
    root.iconphoto(True,icon)
    root.update_idletasks()
    hwnd=ct.c_void_p(int(root.tk.call('wm','frame',root._w),0))
    def color(value):
        return int.from_bytes(bytes.fromhex(value[1:]),'little')
    def apply():
        for key,val in ((20,1),(35,color(BG)),(36,color(TEXT)),(34,color(EDGE))):
            data=ct.c_uint(val)
            ct.windll.dwmapi.DwmSetWindowAttribute(hwnd,key,ct.byref(data),4)
    apply()
    root.bind('<Map>',lambda e:apply() if e.widget==root else None,add='+')

def font(size,bold=False,mono=False):
    if mono:
        return ('Cascadia Mono',-size)
    if size==13 or (size==14 and bold):
        size=12
    return ('Verdana',-size,'bold' if bold else 'normal')

def box(c,x,y,w,h,r,color,outline=''):
    p=[x+r,y,x+w-r,y,x+w,y,x+w,y+r,x+w,y+h-r,x+w,y+h,x+w-r,y+h,
       x+r,y+h,x,y+h,x,y+h-r,x,y+r,x,y]
    return c.create_polygon(p,smooth=True,splinesteps=20,fill=color,outline=outline)

def text(c,x,y,s,size=14,color=TEXT,bold=False,anchor='w',mono=False):
    return c.create_text(x,y,text=s,font=font(size,bold,mono),fill=color,anchor=anchor)

class Button(tk.Canvas):
    def __init__(self,parent,x,y,w,h,title,fn,kind='normal',base=BG):
        super().__init__(parent,width=w,height=h,highlightthickness=0,bd=0,bg=base,takefocus=1)
        self.w,self.h,self.title,self.fn,self.kind=w,h,title,fn,kind
        self.place(x=x,y=y)
        self.over=self.pressed=self.off=False
        for seq in ('<Enter>','<Leave>','<FocusIn>','<FocusOut>','<ButtonPress-1>','<ButtonRelease-1>'):
            self.bind(seq,self.handle)
        for key in ('<space>','<Return>'):
            self.bind(key,lambda e:self.invoke())
        self.draw()

    def handle(self,e):
        if e.type==tk.EventType.Enter: self.over=True
        if e.type==tk.EventType.Leave: self.over=False
        if e.type==tk.EventType.ButtonPress:
            self.pressed=True
            if not self.off: self.focus_set()
        if e.type==tk.EventType.ButtonRelease:
            fire=self.pressed and 0<=e.x<self.w and 0<=e.y<self.h
            self.pressed=False
            if fire: self.invoke()
        self.draw()

    def invoke(self):
        if not self.off: self.fn()

    def config(self,**kw):
        if 'state' in kw: self.off=kw.pop('state')=='disabled'
        if 'text' in kw: self.title=kw.pop('text')
        if kw: super().config(**kw)
        self.draw()

    def draw(self):
        self.delete('all')
        super().config(cursor='arrow' if self.off else 'hand2',takefocus=int(not self.off))
        active=self.over and not self.off
        color,hover,fg={
          'normal':(WELL,'#343656',TEXT),'record':('#42366f','#514782','#f6f2ff'),
          'link':(BG,WELL,LILAC)
        }[self.kind]
        if self.off: color=hover='#1b1c35'; fg='#8588ad'
        edge=LILAC if self.tk.call('focus')==str(self) and not self.off else ''
        dy=int(self.pressed and active)
        box(self,1,1+dy,self.w-2,self.h-2-dy,13,hover if active else color,edge)
        if self.kind=='record':
            self.create_oval(21,17+dy,30,26+dy,fill=fg,outline='')
        text(self,self.w/2+(9 if self.kind=='record' else 0),self.h/2+dy,self.title,
             13 if self.kind=='link' else 14,fg,self.kind!='link','center')


class Power(Button):
    def __init__(self,parent,fn):
        self.pictures=[tk.PhotoImage(file=str(Path(__file__).with_name(k+'.png'))) for k in ('idle','active')]
        self.inside=False
        super().__init__(parent,0,0,468,242,'Запуск',fn,'primary')
        self.bind('<Motion>',self.track)
        self.bind('<Leave>',self.track,add='+')

    def hit(self,e):
        return (e.x-234)**2+(e.y-110)**2<72**2

    def track(self,e):
        hover=self.hit(e) and not self.off and e.type!=tk.EventType.Leave
        if hover!=self.inside:
            self.inside=hover
            self.draw()

    def handle(self,e):
        if e.type==tk.EventType.ButtonPress and not self.hit(e):return
        if e.type==tk.EventType.ButtonRelease and not self.hit(e):self.pressed=False
        super().handle(e)

    def draw(self):
        self.delete('all')
        tk.Canvas.config(self,cursor='hand2' if self.inside and not self.off else 'arrow',
                         takefocus=int(not self.off))
        self.create_image(0,0,anchor='nw',image=self.pictures[self.kind=='stop'])
        if (self.inside or self.tk.call('focus')==str(self)) and not self.off:
            self.create_oval(164,40,304,180,outline='#efedff',width=2 if self.pressed else 1)
        text(self,234,143,self.title,15,'#ffffff',True,'center')

class Device(Button):
    def __init__(self,parent,y,title,source,on_change=None):
        self.values=[]
        self.value=''
        self.on_change=on_change
        self.source=source
        super().__init__(parent,22,y,424,65,title,self.choose,base=BG)
        for key in ('<Down>','<Up>','<Alt-Down>'):
            self.bind(key,lambda e:self.invoke())

    def get(self): return self.value

    def set(self,value):
        self.value=value
        self.draw()

    def select(self,value):
        self.set(value)
        if self.on_change:self.on_change(value)

    def display_name(self,value):
        def clean(label):
            name=label.split('  ·  ',1)[-1].strip()
            if name.startswith('CABLE') and ' (VB-Audio' in name:
                name=name.split(' (VB-Audio')[0]
            return name
        name=clean(value)
        matches=[v for v in self.values if clean(v)==name]
        if len(matches)>1 and value in matches:
            return f'{name} ({matches.index(value)+1})'
        return name

    def choose(self):
        if not self.values:return
        if hasattr(self,'menu'): self.menu.destroy()
        m=self.menu=tk.Menu(self,tearoff=0,bg=WELL,fg=TEXT,activebackground='#524292',activeforeground=TEXT,
                  font=font(14),relief='flat',bd=0)
        for value in self.values:
            m.add_command(label=('✓  ' if value==self.value else '     ')+self.display_name(value),
                          command=lambda v=value:self.select(v))
        try:
            m.tk_popup(self.winfo_rootx()+18,self.winfo_rooty()+48)
        finally:
            m.grab_release()

    def draw(self):
        self.delete('all')
        tk.Canvas.config(self,cursor='arrow' if self.off else 'hand2',takefocus=int(not self.off))
        focus=self.tk.call('focus')==str(self) and not self.off
        box(self,1,1,422,63,16,'#282a4b' if self.over and not self.off else WELL,LILAC if focus else EDGE)
        col=LILAC if self.source else AQUA
        if self.source=='route':
            col=AQUA
            for i,h in enumerate((6,14,24,12,6)):
                x=20+5*i
                self.create_line(x,32-h//2,x,32+h//2,width=2,fill=col,capstyle='round')
        elif self.source:
            box(self,25,20,10,17,5,col)
            self.create_arc(21,23,39,41,start=180,extent=180,style='arc',width=2,outline=col)
            self.create_line(30,41,30,46,width=2,fill=col)
            self.create_line(25,46,35,46,width=2,fill=col)
        else:
            self.create_arc(20,21,40,42,start=0,extent=180,style='arc',width=2,outline=col)
            for x in (19,36):box(self,x,31,5,11,2,col)
        text(self,57,20,self.title,13,DIM)
        name=self.display_name(self.value)
        prompt='Выбрать микрофон' if self.source is True else 'Выбрать выход'
        item=text(self,57,42,name or (prompt if self.values else 'Нет устройств'),15,TEXT,True)
        while name and self.bbox(item)[2]>381:
            name=name[:-1]
            self.itemconfigure(item,text=name+'…')
        if not self.off:self.create_line(390,30,396,36,402,30,fill=DIM,width=2)

class Levels:
    def __init__(self,c):
        self.c=c
        self.rows=[]
        for x,title,col in ((24,'Вход',LILAC),(246,'Выход',AQUA)):
            text(c,x,469,title,13,DIM)
            number=text(c,x+198,469,'—',13,DIM,anchor='e',mono=True)
            box(c,x,484,198,5,3,EDGE)
            bar=c.create_rectangle(x,484,x,489,fill=col,outline='')
            self.rows.append((bar,number,x))
    def show(self,a,b):
        for v,(bar,num,x) in zip((a,b),self.rows):
            db=20*math.log10(max(v,1e-6))
            self.c.coords(bar,x,484,x+198*max(0,min(1,1+db/60)),489)
            self.c.itemconfigure(num,text=f'{db:.0f} dB' if v else '—')
