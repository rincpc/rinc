/* boardcost.h: what each thing costs on the Fruit Jam, for board speed (rinc.c, plans/board-speed.md).
   Made by tools/boardspeed.py from the board's own measurements (2026-12-20): not edited by hand.
   An op's group (rinc_opGroup, by op: +256 in code the board's JIT compiles) costs rinc_groupNs; a call
   of each kind (rinc_COST_KINDS) costs rinc_kindNs: once, and for each pixel or byte. */
/* costs (ns): move=79.272 movn=269.724 int=83.332 mul=82.714 div=116.461 float=98.115 fdiv=141.145 math=411.543 load=318.957 store=0.000 index=137.712 vector=0.000 jump=84.744 loop=105.113 call=77.543 calli=615.061 ffi=259.963 list=0.000 bytes=144.684 strcmp=1237.193 log=0.000 other=0.000 n_alu=5.880 n_div=48.208 n_float=21.231 n_fdiv=82.497 n_math=406.335 n_mem=73.518 n_jump=9.388 n_loop=30.840 n_call=0.000 n_ffi=283.810 n_other=0.000 cls.call=0.000 cls.each=2.320 rect.call=0.000 rect.each=2.704 rectRows.call=730.104 rectRows.each=179.400 pset.call=61.135 pset.each=0.000 pget.call=0.000 pget.each=0.000 blit.call=2959.381 blit.each=39.890 blitPacked.call=0.000 blitPacked.each=275.985 blitScaled.call=3971.414 blitScaled.each=119.203 blitBlocks.call=185.867 blitBlocks.each=42.665 print.call=3319.497 print.each=2897.226 printFont.call=0.000 printFont.each=3524.756 textSize.call=0.000 textSize.each=269.238 fileRead.call=264446.212 fileRead.each=432.204 fileWrite.call=15450602.571 fileWrite.each=2378.648 dir.call=0.000 dir.each=570785.419 imageLoad.call=0.000 imageLoad.each=2163.367 imageWrite.call=0.000 imageWrite.each=8685.274 shape.call=9595.491 shape.each=461.534 line.call=1339.728 line.each=106.230 gradRepeat.call=0.000 gradRepeat.each=41.638 gradLinear.call=0.000 gradLinear.each=126.909 gradRadial.call=0.000 gradRadial.each=242.155 gradNoise.call=0.000 gradNoise.each=199.487 gradPoint.call=0.000 gradPoint.each=1060.159 shade.call=0.000 shade.each=17.077 shadeBlit.call=0.000 shadeBlit.each=42.825 edges.call=15202.509 edges.each=0.000 tm.call=0.000 tm.each=1541.516 tmFast.call=0.000 tmFast.each=43.017 tmSlow.call=0.000 tmSlow.each=192.659 tmRead.call=0.000 tmRead.each=344.835 rows.call=0.000 rows.each=0.000 rowsFast.call=0.000 rowsFast.each=42.259 rowsSlow.call=0.000 rowsSlow.each=71.579 rowsWrap.call=0.000 rowsWrap.each=162.407 */
#define rinc_BOARD_MEASURED "2026-12-20"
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
  79.272f, /* move */
  269.724f, /* movn */
  83.332f, /* int */
  82.714f, /* mul */
  116.461f, /* div */
  98.115f, /* float */
  141.145f, /* fdiv */
  411.543f, /* math */
  318.957f, /* load */
  0.000f, /* store */
  137.712f, /* index */
  0.000f, /* vector */
  84.744f, /* jump */
  105.113f, /* loop */
  77.543f, /* call */
  615.061f, /* calli */
  259.963f, /* ffi */
  0.000f, /* list */
  144.684f, /* bytes */
  1237.193f, /* strcmp */
  0.000f, /* log */
  0.000f, /* other */
  5.880f, /* n_alu */
  48.208f, /* n_div */
  21.231f, /* n_float */
  82.497f, /* n_fdiv */
  406.335f, /* n_math */
  73.518f, /* n_mem */
  9.388f, /* n_jump */
  30.840f, /* n_loop */
  0.000f, /* n_call */
  283.810f, /* n_ffi */
  0.000f, /* n_other */
};
static const float rinc_kindNs[rinc_Cost_count][2] = {
  [rinc_Cost_cls] = {0.000f, 2.3198f},
  [rinc_Cost_rect] = {0.000f, 2.7038f},
  [rinc_Cost_rectRows] = {730.104f, 179.4005f},
  [rinc_Cost_pset] = {61.135f, 0.0000f},
  [rinc_Cost_pget] = {0.000f, 0.0000f},
  [rinc_Cost_blit] = {2959.381f, 39.8902f},
  [rinc_Cost_blitPacked] = {0.000f, 275.9849f},
  [rinc_Cost_blitScaled] = {3971.414f, 119.2031f},
  [rinc_Cost_blitBlocks] = {185.867f, 42.6650f},
  [rinc_Cost_print] = {3319.497f, 2897.2264f},
  [rinc_Cost_printFont] = {0.000f, 3524.7564f},
  [rinc_Cost_textSize] = {0.000f, 269.2381f},
  [rinc_Cost_fileRead] = {264446.212f, 432.2044f},
  [rinc_Cost_fileWrite] = {15450602.571f, 2378.6477f},
  [rinc_Cost_dir] = {0.000f, 570785.4190f},
  [rinc_Cost_imageLoad] = {0.000f, 2163.3666f},
  [rinc_Cost_imageWrite] = {0.000f, 8685.2742f},
  [rinc_Cost_shape] = {9595.491f, 461.5343f},
  [rinc_Cost_line] = {1339.728f, 106.2300f},
  [rinc_Cost_gradRepeat] = {0.000f, 41.6382f},
  [rinc_Cost_gradLinear] = {0.000f, 126.9088f},
  [rinc_Cost_gradRadial] = {0.000f, 242.1545f},
  [rinc_Cost_gradNoise] = {0.000f, 199.4866f},
  [rinc_Cost_gradPoint] = {0.000f, 1060.1587f},
  [rinc_Cost_shade] = {0.000f, 17.0773f},
  [rinc_Cost_shadeBlit] = {0.000f, 42.8245f},
  [rinc_Cost_edges] = {15202.509f, 0.0000f},
  [rinc_Cost_tm] = {0.000f, 1541.5161f},
  [rinc_Cost_tmFast] = {0.000f, 43.0168f},
  [rinc_Cost_tmSlow] = {0.000f, 192.6591f},
  [rinc_Cost_tmRead] = {0.000f, 344.8355f},
  [rinc_Cost_rows] = {0.000f, 0.0000f},
  [rinc_Cost_rowsFast] = {0.000f, 42.2591f},
  [rinc_Cost_rowsSlow] = {0.000f, 71.5791f},
  [rinc_Cost_rowsWrap] = {0.000f, 162.4070f},
};
