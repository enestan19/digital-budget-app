import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiService {
  // ÖNEMLİ MİMARİ NOT: Android emülatörleri, bilgisayarının localhost'una
  // (127.0.0.1) erişmek için özel olarak 10.0.2.2 IP adresini kullanır.
  static const String baseUrl = "http://10.0.2.2:8000";

  Future<bool> sendUsageData(String appName, int minutes) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/update-usage'),
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({
          "app_name": appName,
          "usage_minutes_weekly": minutes
        }),
      );

      if (response.statusCode == 200) {
        return true;
      } else {
        print("Backend Hatası: ${response.statusCode}");
        return false;
      }
    } catch (e) {
      print("Bağlantı Hatası: $e");
      return false;
    }
  }
}