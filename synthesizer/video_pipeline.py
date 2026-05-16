from pathlib import Path

import ffmpeg
from moviepy import AudioFileClip, ColorClip, ImageClip, VideoFileClip

from config import settings


def audio_to_video(
    audio_path: Path,
    output_path: Path,
    background_media: Path | None = None,
    output_format: str = "mp4",
) -> Path:
    audio_clip = AudioFileClip(str(audio_path))

    if background_media is None:
        video_clip = ColorClip(
            size=settings.DEFAULT_VIDEO_RESOLUTION,
            color=(0, 0, 0),
            duration=audio_clip.duration,
        )
    else:
        suffix = background_media.suffix.lower()
        if suffix in [".jpg", ".jpeg", ".png", ".bmp"]:
            video_clip = ImageClip(
                str(background_media), duration=audio_clip.duration
            )
        else:
            video_clip = VideoFileClip(str(background_media)).subclip(
                0, audio_clip.duration
            )

    video_clip = video_clip.with_audio(audio_clip)

    codec_map = {
        "mp4": "libx264",
        "avi": "mpeg4",
        "mov": "libx264",
        "mkv": "libx264",
    }

    video_clip.write_videofile(
        str(output_path),
        codec=codec_map.get(output_format, "libx264"),
        audio_codec="aac",
        fps=settings.DEFAULT_VIDEO_FPS,
    )

    audio_clip.close()
    video_clip.close()

    return output_path


def convert_audio_format(
    input_path: Path, output_path: Path, output_format: str
) -> Path:
    stream = ffmpeg.input(str(input_path))
    stream = ffmpeg.output(stream, str(output_path), format=output_format)
    ffmpeg.run(stream, overwrite_output=True)
    return output_path
