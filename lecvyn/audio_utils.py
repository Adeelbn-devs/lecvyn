"""Turn any audio/video file into small mono mp3 parts (Groq's upload limit is ~25 MB per file)."""
import glob
import os
import shutil
import subprocess


def ffmpeg_exe() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:
        raise RuntimeError("ffmpeg not found. Run:  pip install imageio-ffmpeg") from e


def prepare_audio(src: str, out_dir: str, segment_seconds: int = 600) -> list[str]:
    """Extract the audio track, 16 kHz mono 32 kbps mp3, cut into parts of segment_seconds."""
    pattern = os.path.join(out_dir, "part_%03d.mp3")
    cmd = [ffmpeg_exe(), "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000", "-b:a", "32k",
           "-f", "segment", "-segment_time", str(segment_seconds), "-reset_timestamps", "1", pattern]
    r = subprocess.run(cmd, capture_output=True, text=True)
    parts = sorted(glob.glob(os.path.join(out_dir, "part_*.mp3")))
    if r.returncode != 0 or not parts:
        raise RuntimeError("Could not read audio from this file (does the video have sound?). "
                           + (r.stderr or "")[-300:])
    return parts