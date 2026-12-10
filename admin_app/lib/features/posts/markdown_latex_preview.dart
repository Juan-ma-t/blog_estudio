import 'package:flutter/material.dart';
import 'package:flutter_markdown_plus/flutter_markdown_plus.dart';
import 'package:flutter_math_fork/flutter_math.dart';
import 'package:markdown/markdown.dart' as md;

/// Sintaxis de bloque para fórmulas LaTeX `$$...$$` (una línea o varias líneas).
class _LatexBlockSyntax extends md.BlockSyntax {
  const _LatexBlockSyntax();

  static final _singleLinePattern = RegExp(r'^\s*\$\$(.+?)\$\$\s*$');
  static final _openPattern = RegExp(r'^\s*\$\$\s*$');
  static final _closePattern = RegExp(r'^\s*\$\$\s*$');

  @override
  RegExp get pattern => RegExp(r'^\s*\$\$');

  @override
  bool canParse(md.BlockParser parser) {
    final line = parser.current.content;
    return _singleLinePattern.hasMatch(line) || _openPattern.hasMatch(line);
  }

  @override
  md.Node? parse(md.BlockParser parser) {
    final firstLine = parser.current.content;
    final singleMatch = _singleLinePattern.firstMatch(firstLine);
    if (singleMatch != null) {
      parser.advance();
      return md.Element.text(
        'latex_block',
        singleMatch.group(1)!.trim(),
      );
    }

    // Bloque multilínea: avanza después de `$$` inicial hasta el `$$` de cierre
    parser.advance();
    final buffer = StringBuffer();
    while (!parser.isDone) {
      final line = parser.current.content;
      if (_closePattern.hasMatch(line)) {
        parser.advance();
        break;
      }
      buffer.writeln(line);
      parser.advance();
    }
    return md.Element.text('latex_block', buffer.toString().trim());
  }
}

/// Sintaxis en línea para fórmulas LaTeX `$...$` (evita espacios pegados y `\$`).
class _LatexInlineSyntax extends md.InlineSyntax {
  _LatexInlineSyntax()
      : super(r'(?<!\\)(?<!\$)\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\$)');

  @override
  bool onMatch(md.InlineParser parser, Match match) {
    final expr = match.group(1)?.trim() ?? '';
    if (expr.isEmpty) return false;
    parser.addNode(md.Element.text('latex_inline', expr));
    return true;
  }
}

class _LatexElementBuilder extends MarkdownElementBuilder {
  _LatexElementBuilder({required this.isDisplayBlock});

  final bool isDisplayBlock;

  @override
  bool isBlockElement() => isDisplayBlock;

  @override
  Widget? visitElementAfterWithContext(
    BuildContext context,
    md.Element element,
    TextStyle? preferredStyle,
    TextStyle? parentStyle,
  ) {
    final expr = element.textContent.trim();
    if (expr.isEmpty) return const SizedBox.shrink();

    final baseStyle = (preferredStyle ?? parentStyle ?? const TextStyle())
        .copyWith(fontSize: isDisplayBlock ? 18 : 15);

    final mathWidget = Math.tex(
      expr,
      mathStyle: isDisplayBlock ? MathStyle.display : MathStyle.text,
      textStyle: baseStyle,
      onErrorFallback: (_) => Text(
        isDisplayBlock ? '\$\$$expr\$\$' : '\$$expr\$',
        style: baseStyle.copyWith(
          fontFamily: 'monospace',
          color: Theme.of(context).colorScheme.error,
        ),
      ),
    );

    if (isDisplayBlock) {
      return Padding(
        padding: const EdgeInsets.symmetric(vertical: 10),
        child: Center(
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: mathWidget,
          ),
        ),
      );
    }

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 2),
      child: mathWidget,
    );
  }
}

/// Paleta oscura inspirada en `.codehilite` del blog público para resaltar código en vivo.
class _CodeSyntaxPalette {
  const _CodeSyntaxPalette._();

  static const background = Color(0xFF18181B);
  static const headerBg = Color(0xFF27272A);
  static const border = Color(0xFF2E2E34);
  static const plain = Color(0xFFF4F4F5);
  static const comment = Color(0xFFA1A1AA);
  static const keyword = Color(0xFF93C5FD);
  static const constant = Color(0xFFFBBF24);
  static const string = Color(0xFF86EFAC);
  static const number = Color(0xFFFCD34D);
  static const function = Color(0xFFC4B5FD);
  static const builtin = Color(0xFF67E8F9);
  static const operatorColor = Color(0xFFFDA4AF);
  static const badgeText = Color(0xFFA1A1AA);
}

/// Resaltador ligero de sintaxis (Python, Dart, JS/TS, SQL, Bash, C/C++, JSON)
/// sin dependencias externas, sincronizado con los colores Pygments del blog.
class _SimpleCodeHighlighter {
  const _SimpleCodeHighlighter();

  static const Set<String> _keywords = {
    // Python
    'import', 'from', 'as', 'def', 'class', 'return', 'if', 'elif', 'else',
    'for', 'while', 'in', 'not', 'and', 'or', 'try', 'except', 'finally',
    'with', 'lambda', 'yield', 'async', 'await', 'pass', 'break', 'continue',
    'raise', 'global', 'nonlocal', 'assert', 'del', 'is', 'match', 'case',
    // JS / TS / Dart / C / SQL
    'const', 'let', 'var', 'final', 'void', 'function', 'new', 'extends',
    'implements', 'interface', 'export', 'default', 'switch', 'throw', 'catch',
    'static', 'public', 'private', 'protected', 'struct', 'enum', 'typedef',
    'SELECT', 'FROM', 'WHERE', 'INSERT', 'INTO', 'UPDATE', 'DELETE', 'CREATE',
    'TABLE', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'ORDER', 'BY', 'GROUP', 'LIMIT',
    'select', 'where', 'insert', 'into', 'update', 'delete', 'create',
    'table', 'join', 'order', 'by', 'group', 'limit',
  };

  static const Set<String> _constants = {
    'True', 'False', 'None', 'true', 'false', 'null', 'undefined', 'NaN',
    'NULL',
  };

  static const Set<String> _builtins = {
    'print', 'len', 'range', 'int', 'float', 'str', 'bool', 'list', 'dict',
    'set', 'tuple', 'sum', 'min', 'max', 'abs', 'round', 'zip', 'enumerate',
    'map', 'filter', 'open', 'type', 'isinstance', 'super', 'self', 'cls',
    'this', 'pd', 'np', 'plt', 'sns', 'tf', 'torch', 'sklearn', 'pandas',
    'numpy', 'matplotlib', 'pyplot', 'scipy', 'String', 'double',
    'List', 'Map', 'Set', 'Future', 'Widget',
  };

  static final RegExp _tokenRegex = RegExp(
    r'(?<comment>#[^\n]*|//[^\n]*|/\*[\s\S]*?\*/)'
    r'|(?<string>[rRbBfFuU]{0,2}"""[\s\S]*?"""|[rRbBfFuU]{0,2}'
    "'''[\\s\\S]*?'''"
    r'|[rRbBfFuU]{0,2}"(?:\\.|[^"\\\n])*"|'
    "[rRbBfFuU]{0,2}'(?:\\\\.|[^'\\\\\\n])*')"
    r'|(?<decorator>@[A-Za-z_][A-Za-z0-9_.]*)'
    r'|(?<number>\b(?:0[xXbBoO][0-9A-Fa-f_]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\b)'
    r'|(?<ident>\b[A-Za-z_][A-Za-z0-9_]*\b)'
    r'|(?<op>[+\-*/%=<>!&|^~]+)',
  );

  TextSpan highlight(String source, {String? language}) {
    const baseStyle = TextStyle(
      fontFamily: 'monospace',
      fontSize: 13.5,
      height: 1.55,
      color: _CodeSyntaxPalette.plain,
    );

    final spans = <TextSpan>[];
    var cursor = 0;
    String? prevKeyword;

    for (final match in _tokenRegex.allMatches(source)) {
      if (match.start > cursor) {
        final gap = source.substring(cursor, match.start);
        spans.add(TextSpan(text: gap));
        if (gap.contains('\n') || gap.contains(';')) {
          prevKeyword = null;
        }
      }

      final token = match.group(0)!;
      TextStyle? tokenStyle;

      if (match.namedGroup('comment') != null) {
        tokenStyle = const TextStyle(
          color: _CodeSyntaxPalette.comment,
          fontStyle: FontStyle.italic,
        );
      } else if (match.namedGroup('string') != null) {
        tokenStyle = const TextStyle(color: _CodeSyntaxPalette.string);
      } else if (match.namedGroup('decorator') != null) {
        tokenStyle = const TextStyle(color: _CodeSyntaxPalette.function);
      } else if (match.namedGroup('number') != null) {
        tokenStyle = const TextStyle(color: _CodeSyntaxPalette.number);
      } else if (match.namedGroup('op') != null) {
        tokenStyle = const TextStyle(color: _CodeSyntaxPalette.operatorColor);
      } else if (match.namedGroup('ident') != null) {
        if (_keywords.contains(token)) {
          tokenStyle = const TextStyle(
            color: _CodeSyntaxPalette.keyword,
            fontWeight: FontWeight.w600,
          );
          prevKeyword = token;
        } else if (_constants.contains(token)) {
          tokenStyle = const TextStyle(
            color: _CodeSyntaxPalette.constant,
            fontWeight: FontWeight.w600,
          );
          prevKeyword = null;
        } else if (prevKeyword == 'def' || prevKeyword == 'class') {
          tokenStyle = const TextStyle(
            color: _CodeSyntaxPalette.function,
            fontWeight: FontWeight.w600,
          );
          prevKeyword = null;
        } else if (prevKeyword == 'import' || prevKeyword == 'from') {
          tokenStyle = const TextStyle(color: _CodeSyntaxPalette.builtin);
        } else if (_builtins.contains(token)) {
          tokenStyle = const TextStyle(color: _CodeSyntaxPalette.builtin);
          prevKeyword = null;
        } else {
          // Si sigue un paréntesis abierto `(` lo tratamos como llamada a función
          final nextChar =
              match.end < source.length ? source[match.end] : '';
          if (nextChar == '(') {
            tokenStyle = const TextStyle(color: _CodeSyntaxPalette.function);
          }
          prevKeyword = null;
        }
      }

      spans.add(TextSpan(text: token, style: tokenStyle));
      cursor = match.end;
    }

    if (cursor < source.length) {
      spans.add(TextSpan(text: source.substring(cursor)));
    }

    return TextSpan(style: baseStyle, children: spans);
  }
}

/// Builder para bloques `<pre><code>` que renderiza caja oscura con lenguaje y colores.
class _CodeBlockBuilder extends MarkdownElementBuilder {
  _CodeBlockBuilder();

  static const _highlighter = _SimpleCodeHighlighter();

  @override
  bool isBlockElement() => true;

  @override
  Widget? visitElementAfterWithContext(
    BuildContext context,
    md.Element element,
    TextStyle? preferredStyle,
    TextStyle? parentStyle,
  ) {
    String? language;
    var codeText = element.textContent;

    final children = element.children;
    if (children != null && children.isNotEmpty) {
      final first = children.first;
      if (first is md.Element && first.tag == 'code') {
        codeText = first.textContent;
        final cls = first.attributes['class'] ?? '';
        if (cls.startsWith('language-')) {
          language = cls.substring('language-'.length).trim();
        }
      }
    }

    // Quita el salto de línea final que suele incluir el parser de bloques fenced
    if (codeText.endsWith('\n')) {
      codeText = codeText.substring(0, codeText.length - 1);
    }

    final span = _highlighter.highlight(codeText, language: language);

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.symmetric(vertical: 8),
      decoration: BoxDecoration(
        color: _CodeSyntaxPalette.background,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: _CodeSyntaxPalette.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (language != null && language.isNotEmpty)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              decoration: const BoxDecoration(
                color: _CodeSyntaxPalette.headerBg,
                borderRadius: BorderRadius.vertical(top: Radius.circular(9)),
              ),
              child: Text(
                language.toLowerCase(),
                style: const TextStyle(
                  fontFamily: 'monospace',
                  fontSize: 11.5,
                  fontWeight: FontWeight.w600,
                  letterSpacing: 0.4,
                  color: _CodeSyntaxPalette.badgeText,
                ),
              ),
            ),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
            child: SelectableText.rich(span),
          ),
        ],
      ),
    );
  }
}

/// Vista previa Markdown en vivo con soporte nativo para fórmulas LaTeX (`$...$` y `$$...$$`)
/// y bloques de código con resaltado de sintaxis.
class MarkdownLatexPreview extends StatelessWidget {
  const MarkdownLatexPreview({
    super.key,
    required this.data,
  });

  final String data;

  @override
  Widget build(BuildContext context) {
    final baseSheet = MarkdownStyleSheet.fromTheme(Theme.of(context));
    return Markdown(
      data: data,
      padding: const EdgeInsets.all(16),
      styleSheet: baseSheet.copyWith(
        code: const TextStyle(
          fontFamily: 'monospace',
          fontSize: 13.5,
          backgroundColor: Color(0xFFECEFF3),
          color: Color(0xFF18181B),
        ),
      ),
      extensionSet: md.ExtensionSet(
        <md.BlockSyntax>[
          const _LatexBlockSyntax(),
          ...md.ExtensionSet.gitHubFlavored.blockSyntaxes,
        ],
        <md.InlineSyntax>[
          _LatexInlineSyntax(),
          ...md.ExtensionSet.gitHubFlavored.inlineSyntaxes,
        ],
      ),
      builders: <String, MarkdownElementBuilder>{
        'latex_inline': _LatexElementBuilder(isDisplayBlock: false),
        'latex_block': _LatexElementBuilder(isDisplayBlock: true),
        'pre': _CodeBlockBuilder(),
      },
    );
  }
}
