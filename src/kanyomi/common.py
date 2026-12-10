import shutil
import unicodedata
import urllib.request
from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path

_KANJI_RANGES = (
    (0x3400, 0x4DBF),  # CJK Unified Ideographs Extension A
    (0x4E00, 0x9FFF),  # CJK Unified Ideographs
    (0xF900, 0xFAFF),  # CJK Compatibility Ideographs
    (0x20000, 0x2A6DF),  # Extension B
    (0x2A700, 0x2B73F),  # Extension C
    (0x2B740, 0x2B81F),  # Extension D
    (0x2B820, 0x2CEAF),  # Extension E
    (0x2CEB0, 0x2EBEF),  # Extension F
    (0x2EBF0, 0x2EE5F),  # Extension I
    (0x2F800, 0x2FA1F),  # CJK Compatibility Ideographs Supplement
    (0x30000, 0x3134F),  # Extension G
    (0x31350, 0x323AF),  # Extension H
)

KANJI_REGEX = r"\p{Script=Han}"
HIRAGANA_REGEX = r"\p{Script=Hiragana}"
KATAKANA_REGEX = r"\p{Script=Katakana}"


def get_base_form(char: str) -> str:
    """Return the the base form of the given character."""
    return unicodedata.normalize("NFD", char)[0]


def get_dakuten(char: str) -> str:
    """Return the dakuten version of the given character."""
    return unicodedata.normalize("NFC", char + "\u3099")[0]


def get_handakuten(char: str) -> str:
    """Return the handakuten version of the given character."""
    return unicodedata.normalize("NFC", char + "\u309a")[0]


def is_kana(char: str) -> bool:
    """Check whether the given character is a kana."""
    return "ぁ" <= char <= "ゟ" or "゠" <= char <= "ヿ"


def is_kanji(char: str) -> bool:
    """Check whether the given character is a kanji."""
    return any(start <= ord(char) <= end for start, end in _KANJI_RANGES)


def katakana_to_hiragana(text: str) -> str:
    """Convert all katakana in the given text to hiragana."""
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def hiragana_to_katakana(text: str) -> str:
    """Convert all hiragana in the given text to katakana."""
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in text)


def get_data(filename: str) -> Traversable:
    """Return the path to the given data file."""
    return files(__package__).joinpath("data", filename)


def fetch_data(
    url: str, *, cache: str, timeout: int = 60, user_agent: str = "Mozilla/5.0"
) -> Path:
    """Dowload the data from the given URL or resolve from cache."""
    cache_folder = Path("./cache")
    cache_folder.mkdir(parents=True, exist_ok=True)
    cache_file = cache_folder / cache

    if cache_file.exists():
        return cache_file
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})

    with urllib.request.urlopen(request, timeout=timeout) as response:
        with cache_file.open("wb") as file:
            shutil.copyfileobj(response, file)

    return cache_file
