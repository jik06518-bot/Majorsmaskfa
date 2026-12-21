/* Freestanding big-endian o32 code. File Select and Song of Double Time
 * share the resident graphics layer, but never share their input state. */
#include "PR/ultratypes.h"
#include "PR/gbi.h"
#include "art.h"

#define HALF(base,off) (*(s16*)((base)+(off)))
#define SAVE ((volatile u8*)0x801EF670)
#define TIME (*(vu16*)(SAVE+12))
#define DAY (*(vu32*)(SAVE+24) % 5)
#define PRESS(p) (*(u16*)((p)+0x20))
#define CURSOR(p) HALF(p,0x24480)
#define MAIN(p) (HALF(p,0x24484)==1 && HALF(p,0x24486)==2)
#define GAS(p) (*(Gfx**)(*(u8**)(p)+0x2A0))
#define A 0x8000
#define B 0x4000
#define START 0x1000
typedef void (*GameFn)(u8*);
typedef void (*FlashFn)(u8*,int,int,int,int);
typedef void (*FillFn)(u8*,int,int,int,int,int);

struct State {
    u8 lighter, precise, tab, row;
    s8 axis;
    u8 repeat, first, last, hour;
};
struct State prefs = {1,1};

void title(u8* font) {
    /* En_Mag only uses these ten cells, and does not need name-entry data. */
    for (int i=0;i<1280;i++) font[0x7880+i]=startLabel[i];
}

void lightning(u8* play,int r,int g,int b,int alpha) {
    ((FlashFn)0x800FAF74)(play,r,g,b,prefs.lighter ? alpha/4 : alpha);
}

void fill(u8* gfx,int r,int g,int b,int alpha,int flags) {
    /* Bright environment flashes only. Preserve black fades, death,
       pause, damage tints, lightning timers and transition logic. */
    if (prefs.lighter && r>=180 && g>=180 && b>=180) alpha=alpha*3/8;
    ((FillFn)0x800FC444)(gfx,r,g,b,alpha,flags);
}

static Gfx* begin(u8* game) {
    Gfx* g=GAS(game);
    gDPPipeSync(g++);
    gDPSetOtherMode(g++, G_AD_DISABLE | G_CD_DISABLE | G_TD_CLAMP | G_TF_POINT |
                    G_CYC_1CYCLE | G_TP_NONE | G_TT_NONE | G_TC_FILT,
                    G_AC_NONE | G_ZS_PRIM | G_RM_XLU_SURF | G_RM_XLU_SURF2);
    gDPSetCombineMode(g++,G_CC_MODULATEIA_PRIM,G_CC_MODULATEIA_PRIM);
    return g;
}
static Gfx* rect(Gfx* g,int x,int y,int w,int h) {
    gSPTextureRectangle(g++, x*4,y*4,(x+w)*4,(y+h)*4,0,0,0,1024,1024);
    gDPPipeSync(g++);
    return g;
}
static Gfx* ink(Gfx* g,const u8* data,int x,int y,int w,int color) {
    gDPSetPrimColor(g++,0,0,color>>16,(color>>8)&255,color&255,255);
    gDPLoadTextureBlock_4b(g++, data,G_IM_FMT_I,w,16,0,2,2,0,0,0,0);
    return rect(g,x,y,w,16);
}
static Gfx* key(Gfx* g,int x,int y,int lit) {
    gDPSetPrimColor(g++,0,0,lit?150:114,lit?255:148,255,255);
    gDPLoadTextureBlock(g++,(y==173?caption:bevel),G_IM_FMT_IA,G_IM_SIZ_16b,96,16,0,2,2,0,0,0,0);
    return rect(g,x,y,96,16);
}
#ifdef CHEATS
static void clearBox(void);
#endif
void drawMenu(u8* file, GameFn native) {
    if(!MAIN(file)){native(file); return;}
#ifdef CHEATS
    clearBox();
#endif
    s16 glow=HALF(file,0x244F0);
    if(prefs.tab) HALF(file,0x244F0)=0;
    native(file);
    HALF(file,0x244F0)=glow;
    Gfx* g=begin(file);
    g=key(g,130,173,prefs.tab);
    if(prefs.tab==2) {
        for(int i=0;i<2;i++) {
            int y=126+21*i;
            int active=prefs.row==i;
            g=key(g,130,y,active);
            g=ink(g,i?clockText:flashText,130,y,96,0x101d34);
            int enabled=i?prefs.precise:prefs.lighter;
            g=ink(g,enabled?onText:offText,225,y,48,enabled?0x92ffff:0xffce8a);
        }
    }
    GAS(file)=g;
}
static void cursor(void) {
    ((void (*)(int))0x8019F0C8)(0x4839);
}
#ifdef CHEATS
#include "cheats.inc"
#include "dialogue.inc"
#endif
void updateMenu(u8* file, GameFn native) {
    if(!MAIN(file)) { prefs.tab=0; native(file); return; }
    int x=HALF(file,0x24502), y=HALF(file,0x24504), press=PRESS(file);
    if(prefs.tab==2) {
        if(press&(B|START)) prefs.tab=1;
        else if(y>30 || y< -30 || press&0xC00) prefs.row^=1;
        else if((press&(A|0x300)) || x>30 || x< -30) {
            if(prefs.row) prefs.precise^=1;
            else prefs.lighter^=1;
        } else return;
    } else if(prefs.tab) {
        if(press&(A|START)) { prefs.tab=2; prefs.row=0; }
        else if(y< -30 || press&0x400) { prefs.tab=0; CURSOR(file)=0; }
        else if(y>30 || x< -30 || press&(B|0xA00)) { prefs.tab=0; CURSOR(file)=5; }
        else return;
    } else if((CURSOR(file)==0 && (y>30 || press&0x800)) ||
              (CURSOR(file)==5 && (y< -30 || x>30 || press&0x500))) {
        CURSOR(file)=5;
        prefs.tab=1;
    } else { native(file); return; }
    cursor();
}

/* Hour numbers are monotonic within one Zelda day, 06..29, then dawn 30.
   All ordinary scene and instrument restrictions run before this point. */
static u16 ticks(int hour) {
    return ((hour%24)*65536+23)/24;
}
int chooseHour(int day,u16 now) {
    if(day<1 || day>3) return 0;
    int hour=((u32)now*24)>>16;
    if(hour<6) hour+=24;
    prefs.axis=0;
    prefs.first=hour+1;
    prefs.last=day==3 ? 29 : 30;
    prefs.hour=hour<18 ? 18 : 30;
    if (prefs.first>prefs.last || (!prefs.precise && prefs.hour>prefs.last)) return 0;
    if (prefs.precise) prefs.hour=prefs.first;
    return prefs.hour;
}
void startSong(u8* play) {
    int ok=chooseHour(DAY,TIME);
    ((void (*)(u8*,int,void*))0x801518B0)(play,ok?0x1B91:0x1B94,0);
    HALF(play,0x16932)=ok?0x15:4;
}
void changeHour(int axis) {
    if (!prefs.precise || !axis) {prefs.axis=0; return;}
    if(axis==prefs.axis && prefs.repeat) {prefs.repeat--;return;}
    prefs.repeat=axis==prefs.axis?3:10;
    prefs.axis=axis;
    int h=prefs.hour+axis;
    if(h<prefs.first) h=prefs.last;
    if(h>prefs.last) h=prefs.first;
    prefs.hour=h;
}
int songInput(u8* play) {
    int x=*(s8*)(play+0x16);
    u16 held=*(u16*)(play+0x14);
    int axis=((held&0x200) || x< -35) ? -1 : ((held&0x100)||x>35) ? 1 : 0;
    changeHour(axis);
    if(PRESS(play)&B) {play[0x16929]=1;return 1;}
    return ((int (*)(u8*))0x80147624)(play);
}
/* Play_Main deliberately clears gfxCtx during Play_Update. Only append
   display lists from Play_PostWorldDraw after the original Message_Draw. */
void songDraw(u8* play) {
    ((GameFn)0x80156758)(play);
#ifdef CHEATS
    drawExtras(play);
#endif
    if (HALF(play,0x16932)!=0x15 || !*(u8**)play || !prefs.hour) return;
    int hour=prefs.hour%24;
    Gfx* g=begin(play);
    g=key(g,112,106,1);
    g=ink(g,hours[hour],136,106,48,0x061d39);
    if(prefs.precise && prefs.first<prefs.last) {
        g=ink(g,earlier,120,106,16,0x061d39);
        g=ink(g,later,184,106,16,0x061d39);
    }
    GAS(play)=g;
}

void applyHour(void) {
    ((void (*)(void))0x8019F208)();
    TIME=ticks(prefs.hour);
}
