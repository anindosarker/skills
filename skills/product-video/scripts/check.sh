#!/bin/sh
# Usage: check.sh <video.mp4> [length limit in s, default 45]
# Prints the numbers of a finished video and fails when one is out of range.
#   LUFS  loudness target (default -16, pass within 0.5)
#   PEAK  true peak ceiling in dBFS (default -1.5; the mix is made to -2, the AAC encode adds a little)
F=$1; LIMIT=${2:-45}; LUFS=${LUFS:--16}; PEAK=${PEAK:--1.5}
[ -f "$F" ] || { echo "usage: check.sh <video.mp4> [limit s]" >&2; exit 2; }
v=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames -of csv=p=0 "$F")
au=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels -of csv=p=0 "$F")
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$F")
l=$(ffmpeg -hide_banner -nostats -i "$F" -af ebur128=peak=true -f null - 2>&1 | sed -n '/Summary:/,$p')
i=$(echo "$l" | awk '/I:/ {print $2}' | tail -1)
tp=$(echo "$l" | awk '/Peak:/ {print $2}' | tail -1)
echo "video: $v (codec, width, height, frame rate, frames)"
echo "audio: ${au:-none} (codec, sample rate, channels)"
echo "length: $dur s (limit $LIMIT)"
echo "loudness: $i LUFS (target $LUFS), true peak $tp dBFS (ceiling $PEAK)"
bad=0
[ -n "$au" ] || { echo "FAIL: no audio stream"; bad=1; }
awk "BEGIN{exit !($dur > $LIMIT)}" && { echo "FAIL: longer than the limit"; bad=1; }
[ -n "$i" ] && [ -n "$tp" ] || { echo "FAIL: loudness was not measured"; bad=1; }
[ -n "$i" ] && awk "BEGIN{d=$i-($LUFS); exit !(d > 0.5 || d < -0.5)}" && { echo "FAIL: loudness is off the target"; bad=1; }
[ -n "$tp" ] && awk "BEGIN{exit !($tp > $PEAK)}" && { echo "FAIL: true peak is over the ceiling"; bad=1; }
[ $bad -eq 0 ] && echo "OK"
exit $bad
