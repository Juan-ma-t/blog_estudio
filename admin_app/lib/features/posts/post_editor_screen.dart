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

  late List<PostSource> _sources;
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
    _sources = List<PostSource>.from(post?.sources ?? const []);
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

  Future<void> _openSourceDialog({int? editIndex}) async {
    final existing = editIndex != null ? _sources[editIndex] : null;
    final result = await showDialog<PostSource>(
      context: context,
      builder: (_) => _SourceEditorDialog(existing: existing),
    );

    if (result == null || !mounted) return;
    setState(() {
      if (editIndex != null) {
        _sources[editIndex] = result;
      } else {
        _sources.add(result);
      }
    });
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
        sources: _sources,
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
            const SizedBox(height: 16),

            // Sección de fuentes y referencias bibliográficas del estudio
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.menu_book_outlined, size: 20),
                        const SizedBox(width: 8),
                        Text(
                          'Fuentes del estudio (${_sources.length})',
                          style: Theme.of(context)
                              .textTheme
                              .titleSmall
                              ?.copyWith(fontWeight: FontWeight.w700),
                        ),
                        const Spacer(),
                        OutlinedButton.icon(
                          key: const Key('add_source_button'),
                          onPressed: _isSaving ? null : () => _openSourceDialog(),
                          icon: const Icon(Icons.add, size: 18),
                          label: const Text('Agregar fuente'),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    if (_sources.isEmpty)
                      Text(
                        'Agrega libros, papers, videos o documentación que usaste para estudiar este tema. Aparecerán al final del artículo.',
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(
                              color: Theme.of(context)
                                  .colorScheme
                                  .onSurfaceVariant,
                            ),
                      )
                    else
                      ListView.separated(
                        shrinkWrap: true,
                        physics: const NeverScrollableScrollPhysics(),
                        itemCount: _sources.length,
                        separatorBuilder: (_, _) => const Divider(height: 1),
                        itemBuilder: (context, index) {
                          final source = _sources[index];
                          return ListTile(
                            contentPadding: EdgeInsets.zero,
                            leading: CircleAvatar(
                              radius: 14,
                              child: Text(
                                '${index + 1}',
                                style: const TextStyle(fontSize: 12),
                              ),
                            ),
                            title: Text(
                              source.title,
                              style: const TextStyle(
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                            subtitle: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                if (source.url != null &&
                                    source.url!.isNotEmpty)
                                  Text(
                                    source.url!,
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(
                                      fontSize: 12,
                                      color: Theme.of(context)
                                          .colorScheme
                                          .primary,
                                    ),
                                  ),
                                if (source.note != null &&
                                    source.note!.isNotEmpty)
                                  Text(
                                    source.note!,
                                    style: const TextStyle(fontSize: 12),
                                  ),
                              ],
                            ),
                            trailing: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                IconButton(
                                  tooltip: 'Editar fuente',
                                  onPressed: _isSaving
                                      ? null
                                      : () => _openSourceDialog(
                                            editIndex: index,
                                          ),
                                  icon: const Icon(
                                    Icons.edit_outlined,
                                    size: 20,
                                  ),
                                ),
                                IconButton(
                                  tooltip: 'Quitar fuente',
                                  onPressed: _isSaving
                                      ? null
                                      : () {
                                          setState(
                                            () => _sources.removeAt(index),
                                          );
                                        },
                                  icon: Icon(
                                    Icons.delete_outline,
                                    size: 20,
                                    color: Theme.of(context).colorScheme.error,
                                  ),
                                ),
                              ],
                            ),
                          );
                        },
                      ),
                  ],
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

/// Diálogo con ciclo de vida propio para crear o editar una fuente de estudio
/// sin liberar controladores antes de que termine la animación de salida.
class _SourceEditorDialog extends StatefulWidget {
  const _SourceEditorDialog({this.existing});

  final PostSource? existing;

  @override
  State<_SourceEditorDialog> createState() => _SourceEditorDialogState();
}

class _SourceEditorDialogState extends State<_SourceEditorDialog> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _titleCtrl;
  late final TextEditingController _urlCtrl;
  late final TextEditingController _noteCtrl;

  @override
  void initState() {
    super.initState();
    _titleCtrl = TextEditingController(text: widget.existing?.title ?? '');
    _urlCtrl = TextEditingController(text: widget.existing?.url ?? '');
    _noteCtrl = TextEditingController(text: widget.existing?.note ?? '');
  }

  @override
  void dispose() {
    _titleCtrl.dispose();
    _urlCtrl.dispose();
    _noteCtrl.dispose();
    super.dispose();
  }

  void _submit() {
    if (!(_formKey.currentState?.validate() ?? false)) return;
    Navigator.of(context).pop(
      PostSource(
        title: _titleCtrl.text.trim(),
        url: _urlCtrl.text.trim().isEmpty ? null : _urlCtrl.text.trim(),
        note: _noteCtrl.text.trim().isEmpty ? null : _noteCtrl.text.trim(),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(widget.existing == null ? 'Agregar fuente' : 'Editar fuente'),
      content: SizedBox(
        width: 440,
        child: Form(
          key: _formKey,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextFormField(
                key: const Key('source_title_field'),
                controller: _titleCtrl,
                autofocus: true,
                decoration: const InputDecoration(
                  labelText: 'Título o cita bibliográfica *',
                  hintText:
                      'Ej. Tipler & Mosca — Física, o Documentación Python',
                ),
                validator: (val) {
                  if (val == null || val.trim().isEmpty) {
                    return 'El título de la fuente es obligatorio.';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 12),
              TextFormField(
                key: const Key('source_url_field'),
                controller: _urlCtrl,
                keyboardType: TextInputType.url,
                decoration: const InputDecoration(
                  labelText: 'Enlace / URL (opcional)',
                  hintText: 'https://...',
                ),
                validator: (val) {
                  final text = (val ?? '').trim();
                  if (text.isEmpty) return null;
                  if (!text.startsWith('https://') &&
                      !text.startsWith('http://')) {
                    return 'Debe comenzar con https:// o http://';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 12),
              TextFormField(
                key: const Key('source_note_field'),
                controller: _noteCtrl,
                decoration: const InputDecoration(
                  labelText: 'Nota o capítulo (opcional)',
                  hintText: 'Ej. Cap. 4, págs. 80–95',
                ),
              ),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Cancelar'),
        ),
        FilledButton(
          key: const Key('source_save_button'),
          onPressed: _submit,
          child: const Text('Guardar fuente'),
        ),
      ],
    );
  }
}
