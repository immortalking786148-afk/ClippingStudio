"""Exercise the new FFmpeg filters using a synthetic two-panel source."""
import json
from pathlib import Path
import subprocess
import tempfile
from studio import speaker


def main():
    regions = speaker.split_regions([(40, 40, 50, 50), (250, 40, 50, 50)], 16 / 9)
    assert len(regions) == 2
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, graph in (
            ("split", speaker.split_filter(regions, 360, 640, 12)),
            ("track", "[0:v]setpts=PTS-STARTPTS,scale=360:640:force_original_aspect_ratio=increase,"
             "crop=360:640:x='" + speaker.crop_expression([(0,.2),(1,.8)], smooth=True) + "':y=(ih-oh)/2[v0]"),
        ):
            out = root / (name + ".mp4")
            subprocess.run(["ffmpeg","-v","error","-y","-filter_complex_threads","1",
                            "-f","lavfi","-i","testsrc2=size=640x360:rate=12:duration=2",
                            "-f","lavfi","-i","sine=frequency=440:duration=2",
                            "-filter_complex",graph,"-map","[v0]","-map","1:a","-c:v","libx264",
                            "-preset","ultrafast","-pix_fmt","yuv420p","-c:a","aac","-shortest",str(out)],
                           check=True, timeout=60)
            info = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams",
                                                        "-show_format","-of","json",str(out)], text=True))
            video = next(s for s in info["streams"] if s["codec_type"] == "video")
            assert (video["width"], video["height"]) == (360,640)
            assert any(s["codec_type"] == "audio" for s in info["streams"])
            assert 1.8 <= float(info["format"]["duration"]) <= 2.3
            print("PASS " + name + " filter rendered synthetic video with audio")


if __name__ == "__main__":
    main()
