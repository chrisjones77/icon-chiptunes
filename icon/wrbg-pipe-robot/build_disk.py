"""Install and read back the new score on a separate copy of the Hero band disk."""
from pathlib import Path
import shutil, subprocess
ROOT = Path(__file__).resolve().parent
base = next(ROOT.with_name("wrbg-pipe-suno").glob("dist/*.img"))
disk = ROOT/"dist/WRBG-Pipe-Robot-Band.img"
if disk.exists():
    raise FileExistsError(disk)
shutil.copyfile(base,disk)
def cmd(*args):
    return subprocess.check_output([ROOT.parents[1]/"target/release/icon-cli","disk",disk,*args],text=True)
for name in ("pipe","kit","title","rwaves","rnoise","rframes1","rframes2"):
    source = ROOT/"build"/name
    cmd("put",source,"/pipe/"+name,*(["--replace"] if name in ("pipe","kit") else []))
    cmd("chmod","/pipe/"+name,*((["rwaem","r--e-","r--e-"] if name=="pipe" else ["rwa-m","r----","r----"])))
    check = ROOT/"build"/(name+".readback")
    cmd("get","/pipe/"+name,check)
    assert check.read_bytes()==source.read_bytes()
report = cmd("check")
assert "; clean" in report
print(report)
