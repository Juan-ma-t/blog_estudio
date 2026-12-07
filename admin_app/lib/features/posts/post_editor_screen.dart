import 'package:flutter/material.dart';

import '../../core/api_client.dart';
import '../categories/categories_view_model.dart';
import '../media/media_library_screen.dart';
import '../media/media_model.dart';
import '../media/media_view_model.dart';
import 'markdown_latex_preview.dart';
import 'post_models.dart';
import 'posts_view_model.dart';

class PostEditorScreen extends StatefulWidget {
  const PostEditorScreen({
    super.key,
    this.existingPost,
    required this.postsViewModel,
    required this.categoriesViewModel,
    required this.mediaViewModel,
  });

  final Post? existingPost;
  final PostsViewModel postsViewModel;
  final CategoriesViewModel categoriesViewModel;
  final MediaViewModel mediaViewModel;

  @override
  State<PostEditorScreen> createState() => _PostEditorScreenState();
}

class _PostEditorScreenState extends State<PostEditorScreen> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _titleController;
  late final TextEditingController _slugController;
  late final TextEditingController _excerptController;
  late final TextEditingController _contentController;
  late final TextEditingController _coverUrlController;
  late final TextEditingController _coverAltController;
  late final TextEditingController _metaTitleController;
  late final TextEditingController _metaDescController;

  int? _selectedCategoryId;
  bool _isSaving = false;
  bool _mobilePreviewMode = false;

  @override
  void initState() {
    super.initState();
    final post = widget.existingPost;
    _titleController = TextEditingController(text: post?.title ?? '');
    _slugController = TextEditingController(text: post?.slug ?? '');
    _excerptController = TextEditingController(text: post?.excerpt ?? '');
    _contentController = TextEditingController(text: post?.contentMd ?? '');
    _coverUrlController = TextEditingController(text: post?.coverImageUrl ?? '');
    _coverAltController = TextEditingController(text: post?.coverImageAlt ?? '');
    _metaTitleController = TextEditingController(text: post?.metaTitle ?? '');
    _metaDescController =
        TextEditingController(text: post?.metaDescription ?? '');
    _selectedCategoryId = post?.categoryId;

    if (widget.categoriesViewModel.categories.isEmpty) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        widget.categoriesViewModel.loadCategories();
      });
    }
  }

  @override
  void dispose() {
    _titleController.dispose();
    _slugController.dispose();
    _excerptController.dispose();
    _contentController.dispose();
    _coverUrlController.dispose();
    _coverAltController.dispose();
    _metaTitleController.dispose();
    _metaDescController.dispose();
    super.dispose();
  }

  void _insertMarkdownSnippet(String snippet) {
    final text = _contentController.text;
    final selection = _contentController.selection;
    final start = selection.isValid ? selection.start : text.length;
    final end = selection.isValid ? selection.end : text.length;
    final updated = text.replaceRange(start, end, snippet);
    _contentController.value = TextEditingValue(
      text: updated,
      selection: TextSelection.collapsed(offset: start + snippet.length),
    );
  }

  Future<MediaItem?> _pickMediaFromLibrary() {
    return Navigator.of(context).push<MediaItem>(
      MaterialPageRoute(
        builder: (ctx) => MediaLibraryScreen(
          viewModel: widget.mediaViewModel,
          onSelectMedia: (item) => Navigator.of(ctx).pop(item),
        ),
      ),
    );
  }

  Future<void> _selectCoverImage() async {
    final selected = await _pickMediaFromLibrary();
    if (selected == null) return;
    setState(() {
      _coverUrlController.text = selected.url;
      if (_coverAltController.text.trim().isEmpty && selected.altText != null) {
        _coverAltController.text = selected.altText!;
      }
    });
  }

  Future<void> _insertImageIntoMarkdown() async {
    final selected = await _pickMediaFromLibrary();
    if (selected == null) return;
    _insertMarkdownSnippet('\n${selected.markdown}\n');
  }

  Future<void> _save({required PostStatus targetStatus}) async {
    if (!(_formKey.currentState?.validate() ?? false)) return;

    setState(() => _isSaving = true);
    try {
      final payload = PostDraftPayload(
        title: _titleController.text,
        slug: _slugController.text,
        excerpt: _excerptController.text,
        contentMd: _contentController.text,
        coverImageUrl: _coverUrlController.text,
        coverImageAlt: _coverAltController.text,
        status: targetStatus,
        metaTitle: _metaTitleController.text,
        metaDescription: _metaDescController.text,
        categoryId: _selectedCategoryId,
      );

      final saved = await widget.postsViewModel.savePost(
        existingId: widget.existingPost?.id,
        payload: payload,
      );

      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            targetStatus == PostStatus.published
                ? 'Entrada "${saved.title}" publicada.'
                : 'Borrador "${saved.title}" guardado.',
          ),
        ),
      );
      Navigator.of(context).pop();
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.message)),
        );
      }
    } finally {
      if (mounted) {
        setState(() => _isSaving = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final isEditing = widget.existingPost != null;

    return Scaffold(
      appBar: AppBar(
        title: Text(isEditing ? 'Editar entrada' : 'Nueva entrada'),
        actions: [
          OutlinedButton.icon(
            key: const Key('save_draft_button'),
            onPressed: _isSaving
                ? null
                : () => _save(targetStatus: PostStatus.draft),
            icon: const Icon(Icons.save_outlined, size: 18),
            label: const Text('Guardar borrador'),
          ),
          const SizedBox(width: 8),
          FilledButton.icon(
            key: const Key('publish_post_button'),
            onPressed: _isSaving
                ? null
                : () => _save(targetStatus: PostStatus.published),
            icon: _isSaving
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(
                      strokeWidth: 2,
                      color: Colors.white,
                    ),
                  )
                : const Icon(Icons.publish_rounded, size: 18),
            label: const Text('Publicar'),
          ),
          const SizedBox(width: 16),
        ],
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            // Metadatos principales del artículo
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    TextFormField(
                      key: const Key('editor_title_field'),
                      controller: _titleController,
                      enabled: !_isSaving,
                      style: Theme.of(context).textTheme.titleLarge,
                      decoration: const InputDecoration(
                        labelText: 'Título del artículo *',
                        hintText: 'Ej. Leyes de Newton y Energía Cinética',
                      ),
                      validator: (val) {
                        if (val == null || val.trim().isEmpty) {
                          return 'El título es obligatorio.';
                        }
                        return null;
                      },
                    ),
                    const SizedBox(height: 12),
                    LayoutBuilder(
                      builder: (context, constraints) {
                        final wide = constraints.maxWidth >= 700;
                        final excerptField = TextFormField(
                          controller: _excerptController,
                          enabled: !_isSaving,
                          maxLines: 2,
                          decoration: const InputDecoration(
                            labelText: 'Resumen (excerpt para SEO)',
                            hintText:
                                'Resumen corto de 1–2 frases (máx. ~155 caracteres)',
                          ),
                        );

                        final categoryDropdown = ListenableBuilder(
                          listenable: widget.categoriesViewModel,
                          builder: (context, _) {
                            final categories =
                                widget.categoriesViewModel.categories;
                            final validSelection = categories
                                    .any((c) => c.id == _selectedCategoryId)
                                ? _selectedCategoryId
                                : null;
                            return DropdownButtonFormField<int?>(
                              initialValue: validSelection,
                              isExpanded: true,
                              decoration: const InputDecoration(
                                labelText: 'Categoría',
                              ),
                              items: [
                                const DropdownMenuItem<int?>(
                                  value: null,
                                  child: Text('Sin categoría'),
                                ),
                                for (final cat in categories)
                                  DropdownMenuItem<int?>(
                                    value: cat.id,
                                    child: Text(cat.name),
                                  ),
                              ],
                              onChanged: _isSaving
                                  ? null
                                  : (value) {
                                      setState(
                                        () => _selectedCategoryId = value,
                                      );
                                    },
                            );
                          },
                        );

                        if (wide) {
                          return Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Expanded(flex: 2, child: excerptField),
                              const SizedBox(width: 12),
                              Expanded(child: categoryDropdown),
                            ],
                          );
                        }
                        return Column(
                          children: [
                            excerptField,
                            const SizedBox(height: 12),
                            categoryDropdown,
                          ],
                        );
                      },
                    ),
                    const SizedBox(height: 8),
                    ExpansionTile(
                      tilePadding: EdgeInsets.zero,
                      title: const Text('Portada y SEO avanzado (opcional)'),
                      childrenPadding: const EdgeInsets.only(top: 8, bottom: 8),
                      children: [
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Expanded(
                              child: TextFormField(
                                controller: _coverUrlController,
                                enabled: !_isSaving,
                                decoration: const InputDecoration(
                                  labelText: 'URL de imagen de portada',
                                  hintText: 'https://.../portada.webp',
                                ),
                              ),
                            ),
                            const SizedBox(width: 8),
                            Padding(
                              padding: const EdgeInsets.only(top: 4),
                              child: OutlinedButton.icon(
                                onPressed: _isSaving ? null : _selectCoverImage,
                                icon: const Icon(Icons.photo_library_outlined),
                                label: const Text('Biblioteca'),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: _coverAltController,
                          enabled: !_isSaving,
                          decoration: const InputDecoration(
                            labelText: 'Texto alternativo de portada (alt)',
                          ),
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: _slugController,
                          enabled: !_isSaving,
                          decoration: const InputDecoration(
                            labelText: 'Slug personalizado',
                            hintText:
                                'Déjalo vacío para generarlo desde el título',
                          ),
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: _metaTitleController,
                          enabled: !_isSaving,
                          decoration: const InputDecoration(
                            labelText: 'Meta title (máx. ~60 caracteres)',
                          ),
                        ),
                        const SizedBox(height: 12),
                        TextFormField(
                          controller: _metaDescController,
                          enabled: !_isSaving,
                          maxLines: 2,
                          decoration: const InputDecoration(
                            labelText:
                                'Meta description (máx. ~155 caracteres)',
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Barra de herramientas Markdown + editor con vista previa en vivo
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: LayoutBuilder(
                  builder: (context, constraints) {
                    final showSplit = constraints.maxWidth >= 900;
                    return Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Wrap(
                          spacing: 6,
                          runSpacing: 6,
                          crossAxisAlignment: WrapCrossAlignment.center,
                          children: [
                            Text(
                              'Contenido (Markdown)',
                              style: Theme.of(context)
                                  .textTheme
                                  .titleSmall
                                  ?.copyWith(fontWeight: FontWeight.w700),
                            ),
                            const SizedBox(width: 8),
                            ActionChip(
                              label: const Text('H2'),
                              onPressed: () =>
                                  _insertMarkdownSnippet('\n## Sección\n'),
                            ),
                            ActionChip(
                              label: const Text('Negrita'),
                              onPressed: () =>
                                  _insertMarkdownSnippet('**texto**'),
                            ),
                            ActionChip(
                              label: const Text('Código'),
                              onPressed: () => _insertMarkdownSnippet(
                                '\n```python\n# código\n```\n',
                              ),
                            ),
                            ActionChip(
                              label: const Text('Fórmula \$'),
                              onPressed: () =>
                                  _insertMarkdownSnippet(r'$E = mc^2$'),
                            ),
                            ActionChip(
                              label: const Text('Bloque \$\$'),
                              onPressed: () => _insertMarkdownSnippet(
                                '\n\$\$\n\\int_0^1 x^2 \\, dx = \\frac{1}{3}\n\$\$\n',
                              ),
                            ),
                            ActionChip(
                              avatar: const Icon(Icons.image_outlined, size: 16),
                              label: const Text('Insertar imagen'),
                              onPressed: _insertImageIntoMarkdown,
                            ),
                            if (!showSplit)
                              SegmentedButton<bool>(
                                segments: const [
                                  ButtonSegment(
                                    value: false,
                                    label: Text('Escribir'),
                                  ),
                                  ButtonSegment(
                                    value: true,
                                    label: Text('Vista previa'),
                                  ),
                                ],
                                selected: {_mobilePreviewMode},
                                onSelectionChanged: (sel) {
                                  setState(
                                    () => _mobilePreviewMode = sel.first,
                                  );
                                },
                              ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        SizedBox(
                          height: 460,
                          child: showSplit
                              ? Row(
                                  crossAxisAlignment:
                                      CrossAxisAlignment.stretch,
                                  children: [
                                    Expanded(child: _buildMarkdownInput()),
                                    const SizedBox(width: 14),
                                    Expanded(child: _buildMarkdownPreview()),
                                  ],
                                )
                              : (_mobilePreviewMode
                                  ? _buildMarkdownPreview()
                                  : _buildMarkdownInput()),
                        ),
                      ],
                    );
                  },
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildMarkdownInput() {
    return TextFormField(
      key: const Key('editor_markdown_field'),
      controller: _contentController,
      enabled: !_isSaving,
      expands: true,
      maxLines: null,
      minLines: null,
      textAlignVertical: TextAlignVertical.top,
      style: const TextStyle(fontFamily: 'monospace', fontSize: 14),
      decoration: const InputDecoration(
        hintText: 'Escribe tu artículo en Markdown...\n\n'
            '## Introducción\n'
            'Puedes incluir código ```python``` y fórmulas \$E = mc^2\$.',
        alignLabelWithHint: true,
      ),
    );
  }

  Widget _buildMarkdownPreview() {
    return Container(
      decoration: BoxDecoration(
        color: const Color(0xFFFAFAFA),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: const Color(0xFFE4E4E7)),
      ),
      child: ValueListenableBuilder<TextEditingValue>(
        valueListenable: _contentController,
        builder: (context, value, _) {
          final text = value.text.trim();
          if (text.isEmpty) {
            return Center(
              child: Text(
                'La vista previa en vivo aparecerá aquí...',
                style: TextStyle(
                  color: Theme.of(context).colorScheme.onSurfaceVariant,
                ),
              ),
            );
          }
          return MarkdownLatexPreview(data: value.text);
        },
      ),
    );
  }
}
