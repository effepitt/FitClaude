"""Ascolto passivo del canale proprietario ChangYow (servizio 0xFFF0) del tapis Toorx.

Si iscrive alle notifiche di FFF1 e registra i byte grezzi con l'ora, per decodificare il protocollo.
Non scrive NIENTE sul tapis (FFF2 non si tocca): velocità e pendenza si cambiano dalla console.

Uso:  python3 tools/tapis/ascolta_fff0.py TOORX0545 --secondi 120
Durante l'ascolto: avvia il nastro dalla console, porta la velocità a 2, poi 3, poi 4 km/h
(una decina di secondi per valore), cambia la pendenza di 1 e ferma il nastro.
"""
import argparse, asyncio, datetime, sys

FFF1 = "0000fff1-0000-1000-8000-00805f9b34fb"


async def main(a):
    import bleak
    nome = f"ascolto_fff0_{datetime.datetime.now():%Y%m%d_%H%M%S}.txt"
    f = open(nome, "w")

    def log(s):
        r = f"{datetime.datetime.now():%H:%M:%S.%f}"[:-3] + " " + s
        print(r); f.write(r + "\n"); f.flush()

    dev = await bleak.BleakScanner.find_device_by_filter(
        lambda d, ad: a.dispositivo.lower() in (d.name or ad.local_name or "").lower(), timeout=15)
    if not dev:
        sys.exit("Tapis non trovato")
    log(f"Collegato a {dev.name} ({dev.address}); ascolto FFF1 per {a.secondi:.0f} s, nessuna scrittura")
    async with bleak.BleakClient(dev) as c:
        await c.start_notify(FFF1, lambda _, d: log(f"FFF1 {len(d):2d}B  {bytes(d).hex(' ')}"))
        await asyncio.sleep(a.secondi)
    log(f"Fine. Registro salvato in {nome}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("dispositivo", nargs="?", default="TOORX")
    p.add_argument("--secondi", type=float, default=120)
    asyncio.run(main(p.parse_args()))
