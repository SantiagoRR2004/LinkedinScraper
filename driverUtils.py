from selenium.webdriver.chrome.options import Options
from selenium import webdriver
import subprocess
import atexit
import shutil
import signal
import json
import time
import os

browserProcess = None


def ignoreChromeSingletons(directory: str, names: list[str]) -> list[str]:
    """
    Ignore the Chrome singleton files when copying the user data directory.

    Args:
        - directory (str): The directory being copied.
        - names (list[str]): The names of the files in the directory.

    Returns:
        - list[str]: The names of the files to ignore.
    """
    return {name for name in names if name.startswith("Singleton")}


def endProcess(process: subprocess.Popen) -> None:
    """
    Ends the given process.

    Args:
        - process (subprocess.Popen): The process to end

    Returns:
        - None
    """
    if process.poll() is not None:
        return

    try:
        # Request graceful termination
        process.terminate()

        # Wait up to 5 seconds
        process.wait(timeout=5)

    except subprocess.TimeoutExpired:
        # Force termination if it doesn't exit
        process.kill()
        process.wait(timeout=5)

    # Step 2: Wait for the process to finish
    process.wait()

    # Poll the process
    process.poll()


def createDriver() -> webdriver.Chrome:
    """
    Create a Selenium WebDriver instance for Chrome with remote debugging enabled.

    Args:
        - None

    Returns:
        - webdriver.Chrome: A Selenium WebDriver instance for Chrome.
    """
    global browserProcess

    if browserProcess is not None:
        endProcess(browserProcess)

    src = os.path.expanduser("~/.config/google-chrome")
    dst = os.path.expanduser("~/.config/google-chrome-debug")

    shutil.copytree(
        src,
        dst,
        copy_function=shutil.copy2,
        dirs_exist_ok=True,
        ignore=ignoreChromeSingletons,
    )

    logDirectory = os.path.join(os.path.dirname(__file__), "logs")
    os.makedirs(logDirectory, exist_ok=True)

    chromeLog = open(
        os.path.join(logDirectory, "chrome.log"),
        "a",
        encoding="utf-8",
        buffering=1,
    )

    browserProcess = subprocess.Popen(
        [
            "google-chrome",
            f"--user-data-dir={dst}",
            "--remote-debugging-port=9222",
        ],
        stdout=chromeLog,
        stderr=subprocess.STDOUT,
    )

    time.sleep(2)

    # Check that the browser has a remote debugging port open
    output = subprocess.check_output(
        ["curl", "--silent", "--show-error", "http://127.0.0.1:9222/json/version"]
    )
    json.loads(output.decode("utf-8"))

    # Connect to the browser using Selenium
    options = Options()
    options.add_experimental_option("debuggerAddress", f"127.0.0.1:9222")

    atexit.register(endProcess, browserProcess)

    return webdriver.Chrome(options=options)
