import 'package:flutter/foundation.dart';

import '../../core/api_client.dart';
import 'donation_settings_model.dart';
import 'donations_repository.dart';

class DonationsViewModel extends ChangeNotifier {
  DonationsViewModel({required this._repository});

  final DonationsRepository _repository;

  DonationSettings? _settings;
  DonationSettings? get settings => _settings;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  bool _isSaving = false;
  bool get isSaving => _isSaving;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  Future<void> loadSettings() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      _settings = await _repository.fetchSettings();
    } on ApiException catch (e) {
      _errorMessage = e.message;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<DonationSettings> saveSettings(DonationSettings next) async {
    _isSaving = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final saved = await _repository.updateSettings(next);
      _settings = saved;
      return saved;
    } finally {
      _isSaving = false;
      notifyListeners();
    }
  }
}
