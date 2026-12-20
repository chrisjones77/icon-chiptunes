set -eu
b=build/grid
c=$b/stage/build/capture
ffmpeg -loglevel error -y -i "$c/display.mp4" -i "$b/train.mp4" -i "$c/Pipe-Ten.wav" -filter_complex '[0:v]fps=20[base];[base][1:v]overlay=320:720,drawgrid=w=320:h=240:t=4:color=0x01070f,drawbox=x=0:y=0:w=iw:h=ih:t=3:color=0x01070f[v];[2:a]adelay=24000:all=1[a]' -map '[v]' -map '[a]' -c:v libx264 -crf 14 -preset veryfast -pix_fmt yuv420p -movflags +faststart -c:a aac -ar 44100 -b:a 192k "$c/Pipe-Grid.mp4"
