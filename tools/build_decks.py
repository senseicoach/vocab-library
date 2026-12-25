#!/usr/bin/env python3
"""Build the files the flashcard page loads, from decks.json (the master copy).

Edit cards in decks.json, then run:  python3 tools/build_decks.py
It writes:
  decks/index.json   every deck's name, icon, colour and a light copy of each card
                     (word, definition, part of speech): enough for the deck grid,
                     search, card counts, progress and review lists
  decks/search.json  the translations of every card, loaded only when someone searches
  decks/<slug>.json  the full cards of one deck, loaded only when that deck is studied
and updates the ?v= code in index.html so browsers fetch the new files.
"""
import hashlib, json, os, re, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIGHT_KEYS = ('w', 'd', 'pos', 'extra')
TRANSLATIONS = ('pt', 'es', 'fr', 'ja', 'zh')

def slugify(name):
    s = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-') or 'deck'

def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))

def short_hash(text):
    return hashlib.sha1(text.encode()).hexdigest()[:8]

def main():
    decks = json.load(open(os.path.join(ROOT, 'decks.json'), encoding='utf-8'))
    out_dir = os.path.join(ROOT, 'decks')
    os.makedirs(out_dir, exist_ok=True)
    used, index, written = {'index', 'search'}, [], set()
    for deck in decks:
        slug = base = slugify(deck['name'])
        n = 2
        while slug in used:
            slug = f'{base}-{n}'; n += 1
        used.add(slug)
        full = dump(deck['cards'])
        open(os.path.join(out_dir, slug + '.json'), 'w', encoding='utf-8').write(full)
        written.add(slug + '.json')
        index.append({
            'name': deck['name'], 'icon': deck['icon'], 'color': deck['color'],
            'file': slug + '.json', 'v': short_hash(full),
            'cards': [{k: c[k] for k in LIGHT_KEYS if k in c} for c in deck['cards']],
        })
    index_text = dump(index)
    open(os.path.join(out_dir, 'index.json'), 'w', encoding='utf-8').write(index_text)
    written.add('index.json')
    search_text = dump({d['name']: [list(dict.fromkeys(c[k] for k in TRANSLATIONS if c.get(k))) for c in d['cards']] for d in decks})
    open(os.path.join(out_dir, 'search.json'), 'w', encoding='utf-8').write(search_text)
    written.add('search.json')
    for f in os.listdir(out_dir):  # remove files of decks that no longer exist
        if f.endswith('.json') and f not in written:
            os.remove(os.path.join(out_dir, f))
    page = os.path.join(ROOT, 'index.html')
    html = open(page, encoding='utf-8').read()
    html, count = re.subn(r'decks/index\.json\?v=\w+', 'decks/index.json?v=' + short_hash(index_text), html)
    if count != 2:
        raise SystemExit(f'expected 2 decks/index.json links in index.html, found {count}')
    html, count = re.subn(r'decks/search\.json\?v=\w+', 'decks/search.json?v=' + short_hash(search_text), html)
    if count != 1:
        raise SystemExit(f'expected 1 decks/search.json link in index.html, found {count}')
    open(page, 'w', encoding='utf-8').write(html)
    print(f'{len(decks)} decks, {sum(len(d["cards"]) for d in decks)} cards; index {len(index_text)//1024} KB')

if __name__ == '__main__':
    main()
