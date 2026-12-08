// Lettura Bluetooth del tapis Toorx (servizio FFF0) direttamente sull'iPad, in SOLA LETTURA.
// Porta in Objective-C++ la parte Toorx di tools/tapis/ftms_ponte.py.
//
// Sicurezza: si scrivono su FFF2 soltanto i pacchetti A0 (handshake), A1 (limiti) e A2 (interrogazione).
// Nessun A3/A4/A5/AF/AC: sul Mirage C80 la sequenza completa di avvio ha fatto partire il nastro da solo
// (7/12/2026). La funzione Scrivi rifiuta qualunque altro comando.
//
// I dati vanno a Unreal come pacchetti OSC su 127.0.0.1:8000, gli stessi del ponte del Mac
// (/fitclaude/tapis/velocita, /fitclaude/tapis/pendenza): BP_Camminata non cambia e l'OSC dal Mac resta
// una riserva (se il ponte del Mac è collegato al tapis, l'iPad non lo trova e resta in ricerca).
// Uno stato discreto compare in un angolo dello schermo.

#import <Foundation/Foundation.h>
#import <CoreBluetooth/CoreBluetooth.h>
#import <UIKit/UIKit.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>


// Registro: NSLog e anche Documents/FitClaudeNativo.log (si legge dal Mac con devicectl).
void FitClaudeLog(const char* Testo);
void FitClaudeLog(const char* Testo)
{
	static NSFileHandle* F = nil;
	static dispatch_queue_t Coda = dispatch_queue_create("fitclaude.log", DISPATCH_QUEUE_SERIAL);
	NSString* t = [NSString stringWithUTF8String:Testo ?: ""];
	NSLog(@"[FitClaude] %@", t);
	NSDate* ora = [NSDate date];
	dispatch_async(Coda, ^{
		if (!F)
		{
			NSString* dir = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES).firstObject;
			NSString* path = [dir stringByAppendingPathComponent:@"FitClaudeNativo.log"];
			[[NSData data] writeToFile:path atomically:NO];   // nuovo a ogni avvio
			F = [NSFileHandle fileHandleForWritingAtPath:path];
		}
		NSDateFormatter* df = [[NSDateFormatter alloc] init];
		df.dateFormat = @"HH:mm:ss.SSS";
		NSString* riga = [NSString stringWithFormat:@"%@ %@\n", [df stringFromDate:ora], t];
		[F writeData:[riga dataUsingEncoding:NSUTF8StringEncoding]];
	});
}
#define FCLOG(...) FitClaudeLog([[NSString stringWithFormat:__VA_ARGS__] UTF8String])

static const double kFrenata = 0.55;          // km/h al secondo, come --frenata del ponte
static const uint8_t kMeter = 0xD3;           // revisione D2 sul filo

@interface FCTapisBLE : NSObject <CBCentralManagerDelegate, CBPeripheralDelegate>
@end

@implementation FCTapisBLE
{
	CBCentralManager* Central;
	CBPeripheral* Tapis;
	CBCharacteristic* CharDati;     // FFF1, notify
	CBCharacteristic* CharComandi;  // FFF2, write without response
	CBCharacteristic* CharSeriale;  // 2A25
	NSTimer* Poll;
	NSMutableData* Buffer;
	NSArray<NSNumber*>* Candidati;  // client id da provare
	NSUInteger Candidato;
	uint8_t Client;
	int Ricevuti;
	NSTimeInterval UltimoDato;
	NSTimeInterval InizioProva;
	BOOL InFrenata;
	double VelocitaConsole;   // ultima velocità "vera" decisa dalla logica di stato
	double VInviata;
	NSTimeInterval TInviata;
	double Pendenza;
	int Stato, Fase;
	int Sock;
	struct sockaddr_in Dest;
	UILabel* Etichetta;
	NSString* TestoStato;
}

- (instancetype)init
{
	if ((self = [super init]))
	{
		Buffer = [NSMutableData data];
		Stato = Fase = -1;
		Sock = socket(AF_INET, SOCK_DGRAM, 0);
		memset(&Dest, 0, sizeof(Dest));
		Dest.sin_family = AF_INET;
		Dest.sin_port = htons(8000);
		Dest.sin_addr.s_addr = inet_addr("127.0.0.1");
		TestoStato = @"Tapis: avvio Bluetooth…";
		Central = [[CBCentralManager alloc] initWithDelegate:self queue:nil];
		[NSTimer scheduledTimerWithTimeInterval:1.0 target:self selector:@selector(Sorveglia) userInfo:nil repeats:YES];
	}
	return self;
}

// ------------------------------------------------------------------ OSC

static void OscStr(NSMutableData* d, const char* s)
{
	size_t n = strlen(s) + 1;
	[d appendBytes:s length:n];
	static const char zeri[4] = {0, 0, 0, 0};
	if (n % 4) [d appendBytes:zeri length:4 - n % 4];
}

- (void)InviaOSC:(const char*)Indirizzo Valore:(float)V
{
	if (Sock < 0) return;
	NSMutableData* d = [NSMutableData data];
	OscStr(d, Indirizzo);
	OscStr(d, ",f");
	uint32_t bits;
	memcpy(&bits, &V, 4);
	bits = htonl(bits);
	[d appendBytes:&bits length:4];
	sendto(Sock, d.bytes, d.length, 0, (const struct sockaddr*)&Dest, sizeof(Dest));
}

// ------------------------------------------------------------------ stato a schermo

- (void)Mostra:(NSString*)Testo
{
	TestoStato = Testo;
	[self AggiornaEtichetta];
}

- (UIWindow*)Finestra
{
	for (UIScene* s in UIApplication.sharedApplication.connectedScenes)
	{
		if (![s isKindOfClass:UIWindowScene.class]) continue;
		UIWindowScene* ws = (UIWindowScene*)s;
		if (ws.session.role != UIWindowSceneSessionRoleApplication) continue;
		for (UIWindow* w in ws.windows) if (w.isKeyWindow) return w;
		if (ws.windows.count) return ws.windows.firstObject;
	}
	return nil;
}

- (void)AggiornaEtichetta
{
	UIWindow* w = [self Finestra];
	if (!w) return;
	if (!Etichetta)
	{
		Etichetta = [[UILabel alloc] init];
		Etichetta.font = [UIFont systemFontOfSize:15 weight:UIFontWeightMedium];
		Etichetta.textColor = UIColor.whiteColor;
		Etichetta.backgroundColor = [UIColor colorWithWhite:0 alpha:0.35];
		Etichetta.layer.cornerRadius = 8;
		Etichetta.layer.masksToBounds = YES;
		Etichetta.textAlignment = NSTextAlignmentCenter;
		Etichetta.userInteractionEnabled = NO;
		Etichetta.alpha = 0.8;
	}
	if (Etichetta.superview != w) [w addSubview:Etichetta];
	[w bringSubviewToFront:Etichetta];
	Etichetta.text = TestoStato;
	CGSize sz = [Etichetta sizeThatFits:CGSizeMake(600, 40)];
	UIEdgeInsets in = w.safeAreaInsets;
	Etichetta.frame = CGRectMake(in.left + 12, in.top + 10, sz.width + 20, sz.height + 8);
}

// ------------------------------------------------------------------ Toorx

static NSData* Pacchetto(uint8_t a, uint8_t b, uint8_t c)
{
	uint8_t p[5] = {0xF0, a, b, c, 0};
	p[4] = (uint8_t)((p[0] + p[1] + p[2] + p[3]) & 0xFF);
	return [NSData dataWithBytes:p length:5];
}

- (void)Scrivi:(NSData*)Pkt
{
	const uint8_t* p = (const uint8_t*)Pkt.bytes;
	// Barriera: solo A0, A1, A2 di 5 byte. Tutto il resto (A3/A4/A5/AF/AC...) è vietato.
	if (Pkt.length != 5 || p[0] != 0xF0 || !(p[1] == 0xA0 || p[1] == 0xA1 || p[1] == 0xA2))
	{
		FCLOG(@"tapis: comando RIFIUTATO %@", Pkt);
		return;
	}
	if (!Tapis || !CharComandi || Tapis.state != CBPeripheralStateConnected) return;
	[Tapis writeValue:Pkt forCharacteristic:CharComandi type:CBCharacteristicWriteWithoutResponse];
}

- (void)Riprova
{
	[Poll invalidate];
	Poll = nil;
	CharDati = CharComandi = CharSeriale = nil;
	Tapis = nil;
	[Buffer setLength:0];
	if (Central.state == CBManagerStatePoweredOn)
	{
		[self Mostra:@"Tapis: ricerca…"];
		[Central scanForPeripheralsWithServices:nil options:nil];
	}
}

- (void)centralManagerDidUpdateState:(CBCentralManager*)c
{
	switch (c.state)
	{
		case CBManagerStatePoweredOn: [self Riprova]; break;
		case CBManagerStatePoweredOff: [self Mostra:@"Tapis: Bluetooth spento"]; break;
		case CBManagerStateUnauthorized: [self Mostra:@"Tapis: Bluetooth non autorizzato (Impostazioni)"]; break;
		case CBManagerStateUnsupported: [self Mostra:@"Tapis: Bluetooth non disponibile"]; break;
		default: break;
	}
}

- (void)centralManager:(CBCentralManager*)c didDiscoverPeripheral:(CBPeripheral*)p advertisementData:(NSDictionary*)ad RSSI:(NSNumber*)rssi
{
	NSString* nome = ad[CBAdvertisementDataLocalNameKey] ?: p.name;
	if (!nome || ![nome.uppercaseString hasPrefix:@"TOORX"] || Tapis) return;
	FCLOG(@"tapis: trovato %@ (RSSI %@)", nome, rssi);
	[c stopScan];
	Tapis = p;
	p.delegate = self;
	[self Mostra:[NSString stringWithFormat:@"Tapis: collegamento a %@…", nome]];
	[c connectPeripheral:p options:nil];
}

- (void)centralManager:(CBCentralManager*)c didConnectPeripheral:(CBPeripheral*)p
{
	[p discoverServices:@[[CBUUID UUIDWithString:@"FFF0"], [CBUUID UUIDWithString:@"180A"]]];
}

- (void)centralManager:(CBCentralManager*)c didFailToConnectPeripheral:(CBPeripheral*)p error:(NSError*)e
{
	FCLOG(@"tapis: connessione fallita: %@", e);
	[self performSelector:@selector(Riprova) withObject:nil afterDelay:2.0];
}

- (void)centralManager:(CBCentralManager*)c didDisconnectPeripheral:(CBPeripheral*)p error:(NSError*)e
{
	FCLOG(@"tapis: disconnesso: %@", e);
	BOOL eraInUso = Ricevuti > 0;
	Ricevuti = 0;
	InFrenata = NO;
	Stato = Fase = -1;
	if (eraInUso)
	{
		// Niente più dati: Unreal rallenta da sé (RallentamentoTapis) fino a fermarsi.
		VInviata = 0;
		[self InviaOSC:"/fitclaude/tapis/velocita" Valore:0];
	}
	[self Mostra:@"Tapis: disconnesso"];
	[self performSelector:@selector(Riprova) withObject:nil afterDelay:2.0];
}

- (void)peripheral:(CBPeripheral*)p didDiscoverServices:(NSError*)e
{
	BOOL fff0 = NO;
	for (CBService* s in p.services)
	{
		if ([s.UUID isEqual:[CBUUID UUIDWithString:@"FFF0"]])
		{
			fff0 = YES;
			[p discoverCharacteristics:@[[CBUUID UUIDWithString:@"FFF1"], [CBUUID UUIDWithString:@"FFF2"]] forService:s];
		}
		else if ([s.UUID isEqual:[CBUUID UUIDWithString:@"180A"]])
			[p discoverCharacteristics:@[[CBUUID UUIDWithString:@"2A25"]] forService:s];
	}
	if (!fff0)
	{
		[self Mostra:@"Tapis: servizio Toorx (FFF0) assente"];
		[Central cancelPeripheralConnection:p];
	}
}

- (void)peripheral:(CBPeripheral*)p didDiscoverCharacteristicsForService:(CBService*)s error:(NSError*)e
{
	for (CBCharacteristic* ch in s.characteristics)
	{
		if ([ch.UUID isEqual:[CBUUID UUIDWithString:@"FFF1"]]) CharDati = ch;
		else if ([ch.UUID isEqual:[CBUUID UUIDWithString:@"FFF2"]]) CharComandi = ch;
		else if ([ch.UUID isEqual:[CBUUID UUIDWithString:@"2A25"]]) CharSeriale = ch;
	}
	if ([s.UUID isEqual:[CBUUID UUIDWithString:@"FFF0"]])
	{
		if (!CharDati || !CharComandi)
		{
			[self Mostra:@"Tapis: caratteristiche FFF1/FFF2 assenti"];
			return;
		}
		[p setNotifyValue:YES forCharacteristic:CharDati];
		// Il seriale (es. "22.D2") dice il client id; se in 1,5 s non arriva si provano 0x01 e 0x23.
		Candidati = nil;
		if (CharSeriale) [p readValueForCharacteristic:CharSeriale];
		[self performSelector:@selector(AvviaLettura) withObject:nil afterDelay:1.5];
	}
	else if (CharSeriale && CharDati)
		[p readValueForCharacteristic:CharSeriale];
}

- (void)LeggiSeriale:(NSData*)v
{
	NSString* s = [[NSString alloc] initWithData:v encoding:NSASCIIStringEncoding];
	NSArray* parti = [[s stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet] componentsSeparatedByString:@"."];
	if (parti.count != 2) return;
	unsigned cid = 0, mid = 0;
	if (![[NSScanner scannerWithString:parti[0]] scanHexInt:&cid] || ![[NSScanner scannerWithString:parti[1]] scanHexInt:&mid]) return;
	FCLOG(@"tapis: seriale %@: client 0x%02X, meter 0x%02X", s, (cid + 1) & 0xFF, (mid + 1) & 0xFF);
	if (!Candidati) Candidati = @[@((cid + 1) & 0xFF)];
	if (((mid + 1) & 0xFF) != kMeter) FCLOG(@"tapis: attenzione: revisione diversa da D2");
}

- (void)AvviaLettura
{
	if (!Tapis || Tapis.state != CBPeripheralStateConnected || Poll) return;
	if (!Candidati) Candidati = @[@0x01, @0x23];
	Candidato = 0;
	[self ProvaCandidato];
}

- (void)ProvaCandidato
{
	Client = (uint8_t)Candidati[Candidato].unsignedIntValue;
	FCLOG(@"tapis: sola lettura, client 0x%02X", Client);
	[self Mostra:@"Tapis: collegato, attendo dati…"];
	NSArray* init = @[Pacchetto(0xA0, 0x01, 0x01), Pacchetto(0xA0, Client, kMeter), Pacchetto(0xA1, Client, kMeter)];
	for (NSUInteger i = 0; i < init.count; i++)
	{
		dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(i * 0.35 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{ [self Scrivi:init[i]]; });
	}
	InizioProva = NSDate.timeIntervalSinceReferenceDate + 1.05;
	[Poll invalidate];
	dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(1.05 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{
		self->Poll = [NSTimer scheduledTimerWithTimeInterval:0.5 target:self selector:@selector(Interroga) userInfo:nil repeats:YES];
	});
}

- (void)Interroga
{
	[self Scrivi:Pacchetto(0xA2, Client, kMeter)];
	// Nessun dato dopo 4 s: prova il client successivo (solo se il seriale non c'era).
	if (Ricevuti == 0 && NSDate.timeIntervalSinceReferenceDate - InizioProva > 4.0)
	{
		if (Candidato + 1 < Candidati.count)
		{
			[Poll invalidate];
			Poll = nil;
			Candidato++;
			[self ProvaCandidato];
		}
		else
			[self Mostra:@"Tapis: collegato ma nessun dato"];   // si continua a interrogare
	}
}

- (void)peripheral:(CBPeripheral*)p didUpdateValueForCharacteristic:(CBCharacteristic*)ch error:(NSError*)e
{
	if (e || !ch.value) return;
	if (ch == CharSeriale) { [self LeggiSeriale:ch.value]; return; }
	if (ch != CharDati) return;
	static int Grezzi = 0;
	const uint8_t* g = (const uint8_t*)ch.value.bytes;
	if (++Grezzi <= 10 || (ch.value.length > 1 && g[0] == 0xF0 && g[1] != 0xB2 && Grezzi < 200))
		FCLOG(@"tapis: FFF1 #%d %@", Grezzi, ch.value);
	[Buffer appendData:ch.value];
	// Ricompone i pacchetti F0 B2 di 19 byte anche se arrivano spezzati.
	while (true)
	{
		const uint8_t* b = (const uint8_t*)Buffer.bytes;
		NSUInteger n = Buffer.length, i = 0;
		while (i + 1 < n && !(b[i] == 0xF0 && b[i + 1] == 0xB2)) i++;
		if (i + 1 >= n)
		{
			BOOL tieni = n > 0 && b[n - 1] == 0xF0;
			[Buffer setData:tieni ? [NSData dataWithBytes:&b[n - 1] length:1] : [NSData data]];
			return;
		}
		if (n - i < 19)
		{
			[Buffer setData:[Buffer subdataWithRange:NSMakeRange(i, n - i)]];
			return;
		}
		uint8_t f[19];
		memcpy(f, b + i, 19);
		[Buffer setData:[Buffer subdataWithRange:NSMakeRange(i + 19, n - i - 19)]];
		[self Frame:f];
	}
}

- (double)Frena:(double)v
{
	NSTimeInterval ora = NSDate.timeIntervalSinceReferenceDate;
	if (v < VInviata)
	{
		v = MAX(v, VInviata - kFrenata * (ora - TInviata));
		if (v < 0.3) v = 0;
	}
	VInviata = v;
	TInviata = ora;
	return v;
}

- (void)Frame:(const uint8_t*)f
{
	auto m = [f](int i) { return (int)f[i] - 1; };
	double v = (m(12) * 100 + m(13)) / 10.0;
	double incl = MAX(0, m(14));
	int st = m(15), wu = m(16);
	Ricevuti++;
	UltimoDato = NSDate.timeIntervalSinceReferenceDate;
	if (st != Stato || wu != Fase)
	{
		Stato = st;
		Fase = wu;
		FCLOG(@"tapis: stato %d fase %d", st, wu);
	}
	if (st == 2 && wu == 3)
		InFrenata = YES;                         // in moto: velocità vera
	else if (InFrenata && v > 1.0 && v <= VelocitaConsole + 0.05)
		;                                        // dopo STOP il nastro rallenta: velocità reale
	else
	{
		InFrenata = NO;                          // fermo o conto alla rovescia: la console dice 1,0
		v = 0;
	}
	VelocitaConsole = v;
	double vi = [self Frena:v];
	Pendenza = incl;
	[self InviaOSC:"/fitclaude/tapis/velocita" Valore:(float)vi];
	[self InviaOSC:"/fitclaude/tapis/pendenza" Valore:(float)incl];
	NSString* t;
	if (vi > 0)
		t = [NSString stringWithFormat:@"Tapis ● %.1f km/h · %.0f%%", vi, incl];
	else
		t = st == 3 ? @"Tapis ● in pausa" : @"Tapis ● fermo";
	[self Mostra:[t stringByReplacingOccurrencesOfString:@"." withString:@","]];
}

- (void)Sorveglia
{
	static int Secondi = 0;
	Secondi++;
	BOOL fermi = Ricevuti > 0 && NSDate.timeIntervalSinceReferenceDate - UltimoDato > 3.0;
	if (Secondi % 30 == 0 || (fermi && Secondi % 5 == 0))
		FCLOG(@"tapis: riepilogo ricevuti %d, ultimo dato %.1f s fa, stato %d fase %d, poll %@, periferica %ld, buffer %lu",
			Ricevuti, NSDate.timeIntervalSinceReferenceDate - UltimoDato, Stato, Fase, Poll.valid ? @"attivo" : @"fermo",
			(long)(Tapis ? Tapis.state : -1), (unsigned long)Buffer.length);
	if (fermi)
		[self Mostra:@"Tapis: collegato, dati fermi"];
	else
		[self AggiornaEtichetta];
}

@end

static FCTapisBLE* GTapis = nil;
void FitClaudeTapisAvvia();

void FitClaudeTapisAvvia()
{
	dispatch_async(dispatch_get_main_queue(), ^{
		if (!GTapis) GTapis = [[FCTapisBLE alloc] init];
	});
}
