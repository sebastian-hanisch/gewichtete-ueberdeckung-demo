"""Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste) und Zufalls-Seed-Button.

Die Regler stehen bei der Hauptansicht und den Experimenten; die Presets setzen sie alle. Die Regler der Instanz, die bei
manchen Familien nicht gezeigt werden (Kunden n, Lückenoptionen, Zufalls-Seed), behalten ihren Wert in `KEPT`, damit ein
ausgeblendeter Regler beim Wiedererscheinen nicht auf seinen Mindestwert fällt."""

import random
from dataclasses import dataclass

import streamlit as st

import gwu_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


def _as_bool(raw) -> bool:
    if isinstance(raw, bool):
        return raw
    if raw in ("1", "True", "true"):
        return True
    if raw in ("0", "False", "false"):
        return False
    raise ValueError(raw)


DEFAULTS = C.PRESETS[next(iter(C.PRESETS))]
E1_STEP_MAX = 27     # Zustände des größten Baums in Experiment 1 (ohne Kürzen: 26 Knoten + Wurzel); die App begrenzt je Lauf


def _choice(url_param, key, choices):
    return SettingSpec(url_param, str, DEFAULTS[key], choices=tuple(choices))


def _number(url_param, key, lo, hi):
    return SettingSpec(url_param, int, DEFAULTS[key], lo, hi)


SETTING_SPECS = {
    "familie": _choice("familie", "familie", C.FAMILY_LABELS),
    "n": _number("n", "n", C.N_MIN, C.N_MAX),
    "gaps": SettingSpec("luecken", int, DEFAULTS["gaps"], choices=C.GAP_CHOICES),
    "seed": _number("seed", "seed", 0, C.SEED_MAX),
    "verfahren": _choice("verfahren", "verfahren", C.METHODS),
    "e1_bound": _choice("hand", "e1_bound", C.E1_BOUNDS),
    "e1_order": _choice("handfolge", "e1_order", ("nummer", "kosten")),
    "e1_step": _number("zustand", "e1_step", 1, E1_STEP_MAX),
    "e2_view": _choice("verteilung", "e2_view", ("anteil", "wurzel", "beide", "lp", "lp_faul", "lp_faul_stopp")),
    "e3_strategy": _choice("lp", "e3_strategy", C.E3_STRATEGIES),
    "e3_stop": SettingSpec("stopp", _as_bool, DEFAULTS["e3_stop"]),
    "e4_bound": _choice("schranke", "e4_bound", C.E4_BOUNDS),
    "e4_order": _choice("folge", "e4_order", C.ORDER_LABELS),
    "e4_start": _choice("start", "e4_start", C.E4_STARTS),
}
PRESET_KEYS = {key: key for key in SETTING_SPECS}
KEPT = {"n": "_kept_n", "gaps": "_kept_gaps", "seed": "_kept_seed"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state and state_key not in KEPT:
            st.session_state[state_key] = spec.default
    for state_key, kept_key in KEPT.items():
        if kept_key not in st.session_state:
            st.session_state[kept_key] = st.session_state.get(state_key, SETTING_SPECS[state_key].default)


def seed_widget(state_key):
    """Unmittelbar vor einem ausblendbaren Regler: den gemerkten Wert in den Regler legen."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state[KEPT[state_key]]


def keep_widget(state_key):
    """Nach dem Zeichnen: den Wert für spätere Läufe merken."""
    st.session_state[KEPT[state_key]] = st.session_state[state_key]


def current(state_key):
    """Aktueller Wert eines Reglers, auch wenn er gerade ausgeblendet ist."""
    if state_key in st.session_state:
        return st.session_state[state_key]
    if state_key in KEPT:
        return st.session_state.get(KEPT[state_key], SETTING_SPECS[state_key].default)
    return SETTING_SPECS[state_key].default


def _set(state_key, value):
    """Einen Wert setzen; für ausblendbare Regler nur den Merker (der Regler liest ihn vor dem nächsten Zeichnen)."""
    if state_key in KEPT:
        st.session_state[KEPT[state_key]] = value
        st.session_state.pop(state_key, None)
    else:
        st.session_state[state_key] = value


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def parse_value(spec: SettingSpec, raw):
    """Ein Wert aus der Adresszeile: umgewandelt, auf die Grenzen begrenzt; ungültig -> None."""
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.choices is not None and value not in spec.choices:
        return None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse_value(spec, qp[spec.url_param])
            if value is not None:
                _set(state_key, value)
    st.session_state["permalink_loaded"] = True


def sync_query_params():
    """Die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, spec in SETTING_SPECS.items():
            value = current(state_key)
            st.query_params[spec.url_param] = ("1" if value else "0") if isinstance(value, bool) else str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            _set(state_key, C.PRESETS[name][key])


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem aktuellen Wert; ein ausgeblendeter Regler zählt mit seinem gemerkten Wert."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(current(state_key) == preset.get(preset_key_of.get(state_key), spec.default)
               for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel in alle Regler laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""),
                  key=f"preset_{name}", type="primary" if aktiv == name else "secondary")


def reset_step():
    """Beim Wechsel der Schranke oder Reihenfolge in Experiment 1 beginnt der Ablauf von vorn."""
    st.session_state["e1_step"] = 1


def randomize_seed():
    _set("seed", random.randint(0, C.SEED_MAX))
