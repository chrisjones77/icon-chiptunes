"""Read an 8 x 4 take without changing earlier releases."""
import sys,json,struct
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root))
from plant import render as plant
wall=plant.wall
base=plant.base=wall.wall=root/'build/grid'
cap=plant.cap=wall.cap=wall.band.cap=base/'stage/build/capture'
roles=wall.band.roles
ids=[r['node'] for r in roles]+list(range(26,32))
cells=[8,16,9,17,13,21,14,22,15,23,10,11,12,18,19,20]
intro=24
if __name__=='__main__':
    first,tiles=wall.verify()
    plant.levels()
    wall.band.audio(first)
