"""Create, check and render ordered JSON video scenes."""
import argparse
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps
from video_common import GOLD, INK, MUTED, PAPER, ease, font, label, music

FPS = 24
SIZE = (1920, 1080)
TEMPLATE = Path(__file__).resolve().parent / 'topics' / 'focus.json'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional, where):
    require(isinstance(obj, dict), f'{where} must be an object')
    missing = set(required.split()) - obj.keys()
    unknown = obj.keys() - set((required + ' ' + optional).split())
    require(not missing, f'{where} missing {sorted(missing)}')
    require(not unknown, f'{where} unknown fields {sorted(unknown)}')
    for key in obj.keys() & {'title','label','text','image','prefix','suffix','description','source','credit'}:
        value = obj[key]
        require(isinstance(value, str) and value.strip(), f'{where}.{key} needs text')
    if 'value' in obj:
        v = obj['value']
        require(type(v) in (float, int) and math.isfinite(v), f'{where}.value needs a finite number')


def load(path):
    data = json.loads(path.read_text(encoding='utf8'))
    fields(data, 'title scenes', 'description tags accent music', 'video')
    require(isinstance(data['scenes'], list) and data['scenes'], 'Provide at least one scene')
    require(type(data.get('music', True)) is bool, 'music must be true or false')
    tags = data.get('tags', [])
    require(isinstance(tags, list) and all(isinstance(t, str) for t in tags), 'tags must be strings in a list')
    require(re.fullmatch('#[0-9a-fA-F]{6}', str(data.get('accent', GOLD))), 'Use #RRGGBB for accent')
    for i, scene in enumerate(data['scenes'], 1):
        loc = f'scene {i}'
        chart = 'bars' in scene
        fields(scene, 'title', 'duration prefix suffix decimals source ' +
               ('bars' if chart else 'image text value credit'), loc)
        seconds = scene.get('duration', 4)
        require(type(seconds) is int and seconds >= 1, f'{loc} needs whole seconds >= 1')
        decimals = scene.get('decimals', 0)
        require(type(decimals) is int and 0 <= decimals <= 6, f'{loc} decimals must be 0 to 6')
        if chart:
            rows = scene['bars']
            require(isinstance(rows, list) and 1 <= len(rows) <= 10, f'{loc} needs 1 to 10 bars')
            for j, row in enumerate(rows, 1):
                fields(row, 'label value', '', f'{loc} bar {j}')
                require(row['value'] >= 0, f'{loc} bar {j} must be nonnegative')
        try:
            photo = picture(path, scene)
            for p in (0, .5, 1):
                frame(data, i, p, photo)
        except (OSError, ValueError) as exc:
            raise ValueError(f'{loc}: {exc}') from exc
    return data


def picture(path, scene):
    if 'image' in scene:
        with Image.open(path.parent / scene['image']) as img:
            return ImageOps.contain(ImageOps.exif_transpose(img).convert('RGB'), (900, 680))


def fit(draw, x, y, text, width, size, color=PAPER, anchor='lm'):
    for pt in range(size, 27, -2):
        if font(pt).getlength(text) <= width and '\n' not in text:
            label(draw, x, y, text, pt, color, anchor)
            return
    raise ValueError(f'Shorten this line: {text[:60]}')


def number(scene, value):
    return f"{scene.get('prefix','')}{value:,.{scene.get('decimals',0)}f}{scene.get('suffix','')}"


def frame(data, index, progress, photo):
    scene = data['scenes'][index-1]
    accent = data.get('accent', GOLD)
    im = Image.new('RGB', SIZE, INK)
    d = ImageDraw.Draw(im)
    count = len(data['scenes'])
    fit(d, 96, 85, data['title'], 1450, 40, accent)
    label(d, 1824, 85, f'{index:02}   /   {count:02}', 34, MUTED, 'rm')
    d.line((96, 150, 1824, 150), '#304658', 2)
    lift = round(48 * (1-ease(progress*5)))
    if 'bars' in scene:
        fit(d, 96, 230+lift, scene['title'], 1728, 68)
        rows = scene['bars']
        peak = max(r['value'] for r in rows) or 1
        gap = min(150, 690 / len(rows))
        for j, row in enumerate(rows):
            y = round(640 + (j-(len(rows)-1)/2)*gap)
            fit(d, 96, y, row['label'], 440, 46)
            length = round(895 * (row['value']/peak) * ease((progress-j*.018)*3))
            d.rectangle((560,y-15,1454,y+15), '#263d4c')
            if length:
                d.rectangle((560,y-15,559+length,y+15), accent)
            fit(d, 1824, y, number(scene, row['value']), 340, 48, accent, 'rm')
    else:
        x, width, anchor = (1440, 780, 'mm') if photo else (960, 1710, 'mm')
        if photo:
            offset = round(1030*(ease(progress*5)-1))
            im.paste(photo, (535-photo.width//2+offset, 565-photo.height//2))
        has_value = 'value' in scene
        fit(d, x, (350 if has_value else 470)+lift, scene['title'], width, 94, PAPER, anchor)
        if has_value:
            v = scene['value']*ease(progress*3)
            fit(d, x, 553, number(scene, v), width, 152, accent, anchor)
        if 'text' in scene:
            lines = scene['text'].splitlines()
            require(len(lines) <= 3, 'Split captions longer than three lines into scenes')
            for j, line in enumerate(lines):
                fit(d, x, (734 if has_value else 610)+j*70, line, width, 52, MUTED, anchor)
    d.rectangle((96, 1014, 96+round(1728*(index-1+progress)/count),1023), accent)
    return im


def render(path, data, output):
    seconds = sum(s.get('duration',4) for s in data['scenes'])
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        temp = Path(folder) / 'video.mp4'
        cmd = ['ffmpeg','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
               '-s','1920x1080','-r',str(FPS),'-i','-']
        if data.get('music', True):
            sound = temp.with_suffix('.wav')
            music(sound, seconds)
            cmd += ['-i',sound,'-c:a','aac']
        for key, value in [('title',data['title']), ('description',data.get('description','')),
                           ('keywords',', '.join(data.get('tags',[])))]:
            cmd += ['-metadata', f'{key}={value}']
        cmd += ['-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags',
                '+faststart+use_metadata_tags',temp]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            with encoder.stdin:
                for i, scene in enumerate(data['scenes'], 1):
                    photo = picture(path, scene)
                    frames = scene.get('duration', 4)*FPS
                    for n in range(frames):
                        encoder.stdin.write(frame(data, i, n/(frames-1), photo).tobytes())
            if encoder.wait():
                raise ValueError('FFmpeg failed')
        temp.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('json', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--new', action='store_true', help='create an editable starter JSON')
    mode.add_argument('--check', action='store_true', help='validate without encoding')
    mode.add_argument('-o', '--output', type=Path)
    args = parser.parse_args()
    path = args.json
    try:
        require(path.suffix.lower()=='.json', 'Input must be a .json file')
        if args.new:
            with path.open('x', encoding='utf8') as out:
                out.write(TEMPLATE.read_text(encoding='utf8'))
            print(path)
            return
        data = load(path)
        print(data['title'], '-', len(data['scenes']), 'scenes')
        if not args.check:
            output = args.output or path.with_suffix('.mp4')
            require(output.suffix.lower()=='.mp4', 'Output must be an .mp4 file')
            render(path, data, output)
            print(output)
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
