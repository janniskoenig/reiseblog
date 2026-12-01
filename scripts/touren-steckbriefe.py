#!/usr/bin/env python3
"""Erzeugt die Kurzsteckbriefe für Touren ohne eigenen Bericht (Seiten unter /touren/<id>/).

Quellen (Export aus dem Artifact „Meine Touren“):
  scripts/daten/meine-touren-meta.json   – Name, Datum, Art, Region, km, Hm
  scripts/daten/meine-touren-tage.json   – Etappen je Tag (Bezeichnung, km, Hm, Zeit, Komoot-Tour-ID)
  scripts/daten/meine-touren-spuren.json – vereinfachte Spuren je Tag (ca. 72 Punkte)
  scripts/daten/touren-stichpunkte.json  – Stichpunkte für die Seite (aus Jannis' Notizen, bereinigt)

Ausgabe:
  src/data/touren-steckbriefe.json
  public/downloads/touren/<id>-tag<n>.gpx  (nur wenn GPX_ANBIETEN, vereinfachte Spur je Etappe)

Datenschutz: Für Etappen, die an einem Wildcamping-Platz enden, gibt es weder Komoot-Link noch GPX,
damit der Übernachtungsplatz nicht ablesbar ist (OHNE_LINKS).
Nach Änderungen auch scripts/touren-dashboard.py laufen lassen.
"""
import json
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / 'scripts/daten'
meta = json.loads((D / 'meine-touren-meta.json').read_text())
tage = json.loads((D / 'meine-touren-tage.json').read_text())
spuren = json.loads((D / 'meine-touren-spuren.json').read_text())
stich = json.loads((D / 'touren-stichpunkte.json').read_text())

# Touren mit eigenem Bericht bekommen keinen Steckbrief
MIT_BERICHT = {'madagaskar', 'dolomiten', 'alpencross'}
# Etappen-Index (ab 0), die an einem Wildcamping-Platz enden: keine Links
OHNE_LINKS = {'rhoen': {0, 1}, 'hersfeld': {0}}
# Etappen-Bezeichnungen, die für die Seite angepasst werden (Index: Text)
BEZEICHNUNG = {'hersfeld': {0: 'Bad Hersfeld → Vogelsberg'}}
# Zeilen ohne verwertbare Aufzeichnung weglassen (Index)
WEGLASSEN = {'wildspitze': {3}}
ART = {'h': 'Wandern', 'r': 'Rad', 's': 'Schnee'}
# GPX-Downloads aus. Die Spuren haben nur ca. 70 Punkte je Etappe und sind dadurch deutlich zu kurz
# (Jannis, 1.12.2026: ungenauer GPX bringt nichts). Exakte Spur gibt es über den Komoot-Link.
# Wieder einschalten nur mit Original-GPX aus Komoot.
GPX_ANBIETEN = False

gpx_dir = ROOT / 'public/downloads/touren'
gpx_dir.mkdir(parents=True, exist_ok=True)
for alt in gpx_dir.glob('*.gpx'):
    alt.unlink()


def gpx(name, punkte):
    pts = '\n'.join(f'   <trkpt lat="{p[0]:.5f}" lon="{p[1]:.5f}"/>' for p in punkte)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<gpx version="1.1" creator="Jannis Outdoor-Reisen" xmlns="http://www.topografix.com/GPX/1/1">\n'
            f' <metadata><name>{escape(name)}</name><desc>Vereinfachte Spur (ca. 70 Punkte), nicht zur Navigation geeignet.</desc></metadata>\n'
            f' <trk><name>{escape(name)}</name><trkseg>\n{pts}\n </trkseg></trk>\n</gpx>\n')


ausgabe = {}
for t in meta['T']:
    tid = t['id']
    if tid in MIT_BERICHT:
        continue
    etappen = []
    for i, e in enumerate(tage.get(tid, [])):
        if i in WEGLASSEN.get(tid, set()):
            continue
        links = i not in OHNE_LINKS.get(tid, set())
        name = BEZEICHNUNG.get(tid, {}).get(i, e['l'])
        datei = None
        spur = spuren.get(tid, [])[i] if i < len(spuren.get(tid, [])) else []
        if GPX_ANBIETEN and links and len(spur) > 1:
            datei = f'{tid}-tag{len(etappen) + 1}.gpx'
            (gpx_dir / datei).write_text(gpx(f"{t['name']}: {name}", spur))
        etappen.append({
            'datum': e['d'], 'name': name, 'art': ART.get(e['s'], ''),
            'km': e['km'], 'auf': e['up'], 'ab': e['dn'], 'stunden': e['h'] or None,
            'komoot': f"https://www.komoot.com/tour/{e['id']}" if links and e['id'] else None,
            'gpx': f'/downloads/touren/{datei}' if datei else None,
        })
    ausgabe[tid] = {'stichpunkte': stich.get(tid, []), 'etappen': etappen}

(ROOT / 'src/data/touren-steckbriefe.json').write_text(json.dumps(ausgabe, ensure_ascii=False, indent=1) + '\n')
print(len(ausgabe), 'Steckbriefe,', len(list(gpx_dir.glob('*.gpx'))), 'GPX-Dateien')
