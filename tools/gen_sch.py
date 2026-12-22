"""Builds the schematic of the drone power board (KiCad 10 format).
Coordinates are in grid units of 2.54 mm."""
import re, uuid, os, json
LIB="C:/Program Files/KiCad/10.0/share/kicad/symbols/"
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","hardware")
PRJ="drone_power_board"; G=2.54
NS=uuid.UUID("6f1d5a52-3b0e-4c0a-9d5c-0d2f4b7f1a11")
cnt=[0]
def uid(k=None):
    cnt[0]+=1; return str(uuid.uuid5(NS,k or "n%d"%cnt[0]))
ROOT=uid("root")
def f(v): return ("%.4f"%v).rstrip("0").rstrip(".") if v else "0"
_txt={}
def block(lib,name):
    if lib not in _txt: _txt[lib]=open(LIB+lib+".kicad_sym",encoding="utf8").read()
    t=_txt[lib]; i=t.index('\t(symbol "%s"\n'%name); d=0; j=i; q=False
    while True:
        c=t[j]
        if c=='"' and t[j-1]!="\\": q=not q
        if not q:
            if c=="(": d+=1
            elif c==")":
                d-=1
                if d==0: break
        j+=1
    return t[i+1:j+1]
def libsym(lib,name):
    b=block(lib,name); m=re.search(r'\(extends "([^"]+)"\)',b)
    if m:
        par=m[1]; child=b; b=block(lib,par).replace('(symbol "%s'%par,'(symbol "%s'%name)
        def props(t):
            r={}
            for q in re.finditer(r'\n\t\t\(property "([^"]+)".*?\n\t\t\)',t,re.S): r[q[1]]=q[0]
            return r
        pp=props(b)
        for k,v in props(child).items():
            if k in pp: b=b.replace(pp[k],v)
    pins={}
    for p in re.finditer(r'\(pin (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+) [\d.]+\).*?\(number "([^"]*)"',b,re.S):
        pins[p[4]]=(float(p[2])/G,float(p[3])/G)
    return b.replace('(symbol "%s"'%name,'(symbol "%s:%s"'%(lib,name),1),pins
syms={}; body=[]; ends=[]; wires=[]; parts=[]
def rot(x,y,a,mir):
    a%=360
    c,s={0:(1,0),90:(0,1),180:(-1,0),270:(0,-1)}[a]
    xr,yr=x*c-y*s,x*s+y*c
    if mir: xr=-xr
    return xr,-yr
def prop(k,v,x,y,hide=False,just=None,size=1.27,ang=0):
    e=" (justify %s)"%just if just else ""
    return '    (property "%s" "%s" (at %s %s %d)%s (effects (font (size %s %s))%s))'%(k,v,f(x*G),f(y*G),ang," (hide yes)" if hide else "",size,size,e)
def place(ref,lib,name,x,y,a=0,mir=False,value=None,fp="",mpn="",mfr="",desc="",rp=None,vp=None,just="left",bom=True):
    key=lib+":"+name
    if key not in syms: syms[key]=libsym(lib,name)
    pins=syms[key][1]; power=lib=="power"; u=uid("sym-"+ref)
    rp=rp or (x+1,y-.45); vp=vp or (x+1,y+.45)
    s=['  (symbol (lib_id "%s") (at %s %s %d)%s (unit 1) (exclude_from_sim no) (in_bom %s) (on_board yes) (dnp no) (uuid "%s")'%(key,f(x*G),f(y*G),a," (mirror y)" if mir else "","yes" if bom and not power else "no",u)]
    # KiCad draws field text rotated together with the symbol, so compensate
    ta=90 if a in(90,270) else 0
    j=just
    if a in(90,180) and just in("left","right"): j={"left":"right","right":"left"}[just]
    if mir and just in("left","right"): j={"left":"right","right":"left"}[j]
    s.append(prop("Reference",ref,rp[0],rp[1],power,j if just!="center" else None,ang=ta))
    s.append(prop("Value",value or name,vp[0],vp[1],name=="PWR_FLAG",j if (just!="center" and not power) else None,ang=ta if not power else 0))
    s.append(prop("Footprint",fp,x,y,True)); s.append(prop("Datasheet","",x,y,True)); s.append(prop("Description",desc,x,y,True))
    if mpn: s.append(prop("MPN",mpn,x,y,True)); s.append(prop("Manufacturer",mfr,x,y,True))
    for n in pins: s.append('    (pin "%s" (uuid "%s"))'%(n,uid()))
    s.append('    (instances (project "%s" (path "/%s" (reference "%s") (unit 1))))\n  )'%(PRJ,ROOT,ref))
    body.append("\n".join(s)); r={}
    for n,(px,py) in pins.items():
        dx,dy=rot(px,py,a,mir); r[n]=(round(x+dx,3),round(y+dy,3)); ends.append(r[n])
    if not power: parts.append(dict(ref=ref,value=value or name,fp=fp,mpn=mpn,mfr=mfr,desc=desc,bom=bom))
    return r
def wire(*pts):
    for a,b in zip(pts,pts[1:]):
        assert a[0]==b[0] or a[1]==b[1],(a,b)
        wires.append((a,b)); ends.extend([a,b])
        body.append('  (wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))'%(f(a[0]*G),f(a[1]*G),f(b[0]*G),f(b[1]*G),uid()))
def label(t,x,y,a=0):
    body.append('  (label "%s" (at %s %s %d) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "%s"))'%(t,f(x*G),f(y*G),a,uid()))
def text(t,x,y,size=1.5,bold=False):
    body.append('  (text "%s" (exclude_from_sim no) (at %s %s 0) (effects (font (size %s %s)%s) (justify left top)) (uuid "%s"))'%(t.replace("\n","\\n"),f(x*G),f(y*G),size,size," (bold yes)" if bold else "",uid()))
def box(x1,y1,x2,y2,title):
    body.append('  (rectangle (start %s %s) (end %s %s) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid "%s"))'%(f(x1*G),f(y1*G),f(x2*G),f(y2*G),uid()))
    text(title,x1+.6,y1+.5,2.0,True)
pw=[0]
def P(n,x,y):
    pw[0]+=1; down=n=="GND"
    if n=="PWR_FLAG": place("#FLG%02d"%pw[0],"power",n,x,y,vp=(x,y-1.5),just="center")
    else: place("#PWR%02d"%pw[0],"power",n,x,y,vp=(x,y+1.5 if down else y-1.5),just="center")
def gnd(x,y): P("GND",x,y)
C6="Capacitor_SMD:C_0603_1608Metric"; R6="Resistor_SMD:R_0603_1608Metric"; C12="Capacitor_SMD:C_1210_3225Metric"
def Rv(ref,v,x,y,mpn,mfr="Yageo",fp=R6,desc="Resistor 1% 0603"): return place(ref,"Device","R",x,y,value=v,fp=fp,mpn=mpn,mfr=mfr,desc=desc)
def Cv(ref,v,x,y,mpn,mfr,fp=C6,desc="",sym="C"): return place(ref,"Device",sym,x,y,value=v,fp=fp,mpn=mpn,mfr=mfr,desc=desc,rp=(x+1.1,y-.45),vp=(x+1.1,y+.45))
W2="Connector_Wire:SolderWire-2.5sqmm_1x02_P7.2mm_D2.4mm_OD3.6mm"

# ---------- A: battery input and current sensing
box(8,13,62,37,"BATTERY INPUT, CURRENT AND VOLTAGE SENSING")
j=place("J1","Connector_Generic","Conn_01x02",12,20,mir=True,value="XT60 battery",fp="Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal",mpn="XT60PW-M",mfr="AMASS",desc="XT60 male, right angle, PCB",rp=(10.2,17.6),vp=(10.2,18.5),just="left")
BPLUS,BMINUS=("2","1")
yp,ym=j[BPLUS][1],j[BMINUS][1]
if yp<ym:
    wire(j[BPLUS],(25,yp)); wire(j[BMINUS],(15,ym),(15,ym+1)); gnd(15,ym+1)
else:
    wire(j[BPLUS],(16,yp),(16,20),(25,20)) if yp!=20 else wire(j[BPLUS],(25,20))
    wire(j[BMINUS],(15,ym),(15,23)); gnd(15,23)
P("PWR_FLAG",18,20); wire((15,23),(12,23)); P("PWR_FLAG",12,23); label("VBAT_IN",18.6,20)
place("D1","Device","D_TVS",21,21.5,90,value="SMCJ28CA",fp="Diode_SMD:D_SMC",mpn="SMCJ28CA",mfr="Littelfuse",desc="TVS 28 V, clamps voltage spikes",rp=(22,21.05),vp=(22,21.95)); gnd(21,23)
wire((25,20),(26.5,20))
place("R1","Device","R",28,20,90,value="0.5mR 6W",fp="Resistor_SMD:R_2512_6332Metric",mpn="CSS2H-2512R-L500F",mfr="Bourns",desc="Current shunt 0.5 mOhm 1% 2512",rp=(28,18.2),vp=(28,19),just="center")
wire((29.5,20),(31,20)); wire((31,20),(52,20))
P("PWR_FLAG",33.5,20); P("+BATT",36.5,20)
Cv("C1","470uF 35V",40,21.5,"EEE-FK1V471AP","Panasonic","Capacitor_SMD:CP_Elec_10x10","Bulk electrolytic",sym="C_Polarized"); gnd(40,23)
Cv("C2","100nF 50V",46,21.5,"CL10B104KB8NNNC","Samsung",desc="X7R ceramic"); gnd(46,23)
Rv("R3","100k",52,21.5,"RC0603FR-07100KL"); Rv("R4","10k",52,24.5,"RC0603FR-0710KL"); gnd(52,26)
wire((52,23),(57,23)); label("VOLTAGE",57,23)
Cv("C5","100nF 50V",56,24.5,"CL10B104KB8NNNC","Samsung",desc="X7R ceramic"); gnd(56,26)
place("U1","Amplifier_Current","INA240A2D",28,29,value="INA240A2D",fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",mpn="INA240A2D",mfr="Texas Instruments",desc="Current sense amplifier, gain 50",rp=(29.2,26.9),vp=(29.2,27.7))
wire((25,20),(25,28)); wire((31,20),(31,23),(24,23),(24,30),(25,30))
P("+3V3",27,26); wire((27,32),(28,32)); wire((28,32),(29,32)); wire((28,32),(28,33)); gnd(28,33)
place("R2","Device","R",34.5,29,90,value="100",fp=R6,mpn="RC0603FR-07100RL",mfr="Yageo",desc="Resistor 1% 0603",rp=(34.5,27),vp=(34.5,27.9),just="center")
wire((31,29),(33,29)); wire((36,29),(41,29)); label("CURRENT",41,29)
Cv("C3","100nF 50V",38,30.5,"CL10B104KB8NNNC","Samsung",desc="X7R ceramic"); gnd(38,32)
P("+3V3",18,27); Cv("C4","100nF 50V",18,28.5,"CL10B104KB8NNNC","Samsung",desc="X7R ceramic, close to U1"); gnd(18,30)
text("CURRENT = 25 mV per A (0.5 mOhm x 50)\nVOLTAGE = VBAT / 11",44,31.5,1.3)

# ---------- B: motor outputs
box(63.5,13,83,37,"MOTOR CONTROLLER OUTPUTS")
P("+BATT",66,17); wire((66,17),(66,19)); 
for i in range(4):
    y=19+4*i
    place("J%d"%(i+2),"Connector_Generic","Conn_01x02",72,y,value="ESC %d"%(i+1),fp=W2,desc="Wire pads for motor controller %d"%(i+1),rp=(73.2,y+.05),vp=(73.2,y+.95),bom=False)
    wire((66,y),(70,y)); 
    if i<3: wire((66,y),(66,y+4))
    wire((70,y+1),(68,y+1),(68,y+1.5)); gnd(68,y+1.5)

# ---------- C: 5 V buck converter
box(8,40,79.5,66,"5 V / 3 A SUPPLY  (input 8.5 V to 28 V)")
P("+BATT",10,48); wire((10,48),(32,48))
CI=dict(mpn="GRM32ER72A225KA35L",mfr="Murata",fp=C12,desc="X7R 100 V input capacitor")
Cv("C6","2.2uF 100V",11.5,49.5,**CI); gnd(11.5,51)
Cv("C7","2.2uF 100V",17.5,49.5,**CI); gnd(17.5,51)
Rv("R5","523k",24,49.5,"RC0603FR-07523KL"); wire((24,51),(24,53)); wire((24,53),(32,53)); Rv("R6","84.5k",24,54.5,"RC0603FR-0784K5L"); gnd(24,56)
wire((32,50),(29,50),(29,55)); Rv("R7","162k",29,56.5,"RC0603FR-07162KL"); gnd(29,58)
place("U2","Regulator_Switching","TPS54360DDA",36,50,value="TPS54360BDDA",fp="Package_SO:TI_SO-PowerPAD-8_ThermalVias",mpn="TPS54360BDDA",mfr="Texas Instruments",desc="60 V 3.5 A buck converter",rp=(33,46.2),vp=(35.5,46.2))
wire((35,55),(36,55)); wire((36,55),(36,56)); gnd(36,56)
wire((40,48),(42,48)); place("C8","Device","C",43.5,48,90,value="100nF 50V",fp=C6,mpn="CL10B104KB8NNNC",mfr="Samsung",desc="X7R boot capacitor",rp=(43.5,45.9),vp=(43.5,46.7),just="center"); wire((45,48),(46,48),(46,50))
wire((40,50),(46,50)); wire((46,50),(49,50)); label("SW",41,50)
place("D2","Device","D_Schottky",47,51.5,270,value="B560C",fp="Diode_SMD:D_SMC",mpn="B560C-13-F",mfr="Diodes Inc.",desc="Schottky 60 V 5 A",rp=(48,51.05),vp=(48,51.95)); gnd(47,53)
wire((40,53),(41,53)); label("FB",41,53)
wire((40,51),(43,51),(43,55.5)); wire((43,55.5),(48,55.5)); label("COMP",43.2,55.5)
Rv("R8","13k",43,57,"RC0603FR-0713KL"); Cv("C9","6.8nF",43,60,"CL10B682KB8NNNC","Samsung",desc="X7R compensation"); gnd(43,61.5)
Cv("C10","39pF",48,57,"CL10C390JB8NNNC","Samsung",desc="C0G compensation"); wire((48,58.5),(48,61.5)); gnd(48,61.5)
place("L1","Device","L",50.5,50,90,value="8.2uH",fp="Inductor_SMD:L_Coilcraft_XAL6060-XXX",mpn="XAL6060-822MEC",mfr="Coilcraft",desc="Power inductor Isat 8.4 A",rp=(50.5,48.2),vp=(50.5,49),just="center")
wire((52,50),(75,50))
CO=dict(mpn="GRM32ER71A476KE15L",mfr="Murata",fp=C12,desc="X7R 10 V output capacitor")
Cv("C11","47uF 10V",54,51.5,**CO); gnd(54,53)
Cv("C12","47uF 10V",60,51.5,**CO); gnd(60,53)
Rv("R9","53.6k",66,51.5,"RC0603FR-0753K6L"); wire((66,53),(67,53)); label("FB",67,53); Rv("R10","10.2k",66,54.5,"RC0603FR-0710K2L"); gnd(66,56)
P("+5V",70,50); P("PWR_FLAG",72.5,50)
Rv("R11","1k",75,51.5,"RC0603FR-071KL"); place("D3","Device","LED",75,54.5,90,value="GREEN",fp="LED_SMD:LED_0603_1608Metric",mpn="150060VS75000",mfr="Wurth",desc="5 V power LED",rp=(76.2,54.05),vp=(76.2,54.95)); gnd(75,56)
text("Values from the TI TPS54360B datasheet design example: 600 kHz,\nstarts at 8 V, stops at 6.25 V.",10,62,1.4)

# ---------- D: 3.3 V
box(81,40,108,56,"3.3 V FOR THE CURRENT AMPLIFIER")
P("+5V",84,48); wire((84,48),(92,48)); Cv("C13","1uF 25V",85.5,49.5,"CL10B105KA8NNNC","Samsung",desc="X7R ceramic"); gnd(85.5,51)
place("U3","Regulator_Linear","AP2112K-3.3",95,49,value="AP2112K-3.3",fp="Package_TO_SOT_SMD:SOT-23-5",mpn="AP2112K-3.3TRG1",mfr="Diodes Inc.",desc="3.3 V 600 mA LDO",rp=(93,45.6),vp=(93,46.5))
wire((92,49),(91,49),(91,48)); gnd(95,52)
wire((98,48),(105,48)); Cv("C14","1uF 25V",101,49.5,"CL10B105KA8NNNC","Samsung",desc="X7R ceramic"); gnd(101,51); P("+3V3",105,48)

# ---------- E: low power connectors
box(86,13,134,37,"FLIGHT CONTROLLER AND 5 V OUTPUT")
place("J6","Connector_Generic_MountingPin","Conn_01x06_MountingPin",104,22,value="FLIGHT CONTROLLER",fp="Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal",mpn="SM06B-GHS-TB",mfr="JST",desc="JST-GH 6 pin power module connector",rp=(105.4,21),vp=(105.4,22))
P("+5V",98,20); wire((98,20),(102,20)); wire((102,21),(100,21),(100,20))
wire((102,22),(95,22)); label("CURRENT",95,22); wire((102,23),(95,23)); label("VOLTAGE",95,23)
wire((102,24),(100,24),(100,25)); wire((102,25),(100,25)); wire((100,25),(100,26)); gnd(100,26); gnd(104,27)
place("J7","Connector_Generic","Conn_01x02",124,20,value="5V OUT",fp="Connector_Wire:SolderWire-1sqmm_1x02_P5.4mm_D1.4mm_OD2.7mm",desc="Wire pads, 5 V output",rp=(125.2,20.05),vp=(125.2,20.95),bom=False)
P("+5V",120,20); wire((120,20),(122,20)); wire((122,21),(120,21),(120,22)); gnd(120,22)
text("Pin order: 5V, 5V, CURRENT, VOLTAGE, GND, GND\n(same order as the common Pixhawk power module)",88,31.5,1.4)
# ---------- F: mechanical + notes
box(111,40,134,56,"MOUNTING HOLES M3")
for i in range(4): place("H%d"%(i+1),"Mechanical","MountingHole",114+5*i,48,value="M3",fp="MountingHole:MountingHole_3.2mm_M3",rp=(114+5*i,46.2),vp=(114+5*i,49.8),just="center",bom=False,desc="Mounting Hole without connection")
text("DESIGN TARGETS (calculated, not measured)\nBattery: 3S to 6S LiPo (max 25.2 V)\nTotal current: 40 A continuous\nEach motor output: 10 A continuous\n5 V output: 3 A total\nBoard: 2 layers, 70 um (2 oz) copper",82,59,1.6)
for (x,y) in [(97,49)]: body.append('  (no_connect (at %s %s) (uuid "%s"))'%(f(x*G),f(y*G),uid()))

# junctions: 3 or more ends at a point, or an end in the middle of a wire
pts=set(ends)
for p in sorted(pts):
    n=ends.count(p); mid=sum(1 for a,b in wires if p not in(a,b) and min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1]))
    if n+2*mid>=3 and (n>=1): body.append('  (junction (at %s %s) (diameter 0) (color 0 0 0 0) (uuid "%s"))'%(f(p[0]*G),f(p[1]*G),uid()))
o=['(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0")','  (uuid "%s")'%ROOT,'  (paper "User" 365 215)',
'  (title_block (title "Drone power distribution board, 3S to 6S") (date "2026-12-22") (rev "A") (comment 1 "Drone project"))','  (lib_symbols']
o+=["    "+s for s,_ in syms.values()]+['  )']+body+['  (sheet_instances (path "/" (page "1")))','  (embedded_fonts no)',')']
open(os.path.join(OUT,PRJ+".kicad_sch"),"w",encoding="utf8",newline="\n").write("\n".join(o))
json.dump(parts,open(os.path.join(OUT,"..","tools","parts.json"),"w"),indent=1)
print(len(parts),"parts")
