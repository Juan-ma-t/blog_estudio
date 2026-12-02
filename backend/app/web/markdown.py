from __future__ import annotations

from dataclasses import dataclass
import html
import re

from markdown_it import MarkdownIt
from markdown_it.token import Token
import nh3
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.util import ClassNotFound

from app.core.utils import slugify


@dataclass(frozen=True)
class TocItem:
    """Elemento de la tabla de contenidos generado desde encabezados h2/h3."""

    level: int
    text: str
    anchor: str


@dataclass(frozen=True)
class RenderedMarkdown:
    """Resultado de convertir Markdown a HTML seguro para el sitio público."""

    html: str
    toc: list[TocItem]
    has_math: bool


_PYGMENTS_FORMATTER = HtmlFormatter(cssclass="codehilite", nowrap=False)

# Protege bloques de código antes de detectar fórmulas para que `$VAR` en código no se trate como KaTeX
_CODE_SEGMENT_RE = re.compile(
    r"(?P<fence>^```[^\n]*\n[\s\S]*?^```[ \t]*$|^~~~[^\n]*\n[\s\S]*?^~~~[ \t]*$|`[^`\n]+`)",
    re.MULTILINE,
)
_BLOCK_MATH_RE = re.compile(r"\$\$([\s\S]+?)\$\$")
# Inline math: `$expr$` sin espacios pegados a los signos `$` y sin `\$` escapado
_INLINE_MATH_RE = re.compile(r"(?<!\\)(?<!\$)\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\$)")

_ALLOWED_TAGS: set[str] = {
    "a",
    "blockquote",
    "br",
    "code",
    "del",
    "div",
    "em",
    "figcaption",
    "figure",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "hr",
    "img",
    "li",
    "ol",
    "p",
    "pre",
    "s",
    "span",
    "strong",
    "sub",
    "sup",
    "table",
    "tbody",
    "td",
    "th",
    "thead",
    "tr",
    "ul",
}

_ALLOWED_ATTRIBUTES: dict[str, set[str]] = {
    "a": {"href", "title"},
    "code": {"class"},
    "div": {"class"},
    "h2": {"id"},
    "h3": {"id"},
    "h4": {"id"},
    "h5": {"id"},
    "h6": {"id"},
    "img": {"src", "alt", "title", "width", "height", "loading", "decoding"},
    "pre": {"class"},
    "span": {"class"},
    "td": {"align"},
    "th": {"align"},
}


def _highlight_code(code: str, lang: str, _attrs: str) -> str:
    """Resalta bloques de código en el servidor con Pygments (cero JS en el navegador)."""
    language = lang.strip().split()[0] if lang and lang.strip() else ""
    try:
        lexer = get_lexer_by_name(language) if language else TextLexer()
    except ClassNotFound:
        lexer = TextLexer()
    return highlight(code, lexer, _PYGMENTS_FORMATTER)


def _extract_math_placeholders(
    source: str,
) -> tuple[str, list[tuple[str, str, bool]]]:
    """Reemplaza expresiones KaTeX por marcadores temporales fuera de bloques de código.

    Esto evita que Markdown modifique guiones bajos (`_`), asteriscos (`*`) o
    barras invertidas (`\\`) dentro de fórmulas de física y matemáticas.
    """
    math_entries: list[tuple[str, str, bool]] = []

    def _replace_block(match: re.Match[str]) -> str:
        idx = len(math_entries)
        token = f"MATHBLOCKTOKEN{idx}ENDTOKEN"
        math_entries.append((token, match.group(1).strip(), True))
        return f"\n\n{token}\n\n"

    def _replace_inline(match: re.Match[str]) -> str:
        idx = len(math_entries)
        token = f"MATHINLINETOKEN{idx}ENDTOKEN"
        math_entries.append((token, match.group(1).strip(), False))
        return token

    parts: list[str] = []
    last_end = 0
    for code_match in _CODE_SEGMENT_RE.finditer(source):
        non_code = source[last_end : code_match.start()]
        non_code = _BLOCK_MATH_RE.sub(_replace_block, non_code)
        non_code = _INLINE_MATH_RE.sub(_replace_inline, non_code)
        parts.append(non_code)
        parts.append(code_match.group(0))
        last_end = code_match.end()

    tail = source[last_end:]
    tail = _BLOCK_MATH_RE.sub(_replace_block, tail)
    tail = _INLINE_MATH_RE.sub(_replace_inline, tail)
    parts.append(tail)

    return "".join(parts), math_entries


def _extract_inline_text(token: Token) -> str:
    """Extrae texto plano de un token inline para construir el título del TOC."""
    if not token.children:
        return token.content.strip()
    pieces: list[str] = []
    for child in token.children:
        if child.type in {"text", "code_inline"}:
            pieces.append(child.content)
        elif child.type in {"softbreak", "hardbreak"}:
            pieces.append(" ")
    return "".join(pieces).strip()


def _create_markdown_parser() -> MarkdownIt:
    md = MarkdownIt("commonmark", {"html": False, "linkify": False, "typographer": False})
    md.enable("table")
    md.enable("strikethrough")
    md.options["highlight"] = _highlight_code
    return md


def render_markdown(content_md: str) -> RenderedMarkdown:
    """Convierte Markdown a HTML sanitizado, con Pygments, KaTeX y tabla de contenidos."""
    if not content_md or not content_md.strip():
        return RenderedMarkdown(html="", toc=[], has_math=False)

    protected_md, math_entries = _extract_math_placeholders(content_md)

    md = _create_markdown_parser()
    tokens = md.parse(protected_md)

    toc: list[TocItem] = []
    used_anchors: dict[str, int] = {}

    for idx, token in enumerate(tokens):
        if token.type == "heading_open":
            level = int(token.tag[1])
            # Garantiza una sola etiqueta <h1> por página (el título del artículo):
            # si el autor escribe `#` en el cuerpo, se degrada a `<h2>`.
            if level == 1:
                level = 2
                token.tag = "h2"
                # Actualizamos también su etiqueta de cierre correspondiente
                for close_idx in range(idx + 1, len(tokens)):
                    if (
                        tokens[close_idx].type == "heading_close"
                        and tokens[close_idx].level == token.level
                    ):
                        tokens[close_idx].tag = "h2"
                        break

            if level in (2, 3) and idx + 1 < len(tokens):
                heading_text = _extract_inline_text(tokens[idx + 1])
                for placeholder, expr, _ in math_entries:
                    if placeholder in heading_text:
                        heading_text = heading_text.replace(placeholder, expr)
                base_anchor = slugify(heading_text) or f"seccion-{len(toc) + 1}"
                count = used_anchors.get(base_anchor, 0) + 1
                used_anchors[base_anchor] = count
                anchor = base_anchor if count == 1 else f"{base_anchor}-{count}"
                token.attrSet("id", anchor)
                if heading_text:
                    toc.append(TocItem(level=level, text=heading_text, anchor=anchor))

        elif token.type == "inline" and token.children:
            for child in token.children:
                if child.type == "image":
                    child.attrSet("loading", "lazy")
                    child.attrSet("decoding", "async")

    raw_html = md.renderer.render(tokens, md.options, {})

    # Sanitización estricta contra XSS (bloquea <script>, onerror, javascript:, etc.)
    clean_html = nh3.clean(
        raw_html,
        tags=_ALLOWED_TAGS,
        attributes=_ALLOWED_ATTRIBUTES,
        url_schemes={"http", "https", "mailto"},
        link_rel="noopener noreferrer",
    )

    # Restauramos las fórmulas ya escapadas en HTML para que KaTeX las renderice con seguridad
    for placeholder, expr, is_block in math_entries:
        escaped_expr = html.escape(expr, quote=False)
        if is_block:
            replacement = f'<div class="math-block">$${escaped_expr}$$</div>'
            clean_html = clean_html.replace(f"<p>{placeholder}</p>", replacement)
            clean_html = clean_html.replace(placeholder, replacement)
        else:
            replacement = f'<span class="math-inline">${escaped_expr}$</span>'
            clean_html = clean_html.replace(placeholder, replacement)

    return RenderedMarkdown(
        html=clean_html,
        toc=toc,
        has_math=bool(math_entries),
    )
