# Third-party components

- DPDFNet2 HR, unmodified model dpdfnet2_48khz_hr.onnx from [Ceva-IP/DPDFNet](https://huggingface.co/Ceva-IP/DPDFNet), Apache-2.0. SHA-256 7f0575a5cec0ba4ffd8f8bd657e06d007e4ccdd955d76faab922b9d3291dc14b. The [dpdfnet Python package](https://github.com/ceva-ip/DPDFNet) is also distributed under Apache-2.0. License text in runtime/packages/dpdfnet-0.6.0.dist-info/licenses/LICENSE.
- CPython 3.12 and its runtime files. See runtime/LICENSE.txt and the license.terms files under runtime/tcl for Tcl and Tk. The portable distribution includes a subset of the Python standard library.
- ONNX Runtime. See runtime/packages/onnxruntime/LICENSE and ThirdPartyNotices.txt.
- NumPy (including OpenBLAS), librosa, lazy_loader, filelock and packaging. Corresponding licenses are under runtime/packages/*dist-info/licenses. The portable build includes dependencies for streaming at the native sample rate only.
- VB-CABLE by VB-Audio and Microsoft Visual C++ Redistributable are separate optional installer downloads from their respective publishers. Neither installer is bundled. See [VB-Audio licensing](https://vb-audio.com/Services/licensing.htm) before professional deployment.
- The original BurmaldaMic code is licensed under the MIT License. See LICENSE. Third-party terms apply to their respective components only.
