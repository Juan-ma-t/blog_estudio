import 'package:flutter/material.dart';

import '../features/analytics/analytics_screen.dart';
import '../features/analytics/analytics_view_model.dart';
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
import '../features/users/users_screen.dart';
import '../features/users/users_view_model.dart';

class _ShellSection {
  const _ShellSection({
    required this.title,
    required this.icon,
    required this.selectedIcon,
    required this.page,
  });

  final String title;
  final IconData icon;
  final IconData selectedIcon;
  final Widget page;
}

/// Contenedor responsive principal: muestra solo las secciones permitidas según rol.
class AdminShell extends StatefulWidget {
  const AdminShell({
    super.key,
    required this.authViewModel,
    required this.postsViewModel,
    required this.categoriesViewModel,
    required this.mediaViewModel,
    required this.subscribersViewModel,
    required this.donationsViewModel,
    required this.usersViewModel,
    required this.analyticsViewModel,
  });

  final AuthViewModel authViewModel;
  final PostsViewModel postsViewModel;
  final CategoriesViewModel categoriesViewModel;
  final MediaViewModel mediaViewModel;
  final SubscribersViewModel subscribersViewModel;
  final DonationsViewModel donationsViewModel;
  final UsersViewModel usersViewModel;
  final AnalyticsViewModel analyticsViewModel;

  @override
  State<AdminShell> createState() => _AdminShellState();
}

class _AdminShellState extends State<AdminShell> {
  int _selectedIndex = 0;

  @override
  Widget build(BuildContext context) {
    final user = widget.authViewModel.user;
    final isAdmin = user?.isAdmin ?? false;

    final sections = <_ShellSection>[
      _ShellSection(
        title: 'Entradas',
        icon: Icons.article_outlined,
        selectedIcon: Icons.article,
        page: PostsListScreen(
          postsViewModel: widget.postsViewModel,
          categoriesViewModel: widget.categoriesViewModel,
          mediaViewModel: widget.mediaViewModel,
        ),
      ),
      _ShellSection(
        title: 'Categorías',
        icon: Icons.category_outlined,
        selectedIcon: Icons.category,
        page: CategoriesScreen(viewModel: widget.categoriesViewModel),
      ),
      _ShellSection(
        title: 'Imágenes',
        icon: Icons.photo_library_outlined,
        selectedIcon: Icons.photo_library,
        page: MediaLibraryScreen(viewModel: widget.mediaViewModel),
      ),
      if (isAdmin) ...[
        _ShellSection(
          title: 'Estadísticas',
          icon: Icons.insights_outlined,
          selectedIcon: Icons.insights,
          page: AnalyticsScreen(viewModel: widget.analyticsViewModel),
        ),
        _ShellSection(
          title: 'Suscriptores',
          icon: Icons.mail_outline,
          selectedIcon: Icons.mail,
          page: SubscribersScreen(viewModel: widget.subscribersViewModel),
        ),
        _ShellSection(
          title: 'Donaciones',
          icon: Icons.favorite_outline,
          selectedIcon: Icons.favorite,
          page: DonationsSettingsScreen(viewModel: widget.donationsViewModel),
        ),
        _ShellSection(
          title: 'Usuarios',
          icon: Icons.group_outlined,
          selectedIcon: Icons.group,
          page: UsersScreen(
            viewModel: widget.usersViewModel,
            currentUserId: user?.id,
          ),
        ),
      ],
    ];

    final safeIndex = _selectedIndex < sections.length ? _selectedIndex : 0;

    return LayoutBuilder(
      builder: (context, constraints) {
        final isWide = constraints.maxWidth >= 800;
        final useDrawer = !isWide && sections.length > 5;

        return Scaffold(
          drawer: useDrawer
              ? Drawer(
                  child: SafeArea(
                    child: ListView(
                      padding: const EdgeInsets.symmetric(vertical: 8),
                      children: [
                        Padding(
                          padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
                          child: Text(
                            'Blog Admin',
                            style: Theme.of(context)
                                .textTheme
                                .titleMedium
                                ?.copyWith(fontWeight: FontWeight.w700),
                          ),
                        ),
                        const Divider(),
                        for (var i = 0; i < sections.length; i++)
                          ListTile(
                            leading: Icon(
                              i == safeIndex
                                  ? sections[i].selectedIcon
                                  : sections[i].icon,
                            ),
                            title: Text(sections[i].title),
                            selected: i == safeIndex,
                            onTap: () {
                              setState(() => _selectedIndex = i);
                              Navigator.of(context).pop();
                            },
                          ),
                      ],
                    ),
                  ),
                )
              : null,
          appBar: AppBar(
            title: Text(
              'Blog Admin · ${sections[safeIndex].title}',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
            actions: [
              if (user != null)
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 8),
                  child: Center(
                    child: Chip(
                      avatar: Icon(
                        user.isAdmin
                            ? Icons.shield_outlined
                            : Icons.edit_outlined,
                        size: 16,
                      ),
                      label: Text('${user.name} · ${user.roleLabel}'),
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
                SingleChildScrollView(
                  child: ConstrainedBox(
                    constraints: BoxConstraints(
                      minHeight: constraints.maxHeight - kToolbarHeight,
                    ),
                    child: IntrinsicHeight(
                      child: NavigationRail(
                        selectedIndex: safeIndex,
                        onDestinationSelected: (index) {
                          setState(() => _selectedIndex = index);
                        },
                        labelType: NavigationRailLabelType.all,
                        destinations: [
                          for (final section in sections)
                            NavigationRailDestination(
                              icon: Icon(section.icon),
                              selectedIcon: Icon(section.selectedIcon),
                              label: Text(section.title),
                            ),
                        ],
                      ),
                    ),
                  ),
                ),
                const VerticalDivider(width: 1),
              ],
              Expanded(
                child: IndexedStack(
                  index: safeIndex,
                  children: [for (final section in sections) section.page],
                ),
              ),
            ],
          ),
          bottomNavigationBar: (isWide || useDrawer)
              ? null
              : NavigationBar(
                  selectedIndex: safeIndex,
                  onDestinationSelected: (index) {
                    setState(() => _selectedIndex = index);
                  },
                  destinations: [
                    for (final section in sections)
                      NavigationDestination(
                        icon: Icon(section.icon),
                        selectedIcon: Icon(section.selectedIcon),
                        label: section.title,
                      ),
                  ],
                ),
        );
      },
    );
  }
}
