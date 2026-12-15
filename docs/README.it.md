# VirgoStars Event Ephemeris 1.2.0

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
Tre picchi di velocità vicini al Sole hanno superato le tolleranze del
confronto con JPL Horizons. Il campo [solar_review_status](TT_SOLAR_REVIEW.md)
li distingue dagli altri picchi, ancora da verificare. Chirone e i
contatti delle eclissi restano esclusi.

Lo [snapshot storico P0](MOON_GAP_AUDIT.md) è separato. I 380.844 record
corrispondono ai CSV originali, comprese le discontinuità lunari.
La distribuzione contiene soltanto i [cataloghi TT autorizzati](../LICENSE-DATA.md).
Il codice usa [CPAL-1.0](../LICENSE) con attribuzione a VirgoStars.

[Novità e verifiche della release](RELEASE_1.2.0.md) · [Lavori aperti](ROADMAP.md)
