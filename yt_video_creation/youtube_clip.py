"""Save a 1080p YouTube clip. Requires yt-dlp, ffmpeg and ffprobe on PATH."""
import argparse
import os
import re
import subprocess
import tempfile
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent / 'output'


def timestamp(value):
    if not re.fullmatch(r'[0-9]+:(?:[0-5][0-9]:)?[0-5][0-9]', value):
        raise argparse.ArgumentTypeError('expected M:SS or H:MM:SS')
    seconds = 0
    for part in value.split(':'):
        seconds = seconds * 60 + int(part)
    return seconds


def save_clip(video_id, start, end, name=None):
    if name is None:
        name = f'{video_id}_{start}-{end}'
    name = re.sub(r'(?i)\.mp4$', '', name.strip()).strip()
    if not name.strip('.') or '/' in name or '\\' in name:
        raise ValueError('Provide a clip name without a directory path')
    OUTPUT.mkdir(exist_ok=True)
    target = OUTPUT / f'{name}.mp4'
    if target.exists():
        raise FileExistsError(f'Already exists: {target}')

    with tempfile.TemporaryDirectory(dir=OUTPUT) as work:
        subprocess.run([
            'yt-dlp', '--ignore-config', '--no-playlist', '--no-simulate',
            '-f', 'bv[height=1080]+ba/b[height=1080]',
            '--merge-output-format', 'mkv', '-o', 'source.%(ext)s',
            '--print-to-file', 'after_move:filepath', 'path.txt',
            f'https://www.youtube.com/watch?v={video_id}',
        ], cwd=work, check=True)
        source = Path(work) / (Path(work) / 'path.txt').read_text().strip()
        duration = float(subprocess.check_output([
            'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
            '-of', 'csv=p=0', source,
        ], text=True))
        if end > duration:
            raise ValueError(f'End exceeds video duration ({duration:.2f} seconds)')

        clip = Path(work) / 'clip.mp4'
        subprocess.run([
            'ffmpeg', '-hide_banner', '-loglevel', 'error', '-ss', str(start),
            '-i', source, '-t', str(end - start), '-map', '0:v:0', '-map', '0:a:0',
            '-c:v', 'libx264', '-crf', '18', '-c:a', 'aac', '-b:a', '192k',
            '-movflags', '+faststart', clip,
        ], check=True)
        # Publish only the finished file without overwriting another run.
        os.link(clip, target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video_id')
    parser.add_argument('start', type=timestamp, help='M:SS or H:MM:SS')
    parser.add_argument('end', type=timestamp, help='absolute end time')
    parser.add_argument('name', nargs='?', help='clip name with or without .mp4')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', args.video_id):
        parser.error('expected an 11-character YouTube video ID')
    if args.end <= args.start:
        parser.error('end must be later than start')
    try:
        print(save_clip(args.video_id, args.start, args.end, args.name))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'Clip failed: {exc}\n')


if __name__ == '__main__':
    main()

#python3 youtube_clip.py 4568sfXFU0Y 1:05 1:50 "odyssey_clip_4568sfXFU0Y"
