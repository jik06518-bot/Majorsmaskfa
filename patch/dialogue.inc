/* Engine 1.0 US. Associate physical texture slots with decoded offsets while
 * the native decoder expands the current page. Never change its control stream,
 * input cursors or save data. Row breaks bound the adjustment on the left. */
#define MAX_SLOTS 120
#define CHAR_X ((u8*)0x80757E00)
#define DECODED 0x1682C
#define FIELD_LEN 0x168F8
struct Position {u8 pos, next;};
static struct Position pos[MAX_SLOTS];
static int inputPage;

void loadDialogue(u8* p, int token, int offset, unsigned index) {
    if((unsigned)(token-0x80)<4 && (unsigned)offset<128*MAX_SLOTS && index<200) {
        struct Position* item=pos+(offset>>7);
        unsigned cursor=*(u16*)(p+0x168F4);
        item->pos=index+1;
        item->next=cursor+4<1280 ? p[0x162F0+cursor+4] : 0;
        switch(item->next) {
            case 0xCC: case 0xD0: case 0xD1: case 0xD5: inputPage=1; break;
        }
    }
    ((void(*)(u8*,int,int))0x80757900)(p,token,offset);
}

static int measured(u8* text,int size,int name) {
    int width=0;
    for(int i=0;i<size && i<8;i++) {
        unsigned c=text[i];
        if(name) {
            if(c==32) {width+=6;continue;}
            if((c<33 || c>126) && c!=0x84) break;
        } else if(c<'0' || c>'9') break;
        width+=advances[c-32];
    }
    return width;
}

void reflow(u8* p) {
    u8* text=p+DECODED;
    int length=HALF(p,FIELD_LEN);
    if(length<1 || length>=200 || *(u32*)(p+0x169A0)!=0x3f400000) return;
    u8* x=CHAR_X+(p[0x167F8]&1)*MAX_SLOTS;
    for(int i=0;i<MAX_SLOTS;i++) {
        int start=pos[i].pos;
        if(!start || start>=length) continue;
        const u8* field=flow[pos[i].next];
        int reserve=field[0], units=field[1];
        if(!reserve || i<units) continue;
        int actual=measured(text+start,length-start,pos[i].next==0x16);
        int delta=reserve-field[2]-actual-3;
        if(!actual || delta<=0) continue;
        int end=start;
        while(end<length && text[end]!=0x11 && text[end]!=0x13) end++;
        for(int j=i-units;j<MAX_SLOTS;j++) {
            if(!pos[j].pos) continue;
            if(pos[j].pos>end) break;
            if(x[j]+delta<=243) x[j]+=delta;
        }
    }
}

void decodeDialogue(u8* p) {
    inputPage=0;
    for(int i=0;i<MAX_SLOTS;i++) pos[i].pos=0;
    ((GameFn)0x8015B198)(p);
    reflow(p);
}

void drawDialogue(u8* p,Gfx** output,int count) {
    int height=HALF(p,0x16904), y=HALF(p,0x16902), lines=HALF(p,0x169E0);
    /* Ordinary 2-4 line boxes only. Keep the native choice cursor, notebook,
       credits and special input screens on their own grid. */
    int spaced=!inputPage && height==12 && lines>0 && lines<=3 && !p[0x1692A] &&
        !HALF(p,0x16998) && (p[0x16812]==0 || p[0x16812]==2 || p[0x16812]==6 || p[0x16812]==8);
    if(spaced) {
        HALF(p,0x16904)=14;
        HALF(p,0x16902)=y-lines;
    }
    ((void(*)(u8*,Gfx**,int))0x8015966C)(p,output,count);
    if(spaced) {
        HALF(p,0x16904)=height;
        HALF(p,0x16902)=y;
    }
}
