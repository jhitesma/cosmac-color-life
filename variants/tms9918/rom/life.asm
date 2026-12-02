; =====================================================================
;  LIFE-3  colour Life demonstration unit  --  ROM (2716, 2 KB)
;  CDP1802 @ 1.79 MHz, TMS9918A (NTSC) in multicolour mode, 74C922 keypad
;  Field: 64 x 48 cells, torus.  Each cell = one 4 x 4 multicolour block.
; =====================================================================
;  Memory map (CPU)
;   0000-07FF  ROM (2716, mirrored to 7FFF)   8000-FFFF  RAM (62256)
;  VRAM (the VDP's own 16 KB, reached only through ports 2 and 3)
;   0000-02FF  name table    0800-0DFF  pattern table (the cell colours)
;   1000-107F  sprite attributes        1800-183F  sprite patterns (digits)
;  In multicolour mode cell (x, y) is one nibble of pattern byte
;     (y >> 3) * 256 + (x >> 1) * 8 + (y & 7),  high nibble for even x,
;  once the name table holds the standard multicolour layout. So the
;  colour image is six 256-byte pages and goes to VRAM in one stream.
;  I/O
;   INP 1  keypad code (74C922)      OUT/INP 2  VRAM data (auto-increment)
;   OUT 3  VDP register / address    INP 3      VDP status (clears /INT)
;   EF1    VDP /INT (frame flag)     EF3        key held (74C922 DA)
;  The 1802 needs no wait states: an OUT takes 16 clocks (8.9 us at
;  1.79 MHz), longer than the 9918A's worst-case 8 us between accesses.
;  Registers
;   R2 stack  R3 main PC  R4 keypad poll PC  R5 -> VARS (fixed)
;   No DMA and no interrupts: the VDP refreshes the picture by itself.
; =====================================================================

AGEC    = 0x8000        ; current ages, 64 x 48
AGEN    = 0x8C00        ; next ages
ALV     = 0x9800        ; alive flags, padded 66 x 50 (wrapped borders)
IMG     = 0xA600        ; colour image for the pattern table, 1536 bytes
CTHI    = 0xFE00        ; age -> colour << 4 (left cell), built each render
CTLO    = 0xFF00        ; age -> colour (right cell)
VARS    = 0xFF80
STACK   = 0xFFFF
V_HELD  = 1             ; VARS+0 is I/O scratch
V_PEND  = 2             ; pending action: 2 = new soup, 3 = redraw
V_SHOW  = 3             ; 1 = counter shown
V_MONO  = 4             ; 1 = no colour
V_GEN   = 5             ; four decimal digits, 5..8
V_RNG   = 9             ; xorshift16 state, 9 = hi, 10 = lo
V_TMP   = 11
V_BG    = 12            ; background step 0-3
V_FINE  = 13            ; 1 = fine 15-colour age ramp (key 4)
DENS    = 77            ; soup density, 77/256 = 30 %

        .org 0x0000
RESET:  LDI HIGH(START)
        PHI R3
        LDI LOW(START)
        PLO R3
        SEP R3

; ---------------------------------------------------------------------
;  Keypad poll.  Called with SEP R4, returns with SEP R3.
;  Keys 0, 2, 3, 4 change a setting and ask for a redraw; key 1 asks
;  for a new soup.  Returns D = V_PEND.  Uses only R5 and D; X = R5.
; ---------------------------------------------------------------------
POLLX:  SEP R3
POLL:   SEX R5
        B3 KEYDN
        INC R5                  ; no key: clear held flag
        LDI 0
        STR R5
        DEC R5
        BR RETP
KEYDN:  INC R5
        LDN R5
        DEC R5
        BNZ RETP                ; still the same press
        INC R5
        LDI 1
        STR R5
        DEC R5
        INP 1                   ; key code -> M(R5), D
        ANI 0x0F
        BZ K0
        XRI 1
        BZ K1
        XRI 3
        BZ K2
        XRI 1
        BZ K3
        XRI 7
        BZ K4
        BR RETP                 ; keys 5-F: reserved
K0:     LDI LOW(VARS+V_SHOW)    ; counter sprites on/off
        BR TOG
K3:     LDI LOW(VARS+V_MONO)    ; colour on/off
        BR TOG
K4:     LDI LOW(VARS+V_FINE)    ; fine age ramp on/off
TOG:    PLO R5
        LDN R5
        XRI 1
        STR R5
        BR SETR
K2:     LDI LOW(VARS+V_BG)      ; background step
        PLO R5
        LDN R5
        ADI 1
        ANI 3
        STR R5
SETR:   LDI LOW(VARS+V_PEND)    ; redraw, unless a new soup is pending
        PLO R5
        LDN R5
        XRI 2
        BZ RETP
        LDI 3
        STR R5
        BR RETP
K1:     LDI LOW(VARS+V_PEND)
        PLO R5
        LDI 2
        STR R5
RETP:   LDI LOW(VARS+V_PEND)
        PLO R5
        LDN R5
        DEC R5
        DEC R5                  ; R5 back to VARS
        BR POLLX

; ---------------------------------------------------------------------
;  Power-on
; ---------------------------------------------------------------------
START:  LDI HIGH(STACK)
        PHI R2
        LDI LOW(STACK)
        PLO R2
        LDI HIGH(POLL)
        PHI R4
        LDI LOW(POLL)
        PLO R4
        LDI HIGH(VARS)
        PHI R5
        LDI LOW(VARS)
        PLO R5
; variables: all 0, counter shown
        GHI R5
        PHI RA
        LDI LOW(VARS+1)
        PLO RA
        LDI 13
        PLO RB
VCLR:   LDI 0
        STR RA
        INC RA
        DEC RB
        GLO RB
        BNZ VCLR
        LDI LOW(VARS+V_SHOW)
        PLO RA
        LDI 1
        STR RA
; seed the random generator from whatever the RAM powered up holding
        LDI HIGH(AGEC)
        PHI RF
        LDI 0
        PLO RF
        PLO RD
        PHI RD
        SEX RF
SEED:   GLO RD
        ADD
        PLO RD
        GHI RD
        SHL
        XOR
        PHI RD
        IRX
        GLO RF
        BNZ SEED
        GLO RD
        BNZ SEEDOK
        GHI RD
        BNZ SEEDOK
        LDI 0x5A
        PLO RD
SEEDOK: LDI LOW(VARS+V_RNG)
        PLO RA
        GHI RD
        STR RA
        INC RA
        GLO RD
        STR RA
; VDP: reset the port latch, set all eight registers with the display
; blanked, then point at the name table
        SEX R5
        INP 3
        LDI HIGH(VINIT)
        PHI RE
        LDI LOW(VINIT)
        PLO RE
        SEX RE
        OUT 3                   ; R0 = 00: no external video, M3 off
        OUT 3
        OUT 3                   ; R1 = AA: 16K, blanked, /INT on, M2, 16x16 sprites
        OUT 3
        OUT 3                   ; R2 = 00: name table 0000
        OUT 3
        OUT 3                   ; R3 = 00: (colour table unused in multicolour)
        OUT 3
        OUT 3                   ; R4 = 01: pattern table 0800
        OUT 3
        OUT 3                   ; R5 = 20: sprite attributes 1000
        OUT 3
        OUT 3                   ; R6 = 03: sprite patterns 1800
        OUT 3
        OUT 3                   ; R7 = 0E: grey border (backdrop)
        OUT 3
        OUT 3                   ; VRAM write address 0000
        OUT 3
; name table: row r (0-23), column c holds c + (r >> 2) * 32
        SEX R5
        LDI 0
        PHI RC                  ; base of this group of four rows
        LDI 6
        PHI RB
NBLK:   LDI 4
        PLO RB
NROW:   GHI RC
        PLO RC
        LDI 32
        PHI RD
NCOL:   GLO RC
        STR R5
        OUT 2
        DEC R5
        INC RC
        GHI RD
        SMI 1
        PHI RD
        BNZ NCOL
        DEC RB
        GLO RB
        BNZ NROW
        GHI RC
        ADI 32
        PHI RC
        GHI RB
        SMI 1
        PHI RB
        BNZ NBLK
        LBR SOUP

; ---------------------------------------------------------------------
;  Main loop: act on a pending key, draw, compute, copy, repeat
; ---------------------------------------------------------------------
LOOP:   GHI R5
        PHI RA
        LDI LOW(VARS+V_PEND)
        PLO RA
        LDN RA
        PHI RB
        LDI 0
        STR RA                  ; clear pending
        GHI RB
        XRI 2
        LBZ SOUP
        LBR RENDER

; ---------------------------------------------------------------------
;  New random soup into AGEN, counter to 0000, then COPY
; ---------------------------------------------------------------------
        .page
SOUP:   GHI R5
        PHI RA
        LDI LOW(VARS+V_GEN)
        PLO RA
        LDI 0
        STR RA
        INC RA
        STR RA
        INC RA
        STR RA
        INC RA
        STR RA
        INC RA                  ; -> V_RNG
        LDA RA
        PHI RD
        LDN RA
        PLO RD
        LDI HIGH(AGEN)
        PHI RF
        LDI LOW(AGEN)
        PLO RF
        LDI 48
        PHI RC
SROW:   SEP R4
        LDI 64
        PHI RB
SCELL:  SEX R5                  ; xorshift16 (7,9,8) in RD
        GHI RD
        SHR
        GLO RD
        SHRC
        STR R5
        GHI RD
        XOR
        PHI RD
        GLO RD
        SHR
        LDI 0
        SHRC
        STR R5
        GLO RD
        XOR
        PLO RD
        GHI RD
        SHR
        STR R5
        GLO RD
        XOR
        PLO RD
        STR R5
        GHI RD
        XOR
        PHI RD
        SMI DENS
        LDI 0
        BDF SST
        LDI 1
SST:    STR RF
        INC RF
        GHI RB
        SMI 1
        PHI RB
        BNZ SCELL
        GHI RC
        SMI 1
        PHI RC
        BNZ SROW
        LDI LOW(VARS+V_RNG)
        PLO RA
        GHI RD
        STR RA
        INC RA
        GLO RD
        STR RA
        LBR COPY

; ---------------------------------------------------------------------
;  COPY: AGEN -> AGEC, build alive flags, wrap the borders
; ---------------------------------------------------------------------
COPY:   LDI HIGH(AGEN)
        PHI RF
        LDI LOW(AGEN)
        PLO RF
        LDI HIGH(AGEC)
        PHI R6
        LDI LOW(AGEC)
        PLO R6
        LDI HIGH(ALV+67)
        PHI R7
        LDI LOW(ALV+67)
        PLO R7
        LDI 48
        PHI RC
CROW:   SEP R4
        LDI 64
        PHI RB
CCELL:  LDA RF
        STR R6
        INC R6
        BZ CZ
        LDI 1
CZ:     STR R7
        INC R7
        GHI RB
        SMI 1
        PHI RB
        BNZ CCELL
        INC R7
        INC R7
        GHI RC
        SMI 1
        PHI RC
        BNZ CROW
        LBR CWRAP
; left/right borders, rows 1-48
        .page
CWRAP:  LDI HIGH(ALV+66)
        PHI R7
        LDI LOW(ALV+66)
        PLO R7
        LDI 48
        PHI RC
CWR:    GLO R7
        ADI 64
        PLO R8
        GHI R7
        ADCI 0
        PHI R8
        LDN R8
        STR R7                  ; col 0 = col 64
        INC R8
        INC R7
        LDN R7
        STR R8                  ; col 65 = col 1
        GLO R7
        ADI 65
        PLO R7
        GHI R7
        ADCI 0
        PHI R7
        GHI RC
        SMI 1
        PHI RC
        BNZ CWR
; top/bottom borders
        LDI HIGH(ALV+48*66)
        PHI R7
        LDI LOW(ALV+48*66)
        PLO R7
        LDI HIGH(ALV)
        PHI R8
        LDI LOW(ALV)
        PLO R8
        LDI 66
        PHI RB
CR1:    LDA R7
        STR R8
        INC R8
        GHI RB
        SMI 1
        PHI RB
        BNZ CR1
        LDI HIGH(ALV+66)
        PHI R7
        LDI LOW(ALV+66)
        PLO R7
        LDI HIGH(ALV+49*66)
        PHI R8
        LDI LOW(ALV+49*66)
        PLO R8
        LDI 66
        PHI RB
CR2:    LDA R7
        STR R8
        INC R8
        GHI RB
        SMI 1
        PHI RB
        BNZ CR2
        LBR LOOP

; ---------------------------------------------------------------------
;  RENDER: colour tables for this mode, ages -> colour image in RAM
; ---------------------------------------------------------------------
RENDER: GHI R5
        PHI RA
        LDI LOW(VARS+V_MONO)
        PLO RA
        LDN RA
        BZ RNM
        LDI LOW(MONTAB)
        BR RSRC
RNM:    LDI LOW(VARS+V_FINE)
        PLO RA
        LDN RA
        BZ RBK
        LDI LOW(FINTAB)
        BR RSRC
RBK:    LDI LOW(COLTAB)
RSRC:   PLO RF
        LDI HIGH(COLTAB)
        PHI RF
        LDI HIGH(CTHI)
        PHI RC
        LDI HIGH(CTLO)
        PHI RD
        LDI 0
        PLO RC
        PLO RD
        LDI 17
        PLO RB
RCT:    LDA RF
        STR RD
        INC RD
        SHL
        SHL
        SHL
        SHL
        STR RC
        INC RC
        DEC RB
        GLO RB
        BNZ RCT
; a dead cell shows the background colour
        LDI LOW(VARS+V_BG)
        PLO RA
        LDN RA
        ADI LOW(BACKTAB)
        PLO RF
        LDI 0
        PLO RC
        PLO RD
        LDN RF
        STR RD
        SHL
        SHL
        SHL
        SHL
        STR RC
; colour image: two cells per byte, rows of the image step by 8 bytes
        LDI HIGH(AGEC)
        PHI RF
        LDI LOW(AGEC)
        PLO RF
        LDI HIGH(IMG)
        PHI RC
        LDI LOW(IMG)
        PLO RC
        LDI HIGH(CTHI)
        PHI RE
        LDI HIGH(CTLO)
        PHI RD
        LDI 48
        PHI RB
RROW:   SEP R4
        SEX RC
        LDI 32
        PLO RB
RPAIR:  LDA RF                  ; left cell: colour << 4
        PLO RE
        LDN RE
        STR RC
        LDA RF                  ; right cell: colour
        PLO RD
        LDN RD
        OR
        STR RC
        GLO RC
        ADI 8
        PLO RC
        DEC RB
        GLO RB
        BNZ RPAIR
        GLO RC                  ; 32 x 8 wrapped the page: next image row
        ADI 1
        PLO RC
        XRI 8
        BNZ RNXT
        PLO RC                  ; eighth row done: next page
        GHI RC
        ADI 1
        PHI RC
RNXT:   GHI RB
        SMI 1
        PHI RB
        BNZ RROW
        LBR UPLOAD

; ---------------------------------------------------------------------
;  UPLOAD at the start of vertical blank: counter sprites, then the
;  pattern table, top of the screen first.  An OUT 2 per byte, unrolled
;  by 32, writes 8 bytes (one 4-line band) in about 78 us, ahead of the
;  beam's 64 us a line, which starts 70 lines (4.4 ms) after the flag.
; ---------------------------------------------------------------------
        .page
UPLOAD: SEX R5
        INP 3                   ; clear a stale frame flag
VWAIT:  BN1 VWAIT
        INP 3                   ; vertical blank has begun; clear /INT
        GHI R5
        PHI RA
        LDI LOW(VARS+V_SHOW)
        PLO RA
        LDN RA
        BZ USOFF
        LDI LOW(SATON)
        BR USAT
USOFF:  LDI LOW(SATOFF)
USAT:   PLO RE
        LDI HIGH(SATON)
        PHI RE
        SEX RE
        OUT 3                   ; VRAM write address 1000
        OUT 3
        OUT 2                   ; four sprites and the end marker, or just the end marker
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        LDI LOW(VSPR)           ; (RE is past SATON or SATOFF: point it at VSPR)
        PLO RE
        OUT 3                   ; VRAM write address 1800 (sprite patterns 0 and 4)
        OUT 3
        LDI HIGH(FONT)
        PHI RE
        LDI LOW(VARS+V_GEN)
        PLO RA
        LDI 4
        PLO RB
UDIG:   LDA RA                  ; digit * 16 = its glyph in the font page
        SHL
        SHL
        SHL
        SHL
        PLO RE
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        DEC RB
        GLO RB
        BNZ UDIG
        LDI HIGH(VPAT)
        PHI RE
        LDI LOW(VPAT)
        PLO RE
        OUT 3                   ; VRAM write address 0800
        OUT 3
        LDI HIGH(IMG)
        PHI RE
        LDI LOW(IMG)
        PLO RE
        LDI 48
        PLO RB
UPAT:   OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        OUT 2
        DEC RB
        GLO RB
        BNZ UPAT
        LDI HIGH(VON)
        PHI RE
        LDI LOW(VON)
        PLO RE
        OUT 3                   ; R1 = EA: display on (from the first frame on)
        OUT 3
        LBR COMPUTE

; ---------------------------------------------------------------------
;  COMPUTE one generation: AGEC + ALV -> AGEN
;  Column sums S slide along each row; T = S(x-1)+S(x)+S(x+1)
;  includes the cell itself, so: born if T=3, survive if T=3 or 4.
; ---------------------------------------------------------------------
        .page
COMPUTE: LDI HIGH(ALV)
        PHI R7
        LDI LOW(ALV)
        PLO R7
        LDI HIGH(ALV+66)
        PHI R8
        LDI LOW(ALV+66)
        PLO R8
        LDI HIGH(ALV+132)
        PHI R9
        LDI LOW(ALV+132)
        PLO R9
        LDI HIGH(AGEC)
        PHI RF
        LDI LOW(AGEC)
        PLO RF
        LDI HIGH(AGEN)
        PHI R6
        LDI LOW(AGEN)
        PLO R6
        GHI R5
        PHI RA
        LDI LOW(VARS+V_TMP)
        PLO RA
        LDI 48
        PHI RC
CROWX:  SEP R4                  ; keypad; start over if a key asked for something
        LBNZ LOOP
        SEX R7                  ; S(0)
        LDXA
        SEX R8
        ADD
        IRX
        SEX R9
        ADD
        IRX
        SEX RA
        STR RA
        SEX R7                  ; S(1)
        LDXA
        SEX R8
        ADD
        IRX
        SEX R9
        ADD
        IRX
        PLO RD
        SEX RA
        ADD
        PLO RB                  ; pair = S(0)+S(1)
        LDI 64
        PHI RB
CCX:    SEX R7                  ; s = next column sum
        LDXA
        SEX R8
        ADD
        IRX
        SEX R9
        ADD
        IRX
        PLO RE
        SEX RA
        STR RA
        GLO RB
        ADD
        PLO RC                  ; T
        GLO RD
        ADD
        PLO RB                  ; pair = S(x) + s
        GLO RE
        PLO RD                  ; S(x) = s
        LDA RF                  ; age of this cell
        BZ DEADC
        PLO RE
        GLO RC
        SMI 3
        BZ SURV
        SMI 1
        BNZ DIE
SURV:   GLO RE
        ADI 1
        PLO RE
        XRI 17
        BNZ SOK
        LDI 16                  ; ages stop at 16
        BR STO
SOK:    GLO RE
        BR STO
DEADC:  GLO RC
        XRI 3
        BNZ DIE
        LDI 1
        BR STO
DIE:    LDI 0
STO:    STR R6
        INC R6
        GHI RB
        SMI 1
        PHI RB
        BNZ CCX
        GHI RC
        SMI 1
        PHI RC
        LBNZ CROWX
; generation finished: counter + 1 (decimal, 9999 -> 0000)
        LDI LOW(VARS+V_GEN+3)
        PLO RA
        LDI 4
        PLO RB
GINC:   LDN RA
        ADI 1
        STR RA
        XRI 10
        BNZ GDONE
        STR RA
        DEC RA
        DEC RB
        GLO RB
        BNZ GINC
GDONE:  LBR COPY

; ---------------------------------------------------------------------
;  Tables
; ---------------------------------------------------------------------
        .page
; age -> TMS9918A colour.  Entry 0 is replaced by the background.
; The rule all three units follow: 1 green, 2 yellow, 3-4 red,
; 5-8 violet, 9-15 aqua, 16+ white.
COLTAB: .db 0, 2, 11, 8, 8, 13, 13, 13, 13, 7, 7, 7, 7, 7, 7, 7, 15
; key 4: every age 1-15 its own colour, all fifteen the VDP has
FINTAB: .db 0, 2, 3, 11, 10, 9, 8, 6, 13, 5, 4, 7, 12, 1, 14, 15, 15
MONTAB: .db 0, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15
BACKTAB: .db 4, 1, 12, 6        ; blue, black, green, red
VINIT:  .db 0x00, 0x80, 0xAA, 0x81, 0x00, 0x82, 0x00, 0x83
        .db 0x01, 0x84, 0x20, 0x85, 0x03, 0x86, 0x0E, 0x87
        .db 0x00, 0x40
; sprite attributes: Y, X, pattern, colour.  Two 16 x 16 white sprites
; hold two digits each; two black copies one pixel down-right are the
; shadow.  Four sprites on a line: exactly the VDP's limit.
SATON:  .db 0x00, 0x50
        .db 5, 6, 0, 15,  5, 22, 4, 15,  6, 7, 0, 1,  6, 23, 4, 1,  0xD0
SATOFF: .db 0x00, 0x50
        .db 0xD0, 0xD0, 0xD0, 0xD0, 0xD0, 0xD0, 0xD0, 0xD0, 0xD0
        .db 0xD0, 0xD0, 0xD0, 0xD0, 0xD0, 0xD0, 0xD0, 0xD0
VSPR:   .db 0x00, 0x58
VPAT:   .db 0x00, 0x48
VON:    .db 0xEA, 0x81

; sprite digit font: 5 x 7 glyphs, rows doubled, one 8 x 16 half-sprite each
        .page
FONT:   .db 0x00,0x38,0x38,0x44,0x44,0x4C,0x4C,0x54,0x54,0x64,0x64,0x44,0x44,0x38,0x38,0x00
        .db 0x00,0x10,0x10,0x30,0x30,0x10,0x10,0x10,0x10,0x10,0x10,0x10,0x10,0x38,0x38,0x00
        .db 0x00,0x38,0x38,0x44,0x44,0x04,0x04,0x08,0x08,0x10,0x10,0x20,0x20,0x7C,0x7C,0x00
        .db 0x00,0x7C,0x7C,0x08,0x08,0x10,0x10,0x08,0x08,0x04,0x04,0x44,0x44,0x38,0x38,0x00
        .db 0x00,0x08,0x08,0x18,0x18,0x28,0x28,0x48,0x48,0x7C,0x7C,0x08,0x08,0x08,0x08,0x00
        .db 0x00,0x7C,0x7C,0x40,0x40,0x78,0x78,0x04,0x04,0x04,0x04,0x44,0x44,0x38,0x38,0x00
        .db 0x00,0x18,0x18,0x20,0x20,0x40,0x40,0x78,0x78,0x44,0x44,0x44,0x44,0x38,0x38,0x00
        .db 0x00,0x7C,0x7C,0x04,0x04,0x08,0x08,0x10,0x10,0x20,0x20,0x20,0x20,0x20,0x20,0x00
        .db 0x00,0x38,0x38,0x44,0x44,0x44,0x44,0x38,0x38,0x44,0x44,0x44,0x44,0x38,0x38,0x00
        .db 0x00,0x38,0x38,0x44,0x44,0x44,0x44,0x3C,0x3C,0x04,0x04,0x08,0x08,0x30,0x30,0x00
