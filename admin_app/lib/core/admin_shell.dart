import 'package:flutter/material.dart';

import '../features/auth/auth_view_model.dart';
import '../features/categories/categories_screen.dart';
import '../features/categories/categories_view_model.dart';
import '../features/donations/donations_settings_screen.dart';
import '../features/donations/donations_view_model.dart';
import '../features/media/media_library_screen.dart';
import '../features/media/media_view_model.dart';
import '../features/posts/posts_list_screen.dart';
import '../features/posts/posts_view_model.dart';
import '../features/subscribers/subscribers_screen.dart';
import '../features/subscribers/subscribers_view_model.dart';

/// Contenedor responsive principal: NavigationRail en web/escritorio, NavigationBar en móvil.
class AdminShell extends StatefulWidget {
  const AdminShell({
    super.key,
    required this.authViewModel,
    required this.postsViewModel,
    required this.categoriesViewModel,
    required this.mediaViewModel,
    required this.subscribersViewModel,
    required this.donationsViewModel,
  });

  final AuthViewModel authViewModel;
  final PostsViewModel postsViewModel;
  final CategoriesViewModel categoriesViewModel;
  final MediaViewModel mediaViewModel;
  final SubscribersViewModel subscribersViewModel;
  final DonationsViewModel donationsViewModel;

  @override
  State<AdminShell> createState() => _AdminShellState();
}

class _AdminShellState extends State<AdminShell> {
  int _selectedIndex = 0;

  static const _titles = [
    'Entradas',
    'Categorías',
    'Imágenes',
    'Suscriptores',
    'Donaciones',
  ];

  @override
  Widget build(BuildContext context) {
    final pages = [
      PostsListScreen(
        postsViewModel: widget.postsViewModel,
        categoriesViewModel: widget.categoriesViewModel,
        mediaViewModel: widget.mediaViewModel,
      ),
      CategoriesScreen(viewModel: widget.categoriesViewModel),
      MediaLibraryScreen(viewModel: widget.mediaViewModel),
      SubscribersScreen(viewModel: widget.subscribersViewModel),
      DonationsSettingsScreen(viewModel: widget.donationsViewModel),
    ];

    return LayoutBuilder(
      builder: (context, constraints) {
        final isWide = constraints.maxWidth >= 800;

        return Scaffold(
          appBar: AppBar(
            title: Text(
              'Blog Admin · ${_titles[_selectedIndex]}',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
            actions: [
              if (widget.authViewModel.user != null)
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 8),
                  child: Center(
                    child: Chip(
                      avatar: const Icon(Icons.person_outline, size: 16),
                      label: Text(widget.authViewModel.user!.email),
                    ),
                  ),
                ),
              IconButton(
                tooltip: 'Cerrar sesión',
                onPressed: () => widget.authViewModel.logout(),
                icon: const Icon(Icons.logout_rounded),
              ),
              const SizedBox(width: 8),
            ],
          ),
          body: Row(
            children: [
              if (isWide) ...[
                NavigationRail(
                  selectedIndex: _selectedIndex,
                  onDestinationSelected: (index) {
                    setState(() => _selectedIndex = index);
                  },
                  labelType: NavigationRailLabelType.all,
                  destinations: const [
                    NavigationRailDestination(
                      icon: Icon(Icons.article_outlined),
                      selectedIcon: Icon(Icons.article),
                      label: Text('Entradas'),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.category_outlined),
                      selectedIcon: Icon(Icons.category),
                      label: Text('Categorías'),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.photo_library_outlined),
                      selectedIcon: Icon(Icons.photo_library),
                      label: Text('Imágenes'),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.mail_outline),
                      selectedIcon: Icon(Icons.mail),
                      label: Text('Suscriptores'),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.favorite_outline),
                      selectedIcon: Icon(Icons.favorite),
                      label: Text('Donaciones'),
                    ),
                  ],
                ),
                const VerticalDivider(width: 1),
              ],
              Expanded(
                child: IndexedStack(
                  index: _selectedIndex,
                  children: pages,
                ),
              ),
            ],
          ),
          bottomNavigationBar: isWide
              ? null
              : NavigationBar(
                  selectedIndex: _selectedIndex,
                  onDestinationSelected: (index) {
                    setState(() => _selectedIndex = index);
                  },
                  destinations: const [
                    NavigationDestination(
                      icon: Icon(Icons.article_outlined),
                      selectedIcon: Icon(Icons.article),
                      label: 'Entradas',
                    ),
                    NavigationDestination(
                      icon: Icon(Icons.category_outlined),
                      selectedIcon: Icon(Icons.category),
                      label: 'Categorías',
                    ),
                    NavigationDestination(
                      icon: Icon(Icons.photo_library_outlined),
                      selectedIcon: Icon(Icons.photo_library),
                      label: 'Imágenes',
                    ),
                    NavigationDestination(
                      icon: Icon(Icons.mail_outline),
                      selectedIcon: Icon(Icons.mail),
                      label: 'Suscriptores',
                    ),
                    NavigationDestination(
                      icon: Icon(Icons.favorite_outline),
                      selectedIcon: Icon(Icons.favorite),
                      label: 'Donaciones',
                    ),
                  ],
                ),
        );
      },
    );
  }
}
