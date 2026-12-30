"""The sound of the film. Dragon voices, war cries, horns and music come from public domain (CC0) recordings, listed in
docs/production/sound-sources.md; storm, fire, wings, explosions and weapons are built here from noise and tones.

Run from the repository root:  python3 blender/scripts/sound_design.py FOLDER RECORDINGS [MUSIC]
RECORDINGS holds the recordings as 48 kHz mono wav files. MUSIC is lament, pursuit or none.
FOLDER holds ev_take.json and ev_fire.json (made by war_events.py). Writes FOLDER/sound.wav (48 kHz stereo) and
FOLDER/stems/*.wav (storm, battle, dragons, fire, jet = Tairn's fire, blasts, score, music, thunder, roars), so that each layer can be balanced later.
Times follow the locked edit through the rhythm in render_war.py.
"""
import ast, json, os, re, sys, wave
import numpy as np

R, FPS, FRAMES = 48000, 24, 386
T = FRAMES / FPS
N = int(R * T)
g = np.random.default_rng(12)
folder, library = sys.argv[1], sys.argv[2]
MUSIC = sys.argv[3] if len(sys.argv) > 3 else "none"
RHYTHM = ast.literal_eval(re.search(r"RHYTHM = (\{.*?\]\})", open("blender/scripts/render_war.py").read(), re.S).group(1))
CLOCK = {}
for shot, keys in RHYTHM.items():
    f, CLOCK[shot] = float(keys[0][0]), []
    while f <= keys[-1][0]:
        CLOCK[shot].append(f)
        a, b = next((p, q) for p, q in zip(keys, keys[1:]) if p[0] <= f <= q[0])
        f += a[1] + (b[1] - a[1]) * (f - a[0]) / (b[0] - a[0])
CUT = len(CLOCK["take"]) / FPS
STEMS = {k: np.zeros((2, N)) for k in ("storm", "battle", "dragons", "fire", "jet", "blasts", "score", "music", "thunder", "roars")}
SEND = {k: np.zeros((2, N)) for k in STEMS}                       # goes to the echo of the valley


def when(shot, f):
    o = CLOCK[shot]
    return np.interp(f, o, range(len(o))) / FPS + (CUT if shot == "fire" else 0)


def noise(n):
    return g.normal(size=n)


def band(x, lo, hi, steep=2):
    """Keeps lo..hi Hz; result has the loudness 1."""
    f = np.fft.rfftfreq(len(x), 1 / R)
    y = np.fft.irfft(np.fft.rfft(x) / (1 + (f / hi) ** (2 * steep)) * (1 - 1 / (1 + (f / lo) ** (2 * steep))), len(x))
    return y / (y.std() + 1e-9)


def colour(x, peaks):
    """Resonances like those of a throat: (Hz, width, strength)."""
    f = np.fft.rfftfreq(len(x), 1 / R)
    y = np.fft.irfft(np.fft.rfft(x) * sum(k / (1 + ((f - c) / w) ** 2) for c, w, k in peaks), len(x))
    return y / (y.std() + 1e-9)


def axis(sec):
    return np.arange(int(sec * R)) / R


def slow(n, hz):
    """Random movement at about hz, between -1 and 1 or so."""
    k = max(4, int(n / R * hz * 2) + 4)
    return np.interp(np.arange(n), np.linspace(0, n, k), g.normal(size=k) * .6)


def swell(q, up, down):
    """Rises for up seconds, then falls away."""
    return np.where(q < up, (q / up) ** 2, np.exp(-(q - up) / down))


def add(stem, x, at, vol, pan=.5, wet=.2, wide=0.0):
    """pan 0 = left, 1 = right. wet: how much the valley echoes it."""
    i, j = int(at * R), 0
    if i < 0:
        i, j = 0, -i
    m = min(len(x) - j, N - i)
    if m <= 0:
        return
    pan = min(.92, max(.08, pan))
    for c, k in enumerate((np.cos(pan * np.pi / 2), np.sin(pan * np.pi / 2))):
        late = int(wide * R * c)                                  # a small delay on one side makes it broad
        y = vol * k * 1.41 * x[j:j + m]
        if late:
            y = np.concatenate([np.zeros(late), y])[:m]
        STEMS[stem][c, i:i + m] += y
        SEND[stem][c, i:i + m] += y * wet


def env(*points):
    return np.interp(np.arange(N) / R, [p[0] for p in points], [p[1] for p in points])


# ---------------------------------------------------------------- building blocks
def boom(size, far):
    """Explosion. size about 1; far 0 = here, 1 = far away (dull, no crack)."""
    q = axis(3.6)
    n = len(q)
    near = 1 - far
    drop = np.sin(2 * np.pi * np.cumsum(30 + 75 * np.exp(-q / .07)) / R) * np.exp(-q / (.38 * size))
    crack = band(noise(n), 900, 12000) * (np.exp(-q / .022) + .35 * np.exp(-q / .11)) * near ** 1.2
    thump = band(noise(n), 45, 260) * np.exp(-q / (.16 * size))
    body = band(noise(n), 90, 500 + 3200 * near) * (np.exp(-q / (.45 * size)) * (1 + .35 * slow(n, 14)))
    tail = band(noise(n), 28, 120) * np.exp(-q / (1.0 * size)) * (1 - np.exp(-q / .08))
    y = 1.3 * drop + 1.9 * crack + 1.2 * thump + 1.0 * body + .45 * tail
    if near > .3:                                                 # stones and earth that rain down
        bits = np.zeros(n)
        at = (g.gamma(2.2, .28, 90) * R).astype(int)
        at = at[at < n]
        bits[at] = g.normal(size=len(at))
        y += near * 1.5 * band(bits, 900, 9000) * np.exp(-q / 1.1) * .35
    return np.tanh(y * 1.3) * np.clip(q / .0015, 0, 1)


def voice(sec, pitch, peaks, rough=.5, breath=.5, wobble=24):
    """A big throat: uneven pulses, a second voice an octave below, resonances, breath, a little overdrive.
    pitch and the resonances are lists over the length of the call; peaks: list of resonance sets that change over time."""
    q = axis(sec)
    n = len(q)
    f = np.interp(q / sec, np.linspace(0, 1, len(pitch)), pitch) * (1 + .035 * slow(n, 9) + rough * .06 * slow(n, 38))
    ph = np.cumsum(f) / R
    saw = lambda p: 2 * (p % 1) - 1
    pulse = saw(ph) ** 3 + .8 * saw(ph / 2 + .2) ** 3 + .5 * saw(ph * 1.013) + rough * .7 * np.sin(2 * np.pi * ph * 1.5)
    pulse *= 1 + rough * .8 * np.sin(2 * np.pi * np.cumsum(wobble * (1 + .4 * slow(n, 6))) / R)       # rattle in the throat
    air = band(noise(n), 250, 5200) * (1 + .5 * np.sin(2 * np.pi * ph))
    x = pulse / pulse.std() + breath * air
    parts, step = [], len(peaks)
    k = np.linspace(0, step - 1, n)
    y = np.zeros(n)
    for i, p in enumerate(peaks):
        y += colour(x, p) * np.clip(1 - np.abs(k - i), 0, 1)
    low = np.sin(2 * np.pi * ph / 2) * .5
    return np.tanh((y + low) * .9)


def drift(n, hz, rough=.75):
    """Movement without a beat: slow surges with ever smaller, faster ones on top, like flames."""
    y = sum(rough ** k * slow(n, hz * 2.1 ** k) for k in range(5))
    return y / y.std()


def smooth(x, sec):
    w = np.hanning(int(sec * R) | 1)
    return np.convolve(np.pad(x, len(w) // 2, "edge"), w / w.sum(), "valid")[:len(x)]


def recording(name):
    with wave.open(f"{library}/{name}.wav") as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
        return x.reshape(-1, w.getnchannels()).T


def played(name, start, sec, speed):
    """A piece of a recording. Played slower it sounds deeper and lasts longer: the animal grows. Starts exactly where the call starts."""
    x = recording(name)[0][int(start * R):int((start + sec) * R)]
    k = np.arange(0, len(x) - 1, speed)
    x = np.interp(k, np.arange(len(x)), x)
    x = band(x, 60, 15000 * min(1, speed))
    e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, "same"))
    x = x[max(0, int(np.argmax(e > .22 * e.max())) - 960):]
    x = x * np.clip(np.arange(len(x)) / (.012 * R), 0, 1)
    e = np.sqrt(np.convolve(x ** 2, np.ones(4800) / 4800, "same"))
    x = x / (e + .25 * e.max()) ** .33                            # evens out loud and soft parts, so the call carries to its end
    return x / x.std()


LION = [("lion_a", .25, 1.7), ("lion_a", 4.95, 1.7), ("lion_a", 8.4, 1.6), ("lion_a", 11.35, 1.7)]
MOAN = [("lion_c", 10.8, 2.1), ("lion_c", 13.5, 1.8), ("lion_b", 11.4, 1.6), ("lion_b", 13.9, 1.6)]
BEAR = [("bear", 3.25, 2.5), ("bear", .3, 1.6), ("bear", 6.9, 2.1)]
TRUNK = [("eletig", 12.7, 2.2), ("eletig", 8.0, 1.6), ("eletig", 24.0, 1.8), ("eletig", 57.0, 1.7)]
TROLL = [("troll_roars", 3.55, 1.3), ("troll_roars", 1.8, 1.2), ("troll_roars", 9.35, 1.1), ("troll_roars", 7.0, 1.8)]
turn = 0


def roar(sec, pitch, near=1.0, wild=.5):
    """A dragon's roar from layered animals: a lion as the body, a tiger or bear for the tear in the throat, an elephant for the cry on top.
    pitch (Hz) only tells how large the dragon is: Tairn is the deepest. near: 1 = in front of us, 0 = far away. wild: strength of the cry."""
    global turn
    top = max(pitch)
    i, turn = turn, turn + 1
    if top <= 105:                                                # Tairn
        parts = [(LION[(3, 0, 2)[i % 3]], .60, 1.0, 0), (("tigercreature", .35, 3.9), .80, .55, .02), (BEAR[0], .62, .50, .05), (TRUNK[i % 2], .50, .80 * wild + .25, .10)]
    else:
        size = (120 / top) ** .35                                 # the smaller the dragon, the faster its recordings play
        parts = [((LION, TROLL)[i % 2][i // 2 % 4], .80 / size, 1.0, 0), (BEAR[i % 3], .78 / size, .45, .03), (MOAN[i % 4], .92 / size, .35, .02), (TRUNK[(i + 1) % 4], .66 / size, .85 * wild, .07)]
    n = int(sec * R)
    y = np.zeros(n)
    for (name, start, long), speed, v, late in parts:
        x = played(name, start, long, speed * g.uniform(.97, 1.03))
        j = int(late * R)
        x = x[:n - j]
        y[j:j + len(x)] += v * x * np.clip((len(x) - np.arange(len(x))) / (.35 * R), 0, 1)
    k = np.arange(n) / n
    y = y / y.std() * np.interp(k, [0, .04, .12, .55, .8, 1], [.6, 1, 1, .9, .5, 0])
    f = np.fft.rfftfreq(n, 1 / R)                                 # slowed recordings lose their edge: bring teeth and breath back
    y = np.fft.irfft(np.fft.rfft(y) * (.55 + 1.9 / (1 + (750 / np.maximum(f, 1)) ** 2.2)) / (1 + (90 / np.maximum(f, 1)) ** 2) ** .5, n)
    y = np.tanh(y / y[:int(.6 * n)].std() * .85)
    return y * .62 if near > .8 else band(y, 60, 1800 + 4000 * near, 1) * .5


def shaped(x, up, down):
    q = np.arange(len(x)) / R
    return x * np.clip(q / up, 0, 1) ** 1.5 * np.clip((len(x) / R - q) / down, 0, 1) ** 1.4


THROAT = [[(140, 60, 1), (330, 90, .8), (760, 160, .35), (1900, 500, .12)], [(210, 80, 1), (560, 140, .9), (1150, 260, .5), (2700, 700, .22)], [(120, 60, 1), (280, 90, .7), (640, 160, .25), (1500, 500, .08)]]
BRIGHT = [(230, 90, 1), (620, 170, 1), (1350, 300, .75), (2600, 600, .42), (4000, 900, .18)]
SCREAM = [[(700, 200, 1), (1500, 300, .8), (3100, 600, .4)], [(1000, 260, 1), (2200, 420, .9), (3900, 800, .5)], [(560, 200, 1), (1300, 300, .6), (2600, 600, .3)]]


def wing(sec, power):
    """One stroke of a huge leather wing: air pushed down, skin that snaps tight, flutter behind it."""
    q = axis(sec)
    n = len(q)
    up = sec * .30
    push = band(noise(n), 28, 170) * swell(q, up, sec * .17)
    rush = band(noise(n), 160, 1100) * swell(q, up * .9, sec * .12) * .45
    snap = band(noise(n), 300, 2600) * np.where(q > up * .92, np.exp(-(q - up * .92) / .035), 0) * .5
    skin = band(noise(n), 110, 700) * np.exp(.4 * drift(n, 9)) * swell(q, up * 1.25, sec * .16) * .28
    return (push + rush + power * snap + skin) * np.clip((sec - q) / .1, 0, 1)


def metal(sec=.7):
    q, base = axis(sec), g.uniform(900, 2300)
    y = sum(np.sin(2 * np.pi * base * k * q + g.uniform(0, 6)) * np.exp(-q / (g.uniform(.05, .22) / k ** .4)) / k ** .5 for k in (1, 1.51, 2.27, 2.83, 3.9))
    return y / y.std() * .5 + band(noise(len(q)), 2500, 11000) * np.exp(-q / .006)


def shout(sec, deep):
    """One fighter somewhere in the crowd."""
    f0 = g.uniform(110, 210) * deep
    q = axis(sec)
    f = f0 * np.interp(q / sec, [0, .25, 1], [1, g.uniform(1.15, 1.5), g.uniform(.75, .95)]) * (1 + .02 * slow(len(q), 8))
    p = np.cumsum(f) / R
    a = g.uniform(.85, 1.2)
    x = (2 * (p % 1) - 1) + .35 * noise(len(q))
    return shaped(colour(x, [(620 * a, 110, 1), (1120 * a, 150, .8), (2500 * a, 300, .35)]), .05, sec * .5)


# ---------------------------------------------------------------- storm
t = np.arange(N) / R
FLASH = 104 / FPS                                                 # lightning is first seen in picture 105
LEAP = when("take", 188)
calm = env((0, 1), (FLASH - .55, 1), (FLASH - .12, .35), (FLASH, .35), (FLASH + .05, 1), (T, 1))           # the world holds its breath before the flash
for c in range(2):
    drops = np.zeros(N)
    at = g.integers(0, N, 5200)
    drops[at] = g.exponential(1, len(at)) * g.choice((-1, 1), len(at))
    rain = .55 * band(noise(N), 1800, 11000, 1) * (1 + .12 * slow(N, 1.5)) + .5 * band(drops, 900, 7000)
    STEMS["storm"][c] += .030 * rain * calm * env((0, 1), (CUT, 1), (CUT + .05, .8), (T, .9))
    gust = band(noise(N), 90, 420) * (1 + .5 * slow(N, .8)) + .35 * band(noise(N), 420, 900) * np.clip(slow(N, .7) + .3, 0, 2)
    STEMS["storm"][c] += .050 * gust * calm * env((0, .8), (FLASH, .9), (LEAP + .5, 1.4), (LEAP + 1.3, 2.3), (CUT - .1, 2.1), (CUT + .1, .7), (T - 2, .8), (T, 1.3))
    rush = band(noise(N), 300, 2400, 1) * (1 + .4 * slow(N, 3))                                # air tearing past us as we fly with him
    STEMS["storm"][c] += .040 * rush * env((0, 0), (LEAP + .4, 0), (LEAP + 1.4, 1), (CUT - .02, 1.1), (CUT, 0), (T, 0))
def thunder(name, start, sec):
    """Real thunder, untouched except for a soft end."""
    x = recording(name)[0][int(start * R):int((start + sec) * R)]
    x = x * np.clip((len(x) - np.arange(len(x))) / (.4 * len(x)), 0, 1)
    return x / np.abs(x).max()


add("thunder", thunder("th_strike", .62, 6.5), FLASH + .03, .66, .36, .12, .011)                  # the strike itself
add("thunder", thunder("th_up", 6.6, 5), .1, .07, .8, .3, .02)                                    # an older thunder, far off
add("thunder", thunder("th_clap", .9, 7), when("fire", 176), .13, .25, .3, .02)

# ---------------------------------------------------------------- battle: people, steel, crossbows, catapults
here = env((0, .16), (FLASH, .18), (LEAP + .6, .25), (LEAP + 1.6, .6), (CUT - .01, .75), (CUT, 1), (when("fire", 200), .95), (T, .35))
for c in range(2):
    crowd = colour(noise(N), [(560, 220, 1), (1150, 320, .8), (2500, 700, .45)]) * (1 + .3 * slow(N, 2.5) + .15 * slow(N, 9))
    STEMS["battle"][c] += .045 * crowd * here * calm
    STEMS["battle"][c] += .022 * band(noise(N), 40, 160) * (1 + .5 * slow(N, 11)) * here * calm                        # thousands of feet
for _ in range(210):
    at = g.uniform(0, T - .4)
    v = np.interp(at, [0, FLASH, LEAP + 1.5, CUT, T - 1.5, T], [.05, .05, .35, 1, .8, .2]) * g.uniform(.3, 1) ** 2
    if abs(at - FLASH) > .5 or at > FLASH:
        add("battle", shout(g.uniform(.35, .95), g.choice((.9, 1, 1.35))), at, .050 * v, g.uniform(.05, .95), .5)
for _ in range(150):
    at = g.uniform(LEAP + .8, T - .4)
    v = np.interp(at, [LEAP + .8, CUT - .1, CUT, T - 1.5, T], [.08, .25, 1, .8, .2]) * g.uniform(.2, 1) ** 2
    add("battle", metal(), at, .052 * v, g.uniform(.05, .95), .35)
events = {k: json.load(open(f"{folder}/ev_{k}.json")) for k in ("take", "fire")}
blasts = []
for shot, found in events.items():
    for kind, f, e, x, far in found:
        if not CLOCK[shot][0] - 2 <= f <= CLOCK[shot][-1]:
            continue
        at = when(shot, f)
        if kind == "blast":
            blasts.append((at, e, min(1.1, max(-.1, x)), far))
        else:
            q = axis(.8)
            string = np.sin(2 * np.pi * np.cumsum(82 + 60 * np.exp(-q / .02)) / R) * np.exp(-q / .06) + .8 * band(noise(len(q)), 700, 4000) * np.exp(-q / .012)
            fly = band(noise(len(q)), 1400, 5200) * swell(q, .06, .11) * .55
            add("battle", string + fly, at, min(.26, 11 / far), x, .3)
for f, pan in ((30, .12), (122, .12), (8, .88), (98, .88), (62, .42), (160, .42)):         # catapults of the attack: creak, arm, stone on fire
    at = when("fire", f)
    q = axis(.55)
    ticks = np.zeros(len(q))
    ticks[(np.cumsum(g.uniform(.012, .035, 22)) * R).astype(int).clip(0, len(q) - 1)] = 1
    add("battle", colour(ticks, [(420, 60, 1), (980, 90, .7)]) * np.clip(q / .3, 0, 1), at - .55, .05, pan, .2)
    q = axis(.6)
    add("battle", band(noise(len(q)), 60, 420) * np.exp(-q / .07) + np.sin(2 * np.pi * 66 * q) * np.exp(-q / .1) * 1.4, at + .12, .22, pan, .35)
    q = axis(1.9)
    add("battle", band(noise(len(q)), 120, 1300) * swell(q, .35, .5) * (1 + .5 * slow(len(q), 16)), at + .12, .085, .5 * pan + .25, .3)

# real voices: warriors who charge, blades, war horns
def layer(name, start, sec, at, vol, shape, side):
    x = band(recording(name)[0][int(start * R):int((start + sec) * R)], 140, 9000)
    q = np.arange(len(x)) / len(x)
    add("battle", x * np.interp(q, *shape), at, vol, side, .35, .013)
layer("charge", 0, 8.2, LEAP + .5, .040, ([0, .35, .9, 1], [0, .7, 1, 0]), .3)                       # heard from the air, before the cut
layer("charge2", .3, 9.5, CUT - .05, .105, ([0, .02, .6, .85, 1], [0, 1, .8, .4, 0]), .36)           # the charge itself
layer("charge", 9.5, 8.6, CUT, .095, ([0, .05, .7, 1], [0, 1, .7, 0]), .68)
layer("sword", 1, 9, CUT + .2, .030, ([0, .1, .7, 1], [0, 1, .8, 0]), .75)
add("battle", shaped(played("horn3", 1.0, 3.2, .92), .25, 1.4), .75, .055, .74, 1.1, .01)   # a horn far away on the ridge
add("battle", shaped(played("horn2", .35, 4.2, .84), .10, 2.0), CUT + .05, .105, .34, .7, .01)       # the signal to attack

# ---------------------------------------------------------------- explosions
for at, e, x, far in blasts:
    dull = float(np.clip((far - 60) / 330, .05, 1))
    vol = min(.55, .105 * (e / 1e5) ** .3 * (170 / max(far, 45)) ** .75)
    if at < FLASH + .2:
        vol, dull = vol * .55, max(dull, .85)
    add("blasts", boom(np.clip((e / 1e5) ** .2, .7, 1.4), dull), at + min(.12, far / 3400), vol, x, .25 + .5 * dull, .006)

# ---------------------------------------------------------------- fires that burn on the field, and Tairn's own
a, b = when("fire", 84), when("fire", 176)
def blaze(sec, surge, pops=60):
    """Burning gas: warm and dark at the core, softer the higher it gets. Every part of the sound moves by itself, nothing repeats.
    surge: loudness over time. Highs open only when a billow is strong, as in a real flame. pops: crackles per second."""
    n = len(surge)
    y = np.zeros(n)
    for lo, hi, v, hz, much in ((35, 80, .75, 2.0, .35), (80, 160, 1.0, 2.6, .40), (160, 320, .95, 3.4, .45), (320, 640, .66, 4.5, .50),
                                (640, 1250, .40, 6, .55), (1250, 2500, .21, 8, .62), (2500, 5000, .100, 11, .70), (5000, 9500, .045, 14, .75)):
        y += v * band(noise(n), lo, hi, 1) * np.exp(much * drift(n, hz) - much ** 2 / 2) * surge ** (1 + .22 * np.log2(lo / 35))
    snaps = np.zeros(n + 2400)
    count = int(pops * sec)
    for i in g.choice(n, count, p=surge / surge.sum()):           # each crackle: a tiny burst with its own pitch and size
        m = int(R * g.uniform(.0015, .009))
        k = np.arange(m) / m
        snaps[i:i + m] += (np.sin(2 * np.pi * g.uniform(500, 3200) * k * m / R + g.uniform(0, 6)) + .8 * noise(m)) * (1 - k) ** 3 * min(6, g.pareto(1.7) + .15)
    return y + .34 * snaps[:n]


def billow(sec, up, top):
    """A ball of flame that rolls past: whoomph. The tone opens and closes with it."""
    q = axis(sec)
    e = swell(q, up, sec * .22) * np.clip((sec - q) / .08, 0, 1)
    dark, light = band(noise(len(q)), 40, 220, 1), band(noise(len(q)), 180, top, 1)
    return (dark * e + .55 * light * e ** 2.2) * np.exp(.35 * drift(len(q), 7))


field = env((0, .12), (LEAP + 1, .25), (CUT, .5), (CUT + .02, 1), (T - 1, .8), (T, .3))                      # the fires on the field
for c in range(2):
    STEMS["fire"][c] += .040 * blaze(T, np.clip(field * np.exp(.25 * drift(N, 2)), 1e-4, 2.5), 26)


sec = b - a + 1.7
q = axis(sec)
n = len(q)
hold = np.clip(q / .16, 0, 1) ** .7 * np.where(q < b - a, 1, np.exp(-(q - (b - a)) / .42)) * np.interp(q / (b - a), [0, .12, .3, 1], [.85, 1, .8, 1.15])
shared = np.exp(.30 * drift(n, 1.7) - .05)                        # both ears hear the same billows, but their own flames
for pan in (.16, .5, .84):
    surge = np.maximum(1.35 * np.tanh(hold * shared * np.exp(.18 * drift(n, 2.5)) / 1.35), 1e-4)
    add("jet", blaze(sec, surge), a, .155, pan, .16)
add("jet", billow(1.5, .13, 1700), a - .06, .52, .5, .3)          # it catches
add("jet", billow(1.1, .22, 2600), a + .10, .30, .42, .3)
at = a + .55
while at < b - .1:                                                # flames that roll over each other, never at even distances
    add("jet", billow(g.uniform(.6, 1.15), g.uniform(.14, .30), g.uniform(900, 2400)), at, g.uniform(.14, .30), g.uniform(.25, .75), .25)
    at += g.uniform(.17, .55)
for f in (100, 121, 141, 160):                                    # the stream strikes the ground and rolls on
    add("jet", billow(1.5, .18, 800), when("fire", f), .30, g.uniform(.3, .7), .4)
for k in range(5):                                                # the last flames flap out
    add("jet", billow(g.uniform(.35, .6), .08, 1300), b + .10 + .17 * k + g.uniform(-.04, .05), .22 * .68 ** k, g.uniform(.35, .65), .3)

# ---------------------------------------------------------------- dragons
q = axis(1.9)                                                     # on the ridge he breathes, slow and huge
for at, v in ((.25, .8), (2.35, 1)):
    add("dragons", (colour(noise(len(q)), [(170, 80, 1), (520, 170, .5), (1300, 500, .2)]) * swell(q, .75, .32)), at, .085 * v, .46, .15)
deep_breath = lambda sec, top: colour(noise(int(sec * R)), [(210, 90, 1), (520, 170, .7), (top, 500, .35)]) * swell(axis(sec), sec * .62, sec * .14)
add("dragons", deep_breath(1.1, 1500), FLASH - 1.15, .10, .45, .25, .004)                        # he fills his lungs before the leap
add("roars", roar(2.9, [62, 104, 96, 80, 46], 1, .35), LEAP + .02, .60, .46, .40, .007)       # the leap: he roars
# More voices: (time, seconds, pitch, near, wild, loudness, place). Tairn is the deepest, the others answer higher
for at, sec, pitch, near, wild, vol, pan, wet in (
        (.55, 1.5, (92, 140, 125, 84), .25, .55, .085, .15, 1.0),                                   # a dragon in the fight behind the ridge
        (2.55, 1.3, (120, 176, 150, 100), .25, .6, .085, .16, 1.0),
        (when("take", 233), 1.3, (105, 160, 140, 92), .6, .55, .20, .78, .7),                       # one that joins him answers
        (when("take", 254), 1.9, (56, 92, 84, 48), .9, .5, .42, .48, .5),                           # Tairn over the battle
        (when("take", 281), 1.2, (128, 190, 165, 110), .6, .6, .17, .16, .7),
        (CUT + .10, 1.5, (112, 170, 150, 96), .55, .55, .24, .78, .6), (CUT + .42, 1.4, (134, 205, 180, 118), .5, .6, .17, .2, .6),      # his four, one after the other
        (when("fire", 38), 1.7, (57, 95, 86, 50), .75, .5, .38, .5, .5),                            # Tairn leads the attack
        (when("fire", 132), 1.3, (118, 180, 160, 100), .7, .6, .20, .22, .5),
        (when("fire", 152), 1.3, (98, 150, 138, 88), .6, .5, .20, .82, .5)):
    add("roars", roar(sec, pitch, near, wild), at, vol, pan, wet, .006)
for f, v in ((172, .9), (187 + 7, 1.0), (207 + 9, .85), (243 + 9, .8), (279 + 9, .75)):          # his strokes in the take-off
    add("dragons", wing(.95, 1), when("take", f) - .28, .34 * v, .55, .22, .006)
q = axis(1.0)
add("dragons", band(noise(len(q)), 30, 200) * np.exp(-q / .16) + .6 * band(noise(len(q)), 300, 3000) * np.exp(-q / .12), LEAP - .04, .16, .55, .2)        # claws break off the rock
SHRIEK = [16.8, 24.5, 28.4, 36.1, 43.0]
def cry(sec, p, r_=.4):
    """A wyvern: a young elephant's trumpet, thinner and more broken than the dragons, with a hoarse edge."""
    x = played("elejoe", SHRIEK[int(p[0]) % 5], 1.25, float(np.clip(max(p) / 520, .72, 1.05)))
    y = .28 * voice(sec, p, SCREAM, r_ * .25, .5, 33)
    for at in np.arange(0, sec - .3, 1.05):                       # a long scream needs more than one breath
        i = int(at * R)
        m = min(len(x), len(y) - i)
        y[i:i + m] += x[:m] * .55 * np.clip((m - np.arange(m)) / (.3 * R), 0, 1)
    return shaped(y, .03, sec * .45)
for at, v, pan, k in ((.7, .035, .14, 1), (2.9, .045, .15, .9), (when("take", 232), .08, .15, 1.1), (when("take", 262), .07, .8, .95), (when("fire", 14), .07, .3, 1), (when("fire", 48), .06, .75, 1.15), (when("fire", 190), .05, .8, .9)):
    add("roars", cry(1.1, [260 * k, 430 * k, 390 * k, 240 * k]), at, v, pan, .9, .01)         # wyverns, far away
m0, m1 = when("fire", 72), when("fire", 116)
add("roars", roar(1.35, [115, 185, 170, 120], .9, .7), m0 - .15, .36, .17, .45, .006)           # the red dragon strikes
add("roars", cry(m1 - m0 + .1, [330, 560, 500, 610, 380], .7), m0 + .12, .15, .20, .5)          # its prey
q = axis(2.6)
slam = 1.6 * np.sin(2 * np.pi * np.cumsum(26 + 60 * np.exp(-q / .08)) / R) * np.exp(-q / .45) + 1.2 * band(noise(len(q)), 40, 330) * np.exp(-q / .22) + .6 * band(noise(len(q)), 300, 2800) * np.exp(-q / .14) + .5 * band(noise(len(q)), 80, 900) * swell(q, .25, .5)
add("blasts", np.tanh(slam), m1, .66, .22, .45, .005)                                             # into the ground
for i in range(9):                                                # his strokes in the attack grow until he is above us
    at = when("fire", -40 + 36 * i + 5) - .22
    if at > CUT - .4 and -40 + 36 * i < 240:
        add("dragons", wing(1.0, 1), at, .42 * min(1, .14 + (max(0, at - CUT) / 7.2) ** 1.6), .5, .25, .008)
for k in range(16):                                               # the four that follow him
    at = CUT + .2 + k * .47 + g.uniform(-.1, .1)
    add("dragons", wing(.7, .4), at, .05 + .05 * (at - CUT) / 8, g.choice((.1, .2, .8, .9)), .3)
add("dragons", deep_breath(.9, 1900), a - .85, .16, .5, .3, .005)             # breath before the fire
add("roars", roar(2.35, [54, 98, 92, 74, 42], 1, .35), T - 2.45, .62, .5, .3, .004)            # his face, right in front of us
q = axis(1.6)
add("dragons", band(noise(len(q)), 26, 300) * swell(q, 1.0, .22), T - 1.35, .30, .5, .1, .01)     # and he is over us

# ---------------------------------------------------------------- a dark ground tone that carries the scenes (no melody)
for c in range(2):
    tone = sum(v * np.sin(2 * np.pi * (f * (1 + .002 * c)) * t + c + 1.5 * slow(N, .3)) for f, v in ((36.7, 1), (55, .7), (73.4, .45), (77.8, .22), (110, .16)))
    STEMS["score"][c] += .040 * tone * (1 + .25 * slow(N, .6)) * env((0, 0), (.8, .7), (FLASH - .4, 1.3), (FLASH - .1, .1), (FLASH + .5, .5), (CUT, 1), (CUT + .3, 1.1), (T - 1, 1.3), (T, .5))
q = axis(2.4)                                                     # tension that rises into the flash, and into the attack
for at, v in ((FLASH - .12, .075), (CUT, .060)):
    k = q / 2.4
    y = band(noise(len(q)), 300, 5000, 1) * k ** 3 + .8 * np.sin(2 * np.pi * np.cumsum(70 + 160 * k ** 2) / R) * k ** 2.5
    add("score", y * np.clip((2.4 - q) / .02, 0, 1), at - 2.4, v, .5, .2, .012)
for at, v in ((CUT, .34), (FLASH + .03, .07), (T - .55, .30)):
    q = axis(3)
    add("score", np.sin(2 * np.pi * np.cumsum(27 + 34 * np.exp(-q / .16)) / R) * np.exp(-q / .7) * np.clip(q / .004, 0, 1), at, v, .5, .1)

# ---------------------------------------------------------------- music: its great entry falls exactly on the cut to the attack
ENTRY = {"lament": ("m_lament", 12.0, 1.0), "pursuit": ("m_pursuit", 18.0, 1.0)}
if MUSIC != "none":
    name, entry, v = ENTRY[MUSIC]
    x = recording(name)
    x = x / x[:, int(entry * R):int((entry + 8) * R)].std()
    i = int((entry - CUT) * R)
    STEMS["music"] += .10 * v * x[:, i:i + N] * env((0, .75), (FLASH - .3, .9), (FLASH, .55), (FLASH + .8, 1), (T - 1.3, 1), (T, .55))

# ---------------------------------------------------------------- the valley answers: late echoes from the cliffs and a long dull tail
q = axis(3.4)
tail = []
for c in range(2):
    ir = band(noise(len(q)), 160, 5200, 1) * np.exp(-q / .60) * np.clip(q / .03, 0, 1) * .8
    for d, v in ((.21 + .03 * c, 5), (.43 - .04 * c, 3.4), (.78 + .06 * c, 2.2)):
        i = int(d * R)
        k = int(.03 * R)
        ir[i:i + k] += v * band(noise(k), 120, 1800, 1) * np.hanning(k)
    tail.append(ir / np.sqrt((ir ** 2).sum()))
size = 1 << int(np.ceil(np.log2(N + len(q))))
spectrum = [np.fft.rfft(x, size) for x in tail]
for k in STEMS:
    for c in range(2):
        STEMS[k][c] += .55 * np.fft.irfft(np.fft.rfft(SEND[k][c], size) * spectrum[c], size)[:N]

BALANCE = {"storm": 1.5, "battle": 1.55, "dragons": .80, "fire": 1.25, "jet": .66, "blasts": .88, "score": .75, "music": 2.3, "thunder": 1.5, "roars": .80}
f = np.fft.rfftfreq(N, 1 / R)
tilt = (.72 + .28 / (1 + (55 / np.maximum(f, 1)) ** 4)) * (1 + 1.15 / (1 + (1700 / np.maximum(f, 1)) ** 2)) * (1 - .42 * np.exp(-((np.log2(np.maximum(f, 1) / 210)) / .9) ** 2))       # less mud, more air: must also work on small speakers
for k in STEMS:
    STEMS[k] = np.stack([np.fft.irfft(np.fft.rfft(x) * (1 if k == "music" else tilt if k not in ("jet", "fire") else tilt ** .65), N) for x in STEMS[k]]) * BALANCE[k]

# ---------------------------------------------------------------- mix: great blows push the rest down for a moment, then a soft limiter
loud = np.abs(STEMS["blasts"]).max(0) + .7 * np.abs(STEMS["dragons"] + STEMS["roars"]).max(0) + .8 * np.abs(STEMS["jet"]).max(0)
step = 480
steps = np.array([loud[i:i + step].max() for i in range(0, N, step)])
follow = np.zeros(len(steps))
for i, x in enumerate(steps):
    follow[i] = max(x, follow[i - 1] * .93 if i else 0)
duck = 1 / (1 + 1.5 * np.interp(np.arange(N), np.arange(len(steps)) * step, follow))
for k in ("storm", "thunder", "battle", "fire", "score", "music"):
    STEMS[k] *= duck if k not in ("score", "music") else .45 + .55 * duck
ends = np.clip(t / .25, 0, 1) * np.clip((T - t) / .45, 0, 1) ** .7
for k in STEMS:
    STEMS[k] = np.stack([band(x, 24, 17000) * x.std() for x in STEMS[k]]) * ends
takeoff = env((0, 1), (LEAP - .15, 1), (LEAP, .58), (CUT - 1.2, .66), (CUT, 1), (T, 1))          # the director found the push-off too loud
for k in ("dragons", "roars", "blasts"):
    STEMS[k] = STEMS[k] * takeoff
for k in STEMS:                                                   # the director: all but music, lightning and roars 40 % quieter
    STEMS[k] = STEMS[k] * (1 if k in ("music", "thunder", "roars") else .6)
mix = sum(STEMS.values())
gain = float(sys.argv[4]) if len(sys.argv) > 4 else .46
mix *= gain
peak = np.array([np.abs(mix[:, i:i + 240]).max() for i in range(0, N, 240)])                      # limiter that looks ahead
need = np.minimum(1, .89 / np.maximum(peak, 1e-6))
need = np.array([need[max(0, i - 1):i + 3].min() for i in range(len(need))])
for i in range(1, len(need)):
    need[i] = min(need[i], need[i - 1] + .012)
mix = np.clip(mix * np.interp(np.arange(N), np.arange(len(need)) * 240, need), -.94, .94)
os.makedirs(f"{folder}/stems", exist_ok=True)
for name, y in [("sound", mix)] + [(f"stems/{k}", v * gain * .7) for k, v in STEMS.items()]:
    w = wave.open(f"{folder}/{name}.wav", "wb")
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(R)
    w.writeframes((np.clip(y.T, -1, 1) * 32767).astype("<i2").tobytes())
    w.close()
print("SOUND", round(T, 2), "s, least gain of the limiter", round(float(need.min()), 2), "| blasts", len(blasts))
print("loudness per second", [round(float(mix[:, i * R:(i + 1) * R].std()), 2) for i in range(int(T))])
print("layers", {k: round(float(v.std() * gain), 3) for k, v in STEMS.items()})
