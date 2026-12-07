# Ponte tapis roulant ↔ Unreal

`ftms_ponte.py` collega il Toorx Mirage C80 (con il modulo TRX APP GATE 3.0) alla scena Unreal
sul Mac. Non serve la chiave API di Claude.

```
tapis ──Bluetooth FTMS──▶ ftms_ponte.py ──OSC/UDP 8000──▶ Unreal (BP_Camminata.SpeedKmh)
      ◀──Control Point───              ◀──OSC/UDP 8001──
```

## Installazione (una volta)

```
cd ~/fitclaude-toscana
git fetch origin main && git checkout origin/main -- tools/tapis
pip3 install bleak
```

Al primo avvio macOS chiede il permesso Bluetooth per il Terminale: concedilo
(Impostazioni di Sistema → Privacy e sicurezza → Bluetooth).

## Prove, in ordine

1. **Scansione**, con il tapis acceso e il modulo inserito:
   `python3 tools/tapis/ftms_ponte.py scansiona`
   Cerca una riga con `<-- FTMS!` oppure un nome tipo "TRX", "Toorx", "Mirage".
2. **Ispezione** (scrive un registro `ispezione_*.txt` da mandare a Claude):
   `python3 tools/tapis/ftms_ponte.py ispeziona TRX`
   Dice se il tapis espone FTMS e quali comandi accetta (velocità, pendenza).
3. **Ponte**: `python3 tools/tapis/ftms_ponte.py ponte TRX`
   Mostra velocità, pendenza, distanza, tempo, battito e li manda a Unreal.
   Dalla tastiera: `v 5.5`, `p 2`, `+`, `-`, `a` (avvia), `s` (stop), `q` (esci).
4. **Senza tapis**: `python3 tools/tapis/ftms_ponte.py simula` manda dati finti a Unreal,
   così la scena si prova anche prima di avere il modulo.

Limiti di sicurezza: `--max-velocita 8` e `--max-pendenza 6` (predefiniti). La chiave magnetica
del tapis resta lo stop d'emergenza.

## Toorx Mirage C80: protocollo proprietario

Il modulo del C80 (TOORX0545, ChangYow SI3006, firmware 05) annuncia FTMS ma, una volta
collegato, espone solo il canale proprietario 0xFFF0 (FFF1 dati, FFF2 comandi). `ponte` se ne
accorge da solo e usa quel protocollo, ricavato dal codice aperto di QZ (qdomyos-zwift):
- sequenza di avvio, poi un'interrogazione ogni 200 ms; prova le varianti 0x01 e 0x23;
- legge velocità, pendenza, distanza, tempo, calorie e battito;
- comanda la **pendenza** (livelli interi) e l'**avvio** del nastro;
- **velocità e stop non hanno un comando noto**: si usano la console e la chiave magnetica.

`registra` ascolta FFF1 senza scrivere niente, per vedere se il modulo trasmette da solo.

## Messaggi OSC

Dal ponte a Unreal (porta 8000), tutti float:
`/fitclaude/tapis/velocita` (km/h), `/pendenza` (%), `/distanza` (m), `/tempo` (s), `/battito` (bpm).
Testo: `/fitclaude/tapis/connesso`, `/risposta`, `/evento`.

Da Unreal al ponte (porta 8001): `/fitclaude/comando/velocita <km/h>`,
`/comando/pendenza <%>`, `/comando/avvia`, `/comando/stop`, `/comando/pausa`.
In futuro sarà Claude a usare questi stessi comandi.

## Lato Unreal

Già fatto in FitClaudeToscana (script `ue/tapis_osc.py`): plugin **OSC** attivo; in BP_Camminata
l'interruttore `UsaTapis` (spento di default), la variabile `PendenzaTapis` e la funzione
`ComandoTapis(nome, valore)`. Il server OSC ascolta su **0.0.0.0:8000** (con 127.0.0.1 il plugin
si lega all'IP di rete del Mac e non riceve niente); il ponte invia comunque a 127.0.0.1:8000.
I comandi partono verso 127.0.0.1:8001. Provato con `simula` in entrambe le direzioni.
