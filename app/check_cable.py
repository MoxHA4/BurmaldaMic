import time, threading
from audioio import devices,Port,SIZE
def cable(kind,name):
    return next(i for n,i in devices(kind).items() if name in n.lower())

if __name__ == '__main__':
    stop = threading.Event()
    with Port('waveOut',cable('waveOut','cable input')) as output, Port('waveIn',cable('waveIn','cable output')) as capture:
        start = time.perf_counter()
        for i in range(100):
            output.write(bytes(SIZE))
            assert len(capture.read(stop)) == SIZE
        print('100 buffers:',round(time.perf_counter()-start,3),'seconds, drops:',output.drops)
