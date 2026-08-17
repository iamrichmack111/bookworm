#!/usr/bin/env python3
import argparse, collections, json, math, re, shutil, struct, subprocess, tempfile, wave
from pathlib import Path
VOWELS={"IY":(300,2300,3000),"IH":(400,2000,2600),"EH":(500,1900,2500),"AE":(700,1700,2400),"AA":(730,1100,2450),"AO":(570,840,2410),"UH":(440,1020,2240),"UW":(300,870,2240),"AH":(640,1200,2400),"ER":(490,1350,1690),"EY":(500,1900,2500),"AY":(600,1400,2400),"OW":(500,900,2400),"AW":(650,1200,2400),"OY":(550,1000,2400)}
DURATION={k:(1.2 if k in {'IY','UW','EY','OW'} else 1.25 if k in {'AY','AW','OY'} else 1.0) for k in VOWELS}
STOP=set('the a an and or but of in to for on with as by at from that this these those is are was were be been being it its which who what where why how have has had do does did would could should can may might must will shall however because chapter they their them there when other into then thus same also such'.split())
def words(t): return re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?",t.lower())
def sents(t): return [x.strip() for x in re.findall(r'(?s)[^.!?]+[.!?]?',t) if x.strip()]
def cmu():
 import cmudict; return cmudict.dict()
def is_document_noise(word):
 w = word.lower()

 # Common extraction / document artifacts.
 if w in {
  "ff", "www", "ebook", "ebooks",
  "gutenberg"
 }:
  return True

 # Standalone Roman numerals commonly produced by headings/page labels.
 if re.fullmatch(r"[ivxlcdm]+", w):
  return True

 # Extremely short consonant-only extraction artifacts.
 if len(w) <= 2 and not re.search(r"[aeiouy]", w):
  return True

 return False

def estimate_syllables(word):
 # Conservative orthographic fallback for words missing from the
 # pronunciation dictionary. Used for rhythm only, never for formants/stress.
 w = re.sub(r"[^a-z]", "", word.lower())
 if not w:
  return 0
 if len(w) <= 3:
  return 1

 # Common silent-e handling.
 if w.endswith("e") and not w.endswith(("le", "ye")):
  w = w[:-1]

 groups = re.findall(r"[aeiouy]+", w)
 count = len(groups)

 # A consonant + le ending commonly contributes a syllable:
 # table, little, circle, etc.
 if re.search(r"[^aeiouy]le$", word.lower()):
  count += 1

 return max(1, count)

def analyze(tokens,d,wpm):
 weighted=[0.,0.,0.]
 tw=0.
 vowels=0
 known_syll=0
 estimated_syll=0
 stress=0
 recognized=0
 estimated_words=0
 noise_words=0

 for w in tokens:
  ps=d.get(w)

  if not ps:
   if is_document_noise(w):
    noise_words+=1
    continue
   estimated_words+=1
   estimated_syll+=estimate_syllables(w)
   continue

  recognized+=1

  for p in ps[0]:
   if re.search(r'\d',p):
    known_syll+=1

   if p.endswith('1'):
    stress+=1

   q=re.sub(r'\d','',p)

   if q in VOWELS:
    vowels+=1
    wt=DURATION[q]
    tw+=wt

    for i,f in enumerate(VOWELS[q]):
     weighted[i]+=f*wt

 total_syll=known_syll+estimated_syll
 dur=len(tokens)/wpm*60 if tokens else 0

 return dict(
  f1=weighted[0]/tw if tw else 0,
  f2=weighted[1]/tw if tw else 0,
  f3=weighted[2]/tw if tw else 0,
  vowels=vowels,
  coverage=recognized/len(tokens)*100 if tokens else 0,
  recognized_words=recognized,
  estimated_words=estimated_words,
  excluded_noise_words=noise_words,
  known_syllables=known_syll,
  estimated_syllables=estimated_syll,
  total_syllables=total_syll,
  rhythm_words=recognized+estimated_words,
  stresses=stress,
  word_hz=len(tokens)/dur if dur else 0,
  syllable_hz=total_syll/dur if dur else 0,

  # Stress rate is deliberately based on known pronunciations only.
  # Do not fabricate lexical stress for fallback words.
  stress_hz=stress/dur if dur else 0,

  # Confidence-aware intrinsic metrics.
  syllables_per_word=total_syll/(recognized+estimated_words) if (recognized+estimated_words) else 0,
  known_stresses_per_recognized_word=stress/recognized if recognized else 0,
  stress_per_known_syllable=stress/known_syll if known_syll else 0,
 )

def band(f):
 return 'delta' if .5<=f<4 else 'theta' if f<8 else 'alpha' if f<13 else 'beta' if f<30 else 'gamma' if f<=100 else 'outside conventional EEG bands'
def tone(wavpath,f1,f2,f3,stress_hz,syllable_hz,seconds,rate=44100,f0=120.0):
 # Bookworm phonetic sonification.
 #
 # Scientific interpretation:
 #   f0 = fixed reference glottal-source fundamental; NOT derived from the book.
 #   F1/F2/F3 = document-derived modeled vowel-resonance centroids.
 #   syllable_hz = performance envelope derived from syllabic density + chosen WPM.
 #   stress_hz = performance accent rhythm derived from known primary stresses + WPM.
 #
 # This is a sonification of measured/modelled document properties, not reconstructed speech.

 # Approximate resonance bandwidths in Hz.
 bandwidths=(80.0,100.0,140.0)
 formants=(f1,f2,f3)

 # Harmonic source extending beyond F3.
 max_harmonic=max(1,int((f3+600)/f0))

 # Precompute harmonic weights using a simple source rolloff multiplied by
 # three Lorentzian resonance responses centered on F1/F2/F3.
 harmonics=[]
 for h in range(1,max_harmonic+1):
  freq=h*f0

  # Harmonic source rolloff.
  source=1.0/h

  # Parallel formant resonance contribution.
  resonance=0.0
  for fc,bw in zip(formants,bandwidths):
   resonance += 1.0/(1.0+((freq-fc)/(bw/2.0))**2)

  amp=source*resonance
  harmonics.append((freq,amp))

 # Normalize spectral weights.
 peak=max((a for _,a in harmonics),default=1.0)
 if peak:
  harmonics=[(f,a/peak) for f,a in harmonics]

 with wave.open(str(wavpath),'w') as w:
  w.setparams((1,2,rate,0,'NONE','not compressed'))
  frames=bytearray()

  for i in range(int(rate*seconds)):
   t=i/rate

   # Syllable-scale amplitude envelope.
   syll_env=0.72+0.20*math.sin(2*math.pi*syllable_hz*t)

   # Gentler stress-scale accent envelope.
   stress_env=0.88+0.12*math.sin(2*math.pi*stress_hz*t)

   sample=0.0
   for freq,amp in harmonics:
    sample += amp*math.sin(2*math.pi*freq*t)

   sample *= syll_env*stress_env

   # Conservative output scaling.
   value=max(-32767,min(32767,int(5000*sample)))
   frames+=struct.pack('<h',value)

  w.writeframes(frames)
def lexical_signature(tokens, sentences, long_length=8, mattr_window=100):
 if not tokens:
  return dict(
   mean_word_length=0,
   mean_sentence_length=0,
   long_word_pct=0,
   unique_words=0,
   unique_word_pct=0,
   hapax_words=0,
   hapax_pct=0,
   mattr=0,
   question_density=0,
  )

 counts=collections.Counter(tokens)
 total=len(tokens)
 unique=len(counts)
 hapax=sum(1 for n in counts.values() if n==1)
 long_words=sum(1 for w in tokens if len(w)>=long_length)

 mean_word_length=sum(len(w) for w in tokens)/total
 mean_sentence_length=total/len(sentences) if sentences else 0

 # Raw TTR-style percentage. Useful descriptively, but sensitive to
 # document length and therefore not our primary comparison metric.
 unique_word_pct=unique/total*100
 hapax_pct=hapax/unique*100 if unique else 0

 # Moving-Average Type-Token Ratio.
 # Fixed windows reduce the document-length bias of ordinary TTR.
 window=min(mattr_window,total)

 if total<=window:
  mattr=unique/total
 else:
  first=collections.Counter(tokens[:window])
  unique_window=len(first)
  running=float(unique_window)

  for i in range(window,total):
   outgoing=tokens[i-window]
   incoming=tokens[i]

   first[outgoing]-=1
   if first[outgoing]==0:
    del first[outgoing]
    unique_window-=1

   if incoming not in first:
    unique_window+=1

   first[incoming]+=1
   running+=unique_window

  windows=total-window+1
  mattr=(running/windows)/window

 questions=sum(1 for x in sentences if x.endswith("?"))
 question_density=questions/len(sentences)*100 if sentences else 0

 return dict(
  mean_word_length=mean_word_length,
  mean_sentence_length=mean_sentence_length,
  long_word_pct=long_words/total*100,
  unique_words=unique,
  unique_word_pct=unique_word_pct,
  hapax_words=hapax,
  hapax_pct=hapax_pct,
  mattr=mattr,
  mattr_window=window,
  question_density=question_density,
 )


def musical_note(freq):
 # Nearest equal-tempered note, A4 = 440 Hz.
 # This is a frequency reference only: F1 is a formant, not musical pitch.
 if not freq or freq <= 0:
  return "N/A", 0.0
 midi=round(69 + 12*math.log2(freq/440.0))
 names=["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]
 name=names[midi%12] + str(midi//12-1)
 ref=440.0 * (2**((midi-69)/12))
 return name,ref

def rhythm_profile(syllable_hz,stress_hz):
 return f"{band(syllable_hz).upper()}/{band(stress_hz).upper()}"

def explain_profile(ac,wpm):
 note,note_hz=musical_note(ac["f1"])
 syll_band=band(ac["syllable_hz"]).upper()
 stress_band=band(ac["stress_hz"]).upper()

 print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
 print("📖 WHAT THIS TEXT SOUNDS LIKE")
 print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

 print("\n🥁 Reading Rhythm")
 print(f"At {wpm:g} words per minute:")
 print(f"  • about {ac['syllable_hz']:.2f} syllables pass each second")
 print(f"  • about {ac['stress_hz']:.2f} strong syllables land each second")
 print()
 print(f"Rhythm label: {syll_band}/{stress_band}")
 print()
 print("In simple terms:")
 if syll_band == "THETA" and stress_band == "DELTA":
  print("The smaller syllables move at a fairly quick, steady pace,")
  print("while stronger syllables create a slower beat underneath.")
 elif syll_band == "DELTA" and stress_band == "DELTA":
  print("Both the syllable flow and the stronger beats move at a")
  print("relatively slow measured pace.")
 else:
  print("The two labels describe the faster syllable rhythm and")
  print("the slower strong-syllable rhythm.")

 print("\n🎵 Vowel Fingerprint")
 print(f"F1: {ac['f1']:.1f} Hz")
 print(f"F2: {ac['f2']:.1f} Hz")
 print(f"F3: {ac['f3']:.1f} Hz")
 print(f"Nearest F1 musical reference: {note} ({note_hz:.1f} Hz)")
 print()
 print("This is like a sound fingerprint made from the vowel sounds")
 print("used throughout the text. The musical note is only a handy")
 print("frequency reference — the book itself is not literally in that key.")

 print("\n🧠 About the DELTA / THETA names")
 print(f"{ac['syllable_hz']:.2f} Hz falls inside the range commonly called {syll_band}.")
 print(f"{ac['stress_hz']:.2f} Hz falls inside the range commonly called {stress_band}.")
 print()
 print("Those same frequency names are also used in EEG research,")
 print("but Bookworm is measuring the TEXT, not your brain.")
 print("It does not claim that reading the book creates those brain waves.")

 print("\n🔬 Confidence")
 print(f"Pronunciation coverage: {ac['coverage']:.1f}%")
 print(f"Bookworm directly recognized {ac['recognized_words']:,} word pronunciations.")
 print(f"It estimated pronunciations for {ac['estimated_words']:,} words.")
 print()
 print("Higher pronunciation coverage means the rhythm and vowel")
 print("fingerprint rely less on estimation.")

 print("\n🎧 Bottom Line")
 print(
  f"This text has a {syll_band}/{stress_band} reading rhythm, "
  f"an F1 vowel center near {note}, and "
  f"{ac['coverage']:.1f}% pronunciation coverage."
 )
 print("Think of it as the text's estimated spoken fingerprint.")
 print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")


def main():
 p=argparse.ArgumentParser(description='Bookworm v0.4 text, vocabulary, question, phonetic and sonification analyzer')
 p.add_argument('file'); p.add_argument('--top',type=int,default=20); p.add_argument('--wpm',type=float,default=150); p.add_argument('--vocab-min-length',type=int,default=8); p.add_argument('--audio',action='store_true'); p.add_argument('--mp3'); p.add_argument('--seconds',type=float,default=10); p.add_argument('--json',action='store_true'); p.add_argument('--explain',action='store_true',help='Explain acoustic and rhythm results in plain English'); a=p.parse_args()
 path=Path(a.file); text=path.read_text(errors='ignore'); tok=words(text); ss=sents(text); d=cmu(); ac=analyze(tok,d,a.wpm); lx=lexical_signature(tok,ss,a.vocab_min_length); c=collections.Counter(tok)
 content=[x for x in c.most_common() if x[0] not in STOP and len(x[0])>=4][:a.top]
 repeated=[x for x in c.items() if len(x[0])>=a.vocab_min_length and x[1]>1]; repeated.sort(key=lambda x:(-x[1],x[0]))
 singular=sorted(w for w,n in c.items() if n==1 and len(w)>=a.vocab_min_length)
 questions=[]; seen=set()
 for s in ss:
  if s.endswith('?') and s not in seen: seen.add(s); questions.append(s)
 outmp3=Path(a.mp3) if a.mp3 else path.with_name(path.stem+'-bookworm.mp3')
 if a.audio or a.mp3:
  if not shutil.which('ffmpeg'): raise SystemExit('MP3 export requires ffmpeg. Install ffmpeg and rerun.')
  with tempfile.TemporaryDirectory() as td:
   wav=Path(td)/'tone.wav'; tone(wav,ac['f1'],ac['f2'],ac['f3'],ac['stress_hz'],ac['syllable_hz'],a.seconds)
   subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(wav),'-codec:a','libmp3lame','-q:a','2',str(outmp3)],check=True)
 note_name,note_hz=musical_note(ac['f1'])
 result={'source':str(path),'words':len(tok),'sentences':len(ss),'top_content_words':content,'questions':questions,'vocabulary':{'repeated_long_words':repeated,'singular_long_words':singular},'lexical':lx,'acoustic':ac,'sonification':{'f1_hz':ac['f1'],'f2_hz':ac['f2'],'f3_hz':ac['f3'],'f1_reference_note':note_name,'f1_reference_note_hz':note_hz,'syllable_hz':ac['syllable_hz'],'stress_hz':ac['stress_hz'],'syllable_band':band(ac['syllable_hz']),'stress_band':band(ac['stress_hz']),'rhythm_profile':rhythm_profile(ac['syllable_hz'],ac['stress_hz']),'mp3':str(outmp3) if (a.audio or a.mp3) else None}}
 if a.json: print(json.dumps(result,indent=2)); return
 print(f'\n📚 BOOKWORM v0.4\n📄 Source: {path}\n🔤 Words: {len(tok):,}\n📝 Sentences: {len(ss):,}')
 print('\n🔥 Top Content Words'); [print(f'{i:>2}) {w:<20} {n}') for i,(w,n) in enumerate(content,1)]
 print(f'\n📖 Vocabulary: {len(repeated):,} repeated long words; {len(singular):,} singular long words (≥{a.vocab_min_length} letters)')
 print(f'❓ Questions extracted: {len(questions):,}')

 print("\n📝 Lexical Signature")
 print(f"Mean word length:       {lx['mean_word_length']:.2f} letters")
 print(f"Mean sentence length:   {lx['mean_sentence_length']:.2f} words")
 print(f"Long words (≥{a.vocab_min_length}):      {lx['long_word_pct']:.2f}%")
 print(f"Unique word forms:      {lx['unique_words']:,}")
 print(f"Raw unique-word ratio:  {lx['unique_word_pct']:.2f}%")
 print(f"Hapax vocabulary:       {lx['hapax_pct']:.2f}%")
 print(f"MATTR-{lx['mattr_window']}:              {lx['mattr']:.3f}")
 print(f"Question density:       {lx['question_density']:.2f}%")
 print(f"\n🔬 Pronunciation Analysis")
 print(f"Known pronunciations:       {ac['coverage']:.1f}%")
 print(f"Words recognized:           {ac['recognized_words']:,}")
 print(f"Words requiring estimate:   {ac['estimated_words']:,}")
 print(f"Estimated syllables added:  {ac['estimated_syllables']:,}")
 print(f"Document noise excluded:    {ac['excluded_noise_words']:,}")

 print(f"\n🎶 Estimated Acoustic Profile")
 print(f"F1 centroid: {ac['f1']:.1f} Hz")
 print(f"F2 centroid: {ac['f2']:.1f} Hz")
 print(f"F3 centroid: {ac['f3']:.1f} Hz")
 print(f"Vowels analyzed: {ac['vowels']:,}")
 print(f"Acoustic pronunciation coverage: {ac['coverage']:.1f}%")
 print(f"\n🥁 Estimated Reading Rhythm @ {a.wpm:g} WPM")
 print(f"Word rate:       {ac['word_hz']:.2f} Hz")
 print(f"Syllable rate:   {ac['syllable_hz']:.2f} Hz")
 print(f"Stress rate:     {ac['stress_hz']:.2f} Hz")

 syllables_per_word = ac['syllables_per_word']
 stress_per_word = ac['known_stresses_per_recognized_word']
 stress_per_syllable = ac['stress_per_known_syllable']

 print("\n🧬 Intrinsic Document Rhythm Signature")
 print("(independent of assumed reading speed)")
 print(f"Syllables / word:    {syllables_per_word:.3f}")
 print(f"Known stresses / recognized word: {stress_per_word:.3f}")
 print(f"Stress / known syllable:           {stress_per_syllable:.3f}")
 print(f"Rhythm pronunciation coverage:     {ac['coverage']:.1f}%")

 print("\n🎙 Simulated Performance Signature")
 print(f"Assumed reading rate: {a.wpm:g} WPM")
 print(f"Word rhythm:          {ac['word_hz']:.2f} Hz")
 print(f"Syllable rhythm:      {ac['syllable_hz']:.2f} Hz")
 print(f"Stress rhythm:        {ac['stress_hz']:.2f} Hz")

 print("\n🗣 Speech-Rhythm Context")
 print("Literature syllable reference: ~3–8 Hz")
 print("English stress reference:      ~2 Hz")

 if 3 <= ac['syllable_hz'] <= 8:
  print("Syllable-rate comparison:       within reference range")
 elif ac['syllable_hz'] < 3:
  print("Syllable-rate comparison:       below reference range")
 else:
  print("Syllable-rate comparison:       above reference range")

 stress_delta = ac['stress_hz'] - 2.0
 syllable_center_delta = ac['syllable_hz'] - 4.0

 print(f"Distance from 2 Hz stress ref:  {stress_delta:+.2f} Hz")
 print(f"Distance from 4 Hz syllable ref:{syllable_center_delta:+.2f} Hz")

 print("\n🧠 EEG Frequency-Range Comparison")
 print(f"{ac['syllable_hz']:.2f} Hz numerically overlaps the {band(ac['syllable_hz'])} range.")
 print("This is a frequency comparison only.")
 print("It does not predict or measure a reader's EEG response.")

 note_name,note_hz=musical_note(ac['f1'])
 print("\n🔊 Bookworm Sound & Rhythm Fingerprint")
 print(f"F1 vowel resonance:       {ac['f1']:.1f} Hz")
 print(f"F2 vowel resonance:       {ac['f2']:.1f} Hz")
 print(f"F3 vowel resonance:       {ac['f3']:.1f} Hz")
 print(f"Nearest F1 note reference:{note_name} ({note_hz:.1f} Hz)")
 print(f"Syllable rhythm:          {ac['syllable_hz']:.2f} Hz → {band(ac['syllable_hz']).upper()}")
 print(f"Stress rhythm:            {ac['stress_hz']:.2f} Hz → {band(ac['stress_hz']).upper()}")
 print(f"Combined rhythm profile:  {rhythm_profile(ac['syllable_hz'],ac['stress_hz'])}")
 print(f"Pronunciation coverage:   {ac['coverage']:.1f}%")
 if a.audio or a.mp3: print(f"Generated MP3:            {outmp3}")
 if a.explain: explain_profile(ac,a.wpm)
if __name__=='__main__': main()
