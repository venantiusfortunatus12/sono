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

## Beta 0.2

Replace main.py, engine.py, requirements.txt, smoke_test.py and .github/workflows/build.yml; add multimedia.py. Existing 0.1.1 quality settings remain. ORBIT multimedia preset selects Editorial layout (six panels). Open media accepts video, GIF and images, loops footage, uses the selected audio as the export soundtrack. Offset shifts media timing. Effects are audio-reactive; Datamosh Style is a simulated block distortion, not codec-level datamoshing. Strobe is a mild onset brightness boost. Preset JSON stores local media paths, not embedded files.

Apple Music local track: on macOS select one purchased/imported DRM-free track in Music, then click Import Apple Music local track. Automation permission may be needed. On failure or Windows, select the local file manually. Subscription DRM downloads and streaming URLs are not supported. Record authorized audio input uses sounddevice and an existing microphone or authorized virtual audio device; recording must finish before analysis. It is not live visualization or a DRM extractor. Recordings are temporary WAV files; use authorized content only. Native audio permissions and device availability vary. No virtual audio driver is bundled.

Build targets are macOS Apple Silicon and Windows x64; the previously failing Intel target is omitted. Native builds, audio recording, Apple Music automation and GUI require testing on the target OS. Rendering remains CPU-based. Editorial layout falls back to stacked panels when other than six modules are selected. Panel drag/resize is not implemented.
