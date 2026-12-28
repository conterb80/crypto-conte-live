# Checkpoint 24 — rilascio unificato compatibile con portafoglio

29 dicembre 2026. Base 0836b39136ec8a488e4ffb878a5ffd4f8c58d3a9.
L'utente ha approvato l'unione e confermato il backup JSON sul proprio telefono.

- Destinazione esplicita: Crypto Conte 2.0, progetto Vercel prj_P0eGORrHvfNeljLEtiFkaer7vOWt, dominio stabile crypto-conte-2-0-laboratorio.vercel.app. Deployment precedente dpl_BDvAVqxwHrz1tyeDARgot1hpa9TJ conservato per eventuale ripristino.
- Riconciliazione con il modulo wallet effettivamente pubblicato, oltre al sorgente GitHub. Conservate la contabilità originale, le chiavi locali, le due origini pubblicate, le schede aperte al refresh, investito e riepilogo posizioni, storico, archivio e note, vendite realizzate, grafici EUR. Nessuna riscrittura automatica del registro reale, nessun accesso al conto o ordine.
- Identità PWA e icone originali conservate. La precedente Home resta accessibile come legacy.html. Tutti gli altri file originali del deployment (P1, storico, simulazioni, wallet precedente, snapshot) mantenuti byte-identici tramite SHA1 e dimensione; sw e configurazione cache aggiornati. I file del laboratorio hanno nomi separati lab-snapshot.json e lab-assessment.json per evitare conflitti. Manifest di provenienza legacy-source-manifest.json.
- Vecchi collegamenti ?tab=wallet e ?tab=lab compatibili. Anteprime isolate, dati demo fittizi, nessuna lettura/scrittura del portafoglio o quotazione wallet in anteprima. Le funzioni di quotazione pubblica EUR già presenti sul dominio stabile restano separate dalla raccolta H1.
- 30/30 test Node superati, inclusi test con fixture sintetiche sul dominio simulato (due posizioni, storage invariato, registro assente e danneggiato, anteprima senza accesso locale e senza rete del wallet). Controllo JS e DOM riuscito.
- Solo UI nel ramo conte-crypto-lab; main, P1, archivi, strategia H1, automazioni, altri progetti invariati. Nessuna valutazione storica H1, nessun ordine reale. Prima della promozione verificare preview e asset legacy; dopo promozione verificare dominio stabile. Verifica delle due posizioni vere esclusivamente a cura dell'utente sul telefono.
