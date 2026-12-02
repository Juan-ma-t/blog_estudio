import 'package:flutter/foundation.dart';

import '../../core/api_client.dart';
import 'media_model.dart';
import 'media_repository.dart';

class MediaViewModel extends ChangeNotifier {
  MediaViewModel({required this._repository});

  final MediaRepository _repository;

  List<MediaItem> _items = const [];
  List<MediaItem> get items => _items;

  int _total = 0;
  int get total => _total;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  bool _isUploading = false;
  bool get isUploading => _isUploading;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  Future<void> loadMedia() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final page = await _repository.fetchMedia();
      _items = page.items;
      _total = page.total;
    } on ApiException catch (e) {
      _errorMessage = e.message;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<MediaItem> uploadImage({
    required Uint8List bytes,
    required String filename,
    String? altText,
  }) async {
    _isUploading = true;
    notifyListeners();
    try {
      final created = await _repository.uploadImage(
        bytes: bytes,
        filename: filename,
        altText: altText,
      );
      await loadMedia();
      return created;
    } finally {
      _isUploading = false;
      notifyListeners();
    }
  }

  Future<void> deleteMedia(int id) async {
    await _repository.deleteMedia(id);
    await loadMedia();
  }
}
