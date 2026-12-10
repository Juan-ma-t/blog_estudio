import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

import 'core/admin_shell.dart';
import 'core/api_client.dart';
import 'core/config.dart';
import 'core/theme.dart';
import 'core/token_storage.dart';
import 'core/widgets/state_views.dart';
import 'features/analytics/analytics_repository.dart';
import 'features/analytics/analytics_view_model.dart';
import 'features/auth/auth_repository.dart';
import 'features/auth/auth_view_model.dart';
import 'features/auth/login_screen.dart';
import 'features/categories/categories_repository.dart';
import 'features/categories/categories_view_model.dart';
import 'features/donations/donations_repository.dart';
import 'features/donations/donations_view_model.dart';
import 'features/media/media_repository.dart';
import 'features/media/media_view_model.dart';
import 'features/posts/posts_repository.dart';
import 'features/posts/posts_view_model.dart';
import 'features/subscribers/subscribers_repository.dart';
import 'features/subscribers/subscribers_view_model.dart';
import 'features/users/users_repository.dart';
import 'features/users/users_view_model.dart';

void main() {
  runApp(const BlogAdminApp());
}

class BlogAdminApp extends StatefulWidget {
  const BlogAdminApp({
    super.key,
    this.apiBaseUrl = AppConfig.apiBaseUrl,
    this.tokenStorage,
    this.httpClient,
  });

  final String apiBaseUrl;
  final TokenStorage? tokenStorage;
  final http.Client? httpClient;

  @override
  State<BlogAdminApp> createState() => _BlogAdminAppState();
}

class _BlogAdminAppState extends State<BlogAdminApp> {
  late final TokenStorage _tokenStorage;
  late final ApiClient _apiClient;
  late final AuthViewModel _authViewModel;
  late final PostsViewModel _postsViewModel;
  late final CategoriesViewModel _categoriesViewModel;
  late final MediaViewModel _mediaViewModel;
  late final SubscribersViewModel _subscribersViewModel;
  late final DonationsViewModel _donationsViewModel;
  late final UsersViewModel _usersViewModel;
  late final AnalyticsViewModel _analyticsViewModel;

  @override
  void initState() {
    super.initState();
    _tokenStorage = widget.tokenStorage ?? SecureTokenStorage();
    _apiClient = ApiClient(
      baseUrl: widget.apiBaseUrl,
      tokenStorage: _tokenStorage,
      httpClient: widget.httpClient,
      onUnauthorized: _handleUnauthorized,
    );

    _authViewModel = AuthViewModel(
      repository: AuthRepository(
        apiClient: _apiClient,
        tokenStorage: _tokenStorage,
      ),
    );
    _postsViewModel = PostsViewModel(
      repository: PostsRepository(apiClient: _apiClient),
    );
    _categoriesViewModel = CategoriesViewModel(
      repository: CategoriesRepository(apiClient: _apiClient),
    );
    _mediaViewModel = MediaViewModel(
      repository: MediaRepository(apiClient: _apiClient),
    );
    _subscribersViewModel = SubscribersViewModel(
      repository: SubscribersRepository(apiClient: _apiClient),
    );
    _donationsViewModel = DonationsViewModel(
      repository: DonationsRepository(apiClient: _apiClient),
    );
    _usersViewModel = UsersViewModel(
      repository: UsersRepository(apiClient: _apiClient),
    );
    _analyticsViewModel = AnalyticsViewModel(
      repository: AnalyticsRepository(apiClient: _apiClient),
    );

    _authViewModel.checkSession();
  }

  Future<void> _handleUnauthorized() async {
    if (_authViewModel.status == AuthStatus.authenticated) {
      await _authViewModel.logout(
        reason: 'Tu sesión expiró. Inicia sesión nuevamente.',
      );
    }
  }

  @override
  void dispose() {
    _authViewModel.dispose();
    _postsViewModel.dispose();
    _categoriesViewModel.dispose();
    _mediaViewModel.dispose();
    _subscribersViewModel.dispose();
    _donationsViewModel.dispose();
    _usersViewModel.dispose();
    _analyticsViewModel.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Panel Admin · Blog de Estudios',
      debugShowCheckedModeBanner: false,
      theme: buildAdminTheme(),
      home: ListenableBuilder(
        listenable: _authViewModel,
        builder: (context, _) {
          return switch (_authViewModel.status) {
            AuthStatus.checking => const Scaffold(
                body: LoadingView(message: 'Verificando sesión...'),
              ),
            AuthStatus.unauthenticated => LoginScreen(
                viewModel: _authViewModel,
              ),
            AuthStatus.authenticated => AdminShell(
                authViewModel: _authViewModel,
                postsViewModel: _postsViewModel,
                categoriesViewModel: _categoriesViewModel,
                mediaViewModel: _mediaViewModel,
                subscribersViewModel: _subscribersViewModel,
                donationsViewModel: _donationsViewModel,
                usersViewModel: _usersViewModel,
                analyticsViewModel: _analyticsViewModel,
              ),
          };
        },
      ),
    );
  }
}
