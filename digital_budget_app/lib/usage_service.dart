import 'package:flutter/services.dart';

class UsageService {
  // Native platform ile iletişim kuracağımız şifreli kanal adı
  static const MethodChannel _channel = MethodChannel('com.digitalbudget.agent/usage');

  /// Belirtilen paketin (örneğin: com.google.android.youtube) son 7 günlük kullanımını dakika olarak getirir.
  Future<int> getWeeklyUsage(String packageName) async {
    try {
      final int usageMinutes = await _channel.invokeMethod('getWeeklyUsage', {'package': packageName});
      return usageMinutes;
    } on PlatformException catch (e) {
      // Hata yönetimi (Fault Tolerance): Eğer Native tarafta izin yoksa veya çökerse, uygulama donmasın.
      print("Kullanım verisi alınamadı: '${e.message}'.");
      return -1; // -1, izin verilmediğini veya hata olduğunu temsil edecek
    }
  }
}