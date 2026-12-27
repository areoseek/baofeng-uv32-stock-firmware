# Baofeng UV-32 stock firmware (Ver0.30): dump notes and a rebuild tool

How the stock firmware was read out of a Baofeng UV-32, and a script that turns your own dump back into an image the
radio's loader accepts. One radio so far.

**This repository includes the raw firmware image** (`Baofeng-UV-32-stock-Ver0.30.bin`), rebuilt from a dump of the
radio. This is Baofeng's code, extracted from hardware — a pure extraction, not my own work, and not claimed as such.
It is posted for repair and research. The rebuild script is still here so you can regenerate the same image from your
own dump.

> **Status, 27 December 2026.** The rebuilt image was written to the radio it came from. The stock program starts and
> answers the programming cable as `UV32PRO`. Before a full power-off (cable unplugged) the settings memory read as
> blank; after one, the channels and the calibration page read the same as before the dump. Receive, transmit, menus and
> GPS have not been tested yet, so treat it as promising, not proven.

## The radio

| | |
|---|---|
| Model | Baofeng UV-32 (analog, GPS, Bluetooth). Not the DM-32UV |
| Model reply over the cable (`M`) | `UV32PRO` |
| Range reply over the cable (`F`) | `01 36 01 74 04 00 05 20 02 20 02 60 01 03 50 03` |
| Firmware version string | `Ver0.30` (a `Ver1.00` string is next to it) |
| MCU | 128 KB flash, FT32F072 family per WaveX's notes |
| Memory chip | 2 MB SPI flash, JEDEC ID `C4 60 15` |
| Serial number, production date, RF chip version | not read; none was found as text in the dump |

## SHA-256, to compare with your radio

| What | SHA-256 |
|---|---|
| Loader, `0x08000000`-`0x08000FFF` | `4d2aed431326e8c9b7abbeaa9cad667cbcd53899fbb62f0137369f58ecc0dbc4` |
| Stock app without its first 2 KB, `0x08001800`-`0x08019BFF` | `bd8e35391ebb90a7e1ceba55bb3456f6bf3ec7290941e21c76599dcf2b573d84` |
| Rebuilt app, `0x08001000`-`0x08019BFF` (101,376 bytes) — the file `Baofeng-UV-32-stock-Ver0.30.bin` in this repo | `5effed18379c734a166c970737acbffc26e2559307ee59068165aef8dbe77170` |

## Three things to know before you flash anything

1. **Loading the one-page dumper costs 2 KB, not 1 KB.** The loader's store routine (`0x080007E0`) erases the page it is
   given and the next one (`0x080005F0`). The page after the dumper came back blank.
2. **Never write only the first pages back.** For the same reason, each write clears the page after it. Write the whole
   image, in order.
3. **After flashing stock back, power the radio off completely** (switch off, cable unplugged, 10 seconds). Until then
   the settings memory may read as blank. Don't reset or save anything in that state.

## Steps

1. Save your channels with CHIRP or Baofeng's software.
2. Read the radio with the one-page dumper in [blowfang](https://github.com/baitisj/blowfang/tree/main/radios/uv32) (MIT).
   This is one-way until your rebuilt image works. The programming cable can keep the radio powered with the switch off:
   unplug it to really turn the radio off. Keep `flash.bin` and `spi.bin`; `spi.bin` holds your channels and
   calibration, so don't post it.
3. Get `UV25Pro_NRF_401+_V0.23_250522.kdhx` from
   [Baofeng's UV-25 Plus update](https://baofeng.s3.amazonaws.com/Baofeng_UV-25_Plus_Firware_Update_Guide_20250526.zip).
   It is only the template. Don't load it into a UV-32.
4. `python3 rebuild_stock.py flash.bin UV25Pro_NRF_401+_V0.23_250522.kdhx uv32-stock-rebuilt.bin`

The script stops if the dump is not this exact Ver0.30, or if the result does not match the hash above. With blowfang's
flash tool, the UV-32 stack limit had to be raised (`sp_max` to `0x20006000`): the stock stack starts at `0x200059A8`.

## Why the rebuild should be right

- All 28 routines in the lost 2 KB that the rest of the firmware calls sit where the UV-25 Plus has them, apart from one
  40-byte routine (double compare, `0x684`) the UV-32 leaves out.
- The code after the lost part continues the template byte for byte.
- In an emulator, seven of the rebuilt math routines gave the right answer in 2,800 of 2,800 random tests, and the image
  ran from reset into the stock `main`, up to a wait for hardware the emulator did not have.
- The loader's own code, run in an emulator, stored the whole image correctly and left the loader unchanged.

It can't be shown to be identical to the original 2 KB. If you have an untouched copy, please compare and open an issue.

## Credits

[blowfang](https://github.com/baitisj/blowfang) (dumper, flash tool and the UV-25 Plus template idea),
[WaveX](https://github.com/uv32-wavex/wavex-uv32) (hardware and loader notes), [CHIRP](https://chirpmyradio.com) (cable
protocol). Written with Claude Code. Not affiliated with Baofeng. At your own risk.
