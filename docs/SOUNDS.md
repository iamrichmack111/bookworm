# Bookworm Sound and Frequency Guide

## Three different frequency concepts

### Formants (hundreds/thousands of Hz)
F1, F2 and F3 are resonant-frequency regions associated with vowel quality. Bookworm estimates them from CMUdict pronunciations and reference English-vowel values. They are not EEG frequencies and are not a recording of the reader.

### Linguistic cadence (roughly a few events per second)
Word, syllable and stress rates describe predicted temporal organization when the document is read at the selected WPM. They change when WPM changes. They are therefore projected performance variables, not immutable frequencies emitted by written text.

### Binaural difference
When different pure-tone frequencies are presented separately to the ears, the listener can perceive beating corresponding to their frequency difference. Bookworm maps the predicted primary-stress rate to this difference. Its stereo signal is therefore a sonification of the model.

## Bookworm synthesis

If a document has F1 = 533.0 Hz, stress = 1.98 Hz, and syllable cadence = 3.40 Hz:

- left carrier = 533.00 Hz
- right carrier = 534.98 Hz
- binaural difference = 1.98 Hz
- amplitude modulation = 3.40 Hz

The final stereo PCM signal is encoded to MP3 with ffmpeg.

## EEG band correspondence

Conventional labels are approximately delta 0.5–4 Hz, theta 4–8 Hz, alpha 8–13 Hz, beta 13–30 Hz and gamma above ~30 Hz. Bookworm only reports a numerical correspondence. A syllable rate of 5 Hz does **not** mean a document causes a 5-Hz/theta brain state.

## 18–19 Hz / infrasound

Infrasound is sound below about 20 Hz. Bookworm may use 18–19 Hz as a literature/context reference, but does not add a fixed 18/19-Hz high-level signal. Producing high sound-pressure levels is unnecessary for Bookworm's analysis and is deliberately outside the program's purpose.

## Binaural-beat evidence

The psychoacoustic binaural-beat phenomenon is established, but the stronger claim that binaural beats reliably entrain EEG activity remains unsettled. A systematic review found contradictory results and substantial methodological heterogeneity.

Research reference:
https://pmc.ncbi.nlm.nih.gov/articles/PMC10198548/

## Why MP3 is last

Bookworm constructs the signal internally as stereo PCM/WAV, then performs one MP3 encoding step. This avoids repeatedly compressing intermediate audio. MP3 is the portable delivery artifact; PCM is the synthesis intermediate.

## Listening

Use normal, comfortable headphone volume for stereo/binaural playback. Higher volume does not make Bookworm's underlying analysis more accurate.
