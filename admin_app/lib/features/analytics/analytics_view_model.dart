import 'package:flutter/foundation.dart';

import '../../core/api_client.dart';
import 'analytics_models.dart';
import 'analytics_repository.dart';

class AnalyticsViewModel extends ChangeNotifier {
  AnalyticsViewModel({required this._repository});

  final AnalyticsRepository _repository;

  AnalyticsSummary? _summary;
  AnalyticsSummary? get summary => _summary;

  int _selectedDays = 30;
  int get selectedDays => _selectedDays;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  Future<void> loadSummary({int? days}) async {
    if (days != null) {
      _selectedDays = days;
    }
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      _summary = await _repository.fetchSummary(days: _selectedDays);
    } on ApiException catch (e) {
      _errorMessage = e.message;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
