"""Rebuild only the selected reactions from the two credited source videos."""
import argparse
from pathlib import Path
import subprocess
import tempfile

from PIL import Image
import numpy as np

import json

CLIPS = json.loads((Path(__file__).resolve().parents[1]/"media/reactions.json").read_text("utf-8"))


def run(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def cut_motion(video, output, name, start, length, looping=False):
    with tempfile.TemporaryDirectory() as tmp:
        run("-ss", start, "-i", video, "-t", length, "-vf",
            "fps=15,crop=560:480:146:0,scale=280:240", Path(tmp)/"%04d.png")
        frames = []
        for file in sorted(Path(tmp).glob("*.png")):
            rgb = np.array(Image.open(file).convert("RGB"), dtype=float)
            r,g,b = rgb.transpose(2,0,1)
            spill = b-np.maximum(r,g)
            alpha = np.clip((100-spill)/60,0,1)
            rgb[:,:,2] = np.minimum(b,np.maximum(r,g)+12)
            frames.append(Image.fromarray(np.dstack([rgb,255*alpha]).astype("uint8")))
        # One common crop across all frames preserves the animation's position.
        boxes = [im.getchannel("A").getbbox() for im in frames]
        crop = (min(x[0] for x in boxes), min(x[1] for x in boxes),
                max(x[2] for x in boxes), max(x[3] for x in boxes))
        frames = [im.crop(crop) for im in frames]
        if name == "welcome":
            frames[6].save(output/"idle.png")
        gif = []
        for im in frames:
            palette = im.convert("RGB").quantize(colors=255)
            palette.paste(255, mask=im.getchannel("A").point(lambda v: 255 if v < 112 else 0))
            palette.info["transparency"] = 255
            gif.append(palette)
        gif[0].save(output/(name+".gif"), save_all=True, append_images=gif[1:],
                    transparency=255, disposal=2, duration=[70,60,70]*(len(gif)//3)+[70,60][:len(gif)%3],
                    optimize=False, **({"loop":0} if looping else {}))


def render(video, audio, output):
    output.mkdir(parents=True, exist_ok=True)
    cut_motion(video, output, "chibi-walk", 345.0, 1.0, looping=True)
    cut_motion(video, output, "chibi-hop", 380.0, 1.0, looping=True)
    for clip in CLIPS:
        name = clip["id"]
        voice,duration = clip["voice"]
        cut_motion(video,output,name,*clip["motion"])
        run("-ss", voice, "-i", audio, "-t", duration, "-vn", "-ac", 1, "-ar", 24000,
            "-af", f"afade=t=in:d=0.012,afade=t=out:st={duration-.045}:d=0.045",
            "-c:a", "pcm_s16le", output/(name+".wav"))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("video","audio","output"):
        p.add_argument(name,type=Path)
    args = p.parse_args()
    render(args.video,args.audio,args.output)
