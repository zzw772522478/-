"""Exercise the full bot entry point on four zones and a non-marker spawn."""
from pathlib import Path
import subprocess
from match import pack

HERE=Path(__file__).resolve().parent

def check(seat,pos):
    terrain=['.'*41]*41
    zones=[((10,15),[(10,15)]),((12,15),[(12,15)]),((14,15),[(14,15)]),
           ((19,20),[(19,20),(20,20),(21,20),(22,20)])]
    calibration=[(4,4),(36,36)]
    parts=[seat,600,'four-zone-test',*terrain,*calibration[0],*calibration[1],len(zones)]
    for (x,y),cells in zones:
        parts.extend([x,y,len(cells)])
        for cell in cells:parts.extend(cell)
    positions=[(36,36,'D'),(36,36,'D')]
    positions[seat]=(19,20,'R')
    commands=[119]
    for i,(x,y,d) in enumerate(positions):commands.extend([x,y,i,0,1,d])
    commands.extend([9,9,0,0,0,0,0,0,'forecast',-1,0,3,1,*pos,*terrain,*terrain])
    result=subprocess.run([str(HERE/'build'/'f15_dynamic_wire.exe')],
                input=pack(parts)+pack(commands),capture_output=True,check=True)
    lines=result.stdout.decode().splitlines()
    assert len(lines)==2 and lines[0]=='ready' and lines[1] in ('119 U','119 D','119 L','119 R'),lines
    if pos!=( -1,-1):assert lines[1]=='119 R',lines
    return lines[1]

if __name__=='__main__':
    for seat in (0,1):
        print(seat,check(seat,(21,20)),check(seat,(-1,-1)))
