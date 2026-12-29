"""Windows notification icon. All window messages run on Tk's UI thread."""
import ctypes as c
from ctypes import wintypes as w
from collections import deque
import startup

user = c.WinDLL('user32', use_last_error=True)
shell = c.WinDLL('shell32', use_last_error=True)
P, U, D = c.c_void_p, w.UINT, w.DWORD
LP, WP = c.c_ssize_t, c.c_size_t
CALLBACK = c.WINFUNCTYPE(LP, P, U, WP, LP)
TRAY_EVENT = 0x8001

class IconData(c.Structure):
    _fields_ = [
        ('size',D),('hwnd',P),('id',U),('flags',U),('callback',U),
        ('icon',P),('tip',c.c_wchar*128),('state',D),('mask',D),
        ('info',c.c_wchar*256),('timeout',U),('title',c.c_wchar*64),
        ('info_flags',D),('guid',c.c_byte*16),('balloon_icon',P)]

def api(name, result, *args):
    f = getattr(user,name)
    f.restype, f.argtypes = result, args
    return f

create = api('CreateWindowExW',P,D,w.LPCWSTR,w.LPCWSTR,D,c.c_int,c.c_int,c.c_int,c.c_int,P,P,P,P)
subclass = api('SetWindowLongPtrW',P,P,c.c_int,P)
forward = api('CallWindowProcW',LP,P,P,U,WP,LP)
destroy = api('DestroyWindow',w.BOOL,P)
send = api('SendMessageW',LP,P,U,WP,LP)
foreground = api('SetForegroundWindow',w.BOOL,P)
menu_create = api('CreatePopupMenu',P)
append = api('AppendMenuW',w.BOOL,P,U,WP,w.LPCWSTR)
popup = api('TrackPopupMenu',U,P,U,c.c_int,c.c_int,c.c_int,P,P)
menu_destroy = api('DestroyMenu',w.BOOL,P)
notify = shell.Shell_NotifyIconW
notify.argtypes = U,c.POINTER(IconData)
notify.restype = w.BOOL
create_icon = api('CreateIcon',P,P,c.c_int,c.c_int,c.c_byte,c.c_byte,P,P)
destroy_icon = api('DestroyIcon',w.BOOL,P)

def waveform():
    mask=bytearray([255]*128)
    pixels=bytearray(32*32*4)
    for i,height in enumerate((8,18,28,14,8)):
        for x in range(2+6*i,6+6*i):
            for y in range(16-height//2,16+height//2):
                mask[y*4+x//8] &= ~(128>>(x%8))
                offset=4*(y*32+x)
                pixels[offset:offset+4]=bytes((255,170,190,255))
    return create_icon(None,32,32,1,32,bytes(mask),bytes(pixels))

class Tray:
    def __init__(self,root,primary,exit_app,mode):
        self.root, self.primary, self.exit_app, self.mode = root,primary,exit_app,mode
        self.pending = deque()
        self.visible = False
        self.frame = int(root.tk.call('wm','frame',root._w),0)
        # A separate invisible window keeps callbacks away from Tk's window procedure.
        self.hwnd = create(0x80,'STATIC','BurmaldaMicTray',0x80000000,0,0,0,0,None,None,None,None)
        if not self.hwnd:
            raise c.WinError(c.get_last_error())
        self.recreated = user.RegisterWindowMessageW('TaskbarCreated')
        self.proc = CALLBACK(self._message)
        self.previous = subclass(self.hwnd,-4,self.proc)
        if not self.previous:
            destroy(self.hwnd)
            raise c.WinError(c.get_last_error())
        self.data = IconData(c.sizeof(IconData),self.hwnd,1,7,TRAY_EVENT)
        self.own_icon = waveform()
        self.data.icon = self.own_icon or send(self.frame,0x7f,0,0) or send(self.frame,0x7f,1,0)
        if not self.data.icon:
            self.data.icon = api('LoadIconW',P,P,P)(None,32512)
        root.bind('<Unmap>',self._unmap,add='+')
        root.bind('<Destroy>',self._destroy,add='+')

    def _message(self,hwnd,msg,wp,lp):
        if msg==TRAY_EVENT:
            if lp==0x202: self.pending.append('open')  # WM_LBUTTONUP
            if lp==0x205: self.pending.append('menu')  # WM_RBUTTONUP
            return 0
        if msg==self.recreated and self.recreated:
            self.pending.append('restart')
        return forward(self.previous,hwnd,msg,wp,lp)

    def _unmap(self,event):
        if event.widget is self.root:
            self.pending.append('minimize')

    def update_tip(self):
        state = {None:'Ожидание','live':'Шумоподавление включено','test':'Запись',
                 'install':'Установка модели'}.get(self.mode(),'Прослушивание')
        tip = 'BurmaldaMic — '+state
        if self.data.tip!=tip:
            self.data.tip=tip
            if self.visible and not notify(1,c.byref(self.data)):
                self.restore()

    def hide(self):
        self.update_tip()
        if not self.visible and notify(0,c.byref(self.data)):
            self.visible=True
            self.root.withdraw()

    def remove(self):
        if self.visible:
            notify(2,c.byref(self.data))
            self.visible=False

    def restore(self):
        self.remove()
        self.root.deiconify()
        self.root.lift()
        foreground(self.frame)

    def menu(self):
        m=menu_create()
        if not m:return
        try:
            append(m,0,1,'Открыть BurmaldaMic')
            if self.mode()!='install':
                append(m,0,2,'Остановить' if self.mode() else 'Запустить шумоподавление')
            append(m,0x800,0,None)
            try:
                enabled=startup.is_registered()
            except OSError:
                enabled=None
            flags=0x1 if enabled is None else (0x8 if enabled else 0)
            append(m,flags,4,'Автозапуск с Windows')
            append(m,0x800,0,None)
            append(m,0,3,'Выход')
            point=w.POINT()
            user.GetCursorPos(c.byref(point))
            foreground(self.hwnd)
            choice=popup(m,0x102,point.x,point.y,0,self.hwnd,None)
            user.PostMessageW(P(self.hwnd),0,0,0)
        finally:
            menu_destroy(m)
        if choice==1:self.restore()
        elif choice==2:
            self.primary()
            if not self.mode(): self.restore()
        elif choice==3:self.exit_app()
        elif choice==4 and enabled is not None:
            try:
                startup.register(not enabled)
                if startup.is_registered()==enabled:
                    raise RuntimeError('Windows не сохранила изменение.')
            except (OSError,RuntimeError) as exc:
                from tkinter import messagebox
                self.restore()
                messagebox.showerror('BurmaldaMic',f'Не удалось изменить автозапуск.\n{exc}',parent=self.root)

    def poll(self):
        while self.pending:
            action=self.pending.popleft()
            if action=='minimize' and self.root.state()=='iconic':
                self.hide()
            elif self.visible:
                if action=='open':self.restore()
                elif action=='menu':self.menu()
                elif action=='restart':
                    self.visible=False
                    self.hide()
                    if not self.visible:self.restore()
        if self.visible:self.update_tip()

    def _destroy(self,event):
        if event.widget is self.root and self.hwnd:
            self.remove()
            subclass(self.hwnd,-4,self.previous)
            destroy(self.hwnd)
            self.hwnd=None
            if self.own_icon:
                destroy_icon(self.own_icon)
                self.own_icon=None
