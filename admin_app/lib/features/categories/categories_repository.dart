import '../../core/api_client.dart';
import 'category_model.dart';

class CategoriesRepository {
  CategoriesRepository({required this._apiClient});

  final ApiClient _apiClient;

  Future<List<Category>> fetchAll() async {
    final jsonList = await _apiClient.getJson(
      '/api/categories',
      queryParameters: {'limit': '100'},
    ) as List<dynamic>;
    return jsonList
        .cast<Map<String, dynamic>>()
        .map(Category.fromJson)
        .toList();
  }

  Future<Category> create({
    required String name,
    String? slug,
    String? description,
  }) async {
    final payload = <String, dynamic>{
      'name': name.trim(),
      if (slug != null && slug.trim().isNotEmpty) 'slug': slug.trim(),
      'description':
          description != null && description.trim().isNotEmpty
              ? description.trim()
              : null,
    };
    final json = await _apiClient.postJson('/api/categories', body: payload)
        as Map<String, dynamic>;
    return Category.fromJson(json);
  }

  Future<Category> update({
    required int id,
    required String name,
    String? slug,
    String? description,
  }) async {
    final payload = <String, dynamic>{
      'name': name.trim(),
      if (slug != null && slug.trim().isNotEmpty) 'slug': slug.trim(),
      'description':
          description != null && description.trim().isNotEmpty
              ? description.trim()
              : null,
    };
    final json = await _apiClient.putJson('/api/categories/$id', body: payload)
        as Map<String, dynamic>;
    return Category.fromJson(json);
  }

  Future<void> delete(int id) => _apiClient.delete('/api/categories/$id');
}
