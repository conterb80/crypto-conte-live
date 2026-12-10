# CONTE CRYPTO LAB — checkpoint 04
Versione sperimentale 0.1, solo virtuale, nessun ordine, nessuna credenziale.
Ramo separato da main e laboratorio-2-p1. Nessuna modifica alle app pubblicate o alle automazioni.
Fasi 1-3: recupero storico, verifica Binance e protocollo generale. Fase 4 in corso: motore offline M1/M2; nove test sintetici eseguiti localmente. Nessuna prova di redditività.

## Regole congelate v0.1 prima dei backtest
20 asset storici, dati spot USDT orari allineati e completi, aggregazione UTC a 4h, almeno 176 ore di inizializzazione. M1: chiusura 4h sopra il massimo delle 42 candele 4h precedenti. M2: chiusura precedente almeno 5% sotto la chiusura di 24 ore prima di essa, seguita da chiusura sopra il massimo precedente. Segnale calcolato a candela chiusa e ingresso alla successiva apertura oraria. Stop a distanza max(2 x media true range 14 candele 4h, 2% del riferimento); target 2 volte tale distanza. Livelli fissati al riferimento del segnale; se apertura fuori dai livelli, rifiuto. Scadenza 72h. Priorità alfabetica predeterminata; 150 USDT, massimo 2 posizioni, importo 10-40 USDT, rischio pianificato 0,5% per posizione e 1% complessivo. Fee 0,25% e slippage 0,10% per lato, anche raddoppiati. Nessun short o leva. Stop-first se stop e target nella stessa ora, con flag esplicito; gap allo stop al prezzo di apertura, gap favorevole al target al livello teorico. Uscite intrabar hanno timestamp di fine ora, non timestamp reale del tocco. Equity valorizzata al netto di ipotetici costi di liquidazione, senza liquidazione forzata a fine finestra. Pausa permanente nuovi ingressi al drawdown osservato >=8%; posizioni già aperte continuano. Drawdown osservato all'apertura/chiusura oraria, non intrabar; rischio pianificato non garantito. BTC buy-and-hold e liquidità sono riferimenti, non strategie da promuovere.

## Test
cd conte-crypto-lab
python -m unittest -v
Nove test su dati sintetici: gap, OHLCV, causalità, stop ambiguo, liquidità, BTC, costi stress, segnale M2 e warmup. Da aggiungere test su multi-asset, sizing, gap, scadenze, pausa e contabilità; da costruire importatore dati Binance, report e pipeline autonoma. Controanalisi indipendente non ancora implementata.

## Fasi successive
Acquisizione storica, verifica copertura e disponibilità asset nel tempo; sviluppo 2024-2025, verifica cronologica gen-ago 2026, confronto diagnostico set-dic 2026. Non usare dati futuri o candele incomplete. Finestra prospettica nuova almeno 60 giorni e 50 chiusure per metodo, confronto netto con liquidità e BTC tenendo conto di rischio ed esposizione; stress costi, concentrazione e incertezza. Nessuna promozione automatica. Se regole cambiano, nuova versione e nuova finestra di verifica. Nessun dato storico reale ancora importato in questo nuovo motore.
