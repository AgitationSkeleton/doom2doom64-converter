// Platform-layer stubs for pcshot (no video, sound, input, network or timer).
#include <stdlib.h>
#include <string.h>
#include "doomtype.h"
#include "d_mode.h"
#include "doomdef.h"
#include "d_event.h"

boolean advancedemo, autostart, devparm, fastparm, nomonsters, respawnparm, singletics;
int gametic, ticdup = 1, joystick_move_sensitivity, joystick_turn_sensitivity, mouse_threshold;
unsigned int joywait;
float mouse_acceleration;
char *savegamedir = "";
int snd_musicdevice, snd_pitchshift, startepisode = 1, startloadgame = -1, startmap = 1;
skill_t startskill = sk_medium;
int use_analog, usegamma, usemouse, vanilla_keyboard_mapping = 1;
gamestate_t wipegamestate = GS_DEMOSCREEN;

byte *I_ZoneBase(int *size) { *size = 64 * 1024 * 1024; return malloc(*size); }
void *I_Realloc(void *p, size_t n) { return realloc(p, n); }
boolean I_GetMemoryValue(unsigned int o, void *v, int s) { return false; }
boolean I_ConsoleStdout(void) { return false; }
boolean D_IsIWADName(const char *n) { return false; }
char *D_TryFindWADByName(const char *f) { return NULL; }
const char *D_SuggestGameName(int m, int mo) { return "Doom"; }
boolean D_NonVanillaPlayback(boolean c, int l, const char *f) { return false; }
boolean D_NonVanillaRecord(boolean c, const char *f) { return false; }
boolean D_InitNetGame(void *c) { return false; }
int I_GetTime(void) { return 0; }
int I_GetPaletteIndex(int r, int g, int b) { return 0; }
int I_GetSfxLumpNum(void *s) { return -1; }
boolean I_SoundIsPlaying(int c) { return false; }
boolean I_MusicIsPlaying(void) { return false; }
int I_StartSound(void *s, int c, int v, int sp, int p) { return -1; }
void *I_RegisterSong(void *d, int l) { return NULL; }
void *I_StartMultiGlob(const char *d, int f, const char *g, ...) { return NULL; }
const char *I_NextGlob(void *g) { return NULL; }
void I_EndGlob(void *g) {}
void I_Quit(void) { exit(0); }
#define NOP(n) void n() {}
NOP(D_AdvanceDemo) NOP(D_DoAdvanceDemo) NOP(D_PageTicker) NOP(D_ProcessEvents) NOP(D_RegisterLoopCallbacks)
NOP(D_StartNetGame) NOP(D_StartTitle) NOP(I_AtExit) NOP(I_OPL_DevMessages) NOP(I_PauseSong) NOP(I_PlaySong)
NOP(I_PrecacheSounds) NOP(I_ReadScreen) NOP(I_ResumeSong) NOP(I_SetMusicVolume) NOP(I_SetOPLDriverVer)
NOP(I_SetPalette) NOP(I_ShutdownMusic) NOP(I_ShutdownSound) NOP(I_StartTextInput) NOP(I_StopSong) NOP(I_StopSound)
NOP(I_StopTextInput) NOP(I_Tactile) NOP(I_UnRegisterSong) NOP(I_UpdateSound) NOP(I_UpdateSoundParams) NOP(I_WaitVBL)
NOP(M_BindIntVariable) NOP(NetUpdate) NOP(V_BeginRead)
