"""Draw original mascot portraits from palette, motif and expression data."""

from core.skin_presets import Preset


MOTIFS = {
    "halo": '<ellipse cx="32" cy="28" rx="27" ry="11" fill="none"/><circle cx="58" cy="15" r="3"/>',
    "orbit": '<path d="M44 10A23 23 0 1 0 53 47 22 22 0 0 1 44 10Z" stroke="none"/>'
             '<path d="M52 8v12m-6-6h12" fill="none"/>',
    "compass": '<path d="M32 4 54 32 32 60 10 32Z" fill="none"/><path d="m39 21-3 15-15 5 7-15Z"/>',
    "pixel": '<path d="M26 5h12v15h15v12H38v19H26V32H11V20h15Z" stroke="none"/>'
             '<path d="M47 38h8v8h-8zm-32-1h6v6h-6z" stroke="none"/>',
    "moon": '<path d="M43 12a22 22 0 1 0 10 31A22 22 0 0 1 43 12Z" stroke="none"/>'
            '<path d="M54 9v12m-6-6h12" fill="none"/>',
    "clock": '<circle cx="32" cy="32" r="23" fill="none"/><path d="M32 15v5m0 24v5M15 32h5m24 0h5'
             'M32 25v9l9 4" fill="none"/>',
    "pick": '<path d="M13 19Q32 7 51 19C58 29 38 54 32 56 26 54 6 29 13 19Z" fill="none"/>'
            '<path d="M29 37V26l11-3v11m-11 3c-11-2-9 8 0 4m11-7c-9-2-8 7 0 4" fill="none" stroke-width="2.5"/>',
    "bow": '<path d="M32 27C5 7 5 45 32 37c27 8 27-30 0-10Z" fill="none"/>'
           '<path d="m28 38-8 13m16-13 8 13" fill="none"/><circle cx="32" cy="32" r="5"/>',
    "headphones": '<path d="M12 39V28c0-27 40-27 40 0v11" fill="none"/>'
                  '<rect x="9" y="31" width="10" height="17" rx="4"/><rect x="45" y="31" width="10" height="17" rx="4"/>',
    "crown": '<path d="m9 22 13 10L32 13l10 19 13-10-5 24H14Zm7 31h32" fill="none"/>',
    "ribbon": '<path d="M32 16c14-13 25-1 15 9-7 6-15 7-15 7s-8-1-15-7c-10-10 1-22 15-9Z" fill="none"/>'
              '<path d="M29 36 17 51l9-2 2 8 6-15 6 15 2-8 9 2-12-15" stroke="none"/>',
    "visor": '<path d="M8 25q25-9 48 0l-4 15q-20 8-40 0Z" fill="none"/>'
             '<path d="m16 29 19-3m1 9h11" fill="none"/>',
}

GESTURES = {
    "idle": '<path d="M0-9v18m-9-9h18"/>',
    "blink": '<path d="M0-9v18m-9-9h18"/>',
    "scanning": '<circle r="10"/><path d="m8 8 7 7"/>',
    "surprised": '<path d="M0-12V2m0 7v1"/>',
    "happy": '<path d="m-10 0 7 7L11-8"/>',
    "warning": '<path d="m0-13 13 21h-26Zm0 7v6m0 4v1"/>',
}

HAIR = (
    "M77 213q-22-95 32-145 35-30 88-27 71-3 110 44 32 41 15 117l19 83-24-9q4 39 20 60"
    "-61 32-116 15l-62 1q-58 11-105-26 29-41 23-100Z",
    "M72 209q-22-92 35-141 46-40 109-29 72 8 96 54 29 55 6 128l23 54-33-9 10 29"
    "q-41 36-88 26l-60 1q-54 15-103-28l16-28-32 10Z",
    "M77 210q-19-92 29-138 42-41 110-31 70 5 100 55 26 46 3 120 30 34 42 84"
    "l-26-10q-3 35 16 40-55 34-121 18l-71 2q-55 20-103-16 25-22 17-46l-24 9Z",
)

MOUTHS = {
    "idle": '<path d="M189 222q11 9 22-1" fill="none"/>',
    "blink": '<path d="M189 222q11 9 22-1" fill="none"/>',
    "scanning": '<path d="M193 225q8-3 14 0" fill="none"/>',
    "surprised": '<ellipse cx="201" cy="226" rx="9" ry="11" fill="#ad566e"/>',
    "happy": '<path d="M186 220q14 4 28-1-3 18-14 18t-14-17Z" fill="#a64f6c"/>',
    "warning": '<path d="M192 225q9-5 18 0" fill="none"/>',
}


def _mix(first: str, second: str, share: float) -> str:
    first_rgb = bytes.fromhex(first[1:])
    second_rgb = bytes.fromhex(second[1:])
    result = bytes(round(a * (1 - share) + b * share) for a, b in zip(first_rgb, second_rgb))
    return "#" + result.hex()


def _eye(mood: str, transform: str, gaze: int) -> str:
    if mood in {"happy", "blink"}:
        curve = "M1 17Q16 0 32 14" if mood == "happy" else "M1 13q15 11 31-1"
        return (f'<g transform="{transform}" fill="none" stroke="#343451" stroke-width="3.8">'
                f'<path d="{curve}m-30 1-4-2"/></g>')

    outline = {
        "idle": "M0 13Q13 0 27 7q6 3 8 8-8 15-22 13Q3 25 0 13Z",
        "scanning": "M0 13q18-8 34 2-5 13-21 13Q4 25 0 13Z",
        "surprised": "M0 13Q13-5 28 5q5 4 7 11-8 19-23 15Q3 28 0 13Z",
        "warning": "M1 12 34 15q-7 14-21 13Q4 25 1 12Z",
    }[mood]
    upper = {
        "idle": "M0 13Q13 0 27 7q6 3 8 8",
        "scanning": "M0 13q18-8 34 2",
        "surprised": "M0 13Q13-5 28 5q5 4 7 11",
        "warning": "M1 12 34 15",
    }[mood]
    return f"""
      <g transform="{transform}">
        <path d="{outline}" fill="#fff9f7" stroke="#534763" stroke-width="1.4"/>
        <g transform="translate({gaze} 0)">
          <ellipse cx="17" cy="17" rx="8.8" ry="10.5" fill="url(#iris)"/>
          <ellipse cx="17" cy="17" rx="3.7" ry="5.2" fill="#232742"/>
          <circle cx="13.8" cy="12.7" r="3.1" fill="white"/>
          <circle cx="21.6" cy="22.1" r="1.6" fill="white" opacity=".84"/>
        </g>
        <path d="{upper}" fill="none" stroke="#35334f" stroke-width="2.8"/>
      </g>
    """


def sprite(preset: Preset, mood: str) -> bytes:
    accent, secondary, hair = preset.accent, preset.secondary, preset.hair
    pale = _mix(accent, "#FFFFFF", .88)
    soft = _mix(secondary, "#FFFFFF", .45)
    dark_hair = _mix(hair, "#202039", .46)
    hair_highlight = _mix(hair, "#FFFFFF", .46)
    trim = "#E7BE78" if preset.motif in {"clock", "crown"} else _mix(accent, "#FFFFFF", .27)
    brow = {
        "warning": "M145 166q15-1 27 7m56 0q12-8 25-7",
        "surprised": "M145 158q14-10 28-3m54 0q13-7 27 3",
    }.get(mood, "M146 163q12-6 25-2m58 0q14-5 25 2")
    shadow = "M109 179q-5-49 45-78l103-1q28 31 34 77c-15 7-31 4-47-7l-19-27q-32 31-76 35l12-15q-16 13-52 16Z"
    hair_index = len(preset.folder) % len(HAIR)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400"
    stroke-linecap="round" stroke-linejoin="round">
  <defs>
    <linearGradient id="back" x1="0" y1="0" x2="1" y2="1" gradientUnits="objectBoundingBox">
      <stop stop-color="{pale}"/><stop offset="1" stop-color="{soft}"/>
    </linearGradient>
    <linearGradient id="hair" x1="0" y1="0" x2="0" y2="1">
      <stop stop-color="{hair}"/><stop offset="1" stop-color="{dark_hair}"/>
    </linearGradient>
    <linearGradient id="skin" x1="0" y1="0" x2="0" y2="1">
      <stop stop-color="#fff0e9"/><stop offset="1" stop-color="#f3c5cb"/>
    </linearGradient>
    <linearGradient id="coat" x1="0" y1="0" x2="1" y2="1">
      <stop stop-color="{accent}"/><stop offset="1" stop-color="{_mix(accent, '#2A2945', .43)}"/>
    </linearGradient>
    <linearGradient id="iris" x1="0" y1="0" x2="0" y2="1">
      <stop stop-color="{dark_hair}"/><stop offset="1" stop-color="{trim}"/>
    </linearGradient>
  </defs>
  <circle cx="200" cy="197" r="160" fill="url(#back)" opacity=".63"/>
  <circle cx="200" cy="197" r="169" fill="none" stroke="{trim}" stroke-width="1.5" opacity=".46"/>
  <circle cx="200" cy="197" r="151" fill="none" stroke="#ffffff" stroke-width="2" opacity=".58"/>
  <ellipse cx="199" cy="356" rx="122" ry="16" fill="{accent}" opacity=".10"/>
  <path d="{HAIR[hair_index]}" fill="url(#hair)" stroke="{dark_hair}" stroke-width="2.6"/>
  <path d="M96 204q13 66-9 105c20-7 26-18 32-38m177-72q-6 76 27 107"
        fill="none" stroke="{hair_highlight}" stroke-opacity=".5" stroke-width="2.5"/>
  <path d="M104 339q12-49 64-69l63-1q52 13 64 70c-17 18-53 29-95 29s-79-10-96-29Z"
        fill="url(#coat)" stroke="{dark_hair}" stroke-width="2.6"/>
  <path d="M114 336q20-15 34-16m105 0q17 4 31 16" fill="none" stroke="#fff" stroke-opacity=".37" stroke-width="2"/>
  <path d="M172 269q15-18 14-31h29q-2 21 14 31l-28 23Z"
        fill="url(#skin)" stroke="#be8297" stroke-width="1.4"/>
  <path d="m171 266 29 24 31-24 13 15-27 30-17-13-17 13-25-31Z"
        fill="#fff8fc" stroke="{dark_hair}" stroke-width="1.5"/>
  <path d="M189 306q11-9 22 0l-5 23h-12Z" fill="{secondary}" stroke="{dark_hair}" stroke-width="1.2"/>
  <circle cx="200" cy="310" r="4.6" fill="{trim}"/>
  <path d="M121 177q-19-9-20 13t25 22m147-35q20-8 22 13t-26 23"
        fill="url(#skin)" stroke="#b98299" stroke-width="2.1"/>
  <path d="M117 164q1-62 82-70 76 3 82 70l-5 43c-5 31-27 46-53 54q-22 8-44 0c-33-11-56-27-59-55Z"
        fill="url(#skin)" stroke="#ad7c95" stroke-width="2.2"/>
  <path d="{shadow}" fill="#ce9db4" opacity=".45" transform="translate(0 4)"/>
  <path d="{brow}" fill="none" stroke="#70516c" stroke-width="2.8"/>
  {_eye(mood, "translate(137 174)", 2 if mood == "scanning" else 0)}
  {_eye(mood, "translate(263 174) scale(-1 1)", -2 if mood == "scanning" else 0)}
  <ellipse cx="143" cy="212" rx="12" ry="5" fill="#e58ba7" opacity=".46"/>
  <ellipse cx="258" cy="212" rx="12" ry="5" fill="#e58ba7" opacity=".46"/>
  <path d="M197 207q3 4 7 1" fill="none" stroke="#d697a8" stroke-width="1.7"/>
  <g stroke="#894b66" stroke-width="2.5">{MOUTHS[mood]}</g>
  <path d="M101 184q-7-56 22-91 23-28 68-38 72-10 107 43 24 36 8 87l-15-11-22-9
        q-24-11-45-48-26 41-69 53l13-17q-25 21-52 26l-7 25Z"
        fill="url(#hair)" stroke="{dark_hair}" stroke-width="2.4"/>
  <path d="M119 151q25-62 88-78m-56 74q25-23 42-53m42-14q45 11 58 49"
        fill="none" stroke="{hair_highlight}" stroke-width="3.4" opacity=".64"/>
  <path d="M113 176q-5 63 12 92-18-5-25-34l-3 14q-10-32 4-70m196-4q13 30 4 70l-4-14
        q-10 30-22 39 13-38 10-93" fill="url(#hair)" stroke="{dark_hair}" stroke-width="2"/>
  <circle cx="297" cy="112" r="31" fill="#fffafd" stroke="{trim}" stroke-width="2.2"/>
  <g transform="translate(274 89) scale(.72)" fill="{accent}" stroke="{accent}" stroke-width="3.8">{MOTIFS[preset.motif]}</g>
  <circle cx="76" cy="153" r="20" fill="#fff" opacity=".84"/>
  <g transform="translate(76 153)" fill="none" stroke="{accent}" stroke-width="2.5">{GESTURES[mood]}</g>
  <circle cx="337" cy="220" r="4" fill="{trim}" opacity=".72"/>
  <circle cx="62" cy="251" r="3" fill="{trim}" opacity=".67"/>
</svg>
""".encode("utf-8")
