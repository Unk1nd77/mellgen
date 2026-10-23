"""Где что лежит. Футажи берутся из сайта Бурмалды (другой проект) только на чтение."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEMES = os.environ.get("MELLGEN_MEMES", os.path.expanduser("~/Downloads/sand-jar/site/memes"))
SITE = os.path.dirname(MEMES)
BG = os.path.join(ROOT, "assets", "bg")
SFX = os.path.join(ROOT, "engine", "sfx")
WORDS = os.path.join(ROOT, "catalog", "words.json")
