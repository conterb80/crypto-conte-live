# Checkpoint 23 — Anteprima unificata Crypto Conte

Data: 29 dicembre 2026 (Italia). Base: ea37e24dbeb85cfbe03f87cf979bb788e0dde114.
Perimetro: ramo conte-crypto-lab (UI unificata e checkpoint). Nessuna promozione, nessun accesso ai dati del telefono.

- Home con riepilogo portafoglio, navigazione unica verso Portafoglio, Mercati, Archivio e Ricerca.
- Riutilizzo funzioni validate/replay e modulo wallet-v11 del ramo laboratorio-2-p1 (sola lettura del sorgente, SHA 1049a1922f4ec5294f21374f3f6b4031d686f704). Nessuna modifica al ramo sorgente.
- Stesse chiavi locali crypto-conte-wallet-local-v1 e crypto-conte-eur-quotes-v1, stesso modello di dati e contabilità, da riutilizzare sul dominio esistente crypto-conte-2-0-laboratorio.vercel.app. Conservata l'identità manifest /crypto-conte-lab.
- Mostra posizioni, costi, liquidità, bilancio, grafici EUR, diario e vendite realizzate. In anteprima: dati fittizi esplicitamente marcati oppure backup scelto dall'utente, esclusivamente in memoria. Nessuna lettura/scrittura delle chiavi del portafoglio in anteprima, nessuna richiesta dal modulo wallet a Binance in anteprima, nessun ordine reale. Sul dominio definitivo futuro sono previste le funzioni preesistenti di consultazione delle quotazioni pubbliche EUR e registrazione manuale di operazioni già eseguite, nessun accesso al conto o esecuzione.
- 25/25 Node test (16 dashboard + 9 portafoglio); test dati sintetici per due posizioni, replay, commissioni, saldo, vendite, flussi, import invalidi. Controlli sintattici e riferimenti DOM riusciti.
- Produzioni attuali, raccolta, P1, main, regole H1, dati e automazioni invariati. Valutazione H1 non avviata.
- Prima della promozione: backup locale dell'utente, preservare tutti gli endpoint/file della produzione corrente (inclusi P1 e storico), controllare sul telefono la riapparizione delle posizioni sul dominio originale; nessuna promozione senza approvazione.
