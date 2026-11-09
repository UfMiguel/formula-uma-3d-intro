"""Encode the alpha intro element and a preview over a placeholder shot."""
import argparse
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
WIDTH, HEIGHT, FPS = 1920, 1080, 60
FRAME_COUNT = 150
TEST_FRAMES = (1, 50, 104, 111, 121, 125, 135, 150)
DEFAULT_FFMPEG = ROOT.parent / "tools/ffmpeg/ffmpeg-9.0.2-essentials_build/bin/ffmpeg.exe"

def demonstration_plate(path, after):
    base = (10, 17, 20) if after else (14, 17, 24)
    accent = (80, 212, 179) if after else (124, 165, 247)
    image = Image.new("RGB", (WIDTH, HEIGHT), base)
    draw = ImageDraw.Draw(image)
    for x in range(-1200, 2000, 62):
        draw.line((x, HEIGHT, x+1120, 0), fill=tuple(v+7 for v in base), width=1)
    draw.polygon([(1350,0),(1920,0),(1920,1080),(1080,1080)], fill=tuple(v+4 for v in base))
    font_dir = Path("C:/Windows/Fonts")
    def font(size, bold=False):
        path = font_dir / ("segoeuib.ttf" if bold else "segoeui.ttf")
        return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default(size)
    draw.rectangle((104, 92, 154, 100), fill=accent)
    draw.text((174,75), "FORMULA UMA   /   BROADCAST DEMO", font=font(26, True), fill=accent)
    draw.line((104, 147, 1816, 147), fill=tuple(v+31 for v in base), width=2)
    draw.text((100,392), "STARTING GRID" if after else "PRE-RACE", font=font(114, True), fill=(235,239,245))
    draw.text((108,553), "INCOMING SCENE" if after else "OUTGOING SCENE", font=font(36), fill=accent)
    draw.line((105, 925, 1816, 925), fill=tuple(v+31 for v in base), width=2)
    draw.text((108,955), "FORMULA UMA   /   INTRO STUDY", font=font(22, True), fill=(178,188,203))
    draw.text((1813,942), "02" if after else "01", font=font(38, True), fill=accent, anchor="ra")
    image.save(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ffmpeg", type=Path, default=DEFAULT_FFMPEG)
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    ffmpeg = str(args.ffmpeg.resolve())
    ffprobe = str(args.ffmpeg.resolve().with_name("ffprobe.exe"))
    qc = ROOT / "qc"
    qc.mkdir(exist_ok=True)
    pngs = ROOT / "frames"
    if not all((pngs / f"{i:04}.png").is_file() for i in range(1, FRAME_COUNT + 1)):
        raise SystemExit("Render all 150 RGBA frames in Blender before encoding.")
    sequence = ["-framerate", str(FPS), "-start_number", "1", "-i", str(pngs / "%04d.png")]
    command = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    color = ["-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709"]
    movie = out / "formula_uma_logo_dive_v12_alpha.mov"
    preview = out / "formula_uma_logo_dive_v12_preview.mp4"
    subprocess.run(command + sequence + [
        "-frames:v",str(FRAME_COUNT),"-an","-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuva444p10le",
        "-c:v","prores_ks","-profile:v","4","-alpha_bits","16","-pix_fmt","yuva444p10le",
        "-movflags","+faststart",
    ] + color + [str(movie)],check=True)
    next_shot = qc / "placeholder.png"
    demonstration_plate(next_shot, True)
    subprocess.run(command + [
        "-loop","1","-framerate","60","-i",str(next_shot),
    ] + sequence + [
        "-filter_complex_threads","2",
        "-filter_complex","[0:v][1:v]overlay=format=rgb,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-frames:v",str(FRAME_COUNT),"-r","60","-an","-c:v","libx264","-preset","fast",
        "-crf","15","-movflags","+faststart",
    ] + color + [str(preview)],check=True)

    def inspect(file):
        return json.loads(subprocess.check_output([
            ffprobe,"-v","error","-count_frames","-show_entries",
            "stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_read_frames:format=duration,size",
            "-of","json",str(file),
        ]))
    report = {"alpha_movie":inspect(movie),"preview":inspect(preview)}
    for item in report.values():
        stream, = item["streams"]
        assert (stream["width"],stream["height"],stream["r_frame_rate"],int(stream["nb_read_frames"])) == (WIDTH,HEIGHT,"60/1",FRAME_COUNT)
        assert float(item["format"]["duration"]) == FRAME_COUNT / FPS
    expr = "+".join(f"eq(n,{i-1})" for i in TEST_FRAMES)
    alpha = subprocess.check_output(command + [
        "-i",str(movie),"-vf",f"select='{expr}',alphaextract,format=gray",
        "-fps_mode","passthrough","-f","rawvideo","pipe:1"
    ])
    frame_size = WIDTH * HEIGHT
    assert len(alpha) == len(TEST_FRAMES)*frame_size
    extrema = {}
    for j, i in enumerate(TEST_FRAMES):
        buffer = alpha[j*frame_size:(j+1)*frame_size]
        extrema[i] = [min(buffer),max(buffer)]
    assert all(extrema[i] == [255,255] for i in (1,50,104,111)), extrema
    assert extrema[121][0] < 200 and extrema[121][1] == 255, extrema
    assert extrema[125] == [0,255], extrema
    assert all(extrema[i] == [0,0] for i in (135,150)), extrema
    report["decoded_alpha_extrema_by_frame"] = extrema
    (qc / "verification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))

if __name__ == "__main__":
    main()










