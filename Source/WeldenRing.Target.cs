using UnrealBuildTool;
public class WeldenRingTarget : TargetRules
{
	public WeldenRingTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("WeldenRing");
	}
}
