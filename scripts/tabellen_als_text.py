#!/usr/bin/env python3
"""Textlastige Tabellen als Textabschnitte darstellen (Wunsch Jannis, 30.11.2026).

Tabellen, deren Zellen viel Fließtext enthalten, scrollen am Handy weit zur Seite.
Solche Tabellen werden zu einer Definitionsliste (<dl>): links bzw. darüber der
Eintrag (fett), daneben bzw. darunter der Text. Am Desktop zwei Spalten, am Handy
untereinander. Kompakte Zahlentabellen (Etappen mit km/Hm, Preise, Wege) bleiben.

Umgewandelt wird eine Tabelle, wenn
  * sie die Klasse „two“ hat (Madagaskar: Strecke / Hinweise),
  * ihre Kopfzeile leer ist (Steckbrief „Auf einen Blick“) oder
  * die letzte Spalte im Schnitt mindestens 90 Zeichen Text hat.
Aus den Spalten wird: erste Spalte → Eintrag, mittlere Spalten → erste Zeile des
Textes (mit „ · “ getrennt), letzte Spalte → Text. Der Inhalt bleibt unverändert.

Das Skript ist idempotent. Es läuft auch am Ende von scripts/altavia-fotos.py und
scripts/madagaskar-anpassungen.py, damit die Umwandlung einen neuen Import übersteht.
Aufruf: python3 scripts/tabellen_als_text.py
"""
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIN_TEXT = 90

# Für Seiten ohne eigene <dl>-Gestaltung (Alta Via, Alpencross); wie „Auf einen Blick“ bei Madagaskar
CSS = """<style data-steckbrief="1">
dl.steckbrief { display: grid; grid-template-columns: minmax(8rem, 12rem) 1fr; gap: .55rem 1.2rem; margin: 1rem 0; line-height: 1.5; }
dl.steckbrief dt { font-weight: 600; } dl.steckbrief dd { margin: 0; min-width: 0; }
dl.steckbrief .meta { color: var(--muted, #6b6b66); }
@media (max-width: 560px) { dl.steckbrief { grid-template-columns: 1fr; gap: .1rem; } dl.steckbrief dd { margin-bottom: .7rem; } }
</style>
"""

TABELLE = r'<table[^>]*>.*?</table>'
MIT_HUELLE = re.compile(r'<div class="(?:tw|table-scroll)">\s*(' + TABELLE + r')\s*</div>|(' + TABELLE + ')', re.S)


def _zellen(zeile):
    return [z.strip() for z in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', zeile, re.S)]


def _text(z):
    return html.unescape(re.sub(r'<[^>]+>', '', z)).strip()


def _ohne_fett(z):
    m = re.fullmatch(r'<strong>(.*)</strong>', z, re.S)
    return m.group(1) if m else z


def textlastig(tabelle):
    if re.search(r'<table[^>]*class="[^"]*\btwo\b', tabelle):
        return True
    kopf = re.search(r'<thead>(.*?)</thead>', tabelle, re.S)
    if kopf and not any(_text(z) for z in _zellen(kopf.group(1))):
        return True
    koerper = re.search(r'<tbody>(.*?)</tbody>', tabelle, re.S)
    zeilen = [_zellen(r) for r in re.findall(r'<tr[^>]*>(.*?)</tr>', koerper.group(1) if koerper else '', re.S)]
    letzte = [_text(z[-1]) for z in zeilen if len(z) >= 2]
    return bool(letzte) and sum(map(len, letzte)) / len(letzte) >= MIN_TEXT


def als_liste(tabelle, klasse=''):
    koerper = re.search(r'<tbody>(.*?)</tbody>', tabelle, re.S)
    zeilen = [_zellen(r) for r in re.findall(r'<tr[^>]*>(.*?)</tr>', koerper.group(1) if koerper else tabelle, re.S)]
    teile = []
    for z in zeilen:
        if not z:
            continue
        eintrag, mitte, text = _ohne_fett(z[0]), z[1:-1], (z[-1] if len(z) > 1 else '')
        meta = ' · '.join(m for m in mitte if _text(m) not in ('', '–'))
        dd = ''
        if meta:
            dd = f'<span class="meta">{meta}</span>' + ('<br>' if _text(text) else '')
        if _text(text) or '<button' in text:
            dd += text
        teile.append(f'  <dt>{eintrag}</dt>' + (f'<dd>{dd}</dd>' if dd else ''))
    k = f' class="{klasse}"' if klasse else ''
    return f'<dl{k}>\n' + '\n'.join(teile) + '\n</dl>'


def umwandeln(s, klasse=''):
    """Wandelt alle textlastigen Tabellen in s um; gibt (s, Anzahl) zurück."""
    n = 0

    def ersetzen(m):
        nonlocal n
        tabelle = m.group(1) or m.group(2)
        if not textlastig(tabelle):
            return m.group(0)
        n += 1
        return als_liste(tabelle, klasse)

    s = MIT_HUELLE.sub(ersetzen, s)
    if n and klasse == 'steckbrief' and 'data-steckbrief="1"' not in s:
        s = s.replace('</head>', CSS + '</head>', 1)
    return s, n


def datei(pfad, klasse=''):
    s = pfad.read_text(encoding='utf-8')
    neu, n = umwandeln(s, klasse)
    if n:
        pfad.write_text(neu, encoding='utf-8')
        print(f'✓ {pfad.relative_to(ROOT)}: {n} Tabelle(n) als Text')
    return n


def alle():
    datei(ROOT / 'public' / 'alta-via-2' / 'zahlen-fakten' / 'index.html', 'steckbrief')
    for p in sorted((ROOT / 'public' / 'madagaskar').glob('**/index.html')):
        datei(p)  # Madagaskar-Seiten haben bereits eine <dl>-Gestaltung


if __name__ == '__main__':
    alle()
