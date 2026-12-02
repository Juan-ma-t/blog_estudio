import 'dart:typed_data';

import '../../core/api_client.dart';
import 'media_model.dart';

class MediaRepository {
  MediaRepository({required this._apiClient});

  final ApiClient _apiClient;

  Future<MediaPage> fetchMedia({int skip = 0, int limit = 60}) async {
    final json = await _apiClient.getJson(
      '/api/media',
      queryParameters: {
        'skip': '$skip',
        'limit': '$limit',
      },
    ) as Map<String, dynamic>;
    return MediaPage.fromJson(json);
  }

  Future<MediaItem> uploadImage({
    required Uint8List bytes,
    required String filename,
    String? altText,
  }) async {
    final fields = <String, String>{};
    if (altText != null && altText.trim().isNotEmpty) {
      fields['alt_text'] = altText.trim();
    }
    final json = await _apiClient.postMultipart(
      '/api/media',
      fieldName: 'file',
      bytes: bytes,
      filename: filename,
      fields: fields,
    ) as Map<String, dynamic>;
    return MediaItem.fromJson(json);
  }

  Future<void> deleteMedia(int id) => _apiClient.delete('/api/media/$id');
}
