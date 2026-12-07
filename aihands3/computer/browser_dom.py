import logging
import re
from pathlib import Path
from typing import Any

from langchain_core.tools import tool
from playwright.async_api import async_playwright

logger = logging.getLogger(__name__)

# Persistent browser state
_playwright = None
_context = None
_page = None

# Information from the most recent DOM inspection
_element_cache: dict[str, dict[str, Any]] = {}

KEY_MAP: dict[str, str] = {
    "ENTER": "Enter",
    "TAB": "Tab",
    "ESC": "Escape",
    "ESCAPE": "Escape",
    "ARROWDOWN": "ArrowDown",
    "ARROWUP": "ArrowUp",
}


def _invalidate_cache() -> None:
    """Clear cached DOM elements whenever page state or URL may have changed."""
    global _element_cache
    _element_cache = {}


async def _reset_browser() -> None:
    """Safely tear down dead or stale Playwright resources."""
    global _playwright, _context, _page

    _invalidate_cache()
    _page = None

    if _context is not None:
        try:
            await _context.close()
        except Exception as exc:
            logger.debug("Ignoring error while closing browser context: %s", exc)
        _context = None

    if _playwright is not None:
        try:
            await _playwright.stop()
        except Exception as exc:
            logger.debug("Ignoring error while stopping Playwright: %s", exc)
        _playwright = None


async def _is_context_alive() -> bool:
    """Check whether the persistent context and underlying browser are still usable."""
    if _context is None:
        return False

    try:
        browser = _context.browser
        if browser is not None and not browser.is_connected():
            return False
        # Accessing pages forces a check against the closed/crashed target
        _ = _context.pages
        return True
    except Exception:
        return False


async def get_browser_page():
    """Return a live Playwright Page, recovering automatically if closed or crashed."""
    global _playwright, _context, _page

    if not await _is_context_alive():
        await _reset_browser()

    if _context is None:
        _playwright = await async_playwright().start()
        profile_path = str(Path("browser_profile").resolve())
        _context = await _playwright.chromium.launch_persistent_context(
            user_data_dir=profile_path,
            headless=False,
            viewport={"width": 1366, "height": 768},
        )

    if _page is None or _page.is_closed():
        live_pages = [p for p in _context.pages if not p.is_closed()]
        _page = live_pages[-1] if live_pages else await _context.new_page()

    return _page


# TOOL 1: Open website
@tool
async def browser_open(url: str):
    """Open a website in the controlled Chromium browser."""
    if not url.startswith(("https://", "http://")):
        return "Only HTTP and HTTPS URLs are permitted."

    _invalidate_cache()
    page = await get_browser_page()

    await page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=30000,
    )
    _invalidate_cache()

    return {
        "success": True,
        "url": page.url,
        "title": await page.title(),
    }


# TOOL 2: Inspect webpage DOM
@tool
async def browser_inspect():
    """
    Inspect visible interactive DOM elements.

    Returns element IDs, tags, roles, accessible names,
    placeholders and input types.
    """
    global _element_cache

    page = await get_browser_page()

    elements = await page.evaluate("""
    () => {
        const selectors = [
            'button',
            'a',
            'input',
            'textarea',
            'select',
            '[role="button"]',
            '[role="textbox"]',
            '[contenteditable="true"]'
        ];

        const nodes = document.querySelectorAll(
            selectors.join(',')
        );

        const results = [];

        nodes.forEach((el) => {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);

            const visible =
                rect.width > 0 &&
                rect.height > 0 &&
                style.display !== 'none' &&
                style.visibility !== 'hidden' &&
                style.opacity !== '0';

            if (!visible) return;

            const id = `agent-${results.length}`;
            el.setAttribute('data-agent-id', id);

            const name =
                el.getAttribute('aria-label') ||
                el.getAttribute('placeholder') ||
                el.innerText ||
                el.getAttribute('title') ||
                el.getAttribute('name') ||
                '';

            results.push({
                id: id,
                tag: el.tagName.toLowerCase(),
                role: el.getAttribute('role'),
                name: name.trim().slice(0, 150),
                type: el.getAttribute('type'),
                placeholder: el.getAttribute('placeholder'),
                disabled: el.disabled === true,
                contenteditable:
                    el.getAttribute('contenteditable') === 'true'
            });
        });

        return results.slice(0, 100);
    }
    """)

    _element_cache = {item["id"]: item for item in elements}

    return {
        "url": page.url,
        "title": await page.title(),
        "elements": elements,
    }


# TOOL 3: Click a DOM element
@tool
async def browser_click(element_id: str):
    """Click an element identified by the latest DOM inspection."""
    if not re.fullmatch(r"agent-\d+", element_id):
        return "Invalid element ID."

    element_info = _element_cache.get(element_id)
    if not element_info:
        return "Element not found. Inspect the page again."

    label = element_info["name"].lower()

    # Prevent sensitive actions without a separate approval flow.
    restricted = [
        "send",
        "delete",
        "purchase",
        "buy now",
        "submit",
        "publish",
        "transfer",
        "pay",
        "place order",
    ]

    if any(word in label for word in restricted):
        return "Action requires explicit user confirmation."

    if element_info["disabled"]:
        return "Element is disabled."

    page = await get_browser_page()
    locator = page.locator(f'[data-agent-id="{element_id}"]')

    if await locator.count() != 1:
        _invalidate_cache()
        return "Element is missing or ambiguous. Inspect again."

    await locator.click(timeout=10000)
    # Clicking links or buttons can trigger navigation or dynamic DOM swaps
    _invalidate_cache()

    return {
        "success": True,
        "clicked": label,
        "element_id": element_id,
        "current_url": page.url,
    }


# TOOL 4: Type into a DOM input
@tool
async def browser_type(element_id: str, text: str):
    """Enter text into a webpage input field."""
    if not re.fullmatch(r"agent-\d+", element_id):
        return "Invalid element ID."

    element_info = _element_cache.get(element_id)
    if not element_info:
        return "Element not found. Inspect the page again."

    if element_info["type"] == "password":
        return "Password fields are not permitted."

    allowed_tags = ["input", "textarea"]
    if (
        element_info["tag"] not in allowed_tags
        and not element_info["contenteditable"]
    ):
        return "Target is not a supported text input."

    if element_info["disabled"]:
        return "Input is disabled."

    page = await get_browser_page()
    locator = page.locator(f'[data-agent-id="{element_id}"]')

    if await locator.count() != 1:
        _invalidate_cache()
        return "Element is missing or ambiguous. Inspect again."

    await locator.fill(text, timeout=10000)

    return f"Text entered into {element_id}"


# TOOL 5: Press a key on an element
@tool
async def browser_press(element_id: str, key: str):
    """Press an allowed key while an inspected element is focused."""
    if not re.fullmatch(r"agent-\d+", element_id):
        return "Invalid element ID."

    normalized_key = key.upper().strip()
    playwright_key = KEY_MAP.get(normalized_key)
    if not playwright_key:
        return "Keyboard key is not permitted."

    element_info = _element_cache.get(element_id)
    if not element_info:
        return "Element not found. Inspect the page again."

    if element_info["type"] == "password":
        return "Password fields are not permitted."

    page = await get_browser_page()
    locator = page.locator(f'[data-agent-id="{element_id}"]')

    if await locator.count() != 1:
        _invalidate_cache()
        return "Element is missing or ambiguous."

    await locator.press(playwright_key)

    if playwright_key == "Enter":
        _invalidate_cache()

    return f"Pressed {playwright_key}"