package kz.cyberqalqan

import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.animation.DecelerateInterpolator
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import java.util.Locale

/**
 * Кішкентай тексеру терезесі.
 * SMS (не кез келген қосымша) ішінде сілтемені белгілеп, мәзірден «CyberQalqan» басқанда
 * немесе «Бөлісу» арқылы жібергенде ашылады: интернетсіз тексеріп, нәтижені бірден көрсетеді.
 */
class QuickActivity : Activity() {

    private val BG = Color.parseColor("#FFFFFF")
    private val LINE = Color.parseColor("#E3E6EF")
    private val TXT = Color.parseColor("#141A33")
    private val MUT = Color.parseColor("#5E6577")
    private val OK = Color.parseColor("#11614B")
    private val PRI = Color.parseColor("#2938D7")
    private val WARN = Color.parseColor("#8A5300")
    private val BAD = Color.parseColor("#A2253D")

    private val lang = Locale.getDefault().language.let { if (it == "ru" || it == "en") it else "kk" }
    private fun L(kk: String, ru: String, en: String) = when (lang) { "ru" -> ru; "en" -> en; else -> kk }
    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()

    private lateinit var card: LinearLayout
    private var text = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        text = when (intent?.action) {
            Intent.ACTION_PROCESS_TEXT -> intent.getCharSequenceExtra(Intent.EXTRA_PROCESS_TEXT)?.toString()
            Intent.ACTION_SEND -> intent.getStringExtra(Intent.EXTRA_TEXT)
            else -> intent?.dataString
        }.orEmpty().take(2000).trim()
        if (text.isEmpty()) { finish(); return }

        val root = FrameLayout(this).apply {
            setBackgroundColor(Color.parseColor("#99000000"))
            setOnClickListener { finish() }
        }
        card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(22), dp(18), dp(22), dp(22))
            background = GradientDrawable().apply {
                setColor(BG); setStroke(dp(1), LINE)
                cornerRadii = floatArrayOf(dp(24).toFloat(), dp(24).toFloat(), dp(24).toFloat(), dp(24).toFloat(), 0f, 0f, 0f, 0f)
            }
            isClickable = true   // карточканы басқанда жабылмасын
        }
        root.addView(card, FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM))
        setContentView(root)

        card.addView(handle())
        card.addView(label("🛡 CyberQalqan", 14f, PRI, bold = true))
        card.addView(space(14))
        card.addView(ProgressBar(this).apply { isIndeterminate = true }, LinearLayout.LayoutParams(dp(36), dp(36)).apply { gravity = Gravity.CENTER_HORIZONTAL })
        card.addView(space(10))
        card.addView(label(L("Тексеріліп жатыр…", "Проверяем…", "Checking…"), 15f, MUT).apply { gravity = Gravity.CENTER })
        card.translationY = dp(300).toFloat()
        card.animate().translationY(0f).setDuration(260).setInterpolator(DecelerateInterpolator()).start()

        Thread {
            CqModel.ensure(this)
            val url = RiskEngine.findUrls(text).firstOrNull()
            val sms = if (url != null && text.trim() == url) null else text
            val r = RiskEngine.analyze(url, sms, null)
            runOnUiThread { if (!isFinishing) show(r) }
        }.start()
    }

    private fun show(r: RiskEngine.Result) {
        card.removeAllViews()
        val p = r.score.coerceIn(0, 99)
        val (word, col) = when {
            p >= 70 -> L("Қауіпті", "Опасно", "Dangerous") to BAD
            p >= 40 -> L("Күдікті", "Подозрительно", "Suspicious") to WARN
            p >= 20 -> L("Абай болыңыз", "Осторожно", "Be careful") to WARN
            else -> L("Қауіп табылмады", "Угроз не найдено", "No threats found") to OK
        }
        card.addView(handle())
        val head = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.BOTTOM }
        head.addView(label("$p%", 44f, col, bold = true))
        head.addView(label("  $word", 20f, col, bold = true).apply { setPadding(0, 0, 0, dp(6)) })
        card.addView(head)
        r.url?.let { u ->
            card.addView(space(6))
            card.addView(label(u.removePrefix("https://").removePrefix("http://").take(60), 13f, MUT).apply {
                typeface = Typeface.MONOSPACE; maxLines = 1
            })
        }
        card.addView(space(12))
        val reasons = r.reasons.take(3)
        if (reasons.isEmpty()) card.addView(row("✓", L("Белгі табылмады", "Признаков нет", "No signs found"), OK))
        else for (s in reasons) card.addView(row(if (p >= 40) "!" else "•", s.take(80), if (p >= 40) col else MUT))
        card.addView(space(16))

        val btns = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        btns.addView(button(L("Толығырақ", "Подробнее", "Details"), false) {
            startActivity(Intent(this, CheckActivity::class.java).setAction(Intent.ACTION_SEND)
                .setType("text/plain").putExtra(Intent.EXTRA_TEXT, text))
            finish()
        }, LinearLayout.LayoutParams(0, dp(50), 1f).apply { marginEnd = dp(8) })
        btns.addView(button(if (p >= 40) L("Ашпаймын", "Не открою", "Won't open") else L("Жабу", "Закрыть", "Close"), true) { finish() },
            LinearLayout.LayoutParams(0, dp(50), 1f))
        card.addView(btns)
        if (p >= 40) {
            card.addView(space(10))
            card.addView(label(L("Код пен құпиясөзді ешкімге айтпаңыз.", "Никому не сообщайте коды и пароли.", "Never share codes or passwords."), 12.5f, MUT).apply { gravity = Gravity.CENTER })
        }
        card.alpha = 0f
        card.animate().alpha(1f).setDuration(180).start()
    }

    private fun handle() = View(this).apply {
        background = GradientDrawable().apply { setColor(LINE); cornerRadius = dp(3).toFloat() }
        layoutParams = LinearLayout.LayoutParams(dp(40), dp(5)).apply { gravity = Gravity.CENTER_HORIZONTAL; bottomMargin = dp(14) }
    }

    private fun label(s: String, size: Float, c: Int, bold: Boolean = false) = TextView(this).apply {
        text = s; textSize = size; setTextColor(c); if (bold) typeface = Typeface.DEFAULT_BOLD
    }

    private fun row(mark: String, s: String, c: Int) = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL; setPadding(0, dp(4), 0, dp(4))
        addView(label(mark, 15f, c, bold = true), LinearLayout.LayoutParams(dp(22), -2))
        addView(label(s, 15f, TXT), LinearLayout.LayoutParams(0, -2, 1f))
    }

    private fun button(s: String, primary: Boolean, onClick: () -> Unit) = TextView(this).apply {
        text = s; textSize = 15f; gravity = Gravity.CENTER; typeface = Typeface.DEFAULT_BOLD
        setTextColor(if (primary) Color.WHITE else PRI)
        background = GradientDrawable().apply {
            cornerRadius = dp(14).toFloat()
            if (primary) setColor(PRI) else { setColor(Color.WHITE); setStroke(dp(1), LINE) }
        }
        setOnClickListener { onClick() }
    }

    private fun space(h: Int) = View(this).apply { layoutParams = ViewGroup.LayoutParams(1, dp(h)) }
}
