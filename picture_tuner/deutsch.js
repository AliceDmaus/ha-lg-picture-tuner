  de: {
    ui: {
      title: 'TV-Bild', heading: 'LG-Fernseher', language: 'Sprache', loading: 'Lädt …',
      now: 'Läuft gerade', pinned: 'Angeheftet', power: 'Ein/Aus', powerSwitch: 'Fernseher ein/aus',
      screenSwitch: 'Bildschirm ein/aus', screenHint: 'Ton und Apps laufen weiter',
      modes: 'Modi', picture: 'Bild', refresh: 'Aktualisieren',
      infoTitle: 'Was ist das?', infoAria: 'Was diese Einstellung macht', pin: 'Oben anheften', unpin: 'Lösen',
      source: 'Quelle', signal: 'Signal', pictureMode: 'Bildmodus', soundMode: 'Tonmodus',
      soundTo: 'Ton geht an', changing: 'Wird geändert …', done: 'Fertig: ', failed: 'Fehlgeschlagen: ',
      working: 'Moment …', offline: 'Der Fernseher antwortet nicht, er ist vermutlich aus.',
      partial: 'Einige Einstellungen konnten nicht gelesen werden: ', tvOn: 'Fernseher ist an', tvOff: 'Fernseher ist aus',
      turningOn: 'Schaltet ein, die Einstellungen erscheinen in ein paar Sekunden',
      screenOn: 'Bildschirm ist an', screenOff: 'Bildschirm aus, Ton läuft weiter', error: 'Fehler: ',
      stillOff: 'Der Fernseher hat noch nicht geantwortet. Prüfe, ob in seinen Einstellungen das Einschalten über das Netzwerk erlaubt ist.',
      advised: 'Empfehlung: ', apply: 'Übernehmen', undo: 'Rückgängig',
      differs: { one: '% Einstellung weicht von der Empfehlung ab', other: '% Einstellungen weichen von der Empfehlung ab' },
      adviceDone: 'Entspricht der Empfehlung', applied: 'Empfohlene Einstellungen übernommen', undone: 'Wieder wie vorher',
      refused: 'Vom Fernseher nicht angenommen: ', about: 'Dieser Fernseher', name: 'Name', named: 'Name gespeichert',
      chooseTv: 'Welcher Fernseher', model: 'Modell', noModel: 'nicht in der Liste',
      chooseModel: 'auswählen …', modelGuessed: 'nach Baujahr geschätzt, bitte prüfen', modelWhere: 'davon hängen die Empfehlungen ab',
      modelNeeded: 'Wähle unten auf der Seite dein Modell, dann erscheinen hier die Empfehlungen', modelSaved: 'Modell gespeichert',
    },
    footer: `Die Erklärungen beruhen auf dem ${a(LINKS.manual, 'Handbuch für LG webOS TV')},
      Einstellungs-Anleitungen%s und ${a(LINKS.bscpylgtv, 'den Wertelisten von bscpylgtv')}.
      Es sind Vorschläge, keine Regeln: Stell es so ein, wie es dir gefällt.`,
    labels: {
      pictureMode: ['Bildmodus'], soundMode: ['Tonmodus'],
      backlight: ['Helligkeit der OLED-Pixel', 'wie hell die Pixel leuchten'], contrast: ['Kontrast anpassen'],
      brightness: ['Schwarzwert', 'wie hell Schwarz ist'], color: ['Farbtiefe', 'Sättigung'], tint: ['Farbton'],
      sharpness: ['Schärfe anpassen'], colorTemperature: ['Farbtemperatur', 'Minus ist wärmer, Plus ist kühler'],
      gamma: ['Gamma'], colorGamut: ['Farbumfang'], dynamicContrast: ['Automatischer Dynamischer Kontrast'],
      dynamicColor: ['Dynamische Farbe'], peakBrightness: ['Größte Helligkeit'],
      hdrDynamicToneMapping: ['HDR Dynamic Tone Mapping', 'dynamische Helligkeitsanpassung'], noiseReduction: ['Rauschunterdrückung'],
      mpegNoiseReduction: ['MPEG-Rauschunterdrückung'], smoothGradation: ['Glatte Abstufung'],
      superResolution: ['Super Resolution'], realCinema: ['Echtes Kino', 'richtige Bildrate für Filme'],
      truMotionMode: ['TruMotion', 'glättet Bewegung'],
      motionEyeCare: ['Augenschonung'], energySaving: ['Energie sparen', 'Auto folgt dem Lichtsensor'],
    },
    options: { off:'Aus', on:'Ein', low:'Niedrig', medium:'Mittel', high:'Hoch', auto:'Auto',
      min:'Minimum', med:'Mittel', max:'Maximum' },
    keyOptions: {
      pictureMode: modeNames({ vivid:'Lebhaft', normal:'Standard', eco:'Eco', cinema:'Kino', sports:'Sport',
        game:'Spieloptimierung', filmMaker:'FILMMAKER MODE', expert1:'Experte, heller Raum', expert2:'Experte, dunkler Raum',
        cinemaBright:'Heimkino', photo:'Foto', personalized:'Personalisiert', creator:'Creator', effect:'HDR-Effekt' }),
      soundMode: { aiSoundPlus:'AI Sound', standard:'Standard', movie:'Kino', clearVoice:'Klare Stimme', music:'Musik',
        sports:'Sport', game:'Spieloptimierung', news:'Nachrichten' },
      gamma: { low:'1.9', medium:'2.2', mediumHavingLevel:'2.2', high1:'2.4', high2:'BT.1886' },
      colorGamut: { auto:'Automatisch', extended:'Erweitert', wide:'Breit', native:'Ursprünglich', dynamic:'Dynamisch', srgb:'sRGB' },
      truMotionMode: { cinemaClear:'Filmische Bewegung', clear:'Klar', natural:'Natürlich', smooth:'Glatte Bewegung', user:'Nutzerauswahl' },
    },
    soundOutputs: { tv_speaker:'TV-Lautsprecher', external_arc:'HDMI ARC', external_optical:'Optischer Ausgang',
      bt_soundbar:'Bluetooth', headphone:'Kopfhörer', lineout:'Line-Ausgang',
      tv_external_speaker:'TV- und externe Lautsprecher', mobile_phone:'Handy' },
    info: {
      pictureMode: `Ein Paket aus allen Bildeinstellungen. Jeder Modus merkt sich eigene Werte, beim Wechsel ändern sich also
auch die anderen Einstellungen. <b>FILMMAKER MODE</b> zeigt den Film so, wie er gedacht ist, ohne „Verbesserungen“: am besten für Filme.
<b>Experte</b> sind genaue ISF-Modi für helle und dunkle Räume. <b>Kino</b> ist etwas heller, <b>Heimkino</b> noch heller,
für beleuchtete Räume. <b>Spieloptimierung</b> hat die geringste Verzögerung für Konsolen. <b>Lebhaft</b> ist so hell und
bunt wie möglich, aber unnatürlich. Für HDR und Dolby Vision hat der Fernseher eigene Modi.`,
      soundMode: `Klangbearbeitung für die eingebauten Lautsprecher. Bei <b>AI Sound</b> passt der Fernseher den Ton an den
Inhalt an. Die übrigen sind feste Voreinstellungen (Filme, Musik, Sport, Spiele). Geht der Ton an eine Soundbar oder einen
Receiver (HDMI ARC), übernimmt das Gerät die Bearbeitung, und dieser Modus hat eventuell keine Wirkung.`,
      backlight: `Wie hell die Pixel leuchten: Das ist die eigentliche Bildschirmhelligkeit. Für HDR und Dolby Vision
<b>100</b>, sonst erreichen helle Stellen nicht die gedachte Helligkeit. Bei normalem Video (SDR) kommt es auf den Raum an:
Fang im Dunkeln mit <b>25</b> und bei Licht mit <b>60</b> an und passe es nach Geschmack an.`,
      truMotionMode: `Der Fernseher erfindet Zwischenbilder, dadurch wirkt Bewegung unnatürlich glatt: der „Seifenoper-Effekt“.
<b>Aus</b> zeigt die Bilder, wie sie sind. <b>Filmische Bewegung</b> ist die sanfteste Stufe: Probier sie, wenn dich Ruckeln bei
langsamen Schwenks stört. Bei Spielen immer aus, weil die Bearbeitung verzögert. Manchmal ändert der Fernseher das gleich
in allen Modi eines Signals (bei einem C2 mit HDR war das so). Tipp: Aus.`,
      brightness: `Das ist <b>nicht die Bildschirmhelligkeit</b>, sondern wie hell die dunkelsten Stellen werden. Über 50 wird Schwarz grau, unter 50 verschwinden Details in den Schatten. Die
Bildschirmhelligkeit heißt „Helligkeit der OLED-Pixel“. Tipp: 50. Wirkt Schwarz grau, prüfe zuerst den Videobereich
(Video Range) am Zuspieler.`,
      colorTemperature: `Der Farbstich von Weiß. Minus ist wärmer (gelblich), Plus ist kühler (bläulich). Das Referenzweiß für
Filme und Serien (D65) trifft bei LG am ehesten „Warm 50“, hier also −50, seit 2025 „Warm 40“ (−40). Kühles Weiß wirkt
heller, verfälscht aber Hauttöne.`,
      gamma: `Wie sich die Helligkeit zwischen Dunkel und Hell verteilt. Eine kleinere Zahl macht Mitteltöne und Schatten
heller, eine größere dunkler und kontrastreicher. <b>2.2</b> passt für helle Räume, <b>2.4</b> oder <b>BT.1886</b> für
dunkle, wie im Kino. Bei HDR und Dolby Vision ohne Wirkung, die haben eine eigene Helligkeitskurve.`,
      colorGamut: `Welchen Farbumfang der Bildschirm nutzt. <b>Automatisch</b> folgt dem Signal, normal (SDR) oder groß (HDR),
und hält die Farben genau. <b>Ursprünglich</b> und <b>Dynamisch</b> ziehen das Bild auf den vollen Umfang des Panels: kräftiger,
aber Gesichter und Gras wirken unnatürlich. <b>Erweitert</b> und <b>Breit</b> liegen dazwischen. Tipp: Automatisch.`,
      dynamicContrast: `Der Fernseher ändert den Kontrast laufend passend zum Bild: Dunkles wird dunkler, Helles heller. Das
wirkt knackiger, ist aber verfälscht, und in den Schatten gehen Details verloren. Tipp: Aus.`,
      dynamicColor: `Verstärkt die Farbsättigung. Bunt und kräftig, aber unnatürlich, vor allem bei Gesichtern. Tipp: Aus.`,
      peakBrightness: `Lässt den Fernseher helle Stellen stärker aufdrehen. Bei HDR „Hoch“: Glanzlichter werden heller, dafür
fällt die automatische Begrenzung bei hellen Szenen mehr auf. Bei normalem Video im dunklen Raum aus: Die Helligkeit bleibt
gleichmäßiger.`,
      hdrDynamicToneMapping: `Nur für HDR. Der Fernseher passt die Helligkeit jeder Szene an das an, was der Bildschirm kann.
<b>Ein</b>: HDR ist heller und knackiger, vor allem tagsüber, weicht aber vom gedachten Bild ab. <b>Aus</b>: genauer.
<b>HGIG</b> ist für Spiele: Die Konsole übernimmt das Tone Mapping (HDR an der Konsole selbst einrichten). Keine Wirkung bei
Dolby Vision, das eigene Metadaten mitbringt.`,
      noiseReduction: `Glättet Rauschen und Körnung. Hilft bei schwachem Signal und alten Aufnahmen, macht gute Quellen aber
unscharf und entfernt Filmkorn. Tipp: Aus, bei verrauschten Quellen „Niedrig“.`,
      mpegNoiseReduction: `Entfernt Kompressionsfehler: Klötzchen und Flimmern an Kanten bei stark komprimiertem Video
(Fernsehempfang, schwacher Stream). Bei gutem Video unnötig. Tipp: Aus, bei schlechtem Stream „Niedrig“.`,
      smoothGradation: `Entfernt sichtbare Stufen (Banding) in weichen Verläufen: Himmel, Schatten, Überblendungen. Kann feine
Details verwischen. Tipp: Aus, bei sichtbaren Streifen „Niedrig“ (hilft oft bei Zeichentrick).`,
      superResolution: `Versucht, niedrig aufgelöstes Video durch betonte Kanten zu schärfen. Bei 4K unnötig und kann
Lichtsäume um Objekte erzeugen. Tipp: Aus.`,
      realCinema: `Filme werden mit 24 Bildern pro Sekunde gedreht. Dieser Modus zeigt sie im richtigen Takt, ohne das leichte
Ruckeln durch Umrechnen und ohne „Seifenoper-Effekt“. Tipp: Ein.`,
      motionEyeCare: `Schont die Augen: dunkelt sehr helle Szenen selbst ab und verringert Unschärfe. Dabei übergeht es aber
die von dir gewählte Helligkeit. Tipp: Aus, wenn die Helligkeit gleich bleiben soll.`,
      energySaving: `Energiesparen begrenzt die Bildschirmhelligkeit. <b>Auto</b> richtet sie nach dem Lichtsensor.
<b>Minimum</b> / <b>Mittel</b> / <b>Maximum</b> sind Abdunkelstufen. <b>Aus</b>: Nur die „Helligkeit der OLED-Pixel“ bestimmt
die Helligkeit, der Verbrauch ist höher.`,
    },
  },
