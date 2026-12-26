"""PCM prelab. Run: python pcm_simulation.py /path/to/voice.wav
Optional: --output /path/to/lab06. Requires numpy, scipy, matplotlib.
All outputs are generated from the same normalized mono 48 kHz recording.
"""
from pathlib import Path
import argparse, csv
import numpy as np
from scipy.io import wavfile
from matplotlib import pyplot as plt
from scipy.special import jv

def quantize(x,n):
    scale=2**(n-1)
    codes=np.clip(np.round(x*scale),-scale,scale-1).astype(np.int32)
    return codes,codes/scale

def encode(codes,n):
    u=codes+2**(n-1)
    return ((u[:,None]>>np.arange(n-1,-1,-1))&1).astype(np.uint8).ravel()

def decode(bits,n):
    bits=np.asarray(bits,dtype=np.uint8)
    if bits.ndim!=1 or bits.size%n or np.any(bits>1):
        raise ValueError("Expected a flat binary array with length divisible by n")
    u=bits.reshape(-1,n).astype(np.int32) @ (2**np.arange(n-1,-1,-1))
    return u-2**(n-1)

def sqnr(x,y):
    err=np.mean((x-y)**2)
    return 10*np.log10(np.mean(x*x)/err) if err else np.inf

def save_audio(path,fs,x):
    # Same gain for all listening outputs; no independent normalization.
    wavfile.write(path,fs,np.round(np.clip(x,-1,1)*32767).astype(np.int16))

def plot_style():
    plt.rcParams.update({"figure.dpi":125,"savefig.dpi":160,"font.size":11,
        "axes.grid":True,"grid.alpha":.25,"axes.spines.top":False,
        "axes.spines.right":False,"axes.labelcolor":"#20303a","text.color":"#20303a"})

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("voice",type=Path)
    parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument("--label",default="Input recording")
    args=parser.parse_args()
    root=args.output; img=root/"images"; aud=root/"audio"; code=root/"code"
    for p in (img,aud,code): p.mkdir(parents=True,exist_ok=True)
    fs,x=wavfile.read(args.voice)
    if fs!=48000 or x.ndim!=1: raise ValueError("Use mono 48 kHz WAV.")
    if not 5<=len(x)/fs<=10: raise ValueError("Use a five-to-ten-second recording.")
    x=x.astype(np.float64); peak=np.max(np.abs(x))
    if not np.isfinite(peak) or peak<=0: raise ValueError("Silent or invalid recording.")
    x=x/peak
    save_audio(aud/"voice.wav",fs,x)
    ns=np.arange(2,17); measured=[]
    for n in ns:
        c,xq=quantize(x,int(n))
        # Verify exact inversion for EVERY sample of this recording.
        dec=decode(encode(c,int(n)),int(n))
        assert np.array_equal(c,dec),f"Round-trip failed at n={n}"
        # Also check every possible code word for each n.
        allcodes=np.arange(-2**(n-1),2**(n-1),dtype=np.int32)
        assert np.array_equal(decode(encode(allcodes,int(n)),int(n)),allcodes)
        measured.append(sqnr(x,xq))
        if n in (12,8,6,4,2):
            save_audio(aud/f"voice_{n}.wav",fs,xq)
    c,xq=quantize(x,8); bits=encode(c,8); rng=np.random.default_rng(42)
    rows=[]
    for p in (1e-4,1e-3,1e-2):
        bad=rng.random(bits.shape)<p
        rec=decode(bits^bad.astype(np.uint8),8)/128
        tag={1e-4:"1e-4",1e-3:"1e-3",1e-2:"1e-2"}[p]
        save_audio(aud/f"voice_8_ber_{tag}.wav",fs,rec)
        rows.append((p,int(bad.sum()),len(bits),float(bad.mean()),float(sqnr(x,rec))))
    full=6.02*ns+1.76
    power=np.mean(x*x)
    speech_theory=10*np.log10(power/(2/2.**ns)**2*12)
    with (code/"sqnr_results.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["bits","measured_sqnr_dB","full_scale_sine_theory_dB","power_adjusted_theory_dB"])
        w.writerows(zip(ns,measured,full,speech_theory))
    with (code/"bit_error_results.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["p","flipped_bits","total_bits","realized_BER","output_SQNR_dB"]);w.writerows(rows)
    with (code/"simulation_info.txt").open("w") as f:
        f.write(f"Input: {args.label}\nSample rate: {fs} Hz\nSamples: {len(x)}\nDuration: {len(x)/fs:.6f} s\nNormalized signal power: {power:.9f}\nRound-trip: exact for all samples and possible code words at n=2..16\nRNG: np.random.default_rng(42)\n")
    plot_style()
    fig,ax=plt.subplots(figsize=(8,4.6))
    ax.plot(ns,full,"--",color="#ba8759",lw=2,label="Full-scale sine: 6.02n + 1.76")
    ax.plot(ns,speech_theory,":",color="#508879",lw=2,label="Theory adjusted for input power")
    ax.plot(ns,measured,"o-",color="#20333d",lw=2,ms=4,label="Measured PCM SQNR")
    ax.set(xlabel="Number of bits",ylabel="SQNR (dB)",xticks=ns);ax.legend(loc="upper left",fontsize=9);fig.tight_layout()
    fig.savefig(img/"voice-sqnr.png");plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4.3))
    n=np.arange(2,17);ax.plot(n,6.02*n+1.76,color="#20333d",lw=2)
    pts=np.array([4,6,8,12]);ys=6.02*pts+1.76
    ax.scatter(pts,ys,color="#ba8759",zorder=3)
    for k,y in zip(pts,ys):ax.annotate(f"{y:.2f}",(k,y),xytext=(0,8),textcoords="offset points",ha="center")
    ax.set(xlabel="Number of bits",ylabel="Theoretical SQNR (dB)",xticks=np.arange(2,17,2));fig.tight_layout();fig.savefig(img/"theoretical-sqnr.png");plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4.4))
    # Positive-frequency amplitudes of dominant PWM lines, handout formula.
    f=np.arange(13); a=np.zeros(13); a[0]=.5;a[1]=.25
    a[10]=abs(1+jv(0,np.pi*.5))/np.pi
    for i in range(2,13):
        if i!=10:a[i]=abs(jv(abs(i-10),np.pi*.5))/np.pi
    ax.stem(f,a,linefmt="#20333d",markerfmt="o",basefmt=" ")
    ax.set(xlabel="Frequency (kHz)",ylabel="One-sided line amplitude",xticks=f,ylim=(0,.56));fig.tight_layout();fig.savefig(img/"pwm-spectrum.png");plt.close(fig)
    print("Round-trip passed; normalized power:",power)
    print("SQNR:",list(zip(ns,measured)));print("BER:",rows)

if __name__=="__main__":
    main()
