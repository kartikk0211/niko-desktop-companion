Niko's local animation library

The .vrma files in this folder are loaded locally by the avatar page. The seven
VRoid Project clips and the Monitoring dance are all enabled for idle playback.
The Monitoring dance has a higher chance of being chosen. Automatic clips start
only while Niko is idle and quiet; an automatic clip fades out if she starts
speaking. Earlier clips such as Greeting and Shoot are included in that rotation.

The Monitoring dance was converted from dance.vmd. face.vmd was adapted to
Niko's available happy, angry, sad, surprised, and blink expressions. The
original mouth shapes were left out so she does not silently mouth song words.
camera.vmd is kept with the local source files, but it does not control the
desktop avatar's camera.

Keep these downloaded motion files for your own local use. Do not redistribute
them. The source terms are saved in VRMA_MotionPack_LICENSE.txt and
monitoring_original/MOTION_TERMS.txt.

To add another compatible .vrma clip:
1. Copy the .vrma file into this folder.
2. Add an entry to manifest.json with a unique id, label, file, mood, and auto.
3. Set auto to true for occasional autonomous use, or false for manual-only use.
   autoWeight is optional; a higher number makes Niko choose that clip more often.
4. Restart Niko. Then type /pose your_id to play it on demand. Use the id
   exactly as written in the manifest; underscores are fine.

Example manifest entry:
  { "id": "dance_01", "label": "Dance", "file": "dance.vrma", "mood": "happy", "auto": true, "autoWeight": 2 }

Manual commands for the included clips:
  /pose show full body
  /pose greeting
  /pose peace sign
  /pose shoot
  /pose spin
  /pose model pose
  /pose squat

Manual playback still works for every listed clip. Automatic clips rotate while
Niko is standing, idle, and not speaking.
