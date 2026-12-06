import html
import json
import re
from urllib.parse import parse_qs, unquote, urlparse
from bs4 import BeautifulSoup


def unwrap_url(url: str) -> str:
    parsed = urlparse(url)
    if "l.facebook.com" in parsed.netloc and parsed.path == "/l.php":
        target = parse_qs(parsed.query).get("u", [url])[0]
        return unquote(target)
    if "safelinks.protection.outlook.com" in parsed.netloc:
        target = parse_qs(parsed.query).get("url", [url])[0]
        return unquote(target)
    return url


def html_to_clean_text(raw_html: str) -> str:
    soup = BeautifulSoup(raw_html, "html.parser")

    for tag in soup(["script", "style", "img"]):
        tag.decompose()

    for comment in soup.find_all(string=lambda text: isinstance(text, str) and text.strip().startswith("notionvc:")):
        comment.extract()

    for a in soup.find_all("a", href=True):
        a["href"] = unwrap_url(a["href"])

    for block in soup.find_all(["p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr"]):
        block.append("\n")
    for br in soup.find_all("br"):
        br.replace_with("\n")

    text = soup.get_text()
    text = html.unescape(text).replace("\u00a0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_localized_descriptions(raw_desc: str | dict | None) -> tuple[str | None, str | None]:
    """Returns (description_fi, description_en) with cross-fallback when only one exists."""
    if not raw_desc:
        return None, None

    data: str | dict | None
    if isinstance(raw_desc, str):
        stripped = raw_desc.strip()
        if not stripped:
            return None, None
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError:
            data = stripped
    else:
        data = raw_desc

    fi_text: str | None = None
    en_text: str | None = None

    if isinstance(data, dict):
        if isinstance(data.get("fi"), str) and data["fi"].strip():
            fi_text = html_to_clean_text(data["fi"]) or None
        if isinstance(data.get("en"), str) and data["en"].strip():
            en_text = html_to_clean_text(data["en"]) or None

        if not fi_text and not en_text:
            for val in data.values():
                if isinstance(val, str) and val.strip():
                    cleaned = html_to_clean_text(val)
                    if cleaned:
                        fi_text = cleaned
                        en_text = cleaned
                        break
    elif isinstance(data, str):
        cleaned = html_to_clean_text(data)
        if cleaned:
            fi_text = cleaned
            en_text = cleaned

    if fi_text and not en_text:
        en_text = fi_text
    elif en_text and not fi_text:
        fi_text = en_text

    return fi_text, en_text