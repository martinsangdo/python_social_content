"""Save a 1080p YouTube clip. Requires yt-dlp, ffmpeg and ffprobe on PATH."""
import argparse
import json
import sys
import os
import re
import subprocess
import tempfile
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent / 'output'
LOCAL_YTDLP = OUTPUT.parent / '.venv' / 'bin' / 'yt-dlp'


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]+:(?:[0-5][0-9]:)?[0-5][0-9]', value):
        raise ValueError('expected M:SS or H:MM:SS')
    seconds = 0
    for part in value.split(':'):
        seconds = seconds * 60 + int(part)
    return seconds


def save_clip(video_id, start, end, name=None):
    if name is None:
        name = f'{video_id}_{start}-{end}'
    name = name + '_' + video_id
    name = re.sub(r'(?i)\.mp4$', '', name.strip()).strip()
    if not name.strip('.') or '/' in name or '\\' in name:
        raise ValueError('Provide a clip name without a directory path')
    OUTPUT.mkdir(exist_ok=True)
    target = OUTPUT / f'{name}.mp4'

    with tempfile.TemporaryDirectory(dir=OUTPUT) as work:
        subprocess.run([
            LOCAL_YTDLP if LOCAL_YTDLP.is_file() else 'yt-dlp',
            '--ignore-config', '--no-playlist', '--no-simulate',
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
        # Keep the previous clip intact until encoding succeeds.
        os.replace(clip, target)
    return target


def download_entry(entry):
    if not isinstance(entry, dict):
        raise ValueError('expected a JSON object')
    video_id = entry.get('video_id')
    if not isinstance(video_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
        raise ValueError('expected an 11-character YouTube video ID')
    name = entry.get('name')
    if name is not None and (not isinstance(name, str) or not name.strip()):
        raise ValueError('name must be a nonempty string')
    start = timestamp(entry.get('start'))
    end = start + 60 if entry.get('end') is None else timestamp(entry['end'])
    if end <= start:
        raise ValueError('end must be later than start')
    return save_clip(video_id, start, end, name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video_id', nargs='?', help='omit all arguments to read clips.json')
    parser.add_argument('start', nargs='?', help='M:SS or H:MM:SS')
    parser.add_argument('end', nargs='?', help='absolute end time (default: 60 seconds after start)')
    parser.add_argument('name', nargs='?', help='clip name with or without .mp4')
    args = parser.parse_args()
    if args.video_id is None:
        path = Path(__file__).with_name('clips.json')
        try:
            entries = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            parser.error(f'Cannot read {path}: {exc}')
        if not isinstance(entries, list) or not entries:
            parser.error('clips.json must contain a nonempty array of clips')
    else:
        if args.start is None:
            parser.error('start is required with a video ID')
        if args.end is not None and args.name is None and ':' not in args.end:
            args.name, args.end = args.end or None, None
        entries = [vars(args)]

    failed = 0
    for index, entry in enumerate(entries, 1):
        label = f'[{index}/{len(entries)}]'
        try:
            print(label, 'Downloading', entry.get('video_id') if isinstance(entry, dict) else entry, flush=True)
            print(label, download_entry(entry))
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            failed += 1
            print(f'{label} Clip failed: {exc}', file=sys.stderr)
    print(f'{len(entries) - failed} saved, {failed} failed')
    if failed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()

#python3 youtube_clip.py