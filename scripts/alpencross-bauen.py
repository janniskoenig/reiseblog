#!/usr/bin/env python3
"""Baut das Gerüst für den MTB-Alpencross (1.–10. August 2026) im Alta-Via-Stil:

  /mtb-alpencross/                Bericht (Karte + Tag für Tag, Texte und Fotos folgen)
  /mtb-alpencross/zahlen-fakten/  Zahlen & Fakten (Etappen, Unterkünfte, Einkehr)

Quellen (nur Jannis' eigene Daten, nichts geschätzt):
- scripts/daten/alpencross-track.json       Track je Tag aus den vollständigen GPX-Dateien (Second Brain,
                                            raw/reisen/AlpenCross-Albrecht-2026-GPX), Douglas-Peucker 12 m
- scripts/daten/alpencross-hoechste-punkte.json  höchster Punkt je Tag aus denselben GPX-Dateien
- scripts/daten/alpencross-hoehenprofil.json Höhenprofil je Tag ([km, h0, h1, …], 90 Stützstellen)
- Jannis' Notizen (Second Brain, AlpenCross-Albrecht-Erfahrungsbericht-2026.md) für die Texte
- ETAPPEN unten: Distanz, Höhenmeter, Fahrzeit aus den Komoot-Aufzeichnungen (Artifact „Meine Touren“)

Layout, CSS und Story-/Lightbox-Skript kommen 1:1 aus public/alta-via-2/index.html, damit beide
Berichte gleich aussehen. Wenn sich dort etwas ändert, dieses Skript einfach erneut ausführen.

Offene Angaben stehen als sichtbare Platzhalter (Klasse .luecke) auf der Seite und in OFFEN.

Aufruf: python3 scripts/alpencross-bauen.py
"""
import html, json, re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SLUG = 'mtb-alpencross'
SITE = 'https://reiseblog-dln.pages.dev'
PFAD_BERICHT, PFAD_FAKTEN = f'/{SLUG}/', f'/{SLUG}/zahlen-fakten/'
VORLAGE = ROOT / 'public' / 'alta-via-2' / 'index.html'
TRACK = json.loads((ROOT / 'scripts' / 'daten' / 'alpencross-track.json').read_text())
PROFIL = json.loads((ROOT / 'scripts' / 'daten' / 'alpencross-hoehenprofil.json').read_text())
HOECHSTE = json.loads((ROOT / 'scripts' / 'daten' / 'alpencross-hoechste-punkte.json').read_text())
THUNDERFOREST_KEY = 'c4727ce21bbf4fbd8633df99582a9e88'
KARTENSTIL = 'landscape'
# Solange Texte und Fotos fehlen: nicht von Suchmaschinen indexieren lassen
ENTWURF = True

TITEL = 'MTB-Alpencross: In acht Etappen vom Allgäu an den Gardasee'
BESCHREIBUNG = ('Mit dem Mountainbike in acht Etappen von Füssen über Landeck, das Münstertal und '
                'Madonna di Campiglio bis nach Torbole am Gardasee. Reisebericht mit Karte.')

# Tag, Datum, von, nach, km, +Hm, −Hm, Fahrzeit (h, Komoot-Aufzeichnung)
ETAPPEN = [
    (1, '01.08.', 'Füssen', 'Heiterwang', 33.8, 712, 525, 3.73),
    (2, '02.08.', 'Heiterwang', 'Landeck', 64.4, 1266, 1331, 6.28),
    (3, '03.08.', 'Landeck', 'Bodenalpe', 45.6, 1516, 636, 5.77),
    (4, '04.08.', 'Bodenalpe', 'Tschierv (Münstertal)', 64.5, 1991, 2130, 9.35),
    (5, '05.08.', 'Tschierv', 'Val di Rezzalo', 73.4, 1726, 1543, 7.95),
    (6, '06.08.', 'Val di Rezzalo', 'Pezzo', 25.8, 929, 1237, 4.38),
    (7, '07.08.', 'Pezzo', 'Madonna di Campiglio', 65.5, 2026, 2090, 8.87),
    (8, '08.08.', 'Madonna di Campiglio', 'Torbole (Gardasee)', 64.2, 1160, 2606, 8.17),
]
# Komoot-Aufzeichnungen je Tag (Tour-IDs aus dem Artifact „Meine Touren“); Tag 4 und 7 dort ohne ID
KOMOOT = {1: '3161285163', 2: '3164153571', 3: '3166969400', 5: '3173497292', 6: '3175135411',
          8: '3181782049', 10: '3187322933'}
# Tage ohne Komoot-Tour: GPX zum Download (ohne Zeitstempel, auf ~10 m ausgedünnt; Wunsch Jannis 30.11.2026)
GPX_DOWNLOAD = {4: '/downloads/mtb-alpencross/mtb-alpencross-tag4.gpx', 7: '/downloads/mtb-alpencross/mtb-alpencross-tag7.gpx'}
def komoot_url(tag):
    return f'https://www.komoot.com/tour/{KOMOOT[tag]}' if tag in KOMOOT else ''
RUECKFAHRT = (10, '10.08.', 'Torbole', 'Bahnhof Rovereto', 22.2, 271, 146, 2.57)

# Übernachtungen: Name wie in Jannis' Stichpunkten; Lage = Etappenende im Track
UNTERKUENFTE = [
    dict(tag=1, name='Pension Posthansel', ort='Heiterwang'),
    dict(tag=2, name='Klostergut Kronburg', ort='bei Landeck', hinweis='Sehr gutes Abendessen und Frühstücksbuffet, komfortables Zimmer'),
    dict(tag=3, name='Bodenalpe', ort='', hinweis='Komfortabel, Wäsche waschen und trocknen möglich'),
    dict(tag=4, name='Al Rom', ort='Tschierv, Münstertal', hinweis='Fahrradfreundlich und komfortabel, Schweizer Preise'),
    dict(tag=5, name='La Baita', ort='Val di Rezzalo', hinweis='Entlegen und idyllisch, leidenschaftlicher Hüttenwirt, wenige Gäste; Mirabellen zur Begrüßung, Steinpilzrisotto'),
    dict(tag=6, name='Ristorante Da Giusy', ort='Pezzo', hinweis='Einzige Unterkunft im Dorf, sehr herzlich; mittags Pizza, abends lokale traditionelle Gerichte'),
    dict(tag=7, name='Vallesinella', ort='Madonna di Campiglio', hinweis='Modern und komfortabel, Blick auf die Brenta; viel Betrieb, Essen mittelmäßig'),
    dict(tag=8, name='Eco Hotel Garnì Bonapace', ort='Torbole', naechte='Tag 8 und 9'),
]
# Einkehrmöglichkeiten unterwegs (graue Tasse): erst eintragen, wenn Jannis sie bestätigt hat.
# Format wie Alta Via: dict(name=…, elev='… m', day='Tag N', lat=…, lon=…, info='…', img='', imgAlt='')
# Einkehr unterwegs (Jannis 29.11.2026), Lage = Pause im GPS-Track (Stillstand ≥ 10 min), Zeit MESZ
EINKEHR = [
    dict(day='Tag 3', name='Supermarkt in Ischgl', lat=47.01378, lon=10.29458, elev='ca. 1.360 m', info='Pause gegen 12:40 Uhr'),
    dict(day='Tag 4', name='Eiscafé und Bäckerei in Scuol', lat=46.79572, lon=10.29581, elev='ca. 1.250 m', info='Mittagspause gegen 12:40 Uhr'),
    dict(day='Tag 5', name='Café am ersten italienischen See (Valle di Fraele)', lat=46.53639, lon=10.25877, elev='ca. 1.970 m', info='Espresso und Dolci zur Mittagszeit'),
    dict(day='Tag 6', name='Passo di Gavia', lat=46.34352, lon=10.48738, elev='ca. 2.620 m', info='Espresso und Kuchen am Pass'),
    dict(day='Tag 7', name='Bäckerei und Supermarkt in Dimaro (Val di Sole)', lat=46.32590, lon=10.87110, elev='ca. 780 m', info='Pause vor dem Anstieg nach Madonna di Campiglio'),
    dict(day='Tag 8', name='Supermarkt in Ponte Arche (Comano Terme)', lat=46.03318, lon=10.87008, elev='ca. 410 m', info='Kurz vor dem Gardasee'),
]

# Texte nur aus Jannis' Notizen (Second Brain: Erfahrungsbericht + Antworten vom 17.11. und 26.11.2026).
# Nichts ergänzen, was dort nicht steht; Lücken bleiben Platzhalter.
EINLEITUNG = ('Mein erster Alpencross, zusammen mit meinem Freund Kai: acht Etappen mit dem Mountainbike von Füssen an '
              'den Gardasee, angelehnt an die Albrecht-Route, durch Deutschland, Österreich, die Schweiz und Italien. Eine '
              'Route mit ständig wechselnder Landschaft, hoch und runter, zwischen Genuss und Herausforderung – und am Ende '
              'wäre ich gerne noch weitergefahren.')
TEXTE = {
    # Nach Jannis' Antworten im Interview (28./29.11.2026); Fassung vom 29.11. abends, flüssiger formuliert
    1: ['Die Anreise mit dem Zug nach Füssen hat geklappt – die erste Erleichterung, denn bei der Bahn weiß man ja nie. '
        'Erst um kurz vor drei am Nachmittag saßen wir endlich auf den Rädern. Die erste Etappe hatten wir deshalb von '
        'vornherein auf zwei Tage aufgeteilt.',
        'Kaum aus Füssen heraus, wartete schon der erste Anstieg: hinauf zum Schloss Neuschwanstein. Für mich war es das '
        'erste Mal dort, und es war entsprechend voll. Für den berühmten Blick von der Marienbrücke hätten wir anstehen '
        'müssen. Das war uns zu lang, wir wollten weiter.',
        'Dann der erste Trail: der Schützensteig hinunter in den Ammerwald, mit leicht glitschigen Wurzeln. Mit dem '
        'ungewohnten Gepäck am Rad fühlte ich mich noch unsicher und hoffte, dass es an den nächsten Tagen besser '
        'runterrollen würde.',
        'Am Plansee kam die verdiente Abkühlung. Das Baden im See war wunderschön, sogar Taucher waren unterwegs. Danach '
        'rollten wir auf dem Uferweg am Wasser entlang: idyllischer Flow, ohne Schwierigkeiten, einfach spaßig.',
        'Fünf Minuten vor Heiterwang setzte leichter Regen ein – egal, wir waren ja fast da. Der erste Tag war geschafft '
        'und eine gute Einstimmung auf die kommenden. Zur Belohnung gab es ein Weizen.'],
    2: ['Am Morgen lag leichter Nebel über dem Tal. Die Strecke war zunächst leicht hügelig, genau richtig zum Einrollen, '
        'Richtung Fernpass wurde sie naturnäher. Im Kopf hatten wir schon das Ziel des Tages: den Blindseetrail.',
        'Und der hielt, was wir uns von ihm versprochen hatten. Landschaftlich war er der Wahnsinn, mit tollen Ausblicken '
        'auf den See. Einzelne Stellen haben wir geschoben, aber das tat dem Spaß keinen Abbruch, und immer wieder haben '
        'wir angehalten, einfach um zu schauen.',
        'Bis ganz hinunter zum See sind wir nicht gefahren. Danach folgte das Kontrastprogramm: Auf dem Inntal-Radweg '
        'rollten wir durch ein industriell geprägtes Tal, reiner Transfer, auf dem wir Strecke gemacht haben.',
        'Zum Schluss wartete noch der Anstieg hinauf zum Klostergut Kronburg. Diesmal waren wir schneller als das Wetter: '
        'Zehn Minuten vor dem Gewitter kamen wir an, erleichtert und ziemlich zufrieden mit unserem Timing. Der Abend am '
        'Kloster war dann ein echter Genuss, mit einem sehr guten Abendessen.'],
    3: ['Der dritte Tag war eher ein Transfertag ohne großes Trail-Highlight. Gleich zu Beginn wartete aber ein kleiner '
        'Trail auf uns: der Singletrail Tobadill von Giggl durch den Wald hinunter nach Frödenegg. Ein Naturtrail, an den '
        'Seiten steil abfallend – alles fahrbar, aber nur langsam.',
        'Ischgl war im Sommer wie leergefegt, eine seltsame Atmosphäre für einen Ort, den man eher mit vollem '
        'Winterbetrieb verbindet. Nach einem Stopp im Supermarkt schraubten wir uns auf einer Asphaltstraße bergauf.',
        'Oben warteten Seen, doch für eine Pause blieb kaum Zeit, denn der Himmel kündigte Regen an. Die letzten 15 Minuten '
        'sind wir regelrecht gesprintet und kamen trotzdem triefnass an der Bodenalpe an. Umso mehr haben wir den Komfort '
        'dort genossen: trocknen, Wäsche waschen, durchatmen. Am nächsten Morgen starteten wir frisch und trocken.'],
    4: ['Der Highlight-Tag. Nach dem Frühstück rollten wir durch das Fimbatal: Der Weg schlängelte sich sanft durch eine '
        'tolle Landschaft, und Murmeltiere ließen sich blicken. Bis zur Heidelberger Hütte war es entspannt.',
        'Dann wurde es ernst. Der Anstieg zum Fimbapass hieß oft schieben und tragen, Schritt für Schritt nach oben.',
        'Oben die Belohnung: Der Fimbapass Trail ließ sich gut fahren, mit viel Schotter, und so langsam hatte ich mich '
        'wieder ans Bergabfahren gewöhnt. Für mich eines der Highlights der ganzen Tour.',
        'Nach einer Pause an einem Eiscafé mit Bäckerei in Scuol folgten wir einem Fluss durch die UNESCO-Biosfera '
        'Engiadina Val Müstair, zu der auch der Schweizerische Nationalpark gehört. Gegen Ende wurde es noch einmal richtig '
        'toll: flowige Singletrails, sogar im Anstieg, und wir fuhren regelrecht euphorisch durch die Landschaft. Die '
        'Begeisterung hat die Erschöpfung verdrängt, die 2.000 Höhenmeter fühlten sich nicht so an. Nur der letzte Trail '
        'war sehr steil. Im Al Rom in Tschierv kamen wir mit großem Hunger an, bei Schweizer Preisen. Dafür ist die '
        'Unterkunft komfortabel.'],
    5: ['Der Morgen begann mit einem starken Anstieg, auf dem viel los war, auch mit vielen E-Bikern. Es war heiß, und '
        'eine Pause am Fluss war eine willkommene Erfrischung.',
        'Oben öffnete sich eine weite Ebene im Hochtal. Dann über die Grenze nach Italien, und am ersten See gönnten wir '
        'uns in einem schönen Café Espresso und Dolci. Spätestens jetzt waren wir in Italien angekommen.',
        'Flott sausten wir die Serpentinen der Scale di Fraele hinunter. Ganz am Ende ließen sie sich über eine steile '
        'Schotterabfahrt abkürzen.',
        'Der Weg hinauf zur La Baita forderte uns noch einmal: sehr steil, teilweise wieder schieben, vorbei an kleinen '
        'verlassenen Dörfern. Am Ende wurde es idyllisch, mit Almen am Fluss vor der Hütte, alles naturbelassen.',
        'Die La Baita liegt entlegen und ist sehr persönlich, geführt von einem leidenschaftlichen Hüttenwirt. Zur '
        'Begrüßung gab es selbst gepflückte Mirabellen und seine eigene Holunderschorle. Am Abend waren wir nur fünf Gäste, '
        'alle mit dem Mountainbike unterwegs, und es gab Steinpilzrisotto. Nach der langen Etappe genau das Richtige – '
        'unsere erste italienische Hütte.'],
    6: ['Eigentlich war der Tag als Regenerationstag gedacht. Trotzdem starteten wir früh, denn es waren Gewitter '
        'angesagt. Zuerst führte der Weg hinauf zum Passo dell’Alpe (2.461 m), danach auf Asphalt zum Passo di Gavia, wo '
        'Rennradfahrer an uns vorbeizogen. Oben gab es Espresso und Kuchen.',
        'Hinunter nach Pezzo nahmen wir den Gallo Trail: sehr anspruchsvoll und an vielen Stellen verblockt. Hier war volle '
        'Konzentration gefragt.',
        'Schon mittags waren wir an unserer Unterkunft, dem Ristorante Da Giusy, der einzigen Unterkunft in dem schönen '
        'kleinen Dorf. Die Wirtsleute haben uns sehr herzlich aufgenommen. Mittags gab es Pizza, abends lokale, '
        'traditionelle Gerichte.',
        'Den Rest des Tages haben wir ruhig angehen lassen: Wäsche waschen und es uns nach zwei langen Etappen einfach gut '
        'gehen lassen.'],
    7: ['Von Pezzo aus ging es gleich bergauf, vorbei an einer Hütte und hinauf zur Forcellina di Montozzo. Die letzte '
        'Rampe hatte teilweise 30 % Steigung, selbst das Schieben war hier eine Herausforderung.',
        'Nach der Abfahrt vom Montozzo rollten wir durch das Val di Peio hinunter nach Cogolo und von dort auf dem gut '
        'ausgebauten Radweg durch das Val di Sole bis nach Dimaro. Eigentlich leicht bergab, aber wir hatten viel '
        'Gegenwind. In Dimaro machten wir Pause in einer Bäckerei und kauften im Supermarkt ein, bevor der zweite lange '
        'Anstieg hinauf Richtung Madonna di Campiglio begann.',
        'Am Nachmittag erreichten wir das Rifugio Vallesinella. Es ist sehr modern und komfortabel und Ausgangspunkt für '
        'Wanderungen in die Brenta, entsprechend viel war los, mit vielen Leuten und Bussen. Dafür hatten wir vom Zimmer '
        'und von der Terrasse einen sehr schönen Blick auf die Brenta. Das Essen war eher mittelmäßig.'],
    # Tag 8 nach Jannis' Antworten (29.11.2026, Interview)
    8: ['Vom Lago di Valagola stiegen wir hinauf zum Bregn de l’Ors, dem höchsten Punkt der Etappe, das letzte Stück '
        'schiebend. Oben fanden '
        'wir einen angenehmen Platz für Ruhe und eine Pause: ein letztes Mal den Tiefblick aus den Bergen genießen, und '
        'natürlich die Glocke läuten.',
        'Dann kam sehr viel Abfahrt, und mit jedem Höhenmeter wurde es wärmer und mediterraner: erst Apfelplantagen, '
        'dann Weinreben. Die Vorfreude auf das Eis am Gardasee wuchs. Nach dem Supermarkt in Ponte Arche führte der Weg am Lago di '
        'Tenno vorbei und über versteckte Wege noch einmal hinunter zum See.',
        'Irgendwann auf dem Weg hinunter ging Kais Bremse kaputt, Öl lief aus. Ein Glück, dass das hier passiert ist und '
        'nicht ein paar Stunden zuvor in den Bergen.',
        'Das Eis in Riva hatten wir uns verdient. Geschafft – und wir waren stolz. Zur Abkühlung gingen wir im See baden, '
        'natürlich mit Siegerfoto. Im Rückblick war die Natur in den vier Ländern sehr unterschiedlich, wir sind durch '
        'ganz verschiedene Klimazonen gefahren. Und dann der Gedanke: Schon vorbei? Wir wären gerne weitergefahren.',
        'Am Abend haben wir genossen, was wir uns verdient hatten: Aperol, Aperitivo und von der Terrasse der Blick auf '
        'den See.'],
    9: ['Am Tag davor hatten wir noch überlegt, eine weitere Tour zu fahren: Rund um den See gibt es viele Trails, und '
        'wann ist man schon mal mit dem eigenen Mountainbike in diesem Eldorado? Aber mit Kais kaputter Bremse ließen wir '
        'die Räder lieber stehen und machten es uns entspannt.',
        'Mit dem Bus ging es zum Lago di Ledro, das hat gut geklappt. Dort war es etwas ruhiger als am Gardasee. Am Abend '
        'war in der Ferne ein Waldbrand zu sehen.'],
    10: ['Der letzte Tag war keine richtige Etappe mehr, nur noch die Fahrt vom Gardasee zum Bahnhof in Rovereto. Die '
         'Strecke war gut ausgebaut und entspannt zu fahren.',
         'Von Rovereto ging es mit dem Fernverkehrszug samt Rad nach Hause. Auch die Rückfahrt hat geklappt, obwohl der '
         'Zug hoffnungslos überfüllt war.'],
}
GESAMTEINDRUCK = [
    'Für mich war es das erste Mal hochalpin mit dem Mountainbike, und es hat Spaß gemacht. Die Trails lagen insgesamt '
    'bei S1–S2, an einzelnen Stellen etwas darüber, und mit Gepäck war es etwas anspruchsvoller als gewohnt. Der Taunus '
    'und die Trails um Freiburg waren ein gutes Übungsterrain, sodass ich nicht überfordert war.',
    'Die Route bot viel Abwechslung: ständig wechselnde Landschaften, hoch und runter, Genuss und Herausforderung. Hin '
    'und wieder gab es einen Transfer und steile Stücke, aber insgesamt war alles gut zu fahren, nur wenige Stellen '
    'waren nicht fahrbar.',
    'Vor einigen Trails mussten wir schieben, und manche Stellen waren für mich zu anspruchsvoll. Wir sind '
    'aber eher vorsichtig gefahren und haben nichts riskiert. Pannen hatte ich keine – bei Kai ging '
    'auf den letzten Kilometern vor dem Gardasee die Bremse kaputt, zum Glück erst dort und nicht schon in den Bergen.',
    'Mit dem Wetter hatten wir Glück: An den ersten Tagen gab es etwas Regen, aber nichts Problematisches, und auch '
    'sonst hat alles gepasst. Anstrengend waren eher manche Anstiege auf Asphalt in der Sonne, wenn es keinen Schatten gab.',
    'Die Regeneration war super: Dank der Vorbereitung konnte ich alles gut genießen, war nie so richtig k.o. '
    'und hatte auch nach langen Fahrtagen noch Kraftpuffer.',
    'Zum Gepäck: Die Kombination aus einem Cyclite-Touring-Rucksack (23 l) und der Cyclite-Lenkerrolle war '
    'super und stabil.',
]
FAZIT = 'Eine tolle Tour und Erfahrung mit schönen Trails. Ich wäre gerne noch weitergefahren.'

# Offene Fragen (erscheinen unten in Zahlen & Fakten unter „Noch zu ergänzen“)
OFFEN = [
]

# --------------------------------------------------------------------------- Fotos
# Auswahl und Bildunterschriften von Jannis (28.11.2026), je Tag in Aufnahme-Reihenfolge.
# Zweite Auswahl (28.11. abends): bearbeitete iPhone-Fassungen. Foto 44fb5825 mit der Wirtin: von Jannis freigegeben.
# Dateien: bilder-original/mtb-alpencross/ (nicht im Repo) → npm run bilder → public/bilder/mtb-alpencross/
# (verkleinert, ohne EXIF/GPS). „geteilt-…“ = von Kai geteilte Fotos. Kai ist mit erkennbaren Fotos einverstanden.
# Eintrag: (Datei, Bildunterschrift, Absatz) – Absatz = Index in TEXTE[tag], der neben diesem Foto steht.
# Das erste Foto eines Tages trägt immer die Tagesüberschrift.
BILD = f'/bilder/{SLUG}/'
TITELBILD = ('geteilt-1703fca4', 'Angekommen im Gardasee')
FOTOS = {
    # Reihenfolge je Tag nach Aufnahme (iPhone-Nummern; geteilte Fotos nach Inhalt eingeordnet).
    # ('#reihe', n, None) setzt die n-te Bildreihe aus REIHEN[tag] an diese Stelle, ('#clip', None, None) den Clip.
    1: [('geteilt-646806dd', 'Start am Bahnhof Füssen', 0),
        ('img-4141', 'Schloss Neuschwanstein mit der Marienbrücke', 1),
        ('img-4147', 'Erste Pause am Plansee', 2),
        ('#reihe', 0, None),
        ('img-4170', 'Auf dem Uferweg am Plansee', 3),
        ('img-4171', 'Uferweg über dem türkisen Plansee', None),
        ('img-4177', 'Auf dem Uferweg am Plansee', 4)],
    2: [('img-4208', 'Morgennebel auf dem Weg Richtung Ehrwald', 0),
        ('#clip', None, None),
        ('img-4216', 'Die Zugspitze von der Alm aus', None),
        ('img-4217', 'Einstieg in den Blindseetrail', 1),
        ('#reihe', 0, None),
        ('img-4230', 'Auf dem Blindseetrail', (2, 3)),
        ('img-4262', 'Feierabend nach der Etappe', None)],
    3: [('img-4264', 'Morgen am Klostergut Kronburg', 0),
        ('img-4268', 'Pause oberhalb des Paznauntals', None),
        ('img-4270', 'An der Trisanna im Paznaun', None),
        ('img-4272', 'Die Trisanna bei Ischgl', (1, 2))],
    4: [('img-4279', 'Morgens im Fimbatal', 0),
        ('#clip', None, None),
        ('img-4286', 'Schiebepassage kurz vor dem Fimbapass', 1),
        ('geteilt-285c211b', 'Am Fimbapass', None),
        ('img-4292', 'Abfahrt vom Fimbapass', 2),
        ('img-4293', 'Scuol mit der Kirche über dem Inn', 3),
        ('#reihe', 0, None)],
    5: [('img-4321', 'Bach auf dem Weg zum Döss Radond', 0),
        ('img-4336', 'Im Val Mora', 1),
        ('img-4347', 'Die Serpentinen der Scale di Fraele', 2),
        ('#reihe', 0, None),
        ('img-4358', 'Almsiedlung im Val di Rezzalo', 3),
        ('img-4368', 'Willkommen an der Hütte La Baita', 4),
        ('img-4378', 'Abendspaziergang an der Hütte La Baita', None),
        ('img-4390', 'Die Hütte La Baita am Abend', None)],
    6: [('geteilt-beef35bc', 'Am Passo di Gavia', 0),
        ('img-4399', 'See unterhalb des Passo di Gavia', 1),
        ('#reihe', 0, None),
        ('img-4406', 'Alm auf dem Weg nach Pezzo', None),
        ('img-4410', 'Mittagspause in Pezzo', 2),
        ('geteilt-44fb5825', 'Mit der Wirtin unserer Unterkunft in Pezzo', None),
        ('geteilt-07575dc2', 'Aperitif am Abend in Pezzo', 3)],
    7: [('img-4425', 'Rückblick ins Tal oberhalb von Pezzo', None),
        ('img-4426', 'Auf dem Weg zur Forcellina di Montozzo', 0),
        ('geteilt-ce4ba2a3', 'An der Forcellina di Montozzo', None),
        ('img-4431', 'Steinmänner am Montozzo', None),
        ('#reihe', 0, None),
        ('img-4442', 'Erster Blick auf die Brenta', 1),
        ('img-4443', 'Hinweis auf Braunbären', None),
        ('img-4453', 'Das Rifugio Vallesinella', 2),
        ('img-4466', 'Abend am Rifugio Vallesinella', None),
        ('geteilt-1f369e19', 'Feierabendbier am Rifugio Vallesinella', None)],
    8: [('img-4477', 'Wasserfall bei Vallesinella', None),
        ('img-4478', 'Morgens in den Brenta-Dolomiten', None),
        ('img-4487', 'Pause am Lago di Valagola', None),
        ('img-4497', 'Schiebestück kurz vor dem höchsten Punkt der Etappe', 0),
        ('img-4513', 'Lago di Tenno', 1),
        ('img-4517', 'Erster Blick auf den Gardasee', 2),
        ('#reihe', 0, None),
        ('geteilt-1703fca4', 'Angekommen im Gardasee', 3),
        ('img-4536', 'Abend mit Blick auf den Gardasee', 4)],
}
# Bildreihen am Ende eines Tages (Bestauswahl v2, Jannis 28.11.: „Mache ggf Collagen“): (Titel, [(Datei, eigene Unterschrift oder None)]).
# Eigene Unterschriften nur, wo Jannis eine geschrieben hat; sonst gilt der Reihentitel.
REIHEN = {
    1: [('Am Plansee', [('img-4152', 'Am Ufer des Plansees'), ('img-4155', 'Rast am Plansee'), ('img-4161', 'Am Plansee')])],
    2: [('Auf dem Blindseetrail', [('img-4221', 'Auf dem Blindseetrail'), ('img-4224', 'Blick vom Blindseetrail auf den Blindsee'),
                                  ('img-4225', 'Abfahrt auf dem Blindseetrail'), ('img-4227', None)])],
    4: [('Im Val S-charl', [('img-4298', None), ('img-4299', None), ('img-4301', None)])],
    5: [('Im Val di Rezzalo', [('img-4357', 'Im Val di Rezzalo'), ('img-4359', 'Weg durchs Val di Rezzalo')])],
    6: [('Trail hinunter Richtung Pezzo', [('img-4403', None), ('img-4404', None), ('geteilt-3f14a706', None)])],
    7: [('Abfahrt zum Stausee', [('img-4432', 'Abfahrt mit Blick auf den Stausee'),
                                 ('img-4435', 'Trail hinunter zum Stausee'), ('img-4438', 'Trail im Lärchenwald')])],
    8: [('Ankunft in Riva del Garda', [('img-4524', 'Angekommen: am Hafen von Riva del Garda'), ('img-4526', 'Eis zur Ankunft in Riva del Garda')]),
        ],
}
# Kurze Videoclips ohne Ton (vom Foto-Thread aufbereitet, ohne Metadaten), am Ende des Tages
CLIPS = {
    2: ('clip-tag2-morgen', 'Morgens bei Ehrwald, im Hintergrund die Zugspitze'),
    4: ('clip-tag4-fimbatal', 'Auf dem Schotterweg durchs Fimbatal'),
}
# Unterkunft auf der Karte → Foto (nur wo eins von der Unterkunft dabei ist)
UNTERKUNFT_FOTO = {2: 'img-4264', 5: 'img-4390', 7: 'img-4466'}

def bild(name):
    return f'{BILD}{name}.jpg'

def art(name):
    w, h = Image.open(ROOT / 'public' / bild(name).lstrip('/')).size
    return 'hoch' if w / h < 0.95 else 'quer'  # Quadratisch läuft wie Querformat (ganz sichtbar)

# ---------------------------------------------------------------------------

def zahl(x, nachkomma=1):
    return f'{x:.{nachkomma}f}'.replace('.', ',')

def tsd(n):
    return f'{n:,}'.replace(',', '.')

def fahrzeit(h):
    m = round(h * 60)
    return f'{m // 60}:{m % 60:02d} h'

# Höchster Punkt je Tag: Name nur, wo GPS-Hochpunkt und Quelle zusammenpassen
# (bergwelten.com Albrechtroute-Etappen 3–6, tirol.at „Fimbapass … knapp über 2.600 m“)
PAESSE = {4: 'Fimbapass (2.608 m)', 5: 'Döss Radond (2.240 m)', 6: 'Passo di Gavia (2.621 m)',
          7: 'Forcellina di Montozzo (2.613 m)', 8: 'Bregn de l’Ors (ca. 1.840 m)'}

def hoechster(tag):
    return round(HOECHSTE[tag - 1], -1)

def ende_hoehe(tag):
    return round(PROFIL[tag - 1][-1], -1)

def esc(s):
    return html.escape(s, quote=True)

def hm_svg():
    return '<svg class="ic" viewBox="0 0 24 24" fill="currentColor"><path d="M3 20 L9 8 L13 14 L16 9 L21 20 Z"/></svg>'

vorlage = VORLAGE.read_text(encoding='utf-8')
STILE = re.findall(r'<style>.*?</style>', vorlage, flags=re.S)
assert len(STILE) == 2, 'Alta-Via-Vorlage: zwei <style>-Blöcke erwartet'
SKRIPTE = re.findall(r'<script>(.*?)</script>', vorlage, flags=re.S)
STORY_JS = SKRIPTE[1]
assert 'lightbox-overlay' in STORY_JS and 'routemap-leaflet' in STORY_JS
# Kartenteil der Vorlage abschneiden, die Karte baut dieses Skript selbst
STORY_JS = STORY_JS[:STORY_JS.index('  // interactive route map')] + '})();\n'

def _ersetze(js, alt, neu):
    if neu in js:  # Vorlage hat es schon (Alta-Via-Fotos eingebaut)
        return js
    assert js.count(alt) == 1, alt[:60]
    return js.replace(alt, neu)
# Am Handy bleibt bei Hochformat-Abschnitten das Querformat im Streifen (data-unit-mobil)
STORY_JS = _ersetze(STORY_JS, '      var unit = activeSection.getAttribute("data-unit");\n',
    '      var unit = (window.innerWidth < 800 && activeSection.getAttribute("data-unit-mobil")) || activeSection.getAttribute("data-unit");\n')
# Streifen-Unterschrift = Unterschrift des aktiven Bildes
STORY_JS = _ersetze(STORY_JS, '        var capText = activeSection.getAttribute("data-caption");\n',
    '        var aktivBild = story.querySelector(\'.story-img[data-unit="\' + unit + \'"]\');\n'
    '        var capText = aktivBild ? aktivBild.getAttribute("alt") : activeSection.getAttribute("data-caption");\n')
# Lightbox zeigt die Bildunterschrift
STORY_JS = _ersetze(STORY_JS, "overlay.innerHTML = '<img loading=\"lazy\" class=\"lightbox-full\">';",
    "overlay.innerHTML = '<img loading=\"lazy\" class=\"lightbox-full\"><div class=\"lightbox-bu\"></div>';")
STORY_JS = _ersetze(STORY_JS, '      full.src = img.tagName === "IMG" ? img.src : img.getAttribute("data-full");\n',
    '      full.src = img.tagName === "IMG" ? img.src : img.getAttribute("data-full");\n'
    '      overlay.querySelector(".lightbox-bu").textContent = img.getAttribute("alt") || "";\n')
STORY_JS = _ersetze(STORY_JS, '      if (best) { full.src = best.src; overlay.classList.add("open"); }',
    '      if (best) { full.src = best.src; overlay.querySelector(".lightbox-bu").textContent = best.getAttribute("alt") || ""; overlay.classList.add("open"); }')

ZUSATZ_CSS = """<style>
.luecke{border:1.5px dashed #c98a4b;background:rgba(217,72,15,.05);color:inherit;padding:.7rem .9rem;border-radius:8px;font-size:.93rem;margin:.8rem 0}
.luecke strong{color:#b5651d}
.luecke ul{margin:.4rem 0 0;padding-left:1.2rem}
.luecke li{margin:.2rem 0}
td .luecke{margin:0;padding:.3rem .5rem;font-size:.88rem;white-space:normal}
.factstable td{white-space:normal}
.etappe-zahlen{display:flex;flex-wrap:wrap;gap:.3rem 1rem;font-size:.9rem;color:var(--muted,#6b6b66);margin:.2rem 0 .6rem}
.etappe-zahlen span{white-space:nowrap}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .luecke{border-color:#a8703c;background:rgba(224,151,90,.08)}}
:root[data-theme="dark"] .luecke{border-color:#a8703c;background:rgba(224,151,90,.08)}
/* Fotos: Hoch-/Querformat je Gerät (wie Alta Via) */
.story-media.lightbox-container { cursor: zoom-in; }
.story-img.quer { object-fit: cover; }
.story-img.hoch { object-fit: contain; background: #000; }
@media (max-width: 799px) { .tagstory .story-media { height: 40vh; } }
@media (min-width: 800px) {
  .story-img.hoch { object-fit: cover; }
  .story-img.quer { object-fit: contain; background: #000; }
}
.tagstory .story-section.pic { min-height: 55vh; }
.tagstory .story-section:last-child { padding-bottom: 8vh; }
figure.foto { margin: 0; }
.bu-unter { margin: .45rem 0 0; font-size: .82rem; line-height: 1.45; color: var(--muted); text-align: left; }
.bu-drauf { position: absolute; left: 0; right: 0; bottom: 0; padding: 1.6rem .8rem .55rem; color: #fff;
  font-size: .78rem; line-height: 1.4; background: linear-gradient(transparent, rgba(0,0,0,.6));
  text-shadow: 0 1px 3px rgba(0,0,0,.6); pointer-events: none; }
.lightbox-overlay { flex-direction: column; gap: .6rem; }
.lightbox-full { max-height: calc(100% - 3rem); }
.lightbox-bu { color: #ddd; font-size: .85rem; text-align: center; max-width: 40rem; }
/* Hochformat am Handy (Wunsch Jannis 28.11.2026): nicht im Streifen, sondern als Vollbild, das stehen bleibt;
   nur der Textkasten scrollt darüber. Am Desktop bleibt es in der linken Spalte. */
.vollbild, .vollbild-luft { display: none; }
@media (max-width: 799px) {
  .tagstory .story-img.hoch { display: none; }
  .tagstory.nurhoch .story-media { display: none; }
  .tagstory .story-section.hochbild { position: relative; z-index: 4; padding: 0; background: #000; min-height: 0; }
  .hochbild .vollbild { display: block; position: -webkit-sticky; position: sticky; top: 0; height: 100vh; height: 100svh; margin: 0; }
  .hochbild .vollbild img { display: block; width: 100%; height: 100%; object-fit: cover; cursor: zoom-in; }
  .hochbild .vollbild .bu-drauf { padding-bottom: max(.8rem, env(safe-area-inset-bottom, 0px)); }
  .hochbild .vollbild-text { position: relative; margin: 0 1rem; padding: 1.1rem 1.25rem 1.2rem;
    background: rgba(18,17,15,.78); -webkit-backdrop-filter: blur(5px); backdrop-filter: blur(5px);
    border-radius: 12px; color: #f3f1ec; }
  .hochbild .vollbild-luft { display: block; height: 55vh; height: 55svh; }
  .story-section.pic.hochbild .vollbild-luft { height: 35vh; height: 35svh; }
  .hochbild .vollbild-text h3 { color: #f2b47a; }
  .hochbild .vollbild-text p, .hochbild .vollbild-text .etappe-zahlen { color: #f3f1ec; }
  .hochbild .vollbild-text > :last-child { margin-bottom: 0; }
}
/* Titelbild im Hochformat: Desktop Foto neben Titel und Einleitung, Handy Foto als Vollbild, Titel darunter */
.hero-hoch { max-width: 64rem; padding: 1.5rem 1.5rem 2rem; display: grid; gap: 1rem 2.5rem; align-items: center; }
.hero-hoch .hero-img { display: block; width: 100%; height: auto; max-height: none; aspect-ratio: var(--ar); object-fit: cover; margin: 0; cursor: zoom-in; }
.hero-hoch .posttitle { padding: 0; margin: 0 0 1rem; max-width: none; }
@media (min-width: 800px) {
  .hero-hoch { grid-template-columns: minmax(0, 5fr) minmax(0, 6fr); }
  .hero-hoch .hero-img { max-height: 85vh; border-radius: 10px; }
}
@media (max-width: 799px) {
  .hero-hoch { padding: 0 0 1.5rem; }
  .hero-hoch .hero-img { border-radius: 0; max-height: 100svh; }
  .hero-hoch .bu-unter { padding: 0 1.5rem; }
  .hero-hoch .hero-inner { padding: 1rem 1.5rem 0; }
}
.bildreihe { margin: 0; background: #000; display: block; padding: 0; }
.bildreihe .reihe { display: flex; flex-wrap: wrap; gap: .4rem; padding: .4rem; justify-content: center; }
.bildreihe .reihe figure { position: relative; margin: 0; min-width: 0; flex-grow: var(--ar); flex-basis: calc(var(--ar) * 9rem); }
/* einzelne Bilder nicht riesig werden lassen: höchstens 85 % der Bildschirmhöhe */
.bildreihe .reihe figure { max-width: calc(var(--ar) * 85vh); }
@media (min-width: 800px) { .bildreihe .reihe figure { flex-basis: calc(var(--ar) * 15rem); } }
.bildreihe .reihe img { display: block; width: 100%; height: auto; aspect-ratio: var(--ar); object-fit: cover; cursor: zoom-in; }
.bildreihe > figcaption, .clip figcaption { color: #ddd; font-size: .8rem; padding: .1rem 1rem .7rem; }
.clip { margin: 0; background: #000; text-align: center; padding-top: .4rem; }
.clip video { display: inline-block; max-width: 100%; max-height: 80vh; max-height: 80svh; height: auto; }
.leaflet-popup-content .huette-img { display: block; width: 100%; height: 110px; object-fit: cover; border-radius: 6px; margin-bottom: .4rem; }
</style>"""

KOPF_CSS = """
.blog-bar{display:flex;justify-content:space-between;align-items:center;gap:1rem;max-width:52rem;margin:0 auto;
 padding:max(.9rem,env(safe-area-inset-top,0px)) 1.5rem .9rem;font:600 .9rem/1.2 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
.blog-bar a{color:var(--muted,#6b6b66);text-decoration:none}
.blog-bar a:hover{text-decoration:underline}
.blog-bar span{display:flex;gap:1rem}
.blog-foot{padding:2rem 1.5rem 2.5rem;text-align:center;font:.85rem/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;color:var(--muted,#6b6b66)}
.blog-foot a{color:inherit}
"""

def kopf(titel, beschreibung, pfad, mit_karte):
    t, d = esc(titel), esc(beschreibung)
    leaflet = '<script src="/vendor/leaflet-1.9.4.js"></script>' if mit_karte else ''
    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{t} · Reiseblog</title>
<meta name="description" content="{d}">
{'<meta name="robots" content="noindex">' + chr(10) if ENTWURF else ''}<link rel="canonical" href="{SITE}{pfad}">
<meta property="og:type" content="article">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>{KOPF_CSS}</style>
{''.join(STILE)}{ZUSATZ_CSS}{leaflet}
</head>
<body>

<nav class="blog-bar" aria-label="Blog"><a href="/">← Reiseblog</a><span><a href="{PFAD_BERICHT}">Bericht</a><a href="{PFAD_FAKTEN}">Zahlen &amp; Fakten</a></span></nav>
<article>
"""

FUSS = ('</article>\n<footer class="blog-foot"><a href="/">Reiseblog</a> · <a href="/impressum/">Impressum</a> · '
        '<a href="/datenschutz/">Datenschutz</a></footer>\n')

def luecke(text):
    return f'<div class="luecke"><strong>Platzhalter:</strong> {text}</div>'

# --------------------------------------------------------------------------- Karte

def stops():
    out = []
    for u in UNTERKUENFTE:
        lat, lon = TRACK[u['tag'] - 1][-1]
        name = u['name'] + (f", {u['ort']}" if u['ort'] else '')
        out.append(dict(name=name, elev=f"ca. {tsd(ende_hoehe(u['tag']))} m", tag=u['tag'],
                        day=u.get('naechte', f"Tag {u['tag']}"), lat=lat, lon=lon,
                        img=bild(UNTERKUNFT_FOTO[u['tag']]) if u['tag'] in UNTERKUNFT_FOTO else '',
                        imgAlt=next((b for t in FOTOS.values() for n, b, _ in t if n == UNTERKUNFT_FOTO.get(u['tag'])), '')))
    return out

KARTE_JS = r"""
(function(){
  if (!window.L || !document.getElementById("routemap-leaflet")) return;
  var D = window.__alpencross;
  var map = L.map("routemap-leaflet", { scrollWheelZoom: false });
  window.addEventListener("resize", function(){ map.invalidateSize(); });
  window.addEventListener("load", function(){ map.invalidateSize(); });
  L.tileLayer("https://tile.thunderforest.com/__STIL__/{z}/{x}/{y}{r}.png?apikey=__KEY__", {
    maxZoom: 18,
    attribution: "Karten &copy; <a href=\"https://www.thunderforest.com\">Thunderforest</a>, Daten &copy; <a href=\"https://www.openstreetmap.org/copyright\">OpenStreetMap</a>-Mitwirkende"
  }).addTo(map);
  var HM = '__HMSVG__';
  var alle = [];
  D.segs.forEach(function(s){
    s.pts.forEach(function(p){ alle.push(p); });
    L.polyline(s.pts, { color: "#fff", weight: 9, opacity: 0.95, interactive: false }).addTo(map);
    var line = L.polyline(s.pts, { color: "#d9480f", weight: 4.5, opacity: 1 }).addTo(map);
    line.bindPopup('<div class="title">' + s.titel + '</div>' +
      '<div class="segstat"><span class="ic">↔</span>' + s.km + '</div>' +
      '<div class="segstat">' + HM + s.hm + '</div>' +
      '<a href="#tag' + s.tag + '">Tagesbeschreibung lesen →</a>' +
      (s.komoot ? '<br><a href="' + s.komoot + '" target="_blank" rel="noopener">Track in Komoot öffnen ↗</a>' : '') +
      (s.gpx ? '<br><a href="' + s.gpx + '" download>Track als GPX herunterladen ↓</a>' : ''), { maxWidth: 220 });
    line.on("mouseover", function(){ line.setStyle({ weight: 6 }); });
    line.on("mouseout", function(){ line.setStyle({ weight: 4.5 }); });
  });
  D.stops.forEach(function(s){
    var m = L.marker([s.lat, s.lon], { icon: L.divIcon({ className: "mk-haus",
      html: "<svg viewBox=\"0 0 24 24\" width=\"28\" height=\"28\"><path d=\"M12 2.5 1.8 11.2h3v10h14.4v-10h3z\" fill=\"#d9480f\" stroke=\"#fff\" stroke-width=\"1.6\" stroke-linejoin=\"round\"/><text x=\"12\" y=\"18.6\" text-anchor=\"middle\" font-size=\"9.5\" font-weight=\"700\" fill=\"#fff\" font-family=\"system-ui,sans-serif\">" + s.tag + "</text></svg>",
      iconSize: [28, 28], iconAnchor: [14, 20] }) }).addTo(map);
    m.bindPopup((s.img ? '<img class="huette-img" src="' + s.img + '" alt="' + s.imgAlt + '">' : '') +
      '<div class="title">Übernachtung · ' + s.day + '</div>' + s.name + ' (' + s.elev + ')', { maxWidth: 220 });
  });
  (D.geplant || []).forEach(function(g){
    var gl = L.polyline(g.pts, { color: '#6f6f6f', weight: 3.5, opacity: 0.9, dashArray: '6 7' }).addTo(map);
    gl.bindPopup(g.html, { maxWidth: 240 });
  });
  (D.einkehr || []).forEach(function(s){
    var m = L.marker([s.lat, s.lon], { icon: L.divIcon({ className: 'mk-einkehr', html: "<svg viewBox=\"0 0 24 24\" width=\"18\" height=\"18\"><circle cx=\"12\" cy=\"12\" r=\"11\" fill=\"#fff\" stroke=\"#8a8a8a\" stroke-width=\"1.2\"/><path d=\"M6.5 9h8.5v4.2a3.6 3.6 0 0 1-3.6 3.6h-1.3a3.6 3.6 0 0 1-3.6-3.6z M15 10h1.2a1.9 1.9 0 0 1 0 3.8H15\" fill=\"none\" stroke=\"#6f6f6f\" stroke-width=\"1.7\" stroke-linejoin=\"round\"/></svg>",
      iconSize: [18, 18], iconAnchor: [9, 9] }) }).addTo(map);
    m.bindPopup((s.img ? '<img class="huette-img" src="' + s.img + '" alt="' + s.imgAlt + '">' : '') +
      '<div class="title">Einkehrmöglichkeit · ' + s.day + '</div>' + s.name + (s.elev ? ' (' + s.elev + ')' : '') + (s.info ? '<br><small>' + s.info + '</small>' : ''), { maxWidth: 220 });
  });
  var z = D.ziel;
  L.circleMarker(z.pt, { radius: 5, color: '#fff', weight: 2, fillColor: '#555', fillOpacity: 1 })
    .bindPopup('<div class="title">' + z.titel + '</div>' + z.text).addTo(map);
  map.fitBounds(alle, { padding: [20, 20] });
})();
""".replace('__STIL__', KARTENSTIL).replace('__KEY__', THUNDERFOREST_KEY).replace('__HMSVG__', hm_svg())

def karten_daten():
    sg = []
    for i, e in enumerate(ETAPPEN + [RUECKFAHRT]):
        tag, datum, von, nach, km, up, dn, h = e
        sg.append(dict(tag=tag, titel=f'Tag {tag}: {von} → {nach}', km=f'{zahl(km)} km',
                       hm=f'+{tsd(up)} / −{tsd(dn)} m', komoot=komoot_url(tag), gpx=GPX_DOWNLOAD.get(tag, ''), pts=TRACK[i]))
    return dict(segs=sg, stops=stops(), einkehr=EINKEHR, geplant=[],
                ziel=dict(pt=TRACK[8][-1], titel='Bahnhof Rovereto', text='Ende der Tour, Rückreise mit dem Zug'))

LEGENDE = """  <div class="legend">
    <span><svg viewBox="0 0 24 24" width="20" height="20"><path d="M12 2.5 1.8 11.2h3v10h14.4v-10h3z" fill="#d9480f" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/><text x="12" y="18.6" text-anchor="middle" font-size="9.5" font-weight="700" fill="#fff" font-family="system-ui,sans-serif">1</text></svg> Übernachtung</span>
    <span><svg viewBox="0 0 24 24" width="15" height="15"><circle cx="12" cy="12" r="11" fill="#fff" stroke="#8a8a8a" stroke-width="1.2"/><path d="M6.5 9h8.5v4.2a3.6 3.6 0 0 1-3.6 3.6h-1.3a3.6 3.6 0 0 1-3.6-3.6z M15 10h1.2a1.9 1.9 0 0 1 0 3.8H15" fill="none" stroke="#6f6f6f" stroke-width="1.7" stroke-linejoin="round"/></svg> Einkehr</span>
    <span><span class="bar"></span> Strecke antippen → Zahlen &amp; Tagesbeschreibung</span>
  </div>"""

# --------------------------------------------------------------------------- Bericht

def tag_story(tag, titel, zahlen_html, platzhalter_html=''):
    """Ein Tag in Aufnahme-Reihenfolge: Sticky-Storys (ein Abschnitt je Foto, Text neben dem in FOTOS genannten Foto),
    unterbrochen von Bildreihen und Clips an der Stelle, an der sie in FOTOS stehen."""
    eintraege, texte = FOTOS[tag], TEXTE.get(tag, [])
    def liste(a):  # Absatz: None, Index oder Tupel von Indizes
        return [] if a is None else list(a) if isinstance(a, tuple) else [a]
    genutzt = sorted(i for n, _, a in eintraege if not n.startswith('#') for i in liste(a))
    assert genutzt == list(range(len(texte))), f'Tag {tag}: Absätze {genutzt}, Texte {len(texte)}'
    out, block, k = '', [], 0
    def story(fotos, erste):
        nonlocal k
        arten = [art(n) for n, _, _ in fotos]
        units = [f't{tag}-{k + i}' for i in range(len(fotos))]
        k += len(fotos)
        def ersatz(i):  # Querformat für den Handy-Streifen neben einem Hochformat
            vor = [units[j] for j in range(i) if arten[j] == 'quer']
            nach = [units[j] for j in range(i + 1, len(fotos)) if arten[j] == 'quer']
            return (vor[-1:] or nach[:1] or [None])[0]
        imgs, secs = [], []
        for i, (name, bu, absatz) in enumerate(fotos):
            bu_ = esc(bu)
            imgs.append(f'<img class="story-img {arten[i]}{" active" if i == 0 else ""}" data-unit="{units[i]}" '
                        f'src="{bild(name)}" alt="{bu_}" loading="lazy">')
            inhalt = ''
            if i == 0 and erste:
                inhalt += f'<h3>{esc(titel)}</h3>{zahlen_html}'
            for a in liste(absatz):
                inhalt += '<p>' + esc(texte[a]) + '</p>'
            if i == 0 and erste:
                inhalt += platzhalter_html
            attr = (f' id="tag{tag}"' if i == 0 and erste else '') + f' data-unit="{units[i]}" data-caption="{bu_}"'
            cls = '' if inhalt else ' pic'
            if arten[i] == 'hoch':
                e = ersatz(i)
                if e:
                    attr += f' data-unit-mobil="{e}"'
                voll = (f'<figure class="vollbild"><img class="lightbox-img" src="{bild(name)}" alt="{bu_}" loading="lazy">'
                        f'<figcaption class="bu-drauf">{bu_}</figcaption></figure>')
                text_ = (f'<div class="vollbild-text">{inhalt}</div>' if inhalt else '') + '<div class="vollbild-luft"></div>'
                secs.append(f'<section class="story-section{cls} hochbild"{attr}>{voll}{text_}</section>')
            else:
                secs.append(f'<section class="story-section{cls}"{attr}>{inhalt}</section>')
        nurhoch = ' nurhoch' if 'quer' not in arten else ''
        nl = '\n    '
        return f"""
<div class="story tagstory{nurhoch}">
  <div class="story-media lightbox-container">
    {''.join(imgs)}
    <div class="story-caption">{esc(fotos[0][1])}</div>
  </div>
  <div class="story-text">
    {nl.join(secs)}
  </div>
</div>
"""
    erste, lose = True, []
    def flush_lose():
        nonlocal lose, out
        if lose:
            out += reihe_html(None, [(n, b) for n, b, _ in lose])
            lose = []
    for e in eintraege + [('#ende', None, None)]:
        if not e[0].startswith('#'):
            if e[2] is None and not (erste and not block):
                # Foto ohne Text: nicht als leerer Sticky-Abschnitt, sondern in eine Bildreihe
                if block:
                    out += story(block, erste)
                    erste, block = False, []
                lose.append(e)
                continue
            flush_lose()
            block.append(e)
            continue
        if block:
            out += story(block, erste)
            erste, block = False, []
        flush_lose()
        if e[0] == '#reihe':
            out += reihe_html(*REIHEN[tag][e[1]])
        elif e[0] == '#clip':
            out += clip_html(*CLIPS[tag])
    assert not erste, f'Tag {tag}: erstes Element muss ein Foto sein'
    return out

# Gemeinsame Unterschrift für automatische Collagen (Fotos ohne Text hintereinander), Schlüssel = erstes Foto
COLLAGE_TITEL = {
    'img-4268': 'Unterwegs im Paznaun, an der Trisanna',
    'img-4378': 'Abend an der Hütte La Baita',
    'geteilt-ce4ba2a3': 'An der Forcellina di Montozzo',
    'img-4466': 'Abend am Rifugio Vallesinella',
    'img-4478': 'Morgens in den Brenta-Dolomiten, Pause am Lago di Valagola',
}

def reihe_html(titel, bilder):
    """Collage mit nur einer gemeinsamen Bildunterschrift (Wunsch Jannis 29.11.2026); Einzel-Unterschriften bleiben als Alt-Text."""
    if not titel:
        titel = bilder[0][1] if len(bilder) == 1 else COLLAGE_TITEL[bilder[0][0]]
    figs = ''
    for name, bu in bilder:
        w, h = Image.open(ROOT / 'public' / bild(name).lstrip('/')).size
        alt = esc(bu or titel or '')
        figs += (f'<figure style="--ar:{w / h:.3f}"><img class="lightbox-img" src="{bild(name)}" alt="{alt}" loading="lazy">'
                 + '</figure>')
    unter = f'<figcaption>{esc(titel)}</figcaption>' if titel else ''
    return f'<figure class="bildreihe"><div class="reihe">{figs}</div>{unter}</figure>\n'

def clip_html(name, bu):
    return (f'<figure class="clip"><video muted loop playsinline preload="none" poster="{BILD}{name}.jpg" '
            f'aria-label="{esc(bu)}"><source src="{BILD}{name}.mp4" type="video/mp4"></video>'
            f'<figcaption>{esc(bu)} (Video ohne Ton)</figcaption></figure>\n')

def tag_ende(tag):
    """Bildreihen und Clip, die in FOTOS nicht an eine Stelle gesetzt sind, ans Tagesende."""
    gesetzt = {e[1] for e in FOTOS.get(tag, []) if e[0] == '#reihe'}
    out = ''.join(reihe_html(*r) for n, r in enumerate(REIHEN.get(tag, [])) if n not in gesetzt)
    if tag in CLIPS and not any(e[0] == '#clip' for e in FOTOS.get(tag, [])):
        out += clip_html(*CLIPS[tag])
    return out

CLIP_JS = """
(function(){
  var vids = document.querySelectorAll('.clip video');
  if (!vids.length) return;
  if (!('IntersectionObserver' in window)) { vids.forEach(function(v){ v.controls = true; }); return; }
  var io = new IntersectionObserver(function(es){
    es.forEach(function(e){ if (e.isIntersecting) { e.target.play().catch(function(){ e.target.controls = true; }); } else { e.target.pause(); } });
  }, { threshold: 0.5 });
  vids.forEach(function(v){ io.observe(v); });
})();
"""

def etappe_zahlen(km, up, dn):
    return (f'<p class="etappe-zahlen"><span>↔ {zahl(km)} km</span>'
            f'<span>↑ {tsd(up)} Hm</span><span>↓ {tsd(dn)} Hm</span></p>')

def absaetze(tag):
    return ''.join('<p>' + esc(t) + '</p>' for t in TEXTE.get(tag, []))

def bericht():
    s = kopf(TITEL, BESCHREIBUNG, PFAD_BERICHT, True)
    w, h = Image.open(ROOT / 'public' / bild(TITELBILD[0]).lstrip('/')).size
    s += (f'<section class="hero hero-hoch"><figure class="foto"><img class="hero-img lightbox-img" style="--ar:{w / h:.3f}" '
          f'src="{bild(TITELBILD[0])}" alt="{esc(TITELBILD[1])}"><figcaption class="bu-unter">{esc(TITELBILD[1])}</figcaption></figure>'
          f'<div class="hero-inner"><h1 class="posttitle">{esc(TITEL)}</h1><p>{esc(EINLEITUNG)}</p></div></section>\n')
    s += f"""
<section class="plain routemap-wrap">
  <h2>Die Route</h2>
  <p class="note">Der aufgezeichnete GPS-Track auf einer Geländekarte (Thunderforest). Übernachtungen antippen für Name und Höhe, Strecke antippen für Distanz/Höhenmeter und einen Sprung zur Tagesbeschreibung.</p>
  <div id="routemap-leaflet"></div>
{LEGENDE}
</section>
<script>window.__alpencross = {json.dumps(karten_daten(), ensure_ascii=False, separators=(',', ':'))};</script>
<script>{KARTE_JS}</script>
<section class="plain"><h2>Der Weg, Tag für Tag</h2><p>Acht Etappen mit dem Mountainbike vom Allgäu an den Gardasee – die genauen Etappenlängen, Höhenmeter und Fahrzeiten stehen in <a href="{PFAD_FAKTEN}">Zahlen &amp; Fakten</a>.</p></section>
"""
    for (tag, datum, von, nach, km, up, dn, h) in ETAPPEN:
        s += tag_story(tag, f'Tag {tag}: {von} → {nach}', etappe_zahlen(km, up, dn),
                       '' if tag in TEXTE else luecke('Text zu diesem Tag folgt.'))
        s += tag_ende(tag)
    # Tag 9 ohne Foto (Pizza-Foto auf Jannis' Wunsch entfernt, 29.11.2026)
    s += f'<section class="plain" id="tag9"><h3>Tag 9: Am Gardasee</h3>{absaetze(9)}</section>\n'
    tag, datum, von, nach, km, up, dn, h = RUECKFAHRT  # ohne Foto
    s += (f'<section class="plain" id="tag{tag}"><h3>Tag {tag}: {esc(von)} → {esc(nach)}</h3>'
          f'{etappe_zahlen(km, up, dn)}{absaetze(tag)}</section>\n')
    s += f"""<section class="plain"><h2>Gesamteindruck</h2>{''.join('<p>' + esc(t) + '</p>' for t in GESAMTEINDRUCK)}</section>
<section class="plain"><h2>Fazit</h2><p>{esc(FAZIT)}</p></section>

<section class="plain crosslink">
  <h3>Alle Zahlen und Fakten zur Tour</h3>
  <p>Etappenlängen, Höhenmeter, Fahrzeiten, Unterkünfte – gebündelt in <a href="{PFAD_FAKTEN}">Zahlen &amp; Fakten zum Alpencross</a>.</p>
</section>
"""
    s += FUSS + f'\n<script>{STORY_JS}{CLIP_JS}</script>\n</body>\n</html>\n'
    return s

# --------------------------------------------------------------------------- Zahlen & Fakten

def komoot_link(tag):
    u = komoot_url(tag)
    if u:
        return f'<a href="{u}" target="_blank" rel="noopener">Komoot ↗</a>'
    return f'<a href="{GPX_DOWNLOAD[tag]}" download>GPX ↓</a>' if tag in GPX_DOWNLOAD else '–'

def fakten():
    t = TITEL + ' – Zahlen & Fakten'
    s = kopf(t, 'Der MTB-Alpencross in Zahlen: Etappen, Distanzen, Höhenmeter und Fahrzeiten, '
                'dazu die Unterkünfte.', PFAD_FAKTEN, False)
    s += f'<h1 class="posttitle">{esc(t)}</h1>\n<p class="crosslink-back"><a href="{PFAD_BERICHT}">← Zurück zum Bericht</a></p>\n'
    km = sum(e[4] for e in ETAPPEN); up = sum(e[5] for e in ETAPPEN); dn = sum(e[6] for e in ETAPPEN)
    route = ' → '.join([ETAPPEN[0][2]] + [e[3] for e in ETAPPEN])
    s += f"""<section class="plain"><h2>Auf einen Blick</h2><div class="table-scroll"><table class="factstable">
<thead><tr><th></th><th></th></tr></thead>
<tbody>
<tr><td><strong>Zeitraum</strong></td><td>1.–10. August 2026</td></tr>
<tr><td><strong>Dauer</strong></td><td>8 Etappen, dazu ein Ruhetag am Gardasee und die Rückfahrt zum Bahnhof Rovereto</td></tr>
<tr><td><strong>Strecke</strong></td><td>{esc(route)}</td></tr>
<tr><td><strong>Distanz / Höhenmeter</strong></td><td>{zahl(km, 0)} km, +{tsd(up)} / −{tsd(dn)} Hm<br><small>ohne Rückfahrt nach Rovereto ({zahl(RUECKFAHRT[4])} km)</small></td></tr>
<tr><td><strong>Höchster Punkt</strong></td><td>ca. {tsd(max(hoechster(e[0]) for e in ETAPPEN))} m am Passo di Gavia (Tag 6)</td></tr>
<tr><td><strong>Schwierigkeit</strong></td><td>Trails insgesamt S1–S2, an einzelnen Stellen etwas mehr. Mit Gepäck etwas anspruchsvoller als gewohnt.</td></tr>
<tr><td><strong>Wetter</strong></td><td>Insgesamt gut. An den ersten Tagen etwas Regen, aber nichts Problematisches. Manche Anstiege auf Asphalt waren in der Sonne ohne Schatten heiß und anstrengend.</td></tr>
<tr><td><strong>Räder</strong></td><td>Zwei Fullys: ich ein Canyon Neuron CF, Kai ein Canyon Spectral (etwas abfahrtslastiger). Wir waren beide zufrieden. Vereinzelt haben wir auch Hardtails gesehen, die auf den Trails aber weniger Spaß hatten – ein Fully war für uns die richtige Wahl.</td></tr>
<tr><td><strong>Gepäck</strong></td><td>Ich hatte einen leichten Cyclite-Touring-Rucksack (23 l) und eine Cyclite-Lenkerrolle dabei, Kai nur einen Rucksack. Die Lenkerrolle hat für mich gut funktioniert: Sie saß fest und hat Last vom Rücken genommen. Drin waren leichte Hüttenklamotten. Bei Stufen bergab war sie am Anfang etwas gewöhnungsbedürftig, am Ende war es normal.</td></tr>
<tr><td><strong>Unterkunft</strong></td><td>Jede Nacht woanders, siehe Unterkünfte unten. Alle Unterkünfte waren sehr fahrradfreundlich: Garagen für die Räder, teilweise auch Pumpe, Schläuche und Ähnliches.</td></tr>
<tr><td><strong>Gruppengröße</strong></td><td>2 Personen</td></tr>
<tr><td><strong>An- und Abreise</strong></td><td>Mit dem Zug nach Füssen; zurück ab Rovereto mit dem Fernverkehrszug samt Rad</td></tr>
</tbody></table></div>
{luecke('Bewertung (Ausdauer, Schwierigkeit, Landschaft jeweils 1–5) wie bei der Alta Via?')}</section>
"""
    s += """<section class="plain"><h2>Die Etappen, Tag für Tag</h2><div class="table-scroll"><table class="factstable">
<thead><tr><th>Tag</th><th>Datum</th><th>Etappe</th><th>Distanz</th><th>Höhenmeter</th><th>Fahrzeit</th><th>Höchster Punkt</th><th>Track</th></tr></thead>
<tbody>
"""
    for (tag, datum, von, nach, km_, up_, dn_, h) in ETAPPEN:
        s += (f'<tr><td>{tag}</td><td>{datum}</td><td>{esc(von)} → {esc(nach)}</td><td>{zahl(km_)} km</td>'
              f'<td>+{tsd(up_)}/−{tsd(dn_)}</td><td>{fahrzeit(h)}</td><td>ca. {tsd(hoechster(tag))} m' + (f'<br><small>{esc(PAESSE[tag])}</small>' if tag in PAESSE else '') + f'</td><td>{komoot_link(tag)}</td></tr>\n')
    s += '<tr><td>9</td><td>09.08.</td><td>Gardasee (Ruhetag)</td><td>–</td><td>–</td><td>–</td><td>–</td><td>–</td></tr>\n'
    tag, datum, von, nach, km_, up_, dn_, h = RUECKFAHRT
    s += (f'<tr><td>{tag}</td><td>{datum}</td><td>{esc(von)} → {esc(nach)}</td><td>{zahl(km_)} km</td>'
          f'<td>+{tsd(up_)}/−{tsd(dn_)}</td><td>{fahrzeit(h)}</td><td>–</td><td>{komoot_link(tag)}</td></tr>\n')
    alle = ETAPPEN + [RUECKFAHRT]
    s += ('</tbody><tfoot>'
          f'<tr><td colspan="3"><strong>Summe 8 Etappen</strong></td><td><strong>{zahl(km)} km</strong></td>'
          f'<td><strong>+{tsd(up)}/−{tsd(dn)}</strong></td><td><strong>{fahrzeit(sum(e[7] for e in ETAPPEN))}</strong></td>'
          f'<td><strong>ca. {tsd(max(hoechster(e[0]) for e in ETAPPEN))} m</strong></td><td></td></tr>'
          f'<tr><td colspan="3"><strong>Summe mit Rückfahrt</strong></td><td><strong>{zahl(sum(e[4] for e in alle))} km</strong></td>'
          f'<td><strong>+{tsd(sum(e[5] for e in alle))}/−{tsd(sum(e[6] for e in alle))}</strong></td>'
          f'<td><strong>{fahrzeit(sum(e[7] for e in alle))}</strong></td><td></td><td></td></tr>'
          '</tfoot>')
    s += ('</table></div>\n<p class="tabnote"><small>Distanz, Höhenmeter und Fahrzeit aus den Aufzeichnungen, '
          'höchster Punkt aus den GPS-Tracks (gerundet). Für Tag 4 und 7 gibt es keine Komoot-Tour, dafür den Track als GPX-Datei.</small></p></section>\n')
    s += """<section class="plain"><h2>Unterkünfte</h2><div class="table-scroll"><table class="factstable">
<thead><tr><th>Nacht</th><th>Unterkunft</th><th>Ort</th><th>Höhe</th><th>Hinweise</th></tr></thead>
<tbody>
"""
    for u in UNTERKUENFTE:
        name = luecke('Name?') if u.get('offen') else esc(u['name'])
        ort = esc(u['ort']) if u['ort'] else '–'
        s += (f"<tr><td>{u.get('naechte', 'Tag ' + str(u['tag']))}</td><td>{name}</td><td>{ort}</td>"
              f"<td>ca. {tsd(ende_hoehe(u['tag']))} m</td><td>{esc(u.get('hinweis', '–'))}</td></tr>\n")
    s += ('</tbody></table></div>\n'
          + luecke('Hinweise je Unterkunft: Lage, Zimmer, Essen, Radkeller, was gut oder weniger gut war.')
          + '</section>\n')
    s += ('<section class="plain"><h2>Einkehr unterwegs</h2><p>Unterwegs gab es meist genug Möglichkeiten zum Einkehren. '
          'An diese Stopps erinnere ich mich (auf der Karte als Tasse):</p><ul>'
          + ''.join(f"<li><strong>{e['day']}:</strong> {esc(e['name'])} – {esc(e['info'])}</li>" for e in EINKEHR)
          + '</ul></section>\n')
    s += ('<section class="plain"><h2>Noch zu ergänzen</h2><div class="luecke"><ul>'
          + ''.join(f'<li>{esc(f)}</li>' for f in OFFEN) + '</ul></div></section>\n')
    s += FUSS + '\n</body>\n</html>\n'
    return s

if __name__ == '__main__':
    for pfad, inhalt in ((PFAD_BERICHT, bericht()), (PFAD_FAKTEN, fakten())):
        ziel = ROOT / 'public' / pfad.strip('/') / 'index.html'
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(inhalt, encoding='utf-8')
        print(f'✓ {pfad} – {ziel.stat().st_size // 1024} KB')
