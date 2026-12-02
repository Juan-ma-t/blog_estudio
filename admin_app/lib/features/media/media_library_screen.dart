import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../core/api_client.dart';
import '../../core/widgets/state_views.dart';
import 'media_model.dart';
import 'media_view_model.dart';

class MediaLibraryScreen extends StatefulWidget {
  const MediaLibraryScreen({
    super.key,
    required this.viewModel,
    this.onSelectMedia,
  });

  final MediaViewModel viewModel;

  /// Si se proporciona, la pantalla actúa como selector (por ej. para portada).
  final ValueChanged<MediaItem>? onSelectMedia;

  @override
  State<MediaLibraryScreen> createState() => _MediaLibraryScreenState();
}

class _MediaLibraryScreenState extends State<MediaLibraryScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      widget.viewModel.loadMedia();
    });
  }

  Future<void> _pickAndUpload() async {
    final file = await FilePicker.pickFile(
      type: FileType.custom,
      allowedExtensions: const ['jpg', 'jpeg', 'png', 'webp'],
    );
    if (file == null) return;

    final bytes = await file.readAsBytes();
    if (bytes.isEmpty) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('El archivo seleccionado está vacío.'),
          ),
        );
      }
      return;
    }

    if (!mounted) return;
    final altText = await _askAltText(file.name);
    if (altText == null) return; // Usuario canceló el diálogo

    try {
      final created = await widget.viewModel.uploadImage(
        bytes: bytes,
        filename: file.name,
        altText: altText,
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            'Imagen convertida a WebP (${created.width}x${created.height}) y subida.',
          ),
        ),
      );
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.message)),
        );
      }
    }
  }

  Future<String?> _askAltText(String filename) async {
    final controller = TextEditingController();
    final result = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Texto alternativo (SEO)'),
        content: SizedBox(
          width: 400,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Archivo: $filename'),
              const SizedBox(height: 12),
              TextField(
                controller: controller,
                autofocus: true,
                decoration: const InputDecoration(
                  labelText: 'Descripción alt (recomendado para SEO)',
                  hintText: 'Ej. Diagrama de fuerzas sobre plano inclinado',
                ),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(ctx).pop(controller.text.trim()),
            child: const Text('Subir en WebP'),
          ),
        ],
      ),
    );
    controller.dispose();
    return result;
  }

  Future<void> _copyMarkdown(MediaItem item) async {
    await Clipboard.setData(ClipboardData(text: item.markdown));
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Copiado: ${item.markdown}')),
      );
    }
  }

  Future<void> _confirmDelete(MediaItem item) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Eliminar imagen'),
        content: const Text(
          '¿Seguro que quieres eliminar esta imagen del almacenamiento?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: Theme.of(ctx).colorScheme.error,
            ),
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('Eliminar'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;

    try {
      await widget.viewModel.deleteMedia(item.id);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Imagen eliminada.')),
        );
      }
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.message)),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final isPicker = widget.onSelectMedia != null;

    return Scaffold(
      appBar: isPicker
          ? AppBar(title: const Text('Seleccionar imagen'))
          : null,
      body: ListenableBuilder(
        listenable: widget.viewModel,
        builder: (context, _) {
          final vm = widget.viewModel;
          if (vm.isLoading && vm.items.isEmpty) {
            return const LoadingView(message: 'Cargando biblioteca de imágenes...');
          }
          if (vm.errorMessage != null && vm.items.isEmpty) {
            return ErrorView(
              message: vm.errorMessage!,
              onRetry: vm.loadMedia,
            );
          }

          return Column(
            children: [
              if (vm.isUploading) const LinearProgressIndicator(),
              Expanded(
                child: vm.items.isEmpty
                    ? EmptyView(
                        icon: Icons.photo_library_outlined,
                        title: 'Sin imágenes todavía',
                        subtitle:
                            'Sube JPG, PNG o WebP. El backend las optimiza a WebP automáticamente.',
                        action: FilledButton.icon(
                          onPressed: vm.isUploading ? null : _pickAndUpload,
                          icon: const Icon(Icons.upload_file),
                          label: const Text('Subir primera imagen'),
                        ),
                      )
                    : RefreshIndicator(
                        onRefresh: vm.loadMedia,
                        child: LayoutBuilder(
                          builder: (context, constraints) {
                            final columns = constraints.maxWidth >= 1000
                                ? 4
                                : constraints.maxWidth >= 680
                                    ? 3
                                    : 2;
                            return GridView.builder(
                              padding: const EdgeInsets.all(20),
                              gridDelegate:
                                  SliverGridDelegateWithFixedCrossAxisCount(
                                crossAxisCount: columns,
                                mainAxisSpacing: 14,
                                crossAxisSpacing: 14,
                                childAspectRatio: 0.85,
                              ),
                              itemCount: vm.items.length,
                              itemBuilder: (context, index) {
                                final item = vm.items[index];
                                return _MediaCard(
                                  item: item,
                                  isPicker: isPicker,
                                  onSelect: () =>
                                      widget.onSelectMedia?.call(item),
                                  onCopyMarkdown: () => _copyMarkdown(item),
                                  onDelete: () => _confirmDelete(item),
                                );
                              },
                            );
                          },
                        ),
                      ),
              ),
            ],
          );
        },
      ),
      floatingActionButton: ListenableBuilder(
        listenable: widget.viewModel,
        builder: (context, _) {
          return FloatingActionButton.extended(
            heroTag: 'media_fab',
            onPressed: widget.viewModel.isUploading ? null : _pickAndUpload,
            icon: const Icon(Icons.upload_rounded),
            label: Text(
              widget.viewModel.isUploading ? 'Subiendo...' : 'Subir imagen',
            ),
          );
        },
      ),
    );
  }
}

class _MediaCard extends StatelessWidget {
  const _MediaCard({
    required this.item,
    required this.isPicker,
    required this.onSelect,
    required this.onCopyMarkdown,
    required this.onDelete,
  });

  final MediaItem item;
  final bool isPicker;
  final VoidCallback onSelect;
  final VoidCallback onCopyMarkdown;
  final VoidCallback onDelete;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(
            child: InkWell(
              onTap: isPicker ? onSelect : onCopyMarkdown,
              child: Image.network(
                item.url,
                fit: BoxFit.cover,
                errorBuilder: (_, _, _) => Container(
                  color: theme.colorScheme.surfaceContainerHighest,
                  alignment: Alignment.center,
                  child: const Icon(Icons.broken_image_outlined, size: 36),
                ),
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(10, 8, 10, 4),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  item.altText ?? 'Sin descripción alt',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: theme.textTheme.bodyMedium?.copyWith(
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  '${item.width} × ${item.height} px · WebP',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(6, 0, 6, 6),
            child: Row(
              children: [
                Expanded(
                  child: isPicker
                      ? FilledButton.tonal(
                          onPressed: onSelect,
                          child: const Text('Usar'),
                        )
                      : TextButton.icon(
                          onPressed: onCopyMarkdown,
                          icon: const Icon(Icons.copy_rounded, size: 16),
                          label: const Text(
                            'Markdown',
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                ),
                if (!isPicker)
                  IconButton(
                    tooltip: 'Eliminar',
                    onPressed: onDelete,
                    icon: Icon(
                      Icons.delete_outline,
                      size: 20,
                      color: theme.colorScheme.error,
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
