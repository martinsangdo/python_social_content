"""Run from the project directory with Python, Pillow and FFmpeg."""
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from voice import sections

from ranking import cars

gold='#ffbd57'
white='#f9f7f1'
muted='#b2c1cb'
build=Path('build')
build.mkdir(exist_ok=True)
fonts=Path('/System/Library/Fonts/Supplemental')
photos=[0,1,2,3,4,6,5,7,8,9]

def card(chapter,beat):
    canvas=Image.new('RGB',(1280,720),'#10181f')
    draw=ImageDraw.Draw(canvas)
    def label(x,y,value,size,color=white,width=1150,face='DIN Condensed Bold'):
        while True:
            font=ImageFont.truetype(str(fonts/(face+'.ttf')),size)
            if draw.textlength(value,font=font)<=width:
                break
            size-=1
        draw.text((x,y),value,fill=color,font=font,anchor='lt')
    index=chapter-1
    photo=photos[index] if 1<=chapter<=10 else [9,7,4][beat if chapter==0 else 2]
    if chapter==8 and beat==1:
        photo=11
    picture=Image.open(f'assets/{photo}.jpg').convert('RGB')
    caption={2:'FERRARI P SERIES',7:'GTO FIELD',11:'GTO INTERIOR'}.get(photo,'MODEL REFERENCE')
    label(60,42,'MOTOR   /   ARCHIVE',27,gold)
    label(900,42,'AUCTION RECORDS     /     THROUGH 2025',23,muted)
    if chapter in (0,11):
        canvas.paste(ImageOps.fit(picture,(1160,402)),(60,93))
        label(60,520,['TOP 10 MOST EXPENSIVE CARS','TEN CARS. ONE AUCTION RECORD.'][beat] if chapter==0 else 'WHICH WOULD YOU KEEP?',77)
        label(62,620,'IN THE WORLD    /    INDIVIDUAL AUCTION SALES    /    USD',30,gold)
        return canvas
    year,name,serial,city,sale,price,fact=cars[index]
    label(60,102,f'{11-chapter:02}',156,gold)
    label(240,124,year,35,muted)
    label(240,172,name,63,width=950)
    if beat==0:
        canvas.paste(ImageOps.fit(picture,(1160,375),centering=(.5,.56)),(60,251))
    else:
        canvas.paste(ImageOps.fit(picture,(620,375)),(600,251))
        if beat==1:
            label(62,310,'CHASSIS   /   '+serial,31,gold)
            label(60,385,fact,63,width=510)
            label(62,515,city+'    /    '+str(sale),29,muted)
        else:
            label(62,292,'REPORTED SALE PRICE    /    USD',27,gold)
            label(60,355,f'${price:,}',88,width=510)
            for j in range(10):
                x=62+j*50
                height=round(120*cars[j][5]/143000000) if j<=index else 3
                draw.rectangle((x,597-height,x+37,597),fill=gold if j==index else '#536575')
    label(62,650,f'{city}    /    {sale}',23,muted)
    label(950,650,'PHOTO    /    '+caption,21,muted,width=263)
    return canvas

def run(*args):
    subprocess.run(['ffmpeg','-loglevel','error','-y',*args],check=True)

clips=[]
for chapter,beat,_ in sections():
    key=f'{chapter}-{beat}'
    audio=f'audio/{key}.aiff'
    duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',audio]))
    frames=round((duration+.55)*24)
    still=build/f'{key}.png'
    card(chapter,beat).save(still)
    clip=build/f'{key}.mp4'
    zoom=f'1+0.045*on/{frames}' if beat!=1 else f'1.045-0.045*on/{frames}'
    motion=f"scale=2560:-1,zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1280x720:fps=24,fade=in:d=0.25,fade=out:st={frames/24-.25}:d=0.25"
    run('-i',still,'-i',audio,'-vf',motion,'-af','adelay=180:all=1,apad','-t',str(frames/24),
        '-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-ar','48000',clip)
    clips.append(f"file '{clip.name}'")
    print(key,flush=True)
(build/'list.txt').write_text('\n'.join(clips))
run('-f','concat','-safe','0','-i',build/'list.txt','-c','copy','-movflags','+faststart','countdown.mp4')
