// pcshot: headless Chocolate Doom renderer for comparison screenshots.
//   pcshot.exe -iwad DOOM2.WAD [-file X.wad] -map MAP01|E1M1 -out shot.ppm
//              [-at x y angle_deg] [-skill 3] [-nomonsters] [-noweapon]
// Renders one frame of the vanilla renderer (320x200) from player 1's start, or from -at,
// and writes it as a binary PPM.  No window, no input, no sound.
// Built from Chocolate Doom's sources (GPL-2.0-or-later); only the platform layer is stubbed.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>

#include "doomdef.h"
#include "doomstat.h"
#include "d_main.h"
#include "d_event.h"
#include "g_game.h"
#include "i_system.h"
#include "i_video.h"
#include "m_argv.h"
#include "m_misc.h"
#include "p_local.h"
#include "p_setup.h"
#include "r_local.h"
#include "r_main.h"
#include "s_sound.h"
#include "w_wad.h"
#include "w_main.h"
#include "z_zone.h"
#include "tables.h"
#include "r_sky.h"
#include "hu_stuff.h"
#include "st_stuff.h"

pixel_t *I_VideoBuffer;
#define TRACE(s) do { if (M_CheckParm("-v")) { fputs("> ", stderr); fputs(s, stderr); fputc(10, stderr); } } while (0)

static const char *Arg(const char *name)
{
    int i = M_CheckParmWithArgs(name, 1);
    return i ? myargv[i + 1] : NULL;
}

int main(int argc, char **argv)
{
    const char *iwad, *pwad, *mapname, *out;
    int episode = 1, map = 1, skill = 2, i, n;
    byte *pal;
    FILE *f;
    player_t *p;

    myargc = argc;
    myargv = argv;
    iwad = Arg("-iwad");
    pwad = Arg("-file");
    mapname = Arg("-map");
    out = Arg("-out");
    if (!iwad || !mapname || !out)
    {
        fprintf(stderr, "usage: pcshot -iwad IWAD [-file PWAD] -map MAPxx|ExMy -out file.ppm [-at x y ang]\n");
        return 1;
    }
    if (Arg("-skill"))
        skill = atoi(Arg("-skill")) - 1;

    TRACE("Z_Init");
    Z_Init();
    if (!W_AddFile(iwad))
        I_Error("cannot open %s", iwad);
    if (pwad && !W_AddFile(pwad))
        I_Error("cannot open %s", pwad);
    TRACE("W_GenerateHashTable");
    W_GenerateHashTable();

    if (W_CheckNumForName("MAP01") >= 0)
    {
        gamemode = commercial;
        gamemission = doom2;
        if (W_CheckNumForName("CAMO1") >= 0) gamemission = pack_tnt;
        if (W_CheckNumForName("MC1") >= 0) gamemission = pack_plut;
    }
    else
    {
        gamemission = doom;
        gamemode = W_CheckNumForName("E4M1") >= 0 ? retail :
                   W_CheckNumForName("E3M1") >= 0 ? registered : shareware;
    }
    gameversion = exe_final2;
    gamevariant = vanilla;

    if (mapname[0] == 'E' || mapname[0] == 'e')
    {
        episode = mapname[1] - '0';
        map = mapname[3] - '0';
    }
    else
    {
        episode = 1;
        map = atoi(mapname + 3);
    }

    I_VideoBuffer = Z_Malloc(SCREENWIDTH * SCREENHEIGHT, PU_STATIC, NULL);
    memset(I_VideoBuffer, 0, SCREENWIDTH * SCREENHEIGHT);

    nomonsters = M_CheckParm("-nomonsters");
    TRACE("R_Init");
    R_Init();
    TRACE("P_Init");
    P_Init();
    HU_Init();
    ST_Init();
    S_Init(0, 0);

    for (i = 0; i < MAXPLAYERS; i++)
        playeringame[i] = false;
    playeringame[0] = true;
    consoleplayer = displayplayer = 0;
    deathmatch = 0;
    netgame = false;

    // what G_InitNew + G_DoLoadLevel do for the level itself (no sound, HUD, demo or wipe state)
    gameskill = skill;
    gameepisode = episode;
    gamemap = map;
    gamestate = GS_LEVEL;
    players[0].playerstate = PST_REBORN;
    skyflatnum = R_FlatNumForName("F_SKY1");
    if (gamemode == commercial)
        skytexture = R_TextureNumForName(map < 12 ? "SKY1" : map < 21 ? "SKY2" : "SKY3");
    else
        skytexture = R_TextureNumForName(episode == 1 ? "SKY1" : episode == 2 ? "SKY2" :
                                          episode == 3 ? "SKY3" : "SKY4");
    TRACE("P_SetupLevel");
    P_SetupLevel(episode, map, 0, skill);
    TRACE("level loaded");

    p = &players[0];
    if (M_CheckParm("-at"))
    {
        int k = M_CheckParm("-at");
        fixed_t x = atoi(myargv[k + 1]) << FRACBITS;
        fixed_t y = atoi(myargv[k + 2]) << FRACBITS;
        int ang = atoi(myargv[k + 3]);
        P_UnsetThingPosition(p->mo);
        p->mo->x = x;
        p->mo->y = y;
        P_SetThingPosition(p->mo);
        p->mo->floorz = p->mo->subsector->sector->floorheight;
        p->mo->ceilingz = p->mo->subsector->sector->ceilingheight;
        p->mo->z = p->mo->floorz;
        p->mo->angle = (angle_t)((double)ang / 360.0 * 4294967296.0);
    }
    p->viewheight = VIEWHEIGHT;
    p->viewz = p->mo->z + VIEWHEIGHT;
    if (p->viewz > p->mo->ceilingz - 4 * FRACUNIT)
        p->viewz = p->mo->ceilingz - 4 * FRACUNIT;
    if (M_CheckParm("-noweapon"))
        for (i = 0; i < NUMPSPRITES; i++)
            p->psprites[i].state = NULL;

    TRACE("R_SetViewSize");
    R_SetViewSize(11, 0);
    R_ExecuteSetViewSize();
    TRACE("R_RenderPlayerView");
    R_RenderPlayerView(p);

    pal = W_CacheLumpName("PLAYPAL", PU_STATIC);
    f = fopen(out, "wb");
    if (!f)
        I_Error("cannot write %s", out);
    fprintf(f, "P6\n%d %d\n255\n", SCREENWIDTH, SCREENHEIGHT);
    for (n = 0; n < SCREENWIDTH * SCREENHEIGHT; n++)
        fwrite(pal + 3 * I_VideoBuffer[n], 1, 3, f);
    fclose(f);
    printf("start %d %d %d\n", p->mo->x >> FRACBITS, p->mo->y >> FRACBITS,
           (int)((double)p->mo->angle * 360.0 / 4294967296.0));
    return 0;
}

// ---------------------------------------------------------------- platform stubs
void I_Error(const char *error, ...)
{
    va_list ap;
    va_start(ap, error);
    fprintf(stderr, "Error: ");
    vfprintf(stderr, error, ap);
    fprintf(stderr, "\n");
    va_end(ap);
    exit(1);
}
