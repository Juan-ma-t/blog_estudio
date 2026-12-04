import 'package:flutter/foundation.dart';

import '../../core/api_client.dart';
import 'subscriber_model.dart';
import 'subscribers_repository.dart';

class SubscribersViewModel extends ChangeNotifier {
  SubscribersViewModel({required this._repository});

  final SubscribersRepository _repository;

  List<Subscriber> _items = const [];
  List<Subscriber> get items => _items;

  int _total = 0;
  int get total => _total;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  Future<void> loadSubscribers() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final page = await _repository.fetchSubscribers();
      _items = page.items;
      _total = page.total;
    } on ApiException catch (e) {
      _errorMessage = e.message;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
