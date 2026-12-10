import 'dart:convert';

import 'package:admin_app/core/token_storage.dart';
import 'package:admin_app/features/media/media_model.dart';
import 'package:admin_app/features/posts/markdown_latex_preview.dart';
import 'package:admin_app/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_math_fork/flutter_math.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  testWidgets('Login exitoso guarda JWT y muestra lista de entradas', (
    WidgetTester tester,
  ) async {
    final storage = InMemoryTokenStorage();
    final mockClient = MockClient((request) async {
      if (request.url.path == '/api/auth/login' && request.method == 'POST') {
        return http.Response(
          jsonEncode({
            'access_token': 'jwt-token-de-prueba',
            'token_type': 'bearer',
            'expires_in': 3600,
            'user': {
              'id': 1,
              'name': 'Juanma',
              'email': 'juanma@blog.dev',
              'role': 'admin',
              'is_active': true,
              'created_at': '2026-12-02T10:00:00Z',
            },
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/categories') {
        return http.Response(
          jsonEncode([
            {
              'id': 1,
              'name': 'Física',
              'slug': 'fisica',
              'description': 'Mecánica clásica',
              'created_at': '2026-12-02T10:00:00Z',
              'updated_at': '2026-12-02T10:00:00Z',
            },
          ]),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/posts') {
        expect(
          request.headers['Authorization'],
          equals('Bearer jwt-token-de-prueba'),
        );
        return http.Response(
          jsonEncode({
            'items': [
              {
                'id': 1,
                'title': 'Leyes de Newton',
                'slug': 'leyes-de-newton',
                'excerpt': 'Dinámica básica',
                'content_md': '## Introducción\nTexto',
                'cover_image_url': null,
                'cover_image_alt': null,
                'status': 'published',
                'reading_time_min': 2,
                'meta_title': null,
                'meta_description': null,
                'published_at': '2026-12-02T10:00:00Z',
                'category_id': 1,
                'category': {
                  'id': 1,
                  'name': 'Física',
                  'slug': 'fisica',
                },
                'created_at': '2026-12-02T10:00:00Z',
                'updated_at': '2026-12-02T10:00:00Z',
              },
            ],
            'total': 1,
            'skip': 0,
            'limit': 50,
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/media') {
        return http.Response(
          jsonEncode({'items': [], 'total': 0, 'skip': 0, 'limit': 60}),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/analytics/summary') {
        return http.Response(
          jsonEncode({
            'days': 30,
            'total_views': 42,
            'views_today': 5,
            'views_last_7_days': 18,
            'views_period': 42,
            'unique_visitors_period': 27,
            'daily_views': [
              {'date': '2026-12-09', 'views': 3, 'unique_visitors': 2},
              {'date': '2026-12-10', 'views': 5, 'unique_visitors': 4},
            ],
            'top_posts': [
              {
                'post_id': 1,
                'title': 'Leyes de Newton',
                'slug': 'leyes-de-newton',
                'views': 19,
              },
            ],
            'top_referrers': [
              {'host': 'google.com', 'views': 11},
            ],
            'cloudflare_enabled': true,
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/subscribers') {
        return http.Response(
          jsonEncode({'items': [], 'total': 0, 'skip': 0, 'limit': 100}),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/donations/settings') {
        return http.Response(
          jsonEncode({
            'enabled': false,
            'kofi_url': null,
            'buymeacoffee_url': null,
            'description': null,
            'updated_at': null,
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/auth/users') {
        return http.Response(
          jsonEncode([
            {
              'id': 1,
              'name': 'Juanma',
              'email': 'juanma@blog.dev',
              'role': 'admin',
              'is_active': true,
              'created_at': '2026-12-02T10:00:00Z',
            },
          ]),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      return http.Response('Not found', 404);
    });

    await tester.pumpWidget(
      BlogAdminApp(
        apiBaseUrl: 'http://localhost:8000',
        tokenStorage: storage,
        httpClient: mockClient,
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Panel de Administración'), findsOneWidget);

    await tester.enterText(
      find.byKey(const Key('login_email_field')),
      'juanma@blog.dev',
    );
    await tester.enterText(
      find.byKey(const Key('login_password_field')),
      'PasswordSegura123!',
    );
    await tester.tap(find.byKey(const Key('login_submit_button')));
    await tester.pumpAndSettle();

    expect(await storage.readToken(), equals('jwt-token-de-prueba'));
    expect(find.text('Leyes de Newton'), findsOneWidget);
    expect(find.text('/blog/leyes-de-newton'), findsOneWidget);
  });

  testWidgets('Login fallido muestra mensaje de error del backend', (
    WidgetTester tester,
  ) async {
    final mockClient = MockClient((request) async {
      return http.Response(
        jsonEncode({'detail': 'Credenciales inválidas.'}),
        401,
        headers: {'content-type': 'application/json; charset=utf-8'},
      );
    });

    await tester.pumpWidget(
      BlogAdminApp(
        apiBaseUrl: 'http://localhost:8000',
        tokenStorage: InMemoryTokenStorage(),
        httpClient: mockClient,
      ),
    );
    await tester.pumpAndSettle();

    await tester.enterText(
      find.byKey(const Key('login_email_field')),
      'juanma@blog.dev',
    );
    await tester.enterText(
      find.byKey(const Key('login_password_field')),
      'clave-mala',
    );
    await tester.tap(find.byKey(const Key('login_submit_button')));
    await tester.pumpAndSettle();

    expect(find.text('Credenciales inválidas.'), findsOneWidget);
  });

  testWidgets('Editor Markdown muestra vista previa en vivo y publica entrada',
      (WidgetTester tester) async {
    // Pantalla ancha (Web) para activar vista dividida editor + preview
    tester.view.physicalSize = const Size(1280, 900);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);

    Map<String, dynamic>? createdPayload;
    Map<String, dynamic>? savedDonationsPayload;
    final posts = <Map<String, dynamic>>[];

    final mockClient = MockClient((request) async {
      if (request.url.path == '/api/auth/me') {
        return http.Response(
          jsonEncode({
            'id': 1,
            'name': 'Juanma',
            'email': 'juanma@blog.dev',
            'role': 'admin',
            'is_active': true,
            'created_at': '2026-12-02T10:00:00Z',
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/auth/users' && request.method == 'GET') {
        return http.Response(
          jsonEncode([
            {
              'id': 1,
              'name': 'Juanma',
              'email': 'juanma@blog.dev',
              'role': 'admin',
              'is_active': true,
              'created_at': '2026-12-02T10:00:00Z',
            },
          ]),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/categories') {
        return http.Response(
          jsonEncode([]),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/media') {
        return http.Response(
          jsonEncode({'items': [], 'total': 0, 'skip': 0, 'limit': 60}),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/analytics/summary') {
        return http.Response(
          jsonEncode({
            'days': 30,
            'total_views': 42,
            'views_today': 5,
            'views_last_7_days': 18,
            'views_period': 42,
            'unique_visitors_period': 27,
            'daily_views': [
              {'date': '2026-12-09', 'views': 3, 'unique_visitors': 2},
              {'date': '2026-12-10', 'views': 5, 'unique_visitors': 4},
            ],
            'top_posts': [
              {
                'post_id': 1,
                'title': 'Leyes de Newton',
                'slug': 'leyes-de-newton',
                'views': 19,
              },
            ],
            'top_referrers': [
              {'host': 'google.com', 'views': 11},
            ],
            'cloudflare_enabled': true,
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/subscribers') {
        return http.Response(
          jsonEncode({
            'items': [
              {
                'id': 1,
                'email': 'lector@estudios.dev',
                'confirmed': false,
                'created_at': '2026-12-04T06:00:00Z',
              },
            ],
            'total': 1,
            'skip': 0,
            'limit': 100,
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/donations/settings' &&
          request.method == 'GET') {
        return http.Response(
          jsonEncode({
            'enabled': false,
            'kofi_url': null,
            'buymeacoffee_url': null,
            'description': null,
            'updated_at': null,
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/donations/settings' &&
          request.method == 'PUT') {
        savedDonationsPayload =
            jsonDecode(utf8.decode(request.bodyBytes)) as Map<String, dynamic>;
        return http.Response(
          jsonEncode({
            ...savedDonationsPayload!,
            'updated_at': '2026-12-07T06:35:00Z',
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/posts' && request.method == 'GET') {
        return http.Response(
          jsonEncode({
            'items': posts,
            'total': posts.length,
            'skip': 0,
            'limit': 50,
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/posts' && request.method == 'POST') {
        createdPayload =
            jsonDecode(utf8.decode(request.bodyBytes)) as Map<String, dynamic>;
        final created = {
          'id': 10,
          'title': createdPayload!['title'],
          'slug': 'energia-potencial',
          'excerpt': createdPayload!['excerpt'],
          'content_md': createdPayload!['content_md'],
          'cover_image_url': null,
          'cover_image_alt': null,
          'status': createdPayload!['status'],
          'reading_time_min': 1,
          'meta_title': null,
          'meta_description': null,
          'published_at': '2026-12-02T12:00:00Z',
          'category_id': null,
          'category': null,
          'created_at': '2026-12-02T12:00:00Z',
          'updated_at': '2026-12-02T12:00:00Z',
        };
        posts.add(created);
        return http.Response(
          jsonEncode(created),
          201,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      return http.Response('Not found', 404);
    });

    await tester.pumpWidget(
      BlogAdminApp(
        apiBaseUrl: 'http://localhost:8000',
        tokenStorage: InMemoryTokenStorage('valid-token'),
        httpClient: mockClient,
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(const Key('new_post_fab')));
    await tester.pumpAndSettle();

    await tester.enterText(
      find.byKey(const Key('editor_title_field')),
      'Energía Potencial',
    );
    await tester.enterText(
      find.byKey(const Key('editor_markdown_field')),
      '## Concepto clave\nLa energía depende de la altura.',
    );
    await tester.pump();

    // Vista previa en vivo renderiza el encabezado y texto Markdown
    expect(find.text('Concepto clave'), findsOneWidget);

    // Agregar una fuente de estudio al artículo
    await tester.scrollUntilVisible(
      find.byKey(const Key('add_source_button')),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.byKey(const Key('add_source_button')));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byKey(const Key('source_title_field')),
      'Feynman Lectures on Physics',
    );
    await tester.enterText(
      find.byKey(const Key('source_url_field')),
      'https://www.feynmanlectures.caltech.edu/',
    );
    await tester.tap(find.byKey(const Key('source_save_button')));
    await tester.pumpAndSettle();
    expect(find.text('Feynman Lectures on Physics'), findsOneWidget);

    await tester.tap(find.byKey(const Key('publish_post_button')));
    await tester.pumpAndSettle();

    expect(createdPayload, isNotNull);
    expect(createdPayload!['title'], equals('Energía Potencial'));
    expect(createdPayload!['status'], equals('published'));
    expect(
      (createdPayload!['sources'] as List).first['title'],
      equals('Feynman Lectures on Physics'),
    );
    expect(find.text('Energía Potencial'), findsOneWidget);

    // Navegar a la pestaña Suscriptores (solo lectura) muestra los registros
    await tester.tap(find.text('Suscriptores'));
    await tester.pumpAndSettle();
    expect(find.text('lector@estudios.dev'), findsOneWidget);
    expect(find.text('Pendiente'), findsOneWidget);

    // Navegar a la pestaña Donaciones permite activar/configurar enlaces
    await tester.tap(find.text('Donaciones'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('donations_enabled_switch')));
    await tester.enterText(
      find.byKey(const Key('donations_kofi_field')),
      'https://ko-fi.com/juanma',
    );
    await tester.tap(find.byKey(const Key('donations_save_button')));
    await tester.pumpAndSettle();

    expect(savedDonationsPayload, isNotNull);
    expect(savedDonationsPayload!['enabled'], isTrue);
    expect(
      savedDonationsPayload!['kofi_url'],
      equals('https://ko-fi.com/juanma'),
    );
  });

  testWidgets('Usuario con rol escritor solo ve Entradas, Categorías e Imágenes',
      (WidgetTester tester) async {
    tester.view.physicalSize = const Size(1280, 900);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);

    final mockClient = MockClient((request) async {
      if (request.url.path == '/api/auth/me') {
        return http.Response(
          jsonEncode({
            'id': 2,
            'name': 'Ana Escritora',
            'email': 'ana@blog.dev',
            'role': 'writer',
            'is_active': true,
            'created_at': '2026-12-07T06:00:00Z',
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/categories') {
        return http.Response(
          jsonEncode([]),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/posts') {
        return http.Response(
          jsonEncode({'items': [], 'total': 0, 'skip': 0, 'limit': 50}),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/media') {
        return http.Response(
          jsonEncode({'items': [], 'total': 0, 'skip': 0, 'limit': 60}),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      return http.Response('Forbidden', 403);
    });

    await tester.pumpWidget(
      BlogAdminApp(
        apiBaseUrl: 'http://localhost:8000',
        tokenStorage: InMemoryTokenStorage('writer-token'),
        httpClient: mockClient,
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Entradas'), findsOneWidget);
    expect(find.text('Categorías'), findsOneWidget);
    expect(find.text('Imágenes'), findsOneWidget);
    expect(find.text('Usuarios'), findsNothing);
    expect(find.text('Donaciones'), findsNothing);
    expect(find.text('Suscriptores'), findsNothing);
    expect(find.text('Estadísticas'), findsNothing);
  });

  testWidgets('MarkdownLatexPreview renderiza fórmulas en línea y en bloque', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: MarkdownLatexPreview(
            data: 'La energía es \$E = mc^2\$ en física.\n\n'
                '\$\$\n\\int_0^1 x^2 \\, dx = \\frac{1}{3}\n\$\$',
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byType(Math), findsNWidgets(2));
    expect(find.textContaining(r'$E = mc^2$'), findsNothing);
  });

  testWidgets('MarkdownLatexPreview resalta código Python con colores y etiqueta', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: MarkdownLatexPreview(
            data: '```python\n'
                'import pandas as pd\n'
                'import matplotlib.pyplot as plt\n'
                '```',
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('python'), findsOneWidget);
    final selectable = tester.widget<SelectableText>(
      find.byType(SelectableText),
    );
    final rootSpan = selectable.textSpan!;
    final children = rootSpan.children!.cast<TextSpan>();
    final importSpan = children.firstWhere((s) => s.text == 'import');
    expect(importSpan.style?.color, equals(const Color(0xFF93C5FD)));
    final pandasSpan = children.firstWhere((s) => s.text == 'pandas');
    expect(pandasSpan.style?.color, equals(const Color(0xFF67E8F9)));
  });

  testWidgets('Pestaña Estadísticas muestra métricas, top artículos y Cloudflare', (
    WidgetTester tester,
  ) async {
    tester.view.physicalSize = const Size(1280, 900);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(tester.view.resetPhysicalSize);

    final mockClient = MockClient((request) async {
      if (request.url.path == '/api/auth/me') {
        return http.Response(
          jsonEncode({
            'id': 1,
            'name': 'Juanma',
            'email': 'juanma@blog.dev',
            'role': 'admin',
            'is_active': true,
            'created_at': '2026-12-02T10:00:00Z',
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/analytics/summary') {
        return http.Response(
          jsonEncode({
            'days': 30,
            'total_views': 128,
            'views_today': 12,
            'views_last_7_days': 49,
            'views_period': 128,
            'unique_visitors_period': 84,
            'daily_views': [
              {'date': '2026-12-09', 'views': 9, 'unique_visitors': 6},
              {'date': '2026-12-10', 'views': 12, 'unique_visitors': 8},
            ],
            'top_posts': [
              {
                'post_id': 2,
                'title': 'Modelo de regresión lineal',
                'slug': 'modelo-regresion-lineal',
                'views': 55,
              },
            ],
            'top_referrers': [
              {'host': 'google.com', 'views': 31},
            ],
            'cloudflare_enabled': true,
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/categories' ||
          request.url.path == '/api/auth/users') {
        return http.Response(
          jsonEncode([]),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/api/donations/settings') {
        return http.Response(
          jsonEncode({
            'enabled': false,
            'kofi_url': null,
            'buymeacoffee_url': null,
            'description': null,
            'updated_at': null,
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      return http.Response(
        jsonEncode({'items': [], 'total': 0, 'skip': 0, 'limit': 50}),
        200,
        headers: {'content-type': 'application/json; charset=utf-8'},
      );
    });

    await tester.pumpWidget(
      BlogAdminApp(
        apiBaseUrl: 'http://localhost:8000',
        tokenStorage: InMemoryTokenStorage('admin-token'),
        httpClient: mockClient,
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('Estadísticas'));
    await tester.pumpAndSettle();

    expect(find.text('128'), findsOneWidget);
    expect(find.text('84'), findsOneWidget);
    expect(find.text('Modelo de regresión lineal'), findsOneWidget);
    expect(find.text('google.com'), findsOneWidget);
    expect(find.text('Cloudflare Web Analytics: Activo'), findsOneWidget);
  });

  test('MediaItem deserializa JSON y expone enlace Markdown', () {
    final item = MediaItem.fromJson({
      'id': 7,
      'url': 'https://cdn.example.com/demo.webp',
      'alt_text': 'Gráfica seno',
      'width': 800,
      'height': 600,
      'markdown': '![Gráfica seno](https://cdn.example.com/demo.webp)',
      'created_at': '2026-12-02T12:00:00Z',
    });
    expect(item.id, equals(7));
    expect(item.width, equals(800));
    expect(
      item.markdown,
      equals('![Gráfica seno](https://cdn.example.com/demo.webp)'),
    );
  });
}
