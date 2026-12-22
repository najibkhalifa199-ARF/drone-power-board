KB="/c/Program Files/KiCad/10.0/bin"; cd "$(dirname "$0")"
"$KB/python.exe" gen_pcb.py 2>&1 | grep -v 'assert\|Debug'; cd ../hardware; P=drone_power_board.kicad_pcb
"$KB/kicad-cli.exe" pcb drc --schematic-parity --severity-all --units mm -o ../docs/drc.rpt $P | tail -3 &
"$KB/kicad-cli.exe" pcb render --side top -w 1600 --height 1400 --zoom 0.95 --background opaque -o ../tools/top.png $P >/dev/null 2>&1 &
for l in F B; do "$KB/kicad-cli.exe" pcb export svg --mode-single --page-size-mode 2 --exclude-drawing-sheet -l $l.Cu,$l.Mask,Edge.Cuts -o ../tools/$l.svg $P >/dev/null 2>&1 & done
wait; grep -oE '^\[[a-z_]+\]' ../docs/drc.rpt | sort | uniq -c
