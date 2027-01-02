#pragma once
/** Alle Bewegungen beider Figuren, erzeugt aus den Listen der Werkstatt. */
enum class EAkt : uint8
{
	Keine,
#define WR_AKTION(N, D, S, ...) N,
#include "WRAktionenR.inc"
#include "WRAktionenL.inc"
#include "WRAktionenK.inc"
#include "WRAktionenM.inc"
#include "WRAktionenG.inc"
#include "WRAktionenO.inc"
#undef WR_AKTION
	Zahl
};
