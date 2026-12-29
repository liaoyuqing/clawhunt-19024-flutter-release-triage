package dev.flutter.provider_shopper

import android.content.Context
import com.google.gson.Gson
import com.google.gson.annotations.SerializedName
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

/**
 * Session payload exchanged with the Dart layer through the
 * "shopper/session" platform channel. Gson serialises the property names.
 */
data class SessionRecord(
    @SerializedName("driverId") var driverId: String? = null,
    @SerializedName("shift") var shift: String? = null,
    @SerializedName("vehicle") var vehicle: String? = null,
)

object SessionCodec {
    private val gson = Gson()

    fun encode(record: SessionRecord): String = gson.toJson(record)

    fun decode(json: String): SessionRecord = gson.fromJson(json, SessionRecord::class.java)
}

class MainActivity : FlutterActivity() {
    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        val channel = MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "shopper/session")
        channel.setMethodCallHandler { call, result ->
            val prefs = getSharedPreferences("shopper_session", Context.MODE_PRIVATE)
            when (call.method) {
                "load" -> {
                    val raw = prefs.getString("session", null)
                    if (raw == null) {
                        result.success(null)
                    } else {
                        result.success(SessionCodec.encode(SessionCodec.decode(raw)))
                    }
                }
                "save" -> {
                    val raw = call.argument<String>("json")
                    if (raw == null) {
                        result.error("bad_args", "json argument is required", null)
                    } else {
                        val normalized = SessionCodec.encode(SessionCodec.decode(raw))
                        prefs.edit().putString("session", normalized).apply()
                        result.success(true)
                    }
                }
                else -> result.notImplemented()
            }
        }
    }
}
