import '../../core/api_client.dart';
import 'post_models.dart';

class PostsRepository {
  PostsRepository({required this._apiClient});

  final ApiClient _apiClient;

  Future<PostsPage> fetchPosts({
    PostStatus? status,
    int? categoryId,
    String? search,
    int skip = 0,
    int limit = 50,
  }) async {
    final params = <String, String>{
      'skip': '$skip',
      'limit': '$limit',
    };
    if (status != null) {
      params['status'] = status.apiValue;
    }
    if (categoryId != null) {
      params['category_id'] = '$categoryId';
    }
    if (search != null && search.trim().isNotEmpty) {
      params['q'] = search.trim();
    }

    final json = await _apiClient.getJson(
      '/api/posts',
      queryParameters: params,
    ) as Map<String, dynamic>;
    return PostsPage.fromJson(json);
  }

  Future<Post> createPost(PostDraftPayload payload) async {
    final json = await _apiClient.postJson(
      '/api/posts',
      body: payload.toJson(),
    ) as Map<String, dynamic>;
    return Post.fromJson(json);
  }

  Future<Post> updatePost(int id, PostDraftPayload payload) async {
    final json = await _apiClient.putJson(
      '/api/posts/$id',
      body: payload.toJson(),
    ) as Map<String, dynamic>;
    return Post.fromJson(json);
  }

  Future<Post> publishPost(int id) async {
    final json = await _apiClient.postJson('/api/posts/$id/publish')
        as Map<String, dynamic>;
    return Post.fromJson(json);
  }

  Future<Post> unpublishPost(int id) async {
    final json = await _apiClient.postJson('/api/posts/$id/unpublish')
        as Map<String, dynamic>;
    return Post.fromJson(json);
  }

  Future<void> deletePost(int id) => _apiClient.delete('/api/posts/$id');
}
