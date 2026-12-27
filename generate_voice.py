"""Generate local Turkish alert MP3s once; internet required for generation only."""
import argparse
import asyncio
from pathlib import Path
import tempfile
import sys

ALERTS = {
    'Distracted': 'Dikkat! Lütfen yola odaklanın.',
    'Drinking': 'Dikkat! İçecek tüketimi algılandı.',
    'Drowsy': 'Dikkat! Yorgunluk algılandı. Güvenli bir yerde mola verin.',
    'Eating': 'Dikkat! Yemek yeme algılandı.',
    'PhoneUse': 'Dikkat! Lütfen telefonunuzu bırakın.',
    'Smoking': 'Uyarı! Sigara kullanımı algılandı.',
}
VOICES = {'female': 'tr-TR-EmelNeural', 'male': 'tr-TR-AhmetNeural'}

async def generate(speaker):
    import edge_tts
    root = Path(__file__).resolve().parent
    if not (root / 'static' / 'app.js').is_file():
        raise RuntimeError('Dosyayı DriveGuard-AI ana klasörüne yerleştirin.')
    out = root / 'static' / 'audio'
    out.mkdir(parents=True, exist_ok=True)
    # Keep old working files until all six clips are generated.
    with tempfile.TemporaryDirectory(dir=out) as folder:
        tmp = Path(folder)
        for kind, message in ALERTS.items():
            path = tmp / f'{kind}.mp3'
            for attempt in range(3):
                try:
                    await asyncio.wait_for(edge_tts.Communicate(
                        message, VOICES[speaker], rate='-5%', volume='+0%', pitch='-2Hz'
                    ).save(str(path)), timeout=45)
                    if path.stat().st_size < 1000:
                        raise RuntimeError('Ses dosyası boş veya çok küçük.')
                    break
                except Exception:
                    path.unlink(missing_ok=True)
                    if attempt == 2:
                        raise
                    await asyncio.sleep(2 ** attempt)
            print(f'[OK] {kind}.mp3', flush=True)
        for kind in ALERTS:
            (tmp / f'{kind}.mp3').replace(out / f'{kind}.mp3')
    print('6 ses dosyası hazır. Uygulamayı yenileyin (Ctrl+F5).')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--voice', choices=VOICES, default='female')
    args = parser.parse_args()
    try:
        asyncio.run(generate(args.voice))
    except ImportError:
        sys.exit('Önce çalıştırın: python -m pip install edge-tts')
    except Exception as exc:
        sys.exit(f'Ses üretilemedi: {exc}\nInternet bağlantısını kontrol edin. Eski WAV dosyaları korunuyor.')
