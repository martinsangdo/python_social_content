"""Animated auction records for ten selected marques."""
import csv
import subprocess
import tempfile
from functools import cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from infographic import ROOT, INK, MUTED, GOLD, PAPER, FPS, ease, label, music

with (ROOT/'brand_sales.csv').open(encoding='utf8') as source:
    sales = sorted(csv.DictReader(source), key=lambda r: int(r['usd']))
colors = {'Koenigsegg': '#80dde0', 'Rolls-Royce': '#e8bf83', 'Lamborghini': '#b4e270', 'Pagani': '#9ec2f8', 'Bugatti': '#7dc6ff', 'Porsche': '#7dd8ea', 'Aston Martin': '#63d8af', 'McLaren': '#ffab54', 'Ferrari': '#ff6962', 'Mercedes-Benz': '#c1d2e5'}


# These photos illustrate related variants, separate from the auction records.
photo_labels = {
    'Rolls-Royce': '1912 Silver Ghost Touring',
    'Pagani': 'Zonda Roadster',
    'Ferrari': '250 GTO',
}


@cache
def photograph(brand):
    path = ROOT/'assets/9.jpg' if brand=='Mercedes-Benz' else ROOT/'brand_photos'/f'{brand}.jpg'
    with Image.open(path) as source:
        return ImageOps.contain(ImageOps.exif_transpose(source).convert('RGB'), (1020, 620))


def price(row, progress=1):
    hundredths = (round(int(row['usd'])*progress)+5000)//10000
    return f'${hundredths/100:.2f}M'


def frame(n):
    im = Image.new('RGB',(1920,1080),INK)
    d = ImageDraw.Draw(im)
    t = n/FPS
    label(d,90,80,'AUCTION RECORDS    /    10 BRANDS',34,GOLD)
    label(d,1830,80,'USD    /    15 DEC 2026',32,MUTED,'rm')
    if t<30:
        i = int(t//3)
        age = t-3*i
        row = sales[i]
        brand = row['brand']
        color = colors[brand]
        label(d,90,183,brand,91)
        label(d,90,280,row['model'],54,color)
        label(d,1830,197,f'#{10-i:02}',124,color,'rm')
        art = photograph(brand)
        offset = round(1150*(ease(age/.55)-1-ease((age-2.6)/.4)))
        im.paste(art,(588-art.width//2+offset,640-art.height//2))
        label(d,1830,561,price(row,ease(age/.95)),136,color,'rm')
        label(d,1830,704,'SOLD  '+row['sale_year'],43,MUTED,'rm')
        if brand in photo_labels:
            label(d,1830,872,'Photo • '+photo_labels[brand],35,MUTED,'rm')
        for k in range(10):
            x=90+k*175
            d.rectangle((x,998,x+161,1012),colors[sales[k]['brand']] if k<=i else '#334659')
    else:
        age=t-30
        label(d,90,175,'Auction prices by brand',68)
        for k,row in enumerate(reversed(sales)):
            y=268+k*83
            brand=row['brand']
            color=colors[brand]
            label(d,90,y,f'{k+1:02}',33,MUTED)
            label(d,175,y,brand,44)
            w=round(965*int(row['usd'])/int(sales[-1]['usd'])*ease((age-k*.09)/1.25))
            if w:
                d.rectangle((545,y-19,544+w,y+19),color)
            label(d,1830,y,price(row),48,color,'rm')
    return im


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        sound=Path(tmp)/'music.wav'
        music(sound,40)
        with subprocess.Popen([
            'ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080',
            '-r',str(FPS),'-i','-','-i',str(sound),'-force_key_frames','30','-c:v','libx264','-crf','16',
            '-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',ROOT/'brands.mp4'
        ],stdin=subprocess.PIPE) as encoder:
            with encoder.stdin:
                for n in range(40*FPS):
                    encoder.stdin.write(frame(n).tobytes())
            if encoder.wait():
                raise RuntimeError('Encoding failed')

        subprocess.run([
            'ffmpeg','-v','error','-y','-ss','30','-i',ROOT/'brands.mp4',
            '-c:v','copy','-af','afade=t=in:d=0.3','-c:a','aac',
            '-movflags','+faststart',ROOT/'brand_comparison.mp4'
        ],check=True)
