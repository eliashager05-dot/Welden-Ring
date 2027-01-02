#pragma once
#include "CoreMinimal.h"
/** Bits in Stand->MauerStand: was auf der Hohen Mauer schon geschehen ist */
enum { M_WAECHTER = 1, M_HALLE = 2, M_GITTER = 4, M_FUND = 8, M_SCHERBE1 = 16, M_SCHERBE2 = 32, M_DORT = 64, M_KOEDER = 128, M_TOR = 256, M_TURM = 512, M_GWEN = 1024, M_HAKEN = 2048, M_TRAUM = 4096 /* war im Garten der stehenden Stunde */, M_GEWAND = 8192, M_PUPPE = 16384, M_OSRIC = 32768 /* noch ungenutzt: in der Testarena laesst er sich beliebig oft fordern */ };
/** Klinge von A0 B0 nach A1 B1 gegen den Koerper U O mit Radius R */
bool WRTrifft(const FVector& A0, const FVector& B0, const FVector& A1, const FVector& B1, const FVector& U, const FVector& O, float R, FVector& Wo);
