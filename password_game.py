import os
import re
import time
import keyboard
import requests
import ddddocr
import chess
import chess.engine

from datetime import datetime
from dotenv import load_dotenv
from google import genai
from google.genai import types

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


load_dotenv()


# ============================================================
# CONFIG
# ============================================================

STOCKFISH_PATH = os.getenv("STOCKFISH_PATH")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

CHESS_DATA_URL = (
    "https://raw.githubusercontent.com/"
    "Mabi19/password-game-tas/main/chess.ts"
)
# TODO 2 PART 1
ELEMENTS = {
    "H": 1, "He": 2, "Li": 3, "Be": 4, "B": 5, "C": 6,
    "N": 7, "O": 8, "F": 9, "Ne": 10, "Na": 11, "Mg": 12,
    "Al": 13, "Si": 14, "P": 15, "S": 16, "Cl": 17, "Ar": 18,
    "K": 19, "Ca": 20, "Sc": 21, "Ti": 22, "V": 23, "Cr": 24,
    "Mn": 25, "Fe": 26, "Co": 27, "Ni": 28, "Cu": 29, "Zn": 30,
    "Ga": 31, "Ge": 32, "As": 33, "Se": 34, "Br": 35, "Kr": 36,
    "Rb": 37, "Sr": 38, "Y": 39, "Zr": 40, "Nb": 41, "Mo": 42,
    "Tc": 43, "Ru": 44, "Rh": 45, "Pd": 46, "Ag": 47, "Cd": 48,
    "In": 49, "Sn": 50, "Sb": 51, "Te": 52, "I": 53, "Xe": 54,
    "Cs": 55, "Ba": 56, "La": 57, "Ce": 58, "Pr": 59, "Nd": 60,
    "Pm": 61, "Sm": 62, "Eu": 63, "Gd": 64, "Tb": 65, "Dy": 66,
    "Ho": 67, "Er": 68, "Tm": 69, "Yb": 70, "Lu": 71, "Hf": 72,
    "Ta": 73, "W": 74, "Re": 75, "Os": 76, "Ir": 77, "Pt": 78,
    "Au": 79, "Hg": 80, "Tl": 81, "Pb": 82, "Bi": 83, "Po": 84,
    "At": 85, "Rn": 86, "Fr": 87, "Ra": 88, "Ac": 89, "Th": 90,
    "Pa": 91, "U": 92, "Np": 93, "Pu": 94, "Am": 95, "Cm": 96,
    "Bk": 97, "Cf": 98, "Es": 99, "Fm": 100, "Md": 101,
    "No": 102, "Lr": 103, "Rf": 104, "Db": 105, "Sg": 106,
    "Bh": 107, "Hs": 108, "Mt": 109, "Ds": 110, "Rg": 111,
    "Cn": 112, "Nh": 113, "Fl": 114, "Mc": 115, "Lv": 116,
    "Ts": 117, "Og": 118
}

# TODO 2 PART 2
SAFE_ELEMENTS = {
    "H": 1, "He": 2, "Be": 4, "B": 5,
    "N": 7, "O": 8, "F": 9, "Ne": 10, "Na": 11,
    "Al": 13, "Si": 14, "P": 15, "S": 16, "Ar": 18,
    "K": 19, "Sc": 21, "Ti": 22, "Fe": 26, "Ni": 28, "Zn": 30,
    "Ga": 31, "Ge": 32, "As": 33, "Se": 34, "Br": 35, "Kr": 36,
    "Rb": 37, "Sr": 38, "Y": 39, "Zr": 40, "Nb": 41,
    "Tc": 43, "Ru": 44, "Rh": 45, "Pd": 46, "Ag": 47,
    "Sn": 50, "Sb": 51, "Te": 52,
    "Ba": 56, "Pr": 59, "Nd": 60,
    "Pm": 61, "Sm": 62, "Eu": 63, "Gd": 64, "Tb": 65,
    "Ho": 67, "Er": 68, "Tm": 69, "Yb": 70, "Hf": 72,
    "Ta": 73, "W": 74, "Re": 75, "Os": 76, "Pt": 78,
    "Au": 79, "Hg": 80, "Tl": 81, "Pb": 82, "Bi": 83, "Po": 84,
    "At": 85, "Rn": 86, "Fr": 87, "Ra": 88, "Ac": 89, "Th": 90,
    "Pa": 91, "U": 92, "Np": 93, "Pu": 94, "Am": 95,
    "Bk": 97, "Es": 99, "Fm": 100,
    "No": 102, "Rf": 104, "Sg": 106,
    "Bh": 107, "Hs": 108, "Rg": 111,
    "Nh": 113, "Fl": 114, "Ts": 117, "Og": 118
}


# ============================================================
# BROWSER
# ============================================================

def setup_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_experimental_option(
        "excludeSwitches",
        ["enable-automation"]
    )
    options.add_experimental_option(
        "detach",
        True
    )

    return webdriver.Chrome(options=options)


def inject_password_html(driver, html_content):
    wait = WebDriverWait(driver, 10)

    editor = wait.until(
        EC.presence_of_element_located(
            (
                By.CSS_SELECTOR,
                'div[contenteditable="true"], .ProseMirror'
            )
        )
    )

    driver.execute_script(
        """
        arguments[0].innerHTML = arguments[1];
        arguments[0].dispatchEvent(
            new Event('input', { bubbles: true })
        );
        """,
        editor,
        html_content
    )

# ============================================================
# DIGIT HELPERS
# ============================================================

def get_digit_sum(text):
    return sum(
        int(d)
        for d in re.findall(r"\d", text)
    )


def get_balanced_digits(target_sum):
    if target_sum < 0:
        raise ValueError(
            f"Cannot create digits for negative sum: {target_sum}"
        )

    digits = ""

    while target_sum > 0:
        if target_sum >= 9:
            digits += "9"
            target_sum -= 9
        else:
            digits += str(target_sum)
            target_sum = 0

    return digits


# ============================================================
# APPEND TEXT
# ============================================================

def append_text(driver, current_text, text):
    for char in text:
        current_text += char

        inject_password_html(
            driver,
            current_text
        )

        time.sleep(0.1)

    return current_text


# ============================================================
# RULE 10 - CAPTCHA
# ============================================================

def solve_captcha(driver):
    wait = WebDriverWait(driver, 10)

    captcha_img = wait.until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "img.captcha-img")
        )
    )

    time.sleep(1.5)

    image_bytes = captcha_img.screenshot_as_png

    ocr = ddddocr.DdddOcr(show_ad=False)

    return ocr.classification(image_bytes)


# ============================================================
# RULE 11 - WORDLE
# ============================================================

def get_todays_wordle():
    today = datetime.now().strftime("%Y-%m-%d")

    url = (
        f"https://www.nytimes.com/"
        f"svc/wordle/v2/{today}.json"
    )

    try:
        response = requests.get(
            url,
            timeout=10
        )

        if response.status_code == 200:
            return response.json().get(
                "solution",
                ""
            )

        return ""

    except requests.RequestException as e:
        print(f"Wordle error: {e}")
        return ""


# ============================================================
# RULE 14 - COUNTRY
# ============================================================

def solve_street_view(driver):
    wait = WebDriverWait(driver, 10)

    map_frame = wait.until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "iframe")
        )
    )

    print("Press ALT+M when Street View is ready.")
    keyboard.wait("alt+m")

    print("Sending Street View image to Gemini...")

    image_bytes = map_frame.screenshot_as_png

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is missing from .env"
        )

    client = genai.Client(
        api_key=GEMINI_API_KEY
    )

    try:
        response = client.models.generate_content(
            model="gemini-3.7-flash",
            contents=[
                types.Part.from_bytes(
                    data=image_bytes,
                    mime_type="image/png"
                ),
                """
Identify the country shown in this
Google Street View image.

Return ONLY the official country name.

No explanation.
No punctuation.
No confidence score.
no capital letters
No extra text.
"""
            ]
        )

        country = " ".join(
            response.text.strip().split()
        )

        if not country:
            raise RuntimeError(
                "Gemini returned an empty response."
            )

        print(f"Country: {country.lower()}")

        return country.lower()

    except Exception as e:
        print(
            f"Gemini error: "
            f"{type(e).__name__}: {e}"
        )

        return "senegal"

# TODO 1

# ============================================================
# RULE 16 - CHESS 
# ============================================================

def get_chess_puzzle_id(driver):
    print("Waiting for chess puzzle...")

    wait = WebDriverWait(driver, 15)

    chess_image = wait.until(
        EC.presence_of_element_located(
            (
                By.CSS_SELECTOR,
                "img.chess-img"
            )
        )
    )

    src = chess_image.get_attribute("src")

    print(f"Chess image: {src}")

    match = re.search(
        r"/puzzle(\d+)\.svg(?:\?.*)?$",
        src
    )

    if not match:
        raise RuntimeError(
            f"Could not extract puzzle ID from: {src}"
        )

    puzzle_id = int(match.group(1))

    print(f"Puzzle ID: {puzzle_id}")

    return puzzle_id


# CHESS FENS

def get_chess_fens():
    print("Downloading chess positions")

    response = requests.get(
        CHESS_DATA_URL,
        timeout=15
    )

    response.raise_for_status()

    source = response.text

    fens = re.findall(
        r"fen:\s*['\"]([^'\"]+)['\"]",
        source
    )

    if not fens:
        raise RuntimeError(
            "No chess FENs found."
        )

    print(f"Loaded {len(fens)} chess positions.")

    return fens

# STOCKFISH

def solve_chess(driver):
    if not STOCKFISH_PATH:
        raise RuntimeError(
            "STOCKFISH_PATH is missing from .env"
        )

    if not os.path.isfile(STOCKFISH_PATH):
        raise FileNotFoundError(
            f"Stockfish not found:\n{STOCKFISH_PATH}"
        )

    puzzle_id = get_chess_puzzle_id(driver)

    fens = get_chess_fens()

    if puzzle_id >= len(fens):
        raise RuntimeError(
            f"Puzzle {puzzle_id} is outside "
            f"the FEN list."
        )

    fen = fens[puzzle_id]

    print("Building chess board from FEN...")

    board = chess.Board(fen)

    print("Starting local Stockfish...")

    engine = chess.engine.SimpleEngine.popen_uci(
        STOCKFISH_PATH
    )

    try:
        result = engine.analyse(
            board,
            chess.engine.Limit(
                depth=20
            )
        )

        best_move = result["pv"][0]

        san_move = board.san(best_move)

    finally:
        engine.quit()

    print(f"Chess answer: {san_move}")

    return san_move


# ============================================================
# RULE 17 - PAUL EGG
# ============================================================

def add_paul(driver, current_text):
    return append_text(driver, current_text, "🥚")

#TODO 2 

# ============================================================
# RULE 18 - ELEMENTS
# ============================================================

def scan_for_existing_elements(text):
    found_elements = []
    total_value = 0
    i = 0

    while i < len(text):
        if i + 1 < len(text) and text[i:i+2] in ELEMENTS:
            symbol = text[i:i+2]
            found_elements.append(symbol)
            total_value += ELEMENTS[symbol]
            i += 2
        elif text[i] in ELEMENTS:
            symbol = text[i]
            found_elements.append(symbol)
            total_value += ELEMENTS[symbol]
            i += 1
        else:
            i += 1

    return found_elements, total_value


def solve_element_rule(driver, current_text):
    existing_elements, current_total = scan_for_existing_elements(current_text)

    print(f"Detected existing elements: {existing_elements}")
    print(f"Current element total: {current_total}")

    remaining = 200 - current_total

    if remaining < 0:
        raise RuntimeError(
            f"Existing element total ({current_total}) exceeds 200."
        )

    if remaining == 0:
        print("Element sum is already exactly 200.")
        return current_text

    dp = {0: []}

    for total in range(remaining + 1):
        if total not in dp:
            continue

        for symbol, value in SAFE_ELEMENTS.items():
            new_total = total + value

            if new_total > remaining:
                continue

            candidate = dp[total] + [symbol]

            if (
                new_total not in dp
                or len(candidate) < len(dp[new_total])
            ):
                dp[new_total] = candidate

    if remaining not in dp:
        raise RuntimeError(
            f"Could not make element total {remaining}"
        )

    extra_elements = dp[remaining]

    print(f"Adding safe elements: {' '.join(extra_elements)}")

    for symbol in extra_elements:
        current_text = append_text(
            driver,
            current_text,
            symbol
        )

    return current_text


# ============================================================
# REPLACE FILLER
# ============================================================

def replace_filler(
    driver,
    current_text,
    filler_start,
    filler_end,
    new_filler
):
    current_text = (
        current_text[:filler_start]
        + new_filler
        + current_text[filler_end:]
    )

    inject_password_html(
        driver,
        current_text
    )

    time.sleep(0.2)

    new_filler_end = filler_start + len(new_filler)

    return current_text, new_filler_end


# ============================================================
# RULE 19 - BOLD VOWELS
# ============================================================

# TODO 3 
def make_vowels_bold_html(text):
    
    return re.sub(r'([aeiouyAEIOUY])', r'<b>\1</b>', text)


def solve_rule_19(driver, current_text):
    print("Applying Rule 19: Bolding all vowels via HTML...")
    html_text = make_vowels_bold_html(current_text)
    
    inject_password_html(driver, html_text)
    
    return current_text

# ============================================================
# RULE 20 - PUT OUT THE FIRE
# ============================================================

# TODO 4

def extinguish_fire(driver, perfect_text):
    
    html_text = make_vowels_bold_html(perfect_text)
    
    inject_password_html(driver, html_text)

# ============================================================
# RULE 21 - NOT STRONG ENOUGH
# ============================================================

# TODO 5

def make_password_strong(driver, current_text):

    strong_text = current_text + "🏋️‍♂️ 🏋️‍♂️ 🏋️‍♂️"
    
    html_text = make_vowels_bold_html(strong_text)
    inject_password_html(driver, html_text)
    
    return strong_text


# ============================================================
# MAIN BOT
# ============================================================

def simulate_bot_typing(driver):

    current_text = ""

    # --------------------------------------------------------
    # EXISTING PASSWORD
    # --------------------------------------------------------

    initial_chunks = [
        "zamyt",
        "997",
        "!",
        "XXXV",
        "january",
        "pepsi",
        "He",
        "🌒"
    ]

    for chunk in initial_chunks:

        current_text = append_text(
            driver,
            current_text,
            chunk
        )

        time.sleep(1.2)

    # --------------------------------------------------------
    # RULE 10 - CAPTCHA
    # --------------------------------------------------------

    print("Solving CAPTCHA...")

    captcha_text = solve_captcha(driver)

    current_text = current_text.replace(
        "997",
        ""
    )

    current_text = append_text(
        driver,
        current_text,
        captcha_text
    )

    time.sleep(1.2)

    # --------------------------------------------------------
    # RULE 5 - INITIAL FILLER
    # --------------------------------------------------------

    current_digit_sum = get_digit_sum(
        current_text
    )

    print(
        f"Digit sum after CAPTCHA: "
        f"{current_digit_sum}"
    )

    if current_digit_sum > 25:
        raise RuntimeError(
            "CAPTCHA already makes the digit "
            "sum greater than 25."
        )

    initial_filler_sum = 25 - current_digit_sum

    filler_digits = get_balanced_digits(
        initial_filler_sum
    )

    print(
        f"Initial filler: "
        f"{filler_digits}"
    )

    filler_start = len(current_text)

    current_text = append_text(
        driver,
        current_text,
        filler_digits
    )

    filler_end = len(current_text)

    print(
        f"Digit sum now: "
        f"{get_digit_sum(current_text)}"
    )

    time.sleep(1.2)

    # --------------------------------------------------------
    # RULE 11 - WORDLE
    # --------------------------------------------------------

    print("Getting today's Wordle...")

    wordle_answer = get_todays_wordle()

    current_text = append_text(
        driver,
        current_text,
        wordle_answer
    )

    time.sleep(1.2)

    # --------------------------------------------------------
    # RULE 14 - COUNTRY
    # --------------------------------------------------------

    country_name = solve_street_view(driver)

    current_text = append_text(
        driver,
        current_text,
        country_name
    )

    time.sleep(1.2)

    # --------------------------------------------------------
    # RULE 15 - LEAP YEAR
    # --------------------------------------------------------

    current_text = append_text(
        driver,
        current_text,
        "0"
    )

    time.sleep(1.5)

    # --------------------------------------------------------
    # RULE 16 - CHESS
    # --------------------------------------------------------

    chess_answer = solve_chess(driver)

    chess_digit_sum = get_digit_sum(
        chess_answer
    )

    print(
        f"Chess digit contribution: "
        f"{chess_digit_sum}"
    )

    current_total = get_digit_sum(
        current_text
    )

    filler_total = get_digit_sum(
        filler_digits
    )

    non_filler_total = (
        current_total - filler_total
    )

    print(
        f"Non-filler digit sum: "
        f"{non_filler_total}"
    )

    required_filler_sum = (
        25
        - non_filler_total
        - chess_digit_sum
    )

    if required_filler_sum < 0:
        raise RuntimeError(
            "Chess answer makes the digit sum "
            "greater than 25. Cannot satisfy "
            "Rule 5 with the current password."
        )

    new_filler = get_balanced_digits(
        required_filler_sum
    )

    print(
        f"New filler: "
        f"{new_filler}"
    )

    current_text, filler_end = replace_filler(
        driver,
        current_text,
        filler_start,
        filler_end,
        new_filler
    )

    current_text += chess_answer

    inject_password_html(
        driver,
        current_text
    )

    time.sleep(1.0)

    

    # --------------------------------------------------------
    # RULE 17 - PAUL EGG
    # --------------------------------------------------------

    current_text = add_paul(driver, current_text)

    time.sleep(1.0)

    # --------------------------------------------------------
    # RULE 18 - ELEMENTS
    # --------------------------------------------------------

    current_text = solve_element_rule(driver, current_text)

    time.sleep(1.0)

    # --------------------------------------------------------
    # RULE 19 - BOLD VOWELS
    # --------------------------------------------------------

    current_text = solve_rule_19(driver, current_text)

    time.sleep(1.2)

# --------------------------------------------------------
    # RULE 20 - EXTINGUISH FIRE
    # ----------------------------------------------------
    
    for _ in range(5):
        extinguish_fire(driver, current_text)
        time.sleep(0.5)
    # --------------------------------------------------------
    # RULE 21 - WEIGHTLIFTER GUY
    # ----------------------------------------------------
    
    current_text = make_password_strong(driver, current_text)
    time.sleep(0.5)


# ============================================================
# MAIN
# ============================================================

def main():

    print("Starting Password Game bot...")

    driver = setup_driver()

    print("Opening Password Game...")

    driver.get(
        "https://neal.fun/password-game/"
    )

    print("Press ALT+T to start.")

    keyboard.wait("alt+t")

    print("Bot started.")

    simulate_bot_typing(driver)


if __name__ == "__main__":
    main()