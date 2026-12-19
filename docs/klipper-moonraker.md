# Klipper printers (Moonraker)

LayerPal talks to Klipper printers through Moonraker, the API server that runs
beside Klipper and that Fluidd and Mainsail use. The driver was written for and
tested on the **Elegoo OrangeStorm Giga** (Klipper v0.11, Moonraker v0.7.1, API
1.0.5, as Elegoo ships it). It only uses long-standing Moonraker endpoints, so
other Klipper printers with a newer Moonraker should work too; pick or type
their model in Add Printer.

The code is in `backend/app/services/klipper_local.py` (connection, files,
camera) and `backend/app/services/printer_drivers/klipper.py` (the driver).

## Adding a printer

In Add Printer, choose **Klipper (Moonraker)** as the brand and enter:

- **IP address**: the printer's address. Without a port LayerPal tries port 80
  (Moonraker behind Fluidd or Mainsail, as on the Giga) and then 7125
  (Moonraker on its own). Add `:7125` or another port to use only that one.
- **Serial number**: leave it empty. Moonraker doesn't report one, so LayerPal
  stores the printer under an id it reads from the printer: the CPU serial
  when the board has one, else the MAC address of its network interface, else
  its hostname (`KLIPPER-...`). If none can be read, enter any unique id.
- **Access code**: leave it empty if the printer trusts your network
  (Moonraker's `trusted_clients`; the Giga trusts private addresses). Otherwise
  enter a Moonraker API key.
- **Model**: pick *Elegoo OrangeStorm Giga* or type your printer's model.

## What works

| Feature | How |
|---|---|
| Live status, progress, layers, remaining time | Moonraker WebSocket (`printer.objects.subscribe`), with HTTP polling while it reconnects |
| Pause, resume, cancel | `/printer/print/pause`, `/resume`, `/cancel` |
| Nozzle and bed temperatures | `M104` and `M140` through `/printer/gcode/script`. The Giga's `M140` macro sets all four bed zones; the card shows the first (`heater_bed`) |
| Light | `SET_PIN` on the printer's light pin (`output_pin caselight` on the Giga) |
| Print speed | `M220` with the same percentages as Bambu's four speed modes |
| Upload and print from the queue | `/server/files/upload`, then `/printer/print/start` |
| File list, download, delete, storage | `/server/files/directory`, `/server/files/gcodes/...` |
| Camera | The first webcam in `/server/webcams/list`, else `/webcam/?action=stream` and `?action=snapshot` (the Giga's list is empty, but its camera is there) |
| Klipper shutdown and print errors | Shown as printer errors with Klipper's message |

Remaining time comes from the slicer's estimate in the file's metadata when
there is one, else from the time printed and the progress, as Fluidd does.
Layers come from the G-code's `SET_PRINT_STATS_INFO` when it has them, else
from the nozzle height and the file's layer height.

## What doesn't

These stay off on a Klipper printer's card and their routes refuse it:

- AMS-style filament slots, filament drying, K-profiles, and Bambu's AI
  print options and calibration.
- Chamber heater (the Giga has none).
- Skipping objects, Z jog and homing from LayerPal.
- Clearing errors: a shut-down Klipper needs a firmware restart, done on the
  printer or in Fluidd.
- 3MF plate previews of stored files. File thumbnails show when the slicer put
  them in the G-code and Moonraker found them; OrcaSlicer 2.5 files on the
  Giga have none.

## Files: 3MF in, G-code on the printer

Moonraker prints plain G-code, not Bambu's `.gcode.3mf`. When LayerPal uploads
a sliced 3MF, it takes the G-code out of it (`Metadata/plate_<n>.gcode`) and
stores that: `Bracket.3mf` becomes `Bracket.gcode`, and a 3MF with several
sliced plates becomes `Bracket_plate1.gcode`, `Bracket_plate2.gcode` and so on.
Starting `Bracket.3mf` plate 2 starts `Bracket_plate2.gcode`. A plain G-code
file is stored under its own name. A 3MF without sliced G-code is refused.

The Giga's bed is in four zones. Elegoo's start G-code heats the zones under
the part (`M140 T1 S60`), but OrcaSlicer sets the bed temperature again at the
second layer with a plain `M140 S60`, which heats every zone. When LayerPal
takes the G-code out of a 3MF, a plain `M140`/`M190` above zero that comes
after zoned commands is sent only to the zones still heated. A file that names
no zone, `M140 S0`, and plain G-code uploads are left as they are.

The print's job name is the stored name without `.gcode` and without the
`_plate<n>`, which is what the queue and the archive match it by.

## The queue

A Klipper printer has no filament changer and reports no loaded filament, so
the queue prints on it whatever is loaded: jobs that ask for filament types or
colours aren't held for them, and no tray mapping is sent. This comes from the
driver's capabilities (`filament_status` is off), not from the brand.

A powered-off printer isn't connected, so LayerPal doesn't know its brand when
deciding whether switching it on with a smart plug would help a waiting job;
it judges it like any other printer then.

## Slicing for the Giga

Bambu Studio has no Giga profile. OrcaSlicer has one (*Elegoo OrangeStorm Giga
0.6 nozzle*, with its process and filament profiles), so slicing for the Giga
needs the OrcaSlicer sidecar (`orca-slicer-api`). A slice whose printer profile
is for the Giga (`printer_model` "Elegoo OrangeStorm Giga") always goes to the
OrcaSlicer sidecar, even when Settings → Slicer prefers Bambu Studio, so
Bambu printers can keep slicing with Bambu Studio on the same install. Set the
OrcaSlicer sidecar's address there (or `SLICER_API_URL`).

The sidecar's printer list only offers Bambu Lab profiles, so import the
Giga's printer, process and filament profiles, fully expanded (no `inherits`),
as local presets and slice with those. Keep the printer profile's name,
*Elegoo OrangeStorm Giga 0.6 nozzle*: the process and filament profiles list
it as the printer they fit. Set the bed type in the process: it decides the
bed temperature (High Temp or Textured PEI Plate: 60 °C for PLA; Cool Plate:
35 °C).

## Things to know

- Moonraker sends something at least every second while connected. After 30
  seconds of silence LayerPal shows the printer offline and reconnects, backing
  off from 2 seconds to a minute.
- Uploads go over HTTP with a timeout of a minute plus the time to send the file
  at 100 kB/s, so large files on slow Wi-Fi have room.

## Endpoints

`/server/info`, `/printer/info`, `/machine/system_info`, `/printer/objects/list`,
`/printer/objects/query`, the WebSocket at `/websocket`,
`/printer/print/start|pause|resume|cancel`, `/printer/gcode/script`,
`/server/files/upload`, `/server/files/directory`, `/server/files/metadata`,
`/server/files/gcodes/<path>` (GET and DELETE) and `/server/webcams/list`.

Recorded answers from a Giga, with made-up addresses, are in
`backend/tests/_fixtures/moonraker_giga/`.
