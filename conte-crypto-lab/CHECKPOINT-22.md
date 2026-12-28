# Checkpoint 22 — Anteprima consultabile CONTE CRYPTO LAB

Data: 29 dicembre 2026 (Italia). Base: 8bbc6c04558ad5f379e0933591c8b48aba3ded4a.
Perimetro: esclusivamente `conte-crypto-lab/ui` e questo checkpoint, ramo `conte-crypto-lab`.

- Mobile-first, quattro schermate: Home, Mercati, Archivio, Ricerca.
- Registro GitHub in sola lettura, conteggi e copertura coerenti, stato di freschezza UTC, distinzione tra giorni trascorsi e futuri; dati locali solo come copia esplicitamente non verificata.
- Mercati descrittivi: 20 asset spot/USDT, due giorni consecutivi validati, verifica struttura/OHLCV/timestamp/copertura e SHA-256 del contenuto. Chiusura, variazione 24h, grafico orario, apertura/massimo/minimo. Non quotazioni live, non segnali.
- PWA con manifest, icone PNG/SVG e service worker limitato alla shell e copie esplicitamente etichettate. Le copie di status e report, provenienti dai rispettivi file originali del ramo, sono incluse esclusivamente nei file di deploy, non duplicate negli archivi GitHub.
- H1 non valutato: finestra 8 dicembre 2026–7 marzo 2027, sviluppo 60 giorni e valutazione 30 giorni; prova non prima dell'8 marzo e subordinata al gate. Motore e regole congelate invariati. Nessun ordine reale.
- Verifiche: 16/16 test Node con fixture sintetiche (copertura, date, ritardo, cache, mancanze, conteggi, duplicati, 90 giorni, integrità, OHLCV, consecutività), controlli sintattici JS, ID DOM coerenti; inoltre lettura e verifica indipendente dei due file già archiviati del 26–27 dicembre, 960 candele e 20 asset, senza eseguire le strategie.
- Registro verificato alla base: 20 giorni, 9600/9600 candele, fino al 27 dicembre UTC; health ok. Nessuna modifica agli archivi.
- Destinazione: anteprima Vercel sul progetto dedicato esistente (Hobby), non promossa alla produzione. Produzione, main, P1, portafoglio, workflow e automazioni invariati. Nessuna nuova sottoscrizione.
- Installazione su dispositivo personale da verificare; nessun accesso a dati personali locali. 

- Regressione motore offline: 95/95 test Python locali superati, senza valutazione storica H1.
