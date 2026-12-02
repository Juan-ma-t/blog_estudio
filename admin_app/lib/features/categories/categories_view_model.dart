import 'package:flutter/foundation.dart' hide Category;

import '../../core/api_client.dart';
import 'categories_repository.dart';
import 'category_model.dart';

class CategoriesViewModel extends ChangeNotifier {
  CategoriesViewModel({required this._repository});

  final CategoriesRepository _repository;

  List<Category> _categories = const [];
  List<Category> get categories => _categories;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  Future<void> loadCategories() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      _categories = await _repository.fetchAll();
    } on ApiException catch (e) {
      _errorMessage = e.message;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> createCategory({
    required String name,
    String? slug,
    String? description,
  }) async {
    await _repository.create(name: name, slug: slug, description: description);
    await loadCategories();
  }

  Future<void> updateCategory({
    required int id,
    required String name,
    String? slug,
    String? description,
  }) async {
    await _repository.update(
      id: id,
      name: name,
      slug: slug,
      description: description,
    );
    await loadCategories();
  }

  Future<void> deleteCategory(int id) async {
    await _repository.delete(id);
    await loadCategories();
  }
}
