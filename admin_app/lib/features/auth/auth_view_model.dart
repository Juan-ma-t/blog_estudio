import 'package:flutter/foundation.dart';

import '../../core/api_client.dart';
import 'auth_models.dart';
import 'auth_repository.dart';

enum AuthStatus { checking, unauthenticated, authenticated }

class AuthViewModel extends ChangeNotifier {
  AuthViewModel({required this._repository});

  final AuthRepository _repository;

  AuthStatus _status = AuthStatus.checking;
  AuthStatus get status => _status;

  AdminUser? _user;
  AdminUser? get user => _user;

  bool _isSubmitting = false;
  bool get isSubmitting => _isSubmitting;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  Future<void> checkSession() async {
    _status = AuthStatus.checking;
    _errorMessage = null;
    notifyListeners();

    try {
      final restoredUser = await _repository.restoreSession();
      if (restoredUser != null) {
        _user = restoredUser;
        _status = AuthStatus.authenticated;
      } else {
        _user = null;
        _status = AuthStatus.unauthenticated;
      }
    } on ApiException catch (e) {
      _user = null;
      _status = AuthStatus.unauthenticated;
      _errorMessage = e.message;
    } catch (_) {
      _user = null;
      _status = AuthStatus.unauthenticated;
    }
    notifyListeners();
  }

  Future<bool> login({
    required String email,
    required String password,
  }) async {
    _isSubmitting = true;
    _errorMessage = null;
    notifyListeners();

    try {
      _user = await _repository.login(email: email, password: password);
      _status = AuthStatus.authenticated;
      return true;
    } on ApiException catch (e) {
      _errorMessage = e.message;
      return false;
    } finally {
      _isSubmitting = false;
      notifyListeners();
    }
  }

  Future<void> logout({String? reason}) async {
    await _repository.logout();
    _user = null;
    _status = AuthStatus.unauthenticated;
    _errorMessage = reason;
    notifyListeners();
  }
}
