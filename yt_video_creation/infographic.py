"""Render five animated auction comparisons."""
from pathlib import Path
from functools import cache
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageOps
from ranking import cars
from video_common import GOLD, INK, MUTED, PAPER, RED, ease, label, music

ROOT = Path(__file__).resolve().parent
ROWS = sorted(cars, key=lambda car: -car[5])
FPS, SECONDS = 24, 30
prices = [row[5]/1e6 for row in ROWS]
ferraris = [p for p, row in zip(prices, ROWS) if row[1].startswith('Ferrari')]
record = prices[0]


@cache
def photo():
    with Image.open(ROOT/'assets/9.jpg') as source:
        return ImageOps.fit(source, (990, 730))


def car(d, x, y, color):
    def points(coords):
        return [(x+a, y+b) for a, b in coords]
    d.polygon(points([(0,65),(6,41),(48,32),(82,5),(140,5),(187,35),
                      (250,46),(270,64),(266,83),(4,83)]), color)
    d.polygon(points([(67,33),(88,13),(110,13),(110,33)]), INK)
    d.polygon(points([(119,13),(137,13),(171,34),(119,33)]), INK)
    for cx in (52,215):
        for radius, fill in [(27,INK),(18,color),(8,INK)]:
            d.ellipse(points([(cx-radius,80-radius),(cx+radius,80+radius)]),fill)


def scene(index, t):
    frame = Image.new('RGB', (1920,1080), INK)
    d = ImageDraw.Draw(frame)
    label(d, 100, 92, 'TOP 10 CAR AUCTIONS    /    USD    /    THROUGH 2025', 33, MUTED)
    label(d, 1820, 92, f'0{index+1}   /   05', 33, GOLD, 'rm')
    if index == 0:
        frame.paste(photo(), (round(870+110*(1-ease(t))), 180))
        label(d, 100, 317, 'Auction record', 61, GOLD)
        label(d, 88, 515, f'${record*ease(t/2):.0f}M', 190)
        label(d, 100, 701, 'Mercedes-Benz', 65)
        label(d, 100, 788, '300 SLR', 65)
        label(d, 870, 955, 'Cropped photo by Alexander Migl  /  CC BY-SA 4.0', 26, MUTED)
    elif index in (1, 3):
        stack = index == 3
        parts = ferraris[:3] if stack else prices[1:2]
        label(d, 100, 250, 'One Mercedes vs. three Ferraris' if stack else 'The two highest sales', 83)
        for i, (name, values) in enumerate([('300 SLR',[record]),
                                            ('Top 3 Ferraris' if stack else 'W 196 R',parts)]):
            y = 448+i*229
            label(d,100,y,name,52)
            x = 100
            for j, value in enumerate(values):
                width = round(1330*value/record*ease((t-.35*i-.69*j)/(.8 if stack else 1.7)))
                if width > 5:
                    d.rectangle((x,y+52,x+width-5,y+131), ['#ff7967','#ef504c','#bf3948'][j] if stack and i else GOLD)
                x += width
            label(d, 1820, y+90, f'${sum(values):.1f}M', 74, PAPER,'rm')
        if t>2.7:
            result = f'${record-sum(parts):.1f}M difference' if stack else f'{record/sum(parts):.2f}×'
            label(d,960,913+round(40*(1-ease((t-2.7)*2))),result,94,GOLD,'mm')
    elif index == 2:
        label(d,960,266,'Ferrari vs. Mercedes-Benz',82,PAPER,'mm')
        for i in range(10):
            p = ease((t-i*.19)/.55)
            if p:
                car(d, 136+344*(i%5), round(408+200*(i//5)+70*(1-p)),
                    RED if i<len(ferraris) else GOLD)
        if t>2.25:
            label(d,960,890,f'{len(ferraris)} of 10 were Ferraris',88,RED,'mm')
    else:
        label(d, 100, 240, 'All ten sales', 84)
        total = sum(prices)
        progress = ease(t/2.4)
        label(d, 90, 480, f'${total*progress:.1f}M', 163)
        d.ellipse((1090,195,1810,915),'#283d4d')
        start = -90
        for i, price in enumerate(prices):
            end = start+360*price/total
            stop = min(end, -90+360*progress)
            if stop>start+1:
                d.pieslice((1090,195,1810,915), start,stop-1,
                           GOLD if not i else ['#54738a','#7997ab'][i%2])
            start = end
        d.ellipse((1185,290,1715,820),INK)
        if t>2.4:
            label(d,1450,510,f'{record/total:.0%}',125,GOLD,'mm')
            label(d,1450,635,'300 SLR',56,PAPER,'mm')
    return frame


def frames():
    for n in range(FPS*SECONDS):
        index, tick = divmod(n, FPS*6)
        t = tick/FPS
        frame = scene(index,t)
        if index and t<.42:
            edge = round(1920*ease(t/.42))
            frame.paste(scene(index-1,6).crop((edge,0,1920,1080)),(edge,0))
        ImageDraw.Draw(frame).rectangle((0,1071,round(1920*(n+1)/(FPS*SECONDS)),1079), GOLD)
        yield frame


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        music(folder/'music.wav')
        with subprocess.Popen([
            'ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
            '-s', '1920x1080', '-r', str(FPS), '-i', '-', '-i', 'music.wav',
            '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
            '-movflags', '+faststart', ROOT/'infographic.mp4'
        ], cwd=folder, stdin=subprocess.PIPE) as encoder:
            with encoder.stdin:
                for frame in frames():
                    encoder.stdin.write(frame.tobytes())
            if encoder.wait():
                raise RuntimeError('Video encoding failed')
