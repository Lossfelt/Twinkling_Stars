import pgzrun
import math
import random
from random import randint


WIDTH = 1200
HEIGHT = 800

############################################################
# Stjernefarger, fordeling og funkling
############################################################

# Omtrentlig synlighets-vekt for spektralklasser (ikke fysisk perfekt,
# men gir en realistisk fargefordeling på himmelen):
SPECTRAL_WEIGHTS = (
    ("O", 0.002),
    ("B", 0.010),
    ("A", 0.060),
    ("F", 0.120),
    ("G", 0.260),
    ("K", 0.300),
    ("M", 0.248),
)

# Representative RGB for stjernefarger per klasse (satt for skjerm):
# Kildene varierer; disse er vanlige approximasjoner brukt i visualisering.
SPECTRAL_COLORS = {
    "O": (155, 176, 255),  # blå
    "B": (170, 191, 255),  # blå-hvit
    "A": (202, 215, 255),  # hvit
    "F": (248, 247, 255),  # hvit med svak varme
    "G": (255, 244, 234),  # gul-hvit
    "K": (255, 210, 161),  # oransje
    "M": (255, 204, 111),  # rød-oransje
}


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _scale_rgb(rgb: tuple[int, int, int], s: float) -> tuple[int, int, int]:
    r, g, b = rgb
    return (
        int(_clamp(r * s, 0, 255)),
        int(_clamp(g * s, 0, 255)),
        int(_clamp(b * s, 0, 255)),
    )


def _mix_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = _clamp(t, 0.0, 1.0)
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


def _pick_spectral_type() -> str:
    # Vektet tilfeldig valg av spektralklasse
    u = random.random()
    acc = 0.0
    for cls, w in SPECTRAL_WEIGHTS:
        acc += w
        if u <= acc:
            return cls
    return SPECTRAL_WEIGHTS[-1][0]


def _color_for_type(cls: str) -> tuple[int, int, int]:
    # Gi en liten «bånd»-variasjon ved å blande med naboklasser
    base = SPECTRAL_COLORS[cls]
    order = [c for c, _ in SPECTRAL_WEIGHTS]
    i = order.index(cls)
    # Finn nabo (tilfeldig venstre/høyre hvis finnes)
    neighbors = []
    if i > 0:
        neighbors.append(order[i - 1])
    if i < len(order) - 1:
        neighbors.append(order[i + 1])
    if neighbors:
        nb = random.choice(neighbors)
        t = random.uniform(0.0, 0.25)  # liten blanding
        return _mix_rgb(base, SPECTRAL_COLORS[nb], t)
    return base


def _sample_brightness() -> float:
    # Mange svake, få sterke: bruk kvadrat for å forsterke skjevhet
    # Returnerer faktor ~ [0.25 .. 1.0]
    u = random.random()
    return 0.25 + (1.0 - math.sqrt(1.0 - u)) * 0.75


def _gen_star() -> dict:
    # Posisjon
    x = float(randint(0, WIDTH))
    y = float(randint(0, HEIGHT))
    # Farge
    cls = _pick_spectral_type()
    color = _color_for_type(cls)
    # Lysstyrke (påvirker størrelse og farge-intensitet)
    lum = _sample_brightness()
    # Grunnstørrelse 3–5 px, skalert av lysstyrke
    base_size = int(3 + round(2 * lum))
    # Funkleparametre (nært original, men litt mindre hurtig)
    tw_freq = random.uniform(0.50, 1.20)      # Hz
    tw_amp = random.uniform(0.07, 0.25)       # amplitude
    tw_phase = random.uniform(0, 2 * math.pi)

    return {
        "x": x,
        "y": y,
        "vx": 0.0,
        "vy": 0.0,
        "color": color,
        "lum": lum,
        "base_size": base_size,
        "tw_freq": tw_freq,
        "tw_amp": tw_amp,
        "tw_phase": tw_phase,
    }


# 100 tilfeldige stjerner (inkl. farge og funkling)
prikker = [_gen_star() for _ in range(100)]

# Aktive bølger (ripple-ringer)
ripples: list[dict] = []


def _draw_star(x: int, y: int, size: int = 5, color=(255, 255, 255)) -> None:
    half = size
    diag = int(size * 0.7)
    # Horizontal and vertical
    screen.draw.line((x - half, y), (x + half, y), color) # type: ignore
    screen.draw.line((x, y - half), (x, y + half), color) # type: ignore
    # Diagonals for a small sparkle effect
    screen.draw.line((x - diag, y - diag), (x + diag, y + diag), color) # type: ignore
    screen.draw.line((x - diag, y + diag), (x + diag, y - diag), color) # type: ignore


def on_mouse_down(pos):
    x, y = pos
    ripples.append({
        "x": float(x),
        "y": float(y),
        "r": 0.0,              # nåværende radius
        "speed": 220.0,        # piksler per sekund
        "thickness": 6.0,      # ringtykkelse (treffvindu)
        "impulse": 120.0,      # hastighets-impuls (px/s) ved treff
        "hit": set(),          # hvilke prikk-indekser som er truffet
    })


def update(dt: float):
    # Global tid for funkling
    global _t
    try:
        _t += dt
    except NameError:
        _t = 0.0
    # Utvid alle ringer
    for rp in ripples:
        rp["r"] += rp["speed"] * dt

    # Gi stjerner en hastighetsimpuls når ringen treffer (én gang per ring)
    for idx, p in enumerate(prikker):
        px, py = p["x"], p["y"]
        for rp in ripples:
            if idx in rp["hit"]:
                continue
            dx = px - rp["x"]
            dy = py - rp["y"]
            dist = math.hypot(dx, dy)
            if dist == 0:
                continue
            if abs(dist - rp["r"]) <= rp["thickness"] / 2.0:
                ux, uy = dx / dist, dy / dist
                impulse = rp["impulse"]
                p["vx"] += ux * impulse
                p["vy"] += uy * impulse
                rp["hit"].add(idx)

    # Integrer bevegelse, demp hastighet og håndter kanter
    drag = 2.0  # pr sekund (høyere = raskere nedbremsing)
    max_speed = 300.0  # px/s
    for p in prikker:
        # Begrens toppfart
        speed = math.hypot(p["vx"], p["vy"]) or 1e-6
        if speed > max_speed:
            scale = max_speed / speed
            p["vx"] *= scale
            p["vy"] *= scale

        # Integrasjon
        p["x"] += p["vx"] * dt
        p["y"] += p["vy"] * dt

        # Demping (eksponentielt)
        decay = math.exp(-drag * dt)
        p["vx"] *= decay
        p["vy"] *= decay

        # Kantkollisjon med spretter og energitap
        restitution = 0.6
        if p["x"] < 0:
            p["x"] = 0.0
            p["vx"] = abs(p["vx"]) * restitution
        elif p["x"] > WIDTH:
            p["x"] = float(WIDTH)
            p["vx"] = -abs(p["vx"]) * restitution

        if p["y"] < 0:
            p["y"] = 0.0
            p["vy"] = abs(p["vy"]) * restitution
        elif p["y"] > HEIGHT:
            p["y"] = float(HEIGHT)
            p["vy"] = -abs(p["vy"]) * restitution

    # Rydd opp ringer som er utenfor skjermen
    max_dim = max(WIDTH, HEIGHT)
    ripples[:] = [rp for rp in ripples if rp["r"] <= max_dim * 1.5]


def draw():
    screen.fill((0, 0, 0)) # type: ignore
    # Tegn stjerner med farge og funkling
    for p in prikker:
        # Funkle: sinus + svak fargedispersjon mellom R/B for atmosfærisk glimt
        tw = 1.0 + p["tw_amp"] * math.sin(2 * math.pi * p["tw_freq"] * _t + p["tw_phase"])  # [1-amp .. 1+amp]
        # Litt ekstra liv med svak uregelmessighet (±1 %)
        tw *= (0.985 + 0.03 * random.random())

        # Skaler størrelse og fargeintensitet etter lysstyrke og twinkle
        size = int(_clamp(round(p["base_size"] * (0.90 + 0.30 * (tw - 0.90))), 2, 7))
        intensity = _clamp(p["lum"] * (0.75 + 0.40 * (tw - 0.90)), 0.25, 1.20)

        # Liten rød/blå skiftning for «glimt» (svært subtil)
        rb_shift = (tw - 1.0) * 0.18
        r, g, b = p["color"]
        r = int(_clamp(r * (1.0 + rb_shift), 0, 255))
        b = int(_clamp(b * (1.0 - rb_shift), 0, 255))
        color = _scale_rgb((r, g, b), intensity)

        _draw_star(int(p["x"]), int(p["y"]), size=size, color=color)
    # Tegn ringer (flere konsentriske for litt tykkelse)
    for rp in ripples:
        r = int(rp["r"])
        color = (100, 180, 255)
        screen.draw.circle((rp["x"], rp["y"]), r, color) # type: ignore

pgzrun.go()


