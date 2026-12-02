; =====================================================================
;  LIFE-2  colour Life demonstration unit  --  ROM (2716, 2 KB)
;  CDP1802 @ 2.835 MHz, CDP1869 + CDP1870 VIS (NTSC), 74C922 keypad
;  Field: 40 x 24 cells, torus.  Each cell = one 6 x 8 character.
; =====================================================================
;  Memory map (CPU)
;   0000-07FF  ROM (2716, mirrored to 7FFF)   8000-BFFF  RAM (62256, 16 KB used)
;   F400-F7FF  character memory (1 KB: 128 characters x 8 lines)
;   F800-FFFF  page memory (2 KB: two 960-byte pages, double-page mode)
;  Page and character memory answer the CPU only outside the 192
;  display lines.  Each generation is drawn into the hidden page during
;  six frames' non-display time, then OUT 7 moves the home address to
;  it: the picture changes between two frames, never during one.
;  Page byte: bit 7 = PCB (green), bits 0-6 = character code.
;  Character code = glyph * 4 + colour, colour bit 0 = red (CCB0),
;  bit 1 = blue (CCB1); glyph 0 = solid (live cell), 1 = checker
;  (dead cell: half-tone of the background colour), 2-11 = digits.
;  I/O
;   OUT 3  1870 command (data bus)    OUT 4  1869 tone     (address bus)
;   OUT 5  1869 format + noise        OUT 6  page memory address
;   OUT 7  home address               INP 1  keypad code (74C922)
;   EF1    /PREDISPLAY (low from one line before the display to its end;
;          RCA's ICAN-6953 code waits on it with B1 before each write)
;   EF3    key held (74C922 DA)
;  The 1869's registers take their data from the address bus during
;  OUT, i.e. the value of R(X), so they are loaded with SEX Rn / OUT n.
;  Registers
;   R2 stack  R3 main PC  R4 keypad poll PC  R5 -> VARS (fixed)
;   No DMA and no interrupts: the VIS refreshes the picture by itself.
; =====================================================================

AGEC    = 0x8000        ; current ages, 40 x 24
AGEN    = 0x8400        ; next ages
ALV     = 0x8800        ; alive flags, padded 42 x 26 (wrapped borders)
IMG     = 0x9000        ; next picture, 960 page bytes
CTAB    = 0x9400        ; age -> page byte, built each render
VARS    = 0xBF80
STACK   = 0xBFFF
CMEM    = 0xF400
PMEM    = 0xF800
PAGE1   = 0xF800+960    ; second page (home address 960)
V_HELD  = 1             ; VARS+0 is I/O scratch
V_PEND  = 2             ; pending action: 2 = new soup, 3 = redraw
V_SHOW  = 3             ; 1 = counter shown
V_MONO  = 4             ; 1 = no colour
V_GEN   = 5             ; four decimal digits, 5..8
V_RNG   = 9             ; xorshift16 state, 9 = hi, 10 = lo
V_TMP   = 11
V_BG    = 12            ; background step 0-3
V_PAGE  = 13            ; page on screen: 0 or 1
DENS    = 77            ; soup density, 77/256 = 30 %
; 1869 format word (OUT 5): noise off (bit 15), 24 rows (FRES VERT,
; bit 7), double page (bit 6), 8-line matrix (9-LINE bit 3 high)
FMT     = 0x80C8
FMTCM   = 0x80C9        ; the same with CMEM ACCESS MODE (bit 0)
; 1870 command (OUT 3): 40 columns (FRES HORZ, bit 7), colour bits
; CCB0 = red, CCB1 = blue, PCB = green (COLB = 00), black background
CMDON   = 0x80
CMDOFF  = 0x90          ; the same with DISP OFF (bit 4)
NGLYPH  = 12

        .org 0x0000
RESET:  LDI HIGH(START)
        PHI R3
        LDI LOW(START)
        PLO R3
        SEP R3

; ---------------------------------------------------------------------
;  Keypad poll.  Called with SEP R4, returns with SEP R3.
;  Keys 0, 2, 3 change a setting and ask for a redraw; key 1 asks for
;  a new soup.  Returns D = V_PEND.  Uses only R5 and D; X = R5.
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
        BR RETP                 ; keys 4-F: reserved
K0:     LDI LOW(VARS+V_SHOW)    ; counter on/off
        BR TOG
K3:     LDI LOW(VARS+V_MONO)    ; colour on/off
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
; the VIS has no reset input: turn the display off first, so page and
; character memory can be loaded at any time.  DISP OFF takes effect at
; the end of the frame, so wait out more than one frame (5895 cycles).
        SEX R3
        OUT 3
        .db CMDOFF
        LDI 0x08
        PHI RB
        LDI 0
        PLO RB
DLY:    DEC RB                  ; 1793 x 6 cycles = 1.8 frames
        GHI RB
        BNZ DLY
        LDI HIGH(0x0080)        ; tone off
        PHI RE
        LDI LOW(0x0080)
        PLO RE
        SEX RE
        OUT 4
        LDI HIGH(FMT)
        PHI RE
        LDI LOW(FMT)
        PLO RE
        OUT 5
        LDI 0                   ; home address 0: page 0 on screen
        PHI RE
        PLO RE
        OUT 7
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
        LBR CHARS

; ---------------------------------------------------------------------
;  Character memory.  The 1869 addresses it with the page-memory byte
;  (character) and MA0-2 (line).  In CMEM ACCESS MODE the character
;  comes from the page-memory location named by OUT 6, so page memory
;  0-47 first gets the codes 0-47, then OUT 6 steps through them.
; ---------------------------------------------------------------------
        .page
CHARS:  LDI HIGH(PMEM)
        PHI RD
        LDI 0
        PLO RD
CCODE:  GLO RD
        STR RD
        INC RD
        GLO RD
        XRI NGLYPH*4
        BNZ CCODE
        LDI HIGH(FMTCM)
        PHI RE
        LDI LOW(FMTCM)
        PLO RE
        SEX RE
        OUT 5                   ; CMEM ACCESS MODE on
        LDI 0
        PHI RE
        PLO RE                  ; RE = character code, stepped by OUT 6
        LDI HIGH(GLYPHS)
        PHI RF
        LDI HIGH(CMEM)
        PHI RD
CCHR:   GLO RE                  ; colour bits: code & 3 -> CCB1/CCB0 (bits 7, 6)
        ANI 3
        SHL
        SHL
        SHL
        SHL
        SHL
        SHL
        STR R5
        GLO RE                  ; glyph (code / 4) * 8
        SHR
        SHR
        SHL
        SHL
        SHL
        PLO RF
        SEX RE
        OUT 6                   ; this character, RE + 1
        SEX R5
        LDI LOW(CMEM)
        PLO RD
        LDI 8
        PLO RB
CLIN:   LDA RF
        OR
        STR RD
        INC RD
        DEC RB
        GLO RB
        BNZ CLIN
        GLO RE
        XRI NGLYPH*4
        BNZ CCHR
        LDI HIGH(FMT)
        PHI RE
        LDI LOW(FMT)
        PLO RE
        SEX RE
        OUT 5                   ; CMEM ACCESS MODE off
; both pages black (dead cells on the black background)
        LDI HIGH(PMEM)
        PHI RD
        LDI 0
        PLO RD
PCLR:   LDI 0x04
        STR RD
        INC RD
        GHI RD
        BNZ PCLR                ; until RD wraps to 0000
        SEX R3
        OUT 3                   ; display on, from the next frame
        .db CMDON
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
        LDI 24
        PHI RC
SROW:   SEP R4
        LDI 40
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
        LDI HIGH(ALV+43)
        PHI R7
        LDI LOW(ALV+43)
        PLO R7
        LDI 24
        PHI RC
CROW:   SEP R4
        LDI 40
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
; left/right borders, rows 1-24
        .page
CWRAP:  LDI HIGH(ALV+42)
        PHI R7
        LDI LOW(ALV+42)
        PLO R7
        LDI 24
        PHI RC
CWR:    GLO R7
        ADI 40
        PLO R8
        GHI R7
        ADCI 0
        PHI R8
        LDN R8
        STR R7                  ; col 0 = col 40
        INC R8
        INC R7
        LDN R7
        STR R8                  ; col 41 = col 1
        GLO R7
        ADI 41
        PLO R7
        GHI R7
        ADCI 0
        PHI R7
        GHI RC
        SMI 1
        PHI RC
        BNZ CWR
; top/bottom borders
        LDI HIGH(ALV+24*42)
        PHI R7
        LDI LOW(ALV+24*42)
        PLO R7
        LDI HIGH(ALV)
        PHI R8
        LDI LOW(ALV)
        PLO R8
        LDI 42
        PHI RB
CR1:    LDA R7
        STR R8
        INC R8
        GHI RB
        SMI 1
        PHI RB
        BNZ CR1
        LDI HIGH(ALV+42)
        PHI R7
        LDI LOW(ALV+42)
        PLO R7
        LDI HIGH(ALV+25*42)
        PHI R8
        LDI LOW(ALV+25*42)
        PLO R8
        LDI 42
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
;  RENDER: age -> page byte table for this mode, ages -> picture in RAM,
;  then the counter: four white digits in the top-left corner
; ---------------------------------------------------------------------
        .page
RENDER: GHI R5
        PHI RA
        LDI LOW(VARS+V_MONO)
        PLO RA
        LDN RA
        BZ RCOL
        LDI LOW(MONTAB)
        BR RSRC
RCOL:   LDI LOW(COLTAB)
RSRC:   PLO RF
        LDI HIGH(COLTAB)
        PHI RF
        LDI HIGH(CTAB)
        PHI RD
        LDI 0
        PLO RD
        LDI 17
        PLO RB
RCT:    LDA RF
        STR RD
        INC RD
        DEC RB
        GLO RB
        BNZ RCT
; a dead cell is the half-tone glyph in the background colour
        LDI LOW(VARS+V_BG)
        PLO RA
        LDN RA
        ADI LOW(BACKTAB)
        PLO RF
        LDI 0
        PLO RD
        LDN RF
        STR RD
; the picture: one page byte per cell
        LDI HIGH(AGEC)
        PHI RF
        LDI LOW(AGEC)
        PLO RF
        LDI HIGH(IMG)
        PHI RC
        LDI LOW(IMG)
        PLO RC
        LDI HIGH(CTAB)
        PHI RE
        LDI 24
        PHI RB
RROW:   SEP R4
        LDI 40
        PLO RB
RCELL:  LDA RF
        PLO RE
        LDN RE
        STR RC
        INC RC
        DEC RB
        GLO RB
        BNZ RCELL
        GHI RB
        SMI 1
        PHI RB
        BNZ RROW
; counter: digit d is character (2 + d) * 4 + 3 (white), PCB set
        LDI LOW(VARS+V_SHOW)
        PLO RA
        LDN RA
        BZ UPLOAD
        LDI LOW(VARS+V_GEN)
        PLO RA
        LDI HIGH(IMG)
        PHI RC
        LDI LOW(IMG)
        PLO RC
        LDI 4
        PLO RB
RDIG:   LDA RA
        SHL
        SHL
        ADI 0x8B
        STR RC
        INC RC
        DEC RB
        GLO RB
        BNZ RDIG
        BR UPLOAD

; ---------------------------------------------------------------------
;  UPLOAD the picture into the hidden page, 160 bytes (four rows) in
;  each of six frames' non-display time, then make it the home page.
;  EF1 (/PREDISPLAY) goes high at the end of the display: from there
;  the CPU has 69 lines (1552 cycles) before /PREDISPLAY falls and 70
;  before the display starts.  One frame's share, with the keypad poll,
;  takes under 1200 cycles.
; ---------------------------------------------------------------------
UPLOAD: GHI R5
        PHI RA
        LDI LOW(VARS+V_PAGE)
        PLO RA
        LDN RA
        BNZ UP0
        LDI HIGH(PAGE1)         ; page 0 on screen: draw into page 1
        PHI RD
        LDI LOW(PAGE1)
        PLO RD
        BR UPGO
UP0:    LDI HIGH(PMEM)          ; page 1 on screen: draw into page 0
        PHI RD
        LDI LOW(PMEM)
        PLO RD
UPGO:   LDI HIGH(IMG)
        PHI RF
        LDI LOW(IMG)
        PLO RF
        LDI 6
        PHI RC
UFRAME: BN1 UFRAME              ; wait for /PREDISPLAY (or the display)
UWAIT:  B1 UWAIT                ; and for the end of the display
        LDI 20
        PLO RB
UGRP:   LDA RF
        STR RD
        INC RD
        LDA RF
        STR RD
        INC RD
        LDA RF
        STR RD
        INC RD
        LDA RF
        STR RD
        INC RD
        LDA RF
        STR RD
        INC RD
        LDA RF
        STR RD
        INC RD
        LDA RF
        STR RD
        INC RD
        LDA RF
        STR RD
        INC RD
        DEC RB
        GLO RB
        BNZ UGRP
        SEP R4                  ; keypad, between frames (acted on in COMPUTE)
        GHI RC
        SMI 1
        PHI RC
        BNZ UFRAME
; still in the last frame's non-display time: flip pages
        LDN RA
        XRI 1
        STR RA
        BZ UHOME0
        LDI HIGH(960)           ; page 1 on screen
        PHI RE
        LDI LOW(960)
        PLO RE
        BR UHOME
UHOME0: PHI RE                  ; D = 0: page 0 on screen
        PLO RE
UHOME:  SEX RE
        OUT 7                   ; home address, from the next frame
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
        LDI HIGH(ALV+42)
        PHI R8
        LDI LOW(ALV+42)
        PLO R8
        LDI HIGH(ALV+84)
        PHI R9
        LDI LOW(ALV+84)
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
        LDI 24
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
        LDI 40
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
; age -> page byte (live cell = solid glyph, code = colour, PCB = green).
; Entry 0 is replaced by the background.  The rule all three units
; follow: 1 green, 2 yellow, 3-4 red, 5-8 violet, 9-15 aqua, 16+ white.
COLTAB: .db 0, 0x80, 0x81, 0x01, 0x01, 0x03, 0x03, 0x03, 0x03
        .db 0x82, 0x82, 0x82, 0x82, 0x82, 0x82, 0x82, 0x83
MONTAB: .db 0, 0x83, 0x83, 0x83, 0x83, 0x83, 0x83, 0x83, 0x83
        .db 0x83, 0x83, 0x83, 0x83, 0x83, 0x83, 0x83, 0x83
; dead cell = checker glyph (codes 4-7) in blue, black, green, red
BACKTAB: .db 0x06, 0x04, 0x84, 0x05

; glyphs, 6 x 8 dots, CDB5 leftmost: solid, checker, digits 0-9
        .page
GLYPHS: .db 0x3F,0x3F,0x3F,0x3F,0x3F,0x3F,0x3F,0x3F
        .db 0x2A,0x15,0x2A,0x15,0x2A,0x15,0x2A,0x15
        .db 0x00,0x1C,0x22,0x26,0x2A,0x32,0x22,0x1C
        .db 0x00,0x08,0x18,0x08,0x08,0x08,0x08,0x1C
        .db 0x00,0x1C,0x22,0x02,0x04,0x08,0x10,0x3E
        .db 0x00,0x3E,0x04,0x08,0x04,0x02,0x22,0x1C
        .db 0x00,0x04,0x0C,0x14,0x24,0x3E,0x04,0x04
        .db 0x00,0x3E,0x20,0x3C,0x02,0x02,0x22,0x1C
        .db 0x00,0x0C,0x10,0x20,0x3C,0x22,0x22,0x1C
        .db 0x00,0x3E,0x02,0x04,0x08,0x10,0x10,0x10
        .db 0x00,0x1C,0x22,0x22,0x1C,0x22,0x22,0x1C
        .db 0x00,0x1C,0x22,0x22,0x1E,0x02,0x04,0x18
