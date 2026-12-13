"""Shared helpers: read a practice set (sets/<id>.json) and parse its segment markup.

Segment markup (one string per segment):
    Grüß[ɡʁyːs] {Gott} zu{sam}men,[tsuˈzamən]
  - words are separated by spaces
  - {...}   the stressed syllable (shown bold + underlined)
  - [...]   IPA, written straight after the word (after its punctuation); shown small above the word
  - |       a short pause inside the segment, after the previous word
A segment is [markup, tone, flags...]; tone is ↘ / ↗ / →. Flags:
  "laugh"  a 웃음 marker after the segment: wait for the audience in the real talk
  "@A"     the speaker of this segment in a dialogue (set["speakers"]["A"]); later segments
           keep the same speaker until another "@X" appears. Each speaker turn gets its own voice.
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN = re.compile(r'^(?P<t>.+?)(?:\[(?P<ipa>[^\]]+)\])?$')
PUNCT = '„“”"‚‘’\'«».,:;!?–—()…'


def load(path):
    return json.load(open(path, encoding='utf-8'))


def parse_seg(markup):
    """-> list of words {t (with braces), ipa?, q? (pause after)}"""
    words = []
    for tok in markup.split():
        if tok == '|':
            if not words:
                raise ValueError('pause mark | at segment start: ' + markup)
            words[-1]['q'] = 1
            continue
        m = TOKEN.match(tok)
        w = {'t': m.group('t')}
        if m.group('ipa'):
            w['ipa'] = m.group('ipa')
        if w['t'].count('{') != w['t'].count('}'):
            raise ValueError('unbalanced { } in ' + tok)
        words.append(w)
    return words


def plain(t):
    return t.replace('{', '').replace('}', '')


def bare(t):
    """word without braces and surrounding punctuation, for matching item targets"""
    return plain(t).strip(PUNCT)


def seg_speakers(para):
    """speaker key for each segment of a paragraph (None when the set has no speakers)"""
    out, cur = [], None
    for seg in para['segs']:
        for f in seg[2:]:
            if isinstance(f, str) and f.startswith('@'):
                cur = f[1:]
        out.append(cur)
    return out


def para_turns(para):
    """[(speaker, [segment indices])] — consecutive segments of the same speaker"""
    turns = []
    for i, spk in enumerate(seg_speakers(para)):
        if turns and turns[-1][0] == spk:
            turns[-1][1].append(i)
        else:
            turns.append((spk, [i]))
    return turns


def segs_text(para, idx):
    out = []
    for i in idx:
        out.extend(plain(w['t']) for w in parse_seg(para['segs'][i][0]))
    return ' '.join(out)


def para_text(para):
    """the text sent to text-to-speech for one paragraph"""
    out = []
    for seg in para['segs']:
        out.extend(plain(w['t']) for w in parse_seg(seg[0]))
    return ' '.join(out)


def paths(set_id):
    return {
        'set': os.path.join(ROOT, 'sets', set_id + '.json'),
        'timing': os.path.join(ROOT, 'sets', set_id + '.timing.json'),
        'html': os.path.join(ROOT, 'sets', set_id + '.html'),
        'audio': os.path.join(ROOT, 'audio', set_id + '.mp3'),
        'parts': os.path.join(ROOT, 'work', set_id),  # per-paragraph audio + alignment (not committed)
    }
