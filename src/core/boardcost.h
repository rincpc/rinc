/* boardcost.h: what each thing costs on the Fruit Jam, for board speed (rinc.c, plans/board-speed.md).
   Made by tools/boardspeed.py from the board's own measurements (2026-12-21): not edited by hand.
   An op's group (rinc_opGroup, by op: +256 in code the board's JIT compiles) costs rinc_groupNs; a call
   of each kind (rinc_COST_KINDS) costs rinc_kindNs: once, and for each pixel or byte. */
/* costs (ns): move=76.168 movn=269.734 int=79.657 mul=81.346 div=118.579 float=97.042 fdiv=135.506 math=410.256 load=286.893 store=0.000 index=139.982 vector=0.000 jump=79.908 loop=113.190 call=102.077 calli=562.688 ffi=266.764 list=27.047 bytes=146.025 strcmp=1241.948 log=0.000 other=0.000 n_alu=6.258 n_div=48.243 n_float=21.429 n_fdiv=82.823 n_math=407.287 n_mem=72.132 n_jump=13.084 n_loop=29.836 n_call=138.783 n_ffi=268.089 n_other=0.000 cls.call=0.000 cls.each=2.324 rect.call=0.000 rect.each=2.035 rectRows.call=776.786 rectRows.each=110.817 pset.call=21.401 pset.each=0.000 pget.call=0.000 pget.each=0.000 blit.call=2788.615 blit.each=39.399 blitPacked.call=0.000 blitPacked.each=268.029 blitScaled.call=3691.989 blitScaled.each=119.624 blitBlocks.call=187.041 blitBlocks.each=43.059 print.call=844.380 print.each=68.768 printFont.call=3566.937 printFont.each=193.654 textSize.call=1402.990 textSize.each=210.649 fileRead.call=269740.805 fileRead.each=430.451 fileWrite.call=15315580.871 fileWrite.each=2341.053 dir.call=0.000 dir.each=574861.428 imageLoad.call=0.000 imageLoad.each=2193.012 imageWrite.call=0.000 imageWrite.each=8762.824 shape.call=8796.738 shape.each=538.495 line.call=1284.759 line.each=98.432 gradRepeat.call=0.000 gradRepeat.each=43.903 gradLinear.call=0.000 gradLinear.each=128.741 gradRadial.call=0.000 gradRadial.each=242.326 gradNoise.call=0.000 gradNoise.each=200.493 gradPoint.call=0.000 gradPoint.each=1056.026 shade.call=0.000 shade.each=16.195 shadeBlit.call=0.000 shadeBlit.each=42.045 edges.call=16604.746 edges.each=0.000 tm.call=0.000 tm.each=1463.697 tmFast.call=0.000 tmFast.each=38.780 tmSlow.call=0.000 tmSlow.each=187.167 tmRead.call=0.000 tmRead.each=333.348 rows.call=0.000 rows.each=0.000 rowsFast.call=0.000 rowsFast.each=42.234 rowsSlow.call=0.000 rowsSlow.each=71.589 rowsWrap.call=0.000 rowsWrap.each=162.504 clsRows.call=0.000 clsRows.each=164.252 blitMapped.call=0.000 blitMapped.each=199.601 badge.call=31551.899 badge.each=0.000 rectNarrow.call=0.000 rectNarrow.each=14.284 */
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
  22, 22, 22, 26, 26, 22, 22, 22, 24, 24, 27, 27, 22, 22, 22, 22, 22, 27, 27, 27, 32, 22, 22, 22, 32, 32, 22, 22, 22, 22, 22, 22,
  22, 22, 22, 27, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 27, 32, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 29,
  29, 29, 30, 30, 30, 30, 31, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 27, 32, 32, 32, 32, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21,
  22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 24, 24, 24, 24, 24, 22, 22, 22, 22, 22, 22, 22, 22, 22, 28, 28, 28, 28, 28, 28,
  28, 29, 29, 30, 30, 31, 32, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 22, 24, 24, 24, 24, 24, 21, 21, 21, 21, 21,
  21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21,
  21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21,
};
static const float rinc_groupNs[33] = {
  76.168f, /* move */
  269.734f, /* movn */
  79.657f, /* int */
  81.346f, /* mul */
  118.579f, /* div */
  97.042f, /* float */
  135.506f, /* fdiv */
  410.256f, /* math */
  286.893f, /* load */
  0.000f, /* store */
  139.982f, /* index */
  0.000f, /* vector */
  79.908f, /* jump */
  113.190f, /* loop */
  102.077f, /* call */
  562.688f, /* calli */
  266.764f, /* ffi */
  27.047f, /* list */
  146.025f, /* bytes */
  1241.948f, /* strcmp */
  0.000f, /* log */
  0.000f, /* other */
  6.258f, /* n_alu */
  48.243f, /* n_div */
  21.429f, /* n_float */
  82.823f, /* n_fdiv */
  407.287f, /* n_math */
  72.132f, /* n_mem */
  13.084f, /* n_jump */
  29.836f, /* n_loop */
  138.783f, /* n_call */
  268.089f, /* n_ffi */
  0.000f, /* n_other */
};
static const float rinc_kindNs[rinc_Cost_count][2] = {
  [rinc_Cost_cls] = {0.000f, 2.3242f},
  [rinc_Cost_rect] = {0.000f, 2.0348f},
  [rinc_Cost_rectRows] = {776.786f, 110.8171f},
  [rinc_Cost_pset] = {21.401f, 0.0000f},
  [rinc_Cost_pget] = {0.000f, 0.0000f},
  [rinc_Cost_blit] = {2788.615f, 39.3992f},
  [rinc_Cost_blitPacked] = {0.000f, 268.0295f},
  [rinc_Cost_blitScaled] = {3691.989f, 119.6239f},
  [rinc_Cost_blitBlocks] = {187.041f, 43.0591f},
  [rinc_Cost_print] = {844.380f, 68.7682f},
  [rinc_Cost_printFont] = {3566.937f, 193.6537f},
  [rinc_Cost_textSize] = {1402.990f, 210.6493f},
  [rinc_Cost_fileRead] = {269740.805f, 430.4509f},
  [rinc_Cost_fileWrite] = {15315580.871f, 2341.0526f},
  [rinc_Cost_dir] = {0.000f, 574861.4283f},
  [rinc_Cost_imageLoad] = {0.000f, 2193.0117f},
  [rinc_Cost_imageWrite] = {0.000f, 8762.8237f},
  [rinc_Cost_shape] = {8796.738f, 538.4945f},
  [rinc_Cost_line] = {1284.759f, 98.4317f},
  [rinc_Cost_gradRepeat] = {0.000f, 43.9026f},
  [rinc_Cost_gradLinear] = {0.000f, 128.7412f},
  [rinc_Cost_gradRadial] = {0.000f, 242.3258f},
  [rinc_Cost_gradNoise] = {0.000f, 200.4928f},
  [rinc_Cost_gradPoint] = {0.000f, 1056.0264f},
  [rinc_Cost_shade] = {0.000f, 16.1950f},
  [rinc_Cost_shadeBlit] = {0.000f, 42.0447f},
  [rinc_Cost_edges] = {16604.746f, 0.0000f},
  [rinc_Cost_tm] = {0.000f, 1463.6970f},
  [rinc_Cost_tmFast] = {0.000f, 38.7798f},
  [rinc_Cost_tmSlow] = {0.000f, 187.1674f},
  [rinc_Cost_tmRead] = {0.000f, 333.3475f},
  [rinc_Cost_rows] = {0.000f, 0.0000f},
  [rinc_Cost_rowsFast] = {0.000f, 42.2343f},
  [rinc_Cost_rowsSlow] = {0.000f, 71.5893f},
  [rinc_Cost_rowsWrap] = {0.000f, 162.5041f},
  [rinc_Cost_clsRows] = {0.000f, 164.2524f},
  [rinc_Cost_blitMapped] = {0.000f, 199.6009f},
  [rinc_Cost_badge] = {31551.899f, 0.0000f},
  [rinc_Cost_rectNarrow] = {0.000f, 14.2842f},
};
