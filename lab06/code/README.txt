PCM / PWM prelab — offline PCM simulation
-----------------------------------------
Input: audio/voice_input.wav, the submitted recording converted to 48 kHz mono
and trimmed from 0.5 s to 10.5 s. The audio/voice.wav file is the normalized
version for playback. The other WAV files share the same playback gain.

To reproduce the numeric results and audio files, run from lab06:
  python -m pip install -r code/requirements.txt
  python code/pcm_simulation.py audio/voice_input.wav

The script reproduces the plots, CSV measurements and WAV audio files.
The HTML report contains the results from the included recording.
