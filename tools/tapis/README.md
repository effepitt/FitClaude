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

Il modulo del C80 (TOORX0545, ChangYow SI3006, seriale 22.D2, firmware 05) annuncia FTMS ma,
una volta collegato, espone solo il canale proprietario 0xFFF0 (FFF1 dati, FFF2 comandi,
scritture SENZA risposta). `ponte` se ne accorge da solo e usa quel protocollo
(fonti: QZ trxappgateusbtreadmill.cpp e ha-iconsole docs/PROTOCOL.md).

**Predefinito: SOLA LETTURA.** Manda solo A0 (handshake), A1 (limiti) e A2 (interrogazione ogni
500 ms). Legge velocità, pendenza, distanza, tempo, calorie, battito e stato del nastro.

**Attenzione (7/12/2026):** la sequenza di avvio completa di QZ (A3 QuickStart, A4, AF sblocco)
ha fatto partire il nastro da solo circa 13 s dopo, senza nessun comando di avvio. Per questo
non viene più inviata. Con A0 la console potrebbe bloccare i propri tasti: la chiave magnetica
resta lo stop sicuro. Prove sempre stando accanto al nastro, non sopra.

`--comandi` abilita pendenza, avvio, pausa e stop (non ancora provati sul C80). La velocità non ha
un comando noto. `registra` ascolta FFF1 senza scrivere niente.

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
