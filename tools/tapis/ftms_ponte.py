#!/usr/bin/env python3
"""Ponte Bluetooth FTMS <-> Unreal (OSC) per FitClaude.

Legge dal tapis roulant (Fitness Machine Service 0x1826) velocità, pendenza, distanza,
tempo e battito, e li manda a Unreal via OSC/UDP. Accetta comandi di velocità e
pendenza dalla tastiera del Mac o da Unreal (OSC) e li inoltra al Control Point 0x2AD9.

Comandi:
  python3 ftms_ponte.py scansiona            # elenca i dispositivi Bluetooth vicini
  python3 ftms_ponte.py ispeziona [NOME|ID]  # servizi e caratteristiche, salva un registro
  python3 ftms_ponte.py registra [NOME|ID]   # solo ascolto (Toorx FFF1 o FTMS), nessun comando
  python3 ftms_ponte.py ponte [NOME|ID]      # collega tapis e Unreal (FTMS o protocollo Toorx)
  python3 ftms_ponte.py simula               # niente tapis: dati finti verso Unreal

Dipendenza: pip3 install bleak   (solo per scansiona/ispeziona/ponte)

Sicurezza: i comandi sono limitati da --max-velocita e --max-pendenza; la chiave
magnetica del tapis resta lo stop d'emergenza.
"""
import argparse
import asyncio
import datetime as dt
import math
import socket
import struct
import sys
import time

FTMS = "00001826-0000-1000-8000-00805f9b34fb"
HR_SERVICE = "0000180d-0000-1000-8000-00805f9b34fb"


def uuid16(short):
    return f"0000{short:04x}-0000-1000-8000-00805f9b34fb"


C_FEATURE = uuid16(0x2ACC)
C_TREADMILL = uuid16(0x2ACD)
C_SPEED_RANGE = uuid16(0x2AD4)
C_INCLINE_RANGE = uuid16(0x2AD5)
C_CONTROL = uuid16(0x2AD9)
C_STATUS = uuid16(0x2ADA)
C_HR = uuid16(0x2A37)

NOMI = {
    0x1826: "Fitness Machine (FTMS)", 0x180D: "Heart Rate", 0x180A: "Device Information",
    0x180F: "Battery", 0x1800: "Generic Access", 0x1801: "Generic Attribute",
    0x2ACC: "Fitness Machine Feature", 0x2ACD: "Treadmill Data", 0x2AD3: "Training Status",
    0x2AD4: "Supported Speed Range", 0x2AD5: "Supported Inclination Range",
    0x2AD9: "Fitness Machine Control Point", 0x2ADA: "Fitness Machine Status",
    0x2A37: "Heart Rate Measurement", 0x2A29: "Manufacturer Name", 0x2A24: "Model Number",
    0x2A26: "Firmware Revision", 0x2A00: "Device Name",
}

MACHINE_FEATURES = [
    "velocità media", "cadenza", "distanza totale", "pendenza", "dislivello", "passo",
    "livello resistenza", "potenza", "energia", "battito", "MET", "tempo trascorso",
    "tempo rimanente", "forza sul nastro", "user data",
]
TARGET_FEATURES = [
    "velocità", "pendenza", "resistenza", "potenza", "battito", "energia", "passi",
    "pedalate", "distanza", "tempo", "tempo in zone 2", "tempo in zone 3", "tempo in zone 5",
    "bici indoor", "ruota", "cadenza", "watt"
]

RISULTATI = {1: "ok", 2: "comando non supportato", 3: "parametro non valido",
             4: "operazione fallita", 5: "controllo non permesso"}
OPCODE = {0x00: "richiesta controllo", 0x01: "reset", 0x02: "velocità", 0x03: "pendenza",
          0x07: "avvio", 0x08: "stop/pausa"}


# --------------------------------------------------------------------------- FTMS

def parse_treadmill_data(data: bytes) -> dict:
    """Decodifica Treadmill Data (0x2ACD), specifica FTMS 1.0."""
    out = {}
    if len(data) < 2:
        return out
    flags = data[0] | data[1] << 8
    i = 2

    def take(fmt):
        nonlocal i
        size = struct.calcsize(fmt)
        if i + size > len(data):
            raise IndexError
        v = struct.unpack_from(fmt, data, i)[0]
        i += size
        return v

    def u24():
        nonlocal i
        if i + 3 > len(data):
            raise IndexError
        v = data[i] | data[i + 1] << 8 | data[i + 2] << 16
        i += 3
        return v

    has = lambda bit: bool(flags & (1 << bit))
    try:
        if not has(0):
            out["velocita"] = take("<H") / 100
        if has(1):
            out["velocita_media"] = take("<H") / 100
        if has(2):
            out["distanza"] = u24()
        if has(3):
            out["pendenza"] = take("<h") / 10
            take("<h")
        if has(4):
            out["dislivello"] = take("<H") / 10
            take("<H")
        if has(5):
            take("<B")
        if has(6):
            take("<B")
        if has(7):
            e = take("<H")
            if e != 0xFFFF:
                out["kcal"] = e
            take("<H"); take("<B")
        if has(8):
            hr = take("<B")
            if hr:
                out["battito"] = hr
        if has(9):
            take("<B")
        if has(10):
            out["tempo"] = take("<H")
        if has(11):
            take("<H")
        if has(12):
            take("<h"); out["watt"] = take("<h")
    except IndexError:
        out["troncato"] = True
    return out


def parse_range(data: bytes, scale: float, signed: bool):
    if len(data) < 4:
        return None
    lo, hi = struct.unpack_from("<hh" if signed else "<HH", data, 0)
    return lo * scale, hi * scale


def parse_features(data: bytes):
    if len(data) < 8:
        return [], []
    m, t = struct.unpack_from("<II", data, 0)
    return ([n for b, n in enumerate(MACHINE_FEATURES) if m & (1 << b)],
            [n for b, n in enumerate(TARGET_FEATURES) if t & (1 << b)])


def cmd_speed(kmh):
    return bytes([0x02]) + struct.pack("<H", int(round(kmh * 100)))


def cmd_incline(pct):
    return bytes([0x03]) + struct.pack("<h", int(round(pct * 10)))



# --------------------------------------------------------------------------- Toorx (ChangYow)
# Protocollo proprietario dei moduli TRX APP GATE (ChangYow SI3006): servizio 0xFFF0,
# FFF1 = notifiche dati, FFF2 = comandi. Ricavato dal codice aperto di QZ (qdomyos-zwift,
# trxappgateusbtreadmill.cpp). Pacchetto: F0 <cmd> <disp> D3 <dati…> <somma byte & 0xFF>.
# I valori numerici sono "+1" (0 si scrive 0x01). Comando di velocità: non noto (QZ non lo ha).
# Verificato anche con github.com/d-lebed/ha-iconsole docs/PROTOCOL.md (revisione D2):
# - scritture su FFF2 SENZA risposta (con risposta vengono ignorate);
# - il seriale DIS 0x2A25 "CC.MM" dà client e meter (sul filo +1): "22.D2" -> 0x23 0xD3;
# - F0 BF .. 03 = tastiera bloccata: rimandare A3 + A4 + AF(02);
# - stop: A5 stato 2, poi stato 3 due volte, poi disconnessione.

C_TRX_DATA = uuid16(0xFFF1)
C_TRX_CMD = uuid16(0xFFF2)


def trx_pkt(*body):
    b = bytes([0xF0, *body])
    return b + bytes([sum(b) & 0xFF])


def trx_init_lettura(dev, mid=0xD3):
    """Avvio in SOLA LETTURA (come la modalità read-only di ha-iconsole): handshake A0 e limiti A1.
    Nessun A3/A4/A5/AF: sul Mirage C80 la sequenza completa di QZ ha fatto partire il nastro da solo."""
    return [trx_pkt(0xA0, 0x01, 0x01), trx_pkt(0xA0, dev, mid), trx_pkt(0xA1, dev, mid)]


def trx_init(dev):
    """Sequenza completa di QZ. NON USARLA sul C80: ha avviato il nastro da sola (7/12/2026).
    Resta solo come riferimento."""
    seq = [trx_pkt(0xA0, 0x01, 0x01),
           trx_pkt(0xA5, dev, 0xD3, 0x04),
           trx_pkt(0xA0, dev, 0xD3),
           trx_pkt(0xA1, dev, 0xD3),
           trx_pkt(0xA0, dev, 0xD3) if dev == 0x01 else None,
           trx_pkt(0xA3, dev, 0xD3, 0x01, 0x15, 0x01, 0x02, 0x51, 0x01, 0x51),
           trx_pkt(0xA4, dev, 0xD3, *([0x01] * 11)),
           trx_pkt(0xAF, dev, 0xD3, 0x02)]
    return [x for x in seq if x]


def trx_poll(dev):
    return trx_pkt(0xA2, dev, 0xD3)


def trx_incline(pct, dev=0x01):
    # livelli interi
    return trx_pkt(0xAC, dev, 0xD3, int(round(pct)) + 1, 0x64, 0x64)


def trx_state(dev, raw):
    """A5: 1 avvio, 2 stop, 3 reset, 4 pausa (sul filo +1)."""
    return trx_pkt(0xA5, dev, 0xD3, raw + 1)


def trx_start(dev):
    return trx_state(dev, 1)


def trx_unlock_seq(dev):
    return [trx_pkt(0xA3, dev, 0xD3, 0x01, 0x15, 0x01, 0x02, 0x51, 0x01, 0x51),
            trx_pkt(0xA4, dev, 0xD3, *([0x01] * 11)),
            trx_pkt(0xAF, dev, 0xD3, 0x02)]


def trx_dev_from_serial(serial: str):
    """'22.D2' -> 0x23 (client sul filo). None se non leggibile."""
    try:
        cid, mid = serial.strip().split(".")
        return (int(cid, 16) + 1) & 0xFF, (int(mid, 16) + 1) & 0xFF
    except ValueError:
        return None


def parse_trx(p: bytes) -> dict:
    """Telemetria di 19 byte che inizia con F0 B2."""
    if len(p) != 19 or p[0] != 0xF0 or p[1] != 0xB2:
        return {}
    m = lambda i: p[i] - 1
    return {
        "tempo": m(4) + m(5) * 60,
        "distanza": (m(6) * 100 + m(7)) * 10,          # QZ: km con 2 decimali -> metri
        "kcal": m(8) * 100 + m(9),
        "battito": m(10) * 100 + m(11),
        "velocita": (m(12) * 100 + m(13)) / 10,
        "pendenza": max(0, m(14)),
        "stato_nastro": m(15),          # 0 fermo, 2 in moto/conto alla rovescia, 3 pausa
        "riscaldamento": m(16),         # 1 conto alla rovescia, 3 in moto
    }


class TrxBuffer:
    """Ricompone i pacchetti F0 B2 di 19 byte anche se arrivano spezzati."""

    def __init__(self):
        self.buf = b""

    def feed(self, data: bytes):
        self.buf += data
        out = []
        while True:
            i = self.buf.find(b"\xf0\xb2")
            if i < 0:
                self.buf = self.buf[-1:] if self.buf.endswith(b"\xf0") else b""
                return out
            if len(self.buf) - i < 19:
                self.buf = self.buf[i:]
                return out
            out.append(self.buf[i:i + 19])
            self.buf = self.buf[i + 19:]


# --------------------------------------------------------------------------- OSC minimale

def _osc_str(s: str) -> bytes:
    b = s.encode() + b"\0"
    return b + b"\0" * (-len(b) % 4)


def osc_message(address: str, *args) -> bytes:
    tags, payload = ",", b""
    for a in args:
        if isinstance(a, float):
            tags += "f"; payload += struct.pack(">f", a)
        elif isinstance(a, int):
            tags += "i"; payload += struct.pack(">i", a)
        else:
            tags += "s"; payload += _osc_str(str(a))
    return _osc_str(address) + _osc_str(tags) + payload


def osc_parse(packet: bytes):
    def read_str(p, i):
        end = p.index(b"\0", i)
        s = p[i:end].decode(errors="replace")
        return s, (end + 4) & ~3
    addr, i = read_str(packet, 0)
    tags, i = read_str(packet, i) if i < len(packet) else (",", i)
    args = []
    for t in tags[1:]:
        if t == "f":
            args.append(struct.unpack_from(">f", packet, i)[0]); i += 4
        elif t == "i":
            args.append(struct.unpack_from(">i", packet, i)[0]); i += 4
        elif t == "s":
            s, i = read_str(packet, i); args.append(s)
    return addr, args


class Unreal:
    """Invia i dati a Unreal e riceve i comandi da Unreal (OSC su UDP)."""

    def __init__(self, host, porta_out, porta_in, on_command):
        self.dest = (host, porta_out)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.porta_in = porta_in
        self.on_command = on_command

    def send(self, stato: dict):
        for k in ("velocita", "pendenza", "distanza", "tempo", "battito"):
            if k in stato:
                v = stato[k]
                self.sock.sendto(osc_message(f"/fitclaude/tapis/{k}", float(v)), self.dest)

    def send_text(self, k, text):
        self.sock.sendto(osc_message(f"/fitclaude/tapis/{k}", text), self.dest)

    async def listen(self):
        loop = asyncio.get_running_loop()
        ponte = self

        class P(asyncio.DatagramProtocol):
            def datagram_received(self, data, addr):
                try:
                    a, args = osc_parse(data)
                except Exception:
                    return
                if a.startswith("/fitclaude/comando/"):
                    ponte.on_command(a.rsplit("/", 1)[1], args[0] if args else None, "Unreal")

        await loop.create_datagram_endpoint(P, local_addr=("0.0.0.0", self.porta_in))


# --------------------------------------------------------------------------- registro

class Registro:
    def __init__(self, nome):
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.path = f"{nome}_{stamp}.txt"
        self.f = open(self.path, "w", encoding="utf-8")

    def __call__(self, *parts):
        line = " ".join(str(p) for p in parts)
        print(line, flush=True)
        self.f.write(f"{dt.datetime.now():%H:%M:%S} {line}\n")
        self.f.flush()


def short_name(uuid: str) -> str:
    try:
        if uuid.endswith("-0000-1000-8000-00805f9b34fb"):
            n = int(uuid[4:8], 16)
            return f"0x{n:04X} {NOMI.get(n, '')}".strip()
    except ValueError:
        pass
    return uuid


# --------------------------------------------------------------------------- comandi

def need_bleak():
    try:
        import bleak  # noqa: F401
        return bleak
    except ImportError:
        sys.exit("Manca la libreria bleak. Installa con:  pip3 install bleak")


async def scansiona(args):
    bleak = need_bleak()
    log = Registro("scansione")
    log(f"Scansione per {args.secondi} s… (tieni il tapis acceso, con il modulo inserito)")
    found = await bleak.BleakScanner.discover(timeout=args.secondi, return_adv=True)
    for dev, adv in sorted(found.values(), key=lambda x: -(x[1].rssi or -999)):
        servizi = [short_name(u) for u in adv.service_uuids]
        ftms = "  <-- FTMS!" if FTMS in adv.service_uuids else ""
        log(f"{adv.rssi:>4} dBm  {dev.name or adv.local_name or '(senza nome)':<28} {dev.address}  {', '.join(servizi)}{ftms}")
    log(f"Registro salvato in {log.path}")


async def trova(bleak, chi, log):
    if chi:
        dev = await bleak.BleakScanner.find_device_by_filter(
            lambda d, a: chi.lower() in (d.name or a.local_name or "").lower() or d.address.lower() == chi.lower(),
            timeout=15)
    else:
        log("Cerco un dispositivo che annunci FTMS (0x1826)…")
        dev = await bleak.BleakScanner.find_device_by_filter(
            lambda d, a: FTMS in a.service_uuids, timeout=15)
    if not dev:
        sys.exit("Nessun tapis trovato. Prova 'scansiona' e poi indica nome o ID.")
    log(f"Trovato: {dev.name} ({dev.address})")
    return dev


async def ispeziona(args):
    bleak = need_bleak()
    log = Registro("ispezione")
    dev = await trova(bleak, args.dispositivo, log)
    async with bleak.BleakClient(dev) as client:
        for s in client.services:
            log(f"SERVIZIO {short_name(s.uuid)}")
            for c in s.characteristics:
                log(f"   car. {short_name(c.uuid):<45} [{', '.join(c.properties)}]")
                if "read" in c.properties:
                    try:
                        v = bytes(await client.read_gatt_char(c))
                        extra = ""
                        if c.uuid == C_FEATURE:
                            m, t = parse_features(v)
                            extra = f"\n        dati: {', '.join(m)}\n        comandabili: {', '.join(t) or 'NESSUNO'}"
                        elif c.uuid == C_SPEED_RANGE:
                            extra = " -> velocità %.1f–%.1f km/h" % parse_range(v, 0.01, False)
                        elif c.uuid == C_INCLINE_RANGE:
                            extra = " -> pendenza %.1f–%.1f %%" % parse_range(v, 0.1, True)
                        elif all(32 <= b < 127 for b in v) and v:
                            extra = f' -> "{v.decode()}"'
                        log(f"        valore {v.hex(' ')}{extra}")
                    except Exception as e:
                        log(f"        (lettura fallita: {e})")
        if any(s.uuid == FTMS for s in client.services):
            log("Esito: il tapis espone FTMS. Ascolto Treadmill Data per 10 s (cammina piano)…")
            await client.start_notify(C_TREADMILL, lambda _, d: log(f"   2ACD {bytes(d).hex(' ')} -> {parse_treadmill_data(bytes(d))}"))
            await asyncio.sleep(10)
        else:
            log("Esito: il tapis NON espone FTMS. Manda questo registro a Claude.")
    log(f"Registro salvato in {log.path}  (mandalo a Claude)")


async def registra(args):
    """Solo ascolto di FFF1 (Toorx) senza scrivere niente: utile per capire se il modulo parla da solo."""
    bleak = need_bleak()
    log = Registro("registra")
    dev = await trova(bleak, args.dispositivo, log)
    async with bleak.BleakClient(dev) as c:
        nomi = {ch.uuid for s in c.services for ch in s.characteristics}
        target = C_TRX_DATA if C_TRX_DATA in nomi else C_TREADMILL
        log(f"Ascolto {short_name(target)} per {args.secondi:.0f} s, senza inviare comandi…")
        buf = TrxBuffer()

        def cb(_, d):
            d = bytes(d)
            dec = [parse_trx(p) for p in buf.feed(d)] if target == C_TRX_DATA else [parse_treadmill_data(d)]
            log(f"   {d.hex(' ')}  {dec if dec else ''}")
        await c.start_notify(target, cb)
        await asyncio.sleep(args.secondi)
    log(f"Registro salvato in {log.path}  (mandalo a Claude)")


class Ponte:
    def __init__(self, args, log):
        self.args, self.log = args, log
        self.client = None
        self.ha_controllo = False
        self.coda = []
        self.stato = {}
        self.target_v = None
        self.unreal = Unreal(args.host, args.porta_unreal, args.porta_comandi, self.comando)
        self.ultimo_print = 0
        self.toorx = False
        self.trx_dev = 0x23 if args.toorx30 else 0x01
        self.trx_buf = TrxBuffer()
        self.trx_ricevuti = 0
        self.trx_confermato = False
        self.trx_in_frenata = False
        self.trx_stato = None

    # dati in arrivo -------------------------------------------------------
    def on_data(self, _, data):
        d = parse_treadmill_data(bytes(data))
        self.stato.update(d)
        self.unreal.send(d)
        if time.monotonic() - self.ultimo_print > 1:
            self.ultimo_print = time.monotonic()
            s = self.stato
            print(f"\r{s.get('velocita', 0):5.1f} km/h  {s.get('pendenza', 0):4.1f} %  "
                  f"{s.get('distanza', 0):6.0f} m  {s.get('tempo', 0):5.0f} s  "
                  f"♥ {s.get('battito', '-')}   > ", end="", flush=True)

    def on_trx(self, _, data):
        b = bytes(data)
        self.trx_grezzi = getattr(self, "trx_grezzi", 0) + 1
        if self.trx_grezzi <= 20 or (len(b) > 1 and b[0] == 0xF0 and b[1] != 0xB2):
            self.log(f"\n[FFF1 #{self.trx_grezzi}] {b.hex(' ')}")
        if len(b) >= 6 and b[0] == 0xF0 and b[1] == 0xBF:
            self.log(f"\n[tapis] stato tastiera: {b[4] - 1} (nessuno sblocco automatico)")
        for p in self.trx_buf.feed(b):
            d = parse_trx(p)
            if not d:
                continue
            if time.monotonic() - getattr(self, "trx_ultimo_log", 0) >= 1:
                self.trx_ultimo_log = time.monotonic()
                self.log.f.write(f"{dt.datetime.now():%H:%M:%S} B2 {p.hex(' ')} {d}\n")
                self.log.f.flush()
            self.trx_ricevuti += 1
            st, wu = d.pop("stato_nastro"), d.pop("riscaldamento")
            if (st, wu) != self.trx_stato:
                self.trx_stato = (st, wu)
                nome = {0: "fermo", 2: "in moto", 3: "in pausa"}.get(st, f"stato {st}")
                self.log(f"\n[tapis] {nome} (fase {wu})")
                self.unreal.send_text("evento", nome)
            v = d["velocita"]
            if st == 2 and wu == 3:
                self.trx_in_frenata = True          # in moto: velocità vera
            elif self.trx_in_frenata and v > 1.0 and v <= self.stato.get("velocita", 0) + 0.05:
                pass                                # dopo STOP il nastro rallenta: inoltra la velocità reale
            else:
                # fermo o conto alla rovescia: la console riporta la velocità minima (1,0 km/h)
                self.trx_in_frenata = False
                d["velocita"] = 0.0
            if not d.get("battito"):
                d.pop("battito", None)
            d["velocita"] = self.frena(d["velocita"])
            self.on_data_dict(d)

    def frena(self, v):
        """Il nastro rallenta più piano di quanto dica la console: la velocità inviata scende
        al massimo di --frenata km/h al secondo (in salita passa subito)."""
        ora = time.monotonic()
        prec, t = getattr(self, "v_inviata", 0.0), getattr(self, "t_inviata", ora)
        if v < prec:
            v = max(v, prec - self.args.frenata * (ora - t))
            if v < 0.3:
                v = 0.0
        self.v_inviata, self.t_inviata = v, ora
        return v

    def on_data_dict(self, d):
        self.stato.update(d)
        self.unreal.send(d)
        if time.monotonic() - self.ultimo_print > 1:
            self.ultimo_print = time.monotonic()
            s = self.stato
            print(f"\r{s.get('velocita', 0):5.1f} km/h  {s.get('pendenza', 0):4.1f} %  "
                  f"{s.get('distanza', 0):6.0f} m  {s.get('tempo', 0):5.0f} s  "
                  f"♥ {s.get('battito', '-')}   > ", end="", flush=True)

    def on_hr(self, _, data):
        b = bytes(data)
        if len(b) >= 2:
            hr = b[1] | (b[2] << 8 if b[0] & 1 and len(b) >= 3 else 0)
            self.stato["battito"] = hr
            self.unreal.send({"battito": hr})

    def on_status(self, _, data):
        self.log(f"\n[stato tapis] {bytes(data).hex(' ')}")
        self.unreal.send_text("evento", bytes(data).hex())

    def on_control(self, _, data):
        b = bytes(data)
        if len(b) >= 3 and b[0] == 0x80:
            op, res = b[1], b[2]
            self.log(f"\n[risposta] {OPCODE.get(op, hex(op))}: {RISULTATI.get(res, res)}")
            self.unreal.send_text("risposta", f"{OPCODE.get(op, hex(op))}:{RISULTATI.get(res, res)}")
            if op == 0x00:
                self.ha_controllo = res == 1
                if not self.ha_controllo:
                    self.log("Il tapis non accetta comandi: resta la sola lettura.")
                    self.coda.clear()

    # comandi -------------------------------------------------------------
    def comando(self, nome, valore, origine):
        if self.toorx:
            return self.comando_trx(nome, valore, origine)
        a = self.args
        try:
            if nome in ("velocita", "v"):
                v = max(0.0, min(float(valore), a.max_velocita))
                self.target_v = v
                self.invia(cmd_speed(v), f"velocità {v:.1f} km/h", origine)
            elif nome in ("pendenza", "p"):
                p = max(0.0, min(float(valore), a.max_pendenza))
                self.invia(cmd_incline(p), f"pendenza {p:.1f} %", origine)
            elif nome in ("+", "-"):
                base = self.target_v if self.target_v is not None else self.stato.get("velocita", 0)
                self.comando("velocita", base + (0.5 if nome == "+" else -0.5), origine)
            elif nome in ("avvia", "a"):
                self.invia(bytes([0x07]), "avvio", origine)
            elif nome in ("pausa",):
                self.invia(bytes([0x08, 0x02]), "pausa", origine)
            elif nome in ("stop", "s"):
                self.invia(bytes([0x08, 0x01]), "stop", origine)
            else:
                self.log(f"\nComando sconosciuto: {nome}")
        except (TypeError, ValueError):
            self.log(f"\nValore non valido per {nome}: {valore}")

    def comando_trx(self, nome, valore, origine):
        if not self.args.comandi:
            self.log(f"\n[{origine}] {nome}: ponte in SOLA LETTURA, nessun comando inviato al tapis. "
                     "Usa la console e la chiave magnetica.")
            self.unreal.send_text("risposta", f"{nome}:sola lettura")
            return
        try:
            if nome in ("pendenza", "p"):
                p = max(0, min(int(round(float(valore))), int(self.args.max_pendenza)))
                self.invia_trx(trx_incline(p, self.trx_dev), f"pendenza {p} %", origine)
            elif nome in ("avvia", "a"):
                self.invia_trx(trx_start(self.trx_dev), "avvio nastro", origine)
            elif nome in ("stop", "s"):
                self.log(f"\n[{origine}] -> STOP: stop, reset, reset e disconnessione")
                asyncio.get_running_loop().create_task(self.stop_trx())
            elif nome in ("velocita", "v", "+", "-"):
                self.log(f"\n[{origine}] velocità: questo modulo Toorx non ha un comando di velocità noto. "
                         "Cambiala dalla console.")
                self.unreal.send_text("risposta", "velocita:comando non supportato")
            elif nome == "pausa":
                self.invia_trx(trx_state(self.trx_dev, 4), "pausa", origine)
            else:
                self.log(f"\nComando sconosciuto: {nome}")
        except (TypeError, ValueError):
            self.log(f"\nValore non valido per {nome}: {valore}")

    def invia_trx(self, payload, descr, origine):
        self.log(f"\n[{origine}] -> {descr}  ({payload.hex(' ')})")
        self.scrivi_trx([payload], descr)

    def scrivi_trx(self, pkts, descr):
        if self.client is None:
            return

        async def go():
            try:
                for pk in pkts:
                    await self.client.write_gatt_char(C_TRX_CMD, pk, response=False)
                    await asyncio.sleep(0.15)
            except Exception as e:
                self.log(f"\nScrittura fallita ({descr}): {e}")
        asyncio.get_running_loop().create_task(go())

    async def stop_trx(self):
        c = self.client
        try:
            for raw in (2, 3, 3):
                await c.write_gatt_char(C_TRX_CMD, trx_state(self.trx_dev, raw), response=False)
                await asyncio.sleep(0.2)
        finally:
            await c.disconnect()
            self.log("\nDisconnesso per fermare il nastro. Rilancia il ponte per ricollegarti.")

    async def avvia_trx(self, c):
        """Collega il protocollo Toorx: sequenza di avvio, poi interrogazione ogni 500 ms."""
        self.toorx = True
        await c.start_notify(C_TRX_DATA, self.on_trx)
        devs = [self.trx_dev] if self.args.toorx30 else [0x01, 0x23]
        try:
            serial = bytes(await c.read_gatt_char(uuid16(0x2A25))).decode(errors="replace")
            ids = trx_dev_from_serial(serial)
            if ids and not self.args.toorx30:
                self.log(f"Seriale {serial}: client 0x{ids[0]:02X}, meter 0x{ids[1]:02X}")
                if ids[1] != 0xD3:
                    self.log("Attenzione: revisione diversa da D2, i comandi potrebbero non valere.")
                devs = [ids[0]]
        except Exception:
            pass
        for dev in devs:
            self.trx_dev = dev
            self.log(f"Protocollo Toorx (FFF0), client 0x{dev:02X}: sola lettura (A0, A1, poi A2 ogni 500 ms)…")
            for pkt in trx_init_lettura(dev):
                await c.write_gatt_char(C_TRX_CMD, pkt, response=False)
                await asyncio.sleep(0.35)
            t0 = time.monotonic()
            while time.monotonic() - t0 < 4:
                await c.write_gatt_char(C_TRX_CMD, trx_poll(dev), response=False)
                await asyncio.sleep(0.5)
                if self.trx_ricevuti:
                    self.log(f"Dati Toorx ricevuti (variante 0x{dev:02X}).")
                    return
        self.log("Nessun dato dal protocollo Toorx. Manda il registro a Claude.")

    async def poll_trx(self, c):
        while c.is_connected:
            try:
                await c.write_gatt_char(C_TRX_CMD, trx_poll(self.trx_dev), response=False)
            except Exception as e:
                self.log(f"\nInterrogazione fallita: {e}")
            await asyncio.sleep(0.5)

    def invia(self, payload, descr, origine):
        self.log(f"\n[{origine}] -> {descr}")
        if self.client is None:
            return
        asyncio.get_running_loop().create_task(self._write(payload))

    async def _write(self, payload):
        try:
            if not self.ha_controllo:
                await self.client.write_gatt_char(C_CONTROL, bytes([0x00]), response=True)
                await asyncio.sleep(0.3)
            await self.client.write_gatt_char(C_CONTROL, payload, response=True)
        except Exception as e:
            self.log(f"\nScrittura fallita: {e}")

    def tastiera(self):
        loop = asyncio.get_running_loop()

        def leggi():
            line = sys.stdin.readline().strip()
            if not line:
                return
            if line == "q":
                for t in asyncio.all_tasks(loop):
                    t.cancel()
                return
            parts = line.split()
            self.comando(parts[0], parts[1] if len(parts) > 1 else None, "tastiera")
        try:
            loop.add_reader(sys.stdin, leggi)
        except (PermissionError, OSError, ValueError):
            self.log("(tastiera non disponibile: comandi solo da Unreal)")

    async def run(self):
        bleak = need_bleak()
        dev = await trova(bleak, self.args.dispositivo, self.log)
        await self.unreal.listen()
        self.tastiera()
        self.log(AIUTO)
        async with bleak.BleakClient(dev, disconnected_callback=lambda _: self.log("\nTapis disconnesso.")) as c:
            self.client = c
            nomi = {ch.uuid for s in c.services for ch in s.characteristics}
            if C_TREADMILL not in nomi or self.args.toorx:
                if C_TRX_DATA in nomi and C_TRX_CMD in nomi:
                    self.unreal.send_text("connesso", dev.name or dev.address)
                    await self.avvia_trx(c)
                    await self.poll_trx(c)
                    return
                sys.exit("Il dispositivo non ha né FTMS né il canale Toorx FFF0. Usa 'ispeziona' e manda il registro.")
            await c.start_notify(C_TREADMILL, self.on_data)
            for uuid, cb in ((C_CONTROL, self.on_control), (C_STATUS, self.on_status), (C_HR, self.on_hr)):
                if uuid in nomi:
                    try:
                        await c.start_notify(uuid, cb)
                    except Exception as e:
                        self.log(f"Notifiche {short_name(uuid)} non attive: {e}")
            if C_CONTROL not in nomi:
                self.log("Il tapis non ha il Control Point: solo lettura.")
            self.unreal.send_text("connesso", dev.name or dev.address)
            while c.is_connected:
                await asyncio.sleep(0.5)


AIUTO = """
Comandi (scrivi e premi Invio):  v 5.5  velocità | p 2  pendenza | + / -  ±0,5 km/h
                                 a  avvia | s  stop | pausa | q  esci
La chiave magnetica del tapis resta lo stop d'emergenza.
"""


async def ponte(args):
    log = Registro("ponte")
    await Ponte(args, log).run()


async def simula(args):
    """Dati finti verso Unreal, per provare la scena senza tapis. Accetta gli stessi comandi."""
    log = Registro("simulazione")
    p = Ponte(args, log)
    stato = {"velocita": 0.0, "pendenza": 0.0, "distanza": 0.0, "tempo": 0}
    target = {"v": 4.0, "p": 0.0}

    def comando(nome, valore, origine):
        log(f"\n[{origine}] {nome} {valore if valore is not None else ''}")
        try:
            if nome in ("velocita", "v"):
                target["v"] = max(0.0, min(float(valore), args.max_velocita))
            elif nome in ("pendenza", "p"):
                target["p"] = max(0.0, min(float(valore), args.max_pendenza))
            elif nome in ("+", "-"):
                target["v"] = max(0.0, min(target["v"] + (0.5 if nome == "+" else -0.5), args.max_velocita))
            elif nome in ("stop", "s", "pausa"):
                target["v"] = 0.0
            elif nome in ("avvia", "a"):
                target["v"] = max(target["v"], 2.0)
        except (TypeError, ValueError):
            pass
    p.comando = comando
    p.unreal.on_command = comando
    await p.unreal.listen()
    p.tastiera()
    log(AIUTO)
    t0 = time.monotonic()
    while True:
        await asyncio.sleep(0.25)
        # il nastro accelera/decelera come quello vero: circa 0,5 km/h al secondo
        dv = target["v"] - stato["velocita"]
        stato["velocita"] += max(-0.125, min(0.125, dv))
        stato["pendenza"] += max(-0.1, min(0.1, target["p"] - stato["pendenza"]))
        stato["distanza"] += stato["velocita"] / 3.6 * 0.25
        stato["tempo"] = int(time.monotonic() - t0)
        stato["battito"] = int(90 + stato["velocita"] * 6 + stato["pendenza"] * 2 + 3 * math.sin(stato["tempo"] / 7))
        p.stato["battito"] = stato["battito"]
        p.on_data(None, _encode(stato))
        p.unreal.send({"battito": stato["battito"]})


def _encode(s):
    """Codifica uno stato come Treadmill Data reale (serve anche per i test)."""
    flags = (1 << 2) | (1 << 3) | (1 << 10)
    return (struct.pack("<HH", flags, int(round(s["velocita"] * 100)))
            + struct.pack("<I", int(s["distanza"]))[:3]
            + struct.pack("<hh", int(round(s["pendenza"] * 10)), 0)
            + struct.pack("<H", s["tempo"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", choices=["scansiona", "ispeziona", "registra", "ponte", "simula"])
    ap.add_argument("dispositivo", nargs="?", help="nome (anche parziale) o ID del tapis")
    ap.add_argument("--secondi", type=float, default=10)
    ap.add_argument("--host", default="127.0.0.1", help="computer con Unreal")
    ap.add_argument("--porta-unreal", type=int, default=8000, help="porta OSC su cui ascolta Unreal")
    ap.add_argument("--porta-comandi", type=int, default=8001, help="porta OSC per i comandi da Unreal")
    ap.add_argument("--max-velocita", type=float, default=8.0)
    ap.add_argument("--max-pendenza", type=float, default=6.0)
    ap.add_argument("--toorx", action="store_true", help="usa il protocollo Toorx FFF0 anche se c'è FTMS")
    ap.add_argument("--toorx30", action="store_true", help="forza la variante 0x23 del protocollo Toorx")
    ap.add_argument("--frenata", type=float, default=0.55,
                    help="Toorx: km/h al secondo con cui la scena rallenta dopo STOP (più basso = si ferma dopo)")
    ap.add_argument("--comandi", action="store_true",
                    help="Toorx: abilita pendenza/avvio/pausa/stop. Senza, il ponte è in sola lettura.")
    args = ap.parse_args()
    try:
        asyncio.run({"scansiona": scansiona, "ispeziona": ispeziona, "registra": registra, "ponte": ponte, "simula": simula}[args.modo](args))
    except (KeyboardInterrupt, asyncio.CancelledError):
        print("\nFine.")


if __name__ == "__main__":
    main()
