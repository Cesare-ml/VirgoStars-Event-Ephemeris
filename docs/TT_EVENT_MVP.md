# Catalogo TT degli eventi MVP

Il catalogo copre gli anni astronomici **0000–2200 inclusi** nel calendario
gregoriano prolettico. Le date sono intervalli in giorno giuliano **TT**.
Si usano longitudini geocentriche apparenti sull'eclittica di data per
i corpi fisici e punti lunari osculanti per nodi e apsidi. Ogni intervallo
è largo al massimo un secondo nel modello di calcolo. L'accuratezza
astronomica si valuta con i confronti di riferimento.

| Famiglia | Convenzione |
| --- | --- |
| Aspetti | Congiunzione, sestile, quadratura, trigono e opposizione per i 14 corpi e punti già inclusi. Il manifesto dichiara le due opposizioni permanenti. |
| Ingressi | Attraversamenti delle soglie tropicali ogni 30°. Il record conserva il segno d'arrivo da 0 per Ariete a 11 per Pesci e la direzione, compresi i rientri retrogradi. |
| Stazioni | Inversioni del segno della velocità longitudinale in gradi per giorno. Il campo di moto indica la direzione dopo la stazione. |
| Fasi lunari | Novilunio, primo quarto, plenilunio e ultimo quarto a elongazione Luna–Sole di 0°, 90°, 180° e 270°. I codici di ciclo sono CRESC1, CRESC2, CAL1 e CAL2. |
| Sinodi planetari | D1 è la congiunzione superiore con il Sole per Mercurio e Venere e la congiunzione solare da Marte a Plutone. R3 è la congiunzione inferiore per Mercurio e Venere e l'opposizione per gli altri sei pianeti. R2 e D4 sono le stazioni ai due estremi della retrogradazione che contiene R3. I nodi hanno il solo ancoraggio solare D1. |
| Congiunzioni delle apsidi lunari | Ogni congiunzione con il Sole dell'apogeo osculante, Luna Nera, e del perigeo osculante è un membro della propria serie ordinata. La serie comprende tutte le congiunzioni entro quattro mesi gregoriani dal primo passaggio, secondo la convenzione del backend. Il record conserva il primo istante, l'indice a partire da 1 e il conteggio dei membri. Le congiunzioni con gli altri corpi sono accessibili tra gli aspetti. |

Le convenzioni dei sinodi e delle serie vengono da
backend/services/astrology/sinodi-func.js e
backend/routines/correggi-tabella-aspetti.js del backend VirgoStars.
Il catalogo conserva anche le inversioni fuori dalla retrogradazione
principale nella famiglia delle stazioni. Chirone è fuori dal perimetro MVP.

## Generazione e ripresa

Il comando si esegue dalla radice del repository su Windows x64.

~~~powershell
py -3.12 tools/run_event_mvp.py --jobs 4
~~~

Con la cartella predefinita il comando autentica e riusa gli aspetti in
tt-3h. Esegue le scansioni degli altri eventi a 3 ore, 90 minuti,
45 minuti e 22 minuti e 30 secondi. Il catalogo usa l'ultima scansione.
Il rapporto conserva le differenze fra griglie e il confronto con le
radici angolari degli aspetti. Tre anni di contesto sui due bordi
permettono di assegnare soglie sinodiche e serie che attraversano i
confini. I pacchetti comprendono gli anni richiesti.

Rilancia lo stesso comando dopo un'interruzione. I checkpoint annuali
vengono pubblicati come file completi. I rapporti e i pacchetti conclusi
si riusano quando gli hash dei sorgenti e degli input coincidono. Aggiungi
--status per vedere l'avanzamento. Il comando usa il binding di sviluppo e
il file DE441 già disponibili per i calcoli degli aspetti.

Il percorso di summary.json stampato al termine contiene il digest
del catalogo, i rapporti e gli artefatti locali npm e Python. Il codice
di uscita 0 indica controlli superati, 1 indica un errore tecnico e 2
indica segnalazioni scientifiche. La procedura salva i pacchetti anche
quando termina con codice 2.

## Lettura e formato

TtEventDataset apre il manifesto SHA-256 VSE-TE01, consente filtri per
famiglia e corpo e seleziona gli inizi degli intervalli in [start, end).
Il manifesto contiene il digest VSE-TT01 degli aspetti. Il metodo
open_aspects in Python o openAspects in Node usa quel digest.
Il lettore Rust è condiviso dai due binding e legge offline.

~~~python
from virgostars_events import TtEventDataset

with TtEventDataset.open_bundled(
    expected_sha256=manifest_sha256, allow_unreviewed=True
) as events:
    lunar_phases = events.between_tt_jd(2460310.5, 2460676.5, family="lunar_phase")
    with events.open_aspects() as aspects:
        conjunctions = aspects.between_tt_jd(
            2460310.5, 2460676.5, body_a="Sun", body_b="osc. Apogee", target_degrees=0
        )
~~~

Il manifesto vincola ogni anno a un file JSON gzip e al suo conteggio.
Ogni riga contiene in ordine l'inizio relativo al 1 gennaio in centesimi
di secondo, la larghezza nella stessa unità, l'indice del corpo VSE-TT01,
l'indice della famiglia e un codice di dettaglio. Le apsidi aggiungono
l'inizio della serie in centesimi dal 1 gennaio dell'anno 0000, l'indice
del membro e il conteggio dei membri. Il manifesto conserva i digest
delle griglie e i dati sul provider. I flag accuracy_verified,
coverage_certified e safe_to_import restano false per questo catalogo
candidato.

## Verifiche numeriche

Il confronto a campione usa VirgoStars-Ephemeris con lo stesso DE441 e
una costruzione ERFA dei punti lunari. Le verifiche angolari usano finestre
di ±120 secondi e 1 arcosecondo per i corpi fisici e ±600 secondi e
5 arcosecondi per i punti lunari. Per le stazioni il confronto valuta il
segno delle velocità ricavate sui due lati, a un'ora per i corpi fisici e
a due ore per i punti lunari. Il rapporto distingue i campioni vicini
al lembo solare.

Per verificare le 50 fasi del 2024 passa al launcher --usno-2024 seguito
dal percorso del JSON dell'anno. Le date al minuto vengono portate in TT
con l'offset moderno di 69,184 secondi. La soglia è di 45 secondi con
controllo del nome della fase. [Tabella USNO 2024](https://aa.usno.navy.mil/api/moon/phases/year?year=2024)
[Definizioni delle fasi](https://aa.usno.navy.mil/faq/moon_phases)
[Conversioni temporali USNO](https://maia.usno.navy.mil/information/eo-values).
