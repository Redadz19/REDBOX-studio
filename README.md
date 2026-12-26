# REDBOX studio

A Windows broadcast control studio with a custom English interface for the OBS Studio engine.

## Current prototype
- Dark broadcast-control interface with red accents.
- OBS WebSocket connection status and controls.
- Scene listing and program-scene switching.
- Start/stop streaming and local recording.
- Basic audio input/output level overview where exposed by OBS.
- Windows packaging workflow.

## Requirements
- Windows 10/11 x64
- Python 3.11+
- OBS Studio 30+ installed and running
- OBS WebSocket server enabled in OBS (Tools → WebSocket Server Settings)

## Run from source
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.main
```

In OBS, enable the WebSocket server (default port 4455), set a password, then enter the connection details in REDBOX studio.

## Architecture
This first milestone uses OBS WebSocket as the control bridge to the OBS/libobs engine. It does not bundle OBS binaries yet. A later installer milestone will package the compatible OBS runtime and required plugins after licensing and deployment validation.

## License
MIT for REDBOX studio application code. OBS Studio and third-party dependencies retain their own licenses.
