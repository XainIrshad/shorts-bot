"""Random story ingredients. Each run combines one item from every list,
so the AI is pushed toward a different story every time (millions of combos)."""
import random

GENRES = [
    "mystery", "sci-fi", "folklore legend", "psychological thriller", "wholesome drama",
    "light horror", "historical oddity", "survival", "heist", "time travel",
    "dark comedy", "fable with a moral", "detective", "urban legend", "fantasy",
    "revenge story", "romance with a twist", "ghost story", "con-artist tale", "space adventure",
    "true-crime style fiction", "post-apocalyptic", "fairy tale retold", "medical mystery",
]

SETTINGS = [
    "a lighthouse on a stormy island", "a 24-hour laundromat at 3 AM", "an Arctic research station",
    "a night market in Bangkok", "a forgotten subway platform", "a desert gas station",
    "a cruise ship in fog", "a small-town pawn shop", "a mountain monastery", "a high-rise elevator",
    "a Victorian orphanage", "a Mars colony greenhouse", "an abandoned amusement park",
    "a busy hospital night shift", "a fishing village in Norway", "a 1920s jazz club",
    "a self-driving taxi", "a library that never closes", "a royal court in ancient Persia",
    "a lonely farmhouse in Kansas", "a deep-sea submarine", "a school bus on a snowy road",
    "a Tokyo capsule hotel", "a carnival fortune-teller's tent", "a courtroom during a blackout",
    "a vintage train crossing Siberia", "a wedding where nobody knows the groom",
    "a pet shop after closing time", "an airport stuck in a storm", "a pirate ship in 1715",
]

PROTAGONISTS = [
    "a retired clockmaker", "a teenage delivery rider", "a blind piano tuner", "a night-shift nurse",
    "a failed magician", "a stray dog", "a lonely astronaut", "a grandmother with a secret",
    "a twin who lost her sister", "a con man on his last job", "a shy librarian",
    "a truck driver with insomnia", "a 9-year-old genius", "an old fisherman",
    "a security guard", "a famous chef who lost his taste", "a mail carrier",
    "a soldier coming home", "a street painter", "an AI assistant", "a janitor at a museum",
    "a wedding photographer", "a locksmith", "a beekeeper", "a ghost who doesn't know it's dead",
]

TWISTS = [
    "the narrator was the culprit all along", "the villain turns out to be protecting someone",
    "it was all happening decades in the past", "the hero was the one being hunted",
    "a tiny overlooked detail from the start solves everything", "the 'monster' is misunderstood",
    "the reward was a trap", "two strangers turn out to be connected", "the ending loops to the beginning",
    "the victim planned everything", "the kindest act has an unexpected payoff",
    "the truth is the opposite of what the hook suggested", "an animal saw what humans missed",
    "a message arrives too late — or exactly on time", "the 'ghost' is very much alive",
    "a simple object was the key all along", "the hero chooses to lose on purpose",
]

TONES = [
    "eerie and tense", "heartwarming", "bittersweet", "shocking", "funny and clever",
    "inspiring", "creepy", "suspenseful", "emotional", "mind-bending",
]

VISUAL_STYLES = [
    "cinematic photorealistic film still, dramatic lighting, shallow depth of field",
    "moody digital painting, rich colors, volumetric light",
    "dark atmospheric concept art, high detail",
    "Pixar-style 3D render, soft lighting, expressive",
    "anime key visual, detailed background, vivid colors",
    "vintage 1970s film photo, grain, warm tones",
    "noir style, high contrast, cinematic shadows",
    "storybook watercolor illustration, soft textures",
]


def pick(rng: random.Random | None = None) -> dict:
    rng = rng or random.Random()
    return {
        "genre": rng.choice(GENRES),
        "setting": rng.choice(SETTINGS),
        "protagonist": rng.choice(PROTAGONISTS),
        "twist": rng.choice(TWISTS),
        "tone": rng.choice(TONES),
        "visual_style": rng.choice(VISUAL_STYLES),
    }


def key(seed: dict) -> str:
    return "|".join(seed[k] for k in ("genre", "setting", "protagonist", "twist"))
