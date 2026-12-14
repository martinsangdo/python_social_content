"""Shared drawing, motion and music for the video renderers."""
from functools import cache
import wave

import numpy as np
from PIL import ImageFont

INK, PAPER, MUTED = '#101d28', '#faf6eb', '#a8bdca'
GOLD, RED = '#ffcb67', '#ff7967'


@cache
def font(size):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', size)


def label(draw, x, y, value, size, color=PAPER, anchor='lm'):
    draw.text((x, y), value, font=font(size), fill=color, anchor=anchor)


def ease(t):
    t = min(1, max(0, t))
    return t*t*(3-2*t)


def music(path, seconds=30):
    rate = 44100
    samples = np.zeros(rate*seconds)
    t = np.arange(rate*2)/rate
    chords = [(38, 53, 57, 60, 64), (34, 53, 57, 60, 62),
              (41, 53, 57, 60, 67), (36, 52, 55, 62, 64)]
    for step in range(seconds*4):
        chord = chords[(step//8)%4]
        note = chord[(0, 2, 1, 4, 0, 3, 2, 1)[step%8]]
        tone = np.sin(t*2*np.pi*440*2**((note-69)/12))
        sound = tone*(1-np.exp(-120*t))*np.exp(-4*t)
        part = samples[step*rate//4:step*rate//4+len(t)]
        part += sound[:len(part)]*(.24 if step%4 == 0 else .09)
    fade = min(len(samples), len(t))
    samples[-fade:] *= 1-t[:fade]/(fade/rate)
    with wave.open(str(path), 'wb') as out:
        out.setparams((1, 2, rate, 0, 'NONE', ''))
        out.writeframes((samples*32767).astype('<i2').tobytes())
