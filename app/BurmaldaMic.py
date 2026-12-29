import os, threading, time, sys, queue, traceback
from pathlib import Path

base = Path(__file__).resolve().parent
gui_dir = base / '.venv' / 'gui'
if (base.parent/'runtime/tcl').is_dir():
    gui_dir=base.parent/'runtime/tcl'
if (gui_dir / 'tcl8.6/init.tcl').is_file() and (gui_dir / 'tk8.6/tk.tcl').is_file():
    os.environ['TCL_LIBRARY'] = (gui_dir / 'tcl8.6').as_posix()
    os.environ['TK_LIBRARY'] = (gui_dir / 'tk8.6').as_posix()
import tkinter as tk
import prerequisites
from contextlib import ExitStack
from array import array
from audioio import devices as device_list, Port, input_id, output_id
from studio import BG,TEXT,DIM,LILAC,AQUA,EDGE,Button,Levels,Power,Device,text,font,native_title
from engine import ROOT, READY, HRFilter
from audioio import RATE
from tray import Tray

os.chdir(ROOT)
automatic = '--autostart' in sys.argv
if __name__=='__main__' and '--test-ui' not in sys.argv:
    from startup import single_instance
    show_requested = single_instance(automatic)
else:
    show_requested = lambda:False
root = tk.Tk()
if automatic:
    root.withdraw()
root.title('BurmaldaMic')
white,grey,mint=TEXT,DIM,AQUA
root.configure(bg=BG)
root.resizable(False,False)
root.option_add('*Font',font(14))
events = queue.Queue()
stop = threading.Event()
clips = {}
worker = None
closing = False
current = None
route_file = ROOT/'output.txt'
mic_file = ROOT/'microphone.txt'
try:
    preferred_mic = mic_file.read_text('utf8').strip()
except (OSError, UnicodeError):
    preferred_mic = ''

def save_mic(label):
    global preferred_mic
    preferred_mic = mic_ids[label]
    try:
        mic_file.write_text(preferred_mic,'utf8')
        status.config(text=idle_hint() if preferred_mic else 'Микрофон выбран только для этого сеанса.',fg=DIM)
    except OSError:
        status.config(text='Не удалось сохранить выбор микрофона.',fg=DIM)

try:
    preferred = route_file.read_text('utf8').strip()
except (OSError, UnicodeError):
    preferred = ''

def save_route(label):
    global preferred
    preferred = route_ids[label]
    try:
        route_file.write_text(preferred,'utf8')
        status.config(text=idle_hint() if preferred else 'Выход выбран только для этого сеанса.',fg=DIM)
    except OSError:
        status.config(text='Не удалось сохранить выбор выхода.',fg=DIM)

def devices(kind):
    # WinMM shortens endpoint names to 31 characters. Keep the device ID
    # and remove the incomplete suffix for the known headsets.
    result={}
    for label,index in device_list(kind).items():
        if 'G435 Wireless' in label:
            label=f'{index}  ·  G435 Wireless'
        elif 'USB PnP Audio Devic' in label:
            label=f'{index}  ·  USB PnP Audio Device'
        result[label]=index
    return result

def idle_hint():
    return 'DPDFNet2 HR   ·   48 кГц' if READY.exists() else 'Требуется установка модели'

def refresh():
    global inputs,outputs,routes,route_ids,preferred,mic_ids
    inputs = {n:i for n,i in devices('waveIn').items() if 'cable output' not in n.lower()}
    mic_ids = {name:input_id(i) for name,i in inputs.items()}
    mic.values = list(inputs)
    if preferred_mic:
        mic.set(next((n for n,uid in mic_ids.items() if uid==preferred_mic),''))
    elif mic.get() not in inputs:
        mic.set(next((n for n in inputs if 'G435' in n),next(iter(inputs),'')))
    outs = devices('waveOut')
    routes = outs
    route_ids = {name:output_id(i) for name,i in routes.items()}
    route.values = sorted(routes,key=lambda n:'cable' not in n.lower())
    if preferred:
        label = next((n for n,id_ in route_ids.items() if id_==preferred),'')
    else:
        label = next((n for n in routes if 'cable input' in n.lower()),'')
        if label: preferred = route_ids[label]
    route.set(label)
    outputs = {n:i for n,i in outs.items() if 'cable' not in n.lower()}
    phones.values = list(outputs)
    if phones.get() not in outputs:
        phones.set(next((n for n in outputs if 'G435' in n),next(iter(outputs),'')))
    status.config(text=idle_hint() if label else 'Выбери выход для очищенного звука.',fg=DIM)
    if not mic.get():
        status.config(text='Микрофон не найден. Подключи его или выбери другой.')

def level(raw):
    return max(map(abs,array('h',raw)))/32768

def work(mode,idx,dest):
    try:
        if mode=='install':
            import subprocess
            with open('setup48.log','w',encoding='utf-8') as log:
                proc = subprocess.run([sys.executable,'-u','install48.py'],stdout=log,stderr=subprocess.STDOUT)
            if proc.returncode:
                raise RuntimeError('Не удалось установить HR. Подробности в setup48.log')
            events.put(('results','Шумоподавление готово.'))
            return
        if mode in ('raw','clean'):
            with Port('waveOut',dest,RATE) as out:
                out.prime()
                for block in clips[mode]:
                    if stop.is_set(): break
                    while all(h.flags & 16 for h,_ in out.buffers) and not stop.is_set():
                        time.sleep(.003)
                    out.write(block)
                while any(h.flags & 16 for h,_ in out.buffers) and not stop.is_set():
                    time.sleep(.005)
            return
        filt = HRFilter()
        if stop.is_set(): return
        raw,clean = [],[]
        with ExitStack() as stack:
            out = stack.enter_context(Port('waveOut',dest,RATE)) if mode=='live' else None
            if out:
                out.prime()
            src = stack.enter_context(Port('waveIn',idx,RATE))
            count = 0
            elapsed = 0
            buffer_events = 0
            warn_until = 0
            while not stop.is_set():
                block = src.read(stop)
                if block is None: break
                t = time.perf_counter()
                processed = filt.process(block)
                ms = (time.perf_counter()-t)*1000
                elapsed += ms
                count += 1
                if out:
                    out.write_live(processed)
                    if out.empty + src.full_input != buffer_events:
                        buffer_events = out.empty + src.full_input
                        warn_until = t + 3
                    avg = f'{elapsed/count:.1f}'.replace('.', ',')
                    s = f'Обработка звука: {avg} мс    ·    Пропуски: {out.drops}'
                    if t < warn_until:
                        s += '\nВозможны перебои со звуком'
                else:
                    raw.append(block)
                    clean.append(processed)
                    s = f'Говори…    {count/50:.1f} / 5 с'
                if count%4 == 0 and events.qsize()<4:
                    events.put(('levels',(level(block),level(processed),s)))
                if not out and count==250:
                    events.put(('clips',{'raw':raw,'clean':clean}))
                    break
    except Exception as e:
        traceback.print_exc()
        events.put(('error',str(e)))
    finally:
        events.put(('done',None))

def start(mode):
    global worker,current
    if worker is not None: return
    if mode=='install':
        launch(mode,None,None)
        return
    play = mode in ('raw','clean')
    dest = outputs.get(phones.get()) if play else routes.get(route.get())
    if mode=='live' and dest is None:
        status.config(text='Выбери выход для очищенного звука.',fg=DIM)
        return
    idx = inputs.get(mic.get())
    if (not play and idx is None) or (mode!='test' and dest is None):
        status.config(text='Устройство недоступно. Обнови список.')
        return
    if not play:
        now = devices('waveIn')
        if now.get(mic.get()) != idx or input_id(idx)!=mic_ids[mic.get()]:
            refresh()
            status.config(text='Список микрофонов изменился. Проверь выбор.')
            return
    if mode!='test':
        outs = devices('waveOut')
        label = phones.get() if play else route.get()
        if outs.get(label)!=dest or (not play and output_id(dest)!=route_ids[label]):
            refresh()
            status.config(text='Выход изменился. Проверь выбор.')
            return
    if not play and not preferred_mic:
        save_mic(mic.get())
    launch(mode,idx,dest)

def launch(mode,idx,dest):
    global worker,current
    current = mode
    stop.clear()
    state_view()
    status.config(text={'raw':'Исходный звук','clean':'С шумоподавлением'}.get(mode,'Подготовка…'),fg=mint)
    if mode=='install': status.config(text='Загружаю модель…')
    worker = threading.Thread(target=work,args=(mode,idx,dest),daemon=True)
    worker.start()

def tick():
    global worker,current
    if not closing and show_requested():
        if tray: tray.restore()
        else: root.deiconify()
    if tray and not closing:
        tray.poll()
    while not events.empty():
        action,data = events.get()
        if action=='levels':
            a,b,s = data
            scope.show(a,b)
            status.config(text=s)
        elif action=='clips':
            clips.update(data)
        elif action=='results':
            status.config(text=data,fg=white)
        elif action=='error':
            if tray and tray.visible and not closing:
                tray.restore()
            status.config(text=data,fg='#ff9f91')
        elif action=='done':
            worker = None
            finished = current
            current = None
            state_view()
            scope.show(0,0)
            if status.cget('fg')==mint:
                status.config(text='Запись готова' if finished=='test' and not stop.is_set() and clips else idle_hint(),fg=grey)
    if closing and worker is None:
        root.destroy()
    else:
        root.after(40,tick)

def close():
    global closing
    closing = True
    stop.set()

def start_at_login(attempt=0):
    if closing or worker is not None or not automatic:
        return
    if tray and not tray.visible and root.state()=='withdrawn':
        tray.hide()
    refresh()
    have_audio = (preferred_mic and preferred and mic.get() and route.get())
    if attempt<30 and (not have_audio or (tray and not tray.visible and root.state()=='withdrawn')):
        root.after(1000,start_at_login,attempt+1)
        return
    if not tray or not tray.visible:
        root.deiconify()
    if have_audio and READY.is_file():
        start('live')
        if worker is not None:return
    if tray and tray.visible:tray.restore()
    status.config(text='Автозапуск: проверь микрофон, выход и установку модели.',fg='#ff9f91')


def primary():
    global automatic
    automatic = False
    if worker is not None:
        stop.set()
    else:
        start('live' if READY.exists() else 'install')

def state_view():
    idle = current is None
    installed = READY.exists()
    for field in (mic,route,phones):
        field.config(state='readonly' if idle else 'disabled')
    for button,available in ((update,True),(test,installed),(original,'raw' in clips),(filtered,'clean' in clips)):
        button.config(state='normal' if idle and available else 'disabled')
    go.kind='primary' if idle else 'stop'
    title='Запуск' if installed else 'Установить'
    if not idle:
        title={'test':'Отмена','install':'Загрузка'}.get(current,'Стоп')
    go.config(text=title,state='disabled' if current=='install' else 'normal')
    captions={None:'Шумоподавление выключено','live':'Шумоподавление включено',
              'test':'Запись голоса','raw':'Исходная запись','clean':'Очищенная запись',
              'install':'Установка модели'}
    c.itemconfigure(headline,text=captions[current],fill=TEXT if idle else AQUA)

c=tk.Canvas(root,width=468,height=674,bg=BG,highlightthickness=0,bd=0)
c.pack()
go=Power(c,primary)
headline=text(c,234,240,'',21,TEXT,True,'center')
go.place_configure(height=224)
status=tk.Label(c,bg=BG,fg=DIM,font=font(13),anchor='center',justify='center',wraplength=438,bd=0)
status.place(x=13,y=255,width=442,height=37)
mic=Device(c,295,'Микрофон',True,save_mic)
route=Device(c,369,'Выход очищенного звука','route',save_route)
phones=Device(c,553,'Наушники для проверки',False)
scope=Levels(c)
text(c,24,526,'Проверка голоса',16,TEXT,True)
update=Button(c,277,510,174,34,'↻   Обновить устройства',refresh,'link')
test=Button(c,22,626,186,43,'Записать 5 секунд',lambda:start('test'),'record')
original=Button(c,217,626,103,43,'До',lambda:start('raw'))
filtered=Button(c,329,626,117,43,'После',lambda:start('clean'))
state_view()
root.protocol('WM_DELETE_WINDOW',close)
refresh()
native_title(root)
try:
    tray=Tray(root,primary,close,lambda:current)
except OSError:
    tray=None  # Keep ordinary taskbar minimization if Windows refuses the tray window.
if automatic:
    root.after(100,start_at_login)
elif '--test-ui' not in sys.argv:
    def setup_first_run():
        if not prerequisites.has_runtime():
            prerequisites.ask('runtime')
        if not preferred and not prerequisites.has_cable():
            if prerequisites.ask('cable'): refresh()
    root.after(200,setup_first_run)
tick()
if '--test-ui' in sys.argv:
    root.withdraw()
    root.update()
    print(mic.get(),phones.get(),route.get(),READY.exists())
    root.destroy()
else:
    root.mainloop()
