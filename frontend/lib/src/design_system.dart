import 'package:flutter/material.dart';

abstract final class CareonColors {
  static const canvas = Color(0xFFF4F1EC);
  static const surface = Color(0xFFFFFFFF);
  static const surfaceSubtle = Color(0xFFEDE9E3);
  static const ink = Color(0xFF17312D);
  static const inkMuted = Color(0xFF647570);
  static const primary = Color(0xFF0B746A);
  static const primaryStrong = Color(0xFF075A53);
  static const primarySoft = Color(0xFFE1F1ED);
  static const border = Color(0xFFDED9D1);
  static const danger = Color(0xFFB42318);
  static const dangerSoft = Color(0xFFFDECEA);
  static const warning = Color(0xFF9A6700);
  static const warningSoft = Color(0xFFFFF4D9);
}

abstract final class CareonTheme {
  static ThemeData get light {
    const scheme = ColorScheme.light(
      primary: CareonColors.primary,
      onPrimary: Colors.white,
      primaryContainer: CareonColors.primarySoft,
      onPrimaryContainer: CareonColors.primaryStrong,
      secondary: CareonColors.primaryStrong,
      onSecondary: Colors.white,
      secondaryContainer: CareonColors.surfaceSubtle,
      onSecondaryContainer: CareonColors.ink,
      error: CareonColors.danger,
      onError: Colors.white,
      errorContainer: CareonColors.dangerSoft,
      onErrorContainer: CareonColors.danger,
      surface: CareonColors.surface,
      onSurface: CareonColors.ink,
      outline: CareonColors.border,
      outlineVariant: CareonColors.surfaceSubtle,
    );
    final base = ThemeData(colorScheme: scheme, useMaterial3: true);
    return base.copyWith(
      scaffoldBackgroundColor: CareonColors.canvas,
      dividerColor: CareonColors.border,
      textTheme: base.textTheme
          .apply(bodyColor: CareonColors.ink, displayColor: CareonColors.ink)
          .copyWith(
            headlineSmall: base.textTheme.headlineSmall?.copyWith(
              fontWeight: FontWeight.w700,
              letterSpacing: -0.4,
            ),
            titleLarge: base.textTheme.titleLarge?.copyWith(
              fontWeight: FontWeight.w700,
              letterSpacing: -0.2,
            ),
            titleMedium: base.textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.w700,
            ),
            bodyLarge: base.textTheme.bodyLarge?.copyWith(height: 1.5),
            bodyMedium: base.textTheme.bodyMedium?.copyWith(height: 1.45),
            bodySmall: base.textTheme.bodySmall?.copyWith(
              color: CareonColors.inkMuted,
              height: 1.4,
            ),
          ),
      appBarTheme: const AppBarTheme(
        backgroundColor: CareonColors.canvas,
        foregroundColor: CareonColors.ink,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        color: CareonColors.surface,
        elevation: 0,
        margin: const EdgeInsets.only(bottom: 12),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: const BorderSide(color: CareonColors.border),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: CareonColors.surface,
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 16,
          vertical: 14,
        ),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: CareonColors.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: CareonColors.border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: CareonColors.primary, width: 1.5),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(44, 44),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          textStyle: const TextStyle(fontWeight: FontWeight.w700),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size(44, 44),
          side: const BorderSide(color: CareonColors.border),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
        ),
      ),
      iconButtonTheme: IconButtonThemeData(
        style: IconButton.styleFrom(minimumSize: const Size(44, 44)),
      ),
      chipTheme: base.chipTheme.copyWith(
        backgroundColor: CareonColors.primarySoft,
        side: BorderSide.none,
        shape: const StadiumBorder(),
        labelStyle: const TextStyle(
          color: CareonColors.primaryStrong,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }
}
