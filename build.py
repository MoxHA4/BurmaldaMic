"""Build on Windows x64 with CPython 3.12 and MinGW-w64."""
from pathlib import Path
import hashlib, shutil, struct, subprocess, sys, sysconfig, tempfile, zipfile
import urllib.request

ROOT=Path(__file__).resolve().parent
CODE=ROOT/'app' if (ROOT/'app/BurmaldaMic.py').is_file() else ROOT
BASE=Path(sys.base_prefix)
SITE=Path(sysconfig.get_path('purelib'))
APP='BurmaldaMic.py engine.py audioio.py studio.py tray.py startup.py install48.py prerequisites.py active.png idle.png'.split()
DOC=['README.md','THIRD_PARTY.md','LICENSE']
TOOLS='launcher.c build.py requirements.txt .gitignore .gitattributes Start.cmd'.split()
EXTRA=['Diagnose.cmd','InstallCable.cmd']
MODEL='dpdfnet2_48khz_hr.onnx'
SHA='7f0575a5cec0ba4ffd8f8bd657e06d007e4ccdd955d76faab922b9d3291dc14b'
PACKAGES='numpy onnxruntime dpdfnet filelock librosa lazy_loader packaging'.split()
skip=shutil.ignore_patterns('__pycache__','*.pyc','tests','*.pdb','direct_url.json','RECORD')

def icon(dest):
    # 32-bit Windows icon in a single ICO directory entry.
    pixels=bytearray()
    for y in range(31,-1,-1):
        for x in range(32):
            h=(8,18,28,14,8)[min(4,max(0,(x-2)//6))]
            bar=2<=x<30 and (x-2)%6<4 and abs(y-15.5)<h/2
            pixels.extend((255,170,190,255) if bar else (39,17,16,255))
    data=struct.pack('<IIIHHIIIIII',40,32,64,1,32,0,len(pixels),0,0,0,0)+pixels+bytes(128)
    dest.write_bytes(struct.pack('<HHHBBBBHHII',0,1,1,32,32,0,0,1,32,len(data),22)+data)

def runtime(out):
    out.mkdir()
    for name in ['pythonw.exe','python.exe','python3.dll','python312.dll','LICENSE.txt','vcruntime140.dll','vcruntime140_1.dll']:
        shutil.copyfile(BASE/name,out/name)
    for path in (BASE/'DLLs').iterdir():
        if path.suffix in ('.pyd','.dll') and 'test' not in path.name:
            shutil.copyfile(path,out/path.name)
    with zipfile.ZipFile(out/'python312.zip','w',zipfile.ZIP_DEFLATED) as z:
        lib=BASE/'Lib'
        for f in lib.rglob('*.py'):
            rel=f.relative_to(lib)
            if set(rel.parts)&{'site-packages','test','tests','idlelib','ensurepip','turtledemo','venv'}:continue
            z.write(f,rel.as_posix())
    (out/'python312._pth').write_text('python312.zip\n.\npackages\n..\\app\n','ascii')
    for name in ['tcl8','tcl8.6','tk8.6']:
        shutil.copytree(BASE/'tcl'/name,out/'tcl'/name,ignore=skip)
    pk=out/'packages'
    for name in PACKAGES:
        shutil.copytree(SITE/name,pk/name,ignore=skip)
        meta=next(SITE.glob(name+'-*.dist-info'))
        shutil.copytree(meta,pk/meta.name,ignore=skip)
    shutil.copytree(SITE/'numpy.libs',pk/'numpy.libs',ignore=skip)

def stage(out):
    app=out/'app'
    (app/'models').mkdir(parents=True)
    for f in APP:shutil.copyfile(CODE/f,app/f)
    for f in DOC+EXTRA:shutil.copyfile(ROOT/f,out/f)
    weights=CODE/'models'/MODEL
    if not weights.exists():
        url='https://huggingface.co/Ceva-IP/DPDFNet/resolve/main/onnx/'+MODEL
        with urllib.request.urlopen(url,timeout=120) as r:data=r.read()
    else:data=weights.read_bytes()
    if hashlib.sha256(data).hexdigest()!=SHA:raise ValueError('Unexpected DPDFNet2 checkpoint')
    (app/'models'/MODEL).write_bytes(data)
    icon(out.parent/'app.ico')
    (out.parent/'icon.rc').write_text('1 ICON "app.ico"\n','ascii')
    subprocess.run(['windres','icon.rc','icon.o'],cwd=out.parent,check=True)
    subprocess.run(['gcc',ROOT/'launcher.c','icon.o','-mwindows','-O2','-s','-static-libgcc','-o',out/'BurmaldaMic.exe'],cwd=out.parent,check=True)
    runtime(out/'runtime')
    subprocess.run([out/'BurmaldaMic.exe','--test-ui'],cwd=out,check=True,timeout=30)
    subprocess.run([out/'runtime/python.exe','-B','-X','utf8',app/'install48.py'],cwd=out,check=True,timeout=60)

def build():
    if sys.version_info[:2]!=(3,12) or struct.calcsize('P')!=8:
        raise RuntimeError('Use CPython 3.12 x64')
    dest=ROOT/'dist'
    dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        out=Path(tmp)/'BurmaldaMic'
        stage(out)
        with zipfile.ZipFile(dest/'BurmaldaMic-Windows-x64.zip','w',zipfile.ZIP_DEFLATED) as z:
            for path in out.rglob('*'):
                if path.is_file():z.write(path,path.relative_to(tmp).as_posix())
        write_source(dest)

def write_source(dest):
    # Use the tested portable tree. Never package local settings or the build venv.
    with zipfile.ZipFile(dest/'BurmaldaMic-Windows-x64.zip') as portable, zipfile.ZipFile(
        dest/'BurmaldaMic-Source.zip','w',zipfile.ZIP_DEFLATED
    ) as z:
        for name in portable.namelist():
            z.writestr(name,portable.read(name))
        for f in TOOLS:
            z.write(ROOT/f,'BurmaldaMic/'+f)
        z.write(CODE/'check_cable.py','BurmaldaMic/app/check_cable.py')
    print('Ready:',dest)

if __name__=='__main__':build()
