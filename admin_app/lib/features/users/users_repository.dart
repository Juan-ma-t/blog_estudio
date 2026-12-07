import '../../core/api_client.dart';
import '../auth/auth_models.dart';

class UsersRepository {
  UsersRepository({required this._apiClient});

  final ApiClient _apiClient;

  Future<List<AdminUser>> fetchAll() async {
    final jsonList = await _apiClient.getJson('/api/auth/users') as List<dynamic>;
    return jsonList
        .cast<Map<String, dynamic>>()
        .map(AdminUser.fromJson)
        .toList();
  }

  Future<AdminUser> createUser({
    required String name,
    required String email,
    required String password,
    required String role,
  }) async {
    final json = await _apiClient.postJson(
      '/api/auth/users',
      body: {
        'name': name.trim(),
        'email': email.trim(),
        'password': password,
        'role': role,
      },
    ) as Map<String, dynamic>;
    return AdminUser.fromJson(json);
  }

  Future<AdminUser> updateUser({
    required int id,
    String? name,
    String? role,
    bool? isActive,
    String? password,
  }) async {
    final body = <String, dynamic>{
      if (name != null && name.trim().isNotEmpty) 'name': name.trim(),
      'role': ?role,
      'is_active': ?isActive,
      if (password != null && password.isNotEmpty) 'password': password,
    };
    final json = await _apiClient.putJson('/api/auth/users/$id', body: body)
        as Map<String, dynamic>;
    return AdminUser.fromJson(json);
  }

  Future<void> deleteUser(int id) => _apiClient.delete('/api/auth/users/$id');
}
