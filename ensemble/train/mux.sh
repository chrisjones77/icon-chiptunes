set -eu
c=build/${1:-train}/stage/build/capture
ffmpeg -loglevel error -y -i "$c/display.mp4" -i "$c/Pipe-Ten.wav" -filter_complex '[0:v]drawgrid=w=320:h=240:t=3:color=0x01070f,drawbox=x=0:y=0:w=iw:h=ih:t=3:color=0x01070f[v];[1:a]adelay=24000:all=1[a]' -map '[v]' -map '[a]' -c:v libx264 -crf 13 -preset veryfast -pix_fmt yuv420p -movflags +faststart -c:a aac -ar 44100 -b:a 192k "$c/Pipe-${2:-Train}.mp4"
