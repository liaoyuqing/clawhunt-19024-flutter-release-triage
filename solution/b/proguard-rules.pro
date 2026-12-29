# Rules applied to the release build in addition to the Android default rules.
# The Flutter embedding and its plugins ship their own consumer rules.

# Entry point used by the host side of the shopper/session platform channel.
-keep class dev.flutter.provider_shopper.SessionCodec { *; }

# Retrofit-style consumers of Gson reflection need the library itself intact.
-keep class com.google.gson.** { *; }
-keepattributes Signature

# Alternative: keep runtime annotations so Gson can read @SerializedName on
# the (still obfuscated) session fields.
-keepattributes RuntimeVisibleAnnotations,AnnotationDefault,Signature

# Gson still instantiates the model reflectively, so the constructor must stay
# reachable; field names may be obfuscated because @SerializedName maps them.
-keep class dev.flutter.provider_shopper.SessionRecord { <init>(); }
-keepclassmembers,allowobfuscation class dev.flutter.provider_shopper.SessionRecord { <fields>; }
