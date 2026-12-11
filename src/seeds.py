"""Creepy-story ingredients. Each run combines one item from every list, so every story is different,
while the FORMAT and LOOK stay steady (a recognisable channel, not random content)."""
import random

FORMATS = {
    "confession": (
        "First-person confession ('I...'). An ordinary place, one small detail that is wrong, evidence that "
        "escalates, one chilling realization, and an ending that stays unresolved."
    ),
    "rules": (
        "Rules horror. The narrator reads the strange rules of a job or place ('Rule one: ...'). Give 3-4 short "
        "rules, then what happened the night one was broken. The last line reveals a rule that was missing, or "
        "one that contradicts another."
    ),
    "found_message": (
        "Found message. The narrator finds voicemails, texts, a diary, a tape or a note and reads them out. "
        "Each one is more wrong than the last, and the final one is impossible (dated tomorrow, in the "
        "narrator's own handwriting, sent from their own phone)."
    ),
    "second_person": (
        "Second person ('You wake up at 3:07 AM...'). Put the viewer inside the scene. The ending implicates "
        "the viewer right now, wherever they are watching."
    ),
}

SETTINGS = [
    "a 24-hour laundromat at 3 AM", "a night-shift security booth at an empty mall", "a small-town motel",
    "a lighthouse keeper's cottage", "a ski lodge closed for the season", "a hospital's basement records room",
    "a rural gas station on the night shift", "a new apartment with an extra door", "grandmother's old farmhouse",
    "a babysitting job in a huge glass house", "a long-haul truck stop", "a forest ranger fire tower",
    "an overnight train with one other passenger", "a quiet suburban street where every house looks the same",
    "a parking garage that has one floor too many", "a dental office after hours", "a library's closed wing",
    "a summer camp in winter", "an elevator that stops at a floor with no button", "a lake cabin with no signal",
    "a hotel where the hallway is longer at night", "a drive-thru window at 4 AM", "a radio station's late show",
    "a church bell tower", "a ferry crossing in fog", "a self-storage unit facility", "a wax museum at closing",
    "a call center's night shift", "a snowed-in roadside diner", "a house-sitting job with one locked room",
]

FEARS = [
    "something mimicking a loved one's voice", "being watched through a window", "a reflection that is late",
    "a family member who isn't quite right", "missing time", "a knock that keeps a strange count",
    "footprints that only lead inside", "a photo that changes", "someone who looks exactly like the narrator",
    "a neighbor who never blinks", "a sound coming from inside the walls", "a door that should not exist",
    "a stranger who knows the narrator's name", "a phone call from their own number",
    "the smell of someone who died years ago", "a figure that gets closer each night",
    "everyone else freezing in place", "a child's drawing that predicts the future",
    "the radio describing the narrator's room", "a guest who never leaves the security footage",
]

ENDINGS = [
    "the final line recontextualizes the very first line",
    "the threat was inside all along",
    "the narrator realizes they are the one being described",
    "a tiny detail planted early becomes terrifying",
    "the help that arrives is the thing itself",
    "the rule-breaker was not who we thought",
    "it is happening again, right now",
    "the 'safe' person was never real",
]


def pick(rng: random.Random | None = None) -> dict:
    rng = rng or random.Random()
    fmt = rng.choice(list(FORMATS))
    return {
        "format": fmt,
        "format_desc": FORMATS[fmt],
        "setting": rng.choice(SETTINGS),
        "fear": rng.choice(FEARS),
        "ending": rng.choice(ENDINGS),
    }


def key(seed: dict) -> str:
    return "|".join(seed[k] for k in ("format", "setting", "fear", "ending"))
