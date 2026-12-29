"""BurmaldaMic startup for the current Windows user."""
import ctypes as c
from pathlib import Path
import winreg

ROOT = Path(__file__).resolve().parent
RUN = r'Software\Microsoft\Windows\CurrentVersion\Run'
COMMAND = f'"{ROOT / ".venv/Scripts/pythonw.exe"}" "{ROOT / "BurmaldaMic.py"}" --autostart'

launcher = ROOT.parent/'BurmaldaMic.exe'
if launcher.is_file() and (ROOT.parent/'runtime/pythonw.exe').is_file():
    COMMAND = f'"{launcher}" --autostart'

def is_registered():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN,0,winreg.KEY_QUERY_VALUE) as key:
            return winreg.QueryValueEx(key,'BurmaldaMic')[0]==COMMAND
    except FileNotFoundError:
        return False

def register(enable):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN, 0,
                        winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
        try:
            value = winreg.QueryValueEx(key,'BurmaldaMic')[0]
        except FileNotFoundError:
            value = None
        if value not in (None, COMMAND):
            raise RuntimeError('Another BurmaldaMic startup entry exists')
        if enable:
            winreg.SetValueEx(key,'BurmaldaMic',0,winreg.REG_SZ,COMMAND)
            if winreg.QueryValueEx(key,'BurmaldaMic')[0] != COMMAND:
                raise RuntimeError('Startup verification failed')
        elif value:
            winreg.DeleteValue(key,'BurmaldaMic')

kernel = c.WinDLL('kernel32',use_last_error=True)
kernel.CreateEventW.argtypes = c.c_void_p,c.c_int,c.c_int,c.c_wchar_p
kernel.CreateEventW.restype = c.c_void_p
kernel.SetEvent.argtypes = (c.c_void_p,)
kernel.WaitForSingleObject.argtypes = c.c_void_p,c.c_uint

def single_instance(automatic):
    # A second manual launch asks the first instance to show its window.
    event = kernel.CreateEventW(None,False,False,r'Local\BurmaldaMic.ShowWindow.238944af')
    if not event:
        raise c.WinError(c.get_last_error())
    if c.get_last_error()==183:
        if not automatic:
            kernel.SetEvent(event)
        raise SystemExit(0)
    return lambda: kernel.WaitForSingleObject(event,0)==0

if __name__=='__main__':
    import sys
    if sys.argv[1:] not in (['enable'],['disable']):
        raise SystemExit('Choose enable or disable')
    register(sys.argv[1]=='enable')
    print('BurmaldaMic startup:',sys.argv[1])
