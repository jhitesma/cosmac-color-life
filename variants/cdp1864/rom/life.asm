; =====================================================================
;  LIFE-1  colour Life demonstration unit  --  ROM (2716, 2 KB)
;  CDP1802 @ 1.75 MHz, CDP1864C (PAL, 312 lines), colour board, 74C922 keypad
;  Field: 32 x 24 cells, torus.  Each cell = 2 px x 8 lines, own colour.
; =====================================================================
;  Memory map
;   0000-07FF  ROM (2716)               1000-1FFF  RAM (8 x 2114)
;   2000-2FFF  colour RAM, write-only   (4 x 2114 as 256 x 16)
;  Colour RAM write address: 2000 + row*64 + lane*8 + byte
;   byte = cell x / 4, lane = cell x mod 4, row = cell y (0-23)
;   nibble: bit0 R, bit1 G, bit2 B, bit3 LIT (pixel uses this colour)
;  I/O
;   INP 1  1864 display on (69)   INP 4  1864 display off (6C)
;   OUT 1  1864 background step (61, also enables)
;   OUT 4  1864 tone latch (64, unused)   INP 2  keypad code (74C922)
;   N0 and N2 together are illegal for the 1864: no port 5 or 7
;   EF3    key held (74C922 DA)
;  Registers
;   R0 DMA pointer  R1 interrupt PC  R2 stack  R3 main PC
;   R4 keypad poll PC  R5 -> VARS (fixed)
; =====================================================================

BMP     = 0x1000        ; 64 x 192 bitmap, 1536 bytes
AGEC    = 0x1600        ; current ages, 32 x 24
AGEN    = 0x1900        ; next ages
ALV     = 0x1C00        ; alive flags, padded 34 x 26 (wrapped borders)
VARS    = 0x1F80
STACK   = 0x1FFF
CRAM    = 0x2000
V_HELD  = 1             ; VARS+0 is I/O scratch
V_PEND  = 2             ; pending key action: 1 = counter, 2 = new soup
V_SHOW  = 3             ; 1 = counter shown
V_MONO  = 4             ; 1 = no colour
V_GEN   = 5             ; four decimal digits, 5..8
V_RNG   = 9             ; xorshift16 state, 9 = hi, 10 = lo
V_TMP   = 11
DENS    = 77            ; soup density, 77/256 = 30 %

        .org 0x0000
RESET:  LDI HIGH(START)         ; reset leaves P=0 with R0 = PC;
        PHI R3                  ; move to R3 before DMA can touch R0
        LDI LOW(START)
        PLO R3
        SEP R3

; ---------------------------------------------------------------------
;  1864 interrupt, once per field, two lines before the picture.
;  Follows RCA's rule (CDP1864C data sheet, Fig. 5): exactly 29 cycles
;  from the S3 interrupt response to the first DMA, one early 3-cycle
;  instruction among them. Then the routine holds the CPU in 2-cycle
;  branches until the 192-line display ends, because a 3-cycle
;  instruction during the display makes the 1864 drop sync.
; ---------------------------------------------------------------------
INTX:   LDXA                    ; restore D
        RET                     ; restore X,P and re-enable interrupts
INT:    NOP                     ;  3  program sync
        DEC R2                  ;  5
        SAV                     ;  7  save X,P
        DEC R2                  ;  9
        STR R2                  ; 11  save D (nothing below changes DF)
        LDI HIGH(BMP)           ; 13
        PHI R0                  ; 15
        LDI LOW(BMP)            ; 17
        PLO R0                  ; 19  R0 -> bitmap
        NOP                     ; 22
        NOP                     ; 25
        SEX R2                  ; 27
        SEX R2                  ; 29  first DMA follows
DW1:    B1 DW1                  ; EF1's first pulse ends as the display starts
DW2:    BN1 DW2                 ; wait for the pulse 4 lines before the end
DW3:    B1 DW3                  ; and for its end: the display is over
        BR INTX

; ---------------------------------------------------------------------
;  Keypad poll.  Called with SEP R4, returns with SEP R3.
;  Key 2 and key 3 act at once; keys 0 and 1 set V_PEND.
;  Returns D = V_PEND.  Uses only R5 and D.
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
        INP 2                   ; key code -> M(R5), D
        ANI 0x0F
        BZ K0
        XRI 1
        BZ K1
        XRI 3
        BZ K2
        XRI 1
        BZ K3
        BR RETP                 ; keys 4-F: reserved
K0:     LDI 1
        BR SETP
K1:     LDI 2
SETP:   INC R5
        INC R5
        STR R5
        DEC R5
        DEC R5
        BR RETP
K2:     OUT 1                   ; 1864 background step, code 61 (R5 advances)
        DEC R5
        BR RETP
K3:     GLO R5
        ADI V_MONO
        PLO R5
        LDN R5
        XRI 1
        STR R5
        GLO R5
        SMI V_MONO
        PLO R5
RETP:   INC R5
        INC R5
        LDN R5
        DEC R5
        DEC R5
        BR POLLX

; ---------------------------------------------------------------------
;  Power-on
; ---------------------------------------------------------------------
START:  LDI HIGH(STACK)
        PHI R2
        LDI LOW(STACK)
        PLO R2
        LDI HIGH(INT)
        PHI R1
        LDI LOW(INT)
        PLO R1
        LDI HIGH(POLL)
        PHI R4
        LDI LOW(POLL)
        PLO R4
        LDI HIGH(VARS)
        PHI R5
        LDI LOW(VARS)
        PLO R5
; seed the random generator from whatever the RAM powered up holding
        LDI HIGH(BMP)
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
SEEDOK: GLO R5
        ADI V_RNG
        PLO RA
        GHI R5
        PHI RA
        GHI RD
        STR RA
        INC RA
        GLO RD
        STR RA
; bitmap: all pixels on (colour RAM decides what shows)
        LDI HIGH(BMP)
        PHI RF
        LDI 0
        PLO RF
FILL:   LDI 0xFF
        STR RF
        INC RF
        GHI RF
        XRI HIGH(BMP+0x600)
        BNZ FILL
; variables
        GLO R5
        PLO RA
        GHI R5
        PHI RA
        LDI 0
        INC RA
        STR RA                  ; held
        INC RA
        STR RA                  ; pending
        INC RA
        LDI 1
        STR RA                  ; show counter
        INC RA
        LDI 0
        STR RA                  ; colour on
        SEX R5
        INP 1                   ; 1864 display on
        LBR SOUP

; ---------------------------------------------------------------------
;  Main loop: act on a pending key, draw, compute, copy, repeat
; ---------------------------------------------------------------------
LOOP:   GLO R5
        ADI V_PEND
        PLO RA
        GHI R5
        PHI RA
        LDN RA
        LBZ RENDER
        XRI 1
        BNZ DOSOUP
        STR RA                  ; D = 0: clear pending
        INC RA
        LDN RA
        XRI 1
        STR RA                  ; toggle counter
        LBR RENDER
DOSOUP: LDI 0
        STR RA
        LBR SOUP

; ---------------------------------------------------------------------
;  New random soup into AGEN, counter to 0000, then COPY
; ---------------------------------------------------------------------
        .page
SOUP:   GLO R5
        ADI V_GEN
        PLO RA
        GHI R5
        PHI RA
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
        LDI 24
        PHI RC
SROW:   SEP R4
        LDI 32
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
        GLO R5
        ADI V_RNG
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
        LDI HIGH(ALV+35)
        PHI R7
        LDI LOW(ALV+35)
        PLO R7
        LDI 24
        PHI RC
CROW:   SEP R4
        LDI 32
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
; left/right borders, rows 1-24
        LDI HIGH(ALV+34)
        PHI R7
        LDI LOW(ALV+34)
        PLO R7
        LDI 24
        PHI RC
CWR:    GLO R7
        ADI 32
        PLO R8
        GHI R7
        ADCI 0
        PHI R8
        LDN R8
        STR R7                  ; col 0 = col 32
        INC R8
        INC R7
        LDN R7
        STR R8                  ; col 33 = col 1
        GLO R7
        ADI 33
        PLO R7
        GHI R7
        ADCI 0
        PHI R7
        GHI RC
        SMI 1
        PHI RC
        BNZ CWR
; top/bottom borders
        LDI HIGH(ALV+24*34)
        PHI R7
        LDI LOW(ALV+24*34)
        PLO R7
        LDI HIGH(ALV)
        PHI R8
        LDI LOW(ALV)
        PLO R8
        LDI 34
        PHI RB
CR1:    LDA R7
        STR R8
        INC R8
        GHI RB
        SMI 1
        PHI RB
        BNZ CR1
        LDI HIGH(ALV+34)
        PHI R7
        LDI LOW(ALV+34)
        PLO R7
        LDI HIGH(ALV+25*34)
        PHI R8
        LDI LOW(ALV+25*34)
        PLO R8
        LDI 34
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
;  RENDER: ages -> colour RAM, then the counter box
; ---------------------------------------------------------------------
        .page
RENDER: GLO R5
        ADI V_MONO
        PLO RA
        GHI R5
        PHI RA
        LDN RA
        BZ RCOL
        LDI HIGH(MONTAB)
        BR RSET
RCOL:   LDI HIGH(COLTAB)
RSET:   PHI RE
        LDI HIGH(AGEC)
        PHI RF
        LDI LOW(AGEC)
        PLO RF
        LDI HIGH(CRAM)
        PHI RC
        LDI LOW(CRAM)
        PLO RC
        LDI 24
        PHI RD
RROW:   SEP R4
        LDI 8
        PHI RB
RBYTE:  LDA RF                  ; lane 0
        PLO RE
        LDN RE
        STR RC
        GLO RC
        ADI 8
        PLO RC
        LDA RF                  ; lane 1
        PLO RE
        LDN RE
        STR RC
        GLO RC
        ADI 8
        PLO RC
        LDA RF                  ; lane 2
        PLO RE
        LDN RE
        STR RC
        GLO RC
        ADI 8
        PLO RC
        LDA RF                  ; lane 3
        PLO RE
        LDN RE
        STR RC
        GLO RC
        SMI 23                  ; back to lane 0, next byte
        PLO RC
        GHI RB
        SMI 1
        PHI RB
        BNZ RBYTE
        GLO RC
        ADI 56                  ; next row of colour RAM
        PLO RC
        GHI RC
        ADCI 0
        PHI RC
        GHI RD
        SMI 1
        PHI RD
        BNZ RROW
        GLO R5
        ADI V_SHOW
        PLO RA
        LDN RA
        LBNZ COUNTER
; counter hidden: box area of the bitmap back to all-on
        LDI HIGH(BMP)
        PHI RC
        LDI LOW(BMP)
        PLO RC
        LDI 32
        PHI RB
NC1:    LDI 0xFF
        STR RC
        INC RC
        STR RC
        INC RC
        STR RC
        GLO RC
        ADI 6
        PLO RC
        GHI RB
        SMI 1
        PHI RB
        BNZ NC1
        LBR COMPUTE

; counter shown: 18 x 32 px box in the top-left corner, white digits
        .page
COUNTER: LDI HIGH(BMP)
        PHI RC
        LDI LOW(BMP)
        PLO RC
        LDI 32
        PHI RB
CB1:    LDI 0
        STR RC
        INC RC
        STR RC
        INC RC
        LDN RC
        ANI 0x3F                ; keep pixels 18-23 on
        STR RC
        GLO RC
        ADI 6
        PLO RC
        GHI RB
        SMI 1
        PHI RB
        BNZ CB1
        GLO R5
        ADI V_GEN
        PLO RA
        SEX RA
        LDI HIGH(FONTHI)
        PHI R7
        PHI R8
        PHI R9
        PHI R6
        LDX                     ; digit * 5 + table
        SHL
        SHL
        ADD
        ADI LOW(FONTHI)
        PLO R7
        IRX
        LDX
        SHL
        SHL
        ADD
        ADI LOW(FONTLO)
        PLO R8
        IRX
        LDX
        SHL
        SHL
        ADD
        ADI LOW(FONTHI)
        PLO R9
        IRX
        LDX
        SHL
        SHL
        ADD
        ADI LOW(FONTLO)
        PLO R6
        LDI HIGH(BMP+32)        ; digits start on line 4
        PHI RC
        LDI LOW(BMP+32)
        PLO RC
        LDI 5
        PHI RB
CDR:    SEX R8
        LDN R7
        OR
        PLO RD                  ; byte 0 = digits 0,1
        SEX R6
        LDN R9
        OR
        PHI RD                  ; byte 1 = digits 2,3
        INC R7
        INC R8
        INC R9
        INC R6
        LDI 4
        PLO RB
CDL:    GLO RD
        STR RC
        INC RC
        GHI RD
        STR RC
        GLO RC
        ADI 7
        PLO RC
        DEC RB
        GLO RB
        BNZ CDL
        GHI RB
        SMI 1
        PHI RB
        BNZ CDR
; box colour: cells 0-8 of rows 0-3 white
        LDI HIGH(CRAM)
        PHI RC
        LDI LOW(CRAM)
        PLO RC
        LDI 4
        PHI RB
CCB:    LDI 4
        PLO RB
CK:     LDI 0x0F
        STR RC
        INC RC
        STR RC
        GLO RC
        ADI 7
        PLO RC
        DEC RB
        GLO RB
        BNZ CK
        GLO RC
        SMI 30
        PLO RC
        LDI 0x0F
        STR RC
        GLO RC
        ADI 62
        PLO RC
        GHI RB
        SMI 1
        PHI RB
        BNZ CCB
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
        LDI HIGH(ALV+34)
        PHI R8
        LDI LOW(ALV+34)
        PLO R8
        LDI HIGH(ALV+68)
        PHI R9
        LDI LOW(ALV+68)
        PLO R9
        LDI HIGH(AGEC)
        PHI RF
        LDI LOW(AGEC)
        PLO RF
        LDI HIGH(AGEN)
        PHI R6
        LDI LOW(AGEN)
        PLO R6
        GLO R5
        ADI V_TMP
        PLO RA
        GHI R5
        PHI RA
        LDI 24
        PHI RC
CROWX:  SEP R4                  ; keypad; abort if 0 or 1 was pressed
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
        LDI 32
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
        GLO R5
        ADI V_GEN+3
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
        .org 0x0700
COLTAB: .db 0x00, 0x0A, 0x0B, 0x09, 0x09, 0x0D, 0x0D, 0x0D, 0x0D
        .db 0x0E, 0x0E, 0x0E, 0x0E, 0x0E, 0x0E, 0x0E, 0x0F
FONTHI: .db 0x70,0x50,0x50,0x50,0x70, 0x20,0x60,0x20,0x20,0x70
        .db 0x70,0x10,0x70,0x40,0x70, 0x70,0x10,0x70,0x10,0x70
        .db 0x50,0x50,0x70,0x10,0x10, 0x70,0x40,0x70,0x10,0x70
        .db 0x70,0x40,0x70,0x50,0x70, 0x70,0x10,0x10,0x20,0x20
        .db 0x70,0x50,0x70,0x50,0x70, 0x70,0x50,0x70,0x10,0x70
FONTLO: .db 0x07,0x05,0x05,0x05,0x07, 0x02,0x06,0x02,0x02,0x07
        .db 0x07,0x01,0x07,0x04,0x07, 0x07,0x01,0x07,0x01,0x07
        .db 0x05,0x05,0x07,0x01,0x01, 0x07,0x04,0x07,0x01,0x07
        .db 0x07,0x04,0x07,0x05,0x07, 0x07,0x01,0x01,0x02,0x02
        .db 0x07,0x05,0x07,0x05,0x07, 0x07,0x05,0x07,0x01,0x07
        .org 0x0600
MONTAB: .db 0x00, 0x0F, 0x0F, 0x0F, 0x0F, 0x0F, 0x0F, 0x0F, 0x0F
        .db 0x0F, 0x0F, 0x0F, 0x0F, 0x0F, 0x0F, 0x0F, 0x0F
