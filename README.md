# BurmaldaMic

[Русский](https://github.com/MoxHA4/BurmaldaMic/blob/main/README.ru.md) · [Download for Windows x64](https://github.com/MoxHA4/BurmaldaMic/releases/latest/download/BurmaldaMic-Windows-x64.zip)

![Windows x64](https://img.shields.io/badge/Windows-x64-2563eb) [![Code: MIT](https://img.shields.io/badge/code-MIT-16836b)](LICENSE) [![Latest release](https://img.shields.io/github/v/release/MoxHA4/BurmaldaMic)](https://github.com/MoxHA4/BurmaldaMic/releases/latest)

BurmaldaMic filters microphone noise in real time for calls and streams. It runs Ceva's DPDFNet2 HR on your CPU at 48 kHz. The app processes audio locally and never sends it to a server. Background voices can still come through, especially when people speak over each other.

## Quick start

1. Extract the **entire ZIP** to a permanent folder you can write to. Run **`BurmaldaMic.exe`** from that folder as a regular user. **Code → Download ZIP** and `git clone` work the same way: Python, the libraries and the model are included. No GPU or `pip` required.
2. If prompted, install Microsoft Visual C++ Redistributable x64 and a virtual audio cable. For VB-CABLE, approve the Windows prompt, click **Install Driver** and restart Windows if requested. Only these separate downloads need internet access.
3. In BurmaldaMic, select your physical microphone under **Микрофон** and **CABLE Input** under **Выход очищенного звука**. Press **Запуск** (Start).
4. In Discord, set **CABLE Output** as your input device, keep your headphones as the output and turn off Krisp. If you have several cables, use both ends of the same one.

```mermaid
flowchart LR
    A[Microphone] --> B[BurmaldaMic · DPDFNet2 HR]
    B --> C[CABLE Input]
    C --> D[CABLE Output]
    D --> E[Discord or OBS]
```

The cable names refer to the cable itself: BurmaldaMic writes to its **Input**, and Discord reads from its **Output**. Any app listening to that output can hear the filtered signal.

## Hear the difference

You can compare the audio without a virtual cable. Stop live processing, select your headphones under **Наушники для проверки**, then click **Записать 5 секунд** and speak. Play **До** (before) and **После** (after) to hear the same clip both ways. The clip stays in memory. Don't route a live microphone to speakers: it can cause feedback.

## Everyday use

- BurmaldaMic remembers your microphone and output. Stop processing and click **Обновить устройства** after connecting a device. The display shows processing time per block and the number of blocks dropped before playback.
- Minimize the dark window to the system tray. Click the icon to restore it or right-click for the menu. Closing the window exits the app. A second instance won't start.
- Enable **Автозапуск с Windows** to start filtering in the tray at sign-in. If the saved devices aren't available, the app waits up to 30 seconds before showing the window. Disable autostart before moving or deleting the folder.

## Troubleshooting

- **No cable:** run `InstallCable.cmd` to check again. You only need one cable. The separate installers are available from [VB-Audio](https://vb-audio.com/Cable/) and [Microsoft](https://aka.ms/vc14/vc_redist.x64.exe).
- **No microphone signal:** allow desktop apps to use your microphone in Windows privacy settings. Check the device pair in both apps.
- **Startup or processing error:** run `Diagnose.cmd` from the extracted folder. It checks the interface, feeds synthetic audio to the model and reports whether a cable is present.

## Processing time

The app processes mono audio in blocks of 960 samples (20 ms at 48 kHz). In preliminary measurements by the author on an Intel Core i5-12450H, model processing averaged **5.47 ms** per block. The 95th percentile was **6.80 ms**. Each block spans about **3.7×** the mean processing time. These figures do not measure end-to-end delay or CPU utilization.

## Source and build

`launcher.c` starts the bundled CPython 3.12 x64 interpreter in `runtime/`. The Python source in `app/` uses Tkinter, WinAPI, WinMM, NumPy, ONNX Runtime and `dpdfnet`. The model is `app/models/dpdfnet2_48khz_hr.onnx`. Restart the app to pick up Python edits.

To rebuild on Windows x64, install CPython 3.12 x64 with Tcl/Tk, the `py` launcher and MinGW-w64. Put `gcc` and `windres` on `PATH`. In PowerShell, from the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build.py
```

`build.py` checks the model's SHA-256, builds the launcher and runs UI and synthetic stream checks. It writes `BurmaldaMic-Windows-x64.zip` and `BurmaldaMic-Source.zip` to `dist/`. The source archive also includes the build tools and scripts.

## Credits and licenses

- **Gleb Uspensky** wrote BurmaldaMic. The application code is under the [MIT License](LICENSE).
- BurmaldaMic uses Ceva's unmodified **DPDFNet2 HR 48 kHz** model. The app author did not train or fine-tune it. [DPDFNet](https://github.com/ceva-ip/DPDFNet) · [Model weights](https://huggingface.co/Ceva-IP/DPDFNet) · [Research paper](https://arxiv.org/abs/2512.16420)
- The model and `dpdfnet` package use [Apache 2.0](runtime/packages/dpdfnet-0.6.0.dist-info/licenses/LICENSE). See [third-party notices](THIRD_PARTY.md) for the other components.
- [fast-dpdfnet](https://github.com/suyash-singh101/fast-dpdfnet) inspired the project. BurmaldaMic is an independent application and does not depend on it.
