import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


def setup_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    # Disables automated banner flags for a cleaner video recording overlay
    options.add_experimental_option("excludeSwitches", ["enable-automation"])

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    return driver


def inject_password(driver, password_text):

    editor = driver.find_element(By.CLASS_NAME, "password-input")

    driver.execute_script("""
        arguments[0].innerText = arguments[1];
        arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
    """, editor, password_text)


def generic_rules():
    month = "january"
    sponsor = "pepsi"
    roman_numeral = "XXXV"
    digits_for_25 = "997"
    special_char = "!"

    return f"{month}{sponsor}{roman_numeral}{digits_for_25}{special_char}"


def main():
    """
    Main orchestration function to launch the browser, load the game,
    and demonstrate automated solving of the foundational rules.
    """
    driver = setup_driver()

    try:
        # 1. Load Neal.fun Password Game
        driver.get("https://neal.fun/password-game/")
        time.sleep(2)  # Wait for full page hydration

        # 2. Generate the optimal string for early game
        solution = generic_rules()
        print(f"[+] Injecting solution string: {solution}")

        # 3. Inject solution into the editor
        inject_password(driver, solution)

        # Keep browser open long enough to capture screen recording
        time.sleep(10)

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
