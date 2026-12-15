package kz.cyberqalqan

import android.app.Activity
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.role.RoleManager
import android.content.Context
import android.graphics.Color
import android.os.Build
import android.telecom.Call
import android.telecom.CallScreeningService

import java.security.MessageDigest

/**
 * Қоңырау шалушыны тексеру.
 * Контактіде жоқ нөмір қоңырау шалғанда: шетел нөмірі ме, алаяқ ретінде белгіленген бе — тексереді
 * және «Банк қоңырау шалып код сұрамайды» деген ескерту көрсетеді. Қоңырауды бұғаттамайды.
 * Нөмірдің өзі серверге жіберілмейді — тек SHA-256 хэші.
 */
@android.annotation.TargetApi(29)
class CallGuard : CallScreeningService() {

    override fun onScreenCall(details: Call.Details) {
        // Қоңырауды әрқашан өткіземіз — тек ескертеміз
        respondToCall(details, CallResponse.Builder().build())
        if (Build.VERSION.SDK_INT >= 29 && details.callDirection != Call.Details.DIRECTION_INCOMING) return
        if (!Prefs.bool(this, PREF, true)) return
        val raw = details.handle?.schemeSpecificPart.orEmpty()
        val app = applicationContext
        Thread { check(app, raw) }.start()
    }

    companion object {
        const val PREF = "call_guard"
        private const val CH = "cq_calls"
        private const val NID = 4404

        fun norm(raw: String): String? {
            var d = raw.filter { it.isDigit() }
            if (d.length == 11 && d.startsWith("8")) d = "7" + d.substring(1)
            if (d.length == 10) d = "7$d"
            return if (d.length in 8..15) d else null
        }

        fun sha(s: String): String = MessageDigest.getInstance("SHA-256").digest(s.toByteArray())
            .joinToString("") { "%02x".format(it) }

        fun check(ctx: Context, raw: String) {
            val hidden = raw.isBlank()
            val d = norm(raw)
            var level = 0                      // 0 — ескерту, 1 — күдікті, 2 — қауіпті
            val lines = ArrayList<String>()
            when {
                hidden -> { level = 1; lines += "Жасырын нөмір" }
                d == null -> {}
                d.startsWith("79") && d.length == 11 -> { level = 1; lines += "Ресей нөмірі (+7 9…)" }
                !d.startsWith("7") -> { level = 1; lines += "Шетел нөмірі (+${d.take(3)}…)" }
            }
            if (d != null) {
                val j = try { Api.intelCheck(ctx, "phone_sha256", sha("cq1:$d")) } catch (_: Exception) { null }
                val n = j?.optInt("reports", 0) ?: 0
                if (n > 0) { level = 2; lines.add(0, "Алаяқ ретінде $n рет белгіленген") }
            }
            val remote = try { AppScanner.installedPackages(ctx).filter { AppScanner.REMOTE.containsKey(it) } } catch (_: Exception) { emptyList() }
            if (remote.isNotEmpty() && level > 0) lines += "Телефонда қашықтан басқару қосымшасы бар: ${AppScanner.REMOTE[remote.first()]}"
            notify(ctx, level, lines)
        }

        private fun notify(ctx: Context, level: Int, lines: List<String>) {
            val nm = ctx.getSystemService(NotificationManager::class.java) ?: return
            if (Build.VERSION.SDK_INT >= 26) {
                nm.createNotificationChannel(NotificationChannel(CH, "Қоңырау шалушыны тексеру", NotificationManager.IMPORTANCE_HIGH).apply {
                    enableVibration(true); lightColor = Color.RED
                })
            }
            val title = when (level) {
                2 -> "🚨 Алаяқ қоңырау шалып тұр!"
                1 -> "⚠️ Күдікті қоңырау"
                else -> "📞 Белгісіз нөмір"
            }
            val tip = "«Банктен / полициядан» десе — код, құпиясөз айтпаңыз, қосымша орнатпаңыз. Тұтқаны қойып, банкке өзіңіз қоңырау шалыңыз."
            val body = (lines + tip).joinToString("\n")
            val b = Notify.builder(ctx, CH)
                .setSmallIcon(R.drawable.ic_shield)
                .setContentTitle(title)
                .setContentText(lines.firstOrNull() ?: tip)
                .setStyle(Notification.BigTextStyle().bigText(body))
                .setAutoCancel(true)
                .setTimeoutAfter(90_000)
                .setCategory(Notification.CATEGORY_CALL)
            if (level >= 1) b.setColor(if (level == 2) Color.parseColor("#FF3B5C") else Color.parseColor("#FFB020"))
            @Suppress("DEPRECATION") if (Build.VERSION.SDK_INT < 26) b.setPriority(if (level > 0) Notification.PRIORITY_HIGH else Notification.PRIORITY_DEFAULT)
            try { nm.notify(NID, b.build()) } catch (_: SecurityException) {}
        }

        fun isOn(ctx: Context): Boolean = Build.VERSION.SDK_INT >= 29 &&
            (ctx.getSystemService(RoleManager::class.java)?.isRoleHeld(RoleManager.ROLE_CALL_SCREENING) == true)

        /** Қоңырауды тексеру рөлін сұрау (Android 10+) */
        fun request(a: Activity) {
            if (Build.VERSION.SDK_INT < 29) return
            val rm = a.getSystemService(RoleManager::class.java) ?: return
            if (!rm.isRoleAvailable(RoleManager.ROLE_CALL_SCREENING) || rm.isRoleHeld(RoleManager.ROLE_CALL_SCREENING)) return
            try { a.startActivityForResult(rm.createRequestRoleIntent(RoleManager.ROLE_CALL_SCREENING), 7702) } catch (_: Exception) {}
        }
    }
}
