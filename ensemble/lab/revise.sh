set -eu
uv run --offline --with numpy --with scipy --with pillow python lab/opening.py
cd build/lab/stage/build/capture/review
# Resume the old stream at its next independent keyframe, frame 371.
join_video() {
    source_file="$1"
    border="$2"
    output_file="$3"
    ffmpeg -y -v error -i intro.mp4 -ss 26 -i "../$source_file" -filter_complex "[0:v]${border}[a];[a][1:v]concat=n=2:v=1:a=0[v]" -map '[v]' -frames:v 371 -an -c:v libx264 -preset veryfast -crf 9 -pix_fmt yuv420p head.mp4
    ffmpeg -y -v error -ss 74.2 -i "../$source_file" -an -c:v copy tail.mp4
    printf 'file head.mp4\nfile tail.mp4\n' > parts.txt
    ffmpeg -y -v error -f concat -i parts.txt -c:v copy -movflags +faststart "$output_file"
}
join_video Pipe-Lab.mp4 'drawgrid=w=320:h=240:t=3:color=0x01070f,drawbox=x=0:y=0:w=iw:h=ih:t=3:color=0x01070f' wall.mp4
ffmpeg -y -v error -i wall.mp4 -i ../Pipe-Lab.mp4 -map 0:v -map 1:a -c copy -movflags +faststart Pipe-Lab.mp4
join_video display.mp4 null display.mp4
cd ../../../../../..
uv run --offline --with numpy --with scipy --with pillow python train/mixer.py --lab --review
