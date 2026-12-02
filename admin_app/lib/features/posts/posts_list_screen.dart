import 'package:flutter/material.dart';

import '../../core/api_client.dart';
import '../../core/widgets/state_views.dart';
import '../categories/categories_view_model.dart';
import '../media/media_view_model.dart';
import 'post_editor_screen.dart';
import 'post_models.dart';
import 'posts_view_model.dart';

class PostsListScreen extends StatefulWidget {
  const PostsListScreen({
    super.key,
    required this.postsViewModel,
    required this.categoriesViewModel,
    required this.mediaViewModel,
  });

  final PostsViewModel postsViewModel;
  final CategoriesViewModel categoriesViewModel;
  final MediaViewModel mediaViewModel;

  @override
  State<PostsListScreen> createState() => _PostsListScreenState();
}

class _PostsListScreenState extends State<PostsListScreen> {
  final _searchController = TextEditingController();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      widget.categoriesViewModel.loadCategories();
      widget.postsViewModel.loadPosts();
    });
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _openEditor({Post? post}) async {
    await Navigator.of(context).push<void>(
      MaterialPageRoute(
        builder: (_) => PostEditorScreen(
          existingPost: post,
          postsViewModel: widget.postsViewModel,
          categoriesViewModel: widget.categoriesViewModel,
          mediaViewModel: widget.mediaViewModel,
        ),
      ),
    );
  }

  Future<void> _togglePublish(Post post) async {
    try {
      await widget.postsViewModel.togglePublish(post);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              post.isPublished
                  ? '"${post.title}" pasó a borrador.'
                  : '"${post.title}" publicado correctamente.',
            ),
          ),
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

  Future<void> _confirmDelete(Post post) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Eliminar entrada'),
        content: Text('¿Seguro que deseas eliminar "${post.title}"?'),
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
      await widget.postsViewModel.deletePost(post.id);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Entrada "${post.title}" eliminada.')),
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
    return Scaffold(
      body: ListenableBuilder(
        listenable: Listenable.merge([
          widget.postsViewModel,
          widget.categoriesViewModel,
        ]),
        builder: (context, _) {
          final vm = widget.postsViewModel;
          final categories = widget.categoriesViewModel.categories;

          return Column(
            children: [
              // Barra de filtros: búsqueda, estado y categoría
              Padding(
                padding: const EdgeInsets.fromLTRB(20, 16, 20, 8),
                child: Wrap(
                  spacing: 12,
                  runSpacing: 10,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    SizedBox(
                      width: 280,
                      child: TextField(
                        key: const Key('posts_search_field'),
                        controller: _searchController,
                        onSubmitted: vm.setSearchQuery,
                        decoration: InputDecoration(
                          hintText: 'Buscar por título...',
                          prefixIcon: const Icon(Icons.search),
                          suffixIcon: _searchController.text.isNotEmpty
                              ? IconButton(
                                  tooltip: 'Limpiar búsqueda',
                                  icon: const Icon(Icons.clear),
                                  onPressed: () {
                                    _searchController.clear();
                                    vm.setSearchQuery('');
                                  },
                                )
                              : null,
                        ),
                      ),
                    ),
                    SegmentedButton<PostStatus?>(
                      segments: const [
                        ButtonSegment(value: null, label: Text('Todos')),
                        ButtonSegment(
                          value: PostStatus.published,
                          label: Text('Publicados'),
                        ),
                        ButtonSegment(
                          value: PostStatus.draft,
                          label: Text('Borradores'),
                        ),
                      ],
                      selected: {vm.statusFilter},
                      onSelectionChanged: (selection) {
                        vm.setStatusFilter(selection.first);
                      },
                    ),
                    SizedBox(
                      width: 220,
                      child: DropdownButtonFormField<int?>(
                        initialValue: categories
                                .any((c) => c.id == vm.categoryFilterId)
                            ? vm.categoryFilterId
                            : null,
                        isExpanded: true,
                        decoration: const InputDecoration(
                          labelText: 'Categoría',
                          contentPadding: EdgeInsets.symmetric(
                            horizontal: 12,
                            vertical: 10,
                          ),
                        ),
                        items: [
                          const DropdownMenuItem<int?>(
                            value: null,
                            child: Text('Todas las categorías'),
                          ),
                          for (final cat in categories)
                            DropdownMenuItem<int?>(
                              value: cat.id,
                              child: Text(cat.name),
                            ),
                        ],
                        onChanged: vm.setCategoryFilter,
                      ),
                    ),
                  ],
                ),
              ),
              if (vm.isLoading && vm.posts.isNotEmpty)
                const LinearProgressIndicator(),
              Expanded(
                child: _buildListBody(vm),
              ),
            ],
          );
        },
      ),
      floatingActionButton: FloatingActionButton.extended(
        key: const Key('new_post_fab'),
        heroTag: 'posts_fab',
        onPressed: () => _openEditor(),
        icon: const Icon(Icons.add),
        label: const Text('Nueva entrada'),
      ),
    );
  }

  Widget _buildListBody(PostsViewModel vm) {
    if (vm.isLoading && vm.posts.isEmpty) {
      return const LoadingView(message: 'Cargando entradas...');
    }
    if (vm.errorMessage != null && vm.posts.isEmpty) {
      return ErrorView(
        message: vm.errorMessage!,
        onRetry: vm.loadPosts,
      );
    }
    if (vm.posts.isEmpty) {
      return EmptyView(
        icon: Icons.article_outlined,
        title: 'No se encontraron entradas',
        subtitle: vm.searchQuery.isNotEmpty ||
                vm.statusFilter != null ||
                vm.categoryFilterId != null
            ? 'Prueba limpiando los filtros o la búsqueda.'
            : 'Crea tu primer artículo de estudio con el editor Markdown.',
        action: FilledButton.icon(
          onPressed: () => _openEditor(),
          icon: const Icon(Icons.edit_note),
          label: const Text('Escribir entrada'),
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: vm.loadPosts,
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(20, 8, 20, 90),
        itemCount: vm.posts.length,
        separatorBuilder: (_, _) => const SizedBox(height: 10),
        itemBuilder: (context, index) {
          final post = vm.posts[index];
          return _PostCard(
            post: post,
            onEdit: () => _openEditor(post: post),
            onTogglePublish: () => _togglePublish(post),
            onDelete: () => _confirmDelete(post),
          );
        },
      ),
    );
  }
}

class _PostCard extends StatelessWidget {
  const _PostCard({
    required this.post,
    required this.onEdit,
    required this.onTogglePublish,
    required this.onDelete,
  });

  final Post post;
  final VoidCallback onEdit;
  final VoidCallback onTogglePublish;
  final VoidCallback onDelete;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isPublished = post.isPublished;

    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: onEdit,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 3,
                    ),
                    decoration: BoxDecoration(
                      color: isPublished
                          ? const Color(0xFFDCFCE7)
                          : const Color(0xFFFEF3C7),
                      borderRadius: BorderRadius.circular(999),
                    ),
                    child: Text(
                      post.status.label,
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: isPublished
                            ? const Color(0xFF166534)
                            : const Color(0xFF92400E),
                      ),
                    ),
                  ),
                  if (post.category != null) ...[
                    const SizedBox(width: 8),
                    Chip(
                      label: Text(post.category!.name),
                      visualDensity: VisualDensity.compact,
                    ),
                  ],
                  const SizedBox(width: 8),
                  Text(
                    '${post.readingTimeMin} min',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                  ),
                  const Spacer(),
                  IconButton(
                    tooltip: isPublished ? 'Pasar a borrador' : 'Publicar',
                    onPressed: onTogglePublish,
                    icon: Icon(
                      isPublished
                          ? Icons.unpublished_outlined
                          : Icons.publish_rounded,
                    ),
                  ),
                  IconButton(
                    tooltip: 'Editar',
                    onPressed: onEdit,
                    icon: const Icon(Icons.edit_outlined),
                  ),
                  IconButton(
                    tooltip: 'Eliminar',
                    onPressed: onDelete,
                    icon: Icon(
                      Icons.delete_outline,
                      color: theme.colorScheme.error,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Text(
                post.title,
                style: theme.textTheme.titleMedium?.copyWith(
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 2),
              Text(
                '/blog/${post.slug}',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: theme.colorScheme.primary,
                ),
              ),
              if (post.excerpt != null && post.excerpt!.isNotEmpty) ...[
                const SizedBox(height: 6),
                Text(
                  post.excerpt!,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: theme.textTheme.bodyMedium?.copyWith(
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
