# Drone power distribution board, 3S to 6S

![3D view of the board](images/1_board_3d.png)

Drone project made in KiCad 10. **It has not been manufactured or tested.** All ratings are calculated design targets, not measurements.

| Item | Design target |
|---|---|
| Battery | 3S to 6S LiPo, max 25.2 V, XT60 connector |
| Outputs | 4 motor controllers (ESC), 10 A continuous each, 40 A total |
| Supply for electronics | 5 V, 3 A (TPS54360B buck converter) |
| Current signal | 25 mV per A (0.5 mOhm shunt, INA240A2) |
| Voltage signal | battery voltage / 11 |
| Board | 72 x 62 mm, 2 layers, 2 oz (70 um) copper, 1.6 mm |

## Checks done
- Schematic electrical rules check (ERC): 0 errors, 0 warnings
- Layout design rules check (DRC): 0 errors, 0 unconnected pins, board matches the schematic
- 2 warnings remain: the XT60 outline goes past the board edge, which is normal for an edge connector

## Before ordering or using this board
- Ask an experienced engineer to review it. LiPo batteries can cause fire.
- Check part numbers, stock and the footprint of every part against the datasheets.
- The board has no fuse and no reverse polarity protection.
- Test first with a current-limited power supply, without motors and without a LiPo.
- Measure temperature at 10 A, 20 A, then 40 A.

## Folders
- `hardware/` KiCad project (open `drone_power_board.kicad_pro`)
- `gerbers/` factory files, drill files, part positions
- `docs/` schematic PDF and parts list
- `images/` pictures
- `tools/` Python scripts that generated the schematic and the layout
