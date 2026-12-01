# Dataset MVP degli aspetti in TT

Ingressi, stazioni, fasi e serie di Luna Nera sono documentati nel [catalogo TT degli eventi](TT_EVENT_MVP.md).

Il generatore calcola congiunzioni, sestili, quadrature, trigoni e opposizioni
per gli anni astronomici **0000–2200 inclusi**. L'anno 0000 corrisponde
all'1 a.C. Il perimetro comprende Sole, Luna, Mercurio, Venere, Marte, Giove,
Saturno, Urano, Nettuno, Plutone, nodo lunare vero nord e sud, apogeo e
perigeo lunare osculanti. Chirone è fuori dal perimetro di questa MVP.

Il calcolo usa giorni giuliani **TT** in `[1721059.5, 2524958.5)`, un
intervallo equivalente agli anni indicati nel calendario gregoriano
prolettico. Rigenera tutti gli anni con lo stesso modello. I file storici
con date senza scala documentata si consultano con la loro API separata.

## Procedura completa con un comando

Il comando seguente si esegue dalla radice del repository su Windows x64.

```powershell
py -3.12 tools/run_aspect_mvp.py --jobs 4
```

Il comando usa la cartella `%LOCALAPPDATA%\VirgoStars\AspectMVP` e adotta la
scansione a 3 ore già presente in `tt-3h`. Se la scansione è ancora in corso
nella stessa cartella, attende il processo già avviato. Avvia la scansione
a 90 minuti in `tt-90min`, confronta i dataset, esegue il controllo con il
secondo motore e prepara e installa i bundle locali npm e Python. Serve un
binding di sviluppo VirgoStars-Ephemeris già compilato. Per percorsi diversi
usa `--root`, `--backend`, `--kernel`, `--kernel-sha256` e
`--reference-module`. Il comando prepara un ambiente Python locale con gli
strumenti di verifica e build. Puoi riusarne uno già configurato con
`--review-python`.

Rilancia lo stesso comando dopo un'interruzione. I file annuali completati
restano al loro posto. Con gli stessi input e sorgenti, il comando verifica
gli hash e riusa le fasi concluse. Un tentativo interrotto rimane nella sua
cartella. Il comando seguente mostra l'avanzamento da un altro terminale.

```powershell
py -3.12 tools/run_aspect_mvp.py --status
```

`workflow/run.log` registra le fasi e il tempo di esecuzione. Il comando
stampa il percorso di `summary.json` con i riferimenti ai due rapporti e
ai pacchetti locali. Il codice di uscita **0** indica i controlli superati,
**2** indica elaborazione terminata con segnalazioni scientifiche da
rivedere e **1** indica un problema tecnico. I bundle locali restano
consultabili anche quando il rapporto contiene segnalazioni.

La scansione a 3 ore lanciata dal manutentore si è conclusa in 4 minuti
e 11 secondi con quattro processi. L'audit ha letto 4.407.492 record nei
2.201 anni. Sul piano di riferimento di questa scansione sono stati
controllati 3.462 campioni. Otto record relativi a quattro attraversamenti
con i nodi antipodali sono risultati fuori dal margine temporale fissato.

## Generazione su Windows

Apri PowerShell nella radice di questo repository. Servono Node.js 20.10 o
successivo, il binding `swisseph` già installato nel backend locale e il
file classico `de441.eph`. Il comando seguente usa i percorsi della macchina
del progetto. L'output va su C: e può essere spostato in un'altra cartella
assoluta su un volume che supporta hard link, come NTFS.

```powershell
$root = Join-Path $env:LOCALAPPDATA 'VirgoStars\AspectMVP'
$data = Join-Path $root 'tt-3h'
$kernel = 'D:\GitHub\virgo-stars\database\effemeridi\astrodienst\de441.eph'
$kernelSha = '476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da'
$source = @('--backend', 'D:\GitHub\virgo-stars\backend\package.json',
    '--kernel', $kernel, '--kernel-sha256', $kernelSha)

node tools/generate_aspect_mvp.cjs @source --output-dir $data --jobs 4
```

Il comando verifica l'hash del kernel e controlla che il binding restituisca
le opzioni JPL richieste. Ogni processo usa la propria istanza del binding.
Il generatore salva ogni anno al termine del calcolo e scrive
`manifest.json` quando tutti gli anni sono presenti. Puoi rieseguire lo
stesso comando per riprendere dagli anni mancanti. La ripresa verifica che
siano uguali le versioni, i file sorgente, l'ephemeris e la cadenza. Salva
l'hash del manifest stampato al termine. Serve a identificare i dati
durante la verifica e l'installazione.

Per una prova più corta usa un'altra cartella e aggiungi
`--start-year 1992 --end-year 1994`. Il test del dataset richiede l'intervallo
intero per impostazione predefinita e accetta un campione solo con
`--allow-partial`.

## Verifica dei dati e confronto astronomico

Esegui una seconda scansione nella cartella `tt-90min`. Questa usa una
cadenza doppia e rende visibili eventuali attraversamenti che compaiono in
una sola scansione. Entrambe usano lo stesso modello. La verifica confronta
gli intervalli uno a uno per coppia e angolo e conserva le differenze nel
rapporto. I contatti segnalati vicino a un estremo della longitudine
relativa hanno un conteggio a parte.

```powershell
$fine = Join-Path $root 'tt-90min'
node tools/generate_aspect_mvp.cjs @source --output-dir $fine --step-hours 1.5 --jobs 4

$dataSha = '<SHA-256 del manifest della scansione a 3 ore>'
$fineSha = '<SHA-256 del manifest della scansione a 90 minuti>'
$audit = Join-Path $root 'audit.json'
py -3.12 tools/verify_aspect_mvp_dataset.py --dataset $data --sha256 $dataSha `
    --fine-dataset $fine --fine-sha256 $fineSha --report $audit
```

Il test verifica i 2.201 anni, la struttura e gli hash dei file, l'ordine
degli intervalli e le relazioni richieste per ogni nodo e apside derivati.
Produce una matrice di 455 combinazioni coppia/aspetto e confronta le tre
congiunzioni Urano–Nettuno del 1993 con gli intervalli Horizons per i
baricentri. Una combinazione senza attraversamenti osservati resta distinta
dalle due opposizioni permanenti. Il rapporto include il piano di campionamento
che verrà usato nel confronto indipendente. [Riferimenti Horizons del 1993](OUTER_CONJUNCTION_RECOVERY_1993_2026-11-30.md)

Per il confronto numerico usa il binding di sviluppo già compilato di
VirgoStars-Ephemeris e l'ambiente Python qui sotto. Il binding espone
`Engine.experimentalLongTermApparentTdb` e `Engine.geometricStateTdb`.
Il test confronta il primo attraversamento libero dal filtro solare per
ciascuna coppia diretta e angolo in ciascuna fascia di 440 anni. Il secondo
motore legge lo stesso DE441 con un'implementazione diversa. Per i punti
lunari il test ricava nodo e apoapside dallo stato lunare geocentrico
ritardato, ruota posizione e velocità inerziali con la matrice di precessione
a lungo termine di ERFA e applica la nutazione IAU 2000B in longitudine.
Usa una conversione geocentrica approssimata da TT a TDB solo per le
interrogazioni del secondo motore. [Riferimento ERFA](https://github.com/liberfa/erfa)

```powershell
$review = Join-Path $root 'review-env'
py -3.12 -m venv $review
$py = Join-Path $review 'Scripts\python.exe'
& $py -m pip install 'pyerfa==2.0.1.5' 'wheel==0.45.1' 'maturin>=1.8,<2'

$auditSha = '<SHA-256 del rapporto stampato dallo script di verifica>'
$referenceModule = 'D:\GitHub\VirgoStars-Ephemeris\bindings\node\index.js'
& $py tools/check_aspect_mvp_reference.py --audit $audit --audit-sha256 $auditSha `
    --reference-module $referenceModule --kernel $kernel --kernel-sha256 $kernelSha `
    --report (Join-Path $root 'reference.json')
```

Il confronto usa soglie di vaglio fissate a **1″ e 120 s** per le coppie
di corpi fisici e **5″ e 600 s** se interviene un punto lunare. Misura il
residuo angolare al centro dell'intervallo e controlla che il riferimento
attraversi l'angolo tra i due estremi estesi di quel margine. Il rapporto
persiste anche quando il comando segnala scarti. Riporta a parte i casi
proiettati sull'area del Sole o vicino al suo bordo. Tempi di riferimento
fuori soglia e casi solari richiedono revisione. Per la copertura completa
restano da esaminare la sensibilità alla cadenza e i casi non campionati.

## Prova dei pacchetti installati

Su Windows x64 puoi preparare i due artefatti dallo stesso checkout. Gli
artefatti locali usano la versione di sviluppo del repository. Il test
li installa offline in ambienti separati e verifica tutti i file annuali
inclusi, i conteggi e le interrogazioni. Il comando usa le impostazioni di
compilazione già bloccate nei due Cargo.lock.

```powershell
$env:CARGO_TARGET_DIR = Join-Path $root 'build'
$wheelBase = Join-Path $root 'wheel-base'
& $py -m maturin build --release --locked --out $wheelBase
$wheel = (Get-ChildItem -LiteralPath $wheelBase -File -Filter 'vs_event_ephemeris-*.whl').FullName

cargo build --release --locked --manifest-path bindings/event-node/Cargo.toml
New-Item -ItemType Directory -Force bindings/event-node/native | Out-Null
Copy-Item -LiteralPath (Join-Path $env:CARGO_TARGET_DIR 'release\virgostars_events_node_native.dll') `
    -Destination bindings/event-node/native/virgostars_events.node

./tools/Test-AspectMvpPackages.ps1 -Dataset $data -ManifestSha256 $dataSha `
    -Wheel $wheel -Python $py -OutputDirectory (Join-Path $root 'local-bundles')
```

La prova crea un wheel e un tarball con la cartella
`data/aspect-mvp`. Nei due pacchetti, rispettivamente,
`TtAspectDataset.open_bundled(expected_sha256=..., allow_unreviewed=True)`
e `TtAspectDataset.openBundled(sha, { allowUnreviewed: true })` aprono
i dati inclusi. Puoi anche aprire una cartella generata esterna con
`TtAspectDataset.open(...)` in Python oppure `new TtAspectDataset(...)`
in Node. Le query `between_tt_jd` e `betweenTtJd` includono l'estremo
iniziale ed escludono quello finale e selezionano per inizio del bracket.
L'angolo diretto è la longitudine del primo corpo meno quella del secondo
nell'ordine del catalogo, anche quando il filtro riceve i nomi invertiti.

## Contratto scientifico e formato

Per i corpi fisici il generatore usa la longitudine geocentrica apparente
nell'eclittica di data restituita da Swiss Ephemeris con
`SEFLG_JPLEPH | SEFLG_SPEED`. I nomi Marte–Plutone indicano i rispettivi
baricentri di sistema in DE441. I due punti lunari di base usano
`SE_TRUE_NODE` e `SE_OSCU_APOG`. Il nodo sud e il perigeo sono i rispettivi
antipodi. Le due coppie di antipodi sono opposizioni permanenti per
definizione e vengono rappresentate come relazioni continue. Il file
`run.json` conserva la provenienza e la cadenza. Il controllo del flag e
dell'hash non traccia le aperture della libreria nativa. [Convenzioni C1](EVENT_CONVENTIONS_C1_2026-12-01.md) e [riferimento Swiss Ephemeris](https://www.astro.com/ftp/swisseph/doc/swisseph.htm)

Il generatore raffina gli attraversamenti in intervalli larghi al massimo
un secondo di TT, oppure conserva un campione numericamente esatto.
Un test sulla velocità relativa cerca inversioni accanto a un angolo e
mantiene a parte i possibili contatti tangenti. Il filtro del disco solare
usa il centro proiettato al punto medio e una fascia di 30″ attorno al
bordo apparente. La risoluzione di un secondo descrive il calcolo.
L'accuratezza fisica dipende dalle convenzioni, dalle forze e dai dati
del modello. Una griglia finita può omettere attraversamenti ravvicinati.

Ogni file annuale `YYYY.vst` o `-YYYY.vst` inizia con 8 byte
`VSE-TT01`, 32 byte dell'hash di `run.json`, l'anno astronomico con
segno e il conteggio dei record senza segno. Entrambi gli interi sono
little-endian da 16 bit. Segue un membro gzip con record da 8 byte. Ogni record contiene
un intero da 32 bit in centesimi di secondo TT dal 1° gennaio, una larghezza
in centesimi, due indici nel catalogo corpi e un byte di angolo e flag.
I tre bit bassi indicizzano gli angoli 0, 60, 90, 120, 180, 240, 270 e 300.
Il bit 3 segnala il filtro del Sole e il bit 4 segnala la vicinanza a un
estremo. La larghezza zero rappresenta un campione numericamente esatto o
un estremo campionato. Il manifest verifica con SHA-256 il descrittore e
tutti i file annuali. Il lettore decodifica solo gli anni interrogati e il
test di integrazione controlla l'intera sequenza.

Le prove hanno generato 4.082 record per 0000–0001, 5.928 per 1992–1994
e 2.016 per 2200. Le due cadenze hanno prodotto bracket sovrapposti per
tutti gli attraversamenti nei primi due gruppi. Gli stessi gruppi sono
stati installati come bundle locali in Python e Node. Le 900 verifiche di
riferimento per 1992–1994 e 2200 sono rimaste entro le soglie. Il controllo
di 474 campioni per 0000–0001 ha segnalato due record relativi alla stessa
quadratura di Plutone con i nodi antipodali. Il residuo al punto medio
è circa −2,23″ a JD 1721471.081005 TT. Una prova successiva col secondo
motore ha trovato segni opposti a +900 e +930 secondi dal punto medio.
Il caso resta da riconciliare prima di approvarne la data. Il dataset
integrale richiede il calcolo e la revisione prima della release.
