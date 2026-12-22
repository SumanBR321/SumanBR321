"""The heat map cat: a ginger tabby drawn in smooth shapes. Every pose faces right with its feet on y = 0."""
COAT, FAR, STRIPE, CREAM, DARK, PINK, EYE = "#e3a45c", "#b87c3f", "#b06f33", "#fbeed6", "#1b1410", "#e58f86", "#b9d66a"


def head(x, y, turn=0, flip=False, shut=False, tongue=False, cls=""):
    eyes = (f'<path d="M-1 -.6q1.5 1.5 3 0M4.2 -.6q1.2 1.3 2.4 0" fill="none" stroke="{DARK}" stroke-width="1" stroke-linecap="round"/>' if shut else
            f'<ellipse cx=".6" cy="-1" rx="1.7" ry="1.9" fill="{EYE}"/><ellipse cx="5.4" cy="-1" rx="1.4" ry="1.8" fill="{EYE}"/>'
            f'<ellipse cx=".9" cy="-1" rx=".65" ry="1.7" fill="{DARK}"/><ellipse cx="5.6" cy="-1" rx=".6" ry="1.6" fill="{DARK}"/>')
    return (f'<g transform="translate({x} {y}) rotate({turn}){" scale(-1 1)" if flip else ""}"><g class="{cls}">'
            f'<path fill="{COAT}" d="M-7 -2L-6.6 -12.6Q-6.3 -13.4 -5.5 -12.8L-.6 -7.2H2.2L6 -12.6Q6.8 -13.2 7.1 -12.3L8 -2Z"/>'
            f'<path fill="{PINK}" d="M-5.4 -6.6L-5.3 -10.4L-2.6 -7.3ZM6.4 -6.8L6.1 -10.2L4 -7.4Z"/>'
            f'<path fill="{COAT}" d="M-7.8 -.6C-7.8 -5.4 -4 -7.8 .6 -7.8C5.4 -7.8 8.8 -5 8.9 -.8C9 3.6 5.6 6.2 1 6.2C-4.4 6.2 -7.8 3.6 -7.8 -.6Z"/>'
            f'<path d="M-1.2 -7.4V-4.8M1.2 -7.6V-4.4M3.6 -7.3V-4.9M-7.4 .6L-4.6 .4M-6.9 2.8L-4.4 2" stroke="{STRIPE}" stroke-width="1.1" stroke-linecap="round" fill="none"/>'
            f'<ellipse cx="3.6" cy="2.9" rx="3.9" ry="2.7" fill="{CREAM}"/>{eyes}'
            + (f'<path fill="{PINK}" d="M2.8 4.4h2.2v2.4q-1.1 1.4 -2.2 0z"/>' if tongue else "") +
            f'<path fill="{PINK}" d="M2.7 1.1h2.2l-1.1 1.3z"/><path d="M3.8 2.4v.9M3.8 3.3q-1 1 -1.9 .4M3.8 3.3q1 1 1.9 .4" stroke="{DARK}" stroke-width=".6" fill="none" stroke-linecap="round"/>'
            f'<path d="M.6 2.6L-4.4 3.6M.8 3.6L-3.6 5.6M7 2.4L12 2.6M6.9 3.4L11.4 5" stroke="{CREAM}" stroke-width=".5" opacity=".75"/></g></g>')


def leg(d, paw, far=False, cls=""):
    """A bent leg with a white sock. `paw` is where the foot rests."""
    x, y = paw
    return (f'<g class="{cls}"><path d="{d}" fill="none" stroke="{FAR if far else COAT}" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M{x - .6} {y}h2.6" stroke="{CREAM if not far else "#cdbfa6"}" stroke-width="3.6" stroke-linecap="round"/></g>')


def tail(d, cls="tl"):
    return f'<g class="{cls}"><path d="{d}" fill="none" stroke="{COAT}" stroke-width="4" stroke-linecap="round"/><path d="{d}" fill="none" stroke="{STRIPE}" stroke-width="4" stroke-dasharray="1.6 4.6" stroke-dashoffset="-6"/></g>'


def shape(d): return f'<path fill="{COAT}" d="{d}"/>'


def stripes(d): return f'<path d="{d}" fill="none" stroke="{STRIPE}" stroke-width="1.7" stroke-linecap="round"/>'


BODY = shape("M16 -26C10 -23.5 1 -23 -7 -24.5C-15 -26 -21.5 -22 -21.5 -15.5C-21.5 -10.5 -18 -8.6 -13 -9.4C-5 -10.6 3 -9 9 -9C15 -9 19 -13 19.5 -19Z")
BACK = stripes("M-15 -24.4q1.4 3.4 .4 6.4M-9 -24.6q1.2 3.4 .2 6.2M-3 -23.8q1 3 0 5.6M3 -23.4q.8 2.8 -.2 5")
SEATED = (shape("M7 -29C1 -26 -10 -17 -12.5 -7C-13.8 -2 -11.5 0 -7 0H9C12 -4 15 -13 15.5 -24Z") + stripes("M-1.5 -22.6q3 1.6 3.6 4.4M-5.6 -18.4q3 1.6 3.8 4.4M-9 -13.6q3 1 4 3.6")
          + f'<path d="M1.6 -1.6C2.6 -8.6 -3.4 -12.4 -8.4 -8.8" fill="none" stroke="{STRIPE}" stroke-width="1.2" stroke-linecap="round"/><path d="M-3.4 -1.7h5" stroke="{CREAM}" stroke-width="3.4" stroke-linecap="round"/>'
          + f'<path fill="{CREAM}" d="M9.6 -22.5C13 -21 15 -22.6 15.5 -24.4C15.4 -17 13.8 -12.4 12.4 -10.6C10 -13 9 -18 9.6 -22.5Z"/>')
CURL = tail("M-10 -2.4C-18 -.8 -25 -1.8 -27.5 -7.5C-28.6 -10.4 -27 -12.6 -25 -12.4", "tf")
FRONT = leg("M10.6 -15L10.4 -2", (10.4, -1.8))
FRONT_FAR = leg("M6.6 -14L6.8 -2", (6.6, -1.8), True)

POSES = dict(
    walk=(tail("M-20 -19.5C-28 -19 -32 -26 -29.6 -34C-28.8 -36.6 -26.6 -37 -25.4 -35.6") + leg("M-13 -14L-14.6 -7.4L-12 -1.8", (-12, -1.8), True, "lb hp") + leg("M13 -14L13.4 -7.6L12.6 -1.8", (12.6, -1.8), True, "la sh")
          + BODY + BACK + leg("M-16.4 -14.6L-18.6 -7.4L-16 -1.8", (-16, -1.8), False, "la hq") + leg("M14 -14L14.4 -7.6L13.6 -1.8", (13.6, -1.8), False, "lb si") + head(20.5, -27.5, 0, cls="bob")),
    sit=CURL + FRONT_FAR + SEATED + FRONT + head(12, -31.5),
    look=CURL + FRONT_FAR + SEATED + FRONT + head(9.5, -31.5, 0, True),
    lick=CURL + SEATED + leg("M6.8 -14L7 -2", (6.8, -1.8)) + head(12.5, -28, 16, shut=True, tongue=True, cls="lk") + leg("M11 -15.6L19 -13.4L18.6 -19", (17.8, -20)),
    tap1=CURL + FRONT_FAR + SEATED + head(13.5, -30.5, 8) + leg("M11 -16L18.6 -16.6L22 -12", (21.4, -11.6)),
    tap2=CURL + FRONT_FAR + SEATED + head(14.5, -29, 16) + leg("M11 -16L18.4 -10.6L21.6 -2", (21.2, -1.8)),
    stretch=(tail("M-18 -23C-22 -30 -20 -37 -14.6 -38.4") + leg("M-13 -17L-14 -9L-12 -1.8", (-12, -1.8), True) + leg("M10 -7L23 -1.9", (22.4, -1.8), True)
             + shape("M-20.6 -17C-22 -25 -15 -29 -9 -26C-1 -21.6 7 -15.6 16 -13.6C20 -12 19 -5 14 -4C6 -2.6 -4 -6.6 -10 -11C-14 -9 -19.6 -11 -20.6 -17Z") + stripes("M-12 -27q2.4 2.6 1.8 5.6M-6 -24.6q2.2 2.4 1.4 5.4M0 -21q2 2.4 1 5M6 -17.8q1.6 2 .6 4.4")
             + leg("M-16.4 -16L-18 -8.6L-16 -1.8", (-16, -1.8)) + leg("M13 -6L26 -1.9", (25.4, -1.8)) + head(20, -14, 6, shut=True)),
    crouch=(tail("M-19 -6C-26 -4 -31 -6 -32.6 -11") + '<g class="wg">' + leg("M12 -6L15 -1.8", (14.6, -1.8), True)
            + shape("M15 -16C9 -14.6 2 -14.6 -5 -17.4C-14 -21 -22 -16 -22 -8C-22 -3 -19 -.4 -14 -.4H6C13 -1 18 -5 19 -11Z") + stripes("M-13 -18.6q1.6 3 .8 5.6M-7 -17.8q1.4 3 .4 5.4M-1 -15.8q1.2 2.6 .2 4.8M5 -14.8q1 2.4 0 4.4")
            + f'<path d="M-6 -1.7C-5 -9 -12 -12 -17 -8.6" fill="none" stroke="{STRIPE}" stroke-width="1.2" stroke-linecap="round"/><path d="M-10 -1.7h6" stroke="{CREAM}" stroke-width="3.4" stroke-linecap="round"/></g>' + leg("M14 -6L19.6 -1.8", (19, -1.8)) + head(20.5, -15, 6)),
    jump=('<g transform="rotate(-10)">' + tail("M-20 -19C-27 -18 -33 -20 -36.6 -25") + leg("M-14 -14L-22 -10L-27 -5.6", (-28, -5.6), True) + leg("M13 -14L22 -13.4L27 -10", (26.4, -10), True)
          + BODY + BACK + leg("M-16 -14L-24.6 -11.6L-30 -8", (-31, -8)) + leg("M14 -14L24 -15.6L29.6 -13", (29, -13)) + head(21, -26, 10) + "</g>"),
    nap=('<g class="br">' + shape("M-21 -5C-22 -15 -12 -20.5 -1 -20C10 -19.6 19 -13 19 -5C19 -1.4 16 -.2 12 -.2H-15C-19 -.2 -20.8 -2 -21 -5Z") + stripes("M-11 -18.6q1.6 3.2 .6 6M-5 -19.8q1.4 3.2 .4 6M1 -19.8q1.2 3 .2 5.6")
         + f'<path d="M-3 -2C-2 -9.6 -10 -13 -15.6 -9" fill="none" stroke="{STRIPE}" stroke-width="1.2" stroke-linecap="round"/></g>' + head(12, -8, 12, shut=True) + tail("M-18.4 -4C-14 -1.6 -4 -2 7.4 -2.2", "") ))

# How each pose moves on its own. Durations differ so nothing looks mechanical.
CSS = ("@keyframes st{from{transform:rotate(24deg)}to{transform:rotate(-24deg)}}.la,.lb{animation:st .42s ease-in-out infinite alternate}.lb{animation-delay:-.42s}"
       ".hp{transform-origin:-13px -14px}.sh{transform-origin:13px -14px}.hq{transform-origin:-16.4px -14.6px}.si{transform-origin:14px -14px}"
       "@keyframes bob{50%{transform:translateY(1px)}}.bob{animation:bob .42s ease-in-out infinite}"
       "@keyframes sw{from{transform:rotate(-7deg)}to{transform:rotate(9deg)}}.tl{transform-origin:-19px -20px;animation:sw 1.1s ease-in-out infinite alternate}"
       "@keyframes tf{0%,60%,100%{transform:none}72%{transform:rotate(14deg)}84%{transform:rotate(-4deg)}}.tf{transform-origin:-10px -2px;animation:tf 2.6s ease-in-out infinite}"
       "@keyframes lk{50%{transform:translate(1.4px,2.6px) rotate(9deg)}}.lk{animation:lk .62s ease-in-out infinite}"
       "@keyframes wg{from{transform:translateX(-.9px)}to{transform:translateX(.9px)}}.wg{animation:wg .13s ease-in-out infinite alternate}"
       "@keyframes br{50%{transform:scaleY(1.05)}}.br{animation:br 2.8s ease-in-out infinite}")
