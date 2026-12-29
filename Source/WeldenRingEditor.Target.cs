using UnrealBuildTool;
public class WeldenRingEditorTarget : TargetRules
{
	public WeldenRingEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("WeldenRing");
	}
}
