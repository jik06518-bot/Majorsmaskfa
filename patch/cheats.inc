/* US Redux only. No flags are stored in FlashRAM. Keep pause input out of
 * the ordinary page/equip handlers while the panel owns it. */
#define L_BUTTON 0x20
#define Z_BUTTON 0x2000
#define R_BUTTON 0x10
#define HOLD_UPDATES 10
#define PAUSE(p) HALF(p,0x16F1C)
#define NORMAL_GAME (*(vu32*)(SAVE+0x3CA8)==0)
#define DPAD_DISPLAY (*(vu8*)0x80756365)
#define STATS (*(vu16*)(SAVE+0x36))
enum { HEARTS, MAGIC, MONEY, ARROWS, BOMBS, WOOD, CHEAT_COUNT };
struct Cheats {
    u8 active, page, row, hold;
    s8 axis;
    u8 repeat, flags, clock, quiet;
};
struct Cheats box;

static void clearBox(void) {
    box.flags=box.active=box.hold=box.row=box.page=box.axis=box.repeat=0;
}

static int enabled(int flag) {
    return (box.flags & (1<<flag)) && NORMAL_GAME;
}

int healthChange(u8* play, s16 change) {
    if(change<0 && STATS && enabled(HEARTS)) return 1;
    return ((int (*)(u8*,s16))0x807578C0)(play,change);
}
void ammoChange(s16 item, s16 delta) {
    /* Only block single consumptions. Quest items, planted beans and
       powder kegs must retain the game's ownership rules. */
    if(delta==-1) {
        if(item==1 && enabled(ARROWS)) return;
        if((item==6 || item==7) && enabled(BOMBS)) return;
        if((item==8 || item==9) && enabled(WOOD)) return;
    }
    ((void (*)(s16,s16))0x807578D0)(item,delta);
}
void rupeeChange(s16 amount) {
    if(amount<0 && enabled(MONEY)) return;
    ((void (*)(s16))0x807578E0)(amount);
}
void lowHealth(int sound) {
    if(!box.quiet) ((void (*)(int))0x80757B00)(sound);
}
void refill(u8* p) {
    if(!enabled(MAGIC) || PAUSE(p) || p[0x18875] || p[0x18B4A] ||
        HALF(p,0x17000) || !STATS || !SAVE[0x40]) return;
    int mode=*(vs16*)(SAVE+0x3F28);
    int cap=*(vs16*)(SAVE+0x3F2E);
    /* Let requests, level changes and timed spell effects finish normally. */
    if(mode!=0 && mode!=7 && mode!=11 && mode!=12) return;
    if((cap==48 || cap==96) && cap==SAVE[0x38]*48 && SAVE[0x39]<cap)
        SAVE[0x39]=cap;
}
void interfaceTick(u8* p) {
    ((GameFn)0x801210E0)(p);
    refill(p);
}
static int ready(u8* p) {
    int main=HALF(p,0x16F30);
    return NORMAL_GAME && PAUSE(p)==6 && (main==0 || main==8) &&
        !HALF(p,0x16F1E) && !p[0x16F20] && !p[0x16FE9] &&
        !HALF(p,0x17000) && !p[0x18875] && !p[0x18B4A];
}
static void toggleOption(void) {
    if(!box.page) { box.flags^=1<<box.row; return; }
    switch(box.row) {
        case 0: box.clock^=1;break;
        case 1: DPAD_DISPLAY=(DPAD_DISPLAY+1)%3;break;
        case 2: box.quiet^=1;break;
        case 3: prefs.lighter^=1;break;
        case 4: prefs.precise^=1;break;
    }
}
static void boxInput(u8* p) {
    u16 press=PRESS(p);
    int x=*(s8*)(p+0x16),y=*(s8*)(p+0x17);
    int count=box.page ? 5 : CHEAT_COUNT;
    int axis=(y>40)?-1:(y< -40)?1:(x>40 || x< -40)?2:0;
    int step=0;
    if(axis && axis==box.axis) {
        if(box.repeat) box.repeat--;
        else if(axis!=2) {step=axis;box.repeat=4;}
    } else {
        step=axis;
        box.repeat=10;
        box.axis=axis;
    }
    if(press&(B|START|L_BUTTON)) {box.active=0;box.hold=0;}
    else if(press&Z_BUTTON) {box.page^=1;box.row=0;}
    else if(press&R_BUTTON) box.flags=0;
    else if((press&0x800)||step==-1) box.row=box.row?box.row-1:count-1;
    else if((press&0x400)||step==1) box.row=box.row+1<count?box.row+1:0;
    else if((press&(A|0x300))||step==2) toggleOption();
    else return;
    cursor();
}
void pauseTick(u8* p) {
    u16 input=PRESS(p);
    if(!ready(p)) {box.active=0;box.hold=0;}
    else if(box.active) {boxInput(p);return;}
    else if((input & ~L_BUTTON) || (*(u16*)(p+0x14)&0x300)) {
        box.hold=0;
    } else if((input&L_BUTTON)||box.hold) {
        if(*(u16*)(p+0x14)&L_BUTTON) {
            if(++box.hold>=HOLD_UPDATES) {
                box.active=1;
                box.axis=box.hold=0;
                cursor();
            }
            return;
        }
        /* Release a short L as the original page-left event, just once. */
        box.hold=0;
        PRESS(p)=input|L_BUTTON;
        ((GameFn)0x80163A58)(p);
        PRESS(p)=input;
        return;
    }
    ((GameFn)0x80163A58)(p);
}

static Gfx* band(Gfx* g,int x,int y,int w,int h,u32 rgb,int alpha) {
    gDPSetCombineMode(g++,G_CC_PRIMITIVE,G_CC_PRIMITIVE);
    gDPSetPrimColor(g++,0,0,rgb>>16,(rgb>>8)&255,rgb&255,alpha);
    gDPFillRectangle(g++,x,y,x+w,y+h);
    gDPPipeSync(g++);
    gDPSetCombineMode(g++,G_CC_MODULATEIA_PRIM,G_CC_MODULATEIA_PRIM);
    return g;
}
static Gfx* drawBox(Gfx* g) {
    int count=box.page?5:CHEAT_COUNT;
    g=band(g,51,29,220,187,0x020817,180);
    g=band(g,48,25,220,187,0x76acd6,255);
    g=band(g,50,27,216,183,0x101f40,255);
    g=band(g,51,28,214,24,0x26456f,255);
    g=ink(g,box.page?toolsTitle:cheatTitle,110,32,96,0xffdb87);
    g=band(g,60,55,196,1,0x5780aa,255);
    g=band(g,58,59+box.row*20,200,19,0x275782,255);
    g=band(g,255,59+box.row*20,3,19,0x85ffff,255);
    for(int i=0;i<count;i++) {
        int y=60+i*20;
        int n=(box.flags>>i)&1;
        if(box.page) n=i==0?box.clock:i==1?DPAD_DISPLAY:i==2?box.quiet:i==3?prefs.lighter:prefs.precise;
        const u8* value=n?onText:offText;
        if(box.page && i==1) value=n==2?rightSide:n==1?leftSide:hidden;
        g=ink(g,boxRows[i+(box.page?CHEAT_COUNT:0)],137,y,112,
              box.row==i?0xffea9e:0xf2f7ff);
        g=ink(g,value,65,y,48,n?0x87fff2:0xffbd99);
    }
    g=band(g,60,180,196,1,0x5780aa,255);
    return ink(g,boxKeys,62,186,192,0xbcdeff);
}
static void drawExtras(u8* p) {
    if(!*(u8**)p) return;
    int panel=box.active && ready(p);
    if(!panel && (!box.clock || !NORMAL_GAME || PAUSE(p) || HALF(p,0x17000) ||
        p[0x1F2C] || p[0x18875] || p[0x18B4A] || p[0x1682A] ||
        HALF(p,0x16932)==0x15)) return;
    Gfx* top=*(Gfx**)(*(u8**)p+0x2a4);
    if((u32)top < (u32)GAS(p)+(panel?320:100)*sizeof(Gfx)) return;
    Gfx* g=begin(p);
    if(panel) g=drawBox(g);
    else {
        int t=((u32)TIME*1440)>>16;
        int h=t/60,m=t%60;
        /* Between the tenth heart and B at native 320px width. */
        static const u8 digitX[5]={123,132,138,144,153};
        g=band(g,126,14,40,16,0x071327,178);
        int digits[5]={h/10,h%10,10,m/10,m%10};
        for(int i=0;i<5;i++)
            g=ink(g,clockDigits[digits[i]],digitX[i],14,16,0xffedb5);
    }
    GAS(p)=g;
}
