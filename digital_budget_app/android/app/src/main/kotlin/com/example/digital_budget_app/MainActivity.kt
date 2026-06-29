package com.example.digital_budget_app // Kendi paket adınla aynı olduğundan emin ol

import android.app.AppOpsManager
import android.app.usage.UsageStatsManager
import android.content.Context
import android.content.Intent
import android.os.Process
import android.provider.Settings
import androidx.annotation.NonNull
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.util.Calendar

class MainActivity: FlutterActivity() {
    private val CHANNEL = "com.digitalbudget.agent/usage"

    override fun configureFlutterEngine(@NonNull flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CHANNEL).setMethodCallHandler { call, result ->
            if (call.method == "getWeeklyUsage") {
                val packageName = call.argument<String>("package")
                
                if (packageName != null) {
                    if (!hasUsageStatsPermission()) {
                        // Tasarım Kararı: İzin yoksa güvenlik gereği direkt ayarlara yönlendiriyoruz
                        startActivity(Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS))
                        result.error("PERMISSION_DENIED", "Kullanım verisi izni verilmemiş.", null)
                    } else {
                        val minutes = getUsageMinutes(packageName)
                        result.success(minutes)
                    }
                } else {
                    result.error("INVALID_ARGUMENT", "Paket adı eksik.", null)
                }
            } else {
                result.notImplemented()
            }
        }
    }

    // Sistemin güvenlik duvarını aşıp iznimiz olup olmadığını kontrol eden fonksiyon
    private fun hasUsageStatsPermission(): Boolean {
        val appOps = getSystemService(Context.APP_OPS_SERVICE) as AppOpsManager
        val mode = appOps.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), packageName)
        return mode == AppOpsManager.MODE_ALLOWED
    }

    // Son 1 haftalık (7 gün) veriyi sorgulayan ve toplayan performanslı analiz fonksiyonu
    private fun getUsageMinutes(targetPackage: String): Int {
        val usageStatsManager = getSystemService(Context.USAGE_STATS_SERVICE) as UsageStatsManager
        val calendar = Calendar.getInstance()
        val endTime = calendar.timeInMillis
        calendar.add(Calendar.DAY_OF_YEAR, -7)
        val startTime = calendar.timeInMillis

        // INTERVAL_WEEKLY kullanarak CPU ve batarya tüketimini minimize ediyoruz
        val usageStatsList = usageStatsManager.queryUsageStats(UsageStatsManager.INTERVAL_WEEKLY, startTime, endTime)
        var totalTimeInForeground = 0L

        for (usageStats in usageStatsList) {
            if (usageStats.packageName == targetPackage) {
                totalTimeInForeground += usageStats.totalTimeInForeground
            }
        }
        return (totalTimeInForeground / 1000 / 60).toInt() // Milisaniyeyi dakikaya çevir
    }
}