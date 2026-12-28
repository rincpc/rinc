"""Builds the Rinc board's schematic: Raspberry Pi's RP2350A Minimal design (rinc-board.kicad_sch, its
headers, micro-USB, NCP1117 and RESET taken off by prune.py, then its flash for the RP2354A: U3, C2, R1,
R9, R10, the QSPI pins but QSPI_SS no-connect) plus Rinc's sheets, written from the
netlists here. Run again after changing a netlist: it rewrites the sub-sheets and the root's links.
python board.py   (then kicad-cli sch erc rinc-board.kicad_sch)"""
import os, uuid as uuidlib
from kicadlib import Sym, parse, dump, find, one
from sheetgen import Sheet, Part, sheet_symbol, box_symbol

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = 'rinc-board'
NS = uuidlib.UUID('6f1c8a52-3d1e-4c47-9b0e-52696e630000')  # (stable sheet ids: uuid5 of the sheet's name)

R0402 = 'Resistor_SMD:R_0402_1005Metric'; C0402 = 'Capacitor_SMD:C_0402_1005Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'; C1206 = 'Capacitor_SMD:C_1206_3216Metric'
C1210 = 'Capacitor_SMD:C_1210_3225Metric'
USBLC6 = 'Power_Protection:USBLC6-2SC6'

class Numbers:
  """references for the passives, after the reference design's (R1-R10, C1-C19)"""
  def __init__(self): self.n = {'R': 10, 'C': 19}
  def __call__(self, kind):
    self.n[kind] += 1; return '%s%d' % (kind, self.n[kind])
num = Numbers()

def R(value, a, b, desc='', fp=R0402):
  return Part(num('R'), 'Device:R', value, fp, {'1': a, '2': b}, desc=desc)

def C(value, a, b='GND', desc='', fp=C0402):
  return Part(num('C'), 'Device:C', value, fp, {'1': a, '2': b}, desc=desc)

def esd(ref, dp, dm, vbus):
  return Part(ref, USBLC6, 'USBLC6-2SC6', '', {'1': dp, '6': dp, '3': dm, '4': dm, '5': vbus, '2': 'GND'},
    desc='ESD: next to the connector, the pair running through it')

def ldo_symbol():
  """Diodes AP7361C-33Y5 (SOT89-5): 1 A, EN, 100 ohm output discharge (DS37274 rev 5-2, pin table)"""
  P = [('4', 'IN', 'power_in', 'L'), ('1', 'EN', 'input', 'L'), ('5', 'OUT', 'power_out', 'R'),
    ('2', 'GND', 'power_in', 'R'), ('3', 'NC', 'no_connect', 'R')]
  return box_symbol('AP7361C-33Y5', P, '3.3 V 1 A LDO with enable, SOT89-5 (Diodes DS37274)', 'Package_TO_SOT_SMD:SOT-89-5')

def ovp_symbol():
  """Awinic AW32901FCR (FCQFN-12, 1.3 x 1.8 mm): an over-voltage switch, 29 V in, 27 mohm (datasheet V1.0, Apr. 2018,
  pin definition). One OUT pin a power output, the other two passive, so ERC sees one driver"""
  P = [('C2', 'IN', 'power_in', 'L'), ('C3', 'IN', 'power_in', 'L'), ('B3', 'IN', 'power_in', 'L'),
    ('C1', 'OVLO', 'input', 'L'), ('A1', '~{EN}', 'input', 'L'),
    ('A2', 'OUT', 'power_out', 'R'), ('A3', 'OUT', 'passive', 'R'), ('B2', 'OUT', 'passive', 'R'),
    ('B1', '~{ACOK}', 'open_collector', 'R'), ('A4', 'GND', 'power_in', 'R'), ('B4', 'GND', 'power_in', 'R'),
    ('C4', 'GND', 'power_in', 'R')]
  return box_symbol('AW32901', P, 'Over-voltage protection switch, 29 V in, 27 mohm, 5 A, FCQFN-12 1.3x1.8 (Awinic AW32901)',
    'rinc:Awinic_FCQFN-12_1.3x1.8mm_P0.4mm')

def power():
  usb_c = {p: 'VBUS_IN' for p in ('A4', 'A9', 'B4', 'B9')}
  usb_c.update({p: 'GND' for p in ('A1', 'A12', 'B1', 'B12', 'SH')})
  usb_c.update({'A5': 'CC1', 'B5': 'CC2', 'A6': 'USB_D+', 'B6': 'USB_D+', 'A7': 'USB_D-', 'B7': 'USB_D-', 'A8': 'NC', 'B8': 'NC'})
  return 'Power: USB-C in, 3.3 V, the power button', [
    Part('J1', 'Connector:USB_C_Receptacle_USB2.0_16P', 'USB-C (GCT USB4105)',
      'Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal', usb_c,
      desc='5 V in, and the RP2350\'s own USB (serial console, flashing)'),
    R('5.1k', 'CC1', 'GND', 'USB-C: a sink, 5 V asked'), R('5.1k', 'CC2', 'GND', 'USB-C: a sink, 5 V asked'),
    esd('U11', 'USB_D+', 'USB_D-', 'VBUS'),
    Part('U2', 'rinc:AP7361C-33Y5', 'AP7361C-33Y5-13', 'Package_TO_SOT_SMD:SOT-89-5',
      {'4': 'VBUS', '2': 'GND', '1': 'PWR_EN', '3': 'NC', '5': '+3V3'}, sym=ldo_symbol(),
      desc='3.3 V, 1 A, SOT89-5 (its tab, GND, on a copper pour with vias for heat); off while EN is low (the power latch), '
        'its output then pulled down by 100 ohm. C1 (the root) its input, C49 its output'),
    Part('D1', 'Diode:BAT54C', 'BAT54C', '', {'1': 'KEY_A', '2': 'HOLD_A', '3': 'PWR_EN'},
      desc='the power latch: the button turns EN on, and the 3.3 V then holds it on (through any reset)'),
    R('1k', 'PWR_KEY', 'KEY_A', 'the power latch: the button\'s way to EN (Q1 outweighs it)'),
    R('10k', '+3V3', 'HOLD_A', 'the power latch: 3.3 V holds EN on (Q1 outweighs it)'),
    R('100k', 'PWR_EN', 'GND', 'the power latch: EN low unless held'),
    C('100n', 'PWR_EN', 'GND', 'the power latch: noise on EN'),
    Part('Q1', 'Transistor_FET:2N7002', '2N7002', '', {'1': 'PWR_OFF', '2': 'GND', '3': 'PWR_EN'},
      desc='off: GPIO 9 high pulls EN low (the firmware waits for the button to be let go)'),
    R('100k', 'PWR_OFF', 'GND', 'off only when the firmware says: a reset leaves it on'),
    Part('SW2', 'Switch:SW_Push', 'POWER', SIDE_PUSH, {'1': 'VBUS', '2': 'PWR_KEY'},
      desc='power: a tap turns it on; a long press asks the firmware to turn it off'),
    R('10k', 'PWR_KEY', 'PWR_BTN', 'the button to GPIO 10: 5 V divided to 3 V'),
    R('15k', 'PWR_BTN', 'GND', 'the button to GPIO 10: 5 V divided to 3 V'),
    Part('JP1', 'Jumper:SolderJumper_2_Open', 'ALWAYS ON', 'Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm',
      {'1': 'VBUS', '2': 'PWR_EN'}, desc='bridged: on whenever 5 V is in'),
    Part('D2', 'Device:LED', 'green', 'LED_SMD:LED_0603_1608Metric', {'1': 'GND', '2': 'LED_A'}, desc='power'),
    R('2.2k', '+3V3', 'LED_A', 'the power LED (dim)'),
    Part('#FLG101', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'VBUS_F'}, desc='VBUS_F comes from the USB-C through F2 (passive parts); Q2 drives VBUS'),
    Part('#FLG103', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'VBUS'}, desc='VBUS comes through Q2, the over-voltage switch (a FET: passive pins)'),
    Part('#FLG102', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'GND'}, desc='GND comes from the USB-C (a passive pin)'),
    Part('J2', 'Connector_Generic:Conn_01x10', 'TEST', 'Connector_PinHeader_2.54mm:PinHeader_1x10_P2.54mm_Vertical',
      {'1': '+3V3', '2': 'GPIO0', '3': 'GPIO3', '4': 'GPIO23', '5': 'GPIO25', '6': 'GPIO28_ADC2', '7': 'GPIO29_ADC3',
       '8': 'RUN', '9': 'VBUS', '10': 'GND'}, dnp=True, desc='the free GPIO, RUN and power: not fitted'),
    Part('MH5', 'Mechanical:MountingHole', 'M2.5', 'RPI_COMPILED:none_mh_npth_fd2p75mm_sm3p15mm_ko6mm', {},
      desc='the fifth hole (the reference has four, MH1-4): in front of the jack'),
    Part('MH6', 'Mechanical:MountingHole', 'M2.5', 'RPI_COMPILED:none_mh_npth_fd2p75mm_sm3p15mm_ko6mm', {},
      desc='the sixth: the back edge, between ports 3 and 4, where plugging flexes the board'),
    # added after the review (2026-12-26), at the end with their own references, so the parts above keep theirs
    Part('F2', 'Device:Fuse', '4A', 'Fuse:Fuse_1206_3216Metric', {'1': 'VBUS_IN', '2': 'VBUS_F'},
      desc='Littelfuse 0466004.NRHF: 4 A very fast, 32 V, 1206, ~14 mohm. Opens on a short, or if Q2 fails shorted and D3 clamps a supply that stays too high'),
    Part('D3', 'Device:D_TVS', 'SMF5.0A', 'Diode_SMD:D_SOD-123F', {'1': 'VBUS', '2': 'GND'},
      desc='TVS on VBUS (after Q2), at Q2\'s drain: 5.0 V working, 6.4 V breakdown at least; spikes faster than the switch\'s '
        '~2 us turn-off, and the backup if Q2 fails shorted (a supply above ~6.5 V then goes to GND, and F2 opens)'),
    Part('C48', 'Device:C', '4.7u', C0603, {'1': 'PWR_OFF', '2': 'GND'},
      desc='holds Q1 on for tens of ms after GPIO 9 stops driving (the 3.3 V falling), so EN stays low until the 3.3 V is gone. '
        '10 V X5R (GRM188R61A475KE15D)'),
    Part('C49', 'Device:C', '10u', C0603, {'1': '+3V3', '2': 'GND'},
      desc='U2\'s output, at its OUT pin (2.2 uF at least, DS37274). 10 V X5R (GRM188R61A106KE69D)'),
    # the over-voltage switch (2026-12-27; it replaced the AW32901, U14 in the 2026-12-26 design, ovp_symbol()): F2, then
    # the P-FET Q2 (its body diode reversed, so off means off), then VBUS. Built for 20 V in, surviving 28 V (the board asks
    # for no PD voltage: only a faulty source sends more). U14 (a shunt reference) watches VBUS_F; over ~5.6 V its cathode
    # pulls Q3's base, Q3 lifts Q2's gate to its source: off within ~2 us. Back on ~5-10 ms after the input falls again.
    # Worst case (0.1 % divider, ATL431LIBQ): trip 5.49-5.73 V, release 5.37-5.60 V, hysteresis >= 107 mV (tmp review)
    Part('Q2', 'Transistor_FET:FDS9435A', 'AO4485', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
      {'1': 'VBUS_F', '2': 'VBUS_F', '3': 'VBUS_F', '4': 'OVP_G', '5': 'VBUS', '6': 'VBUS', '7': 'VBUS', '8': 'VBUS'},
      desc='the switch: P-FET, S (1-3) on VBUS_F, D (5-8) on VBUS. AOS AO4485: 40 V, Vgs +-20 V, 20 mohm max at -4.5 V, '
        'UIS tested (LCSC C51499). Alternate onsemi FDS6679AZ (30 V, 14.8 mohm; LCSC C116730): same SO-8 pinout. Its gate '
        'sits ~0.6 V above GND when on (R34, R35), so -4.1 V at 4.75 V in'),
    Part('Q3', 'Transistor_BJT:MMBT3906', 'MMBT3906LT1G', '', {'1': 'OVP_B', '2': 'VBUS_F', '3': 'OVP_G'},
      desc='turns Q2 off: on, it ties Q2\'s gate to its source. onsemi MMBT3906LT1G (LCSC C53444)'),
    Part('D4', 'Device:D_Zener', 'MM3Z12VT1G', 'Diode_SMD:D_SOD-323', {'1': 'VBUS_F', '2': 'OVP_G'},
      desc='12 V zener, Q2\'s gate to source: Vgs held under its 20 V max at 28 V in (and in a hot-plug\'s ring). '
        'onsemi MM3Z12VT1G, SOD-323 (LCSC C236177)'),
    Part('U14', 'Reference_Voltage:TL431DBZ', 'ATL431LIBQDBZR', '', {'1': 'OVP_K', '2': 'OVP_REF', '3': 'GND'},
      desc='the trip point\'s reference: TI ATL431LI, B grade (0.5 %), Q temperature grade, SOT-23 (1 K, 2 REF, 3 A, as the '
        'TL431\'s). Low Ika (~65 uA below the trip). ATL431LIBQDBZR at JLCPCB (LCSC C701720); ATL431LIBQDBZRQ1 (same die) in the US'),
    Part('R32', 'Device:R', '33k 0.1%', R0402, {'1': 'VBUS_F', '2': 'OVP_REF'},
      desc='the trip divider, top: VBUS_F x 27k / 60k = 2.5 V at ~5.6 V (with R34). 0.1 %, 25 ppm thin film (Yageo RT0402BRD0733KL)'),
    Part('R33', 'Device:R', '27k 0.1%', R0402, {'1': 'OVP_REF', '2': 'GND'},
      desc='the trip divider, bottom: 0.1 %, 25 ppm thin film (Yageo RT0402BRD0727KL)'),
    Part('R34', 'Device:R', '1.2M', R0402, {'1': 'OVP_G', '2': 'OVP_REF'},
      desc='hysteresis: Q2\'s gate (at VBUS_F when off) lifts REF a little, so the release is ~120 mV under the trip'),
    Part('R35', 'Device:R', '470k', R0402, {'1': 'OVP_G', '2': 'GND'},
      desc='pulls Q2\'s gate down: on, ~10 ms after plug-in (with C51), ramping VBUS in ~2.5 ms'),
    Part('R36', 'Device:R', '3.3k', R0402, {'1': 'OVP_B', '2': 'VBUS_F'},
      desc='Q3\'s base to its emitter: U14\'s ~65 uA below the trip makes 0.2 V here, so Q3 stays off (47k latched Q2 off at 5 V)'),
    Part('R37', 'Device:R', '4.7k 0.25W', 'Resistor_SMD:R_0603_1608Metric', {'1': 'OVP_B', '2': 'OVP_K'},
      desc='Q3\'s base current from U14: 0.6 mA at the trip; 5.4 mA, 136 mW at 28 V in. ROHM ESR03EZPJ472 (0.25 W, 0603)'),
    Part('C51', 'Device:C', '33n', C0402, {'1': 'OVP_G', '2': 'VBUS_F'},
      desc='Q2\'s gate to source: holds the gate to the source as a hot-plug steps VBUS_F (the FET stays off), and with R35 the '
        'turn-on delay. 50 V X7R (Murata GRM155R71H333KE14D)'),
    Part('C52', 'Device:C', '1n', C0402, {'1': 'OVP_G', '2': 'VBUS'},
      desc='Q2\'s gate to drain, beside its own Crss: slows the plug-in ramp. 50 V C0G (Murata GRM1555C1H102JA01D)'),
    Part('R38', 'Device:R', '1', 'Resistor_SMD:R_0603_1608Metric', {'1': 'VBUS_F', '2': 'OVP_SN'},
      desc='the hot-plug damper (with C53): a cable\'s ~0.6 uH rings into C50 alone to ~2x the step (45 V from 28 V); damped, '
        '36 V. 1 ohm 0603 (Yageo RC0603FR-071RL)'),
    Part('C53', 'Device:C', '1u', 'Capacitor_SMD:C_0805_2012Metric', {'1': 'OVP_SN', '2': 'GND'},
      desc='the hot-plug damper (with R38). 50 V X7R 0805 (Samsung CL21B105KBFNNNE, a JLCPCB basic part; KEMET C0805C105K5RACTU)'),
    Part('C50', 'Device:C', '100n', C0603, {'1': 'VBUS_F', '2': 'GND'},
      desc='VBUS_F\'s cap, at F2. 50 V X7R (Yageo CC0603KRX7R9BB104, a JLCPCB basic part): the input may see up to 28 V'),
  ]

def hdmi():
  conn = {'1': 'TMDS_D2+', '3': 'TMDS_D2-', '4': 'TMDS_D1+', '6': 'TMDS_D1-', '7': 'TMDS_D0+', '9': 'TMDS_D0-',
    '10': 'TMDS_CK+', '12': 'TMDS_CK-', '2': 'GND', '5': 'GND', '8': 'GND', '11': 'GND', '17': 'GND', 'SH': 'GND',
    '18': 'HDMI_5V', '13': 'NC', '14': 'NC', '15': 'NC', '16': 'NC', '19': 'NC'}
  def pack(ref, pairs):
    nets = {}
    for i, (a, b) in enumerate(pairs):
      nets[str(i + 1)] = a; nets[str(8 - i)] = b
    return Part(ref, 'Device:R_Pack04', '220', 'Resistor_SMD:R_Array_Convex_4x0402', nets,
      desc='220 ohm in series on each HSTX pin (a common value; the Fruit Jam uses it too); next to the RP2350')
  return 'HDMI (DVI signalling, HDMI audio) from the HSTX pins: the Fruit Jam\'s GPIO 12-19, so the firmware runs on both', [
    Part('J3', 'Connector:HDMI_A', 'HDMI', 'Connector_Video:HDMI_A_Amphenol_10029449-x01xLF_Horizontal', conn,
      desc='pairs of 100 ohm; DDC, CEC and hot-plug unused (the firmware reads no EDID)'),
    Part('F1', 'Device:Polyfuse_Small', '0603L010YR', 'Fuse:Fuse_0603_1608Metric', {'1': 'VBUS', '2': 'HDMI_5V'},
      desc='HDMI\'s +5 V limited: 100 mA held (55 mA asked), so a shorted cable can\'t pull down the board\'s 5 V'),
    Part('#FLG103', 'power:PWR_FLAG', 'PWR_FLAG', '', {'1': 'HDMI_5V'}, desc='HDMI_5V comes through F1 (a passive part)'),
    # in the order of the chip's pins and HDMI's (the chip turned to face it), so the tracks don't cross
    pack('RN1', [('HSTX_D0+', 'TMDS_D0+'), ('HSTX_D0-', 'TMDS_D0-'), ('HSTX_CK+', 'TMDS_CK+'), ('HSTX_CK-', 'TMDS_CK-')]),
    pack('RN2', [('HSTX_D2+', 'TMDS_D2+'), ('HSTX_D2-', 'TMDS_D2-'), ('HSTX_D1+', 'TMDS_D1+'), ('HSTX_D1-', 'TMDS_D1-')]),
  ]

def usb():
  hub = {'30': 'USBH_D-', '31': 'USBH_D+', '1': 'P1_D-', '2': 'P1_D+', '3': 'P2_D-', '4': 'P2_D+',
    '6': 'P3_D-', '7': 'P3_D+', '8': 'P4_D-', '9': 'P4_D+', '12': 'NC', '16': 'NC', '18': 'NC', '20': 'NC',
    '13': 'OC_A', '17': 'OC_A', '19': 'OC_B', '21': 'OC_B', '14': 'HUB_CRFILT', '34': 'HUB_PLLFILT', '35': 'HUB_RBIAS',
    '26': 'HUB_RST', '27': '+3V3', '11': 'GND', '24': 'HUB_CFG0', '25': 'HUB_CFG1', '22': 'HUB_NR1', '28': 'HUB_NR0',
    '33': 'HUB_XI', '32': 'HUB_XO', '15': '+3V3', '23': '+3V3', '5': '+3V3', '10': '+3V3', '29': '+3V3', '36': '+3V3', '37': 'GND'}
  def switch(ref, out, oc):
    return Part(ref, 'Power_Management:TPS2069CDBV', 'TPS2069C', '', {'5': 'VBUS', '2': 'GND', '4': 'USB_PWR_EN', '1': out, '3': oc},
      desc='1.5 A current limit for two ports; on with GPIO 11')
  def port(ref, vbus, a):
    return Part(ref, 'Connector:USB_A', 'Amphenol UE27AC54100', 'rinc:USB_A_Amphenol_UE27AC54100_Horizontal',
      {'1': vbus, '2': a + '_D-', '3': a + '_D+', '4': 'GND', 'SH': 'GND'}, desc='a USB-A port, flat (about 7 mm tall)')
  return 'USB host: PIO-USB (GPIO 1, 2) to a 4-port hub, four flat USB-A ports', [
    Part('U4', 'Interface_USB:USB2514B_Bi', 'USB2514B', '', hub, desc='4-port USB 2.0 hub; straps 00: self-powered, ports switched and sensed one by one (DS00001692C table 5-1)'),
    Part('Y2', 'Device:Crystal_GND24', '24MHz', 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',
      {'1': 'HUB_XI', '3': 'HUB_XO', '2': 'GND', '4': 'GND'}, desc='the hub\'s clock: 24 MHz fundamental, 18 pF load (ABM8\'s standard; the hub has the 1M across it inside)'),
    C('27p', 'HUB_XI', desc='the hub crystal\'s load: 27 pF each, in series 13.5, with ~4 of the board\'s, the crystal\'s 18'),
    C('27p', 'HUB_XO', desc='the hub crystal\'s load: 27 pF each, in series 13.5, with ~4 of the board\'s, the crystal\'s 18'),
    C('100n', 'HUB_CRFILT', desc='the hub\'s core regulator (0.1 uF at most, DS00001692C)'),
    C('100n', 'HUB_PLLFILT', desc='the hub\'s PLL regulator (0.1 uF at most)'),
    R('12k 1%', 'HUB_RBIAS', 'GND', 'the hub\'s bias'),
    R('10k', '+3V3', 'HUB_RST', 'the hub\'s reset: released as 3.3 V comes up'),
    C('1u', 'HUB_RST', desc='the hub\'s reset: 10 ms with the 10k, so RESET_N stays under 0.8 V until the 3.3 V is up even when '
      'it ramps slowly (JP1, or the button held while plugging in: ~1.2 ms, over the hub\'s 400 us; DS00001692C note 6-2). '
      '25 V X5R 0402 (Samsung CL05A105KA5NQNC)'),
    R('10k', 'HUB_CFG0', 'GND', 'strap: CFG_SEL0 (internal defaults)'), R('10k', 'HUB_CFG1', 'GND', 'strap: CFG_SEL1 (internal defaults)'),
    R('100k', 'HUB_NR0', 'GND', 'strap: NON_REM0 (all ports removable; 47-100k)'), R('100k', 'HUB_NR1', 'GND', 'strap: NON_REM1 (all ports removable; 47-100k)'),
    C('100n', '+3V3', desc='VDD33 (pin 15)'), C('100n', '+3V3', desc='VDD33 (pin 23)'),
    C('100n', '+3V3', desc='VDDA33 (pin 5)'), C('100n', '+3V3', desc='VDDA33 (pin 10)'),
    C('100n', '+3V3', desc='VDDA33 (pin 29)'), C('100n', '+3V3', desc='VDDA33 (pin 36)'),
    C('4.7u', '+3V3', desc='the hub\'s bulk', fp=C0603),
    switch('U5', 'VBUS_A', 'OC_A'), switch('U6', 'VBUS_B', 'OC_B'),
    R('100k', 'USB_PWR_EN', 'GND', 'the ports off while the chip starts'),
    R('10k', '+3V3', 'OC_A', 'over-current, to the hub'), R('10k', '+3V3', 'OC_B', 'over-current, to the hub'),
    C('1u', 'VBUS', desc='U6\'s input (placed at U6). 10 V X5R 0402 (GRM155R61A105KE15D)'),
    C('1u', 'VBUS', desc='U5\'s input. 10 V X5R 0402 (GRM155R61A105KE15D)'),
    C('100u 10V', 'VBUS_A', desc='ports 1 and 2: 10 V X5R 1210 (Samsung CL32A107MPVNNNE, or Murata GRM32ER61A107ME20L): about 40-50 uF left at 5 V', fp=C1210),
    C('100u 10V', 'VBUS_B', desc='ports 3 and 4: 10 V X5R 1210 (Samsung CL32A107MPVNNNE, or Murata GRM32ER61A107ME20L): about 40-50 uF left at 5 V', fp=C1210),
    port('J5', 'VBUS_A', 'P1'), port('J6', 'VBUS_A', 'P2'), port('J9', 'VBUS_B', 'P3'), port('J10', 'VBUS_B', 'P4'),
    esd('U7', 'P1_D+', 'P1_D-', 'VBUS_A'), esd('U8', 'P2_D+', 'P2_D-', 'VBUS_A'),
    esd('U9', 'P3_D+', 'P3_D-', 'VBUS_B'), esd('U10', 'P4_D+', 'P4_D-', 'VBUS_B'),
  ]

def sd():
  return 'microSD over SPI0 (GPIO 4-8)', [
    Part('J7', 'Connector:Micro_SD_Card_Det_Hirose_DM3AT', 'microSD', 'Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5',
      {'1': 'SD_DAT2', '2': 'SD_CS', '3': 'SD_MOSI', '4': '+3V3', '5': 'SD_SCK', '6': 'GND', '7': 'SD_MISO', '8': 'SD_DAT1',
       '9': 'GND', '10': 'SD_DET', 'SH': 'GND'}, desc='push-push, card detect to GPIO 8 (pulled up by the firmware)'),
    Part('RN3', 'Device:R_Pack04', '10k', 'Resistor_SMD:R_Array_Convex_4x0402',
      {'1': '+3V3', '8': 'SD_CS', '2': '+3V3', '7': 'SD_MISO', '3': '+3V3', '6': 'SD_DAT1', '4': '+3V3', '5': 'SD_DAT2'},
      desc='pull-ups: CS, DAT0 (MISO), and DAT1, DAT2 (unused in SPI)'),
    C('100n', '+3V3', desc='the card\'s supply'), C('10u', '+3V3', desc='the card\'s supply', fp=C0603),
  ]

def dac_symbol():
  P = [('2', 'IOVDD', 'power_in', 'L'), ('3', 'DVDD', 'power_in', 'L'), ('17', 'AVDD', 'power_in', 'L'), ('28', 'HPVDD', 'power_in', 'L'),
    ('21', 'SPKVDD', 'power_in', 'L'), ('24', 'SPKVDD', 'passive', 'L'), ('31', '~{RESET}', 'input', 'L'),
    ('9', 'SDA', 'bidirectional', 'L'), ('10', 'SCL', 'input', 'L'), ('7', 'BCLK', 'bidirectional', 'L'),
    ('6', 'WCLK', 'bidirectional', 'L'), ('5', 'DIN', 'input', 'L'), ('8', 'MCLK', 'input', 'L'),
    ('32', 'GPIO1', 'bidirectional', 'L'), ('4', 'NC', 'no_connect', 'L'), ('15', 'NC', 'no_connect', 'L'),
    ('27', 'HPL', 'output', 'R'), ('30', 'HPR', 'output', 'R'), ('22', 'SPKP', 'output', 'R'), ('26', 'SPKP', 'passive', 'R'),
    ('19', 'SPKM', 'output', 'R'), ('23', 'SPKM', 'passive', 'R'), ('11', 'VOL/MICDET', 'input', 'R'),
    ('12', 'MICBIAS', 'output', 'R'), ('13', 'AIN1', 'input', 'R'), ('14', 'AIN2', 'input', 'R'),
    ('1', 'IOVSS', 'power_in', 'R'), ('16', 'AVSS', 'power_in', 'R'), ('18', 'DVSS', 'power_in', 'R'),
    ('29', 'HPVSS', 'power_in', 'R'), ('20', 'SPKVSS', 'power_in', 'R'), ('25', 'SPKVSS', 'passive', 'R'), ('33', 'EP', 'power_in', 'R')]
  return box_symbol('TLV320DAC3100', P, 'Stereo audio DAC, headphone and speaker drivers (TI SLAS671C pin functions)',
    'Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm')

def sound():
  nets = {'2': '+3V3', '3': '+1V8', '17': '+3V3', '28': '+3V3', '21': '+3V3', '24': '+3V3', '31': 'DAC_RST',
    '9': 'DAC_SDA', '10': 'DAC_SCL', '7': 'I2S_BCLK', '6': 'I2S_WS', '5': 'I2S_DIN', '8': 'GND', '32': 'NC', '4': 'NC', '15': 'NC',
    '27': 'HP_L', '30': 'HP_R', '22': 'NC', '26': 'NC', '19': 'NC', '23': 'NC', '11': 'NC', '12': 'NC', '13': 'NC', '14': 'NC',
    '1': 'GND', '16': 'GND', '18': 'GND', '29': 'GND', '20': 'GND', '25': 'GND', '33': 'GND'}
  return 'Sound: TLV320DAC3100 (I2S, I2C setup), headphones: the same DAC and pins as the Fruit Jam, so its driver works as it is (no speaker: the firmware leaves it off)', [
    Part('U12', 'rinc:TLV320DAC3100', 'TLV320DAC3100', 'Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm', nets,
      desc='clocked from BCLK by its PLL (MCLK unused); the thermal pad to ground', sym=dac_symbol()),
    Part('U13', 'Regulator_Linear:AP2112K-1.8', 'AP2112K-1.8', '', {'1': '+3V3', '2': 'GND', '3': '+3V3', '4': 'NC', '5': '+1V8'},
      desc='the DAC\'s 1.8 V core'),
    C('1u', '+1V8', desc='U13\'s output'), C('100n', '+1V8', desc='DVDD (pin 3)'),
    C('100n', '+3V3', desc='IOVDD (pin 2)'), C('100n', '+3V3', desc='AVDD (pin 17)'), C('100n', '+3V3', desc='HPVDD (pin 28)'),
    C('100n', '+3V3', desc='SPKVDD (pins 21, 24)'), C('10u', '+3V3', desc='the DAC\'s bulk', fp=C0603),
    R('4.7k', '+3V3', 'DAC_SDA', 'I2C pull-up'), R('4.7k', '+3V3', 'DAC_SCL', 'I2C pull-up'),
    R('10k', 'DAC_RST', 'GND', 'the DAC held in reset until the firmware starts it'),
    C('100u', 'HP_L', 'JACK_T', 'headphones: DC blocking, left', C1206), C('100u', 'HP_R', 'JACK_R', 'headphones: DC blocking, right', C1206),
    Part('J8', 'Connector_Audio:AudioJack3', 'headphones', 'Connector_Audio:Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal',
      {'T': 'JACK_T', 'R': 'JACK_R', 'S': 'GND'}, desc='3.5 mm stereo'),
  ]

SHEETS = [('power', power), ('hdmi', hdmi), ('usb', usb), ('sd', sd), ('sound', sound)]

# the root's labels at the RP2350, as global labels named for what they carry (the rest stay local)
ROOT_LABELS = {'GPIO1': 'USBH_D+', 'GPIO2': 'USBH_D-', 'GPIO4': 'SD_MISO', 'GPIO5': 'SD_CS', 'GPIO6': 'SD_SCK',
  'GPIO7': 'SD_MOSI', 'GPIO8': 'SD_DET', 'GPIO9': 'PWR_OFF', 'GPIO10': 'PWR_BTN', 'GPIO11': 'USB_PWR_EN',
  'GPIO12': 'HSTX_CK-', 'GPIO13': 'HSTX_CK+', 'GPIO14': 'HSTX_D0-', 'GPIO15': 'HSTX_D0+', 'GPIO16': 'HSTX_D1-',
  'GPIO17': 'HSTX_D1+', 'GPIO18': 'HSTX_D2-', 'GPIO19': 'HSTX_D2+', 'GPIO20': 'DAC_SDA', 'GPIO21': 'DAC_SCL',
  'GPIO22': 'DAC_RST', 'GPIO24': 'I2S_DIN', 'GPIO26_ADC0': 'I2S_BCLK', 'GPIO27_ADC1': 'I2S_WS',
  'USB_D+': 'USB_D+', 'USB_D-': 'USB_D-', 'GPIO0': 'GPIO0', 'GPIO3': 'GPIO3', 'GPIO23': 'GPIO23', 'GPIO25': 'GPIO25',
  'GPIO28_ADC2': 'GPIO28_ADC2', 'GPIO29_ADC3': 'GPIO29_ADC3', 'RUN': 'RUN'}
STALE_TEXT = ('IOs', 'RUN Button')  # the reference design's notes for parts taken off

def to_global(label, name):
  at = one(label, 'at'); angle = int(float(at[3]))
  just = Sym('left') if angle in (0, 90) else Sym('right')
  return [Sym('global_label'), name, [Sym('shape'), Sym('bidirectional')], at, [Sym('fields_autoplaced'), Sym('yes')],
    [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]], [Sym('justify'), just]], one(label, 'uuid'),
    [Sym('property'), 'Intersheetrefs', '${INTERSHEET_REFS}', [Sym('at'), at[1], at[2], 0],
      [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]], [Sym('justify'), just], [Sym('hide'), Sym('yes')]]]]

SIDE_PUSH = 'Button_Switch_SMD:SW_SPST_EVQP7A'  # Panasonic EVQ-P7A01P, pushed from the board's edge

def tidy_reference(root):
  """BOOT (SW1, the reference's top-push Wurth) the power button's side-push switch, to be pressed at
  the board's end; and the reference design's ERC errors: power flags on its two supplies made through passives (+1V1 by
  the core regulator's inductor, VREG_AVDD by its RC filter), and a GND symbol off the grid on a 0.635 mm
  wire, put on the grid at the wire's other end"""
  from kicadlib import symbol as libsym, placed_pins
  for x in find(root, 'symbol'):
    props = {p[1]: p for p in find(x, 'property')}
    if 'Reference' in props and props['Reference'][2] == 'SW1':
      props['Footprint'][2] = 'rinc:SW_SPST_EVQP7A_4pad'  # its symbol has 4 pins: 1, 2 one side, 3, 4 the other
      props['Value'][2] = 'EVQ-P7A01P'
    if 'Reference' in props and props['Reference'][2] == 'C1':  # U2's input (AP7361C: 1 uF or more), kept small so VBUS stays under USB's 10 uF
      props['Value'][2] = '4.7u'
      props['Description'][2] = 'Capacitor, MLCC, 4.7uF, 10%, M2012, 25V, X5R'
      props['manufacturer_pn'][2] = 'CL21A475KAQNNNE'  # JLC basic C1779
      props['Datasheet'][2] = ''
      for k, v in (('voltage', '25V'), ('manufacturer', 'Samsung'), ('lcsc_pn', 'C1779'), ('capacitance', '4.7u')):
        if k in props: props[k][2] = v
      for k in ('part_uid', 'packaging', 'packaging_qty'):
        if k in props: props[k][2] = ''
    if 'Reference' in props and props['Reference'][2] == 'U1' and 'manufacturer_pn' in props:
      props['manufacturer_pn'][2] = 'RP2354A'
  libs = one(root, 'lib_symbols')
  if not any(x[1] == 'power:PWR_FLAG' for x in find(libs, 'symbol')):
    libs.append([Sym('symbol'), 'power:PWR_FLAG'] + libsym('power', 'PWR_FLAG')[2:])
  have = {tuple(float(v) for v in one(x, 'at')[1:3]) for x in find(root, 'symbol') if one(x, 'lib_id')[1] == 'power:PWR_FLAG'}
  root_uuid = one(root, 'uuid')[1]
  for n, (x, y) in enumerate([(231.14, 121.92), (234.95, 87.63)], start=1):
    if (x, y) in have: continue
    ref = '#FLG%d' % n
    fx = lambda name, value, hide: [Sym('property'), name, value, [Sym('at'), x, y - 3.81, 0]] + ([[Sym('hide'), Sym('yes')]] if hide else []) + [[Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]]]]
    root.append([Sym('symbol'), [Sym('lib_id'), 'power:PWR_FLAG'], [Sym('at'), x, y, 0], [Sym('unit'), 1],
      [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')], [Sym('dnp'), Sym('no')],
      [Sym('uuid'), str(uuidlib.uuid5(NS, 'flag%d' % n))], fx('Reference', ref, True), fx('Value', 'PWR_FLAG', True),
      fx('Footprint', '', True), fx('Datasheet', '', True), [Sym('pin'), '1', [Sym('uuid'), str(uuidlib.uuid5(NS, 'flagpin%d' % n))]],
      [Sym('instances'), [Sym('project'), PROJECT, [Sym('path'), '/' + root_uuid, [Sym('reference'), ref], [Sym('unit'), 1]]]]])
  for w in find(root, 'wire'):
    a, b = [tuple(float(v) for v in p[1:3]) for p in find(one(w, 'pts'), 'xy')]
    if {a, b} == {(354.33, 44.45), (354.33, 45.085)}: root.remove(w)
  for x in find(root, 'symbol'):
    at = one(x, 'at')
    if (float(at[1]), float(at[2])) == (354.33, 45.085): at[2] = 44.45

def main():
  path = os.path.join(HERE, PROJECT + '.kicad_sch')
  root = parse(open(path, encoding='utf-8').read())
  root_uuid = one(root, 'uuid')[1]
  # the root: labels to global ones, stale notes off, the old sheet boxes off (rewritten below)
  for i, x in enumerate(root):
    if isinstance(x, list) and x[0] == 'label' and x[1] in ROOT_LABELS: root[i] = to_global(x, ROOT_LABELS[x[1]])
  root[:] = [x for x in root if not (isinstance(x, list) and (x[0] == 'sheet' or (x[0] == 'text' and x[1] in STALE_TEXT)))]
  tidy_reference(root)
  tb = one(root, 'title_block')
  tb[:] = [Sym('title_block'), [Sym('title'), 'Rinc board'], [Sym('date'), '2026-12-23'], [Sym('rev'), 'A'],
    [Sym('comment'), 1, 'From Raspberry Pi\'s RP2350A Minimal Design Example R4-S1 (MIT license: LICENSE-raspberrypi.txt)'],
    [Sym('comment'), 2, 'RP2350A block: Raspberry Pi Ltd (Mike Stimson); Rinc\'s sheets: CC0']]
  boxes = []
  for page, (name, block) in enumerate(SHEETS, start=2):
    title, parts = block()
    su = str(uuidlib.uuid5(NS, name))
    sheet = Sheet(PROJECT, '/%s/%s' % (root_uuid, su), title, paper='A2' if name == 'usb' else 'A3')
    sheet.text(title)
    for p in parts: sheet.add(p)
    open(os.path.join(HERE, name + '.kicad_sch'), 'w', encoding='utf-8', newline='\n').write(sheet.dump(str(uuidlib.uuid5(NS, name + '.file'))))
    boxes.append(sheet_symbol(name, name + '.kicad_sch', 30 + (page - 2) * 50, 255, page, PROJECT, root_uuid, su))
  si = root.index(one(root, 'sheet_instances'))
  root[si:si] = boxes
  inst = one(root, 'sheet_instances')
  inst[:] = [Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]]
  open(path, 'w', encoding='utf-8', newline='\n').write(dump(root) + '\n')
  # Rinc's own symbols, as a project library (the sheets embed them as well)
  lib = [Sym('kicad_symbol_lib'), [Sym('version'), Sym('20251024')], [Sym('generator'), 'kicad_symbol_editor'],
    [Sym('generator_version'), '10.0'], dac_symbol(), ldo_symbol(), ovp_symbol()]
  open(os.path.join(HERE, 'rinc.kicad_sym'), 'w', encoding='utf-8', newline='\n').write(dump(lib) + '\n')
  open(os.path.join(HERE, 'sym-lib-table'), 'w', encoding='utf-8', newline='\n').write(
    '(sym_lib_table\n  (version 7)\n  (lib (name "rinc") (type "KiCad") (uri "${KIPRJMOD}/rinc.kicad_sym") (options "") (descr "Rinc\'s own symbols")))\n')
  print('wrote', ', '.join(n + '.kicad_sch' for n, _ in SHEETS), 'and the root')

if __name__ == '__main__':
  main()
