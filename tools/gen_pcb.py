"""Builds the board from the netlist: placement, copper areas, tracks, vias, silkscreen."""
import pcbnew, re, os, math
from pcbnew import FromMM as mm, VECTOR2I
H=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(H,"..","hardware","drone_power_board.kicad_pcb")
LIB="C:/Program Files/KiCad/10.0/share/kicad/footprints/"; W,HT=72.0,62.0; OX,OY=100.0,60.0
F,B=pcbnew.F_Cu,pcbnew.B_Cu
def V(x,y): return VECTOR2I(mm(x+OX),mm(y+OY))
if os.path.exists(OUT): os.remove(OUT)
b=pcbnew.NewBoard(OUT)
ds=b.GetDesignSettings(); ds.m_MinClearance=mm(.2); ds.m_TrackMinWidth=mm(.2); ds.m_ViasMinSize=mm(.5); ds.m_MinThroughDrill=mm(.3); ds.m_CopperEdgeClearance=mm(.4)
ds.SetAuxOrigin(V(0,HT))
t=open(H+"/net.net",encoding="utf8").read(); ci,ni=t.index("(components"),t.index("(nets")
nets={}
for n in re.split(r'\n\t\t\(net\b',t[ni:])[1:]:
    name=re.search(r'\(name "([^"]*)"',n)[1]; ni_=pcbnew.NETINFO_ITEM(b,name); b.Add(ni_)
    for r,p in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"',n): nets[(r,p)]=ni_
N=lambda n: b.FindNet(n)
PL=dict(J1=(30,9,0),R1=(37.2,18,270),D1=(47.5,8,180),U1=(46,18,90),C4=(46,13,180),R2=(51,15.52,0),C1=(15,14.5,90),C2=(23,18.9,90),
 J2=(6,23.5,270),J3=(66,23.5,270),J4=(6,40.5,270),J5=(66,40.5,270),
 C6=(26.5,33.6,0),C7=(21.5,33.6,180),U2=(28,39.5,0),C8=(30.2,34.6,270),D2=(36.8,34.6,180),L1=(39.5,42.2,0),C11=(46.5,40.7,0),C12=(46.5,44.6,0),
 R5=(21.6,38.3,270),R6=(21.6,41.5,270),R7=(25,43.8,270),R8=(34.2,41.6,270),C9=(34.2,44.6,270),C10=(32.6,42.6,270),R9=(33,48,180),R10=(29.4,48,180),
 R3=(19.3,47,0),R4=(20.1,49.3,270),C5=(29.2,54.7,0),C3=(34.6,55.6,0),J6=(27,58.8,0),J7=(45,58.5,0),R11=(39.2,55,270),D3=(39.2,58,90),
 U3=(50.2,51.5,0),C13=(47.4,53.3,270),C14=(51.6,48.3,90),H1=(4.5,4.5,0),H2=(67.5,4.5,0),H3=(4.5,57.5,0),H4=(67.5,57.5,0))
FP={}
for c in re.split(r'\n\t\t\(comp\b',t[ci:ni])[1:]:
    g=lambda k:(re.search(r'\(%s "([^"]*)"'%k,c) or [0,""])[1]
    ref,val,fpn,ts=g("ref"),g("value"),g("footprint"),re.findall(r'\(tstamps "([^"]*)"',c)[-1]
    l,n=fpn.split(":"); fp=pcbnew.FootprintLoad(LIB+l+".pretty",n); fp.SetFPID(pcbnew.LIB_ID(l,n))
    fp.SetReference(ref); fp.SetValue(val); fp.SetPath(pcbnew.KIID_PATH("/"+ts)); fp.SetSheetname("/"); fp.SetSheetfile("drone_power_board.kicad_sch")
    for k,v in re.findall(r'\(field\s*\(name "([^"]+)"\)\s*"([^"]*)"',c):
        if k not in("Reference","Value","Footprint","Datasheet","Description"): fp.SetField(k,v); fp.GetField(k).SetVisible(False)
    d=re.search(r'\(description "([^"]*)"',c)
    if d: fp.SetField("Description",d[1]); fp.GetField("Description").SetVisible(False)
    if ref=='U2':  # the library footprint points to a 3D file that KiCad 10 does not ship
        fp.Models()[0].m_Filename='${KICAD10_3DMODEL_DIR}/Package_SO.3dshapes/TI_SO-PowerPAD-8.step'
    x,y,a=PL[ref]; b.Add(fp); fp.SetPosition(V(x,y)); fp.SetOrientationDegrees(a); FP[ref]=fp
    if ref[0]=="H" or ref in("J2","J3","J4","J5","J7"): fp.SetExcludedFromBOM(True)
    for p in fp.Pads():
        if (ref,p.GetNumber()) in nets: p.SetNet(nets[(ref,p.GetNumber())])
        if ref in("J1","J2","J3","J4","J5","J7","R1","D1","D2","C1","C6","C7","L1","U2","C8","U3") : p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
pad=lambda r,n:[p for p in FP[r].Pads() if p.GetNumber()==n][0]
def P(r,n): p=pad(r,n).GetPosition(); return (pcbnew.ToMM(p.x)-OX,pcbnew.ToMM(p.y)-OY)
# outline with rounded corners
R=3
def edge(s): s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(.1)); b.Add(s)
for a,c in [((R,0),(W-R,0)),((W,R),(W,HT-R)),((W-R,HT),(R,HT)),((0,HT-R),(0,R))]:
    s=pcbnew.PCB_SHAPE(b,pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*c)); edge(s)
k=R*(1-math.sqrt(.5))
for a,m,c in [((0,R),(k,k),(R,0)),((W-R,0),(W-k,k),(W,R)),((W,HT-R),(W-k,HT-k),(W-R,HT)),((R,HT),(k,HT-k),(0,HT-R))]:
    s=pcbnew.PCB_SHAPE(b,pcbnew.SHAPE_T_ARC); s.SetArcGeometry(V(*a),V(*m),V(*c)); edge(s)
def zone(net,layer,pts,pr,clr=.3,name=""):
    z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(N(net)); o=z.Outline(); o.NewOutline()
    for x,y in pts: o.Append(V(x,y))
    z.SetAssignedPriority(pr); z.SetLocalClearance(mm(clr)); z.SetMinThickness(mm(.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(.3)); z.SetThermalReliefSpokeWidth(mm(.5)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetZoneName(name or net.strip("/+")); b.Add(z); return z
full=[(.5,.5),(W-.5,.5),(W-.5,HT-.5),(.5,HT-.5)]
zone("GND",F,full,0,name="GND_TOP"); zone("GND",B,full,0,name="GND_BOTTOM")
POW=[("/VBAT_IN",[(34.7,6.3),(45.9,6.3),(45.9,11.6),(43,11.6),(42,15.6),(34.7,15.6)]),
 ("+BATT",[(1.5,19),(34.8,19),(34.8,20.4),(41.5,20.4),(42.8,23.5),(55.6,23.5),(56.6,20.6),(70.5,20.6),(70.5,52),(55.2,52),(55.2,30),(26.0,30),(26,35.2),(24.2,35.2),(24.2,38.3),(26,38.3),(26,39.3),(22.6,39.3),(22.6,38.1),(20.9,38.1),(20.9,36.2),(22.3,35.2),(22.3,30),(17,30),(17,52),(1.5,52)]),
 ("/SW",[(29.7,35.1),(30.9,35.1),(30.9,36.7),(38.7,36.7),(38.7,33.0),(41.7,33.0),(41.7,38),(38.2,38),(38.2,45),(36.7,45),(36.7,38),(29.7,38)]),
 ("+5V",[(40.8,39.4),(45.7,39.4),(45.7,47.2),(48,47.2),(48,53),(47,53),(47,60),(43,60),(43,54.4),(38.5,54.4),(38.5,53.5),(25.75,53.5),(25.75,58),(23.25,58),(23.25,50.8),(36,50.8),(36,47.4),(40.8,47.4)])]
polys={}
zone("/VBAT_IN",B,[(34.7,6.3),(41.8,6.3),(41.8,13.9),(34.7,13.9)],9,name="VBAT_IN_BOTTOM")
for i,(n,pts) in enumerate(POW): zone(n,F,pts,10+i); polys[n]=polys.get(n,[])+[pts]
TR=[]
def tr(net,pts,w=.25,layer=F):
    for a,c in zip(pts,pts[1:]):
        s=pcbnew.PCB_TRACK(b); s.SetStart(V(*a)); s.SetEnd(V(*c)); s.SetWidth(mm(w)); s.SetLayer(layer); s.SetNet(N(net)); b.Add(s); TR.append((net,a,c,w,layer))
VI=[]
def via(net,x,y,d=.6,h=.3):
    v=pcbnew.PCB_VIA(b); v.SetPosition(V(x,y)); v.SetWidth(mm(d)); v.SetDrill(mm(h)); v.SetNet(N(net)); b.Add(v); VI.append((net,x,y,d))
for x in (35.4,36.6,37.8,39,40.2,41.2):
    for y in (12.1,13.2): via("/VBAT_IN",x,y,.8,.4)
# current sense pair (Kelvin): taken from the inner edges of the shunt pads
tr("/VBAT_IN",[(37.2,15.2),(37.2,17.2),(42.4,17.2),P("U1","8")]); tr("+BATT",[(37.2,20.8),(37.2,18.8),(42.4,18.8),P("U1","1")])
o=P("U1","5"); tr("Net-(R2-Pad1)",[o,P("R2","1")])
r2=P("R2","2"); tr("/CURRENT",[r2,(54.3,15.52),(54.3,21.6)]); via("/CURRENT",54.3,21.6); tr("/CURRENT",[(54.3,21.6),(54.3,31.2)],.25,B); via("/CURRENT",54.3,31.2)
tr("/CURRENT",[(54.3,31.2),(54.3,53.6)]); via("/CURRENT",54.3,53.6)
c3=P("C3","1"); tr("/CURRENT",[(54.3,53.6),(54.3,54.9),(33.8,54.9),(33.1,54.2),(26.38,54.2)],.25,B)
via("/CURRENT",26.38,54.2); tr("/CURRENT",[(26.38,54.2),P("J6","3")]); via("/CURRENT",33.82,54.5); tr("/CURRENT",[(33.82,54.5),c3])
vp=P("U1","6"); tr("+3V3",[P("C4","1"),vp,(46.64,18),(53.3,18),(53.3,21.6)],.3); via("+3V3",53.3,21.6); tr("+3V3",[(53.3,21.6),(53.3,31.2)],.3,B); via("+3V3",53.3,31.2)
tr("+3V3",[(53.3,31.2),(53.3,49.08),P("C14","1"),(51.34,50.55)],.3)
# U1 ground pins together
for n in ("2","3","4"): x,y=P("U1",n); tr("GND",[(x,y),(x,22.35)],.3)
# buck
x1,y1=P("U2","1"); tr("Net-(U2-BOOT)",[(x1,y1),(x1,36.4),(29.0,36.4),(29.25,36.15),(29.25,33.82),P("C8","1")],.3)
tr("Net-(U2-EN)",[P("U2","3"),(21.6,40.14),P("R6","1")]); tr("Net-(U2-EN)",[P("R5","2"),(21.6,40.14)])
tr("Net-(U2-RT{slash}CLK)" if N("Net-(U2-RT{slash}CLK)") else "Net-(U2-RT/CLK)",[P("U2","4"),P("R7","1")])
tr("/COMP",[P("U2","6"),(34.2,40.14),P("R8","1")]); tr("/COMP",[(32.6,40.14),P("C10","1")]); tr("Net-(C9-Pad1)",[P("R8","2"),P("C9","1")])
tr("/FB",[P("U2","5"),(30.7,48)]); tr("/FB",[P("R10","1"),P("R9","2")]); tr("+5V",[P("R9","1"),(36.5,48)],.5)
g=P("U2","7"); tr("GND",[g,(28,g[1])],.5)
# bottom row
tr("+BATT",[(16.5,47),P("R3","1")],.4); tr("/VOLTAGE",[P("R3","2"),P("R4","1"),(21.9,48.51)]); via("/VOLTAGE",21.9,48.51); tr("/VOLTAGE",[(21.9,48.51),(24.4,51.01),(24.4,54.9),(25,55.5),(27.62,55.5)],.25,B); via("/VOLTAGE",27.62,55.5)
tr("/VOLTAGE",[(27.62,55.5),P("J6","4")]); tr("/VOLTAGE",[(27.62,55.5),P("C5","1")])
tr("+5V",[(47.5,50.55),P("U3","1")],.5); tr("+5V",[P("C13","1"),P("U3","3")],.4)
tr("Net-(D3-A)",[P("R11","2"),P("D3","2")])
# ground vias near the parts that need them, then an automatic grid
want=[(28,31.2),(27.2,31.2),(28.8,31.2),(18.4,32.6),(18.4,33.6),(18.4,34.6),(45.2,33),(45.2,34),(45.2,35),(46,33.5),(46,34.5),(30.4,31.2),(31.6,31.2),(32.8,31.2),(34,31.2),(32.8,32.1),(34,32.1),(31.6,32.1),(49.4,40),(49.4,41.2),(49.4,44),(49.4,45.2),
 (53.2,7),(53.2,8),(53.2,9),(50,10.3),(51,10.3),(52,10.3),(50,5.7),(51,5.7),(52,5.7),(12,10),(12,11),(18,10),(18,11),(14,7.3),(15,7.3),(16,7.3),(45.36,22.35),(46.64,22.35),(47.9,22.35),(45.0,14.2),(24.2,17.9)]
pads=[(p.GetNetname(),p) for f in FP.values() for p in f.Pads()]
def inside(x,y,pg):
    r=False
    for (xa,ya),(xb,yb) in zip(pg,pg[1:]+pg[:1]):
        if (ya>y)!=(yb>y) and x<(xb-xa)*(y-ya)/(yb-ya)+xa: r=not r
    return r
def dseg(x,y,a,c):
    dx,dy=c[0]-a[0],c[1]-a[1]; L=dx*dx+dy*dy; q=0 if L==0 else max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/L)); return math.hypot(x-a[0]-q*dx,y-a[1]-q*dy)
def ok(x,y,rad=.3,c=.3):
    if not(1.2<x<W-1.2 and 1.2<y<HT-1.2): return False
    for n,ps in polys.items():
        for pg in ps:
            if inside(x,y,pg) or min(dseg(x,y,a,d) for a,d in zip(pg,pg[1:]+pg[:1]))<rad+c: return False
    for n,p in pads:
        bb=p.GetBoundingBox(); L,T,Rr,Bt=[pcbnew.ToMM(v) for v in(bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())]; px,py=x+OX,y+OY
        if math.hypot(max(L-px,0,px-Rr),max(T-py,0,py-Bt))<rad+.25: return False
    for n,a,d,w,l in TR:
        if n=='GND': continue
        if dseg(x,y,a,d)<rad+w/2+(.25 if n!="GND" else 0): return False
    return all(math.hypot(x-vx,y-vy)>=(rad+vd/2+.3) for _,vx,vy,vd in VI)
sk=[w for w in want if not ok(*w)]
for w in want:
    if ok(*w): via("GND",*w)
n=0; y=2.5
while y<HT:
    x=2.5
    while x<W:
        if ok(x,y) and all(math.hypot(x-vx,y-vy)>2.2 for m,vx,vy,_ in VI if m=="GND"): via("GND",x,y); n+=1
        x+=1.5
    y+=1.5
print("skipped vias",sk,"grid vias",n)
# silkscreen
def txt(s,x,y,size=1,layer=pcbnew.F_SilkS,ang=0,th=None):
    q=pcbnew.PCB_TEXT(b); q.SetText(s); q.SetPosition(V(x,y)); q.SetLayer(layer); q.SetTextSize(VECTOR2I(mm(size),mm(size))); q.SetTextThickness(mm(th or size*.16)); q.SetTextAngleDegrees(ang)
    if layer==pcbnew.B_SilkS: q.SetMirrored(True)
    b.Add(q)
for i,(r,x) in enumerate([("J2",11.2),("J3",60.8),("J4",11.2),("J5",60.8)]):
    y=PL[r][1]; txt("ESC %d"%(i+1),x,y+3.6,1.3); txt("+",x-1.6 if x<30 else x+1.6,y,1.6); txt("-",x-1.6 if x<30 else x+1.6,y+7.2,1.6)
txt("BATTERY 3S-6S",17.5,3.4,1.3); txt("XT60",33.6,4.6,1.2); txt("5V OUT",47.7,60.9,1); txt("+",42.6,58.5,1.2); txt("-",53,58.5,1.2)
txt("FLIGHT",14.6,56.4,1); txt("CONTROLLER",14.6,58,1)
txt("DRONE POWER BOARD",W/2,20,2.4,pcbnew.B_SilkS); txt("Rev A   2026-12",W/2,24,1.5,pcbnew.B_SilkS); txt("3S to 6S LiPo, 5V 3A output",W/2,27,1.5,pcbnew.B_SilkS); txt("Drone project",W/2,30,1.5,pcbnew.B_SilkS)
txt("J6: 1 5V  2 5V  3 CURRENT  4 VOLTAGE  5 GND  6 GND",W/2,49.5,1.1,pcbnew.B_SilkS)
hide={"J1","J2","J3","J4","J5","J6","J7","H1","H2","H3","H4"}
RP=dict(R1=(33.9,18),D1=(47.5,4.2),U1=(50.5,20.1),C4=(43.6,13.4),R2=(51,14.1),C1=(21.6,13),C2=(24.9,18.9),C6=(26.5,31.4),C7=(20.4,31.4),U2=(28,43),C8=(30.4,32.5),D2=(43.2,34.6),L1=(39.5,46.6),C11=(51,40.7),C12=(51,44.6),R5=(19.6,38.4),R6=(19.6,41.2),R7=(23.2,43.8),R8=(34.2,39.2),C9=(34.2,46.4),C10=(32.4,45),R9=(33,49.5),R10=(28.4,46.6),R3=(19.3,45.6),R4=(18.4,49.6),C5=(31.7,55),C3=(36.9,56.9),R11=(40.9,55.2),D3=(40.9,58),U3=(50.2,54),C13=(45.8,52.6),C14=(50,47.6))
for r,f in FP.items():
    f.Value().SetVisible(False); q=f.Reference()
    if r in hide: q.SetVisible(False); continue
    q.SetTextSize(VECTOR2I(mm(.8),mm(.8))); q.SetTextThickness(mm(.13)); q.SetTextAngleDegrees(0); q.SetPosition(V(*RP[r])); q.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
pcbnew.SaveBoard(OUT,b)
b=pcbnew.LoadBoard(OUT); b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(OUT,b)
s=open(OUT,encoding="utf8").read()
m=re.search(r"\n\t\t\(stackup.*?\n\t\t\)",s,re.S)
if m: s=s[:m.start()]+s[m.end():]
if 1:
    s=s.replace("(setup","""(setup
		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.07))
			(layer "dielectric 1" (type "core") (thickness 1.44) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.07))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "ENIG") (dielectric_constraints no))""",1); open(OUT,"w",encoding="utf8",newline="\n").write(s)
