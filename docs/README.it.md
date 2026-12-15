# VirgoStars Event Ephemeris 1.4.0

## Novità

- Il [supplemento](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/download/v1.4.0/vs-event-ephemeris-tt-supplement-1.4.0.jsonl.gz) contiene 36.914 eventi e aspetti di [Chirone](CHIRON.md) dal 1900 al 2099 e 47.837 [eclissi globali](ECLIPSES.md) dal −5000 al 5000. Si apre separatamente.
- La [ricostruzione lunare](MOON_RECOVERY.md) restituisce 25 cicli mancanti e gli ingressi in tutti i segni dal 2100 al 4999. I risultati usano il tempo terrestre (TT). L'archivio storico resta invariato.
- Il [lettore WASM](WASM.md) funziona offline in un Web Worker. La [release](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/tag/v1.4.0) include il modulo compilato. Per i dati di base si riusa lo [ZIP dei cataloghi annuali](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/download/v1.3.0/vs-event-ephemeris-tt-catalog-1.3.0.zip).

```python
from virgostars_events import TtSupplement

with TtSupplement.open("vs-event-ephemeris-tt-supplement-1.4.0.jsonl.gz", allow_unreviewed=True) as db:
    intervallo = dict(start_jd_tt=-105152.5, end_jd_tt=3547637.5)
    print(len(db.query(**intervallo, original_reference_within_limits=False)["events"]))  # 1765
    print(len(db.query(**intervallo, kind_changed=True)["events"]))  # 11
    print(db.query(next=2460400, family="solar_eclipse")["events"])
    print(db.query(previous=2460400, family="station", body="Chiron")["events"])
```

## Catalogo di base

La libreria legge offline 20.025.615 aspetti e 6.473.823 altri eventi
negli anni astronomici da −5000 a 5000 inclusi. Il lettore Rust è
condiviso da [Python](../PYPI_README.md) e [Node.js](../bindings/event-node/README.md).
I binari precompilati sono per Windows x64. Python installa i due
pacchetti di dati della versione 1.1.0. Il pacchetto Node li incorpora.

## Trovare una fase lunare

Gli istanti sono giorni giuliani in tempo terrestre (TT). La ricerca
confronta gli inizi degli intervalli numerici e salta l'istante esatto
passato come argomento. Una lista vuota indica che la ricerca nel catalogo
non ha trovato corrispondenze.

```python
from virgostars_events import TtEventDataset

with TtEventDataset.open_bundled(
    expected_sha256="793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377",
    allow_unreviewed=True,
) as catalogo:
    prima = catalogo.previous_tt_jd(2460310.5, family="lunar_phase")
    dopo = catalogo.next_tt_jd(2460310.5, family="lunar_phase")
    print(prima["events"], dopo["events"])
```

Per gli aspetti si usano gli stessi metodi sull'oggetto restituito da
`catalogo.open_aspects()`. La [guida al catalogo TT](TT_EVENT_MVP.md)
descrive le convenzioni di ciascuna famiglia.

## Limiti scientifici

L'accuratezza e la completezza del catalogo restano da certificare.
Il [rapporto numerico](evidence/tt-numerical-review-1.4.0.json) copre i
[1.765 scarti originari](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/download/v1.4.0/reconciled-1765.csv).
Per [Chirone](CHIRON_RESOLUTION.md) sono confermati i 1.562 intervalli del
modello JPL. Il confronto con Swiss usa un'altra soluzione orbitale.
Due inversioni di latitudine vicine al disco solare dipendono anche
dal campionamento e dalla deflessione della luce.

Per le [eclissi](ECLIPSE_RESOLUTION.md) sono stati ricalcolati i contatti
solari e corretti [11 tipi](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/download/v1.4.0/solar-reclassifications.csv).
Le due scansioni su 10.001 anni ritrovano le stesse 47.837 eclissi del modello.
Quattro casi rientrano nelle soglie Swiss, otto ne escono. Il filtro
`reference_within_limits=False` restituisce quindi 1.769 scarti attuali,
di cui 1.562 per Chirone e 207 per le eclissi. Il confronto con i cataloghi
NASA su cinque millenni mantiene 71 differenze di tipo a parità di evento.

Nel catalogo di base i [tre picchi di velocità](SOLAR_PEAK_RESOLUTION.md)
restano fuori soglia nel confronto diretto con Horizons. Due modelli di
deflessione trattano in modo diverso le direzioni occultate dal Sole.

Lo [snapshot storico P0](MOON_GAP_AUDIT.md) è separato. I 380.844 record
corrispondono ai CSV originali, comprese le discontinuità lunari.
La distribuzione contiene soltanto i [cataloghi TT autorizzati](../LICENSE-DATA.md).
Il codice usa [CPAL-1.0](../LICENSE) con attribuzione a VirgoStars.

[Novità e verifiche della release](RELEASE_1.4.0.md) · [Lavori aperti](ROADMAP.md)
