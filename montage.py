#!/usr/bin/env python3
"""Midnight Scary Stories montage v2: cinematic horror effects, not plain slides.

Vertical TikTok from images + voice + music. Effects, all ffmpeg:
- image changes every ~7.5s (images cycle), each segment a different camera move:
  slow push-in, pull-out, pan left/right, diagonal drift, fast scare push
- dark blue/teal grade, desaturation, vignette, animated film grain
- drifting fog layer over the picture, subtle light flicker
- chromatic-aberration glitch + white flash cuts every ~30s
- animated hook title for the first seconds, channel tag at the bottom
- voice loud, music ducked under it with sidechain compression

Usage: python3 montage.py --images a.jpg b.jpg --voice voice.wav \
  --music music.mp3 --title "Hook line" --out out.mp4 [--preview-seconds 30]
Needs ffmpeg/ffprobe only (works on GitHub Actions ubuntu-latest).
"""
import argparse, json, subprocess, tempfile, textwrap
from pathlib import Path

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "json", str(p)], capture_output=True, text=True, check=True)
    return float(json.loads(r.stdout)["format"]["duration"])

def segment_filter(i, per, w, h, fps):
    """One image -> one moving, graded segment [v{i}]."""
    move = i % 6
    big_w, big_h = int(w * 1.28)//2*2, int(h * 1.28)//2*2
    p = f"min(t/{per:.3f},1)"          # segment progress 0..1
    ease = f"({p}*{p}*(3-2*{p}))"      # smoothstep
    if move == 0:    # slow push-in
        scale = f"scale=w='{big_w}+{int(w*0.22)}*{ease}':h='{big_h}+{int(h*0.22)}*{ease}':eval=frame"
        crop = f"crop={w}:{h}"
    elif move == 1:  # pull-out reveal
        scale = f"scale=w='{big_w+int(w*0.22)}-{int(w*0.22)}*{ease}':h='{big_h+int(h*0.22)}-{int(h*0.22)}*{ease}':eval=frame"
        crop = f"crop={w}:{h}"
    elif move == 2:  # pan right
        scale = f"scale={big_w}:{big_h}"
        crop = f"crop={w}:{h}:x='(in_w-out_w)*{ease}':y='(in_h-out_h)/2'"
    elif move == 3:  # pan left
        scale = f"scale={big_w}:{big_h}"
        crop = f"crop={w}:{h}:x='(in_w-out_w)*(1-{ease})':y='(in_h-out_h)/2'"
    elif move == 4:  # diagonal drift down
        scale = f"scale={big_w}:{big_h}"
        crop = f"crop={w}:{h}:x='(in_w-out_w)*{ease}':y='(in_h-out_h)*{ease}'"
    else:            # scare push: still, then fast zoom at the end
        scale = f"scale=w='{big_w}+{int(w*0.34)}*pow(max({p}-0.55,0)/0.45,2)':h='{big_h}+{int(h*0.34)}*pow(max({p}-0.55,0)/0.45,2)':eval=frame"
        crop = f"crop={w}:{h}"
    # grade varies a touch per segment so cuts feel alive
    bright = -0.06 - 0.03 * (i % 3)
    return (
        f"[{i}:v]scale={big_w}:{big_h}:force_original_aspect_ratio=increase,"
        f"crop={big_w}:{big_h},"
        f"{scale},{crop},fps={fps},"
        f"eq=brightness={bright:.2f}:contrast=1.14:saturation=0.72,"
        f"colorbalance=rs=-0.08:gs=-0.02:bs=0.14:rh=0.05:bh=-0.06,"
        f"vignette=PI/3.6,setsar=1,format=yuv420p[v{i}]"
    )

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--images", nargs="+", required=True)
    a.add_argument("--voice", required=True)
    a.add_argument("--music")
    a.add_argument("--title", default="")
    a.add_argument("--out", default="out.mp4")
    a.add_argument("--width", type=int, default=720)
    a.add_argument("--height", type=int, default=1280)
    a.add_argument("--fps", type=int, default=24)
    a.add_argument("--segment", type=float, default=7.5, help="seconds per shot")
    a.add_argument("--preview-seconds", type=float, default=0)
    x = a.parse_args()
    w, h, fps = x.width, x.height, x.fps
    total = dur(x.voice)
    if x.preview_seconds:
        total = min(total, x.preview_seconds)
    nseg = max(1, round(total / x.segment))
    per = total / nseg
    print(f"total={total:.1f}s segments={nseg} per={per:.2f}s {w}x{h}@{fps}")

    cmd = ["ffmpeg", "-y", "-hide_banner"]
    for s in range(nseg):
        cmd += ["-loop", "1", "-t", f"{per:.3f}", "-i", x.images[s % len(x.images)]]
    cmd += ["-i", x.voice]
    voice_idx = nseg
    music_idx = None
    if x.music:
        cmd += ["-stream_loop", "-1", "-i", x.music]
        music_idx = nseg + 1
    # fog source: blurred animated noise, wider than frame so it can drift
    fog_idx = nseg + 1 + (1 if x.music else 0)
    cmd += ["-f", "lavfi", "-t", f"{total:.3f}",
            "-i", f"nullsrc=s={w*2}x{h}:r={fps}"]

    fc = [segment_filter(s, per, w, h, fps) for s in range(nseg)]
    fc.append("".join(f"[v{s}]" for s in range(nseg)) +
              f"concat=n={nseg}:v=1:a=0[base]")
    # fog: grey noise -> heavy blur -> soft alpha, drifting sideways
    fc.append(f"[{fog_idx}:v]noise=alls=90:allf=t,gblur=sigma=45,"
              f"eq=brightness=0.25:contrast=0.55,format=rgba,"
              f"colorchannelmixer=aa=0.16[fogwide]")
    fc.append(f"[fogwide]crop={w}:{h}:x='{w//2}+{w//2}*sin(2*PI*t/47)':y=0[fog]")
    fc.append("[base][fog]overlay=0:0[withfog]")
    # grain + flicker + glitch flashes on cuts every ~4 segments
    glitch_times = [round(per * s, 2) for s in range(4, nseg, 4)]
    enable = "+".join(f"between(t,{t},{t+0.12})" for t in glitch_times) or "0"
    chain = (f"[withfog]noise=alls=7:allf=t+u,"
             f"eq=brightness='0.018*sin(2*PI*t*0.9)+0.012*sin(2*PI*t*7.3)':eval=frame,"
             f"rgbashift=rh=4:bh=-4:enable='{enable}',"
             f"eq=brightness=0.35:enable='{enable}'")
    # hook title, first 5 seconds, big serif with shadow, fades out
    font = next((f for f in FONT_CANDIDATES if Path(f).exists()), None)
    tmp_files = []
    if x.title and font:
        wrapped = "\n".join(textwrap.wrap(x.title, 18))
        tf = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False)
        tf.write(wrapped); tf.close(); tmp_files.append(tf.name)
        chain += (f",drawtext=fontfile={font}:textfile={tf.name}:fontsize={w//11}:"
                  f"fontcolor=white:borderw=3:bordercolor=black@0.85:"
                  f"shadowcolor=black@0.9:shadowx=3:shadowy=3:line_spacing=10:"
                  f"x=(w-text_w)/2:y=h*0.16:"
                  f"alpha='if(lt(t,0.5),t/0.5,if(gt(t,4.2),max(0,1-(t-4.2)/0.8),1))'")
        tag = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False)
        tag.write("MIDNIGHT  SCARY  STORIES"); tag.close(); tmp_files.append(tag.name)
        chain += (f",drawtext=fontfile={font}:textfile={tag.name}:fontsize={w//30}:"
                  f"fontcolor=white@0.75:borderw=2:bordercolor=black@0.8:"
                  f"x=(w-text_w)/2:y=h*0.93:enable='gt(t,5)'")
    chain += (f",fade=t=in:st=0:d=0.6,"
              f"fade=t=out:st={max(total-0.8,0):.2f}:d=0.8[vout]")
    fc.append(chain)

    if x.music:
        fc.append(f"[{voice_idx}:a]loudnorm=I=-16:TP=-3,asplit=2[voice][vkey]")
        # Music tracks vary wildly (Ossuary mean -23.7 dB): loudnorm it to a
        # fixed level first, otherwise volume=0.16 buried it ~20 dB under the
        # voice and it was inaudible on a phone. I=-26 keeps it clearly
        # audible under loudnorm voice (I=-16) without fighting it.
        fc.append(f"[{music_idx}:a]loudnorm=I=-26:TP=-6,afade=t=in:d=1.5,"
                  f"afade=t=out:st={max(total-2,0):.2f}:d=2[mus]")
        fc.append("[mus][vkey]sidechaincompress=threshold=0.08:ratio=3:attack=80:release=600[ducked]")
        fc.append("[voice][ducked]amix=inputs=2:duration=first:dropout_transition=0[aout]")
    else:
        fc.append(f"[{voice_idx}:a]loudnorm=I=-16:TP=-3[aout]")

    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
            "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart", x.out]
    subprocess.run(cmd, check=True)
    for f in tmp_files:
        Path(f).unlink(missing_ok=True)
    print("OK", x.out, round(total, 1), "s")

if __name__ == "__main__":
    main()
