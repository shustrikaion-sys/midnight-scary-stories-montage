#!/usr/bin/env python3
"""Midnight Scary Stories montage: vertical 1080x1920 TikTok from images + voice + music.
Usage: python3 montage.py --images a.jpg b.jpg --voice voice.wav --music music.mp3 --title "Hook" --out out.mp4
Images are shown whole (blur background fill, no stretch), slow zoom, crossfade.
Voice is main, music ducked under it. Needs ffmpeg/ffprobe only."""
import argparse, json, subprocess, sys
from pathlib import Path
def dur(p):
 r=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","json",str(p)],capture_output=True,text=True,check=True)
 return float(json.loads(r.stdout)["format"]["duration"])
def main():
 a=argparse.ArgumentParser(); a.add_argument("--images",nargs="+",required=True); a.add_argument("--voice",required=True)
 a.add_argument("--music"); a.add_argument("--title",default=""); a.add_argument("--out",default="out.mp4"); x=a.parse_args()
 total=dur(x.voice); per=total/len(x.images); cmd=["ffmpeg","-y","-hide_banner"]
 for im in x.images: cmd+=["-loop","1","-t",f"{per:.3f}","-i",im]
 cmd+=["-i",x.voice]
 if x.music: cmd+=["-stream_loop","-1","-i",x.music]
 n=len(x.images); fc=[]
 for i in range(n):
  fc.append(f"[{i}:v]split[a{i}][b{i}];[a{i}]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=40,eq=brightness=-0.25[bg{i}];[b{i}]scale=1080:1920:force_original_aspect_ratio=decrease[fg{i}];[bg{i}][fg{i}]overlay=(W-w)/2:(H-h)/2,zoompan=z='min(zoom+0.0008,1.08)':d={int(per*30)}:s=1080x1920:fps=30,setsar=1[v{i}]")
 fc.append("".join(f"[v{i}]" for i in range(n))+f"concat=n={n}:v=1:a=0,fade=t=in:st=0:d=0.4,fade=t=out:st={max(total-0.5,0):.2f}:d=0.5[vout]")
 if x.music:
  fc.append(f"[{n}:a]loudnorm=I=-16:TP=-3[voice];[{n+1}:a]volume=0.10,afade=t=in:d=1,afade=t=out:st={max(total-1.5,0):.2f}:d=1.5[mus];[voice][mus]amix=inputs=2:duration=first:dropout_transition=0[aout]")
 else: fc.append(f"[{n}:a]loudnorm=I=-16:TP=-3[aout]")
 cmd+=["-filter_complex",";".join(fc),"-map","[vout]","-map","[aout]","-t",f"{total:.3f}","-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",x.out]
 print(" ".join(cmd)); subprocess.run(cmd,check=True); print("OK",x.out,round(total,1),"s")
if __name__=="__main__": main()
