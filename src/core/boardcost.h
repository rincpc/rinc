/* boardcost.h: what each thing costs on the Fruit Jam, for board speed (rinc.c, plans/board-speed.md).
   Made by tools/boardspeed.py from the board's own measurements (2026-12-21): not edited by hand.
   An op's group (rinc_opGroup, by op: +256 in code the board's JIT compiles) costs rinc_groupNs; a call
   of each kind (rinc_COST_KINDS) costs rinc_kindNs: once, and for each pixel or byte. */
/* costs (ns): move=72.145 movn=266.439 int=81.579 mul=78.239 div=112.933 float=96.580 fdiv=134.461 math=411.517 load=287.701 store=0.000 index=139.452 vector=0.000 jump=81.898 loop=115.650 call=84.732 calli=621.470 ffi=262.296 list=37.305 bytes=139.130 strcmp=1216.654 log=0.000 other=0.000 n_alu=6.052 n_div=49.636 n_float=21.347 n_fdiv=82.564 n_math=406.680 n_mem=69.412 n_jump=13.100 n_loop=30.226 n_call=0.000 n_ffi=283.995 n_other=0.000 cls.call=0.000 cls.each=2.320 rect.call=0.000 rect.each=2.034 rectRows.call=809.902 rectRows.each=110.948 pset.call=61.723 pset.each=0.000 pget.call=0.000 pget.each=0.000 blit.call=2858.933 blit.each=39.373 blitPacked.call=0.000 blitPacked.each=268.421 blitScaled.call=3732.281 blitScaled.each=118.969 blitBlocks.call=186.426 blitBlocks.each=42.950 print.call=842.240 print.each=68.412 printFont.call=3568.104 printFont.each=193.391 textSize.call=1428.562 textSize.each=209.969 fileRead.call=283093.559 fileRead.each=429.102 fileWrite.call=15209851.104 fileWrite.each=2489.875 dir.call=0.000 dir.each=569542.040 imageLoad.call=0.000 imageLoad.each=2162.628 imageWrite.call=0.000 imageWrite.each=8721.745 shape.call=8773.779 shape.each=539.313 line.call=1283.013 line.each=98.745 gradRepeat.call=0.000 gradRepeat.each=39.890 gradLinear.call=0.000 gradLinear.each=125.790 gradRadial.call=0.000 gradRadial.each=240.798 gradNoise.call=0.000 gradNoise.each=196.863 gradPoint.call=0.000 gradPoint.each=1080.332 shade.call=0.000 shade.each=16.184 shadeBlit.call=0.000 shadeBlit.each=42.146 edges.call=16057.042 edges.each=0.000 tm.call=0.000 tm.each=1476.868 tmFast.call=0.000 tmFast.each=38.712 tmSlow.call=0.000 tmSlow.each=187.200 tmRead.call=0.000 tmRead.each=332.981 rows.call=0.000 rows.each=0.000 rowsFast.call=0.000 rowsFast.each=42.206 rowsSlow.call=0.000 rowsSlow.each=71.517 rowsWrap.call=0.000 rowsWrap.each=162.347 clsRows.call=0.000 clsRows.each=162.402 blitMapped.call=0.000 blitMapped.each=199.888 badge.call=31574.840 badge.each=0.000 rectNarrow.call=0.000 rectNarrow.each=14.224 */
#define rinc_BOARD_MEASURED "2026-12-21"
static const uint8_t rinc_opGroup[512] = {
  0, 2, 2, 3, 4, 4, 2, 2, 2, 2, 2, 2, 2, 2, 2, 5, 5, 5, 6, 5, 2, 2, 2, 2, 5, 5, 5, 5, 19, 19, 5, 5,
  8, 8, 8, 7, 7, 2, 2, 2, 5, 5, 10, 10, 0, 8, 9, 9, 9, 10, 10, 10, 18, 1, 1, 1, 18, 18, 11, 11, 11, 11, 11, 11,
  11, 11, 11, 10, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 17, 10, 17, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 13,
  13, 13, 14, 14, 15, 14, 16, 20, 20, 20, 20, 20, 20, 20, 21, 21, 21, 10, 18, 18, 19, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21,
  0, 2, 2, 3, 2, 2, 2, 2, 2, 2, 2, 2, 5, 5, 5, 5, 5, 8, 8, 8, 8, 9, 9, 9, 1, 0, 12, 12, 12, 12, 12, 12,
  12, 13, 13, 14, 14, 16, 21, 0, 0, 0, 0, 2, 2, 3, 2, 2, 2, 2, 2, 2, 2, 2, 5, 5, 5, 5, 5, 21, 21, 21, 21, 21,
  21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21,
  21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21,
  22, 22, 22, 22, 23, 23, 22, 22, 22, 22, 22, 22, 22, 22, 22, 24, 24, 24, 25, 24, 22, 22, 22, 22, 24, 24, 24, 24, 32, 32, 24, 24,
  22, 22, 22, 26, 26, 22, 22, 22, 24, 24, 27, 27, 22, 22, 22, 22, 22, 27, 27, 27, 32, 32, 32, 32, 32, 32, 22, 22, 22, 22, 22, 22,
  22, 22, 22, 27, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 27, 32, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 29,
  29, 29, 30, 30, 30, 30, 31, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 27, 32, 32, 32, 32, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21,
  22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 24, 24, 24, 24, 24, 22, 22, 22, 22, 22, 22, 22, 32, 22, 28, 28, 28, 28, 28, 28,
  28, 29, 29, 30, 30, 31, 32, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 24, 24, 24, 24, 24, 21, 21, 21, 21, 21,
  21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21,
  21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21,
};
static const float rinc_groupNs[33] = {
  72.145f, /* move */
  266.439f, /* movn */
  81.579f, /* int */
  78.239f, /* mul */
  112.933f, /* div */
  96.580f, /* float */
  134.461f, /* fdiv */
  411.517f, /* math */
  287.701f, /* load */
  0.000f, /* store */
  139.452f, /* index */
  0.000f, /* vector */
  81.898f, /* jump */
  115.650f, /* loop */
  84.732f, /* call */
  621.470f, /* calli */
  262.296f, /* ffi */
  37.305f, /* list */
  139.130f, /* bytes */
  1216.654f, /* strcmp */
  0.000f, /* log */
  0.000f, /* other */
  6.052f, /* n_alu */
  49.636f, /* n_div */
  21.347f, /* n_float */
  82.564f, /* n_fdiv */
  406.680f, /* n_math */
  69.412f, /* n_mem */
  13.100f, /* n_jump */
  30.226f, /* n_loop */
  0.000f, /* n_call */
  283.995f, /* n_ffi */
  0.000f, /* n_other */
};
static const float rinc_kindNs[rinc_Cost_count][2] = {
  [rinc_Cost_cls] = {0.000f, 2.3204f},
  [rinc_Cost_rect] = {0.000f, 2.0341f},
  [rinc_Cost_rectRows] = {809.902f, 110.9484f},
  [rinc_Cost_pset] = {61.723f, 0.0000f},
  [rinc_Cost_pget] = {0.000f, 0.0000f},
  [rinc_Cost_blit] = {2858.933f, 39.3729f},
  [rinc_Cost_blitPacked] = {0.000f, 268.4207f},
  [rinc_Cost_blitScaled] = {3732.281f, 118.9687f},
  [rinc_Cost_blitBlocks] = {186.426f, 42.9502f},
  [rinc_Cost_print] = {842.240f, 68.4121f},
  [rinc_Cost_printFont] = {3568.104f, 193.3915f},
  [rinc_Cost_textSize] = {1428.562f, 209.9695f},
  [rinc_Cost_fileRead] = {283093.559f, 429.1023f},
  [rinc_Cost_fileWrite] = {15209851.104f, 2489.8755f},
  [rinc_Cost_dir] = {0.000f, 569542.0402f},
  [rinc_Cost_imageLoad] = {0.000f, 2162.6282f},
  [rinc_Cost_imageWrite] = {0.000f, 8721.7452f},
  [rinc_Cost_shape] = {8773.779f, 539.3126f},
  [rinc_Cost_line] = {1283.013f, 98.7447f},
  [rinc_Cost_gradRepeat] = {0.000f, 39.8897f},
  [rinc_Cost_gradLinear] = {0.000f, 125.7901f},
  [rinc_Cost_gradRadial] = {0.000f, 240.7983f},
  [rinc_Cost_gradNoise] = {0.000f, 196.8628f},
  [rinc_Cost_gradPoint] = {0.000f, 1080.3317f},
  [rinc_Cost_shade] = {0.000f, 16.1836f},
  [rinc_Cost_shadeBlit] = {0.000f, 42.1459f},
  [rinc_Cost_edges] = {16057.042f, 0.0000f},
  [rinc_Cost_tm] = {0.000f, 1476.8684f},
  [rinc_Cost_tmFast] = {0.000f, 38.7119f},
  [rinc_Cost_tmSlow] = {0.000f, 187.1999f},
  [rinc_Cost_tmRead] = {0.000f, 332.9806f},
  [rinc_Cost_rows] = {0.000f, 0.0000f},
  [rinc_Cost_rowsFast] = {0.000f, 42.2061f},
  [rinc_Cost_rowsSlow] = {0.000f, 71.5168f},
  [rinc_Cost_rowsWrap] = {0.000f, 162.3470f},
  [rinc_Cost_clsRows] = {0.000f, 162.4018f},
  [rinc_Cost_blitMapped] = {0.000f, 199.8880f},
  [rinc_Cost_badge] = {31574.840f, 0.0000f},
  [rinc_Cost_rectNarrow] = {0.000f, 14.2240f},
};
