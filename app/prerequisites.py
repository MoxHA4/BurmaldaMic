"""Optional, interactive Windows setup. Never elevate the audio application."""
import ctypes
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

from audioio import devices

VB_URL = 'https://download.vb-audio.com/Download_CABLE/VBCABLE_Driver_Pack46.zip'
VB_SHA256 = 'bc44e8974191a5a2427d6c979e2dab08dbb09925f3f435dfa2f0ba3e45b6eb90'
VC_URL = 'https://aka.ms/vc14/vc_redist.x64.exe'

def has_cable():
    names = [name.casefold() for name in devices('waveOut')]
    return any(any(token in name for token in ('cable','voicemeeter','virtual audio','sonar - stream'))
               for name in names)

def has_runtime():
    try:
        for lib in ('msvcp140.dll','msvcp140_1.dll'):
            ctypes.WinDLL(str(Path(os.environ['SystemRoot'])/'System32'/lib))
        return True
    except OSError:
        return False

def download(url,destination,checksum=None):
    digest=hashlib.sha256()
    with urllib.request.urlopen(url,timeout=60) as response, destination.open('xb') as f:
        if not response.url.lower().startswith('https://'):
            raise RuntimeError('Ожидалось защищённое соединение HTTPS.')
        while block:=response.read(262144):
            digest.update(block)
            f.write(block)
    if checksum and digest.hexdigest()!=checksum:
        raise RuntimeError('Контрольная сумма VB-CABLE изменилась. Установи драйвер с сайта VB-Audio.')

def signed_setup(exe,publisher):
    script = r"""
$ErrorActionPreference='Stop'
$exe=$env:BURMALDA_INSTALLER
$sig=Get-AuthenticodeSignature -LiteralPath $exe
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.GetNameInfo('SimpleName',$false) -ne $env:BURMALDA_SIGNER) {
    throw 'Unexpected installer signature'
}
$p=Start-Process -FilePath $exe -WorkingDirectory (Split-Path -LiteralPath $exe) -Verb RunAs -Wait -PassThru
exit $p.ExitCode
"""
    ps=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    proc=subprocess.run([str(ps),'-NoProfile','-NonInteractive','-Command',script],
        env=dict(os.environ,BURMALDA_INSTALLER=str(exe),BURMALDA_SIGNER=publisher),
        creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True)
    if proc.returncode not in (0,3010,1641):
        raise RuntimeError(f'Установка отменена или подпись не подтверждена (код {proc.returncode}).')

def install(kind):
    if kind=='cable' and has_cable():return
    if kind=='runtime' and has_runtime():return
    with tempfile.TemporaryDirectory(prefix='BurmaldaMic-') as tmp:
        folder=Path(tmp)
        if kind=='runtime':
            exe=folder/'vc_redist.x64.exe'
            download(VC_URL,exe)
            signed_setup(exe,'Microsoft Corporation')
        elif kind=='cable':
            archive=folder/'cable.zip'
            download(VB_URL,archive,VB_SHA256)
            with zipfile.ZipFile(archive) as z:
                z.extractall(folder)
            exe=next(folder.rglob('VBCABLE_Setup_x64.exe'))
            signed_setup(exe,'Vincent Burel')
        else:
            raise ValueError(kind)

def ask(kind):
    if kind=='cable':
        prompt=('Виртуальный кабель не найден.\n\nСкачать VB-CABLE с сайта VB-Audio и открыть установщик? '
                'Подтверди запрос Windows, нажми Install Driver и при необходимости перезагрузи компьютер.'
                '\n\nБез кабеля можно проверить запись голоса.')
    else:
        prompt=('Для обработки звука нужен Microsoft Visual C++ x64. Скачать официальный установщик и запустить его?')
    if ctypes.windll.user32.MessageBoxW(None,prompt,'BurmaldaMic',0x24)!=6:
        return False
    try:
        install(kind)
        if kind=='cable' and not has_cable():
            ctypes.windll.user32.MessageBoxW(None,'Кабель ещё не появился. После установки перезагрузи Windows.','BurmaldaMic',64)
        return True
    except Exception as e:
        url='https://vb-audio.com/Cable/' if kind=='cable' else VC_URL
        ctypes.windll.user32.MessageBoxW(None,f'{e}\n\nРучная установка:\n{url}','BurmaldaMic',16)
        return False

if __name__=='__main__':
    if has_cable():
        print('Virtual cable already available. No changes.')
    elif '--check' in sys.argv:
        print('Virtual cable not found.')
    else:
        ask('cable')
