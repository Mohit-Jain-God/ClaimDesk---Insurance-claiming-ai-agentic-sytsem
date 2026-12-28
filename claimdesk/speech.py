"""Offline speech. Synchronous eSpeak NG has one global voice and callback."""

import ctypes as c
import io
import wave
from functools import lru_cache
from pathlib import Path
from threading import Lock

from fastapi import HTTPException

_lock = Lock()
_callback = c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_int, c.c_void_p)


@lru_cache(maxsize=1)
def engine():
    import espeakng_loader as loader

    lib = c.CDLL(loader.get_library_path())
    rate = lib.espeak_Initialize(
        2, 0, str(Path(loader.get_data_path()).parent).encode(), 0x8000
    )
    if rate <= 0:
        raise RuntimeError("Voice data unavailable")
    lib.espeak_SetParameter(1, 150, 0)
    lib.espeak_Synth.argtypes = [
        c.c_char_p,
        c.c_size_t,
        c.c_uint,
        c.c_int,
        c.c_uint,
        c.c_uint,
        c.c_void_p,
        c.c_void_p,
    ]
    return lib, rate


def voices():
    with _lock:
        try:
            lib, _ = engine()
            return [
                k
                for k in ("en", "hi", "mr")
                if lib.espeak_SetVoiceByName(k.encode()) == 0
            ]
        except (ImportError, RuntimeError, OSError, AttributeError):
            return []


def synthesize(text, language):
    if language not in voices():
        raise HTTPException(503, "Install the local eSpeak NG voice data.")
    with _lock:
        lib, rate = engine()
        chunks = []

        @_callback
        def collect(samples, count, events):
            if samples and count:
                chunks.append(c.string_at(samples, count * 2))
            return 0

        lib.espeak_SetSynthCallback(collect)
        # eSpeak's English dictionary reads "paise" as "pays". Keep the displayed
        # transcript intact and adapt only the phonetic input to this voice.
        if language == "en":
            text = text.replace(" paise", " pie-say").replace(" paisa", " pie-suh")
        raw = text.encode()
        if (
            lib.espeak_SetVoiceByName(language.encode())
            or lib.espeak_Synth(raw, len(raw) + 1, 0, 1, 0, 1, None, None)
            or not chunks
        ):
            raise HTTPException(
                503, "The local speech engine could not generate audio."
            )
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav:
            wav.setparams((1, 2, rate, 0, "NONE", ""))
            wav.writeframes(b"".join(chunks))
        return buf.getvalue()


def spoken(paise, lang):
    units = {
        "en": ("crore", "lakh", "thousand", "hundred", "rupees", "paise", "zero"),
        "hi": ("करोड़", "लाख", "हज़ार", "सौ", "रुपये", "पैसे", "शून्य"),
        "mr": ("कोटी", "लाख", "हजार", "शे", "रुपये", "पैसे", "शून्य"),
    }[lang]

    def number(n):
        if not n:
            return units[6]
        for digit, label in zip((10000000, 100000, 1000, 100), units):
            if n >= digit:
                if lang == "mr" and digit == 100:
                    hundreds = (
                        "",
                        "शंभर",
                        "दोनशे",
                        "तीनशे",
                        "चारशे",
                        "पाचशे",
                        "सहाशे",
                        "सातशे",
                        "आठशे",
                        "नऊशे",
                    )
                    return hundreds[n // 100] + (
                        " " + number(n % 100) if n % 100 else ""
                    )
                return (
                    number(n // digit)
                    + " "
                    + label
                    + (" " + number(n % digit) if n % digit else "")
                )
        return str(n)

    whole, fraction = divmod(paise, 100)
    rupee, paisa = {
        "en": ("rupee", "paisa"),
        "hi": ("रुपया", "पैसा"),
        "mr": ("रुपया", "पैसा"),
    }[lang]
    phrase = number(whole) + " " + (rupee if whole == 1 else units[4])
    if fraction:
        phrase += (
            (" and " if lang == "en" else " ")
            + number(fraction)
            + " "
            + (paisa if fraction == 1 else units[5])
        )
    return phrase


def script(t, lang, missing):
    a, b, c1, d, e = (
        spoken(t[k], lang)
        for k in ("gross", "insured", "primary", "secondary", "patient")
    )
    if lang == "hi":
        return (
            f"कुल खर्च {a}। अनुमानित बीमा योगदान {b}। प्राथमिक योजना से {c1}। दूसरी योजना से {d}। आपका हिस्सा {e}। यह केवल अनुमान है। स्वीकृति नहीं है। "
            + ("अधूरे दस्तावेज़ों की सूची देखें। " if missing else "")
            + "अपनी पॉलिसी की शर्तें जाँचें।"
        )
    if lang == "mr":
        return (
            f"एकूण खर्च {a}। विम्याचे अंदाजित योगदान {b}। प्राथमिक योजनेतून {c1}। दुसऱ्या योजनेतून {d}। तुमचा हिस्सा {e}। हा केवळ अंदाज आहे। मंजुरी नाही। "
            + ("अपूर्ण कागदपत्रांची यादी पहा। " if missing else "")
            + "विम्याच्या अटी तपासा।"
        )
    return (
        f"Total medical expenses, {a}. Estimated insurance contribution, {b}. Primary plans, {c1}. Secondary plans, {d}. Your estimated share, {e}. This simulation does not guarantee payment. "
        + ("Review missing items on the document checklist. " if missing else "")
        + "Check your benefit schedules before proceeding."
    )
