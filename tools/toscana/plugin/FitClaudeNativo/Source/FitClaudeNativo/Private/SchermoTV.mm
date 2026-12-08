// TV come secondo schermo vero (AirPlay o cavo): la scena di Unreal va a tutto schermo sulla TV in 16:9,
// l'iPad mostra un pannello semplice e continua a ricevere i tocchi (inoltrati alla vista di Unreal).
//
// Come funziona: Unreal 5.8 usa il ciclo di vita a scene ma dichiara solo il ruolo "Application"; per lo schermo
// esterno iOS chiede una configurazione a application:configurationForConnectingSceneSession:options:. Qui la
// si intercetta (solo per il ruolo dello schermo esterno) e si crea una finestra sulla TV in cui si sposta la
// FIOSView di Unreal: si disegna una volta sola, alla risoluzione della TV. Quando la TV si scollega la vista torna
// sull'iPad. Il pulsante "Mostra sull'iPad" fa lo stesso a mano (la TV torna allo specchio).
// Sperimentale: ogni passo scrive nel registro "[FitClaudeTV]".

#import <Foundation/Foundation.h>
#import <UIKit/UIKit.h>
#import <objc/runtime.h>
#import <objc/message.h>

void FitClaudeLog(const char* Testo);
void FitClaudeImpostaRisoluzione(int Larghezza, int Altezza);
#define FCLOG(...) FitClaudeLog([[NSString stringWithFormat:__VA_ARGS__] UTF8String])

@interface FCTVSceneDelegate : UIResponder <UIWindowSceneDelegate>
@property (strong, nonatomic) UIWindow* window;
@end

@interface FCPannelloIPad : UIView
@property (weak, nonatomic) UIView* Destinazione;
@property (strong, nonatomic) UILabel* Titolo;
@property (strong, nonatomic) UIButton* Pulsante;
@end

static UIWindow* GFinestraTV = nil;
static FCPannelloIPad* GPannello = nil;
static UIView* GVistaUE = nil;
static UIView* GGenitoreOriginale = nil;
static NSUInteger GIndiceOriginale = 0;
static CGRect GFrameOriginale;
static CGFloat GScalaOriginale = 1;
static UIViewAutoresizing GAutoOriginale;
static BOOL GSullaTV = NO;
static BOOL GManualeIPad = NO;

static UIView* VistaUnreal()
{
	id d = UIApplication.sharedApplication.delegate;
	if (!d || ![d respondsToSelector:NSSelectorFromString(@"IOSView")]) return nil;
	return [d valueForKey:@"IOSView"];
}

static void Rilayout(UIView* v)
{
	[v setNeedsLayout];
	[v layoutIfNeeded];
	SEL f = NSSelectorFromString(@"forceLayoutSubviews");
	if ([v respondsToSelector:f]) ((void (*)(id, SEL))objc_msgSend)(v, f);
}

static void Diagnostica(NSString* Quando)
{
	UIView* v = GVistaUE;
	if (!v) return;
	CGSize ds = CGSizeZero;
	if ([v.layer respondsToSelector:@selector(drawableSize)]) ds = [(id)v.layer drawableSize];
	FCLOG(@"tv: %@: bounds %.0fx%.0f scala %.2f drawable %.0fx%.0f", Quando, v.bounds.size.width, v.bounds.size.height,
		v.contentScaleFactor, ds.width, ds.height);
}

static void AggiornaPannello()
{
	if (!GPannello) return;
	GPannello.hidden = !GSullaTV;
	GPannello.Titolo.text = @"La camminata è sulla TV";
	[GPannello.Pulsante setTitle:@"Mostra sull'iPad" forState:UIControlStateNormal];
}

static void MostraSullaTV(BOOL SullaTV)
{
	if (SullaTV == GSullaTV) return;
	if (SullaTV)
	{
		UIView* v = VistaUnreal();
		if (!v || !GFinestraTV || !v.superview)
		{
			FCLOG(@"tv: vista di Unreal non pronta, riprovo");
			dispatch_after(dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC), dispatch_get_main_queue(), ^{ if (GFinestraTV && !GManualeIPad) MostraSullaTV(YES); });
			return;
		}
		GVistaUE = v;
		GGenitoreOriginale = v.superview;
		GIndiceOriginale = [v.superview.subviews indexOfObject:v];
		GFrameOriginale = v.frame;
		GScalaOriginale = v.contentScaleFactor;
		GAutoOriginale = v.autoresizingMask;
		Diagnostica(@"prima");

		// Pannello sull'iPad, sopra il posto lasciato libero: inoltra i tocchi alla vista di Unreal.
		if (!GPannello)
		{
			GPannello = [[FCPannelloIPad alloc] initWithFrame:GGenitoreOriginale.bounds];
		}
		GPannello.frame = GGenitoreOriginale.bounds;
		GPannello.Destinazione = v;
		[GGenitoreOriginale addSubview:GPannello];

		UIView* radice = GFinestraTV.rootViewController.view;
		[radice addSubview:v];
		v.frame = radice.bounds;
		v.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
		GFinestraTV.hidden = NO;
		GSullaTV = YES;
		Rilayout(v);
		// Risoluzione: quella della TV (pixel veri, di solito 1920x1080). Unreal la applica con r.SetRes:
		// ricalcola la scala della vista sulla nuova cornice e ridimensiona disegno e viewport (16:9).
		CGSize px = GFinestraTV.screen.nativeBounds.size;
		int w = (int)MAX(px.width, px.height), h = (int)MIN(px.width, px.height);
		if (w > 1920) { h = h * 1920 / w; w = 1920; }   // TV 4K: si disegna a 1080p, la TV ingrandisce
		FitClaudeImpostaRisoluzione(w, h);
		Diagnostica(@"sulla TV");
		dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 2 * NSEC_PER_SEC), dispatch_get_main_queue(), ^{ Diagnostica(@"sulla TV dopo 2 s"); });
	}
	else
	{
		UIView* v = GVistaUE;
		if (v && GGenitoreOriginale)
		{
			[GGenitoreOriginale insertSubview:v atIndex:MIN(GIndiceOriginale, GGenitoreOriginale.subviews.count)];
			v.frame = GFrameOriginale;
			v.autoresizingMask = GAutoOriginale;
			v.contentScaleFactor = GScalaOriginale;
			Rilayout(v);
			FitClaudeImpostaRisoluzione(0, 0);   // r.SetRes come all'avvio
			Diagnostica(@"di nuovo sull'iPad");
		}
		if (GFinestraTV) GFinestraTV.hidden = YES;   // la TV torna allo specchio dell'iPad
		GSullaTV = NO;
	}
	AggiornaPannello();
}

@implementation FCPannelloIPad

- (instancetype)initWithFrame:(CGRect)f
{
	if ((self = [super initWithFrame:f]))
	{
		self.backgroundColor = [UIColor colorWithRed:0.06 green:0.07 blue:0.09 alpha:1];
		self.multipleTouchEnabled = YES;
		self.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
		_Titolo = [[UILabel alloc] init];
		_Titolo.font = [UIFont systemFontOfSize:30 weight:UIFontWeightSemibold];
		_Titolo.textColor = [UIColor colorWithWhite:0.85 alpha:1];
		_Titolo.textAlignment = NSTextAlignmentCenter;
		[self addSubview:_Titolo];
		_Pulsante = [UIButton buttonWithType:UIButtonTypeSystem];
		_Pulsante.titleLabel.font = [UIFont systemFontOfSize:20 weight:UIFontWeightMedium];
		_Pulsante.backgroundColor = [UIColor colorWithWhite:1 alpha:0.12];
		_Pulsante.layer.cornerRadius = 12;
		[_Pulsante addTarget:self action:@selector(Premuto) forControlEvents:UIControlEventTouchUpInside];
		[self addSubview:_Pulsante];
	}
	return self;
}

- (void)layoutSubviews
{
	[super layoutSubviews];
	CGSize s = self.bounds.size;
	_Titolo.frame = CGRectMake(0, s.height * 0.38, s.width, 44);
	_Pulsante.frame = CGRectMake(s.width / 2 - 130, s.height * 0.38 + 80, 260, 54);
}

- (void)Premuto
{
	GManualeIPad = YES;
	MostraSullaTV(NO);
}

// I tocchi sul pannello (fuori dal pulsante) vanno a Unreal: le gesture del gioco restano usabili dall'iPad.
- (void)touchesBegan:(NSSet<UITouch*>*)t withEvent:(UIEvent*)e { [_Destinazione touchesBegan:t withEvent:e]; }
- (void)touchesMoved:(NSSet<UITouch*>*)t withEvent:(UIEvent*)e { [_Destinazione touchesMoved:t withEvent:e]; }
- (void)touchesEnded:(NSSet<UITouch*>*)t withEvent:(UIEvent*)e { [_Destinazione touchesEnded:t withEvent:e]; }
- (void)touchesCancelled:(NSSet<UITouch*>*)t withEvent:(UIEvent*)e { [_Destinazione touchesCancelled:t withEvent:e]; }

@end

@implementation FCTVSceneDelegate

- (void)scene:(UIScene*)scene willConnectToSession:(UISceneSession*)session options:(UISceneConnectionOptions*)options
{
	if (![scene isKindOfClass:UIWindowScene.class]) return;
	UIWindowScene* ws = (UIWindowScene*)scene;
	FCLOG(@"tv: schermo esterno collegato: %.0fx%.0f scala %.1f", ws.screen.nativeBounds.size.width,
		ws.screen.nativeBounds.size.height, ws.screen.scale);
	UIScreen* sc = ws.screen;
	NSMutableArray* modi = [NSMutableArray array];
	for (UIScreenMode* m in sc.availableModes) [modi addObject:[NSString stringWithFormat:@"%.0fx%.0f", m.size.width, m.size.height]];
	FCLOG(@"tv: sessioni %lu, bounds %.0fx%.0f, nativeBounds %.0fx%.0f, modo %.0fx%.0f, modi %@, overscan %ld",
		(unsigned long)UIApplication.sharedApplication.openSessions.count, sc.bounds.size.width, sc.bounds.size.height, sc.nativeBounds.size.width,
		sc.nativeBounds.size.height, sc.currentMode.size.width, sc.currentMode.size.height, [modi componentsJoinedByString:@" "],
		(long)sc.overscanCompensation);
	self.window = [[UIWindow alloc] initWithWindowScene:ws];
	UIViewController* vc = [[UIViewController alloc] init];
	vc.view.backgroundColor = UIColor.blackColor;
	self.window.rootViewController = vc;
	self.window.hidden = NO;
	GFinestraTV = self.window;
	GManualeIPad = NO;
	dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(0.5 * NSEC_PER_SEC)), dispatch_get_main_queue(), ^{ MostraSullaTV(YES); });
}

- (void)sceneDidDisconnect:(UIScene*)scene
{
	FCLOG(@"tv: schermo esterno scollegato");
	MostraSullaTV(NO);
	GFinestraTV = nil;
	self.window = nil;
}

@end

// ------------------------------------------------------------------ intercettazione della configurazione

typedef UISceneConfiguration* (*FConfigurazione)(id, SEL, UIApplication*, UISceneSession*, UISceneConnectionOptions*);
static FConfigurazione GConfigurazioneOriginale = nullptr;

static UISceneConfiguration* ConfigurazioneScena(id self_, SEL cmd, UIApplication* app, UISceneSession* session, UISceneConnectionOptions* options)
{
	if ([session.role isEqualToString:UIWindowSceneSessionRoleExternalDisplayNonInteractive])
	{
		FCLOG(@"tv: configurazione per lo schermo esterno");
		UISceneConfiguration* c = [[UISceneConfiguration alloc] initWithName:@"FitClaude TV" sessionRole:session.role];
		c.delegateClass = FCTVSceneDelegate.class;
		return c;
	}
	if (GConfigurazioneOriginale) return GConfigurazioneOriginale(self_, cmd, app, session, options);
	return [[UISceneConfiguration alloc] initWithName:@"Default Configuration" sessionRole:session.role];
}

// Unreal, nel layoutSubviews della sua vista, chiede l'orientamento alla scena della finestra in cui sta la vista.
// La scena della TV risponde "verticale" e Unreal scambia larghezza e altezza (log: drawable 1620x2880 su una TV
// 1920x1080). Per la sola scena della TV si risponde con l'orientamento orizzontale dell'iPad.
typedef UIInterfaceOrientation (*FOrientamento)(id, SEL);
static FOrientamento GOrientamentoOriginale = nullptr;

static UIInterfaceOrientation OrientamentoScena(UIWindowScene* self_, SEL cmd)
{
	UIInterfaceOrientation o = GOrientamentoOriginale(self_, cmd);
	if ([self_.session.role isEqualToString:UIWindowSceneSessionRoleExternalDisplayNonInteractive])
	{
		static BOOL Detto = NO;
		if (!Detto) { Detto = YES; FCLOG(@"tv: orientamento della scena TV %ld, si risponde orizzontale", (long)o); }
		return UIInterfaceOrientationLandscapeRight;
	}
	return o;
}

@interface FCSchermoTVAvvio : NSObject
@end

@implementation FCSchermoTVAvvio
+ (void)load
{
	// +load gira prima di main: così anche una TV già collegata all'avvio passa di qui.
	Class c = NSClassFromString(@"IOSAppDelegate");
	if (!c) { FCLOG(@"tv: IOSAppDelegate non trovato"); return; }
	SEL s = @selector(application:configurationForConnectingSceneSession:options:);
	Method m = class_getInstanceMethod(c, s);
	if (m)
	{
		GConfigurazioneOriginale = (FConfigurazione)method_setImplementation(m, (IMP)ConfigurazioneScena);
	}
	else
	{
		class_addMethod(c, s, (IMP)ConfigurazioneScena, "@@:@@@");
	}
	Method mo = class_getInstanceMethod(UIWindowScene.class, @selector(interfaceOrientation));
	if (mo) GOrientamentoOriginale = (FOrientamento)method_setImplementation(mo, (IMP)OrientamentoScena);
	FCLOG(@"tv: pronto (%@)", m ? @"sostituito" : @"aggiunto");
}
@end

void FitClaudeTVAvvio();
void FitClaudeTVAvvio()
{
	FCLOG(@"tv: modulo caricato, schermo esterno %@", GSullaTV ? @"in uso" : @"assente");
}
