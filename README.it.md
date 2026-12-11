# L'email che vende — Analisi A/B test (dataset Hillstrom)

**Quale campagna email crea vendite incrementali — e per chi?**
Analisi con rigore da measurement dell'esperimento email pubblico MineThatData di Kevin Hillstrom: 64.000 clienti divisi a caso in email Mens, email Womens e controllo senza email, con esiti a due settimane.

## La risposta in 90 secondi

- **Entrambe le campagne hanno funzionato. L'email Mens ha vinto nettamente.** Spesa incrementale per cliente rispetto al controllo: **Mens +$0,77** (IC 95% $0,50–$1,05), **Womens +$0,42** (IC 95% $0,16–$0,68). Conversione: Mens 1,25% contro 0,57% del controllo (+119% relativo); Womens 0,88% (+54%).
- **Le email hanno creato acquirenti, non scontrini più grandi.** Lo scontrino medio di chi compra è rimasto piatto ($114 Mens / $122 Womens / $114 controllo). Tutto l'effetto sta nella probabilità di comprare — la decomposizione in due parti lo rende esplicito.
- **Soldi:** ricavo incrementale per 1.000 email inviate **$770 per Mens** (IC $495–$1.054) e **$424 per Womens** (IC $165–$679). Costo di break-even per email: $0,77 (Mens) e $0,42 (Womens) — molto sopra i costi di invio realistici, quindi entrambe le campagne si ripagano sul ricavo; il profitto richiederebbe i margini, che il dataset non contiene.
- **Raccomandazione:** invia la campagna Mens in modo ampio (funziona anche sugli acquirenti di affinità Womens); invia la campagna Womens solo agli acquirenti di affinità Womens ed escludi gli acquirenti solo-Mens (lì nessun effetto misurabile). Priorità ai nuovi clienti (+$0,85/cliente) rispetto ai ritornanti (+$0,35). Conferma la regola di targeting con un test holdout pre-registrato prima di farla diventare policy.

## Perché questa analisi è rigorosa

- **Metrica primaria pre-specificata** (spesa per cliente), con conversione e visite come metriche di meccanismo — dichiarate prima dei risultati.
- **Randomizzazione verificata:** tutte le differenze medie standardizzate pre-trattamento sotto 0,01; nessun test di bilanciamento vicino alla significatività.
- **Potenza dichiarata con onestà:** con ~21.300 clienti per gruppo, l'effetto minimo rilevabile all'80% di potenza è circa +39% relativo sulla conversione e +56–62% sulla spesa. Questo test certifica vittorie grandi; non può escludere effetti piccoli — i risultati nulli di segmento si leggono di conseguenza.
- **Spesa trattata correttamente:** il 99% dei clienti spende $0, quindi gli effetti sulla spesa usano intervalli bootstrap (5.000 ricampionamenti, seme fisso) più la decomposizione in due parti (P(compra) × spesa | compra), non solo un t-test su una media asimmetrica.
- **Confronti multipli controllati:** 42 test di segmento, barra di Bonferroni p < 0,0012; i segnali solidi sono separati da quelli suggestivi.

## Dati

- Fonte: Kevin Hillstrom, *The MineThatData E-Mail Analytics And Data Mining Challenge* (2008) — https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html
- Il dataset è stato pubblicato per l'analisi; il post della challenge incoraggia a scrivere paper e condividere i risultati. Nessuna licenza formale dichiarata, quindi **il file grezzo non viene ridistribuito qui**: `analysis.py` lo scarica dalla fonte primaria (3.964.977 byte; SHA-256 registrato in `data/stats.json`). È incluso un campione di 200 righe per ispezione.
- Verificato al caricamento: 64.000 righe, 12 colonne, 0 valori mancanti; spesa > 0 coincide esattamente con la conversione.

## Riproduci

```bash
pip install pandas numpy scipy
python3 analysis.py        # scarica i dati, scrive data/stats.json + charts/*.svg
python3 build_reports.py   # scrive report.html (EN) e report-it.html (IT)
```

Ogni numero nei report è generato da `data/stats.json`. Una riesecuzione in cartella pulita (download fresco) riproduce `stats.json` e entrambi i report byte per byte.

## Limiti

Dati del 2008 di un singolo retailer e di una sola coppia di campagne; finestra di due settimane (niente effetti di lungo periodo, affaticamento o disiscrizioni); niente costi né margini (l'economia è in termini di break-even sul ricavo, non di profitto); le celle di segmento diventano piccole, quindi diverse stime di segmento sono imprecise e segnalate come tali.

## Autore

Progetto portfolio di **Giuseppe Di Giovanni** — Commercial & Operations Data Analyst (SQL, Python, BI, GenAI), 8+ anni in operazioni e-commerce farmaceutico. Solo dati pubblici; nessun dato di clienti. Progetti collegati: [ecommerce-bi-dashboard](https://github.com/peppedgv/ecommerce-bi-dashboard), [spotify-musical-portrait](https://github.com/peppedgv/spotify-musical-portrait).
