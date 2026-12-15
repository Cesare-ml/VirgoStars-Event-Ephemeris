# Catalogo TT degli eventi MVP

La release 1.0.0 copre gli anni astronomici **0000–2200 inclusi** nel calendario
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

## Catalogo esteso da −5000 a 5000

Il formato VSE-TE02 supporta gli anni astronomici **da −5000 a 5000 inclusi**.
Usa lo stesso lettore Rust del formato VSE-TE01 della release 1.0.0.
Il kernel DE441 alimenta il calcolo locale ed è esterno ai pacchetti.

| Famiglia | Convenzione |
| --- | --- |
| `speed_peak` | Massimo locale positivo del moto diretto o minimo locale negativo del moto retrogrado. La velocità è la derivata della longitudine eclittica geocentrica apparente in gradi per giorno TT. Include Sole, Luna e i pianeti da Mercurio a Plutone. Ogni riga riporta `direction` e `speed_degrees_per_day` con segno. |
| `latitude_synod_phase` | Fasi della Luna e dei pianeti da Mercurio a Plutone rispetto al Sole. D1 è l'attraversamento crescente di latitudine del corpo meno latitudine del Sole. R3 è l'attraversamento decrescente. R2 e D4 sono rispettivamente il primo massimo della latitudine del corpo fra D1 e R3 e il primo minimo fra R3 e il D1 seguente. Le quattro fasi espongono l'inizio del D1 associato in `cycle_start_jd_tt`. |

I picchi usano velocità e accelerazione da cinque campioni di longitudine
geocentrica apparente in eclittica di data, spaziati di 12 ore. Il segno
dell'accelerazione deve confermare il picco anche 12 ore prima e dopo.
Questa finestra limita i falsi massimi su tratti quasi piatti. Le inversioni
di latitudine usano la derivata centrata a cinque punti con passo di 90
minuti. La validazione confronta i risultati di quattro cadenze di
ricerca. I margini del campione indipendente sono ±30 minuti e
0,0002 gradi al giorno per i picchi, ±120 secondi e 1 arcosecondo per D1
e R3, e conferma del segno del moto ai lati a ±1 ora per R2 e D4.
Il controllo in latitudine usa l'obliquità della serie diretta di
Vondrák, in accordo con la convenzione eclittica della generazione.
Il confronto aggiuntivo della release 1.1.0 con JPL Horizons ha trovato
tre picchi campionati vicini al Sole fuori dai limiti indicati. Dalla versione 1.2.0 il
[lettore](TT_SOLAR_REVIEW.md) segnala i tre campioni con
`solar_review_status = horizons_outside_limits`. Gli altri picchi
rimangono `unreviewed`. Vedi
[revisione della release](TT_RELEASE_1.1.0.md).
Nell'assemblaggio, due inversioni ravvicinate entro tre ore vengono
escluse insieme se il secondo motore conferma che il corpo rimane
dietro al disco solare e mantiene la stessa direzione nei cinque
campioni attorno alle inversioni. Si escludono anche le coppie i cui
intervalli si toccano o si sovrappongono alla risoluzione disponibile.
Per le coppie di stazioni dell'apogeo separate da al massimo un minuto,
il controllo stima la velocità dalle posizioni lunari indipendenti
su entrambi i lati. Se il moto mantiene il suo verso, vengono
escluse entrambe le inversioni e quelle antipodali del perigeo.
Il rapporto conserva gli intervalli originali, i valori indipendenti e
le fasi senza un estremo identificato. La larghezza del bracket e la quantizzazione della velocità
descrivono il calcolo e il formato.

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

Per il catalogo esteso da −5000 a 5000 la cartella predefinita è
`%LOCALAPPDATA%\VirgoStars\AspectMVP10000`. La procedura controlla anche
la griglia di 90 minuti e il riferimento indipendente degli aspetti.
Usa fino a 300 anni di contesto ai due bordi per le sole fasi
latitudinali, così anche i cicli dei pianeti esterni possono agganciarsi
al proprio D1.

~~~powershell
$precedente = Join-Path $env:LOCALAPPDATA "VirgoStars\AspectMVP5000"
py -3.12 tools/run_event_mvp.py --start-year -5000 --end-year 5000 --jobs 8 --reuse-root $precedente
~~~

`--reuse-root` riusa i file annuali autenticati da una scansione locale
compatibile. Il generatore confronta il kernel, il provider, l'algoritmo
e la cadenza. Ricollega i file al nuovo manifesto e ricalcola gli anni
mancanti. I dati di contesto che entrano nell'intervallo diventano anni
completi. Per calcolare l'intera estensione da zero, ometti
`--reuse-root`. Per `0000–5000` usa `--start-year 0` con la cartella
predefinita `%LOCALAPPDATA%\VirgoStars\AspectMVP5000`.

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

La [versione 1.2.0](RELEASE_1.2.0.md) aggiunge la ricerca del record
precedente e successivo all’istante TT su entrambe le sezioni, con gli
stessi filtri della ricerca per intervallo. [Esempio Python](README.it.md).

`TtEventDataset` apre i manifesti SHA-256 VSE-TE01 e VSE-TE02. Consente
filtri per famiglia e corpo e seleziona gli inizi degli intervalli in
`[start, end)`.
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
I nomi degli anni negativi usano il segno e quattro cifre, ad esempio
`-0001.json.gz`. Gli inizi di cicli e serie possono avere centesimi
negativi rispetto all'anno 0000. Le query accettano anche giorni
giuliani TT negativi, a partire da `-105152.5` per il 1° gennaio
dell'anno −5000. Ogni riga contiene in ordine l'inizio relativo al 1 gennaio in centesimi
di secondo, la larghezza nella stessa unità, l'indice del corpo VSE-TT01,
l'indice della famiglia e un codice di dettaglio. Le apsidi aggiungono
l'inizio della serie in centesimi dal 1 gennaio dell'anno 0000, l'indice
del membro e il conteggio dei membri. VSE-TE02 usa l'indice 5 per i
picchi con un intero con segno in miliardesimi di grado per giorno e
l'indice 6 per le fasi latitudinali con l'inizio del D1 in centesimi di
secondo dall'anno 0000. Il manifesto conserva i digest
delle griglie e i dati sul provider. I flag accuracy_verified,
coverage_certified e safe_to_import restano false per questo catalogo
candidato.

## Verifiche numeriche

Il calendario è gregoriano prolettico. L'anno astronomico 0000
corrisponde all'1 a.C. e l'anno −5000 al 5001 a.C. Le date del catalogo sono in TT. La differenza fra
TT e il tempo civile storico o futuro richiede un modello separato.
Al JD zero il generatore interpola due campioni a un centesimo di
secondo dai lati per evitare il valore lunare precedente restituito
dalla cache Swiss. Il riuso dai vecchi checkpoint ricalcola l'anno −4713
che contiene quel giorno.
L'incertezza del modello lunare cresce allontanandosi dall'epoca delle
osservazioni. [JPL DE440 e DE441](https://ssd.jpl.nasa.gov/doc/de440_de441.html)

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
