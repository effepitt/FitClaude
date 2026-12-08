// FitClaude Nativo: avvia sull'iPad il lettore Bluetooth del tapis (TapisBLE.mm) e la gestione della TV (SchermoTV.mm).
#include "Modules/ModuleManager.h"
#include "HAL/IConsoleManager.h"
#include "Async/Async.h"

#if PLATFORM_IOS
void FitClaudeTapisAvvia();
void FitClaudeTVAvvio();
void FitClaudeLog(const char* Testo);

// Chiamata dal thread principale di iOS dopo aver spostato la vista di Unreal: cambia r.SetRes sul game thread, così
// Unreal ricalcola la scala della vista (dalla sua nuova cornice), la dimensione del disegno e quella del viewport.
// Larghezza 0: rimette il valore che r.SetRes aveva prima del primo cambio.
void FitClaudeImpostaRisoluzione(int32 Larghezza, int32 Altezza)
{
	AsyncTask(ENamedThreads::GameThread, [Larghezza, Altezza]()
	{
		static FString Originale;
		static float ScalaOriginale = 1.f;
		static bool bSalvato = false;
		IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("r.SetRes"));
		IConsoleVariable* S = IConsoleManager::Get().FindConsoleVariable(TEXT("r.MobileContentScaleFactor"));
		if (!V || !S) { FitClaudeLog("r.SetRes o r.MobileContentScaleFactor non trovato"); return; }
		if (!bSalvato) { Originale = V->GetString(); ScalaOriginale = S->GetFloat(); bSalvato = true; }
		// Sulla TV i punti sono già pixel (1920x1080 con scala 1): fattore 1. Sull'iPad quello di prima (1,5).
		const float Scala = Larghezza > 0 ? 1.f : ScalaOriginale;
		S->Set(Scala, ECVF_SetByConsole);
		const FString Nuovo = Larghezza > 0 ? FString::Printf(TEXT("%dx%df"), Larghezza, Altezza) : Originale;
		V->Set(*Nuovo, ECVF_SetByConsole);
		FitClaudeLog(TCHAR_TO_UTF8(*FString::Printf(TEXT("r.MobileContentScaleFactor %.2f, r.SetRes %s (prima: %.2f, %s)"),
			Scala, *Nuovo, ScalaOriginale, *Originale)));
	});
}
#endif

class FFitClaudeNativoModule : public IModuleInterface
{
public:
	virtual void StartupModule() override
	{
#if PLATFORM_IOS
		FitClaudeTapisAvvia();
		FitClaudeTVAvvio();   // tiene nel binario SchermoTV.mm (il suo +load intercetta lo schermo esterno)
#endif
	}
};

IMPLEMENT_MODULE(FFitClaudeNativoModule, FitClaudeNativo)
