using UnrealBuildTool;
public class WeldenRing : ModuleRules
{
	public WeldenRing(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		bUseUnity = false; // jede Datei fuer sich, sonst stossen gleiche Hilfsnamen zusammen, je nachdem, was gerade geaendert ist
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore" });
		PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore", "ApplicationCore", "RHI", "MoviePlayer", "ProceduralMeshComponent" });
	}
}
