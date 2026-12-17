"""Mux the captured ICON2 output and package the guest source."""
from array import array
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
build = root / "build"
dist = root / "dist"
name = "WRBG-The-Pipe-Says-Who-Hero-Band"
video = dist / (name + "-Demo.mp4")
disk = dist / (name + ".img")

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def amplitude(data):
    pcm = array("f")
    pcm.frombytes(data)
    return max(map(abs, pcm))

receipt = (build / "receipt.txt").read_text()
controls = (build / "controls.txt").read_text()
assert "ticks=3304/3304 passes=1 notes=535 underruns=0" in receipt
assert "alarms=1 joined=1 faults=0 control=0" in receipt
assert "play=1/1 mute=2 seek=1 reset=1" in controls
assert "underruns=0" in controls and "joined=1 faults=0 control=0" in controls
assert digest(disk) in (build / "verified-disk.txt").read_text()
subprocess.run(["ffmpeg","-v","error","-y","-i",str(build/"picture.mp4"),
    "-f","f32le","-ar","22050","-ac","1","-i",str(build/"speaker.f32"),
    "-map","0:v","-map","1:a","-c:v","copy","-af","volume=4","-c:a","aac",
    "-b:a","96k","-movflags","+faststart","-shortest",str(video)],check=True)
decoded = subprocess.check_output(["ffmpeg","-v","error","-i",str(video),
    "-map","0:a","-f","f32le","-ac","1","-"])
stats = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries",
    "stream=codec_name,width,height,nb_frames,sample_rate,duration","-of","json",str(video)]))
report = dict(machine="ICON2 Video card, node 24, SSW 4.10.05 / QNX 2.05b",
    guest=receipt.splitlines(), controls=controls.splitlines(), streams=stats["streams"],
    chorus_comparison=json.loads((dist/"choruses/comparison.json").read_text()),
    dac_status=(build/"levels.txt").read_text().splitlines(),
    native_rate_hz=12500, registers=json.loads((build/"registers.json").read_text()),
    harmony_sha256=digest(build/"harmony"), bass_sha256=digest(build/"bass"), native_score_sha256=digest(build/"score"), disk_sha256=digest(disk),
    capture_sha256=digest(video), raw_peak=amplitude((build/"speaker.f32").read_bytes()),
    capture_gain=4, decoded_peak=amplitude(decoded))
assert report["decoded_peak"] < 1 and stats["streams"][0]["nb_frames"]=="2520"
(build/"verification.json").write_text(json.dumps(report,indent=2)+"\n")
with ZipFile(dist/(name+"-Source.zip"),"w",ZIP_DEFLATED) as archive:
    paths = [dist/"choruses/comparison.json",*root.glob("*.py"),*root.glob("*.mjs"),root/"README.md",root/"requirements.txt"]
    for folder in ("recorder","qnx","assets","licenses"):
        paths.extend(p for p in (root/folder).rglob("*") if p.is_file() and "target" not in p.parts)
    for f in ("score","score.h","register-trio.mid","hero-band.mid","kit","kit.h","rhythm","rhythm.json","hero-fixtures.json","registers.json","tables.h","harmony","bass","synth.h","voice1","voice2","voice.h","alarm.lpcframes","alarm","alarm.h","receipt.txt",
              "controls.txt","verification.json","native-link.txt","verified-disk.txt","levels.txt"):
        paths.append(build/f)
    for path in paths:
        archive.write(path,path.relative_to(root))
print(json.dumps(report,indent=2))
