# SONO Visualizer — Beta 0.1

Independent Python desktop audio visualization prototype. No paid API or server required.

## Run locally (Windows / macOS)
Install Python 3.11, then in this folder:

```sh
python -m venv .venv
```
macOS: `source .venv/bin/activate`
Windows PowerShell: `.venv\Scripts\Activate.ps1`

```sh
python -m pip install -r requirements.txt
python main.py
```

## Build downloadable apps with GitHub
Create a repository, upload the contents of this folder including the hidden `.github` directory (Git is recommended), enable Actions, and run **Build desktop beta** using Run workflow. Download the resulting ZIP artifacts from the workflow run. To publish downloadable release assets, push a tag:

```sh
git init
git add .
git commit -m "SONO beta 0.1"
git branch -M main
git remote add origin https://github.com/YOUR_NAME/YOUR_REPO.git
git push -u origin main
git tag v0.1.0-beta
git push origin v0.1.0-beta
```

The workflow targets Windows x64, macOS Apple Silicon and macOS Intel. Windows: extract the whole folder and open SONO.exe. macOS: extract SONO.app. Unsigned builds may be blocked by OS security settings; only approve software you have built and trust. Native build and dependency compatibility have not yet been verified. GitHub runner availability and quotas can change.

## Features and limitations
- Six themes, custom palette, 15 visualization modules, four layout choices, presets saved as JSON.
- FFmpeg audio decode, spectral analysis, approximate BPM and notes. Optional Basic Pitch transcription, MIDI import, Praat F0/F1/F2 analysis.
- Playback and seeking through Qt Multimedia; MP4 export with original audio and selected time interval, 24/30/60 FPS, three aspect ratios, short edge 720/1080/1440/2160.
- CPU Pillow renderer, not ModernGL: preview targets 20 updates/s, actual performance varies; 60 FPS export is offline, not necessarily realtime. Dashboard is a simple two-column layout. Some modules share rendering primitives (Waterfall/Spectrogram, Waveform/Oscilloscope, particle modes); Harmonics is a low-frequency spectrum display, not a validated harmonic tracker. Spectral peak notes and initial F0 are rough estimates, not ground truth. Praat analysis must be explicitly triggered for formants. Beat phase assumes constant tempo and zero offset, not a beat-aligned tracker. MIDI must already align to audio. No validated LUFS, stereo width, key estimation, stem separation, or intensity track yet. Native GUI, advanced analysis dependencies and full native packages not tested in this environment.
- Audio files are processed locally. Long files may use substantial memory. No export cancellation yet.

## Validation
Python syntax and all 6 x 15 single-module render combinations tested using a synthetic two-tone WAV in Linux. See included smoke_test.py for reproducible checks. Native packages are not included in this source ZIP.
