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

/// Vista previa Markdown en vivo con soporte nativo para fórmulas LaTeX (`$...$` y `$$...$$`).
class MarkdownLatexPreview extends StatelessWidget {
  const MarkdownLatexPreview({
    super.key,
    required this.data,
  });

  final String data;

  @override
  Widget build(BuildContext context) {
    return Markdown(
      data: data,
      padding: const EdgeInsets.all(16),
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
      },
    );
  }
}
