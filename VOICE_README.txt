DriveGuard AI | Neural Turkish Voice Update
Requires working Voice Fix V2 installed. Copy the contents of this ZIP into the project root; replace static/app.js and static/index.html. Keep static/audio/*.wav.
With .venv active:
  python -m pip install edge-tts
  python generate_voice.py
Optional male voice:
  python generate_voice.py --voice male
Internet is required only to generate the six MP3s. Runtime uses the local MP3 files, falling back to the old WAV clips. Refresh the browser with Ctrl+F5 and press Ses testi. If generation fails, old WAVs remain usable. Review voice service terms before publishing generated audio.
