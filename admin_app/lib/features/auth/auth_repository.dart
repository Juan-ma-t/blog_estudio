import '../../core/api_client.dart';
import '../../core/token_storage.dart';
import 'auth_models.dart';

class AuthRepository {
  AuthRepository({
    required this._apiClient,
    required this._tokenStorage,
  });

  final ApiClient _apiClient;
  final TokenStorage _tokenStorage;

  Future<AdminUser> login({
    required String email,
    required String password,
  }) async {
    final json = await _apiClient.postJson(
      '/api/auth/login',
      requiresAuth: false,
      body: {
        'email': email.trim(),
        'password': password,
      },
    ) as Map<String, dynamic>;

    final session = AuthSession.fromJson(json);
    await _tokenStorage.writeToken(session.accessToken);
    return session.user;
  }

  /// Valida si existe un JWT guardado y sigue vigente en el servidor.
  Future<AdminUser?> restoreSession() async {
    final token = await _tokenStorage.readToken();
    if (token == null || token.isEmpty) {
      return null;
    }
    try {
      final json = await _apiClient.getJson('/api/auth/me')
          as Map<String, dynamic>;
      return AdminUser.fromJson(json);
    } on ApiException catch (e) {
      if (e.isUnauthorized) {
        await _tokenStorage.deleteToken();
        return null;
      }
      rethrow;
    }
  }

  Future<void> logout() => _tokenStorage.deleteToken();
}
