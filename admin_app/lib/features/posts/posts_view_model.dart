import 'package:flutter/foundation.dart';

import '../../core/api_client.dart';
import 'post_models.dart';
import 'posts_repository.dart';

class PostsViewModel extends ChangeNotifier {
  PostsViewModel({required this._repository});

  final PostsRepository _repository;

  List<Post> _posts = const [];
  List<Post> get posts => _posts;

  int _total = 0;
  int get total => _total;

  PostStatus? _statusFilter;
  PostStatus? get statusFilter => _statusFilter;

  int? _categoryFilterId;
  int? get categoryFilterId => _categoryFilterId;

  String _searchQuery = '';
  String get searchQuery => _searchQuery;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  Future<void> loadPosts() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final page = await _repository.fetchPosts(
        status: _statusFilter,
        categoryId: _categoryFilterId,
        search: _searchQuery,
      );
      _posts = page.items;
      _total = page.total;
    } on ApiException catch (e) {
      _errorMessage = e.message;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> setStatusFilter(PostStatus? status) async {
    _statusFilter = status;
    await loadPosts();
  }

  Future<void> setCategoryFilter(int? categoryId) async {
    _categoryFilterId = categoryId;
    await loadPosts();
  }

  Future<void> setSearchQuery(String query) async {
    _searchQuery = query.trim();
    await loadPosts();
  }

  Future<Post> savePost({
    int? existingId,
    required PostDraftPayload payload,
  }) async {
    final saved = existingId == null
        ? await _repository.createPost(payload)
        : await _repository.updatePost(existingId, payload);
    await loadPosts();
    return saved;
  }

  Future<void> togglePublish(Post post) async {
    if (post.isPublished) {
      await _repository.unpublishPost(post.id);
    } else {
      await _repository.publishPost(post.id);
    }
    await loadPosts();
  }

  Future<void> deletePost(int id) async {
    await _repository.deletePost(id);
    await loadPosts();
  }
}
