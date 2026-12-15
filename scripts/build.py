"""Cut branding-free shots and write timeline.json for the Remotion demo."""
import json, subprocess, sys
from pathlib import Path
root = Path(sys.argv[1])              # test-download-16-dec
pub = root / 'demo' / 'template' / 'public'
clips = pub / 'clips'; clips.mkdir(parents=True, exist_ok=True)
B, D, C = '01-bayamon', '03-dorado', '10-carolina-agresion'
FULL = 'crop=iw*0.645:ih*0.645:iw*0.1775:ih*0.135,scale=1920:1080:flags=lanczos,unsharp=5:5:0.6'
PANEL = 'crop=iw*0.58:ih*0.58:iw*0.375:ih*0.145,scale=1920:1080:flags=lanczos,unsharp=5:5:0.8'
PHONE = ('crop=iw*0.29:ih*0.64:iw*0.355:ih*0.12,split[a][b];'
         '[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=30:2,eq=brightness=-0.25[bg];'
         '[b]scale=-2:1080:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:0')

def c(src, start, dur, f=FULL): return ('clip', src, start, dur, f)
def card(kind, dur): return ('card', kind, dur)

sections = [
 ('0-intro', None, [card('intro', 9.5), c(B,128.0,4.2), c(D,27.3,4.6), c(C,29.4,2.3,PHONE), c(B,46.6,3.3), c(C,60.3,3.0), c(B,210.3,6)]),
 ('1-bayamon', 'bayamon', [c(B,261.5,5), c(B,204.9,4.5), c(B,60.6,5), c(B,207.0,4.5), c(B,267.2,5), card('bayamon', 17),
   c(B,91.3,3.6), c(B,189.2,5), c(B,248.0,3.5), c(B,66.2,5.3), c(B,115.3,4.0), c(B,131.0,4.2), c(B,195.3,6)]),
 ('2-dorado', 'dorado', [c(D,27.2,5), c(D,18.3,2.3), c(D,165.5,4.8,PANEL), c(D,33.1,2.4), c(D,99.4,4.3,PANEL), c(D,20.9,5), card('dorado', 16),
   c(D,255.4,4.3,PANEL), c(D,93.4,4.3,PANEL), c(D,333.2,5), c(D,30.0,4)]),
 ('3-carolina', 'carolina', [c(C,29.4,2.3,PHONE), c(C,150.3,3.6,PHONE), c(C,60.3,3.1), c(C,46.4,5.4), c(C,124.8,1.2,PHONE), c(C,108.4,5.4), c(C,92.3,3),
   card('carolina', 15), c(C,36.3,1.6,PHONE), c(C,140.4,5.4), c(C,98.4,4.8), c(C,96.3,1.4), c(C,114.1,5.6)]),
 ('4-outro', None, [c(B,225.2,2.3), card('outro', 30)]),
]

def probe(p):
    return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(p)]))

FPS = 30
out, n = [], 0
for name, story, items in sections:
    audio = root / 'demo' / 'audio' / f'{name}.mp3'
    (pub / f'{name}.mp3').write_bytes(audio.read_bytes())
    total = round((probe(audio) + 0.6) * FPS)
    used, shots = 0, []
    for i, it in enumerate(items):
        if used >= total: break
        last = i == len(items) - 1
        d = round((it[3] if it[0] == 'clip' else it[2]) * FPS)
        d = total - used if last else min(d, total - used)
        if 0 < total - used - d < 30: d = total - used
        if it[0] == 'clip':
            _, src, start, maxdur, f = it
            if d / FPS > maxdur + 1.6: sys.exit(f'{name}: shot {i} needs {d/FPS:.1f}s, safe range is {maxdur}s')
            fn = f'{n:02d}.mp4'; n += 1
            take = min(d / FPS, maxdur)
            slow = (d / FPS) / take          # gentle slow-motion instead of running past the safe range
            vf = f'{f},setpts={slow:.4f}*PTS,fps={FPS},format=yuv420p'
            subprocess.check_call(['ffmpeg','-v','error','-y','-ss',str(start),'-t',f'{take:.3f}','-i',str(root/src/'video.mp4'),
                '-an','-filter_complex',vf,'-c:v','libx264','-preset','veryfast','-crf','19',str(clips/fn)])
            shots.append({'type':'clip','file':f'clips/{fn}','frames':d})
        else:
            shots.append({'type':'card','kind':it[1],'frames':d})
        used += d
    if used != total: sys.exit(f'{name}: covered {used} of {total} frames')
    out.append({'name':name,'story':story,'frames':total,'shots':shots})
    print(name, f'{total/FPS:.1f}s', len(shots), 'shots')
(root/'demo'/'template'/'src'/'timeline.json').write_text(json.dumps(out, indent=1), 'utf-8')
print('total', sum(s['frames'] for s in out)/FPS)
