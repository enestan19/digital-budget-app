import 'package:flutter/material.dart';
import 'usage_service.dart';
import 'api_service.dart';

void main() {
  runApp(MyApp());
}

class MyApp extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Abonelik Ajanı',
      theme: ThemeData(primarySwatch: Colors.blue),
      home: UsageTestScreen(),
    );
  }
}

class UsageTestScreen extends StatefulWidget {
  @override
  _UsageTestScreenState createState() => _UsageTestScreenState();
}

class _UsageTestScreenState extends State<UsageTestScreen> {
  final UsageService _usageService = UsageService();
  final ApiService _apiService = ApiService();

  String _resultText = "Sistemi test etmek için butona bas.";

  void _testUsage() async {
    setState(() {
      _resultText = "Cihazdan veri çekiliyor...";
    });

    // 1. Cihazdan süreyi al
    int minutes = await _usageService.getWeeklyUsage("com.google.android.youtube");

    if (minutes != -1) {
      setState(() {
        _resultText = "YouTube: $minutes dk. Sunucuya gönderiliyor...";
      });

      // 2. Süreyi Backend'e gönder
      bool success = await _apiService.sendUsageData("YouTube", minutes);

      setState(() {
        if (success) {
          _resultText = "✅ Başarılı! YouTube ($minutes dk) veritabanına kaydedildi.";
        } else {
          _resultText = "❌ Hata! Veri sunucuya iletilemedi.";
        }
      });
    } else {
      setState(() {
        _resultText = "İzin verilmedi veya bir hata oluştu!";
      });
    }
  }

  // Eksik olan build metodu buraya eklendi
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text("Kullanım Süresi Testi")),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(20.0),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text(
                _resultText, 
                textAlign: TextAlign.center, 
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)
              ),
              SizedBox(height: 30),
              ElevatedButton(
                onPressed: _testUsage,
                style: ElevatedButton.styleFrom(padding: EdgeInsets.symmetric(horizontal: 30, vertical: 15)),
                child: Text("YouTube Kullanımını Test Et", style: TextStyle(fontSize: 16)),
              ),
            ],
          ),
        ),
      ),
    );
  }
}