import html
import re


def render_press_body(raw_text: str) -> str:
    """Convert simple plain text into safe HTML paragraphs, headings, and lists."""
    if not raw_text or not raw_text.strip():
        return ""

    blocks = re.split(r"\r?\n\s*\r?\n", raw_text.strip())
    html_blocks = []

    def format_inline(text: str) -> str:
        escaped = html.escape(text, quote=True)
        # Safe http/https markdown links only
        escaped = re.sub(
            r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
            r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',
            escaped,
        )
        escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
        return escaped

    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue

        if all(line.startswith("- ") for line in lines):
            items = "".join(f"<li>{format_inline(line[2:])}</li>" for line in lines)
            html_blocks.append(f"<ul>{items}</ul>")
        elif len(lines) == 1 and lines[0].startswith("## "):
            html_blocks.append(f"<h2>{format_inline(lines[0][3:])}</h2>")
        else:
            joined = "<br>".join(format_inline(line) for line in lines)
            html_blocks.append(f"<p>{joined}</p>")

    return "\n".join(html_blocks)