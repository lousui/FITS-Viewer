# FITS-Viewer

A lightweight desktop viewer for frame-by-frame inspection of 5D FITS recordings, built with **Astropy**, **PySide6**, and **PyQtGraph**, managed by **uv**. 

**Status:** Initial lab release. Tested on Windows 11; Linux/WSL and macOS builds are not yet verified.

## Supported data

The viewer expects a FITS image HDU with NumPy shape:

```python
(2, N, H, W, 2)
```

- `N`: number of frames
- `H`, `W`: image height and width
- Axis 0 is currently fixed at index `0`.
- The final axis selects forward (`0`) or backward (`1`) acquisition.
- If present, the FITS header keywords `Non_flyback_start` and `Non_flyback_end` specify the vertical cropping interval (Python-style, end exclusive).

That says, this only works for `EXTRACTED.fits` after `nori-process`.

The application searches image HDUs for the expected shape. Other FITS layouts are not currently supported.

## Features

- Open `.fits`, `.fit`, and `.fts` recordings using the **Open FITS** button or a command-line filename.
- Navigate frame by frame with the slider, frame-number spin box, or **Left/Right arrow keys**.
- **Space** toggles playback; default playback target is **30 FPS** (actual speed depends on disk and rendering performance).
- Select forward (`0`) or backward (`1`) data from the final axis.
- Toggle flyback cropping and automatic contrast.
- Adjust display levels with PyQtGraph's histogram controls.
- Save the selected frame as **TIFF** (pixel values where supported by Pillow) or **BMP** (8-bit contrast-scaled image).
- Use memory-mapped FITS access where the FITS format permits it; no bulk frame export is needed.



| Shortcut | Action |
|---|---|
| Left arrow | Previous frame |
| Right arrow | Next frame |
| Space | Play / pause |

## Windows 11: use the packaged application

If a Windows build has been provided, extract the **entire** `FITSViewer` distribution folder. Keep `FITSViewer.exe` and its `_internal` folder together.

1. Double-click `FITSViewer.exe` to start the viewer.
2. Click **Open FITS** and choose a recording.
3. Use **Left/Right**, the slider, or **Play / Pause** to inspect frames.
4. Click **Save Current Frame** to export the selected image.

### Open a FITS file directly from Windows Explorer

1. Place the extracted `FITSViewer` folder in a **permanent location**; avoid using a build directory that will be deleted or overwritten.
2. Right-click a `.fits` file → **Open with** → **Choose another app** (possibly under **Show more options**).
3. Choose **Look for another app on this PC** / **Choose an app on your PC**, and select `FITSViewer.exe`.
4. Choose **Just once** to test, or **Always** to make it the default for `.fits` files.

After association, double-clicking a `.fits` file should launch FITSViewer with that file. Repeat the association for `.fit` or `.fts` if needed. No registry editing is required for the initial setup.

## Run from a terminal (source code)

### Prerequisites

- Python compatible with the project's `pyproject.toml` 
- [`uv`](https://docs.astral.sh/uv/)

Clone the repository and enter its directory:

```bash
git clone https://github.com/lousui/FITS-Viewer.git
cd FITS-Viewer
```

Build environment:

```bash
uv sync
uv run python fits_viewer.py
uv run python fits_viewer.py "path/to/recording.fits"
```


## Dependencies

- NumPy
- Astropy
- PySide6
- PyQtGraph
- Pillow
- PyInstaller (for building distributable applications)
