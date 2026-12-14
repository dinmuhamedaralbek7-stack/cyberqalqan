package kz.cyberqalqan

import android.content.Context
import kotlin.math.exp
import kotlin.math.min
import kotlin.math.sqrt

/**
 * CyberQalqan өз ИИ моделі — телефонның ішінде, интернетсіз.
 * Python (ml/cq_features.py) және веб (index.html CQML) нұсқаларымен БІРДЕЙ алгоритм:
 * таңбалық n-граммалар → FNV-1a хэш → логистикалық регрессия.
 */
object CqModel {
    class M(val d: Int, val bias: Double, val scale: Double, val w: HashMap<Int, Int>)
    data class Result(val p: Double, val why: List<String>)

    @Volatile private var sms: M? = null
    @Volatile private var url: M? = null

    fun parse(json: String): M {
        fun num(k: String) = Regex("\"$k\":(-?[0-9.eE+-]+)").find(json)!!.groupValues[1]
        fun arr(k: String): List<Int> {
            val s = Regex("\"$k\":\\[([^\\]]*)]").find(json)!!.groupValues[1]
            return if (s.isBlank()) emptyList() else s.split(',').map { it.trim().toInt() }
        }
        val idx = arr("idx"); val ws = arr("w"); val map = HashMap<Int, Int>(idx.size * 2)
        for (i in idx.indices) map[idx[i]] = ws[i]
        return M(num("D").toDouble().toInt(), num("bias").toDouble(), num("scale").toDouble(), map)
    }

    /** Фондық ағында бір рет жүктеледі (assets/model/sms.json, url.json). */
    fun ensure(ctx: Context): Boolean {
        if (sms != null && url != null) return true
        return try {
            synchronized(this) {
                if (sms == null) sms = parse(ctx.assets.open("model/sms.json").bufferedReader().use { it.readText() })
                if (url == null) url = parse(ctx.assets.open("model/url.json").bufferedReader().use { it.readText() })
            }
            true
        } catch (e: Exception) { false }
    }

    fun load(smsJson: String, urlJson: String) { sms = parse(smsJson); url = parse(urlJson) }

    // ---------- белгілер ----------
    private val NONBMP = Regex("[\\uD800-\\uDFFF]")
    private val WORD = Regex("[\\p{L}\\p{N}\\p{M}_]+")
    private val IP = Regex("^\\d{1,3}(\\.\\d{1,3}){3}$")

    fun fnv(s: String): Long {
        var h = 0x811C9DC5L
        for (b in s.toByteArray(Charsets.UTF_8)) {
            h = h xor (b.toLong() and 0xFF)
            h = (h * 0x01000193L) and 0xFFFFFFFFL
        }
        return h
    }

    private fun norm(s: String) = s.lowercase().replace(NONBMP, "").replace('ё', 'е').replace(Regex("[0-9]"), "0")

    fun textFeats(s0: String): List<String> {
        val s = norm(s0); val words = WORD.findAll(s).map { it.value }.toList(); val out = ArrayList<String>()
        for (w in words) {
            out.add("w:$w"); val p = " $w "
            for (n in 3..5) { var i = 0; while (i + n <= p.length) { out.add("c:" + p.substring(i, i + n)); i++ } }
        }
        for (i in 0 until words.size - 1) out.add("b:" + words[i] + "_" + words[i + 1])
        return out
    }

    fun urlParts(u0: String): Pair<String, String> {
        var u = u0.trim().lowercase().replace(NONBMP, "").replace(Regex("^[a-z][a-z0-9+.-]*://"), "")
        if (u.startsWith("www.")) u = u.substring(4)
        var cut = u.length
        for (ch in "/?#") { val k = u.indexOf(ch); if (k != -1 && k < cut) cut = k }
        var host = u.substring(0, cut); val path = u.substring(cut)
        if ('@' in host) host = host.substringAfterLast('@')
        host = host.split(':')[0]
        return host to path
    }

    fun urlFeats(u: String): List<String> {
        val raw = u.trim().lowercase(); val (host, path) = urlParts(u); val out = ArrayList<String>()
        val labels = host.split('.').filter { it.isNotEmpty() }
        out.add("t:" + (labels.lastOrNull() ?: ""))
        val hp = "^$host$"
        for (n in 3..5) { var i = 0; while (i + n <= hp.length) { out.add("h:" + hp.substring(i, i + n)); i++ } }
        for (w in host.split('.', '-')) if (w.isNotEmpty()) out.add("hw:" + w.replace(Regex("[0-9]"), "0"))
        val p = path.take(60).replace(Regex("[0-9]"), "0")
        for (w in p.split(Regex("[^a-z0-9а-яәғқңөұүһі]+"))) if (w.isNotEmpty()) out.add("pw:$w")
        var i = 0; while (i + 3 <= p.length) { out.add("p:" + p.substring(i, i + 3)); i++ }
        if (IP.matches(host)) out.add("f:ip")
        if ('@' in raw) out.add("f:at")
        if (labels.size >= 4) out.add("f:deepsub")
        if (host.count { it == '-' } >= 2) out.add("f:hyph2")
        if (host.any { it in '0'..'9' }) out.add("f:hostdigit")
        if (raw.codePointCount(0, raw.length) > 75) out.add("f:long")
        if (path.length <= 1) out.add("f:nopath")
        if ("xn--" in host) out.add("f:puny")
        out.add("f:labels" + min(labels.size, 5))
        return out
    }

    private fun score(m: M, feats: List<String>): Pair<Double, List<Pair<String, Double>>> {
        val seen = LinkedHashMap<Int, String>()
        for (f in feats) { val i = (fnv(f) % m.d).toInt(); if (!seen.containsKey(i)) seen[i] = f }
        val v = if (seen.isEmpty()) 0.0 else 1.0 / sqrt(seen.size.toDouble())
        var z = m.bias; val contrib = ArrayList<Pair<String, Double>>()
        for ((i, f) in seen) { val w = m.w[i] ?: continue; val c = w / m.scale * v; z += c; contrib.add(f to c) }
        return 1.0 / (1.0 + exp(-z)) to contrib
    }

    private val LETTER = Regex("\\p{L}")
    fun smsRaw(t: String): Double? = sms?.let { score(it, textFeats(t)).first }
    fun urlRaw(u: String): Double? = url?.let { score(it, urlFeats(u)).first }

    fun sms(t: String): Result? {
        val m = sms ?: return null; if (t.isBlank()) return null
        val (p, c) = score(m, textFeats(t)); val by = LinkedHashMap<String, Double>()
        for ((f, x) in c) {
            val k = when { f.startsWith("w:") -> f.substring(2); f.startsWith("b:") -> f.substring(2).replace('_', ' '); else -> null } ?: continue
            by[k] = (by[k] ?: 0.0) + x
        }
        val why = by.entries.filter { it.value > 0 && LETTER.containsMatchIn(it.key) && '0' !in it.key && it.key.length >= 3 }
            .sortedByDescending { it.value }.take(4).map { it.key }
        return Result(p, why)
    }

    fun url(u: String): Result? {
        val m = url ?: return null; if (u.isBlank()) return null
        val (p, c) = score(m, urlFeats(u))
        val names = mapOf("f:ip" to "IP-мекенжай", "f:at" to "«@» белгісі", "f:deepsub" to "көп субдомен", "f:hyph2" to "көп сызықша",
            "f:hostdigit" to "доменде сан", "f:long" to "тым ұзын", "f:puny" to "punycode")
        val out = ArrayList<String>()
        for ((f, x) in c.sortedByDescending { it.second }) {
            if (x <= 0) break
            val k = when { f.startsWith("t:") -> "." + f.substring(2); f.startsWith("hw:") || f.startsWith("pw:") -> f.substringAfter(':'); else -> names[f] } ?: continue
            if (LETTER.containsMatchIn(k) && k !in out && ".$k" !in out && k.removePrefix(".") !in out) out.add(k)
            if (out.size >= 4) break
        }
        return Result(p, out)
    }
}
