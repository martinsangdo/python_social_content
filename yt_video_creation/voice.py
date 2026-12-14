from pathlib import Path
import subprocess

def sections():
    for chapter, block in enumerate(Path('script.txt').read_text().strip().split('\n\n')):
        for beat, sentence in enumerate(block.splitlines()):
            yield chapter, beat, sentence

if __name__ == '__main__':
    Path('audio').mkdir(exist_ok=True)
    for chapter, beat, sentence in sections():
        subprocess.run(['say','-v','Samantha','-r','155','-o',f'audio/{chapter}-{beat}.aiff',sentence],check=True)
