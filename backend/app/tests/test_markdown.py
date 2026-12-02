from app.web.markdown import render_markdown


def test_render_markdown_code_tables_and_toc() -> None:
    md = """# Título accidental en H1

## Primera sección

| Magnitud | Unidad |
| --- | --- |
| Fuerza | N |

### Subsección clave

```python
def energia(m: float, c: float) -> float:
    return m * c**2
```

## Segunda sección

![Diagrama](https://cdn.example.com/diagram.webp)
"""
    rendered = render_markdown(md)

    # Garantiza que no exista ningún <h1> dentro del cuerpo Markdown
    assert "<h1" not in rendered.html
    assert '<h2 id="titulo-accidental-en-h1">' in rendered.html
    assert '<h2 id="primera-seccion">' in rendered.html
    assert '<h3 id="subseccion-clave">' in rendered.html
    assert "<table>" in rendered.html
    assert 'class="codehilite"' in rendered.html
    assert 'loading="lazy"' in rendered.html
    assert rendered.has_math is False
    assert [item.anchor for item in rendered.toc] == [
        "titulo-accidental-en-h1",
        "primera-seccion",
        "subseccion-clave",
        "segunda-seccion",
    ]


def test_render_markdown_preserves_katex_and_ignores_dollar_in_code() -> None:
    md = """La energía es $E_k = \\frac{1}{2} m v_0^2$ en mecánica clásica.

$$
F_{net} = m \\cdot a_x
$$

En terminal usa `$HOME` sin activar KaTeX.
"""
    rendered = render_markdown(md)

    assert rendered.has_math is True
    assert '<span class="math-inline">$E_k = \\frac{1}{2} m v_0^2$</span>' in rendered.html
    assert '<div class="math-block">$$F_{net} = m \\cdot a_x$$</div>' in rendered.html
    assert "<em>" not in rendered.html
    assert "<code>$HOME</code>" in rendered.html


def test_render_markdown_code_only_dollar_does_not_enable_math() -> None:
    md = """```bash
echo $HOME
echo "$USER"
```

También en línea: `$PATH`.
"""
    rendered = render_markdown(md)
    assert rendered.has_math is False


def test_render_markdown_sanitizes_xss() -> None:
    md = """Hola <script>alert("xss")</script>

<img src="x" onerror="alert(1)">

[Enlace malicioso](javascript:alert(1))

Fórmula maliciosa: $<script>alert(1)</script>$
"""
    rendered = render_markdown(md)

    # Ninguna etiqueta ejecutable ni enlace javascript: debe llegar al DOM
    assert "<script>" not in rendered.html
    assert "<img" not in rendered.html
    assert '<a href="javascript:' not in rendered.html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in rendered.html
