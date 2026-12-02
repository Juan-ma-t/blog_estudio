import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import 'token_storage.dart';

/// Error estructurado devuelto por la API FastAPI o por fallo de red.
class ApiException implements Exception {
  const ApiException({
    required this.message,
    this.statusCode,
  });

  final String message;
  final int? statusCode;

  bool get isUnauthorized => statusCode == 401;

  @override
  String toString() => message;
}

/// Cliente HTTP centralizado que inyecta JWT, decodifica UTF-8 y normaliza errores.
class ApiClient {
  ApiClient({
    required String baseUrl,
    required this._tokenStorage,
    http.Client? httpClient,
    this.onUnauthorized,
  })  : _baseUrl = baseUrl.endsWith('/')
            ? baseUrl.substring(0, baseUrl.length - 1)
            : baseUrl,
        _httpClient = httpClient ?? http.Client();

  final String _baseUrl;
  final TokenStorage _tokenStorage;
  final http.Client _httpClient;
  final Future<void> Function()? onUnauthorized;

  Uri _buildUri(String path, [Map<String, String>? queryParameters]) {
    final normalizedPath = path.startsWith('/') ? path : '/$path';
    final uri = Uri.parse('$_baseUrl$normalizedPath');
    if (queryParameters == null || queryParameters.isEmpty) {
      return uri;
    }
    return uri.replace(queryParameters: queryParameters);
  }

  Future<Map<String, String>> _buildHeaders({
    bool requiresAuth = true,
    bool jsonContent = true,
  }) async {
    final headers = <String, String>{
      'Accept': 'application/json',
    };
    if (jsonContent) {
      headers['Content-Type'] = 'application/json; charset=utf-8';
    }
    if (requiresAuth) {
      final token = await _tokenStorage.readToken();
      if (token != null && token.isNotEmpty) {
        headers['Authorization'] = 'Bearer $token';
      }
    }
    return headers;
  }

  Future<dynamic> getJson(
    String path, {
    Map<String, String>? queryParameters,
    bool requiresAuth = true,
  }) async {
    try {
      final response = await _httpClient.get(
        _buildUri(path, queryParameters),
        headers: await _buildHeaders(
          requiresAuth: requiresAuth,
          jsonContent: false,
        ),
      );
      return await _handleResponse(response, triggerUnauthorized: requiresAuth);
    } on ApiException {
      rethrow;
    } catch (_) {
      throw const ApiException(
        message: 'No se pudo conectar con el servidor. Verifica que el backend esté activo.',
      );
    }
  }

  Future<dynamic> postJson(
    String path, {
    Object? body,
    bool requiresAuth = true,
  }) async {
    try {
      final response = await _httpClient.post(
        _buildUri(path),
        headers: await _buildHeaders(requiresAuth: requiresAuth),
        body: body != null ? jsonEncode(body) : null,
      );
      return await _handleResponse(response, triggerUnauthorized: requiresAuth);
    } on ApiException {
      rethrow;
    } catch (_) {
      throw const ApiException(
        message: 'No se pudo conectar con el servidor. Verifica que el backend esté activo.',
      );
    }
  }

  Future<dynamic> putJson(
    String path, {
    required Object body,
    bool requiresAuth = true,
  }) async {
    try {
      final response = await _httpClient.put(
        _buildUri(path),
        headers: await _buildHeaders(requiresAuth: requiresAuth),
        body: jsonEncode(body),
      );
      return await _handleResponse(response, triggerUnauthorized: requiresAuth);
    } on ApiException {
      rethrow;
    } catch (_) {
      throw const ApiException(
        message: 'No se pudo conectar con el servidor. Verifica que el backend esté activo.',
      );
    }
  }

  Future<void> delete(
    String path, {
    bool requiresAuth = true,
  }) async {
    try {
      final response = await _httpClient.delete(
        _buildUri(path),
        headers: await _buildHeaders(
          requiresAuth: requiresAuth,
          jsonContent: false,
        ),
      );
      await _handleResponse(response, triggerUnauthorized: requiresAuth);
    } on ApiException {
      rethrow;
    } catch (_) {
      throw const ApiException(
        message: 'No se pudo conectar con el servidor. Verifica que el backend esté activo.',
      );
    }
  }

  /// Sube un archivo en memoria (bytes) para compatibilidad total con Web, Android y Desktop.
  Future<dynamic> postMultipart(
    String path, {
    required String fieldName,
    required Uint8List bytes,
    required String filename,
    Map<String, String>? fields,
  }) async {
    try {
      final request = http.MultipartRequest('POST', _buildUri(path));
      final headers = await _buildHeaders(
        requiresAuth: true,
        jsonContent: false,
      );
      request.headers.addAll(headers);
      if (fields != null) {
        request.fields.addAll(fields);
      }
      request.files.add(
        http.MultipartFile.fromBytes(
          fieldName,
          bytes,
          filename: filename,
        ),
      );

      final streamed = await _httpClient.send(request);
      final response = await http.Response.fromStream(streamed);
      return await _handleResponse(response, triggerUnauthorized: true);
    } on ApiException {
      rethrow;
    } catch (_) {
      throw const ApiException(
        message: 'Error de red al subir la imagen al servidor.',
      );
    }
  }

  Future<dynamic> _handleResponse(
    http.Response response, {
    required bool triggerUnauthorized,
  }) async {
    final status = response.statusCode;
    final bodyText =
        response.bodyBytes.isEmpty ? '' : utf8.decode(response.bodyBytes);

    if (status >= 200 && status < 300) {
      if (status == 204 || bodyText.trim().isEmpty) {
        return null;
      }
      return jsonDecode(bodyText);
    }

    if (status == 401 && triggerUnauthorized && onUnauthorized != null) {
      await onUnauthorized!();
    }

    throw ApiException(
      statusCode: status,
      message: _extractErrorMessage(bodyText, status),
    );
  }

  String _extractErrorMessage(String bodyText, int statusCode) {
    if (bodyText.trim().isNotEmpty) {
      try {
        final decoded = jsonDecode(bodyText);
        if (decoded is Map<String, dynamic> && decoded['detail'] != null) {
          final detail = decoded['detail'];
          if (detail is String && detail.trim().isNotEmpty) {
            return detail;
          }
          if (detail is List && detail.isNotEmpty) {
            final first = detail.first;
            if (first is Map<String, dynamic> && first['msg'] is String) {
              return first['msg'] as String;
            }
          }
        }
      } catch (_) {
        // Si no es JSON válido, usamos un mensaje genérico claro
      }
    }

    return switch (statusCode) {
      400 => 'Solicitud inválida. Revisa los datos ingresados.',
      401 => 'Tu sesión expiró o las credenciales no son válidas.',
      403 => 'No tienes permiso para realizar esta acción.',
      404 => 'El recurso solicitado no existe.',
      409 => 'Ya existe un registro con ese nombre o slug.',
      413 => 'El archivo supera el tamaño máximo permitido.',
      422 => 'Hay campos con formato inválido.',
      429 => 'Demasiados intentos seguidos. Espera un momento.',
      _ => 'Error del servidor (HTTP $statusCode).',
    };
  }
}
