import subprocess
import sys
import importlib.util
from pathlib import Path

NAME = 'dpdfnet2_48khz_hr'
ROOT = Path(__file__).resolve().parent
WEIGHTS = ROOT / 'models' / (NAME + '.onnx')
READY = WEIGHTS if WEIGHTS.is_file() else WEIGHTS.with_suffix('.ready')

def install():
    if not importlib.util.find_spec('dpdfnet'):
        subprocess.run([sys.executable,'-m','pip','install','--disable-pip-version-check',
                        '--timeout','60','dpdfnet'],check=True)
    import dpdfnet
    import numpy as np
    print('Loading', NAME, flush=True)
    net = dpdfnet.StreamEnhancer(model=NAME,onnx_path=WEIGHTS if WEIGHTS.is_file() else None)
    rng = np.random.default_rng(42)
    sizes = []
    for i in range(10):
        x = rng.normal(0,.05,960).astype(np.float32)
        y = np.asarray(net.process(x,sample_rate=48000),dtype=np.float32)
        if not np.isfinite(y).all():
            raise ValueError('Non-finite samples')
        sizes.append(y.size)
    print('48 kHz stream test:',sizes,flush=True)
    if sizes[-5:] != [960]*5:
        raise RuntimeError('Unexpected block size')
    READY.parent.mkdir(exist_ok=True)
    if not WEIGHTS.is_file():
        READY.write_text(NAME,encoding='ascii')

if __name__ == '__main__':
    install()
