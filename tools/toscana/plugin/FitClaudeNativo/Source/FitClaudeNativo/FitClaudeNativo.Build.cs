using UnrealBuildTool;

public class FitClaudeNativo : ModuleRules
{
	public FitClaudeNativo(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.NoPCHs;
		bUseUnity = false;
		bEnableObjCAutomaticReferenceCounting = true;   // TapisBLE.mm usa ARC
		PrivateDependencyModuleNames.AddRange(new string[] { "Core" });
		if (Target.Platform == UnrealTargetPlatform.IOS)
		{
			PublicFrameworks.AddRange(new string[] { "CoreBluetooth", "UIKit" });
		}
	}
}
