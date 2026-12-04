# Crypto Conte P1 — motore prospettico 1
Stato: codice e test sintetici completati; non ancora in esecuzione schedulata.
Solo laboratorio virtuale spot, senza ordini reali né credenziali exchange.
Il ramo main e la V08 pubblicata non vengono modificati.

- core-v07-original.js: copia del simulatore distribuito su Vercel V08, recuperata dal file simulatore-v07.js.
- core-prospective.cjs: medesime regole di segnali, costi, sizing e uscite; rimossa la liquidazione artificiale di fine periodo. Valore netto mark-to-market, cassa, posizioni aperte, P/L realizzato e non realizzato distinti. Replay dall'inizio fisso per evitare reset giornalieri.
- run-p1.cjs: legge archivi completi, rifiuta buchi, duplicati e candele non chiuse; report per cash, d, d-btc e cross (E EMA50).
- selftest.cjs: test sintetici riproducibili, non prova di redditività.

## Contratto archivio
Valutazione dal 2026-12-05 00:00 UTC. Scelta implementativa: warmup fisso 10 giorni, dal 2026-11-25 00:00 UTC; solo indicatori, non operazioni. Non è lo stesso seed EMA della simulazione storica da settembre. Congelare prima dell'avvio e documentare qualsiasi modifica successiva.
Directory warmup/ e daily/ sotto la directory archivio, quattro file per giorno UTC YYYY-MM-DD-a.json ... -d.json.
Ogni file: schema:1, protocol:"P1", fromUTC, toExclusiveUTC, markets con chiavi SYMBOLUSDT e 24 righe [openTime,open,high,low,close,volume,closeTime], errors:{}.
20 mercati, 480 candele/giorno. I file preflight del 4 dicembre non sono risultati P1.
I report non promuovono automaticamente strategie. 60 giorni e 50 chiusure per metodo sono soglie minime, non garanzia di validità; valutazione separata nelle due finestre iniziali da 30 giorni.

## Esecuzione
Node.js, nessuna dipendenza esterna:
node laboratorio-p1/selftest.cjs
node laboratorio-p1/run-p1.cjs laboratorio-p1 YYYY-MM-DD laboratorio-p1/report.json

## Da completare
Acquisire e verificare warmup completo fino al 4 dicembre incluso; verificare primo ciclo automatico di raccolta e schema effettivo; eseguire un replay completo su dati reali prospettici solo dopo il primo giorno UTC chiuso. Attivare esecuzione programmata verificabile e collegare report all'app Vercel senza alterare la vecchia app. Non dichiarare autonomo il laboratorio finché tali verifiche non sono superate.
