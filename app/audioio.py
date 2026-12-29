"""Windows shared audio via WinMM. Mono PCM16, 20 ms per buffer."""
import ctypes as c
from ctypes import wintypes as w
import time

mm = c.WinDLL('winmm')
RATE = 48000
SIZE = RATE//50*2
P, D, A = c.c_void_p, w.DWORD, c.c_size_t

class Caps(c.Structure):
    _fields_ = [('mid',w.WORD),('pid',w.WORD),('ver',D),('name',w.WCHAR*32),
                ('formats',D),('channels',w.WORD),('reserved',w.WORD),('support',D)]

class Format(c.Structure):
    _pack_ = 1
    _fields_ = [('tag',w.WORD),('channels',w.WORD),('rate',D),('bps',D),
                ('align',w.WORD),('bits',w.WORD),('extra',w.WORD)]

class Header(c.Structure):
    _fields_ = [('data',P),('size',D),('used',D),('user',A),('flags',D),
                ('loops',D),('next',P),('reserved',A)]

fmt = Format(1,1,RATE,RATE*2,2,16,0)

def devices(kind):
    caps = Caps()
    result = {}
    for i in range(getattr(mm,kind+'GetNumDevs')()):
        if not getattr(mm,kind+'GetDevCapsW')(i,c.byref(caps),c.sizeof(caps)):
            result[f'{i}  ·  {caps.name}'] = i
    return result

def input_id(index):
    return _endpoint_id(mm.waveInMessage,index)

def output_id(index):
    return _endpoint_id(mm.waveOutMessage,index)

def _endpoint_id(message,index):
    """Query the stable endpoint ID instead of saving the WinMM device number."""
    buf = c.create_unicode_buffer(512)
    if message(P(index), 0x811, c.byref(buf), c.sizeof(buf)) == 0:
        return buf.value
    return ''

def check(code):
    if code:
        buf = c.create_unicode_buffer(256)
        mm.waveInGetErrorTextW(code,buf,256)
        raise OSError(f'WinMM {code} — {buf.value}')

class Port:
    def __init__(self,kind,index,rate=RATE):
        if rate != RATE:
            raise ValueError(rate)
        fmt = Format(1,1,rate,rate*2,2,16,0)
        self.size = rate//50*2
        self.kind, self.handle, self.buffers = kind,P(),[]
        self.capture = kind == 'waveIn'
        self.drops = 0
        self.empty = 0
        self.full_input = 0
        self.priming = 0
        code = getattr(mm,kind+'Open')(c.byref(self.handle),index,c.byref(fmt),0,0,0)
        if code == 1 and self.capture:
            raise OSError('WinMM 1. Проверь доступ к микрофону для классических приложений Windows и монопольный режим.')
        check(code)
        try:
            for _ in range(12 if self.capture else 10):
                data = c.create_string_buffer(self.size)
                h = Header(c.addressof(data),self.size)
                self.send('PrepareHeader',h)
                self.buffers.append((h,data))
                if self.capture:
                    self.send('AddBuffer',h)
            if self.capture:
                self.send('Start')
        except BaseException:
            self.close()
            raise

    def send(self,op,h=None):
        args = () if h is None else (c.byref(h),c.sizeof(h))
        check(getattr(mm,self.kind+op)(self.handle,*args))

    def read(self,stop):
        start = time.monotonic()
        while not stop.is_set():
            h,data = self.buffers[0]
            if h.flags & 1:
                if self.buffers[-1][0].flags & 1:
                    self.full_input += 1
                raw = data.raw
                count = h.used
                h.used = 0
                self.send('AddBuffer',h)
                self.buffers.append(self.buffers.pop(0))
                if count != self.size:
                    raise OSError('Микрофон отключён или вернул неполный блок')
                return raw
            if time.monotonic()-start > 2:
                raise TimeoutError('Микрофон не отвечает')
            time.sleep(.002)

    def prime(self,blocks=3):
        if self.capture or not 1 <= blocks <= len(self.buffers):
            raise ValueError(blocks)
        self.send('Pause')
        self.priming = blocks

    def write(self,raw):
        if len(raw) != self.size:
            raise ValueError(f'Некорректный блок PCM: {len(raw)}')
        # WinMM can return several completed buffers together. Give it
        # one frame to release a header instead of discarding audio immediately.
        deadline = time.perf_counter()+.020
        while True:
            for h,data in self.buffers:
                if not (h.flags & 16):
                    data.raw = raw
                    self.send('Write',h)
                    if self.priming:
                        self.priming -= 1
                        if not self.priming:
                            self.send('Restart')
                    return
            if time.perf_counter() >= deadline:
                break
            time.sleep(.001)
        self.drops += 1
        if not self.drops % 50:
            raise OSError('Выход перегружен. Перезапусти поток.')

    def write_live(self,raw):
        if not self.priming and not any(h.flags & 16 for h,_ in self.buffers):
            self.empty += 1
            self.prime()
        self.write(raw)

    def close(self):
        if self.handle.value:
            self.send('Reset')
            for h,_ in self.buffers:
                self.send('UnprepareHeader',h)
            self.send('Close')
            self.handle.value = None

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.close()

if __name__ == '__main__':
    for kind in ('waveIn','waveOut'):
        for name,index in devices(kind).items():
            print(name, 'format query:',getattr(mm,kind+'Open')(None,index,c.byref(fmt),0,0,1))

