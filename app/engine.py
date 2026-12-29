from install48 import NAME, ROOT, READY, WEIGHTS

class HRFilter:
    def __init__(self):
        import numpy as np
        import dpdfnet
        self.np = np
        self.net = dpdfnet.StreamEnhancer(model=NAME,onnx_path=WEIGHTS if WEIGHTS.is_file() else None)
        # Fill the analysis window before opening the microphone.
        self.net.process(np.zeros(960,dtype=np.float32),sample_rate=48000)
        for _ in range(3):
            self.process(bytes(1920))

    def process(self,raw):
        np = self.np
        samples = np.frombuffer(raw,dtype='<i2').astype(np.float32)/32768
        y = np.asarray(self.net.process(samples,sample_rate=48000),dtype=np.float32).reshape(-1)
        if y.size != 960 or not np.isfinite(y).all():
            raise ValueError(f'HR: получено {y.size} отсчётов вместо 960')
        return np.clip(y*32768,-32768,32767).astype('<i2').tobytes()

