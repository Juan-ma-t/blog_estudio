import 'package:flutter/foundation.dart';

import '../../core/api_client.dart';
import '../auth/auth_models.dart';
import 'users_repository.dart';

class UsersViewModel extends ChangeNotifier {
  UsersViewModel({required this._repository});

  final UsersRepository _repository;

  List<AdminUser> _users = const [];
  List<AdminUser> get users => _users;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  Future<void> loadUsers() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      _users = await _repository.fetchAll();
    } on ApiException catch (e) {
      _errorMessage = e.message;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> createUser({
    required String name,
    required String email,
    required String password,
    required String role,
  }) async {
    await _repository.createUser(
      name: name,
      email: email,
      password: password,
      role: role,
    );
    await loadUsers();
  }

  Future<void> updateUser({
    required int id,
    String? name,
    String? role,
    bool? isActive,
    String? password,
  }) async {
    await _repository.updateUser(
      id: id,
      name: name,
      role: role,
      isActive: isActive,
      password: password,
    );
    await loadUsers();
  }

  Future<void> deleteUser(int id) async {
    await _repository.deleteUser(id);
    await loadUsers();
  }
}
