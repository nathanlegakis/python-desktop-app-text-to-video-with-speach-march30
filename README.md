# Python Desktop App

A simple desktop app starter built with the Python standard library's Tkinter UI toolkit.

## Run it

```powershell
cd C:\Users\natel\python-desktop-app
python -m desktop_app
```

Or install it in editable mode and use the script entry point:

```powershell
pip install -e .
desktop-app
```

## Project structure

- `src/desktop_app/main.py`: app entry point
- `src/desktop_app/ui.py`: window layout and behavior
- `src/desktop_app/video.py`: text-to-video export logic

## Current features

- Multiline text editor
- Live word and character count
- MP4 export that renders the typed text into a video

## Next steps

- Replace the starter widgets with your real workflow
- Add persistence if you want saved state
- Package it with PyInstaller once the app behavior stabilizes
