"""Build an editable video.py project from English Wikipedia and Commons."""
import argparse
import io
import json
import re
import tempfile
import textwrap
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

import requests
from bs4 import BeautifulSoup
from PIL import Image
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

import video

EN = 'https://en.wikipedia.org'
COMMONS = 'https://commons.wikimedia.org'
HTTP = requests.Session()
HTTP.headers['User-Agent'] = 'TopicVideo/1.0 (local educational video script) python-requests'
HTTP.mount('https://', HTTPAdapter(max_retries=Retry(
    total=2, backoff_factor=.6, status_forcelist=(429, 502, 503, 504))))
SKIP = re.compile(r'^(see also|notes|references|external links|further reading|bibliography|citations|sources|footnotes|gallery|works cited)\b', re.I)
ART = re.compile(r'\b(map|maps|diagram|graph|illustration|illustrations|painting|paintings|drawing|drawings|engraving|posters?|rendering|sculpture|ai.generated|generated with|generative ai|midjourney|dall.e|stable diffusion|synthetic images|collage|logos?|screenshots?|flags?|cartoons?|artwork|portraits by|lithographs?)\b',re.I)


def query(host, **params):
    response = HTTP.get(host+'/w/api.php', params={'action':'query','format':'json',**params}, timeout=25)
    response.raise_for_status()
    result = response.json()
    if 'error' in result:
        raise ValueError(result['error']['info'])
    return result['query']


def article(topic):
    params = dict(prop='info|pageprops', ppprop='disambiguation', redirects=1)
    pages = query(EN, titles=topic, **params)['pages']
    page = next(iter(pages.values()))
    if 'missing' in page:
        hits = query(EN, **{'list':'search'}, srsearch=topic, srlimit=3).get('search', [])
        if not hits:
            raise ValueError('No article found. Try a specific English Wikipedia title.')
        title = hits[0]['title']
        words = lambda s: set(re.findall(r'\w{3,}', s.casefold()))
        if not words(topic) or not words(topic) <= words(title):
            raise ValueError(f'No close match. Did you mean {title}?')
        page = next(iter(query(EN, titles=title, **params)['pages'].values()))
    if page.get('ns') != 0 or 'disambiguation' in page.get('pageprops',{}):
        raise ValueError('Ambiguous topic. Use a specific article title, e.g. Mercury (planet).')
    title = page['title']
    url = EN+'/wiki/'+quote(title.replace(' ','_'),safe='(),:')
    response = HTTP.get(url, timeout=25)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, 'html.parser')
    body = max(soup.select('.mw-parser-output'), key=lambda el: len(el.select('p')), default=soup.body)
    if not body:
        raise ValueError('No readable article body.')
    revision = re.search(r'"wgRevisionId"\s*:\s*(\d+)', response.text)
    return title, url + ('?oldid='+revision[1] if revision else ''), body


def sections(body):
    for node in body.select('sup, .mw-editsection, .navbox, .metadata, .noprint, script, style, .hatnote'):
        node.decompose()
    groups = {'Overview': []}
    heading = 'Overview'
    photos = {}
    for node in body.find_all(['h2','p','img']):
        if node.name == 'h2':
            heading = node.get_text(' ',strip=True)
            if SKIP.match(heading):
                break
            groups.setdefault(heading, [])
        elif node.name == 'img':
            src = node.get('src','')
            if '/wikipedia/commons/' in src:
                path = urlsplit(src).path.split('/')
                name = unquote(path[-2] if 'thumb' in path else path[-1]).replace('_',' ')
                if name.lower().endswith(('.jpg','.jpeg')) and not ART.search(name):
                    photos.setdefault('File:'+name,heading)
        elif not node.find_parent(['table','figure','aside','blockquote']):
            text = ' '.join(node.get_text().split())
            for sentence in re.split(r'(?<=[.!?])\s+(?=[A-Z])', text):
                if not 35 <= len(sentence) <= 114 or not sentence.endswith('.'):
                    continue
                if '?' in sentence or '..' in sentence or sentence.count('(') != sentence.count(')'):
                    continue
                if re.search(r'[^\u0000-\u024f\u2000-\u206f]|\bthis range\b|^(It |They |These |This |He |She |However,|For example,|In contrast,|Its |Their |Such )|\b(?:Dr|Mr|St|e\.g|U\.S)\.$|[{}]|https?://', sentence):
                    continue
                lines = textwrap.wrap(sentence, 41, break_long_words=False)
                if len(lines)<=3 and max(map(len,lines))<=41:
                    groups[heading].append('\n'.join(lines))
    return groups, photos


def facts(groups, count):
    # Prefer different sections before taking a second sentence from any one.
    chosen = []
    for depth in range(count):
        for section, sentences in sorted(groups.items(), key=lambda pair: pair[0] in ('Taxonomy','Etymology','Naming')):
            if len(sentences)>depth and sentences[depth] not in [s for _,s in chosen]:
                chosen.append((section,sentences[depth]))
                if len(chosen)==count:
                    return chosen
    return chosen


def approved(info):
    meta = info.get('extmetadata',{})
    def field(key):
        return meta.get(key,{}).get('value','').strip()
    license_name = field('LicenseShortName')
    if field('Restrictions') or field('NonFree') or info.get('mime')!='image/jpeg':
        return
    if license_name=='CC0':
        license_url = 'https://creativecommons.org/publicdomain/zero/1.0/'
    else:
        match = re.fullmatch(r'CC (BY(?:-SA)?) (2\.0|2\.5|3\.0|4\.0)', license_name)
        if not match:
            return
        license_url = f'https://creativecommons.org/licenses/{match[1].lower()}/{match[2]}/'
    if not (field('LicenseUrl').replace('http://','https://')+'/').startswith(license_url):
        return
    evidence = ' '.join(field(k) for k in ('Categories','ImageDescription','ObjectName'))
    if ART.search(evidence) or not (field('Model') or field('Make') or
            re.search('photographs|flickr|photography|camera|taken with|featured pictures',evidence,re.I)):
        return
    author = BeautifulSoup(field('Attribution') or field('Artist'),'html.parser').get_text(' ',strip=True)
    if not author or len(author)>180 or author.lower() in ('unknown','anonymous'):
        return
    return f"{author} • {license_name} {license_url}"


def download(info):
    url = info.get('thumburl') or info['url']
    if not url.startswith(('https://upload.wikimedia.org/wikipedia/commons/',
                           'https://thumb.wikimedia.org/wikipedia/commons/')):
        raise ValueError('Unexpected photo host')
    buffer = io.BytesIO()
    with HTTP.get(url,stream=True,timeout=25,allow_redirects=False) as r:
        r.raise_for_status()
        for chunk in r.iter_content(65536):
            buffer.write(chunk)
            if buffer.tell()>12_000_000:
                raise ValueError('Photo exceeds 12 MB')
    buffer.seek(0)
    with Image.open(buffer) as img:
        if img.format!='JPEG' or min(img.size)<300 or max(img.size)>8000:
            raise ValueError('Unsupported photo')
        img.load()
    return buffer.getvalue()


def candidates(photos):
    names = list(photos)[:40]
    for i in range(0,len(names),10):
        pages = query(COMMONS, titles='|'.join(names[i:i+10]), prop='imageinfo',
                      iiprop='url|extmetadata|mime', iiurlwidth=1280)['pages']
        by_title = {p['title']:p for p in pages.values()}
        for name in names[i:i+10]:
            info = by_title.get(name,{}).get('imageinfo',[{}])[0]
            credit = approved(info)
            if credit:
                yield name,info,credit


def build(topic, folder, count):
    title, source, body = article(topic)
    print('Article:',title,source,flush=True)
    groups, photos = sections(body)
    selected = facts(groups,count)
    if not selected:
        raise ValueError('No short facts found. Try a more specific article.')
    scenes = [dict(title=h,text=s,duration=6,source=source) for h,s in selected]
    data = dict(title=title, description=f'Facts about {title} from English Wikipedia.',
                tags=[title], scenes=scenes)
    credits = [title, 'Text excerpts selected and reformatted from Wikipedia contributors:',
               source, 'CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/',
               '', 'Photos resized for display. Each retains its listed license.']
    pending = list(range(len(scenes)))
    relevant = {name: h for name,h in photos.items() if h in {s['title'] for s in scenes}}
    for name,info,credit in candidates(relevant):
        matching = [i for i in pending if scenes[i]['title']==photos[name]]
        if not matching:
            continue
        idx = matching[0]
        caption = scenes[idx]['text'].lower()
        if any(word in name.lower() and word not in caption
               for word in ('skull','skeleton','fossil','statue','stamp','model of','replica','fireworks')):
            continue
        try:
            content = download(info)
        except (requests.RequestException, OSError, ValueError) as error:
            print('Skipped',name,error)
            continue
        filename = f'photo-{idx+1:02}.jpg'
        (folder/filename).write_bytes(content)
        attribution = f"{name[5:]} — {credit}\n{info['descriptionurl']}"
        scenes[idx].update(image=filename,credit=attribution)
        credits.extend(['',attribution])
        pending.remove(idx)
        if not pending:
            break
    path = folder/'video.json'
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n', encoding='utf8')
    (folder/'credits.txt').write_text('\n'.join(credits)+'\n',encoding='utf8')
    video.load(path)
    print(f'{len(scenes)} scenes, {len(scenes)-len(pending)} photos. Review facts, images and credits before publishing.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('topic')
    parser.add_argument('--scenes',type=int,default=5,choices=range(1,11))
    parser.add_argument('-o','--output',type=Path,help='new project directory')
    args = parser.parse_args()
    topic = args.topic.strip()
    if not topic or '|' in topic or len(topic)>200:
        parser.error('Supply a single topic of 1–200 characters.')
    slug = re.sub(r'[^\w]+','-',topic.lower()).strip('-') or 'topic'
    folder = args.output or Path('topics')/slug
    try:
        if folder.exists():
            raise ValueError(f'{folder} exists. Use -o to choose a new directory.')
        folder.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
            stage = Path(tmp)/'project'
            stage.mkdir()
            build(topic,stage,args.scenes)
            stage.rename(folder)
        print('JSON:',folder/'video.json')
    except (OSError, ValueError, requests.RequestException, KeyError) as exc:
        parser.error(str(exc))


if __name__=='__main__':
    main()
